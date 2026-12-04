"""Single-process job service over the existing engine; no HTTP/MCP listener.

Operator-supplied presets and root are trusted local configuration, never tool
arguments. All jobs use the existing historical gates and caps. A worker thread
owns serial subprocess calls, each cancellable through the same event. Old
sessions cannot resume. No automatic retry, quota wakeup or source acquisition
budget reset is provided. This is not protection against hostile child escape.
"""
import copy
import json
import threading
import time
import math
import re
from pathlib import Path
from .job_registry import JobRegistry
from .cancellable_executor import CancellableProcessExecutor, CleanupFailed, ExecutionCancelled
from .discovery_workflow import (_parse_config, make_backend_factory, make_discovery_factory,
    RecordingExecutor, DeferredRecordingExecutor, execute_discovery_run, ArchiveHTTPClient)
from .package_workflow import _forbidden_env_present, _verify_subscription_auth
from .registry_process import IsolatedRegistryHTTPClient
from .commoncrawl_transport import IsolatedCommonCrawlHTTPClient
from .report_saved_run import export_saved_report

# Fixed, user-readable failure reasons; never raw exception text.
FAILURE_HINTS={
    'API_ROUTING_ENV_PRESENT':'An API key or custom API endpoint variable (ANTHROPIC_API_KEY, ANTHROPIC_AUTH_TOKEN, ANTHROPIC_BASE_URL, Bedrock/Vertex) is set for this server. Remove it so research uses your Claude subscription, then restart the client.',
    'CLAUDE_LOGIN_NOT_VERIFIED':'Claude Code is not signed in for this account. Run `claude` once in a terminal and sign in, then retry.',
    'RUN_FAILED':'The run stopped with an internal error before a report was produced. Local files under the session folder hold the details.',
}

class _PreRunRefused(RuntimeError):
    def __init__(self,code):super().__init__(code);self.code=code


class ResearchJobService:
    def __init__(self, root, presets, *, executable, approved=False):
        if approved is not True:raise PermissionError('explicit existing CLI approval required')
        if not isinstance(presets,dict) or not presets:raise ValueError('operator presets required')
        if not isinstance(executable,str) or not executable:raise ValueError('explicit executable required')
        self._presets=copy.deepcopy(presets)
        for ref,config in self._presets.items():
            if type(ref) is not str or not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,79}',ref):raise ValueError('invalid company reference')
            _parse_config(config)  # No auth, network or model activity.
        self._root=Path(root).absolute();self._registry=JobRegistry(self._root)
        self._executable=executable;self._lock=threading.RLock()
        self._threads={};self._events={};self._reports={};self._closed=False;self._failure_types={};self._failure_reasons={}

    def companies(self):
        return [{'company_ref':ref,'name':config['company']['name']} for ref,config in self._presets.items()]

    def submit(self,company_ref):
        with self._lock:
            if self._closed:raise RuntimeError('service closed')
            if type(company_ref) is not str or company_ref not in self._presets:raise ValueError('unknown company reference')
            row=self._registry.create(company_ref);jid=row['job_id']
            event=threading.Event();self._events[jid]=event
            thread=threading.Thread(target=self._work,args=(jid,copy.deepcopy(self._presets[company_ref]),event),daemon=False)
            self._threads[jid]=thread
            try:thread.start()
            except BaseException:
                self._registry.cancel(jid);raise
            return row

    def status(self,job_id):
        with self._lock:
            row=dict(self._registry.get(job_id))
            if row.get('status')=='FAILED':
                code=self._failure_reasons.get(job_id,'RUN_FAILED')
                row.update(failure_reason=code,hint=FAILURE_HINTS[code])
            return row

    def report(self,job_id):
        with self._lock:
            row=self._registry.get(job_id)
            if row['status']!='SUCCEEDED' or job_id not in self._reports:raise RuntimeError('report not ready')
            return copy.deepcopy(self._reports[job_id])

    def cancel(self,job_id):
        with self._lock:
            row=self._registry.cancel(job_id)
            self._events[job_id].set()
            return row

    def wait(self,job_id,timeout=0):
        # Bounded owner wait; MCP adapter separately restricts remote waits to10seconds.
        with self._lock:
            self._registry.get(job_id);thread=self._threads[job_id]
        thread.join(timeout)
        return not thread.is_alive()

    def close(self):
        with self._lock:
            self._closed=True
            for jid,event in self._events.items():
                if self._registry.get(jid)['status'] in ('QUEUED','RUNNING','CANCELLING'):
                    self._registry.cancel(jid);event.set()
        # Caller must wait for handles; closing is not evidence of termination.

    def drain(self,timeout=45):
        """Owner shutdown helper; return True only when actual threads exited."""
        if type(timeout) not in (int,float) or not math.isfinite(timeout) or not 0<=timeout<=60:
            raise ValueError('bounded drain timeout required')
        self.close();deadline=time.monotonic()+timeout
        with self._lock:threads=list(self._threads.values())
        for thread in threads:thread.join(max(0,deadline-time.monotonic()))
        return not any(thread.is_alive() for thread in threads)

    def _work(self,jid,config,event):
        uncertain_cleanup=False;success=False;report=None
        executor=CancellableProcessExecutor(event)
        class TrackedExecutor:
            def run(inner,argv,stdin_bytes,timeout_seconds):
                nonlocal uncertain_cleanup
                try:return executor.run(argv,stdin_bytes,timeout_seconds)
                except CleanupFailed:
                    uncertain_cleanup=True;raise
        def recorder(path):return RecordingExecutor(path,executor=TrackedExecutor())
        def deferred(path):return DeferredRecordingExecutor(path,recorder_factory=recorder)
        try:
            with self._lock:
                if self._registry.get(jid)['status']=='CANCELLED':return
                self._registry.claim(jid)
            if event.is_set():raise ExecutionCancelled()
            if _forbidden_env_present():raise _PreRunRefused('API_ROUTING_ENV_PRESENT')
            if not _verify_subscription_auth(self._executable):raise _PreRunRefused('CLAUDE_LOGIN_NOT_VERIFIED')
            if event.is_set():raise ExecutionCancelled()
            request,extra=_parse_config(config)
            root=self._root/jid/'run'
            backend=make_backend_factory(request,self._executable,stream_output=extra['analysis_cli_stream_output'],effort=extra['analysis_cli_effort'],recorder_factory=recorder)
            def configured_backend(budget,path):
                with (Path(path)/'config_snapshot.json').open('x',encoding='utf-8') as stream:json.dump(config,stream)
                return backend(budget,path)
            result=execute_discovery_run(request=request,output_dir=root,backend_factory=configured_backend,
                discovery_factory=make_discovery_factory(request,self._executable,verify_packages=extra['verify_packages'],recorder_factory=recorder),
                http_client=ArchiveHTTPClient(executor=deferred(root/'archive_wire')),approved=True,
                check_argument_support=extra['check_argument_support'],max_sources=extra['max_sources'],verify_publishers=extra['verify_publishers'],
                seed_official_root=extra['seed_official_root'],
                enable_yc_profiles=extra['enable_yc_profiles'],max_specialists=extra['max_specialists'],publisher_max_body_bytes=extra['publisher_max_body_bytes'],
                preliminary_screen=extra['preliminary_screen'],verify_packages=extra['verify_packages'],
                registry_http_client=IsolatedRegistryHTTPClient(executor=deferred(root/'registry_wire')) if extra['verify_packages'] else None,
                sealed_warc_bundle=extra['sealed_warc_bundle'],sealed_profile_bundle=extra['sealed_profile_bundle'],sealed_profile_payload_bundle=extra['sealed_profile_payload_bundle'],verify_linked_repositories=extra['verify_linked_repositories'],
                verify_commoncrawl=extra['verify_commoncrawl'],commoncrawl_collection=extra['commoncrawl_collection'],
                commoncrawl_http_client=IsolatedCommonCrawlHTTPClient(executor=deferred(root/'commoncrawl_wire')) if extra['verify_commoncrawl'] else None)
            if event.is_set():raise ExecutionCancelled()
            if result.get('status')=='DISCOVERY_RUNTIME_EXECUTED' or (result.get('status')=='DISCOVERY_RUNTIME_STOPPED' and result.get('decision')=='MORE_DILIGENCE'):
                output=self._root/jid/'report'
                export_saved_report(root,output)
                report=json.loads((output/'report.json').read_text(encoding='utf-8'))
                success=True
        except BaseException as exc:
            # Sanitized internal diagnostic, never exception messages or tracebacks.
            self._failure_types[jid]=type(exc).__name__
            self._failure_reasons[jid]=exc.code if isinstance(exc,_PreRunRefused) else 'RUN_FAILED'
        finally:
            with self._lock:
                if uncertain_cleanup:
                    self._closed=True;self._registry.shutdown()
                else:
                    status=self._registry.get(jid)['status']
                    if status=='CANCELLING':self._registry.acknowledge_cancel(jid)
                    elif status=='RUNNING':
                        self._registry.finish(jid,success)
                        if success:self._reports[jid]=report
