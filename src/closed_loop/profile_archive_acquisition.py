"""Bounded source-only acquisition of an original historical YC profile.

Zero model/auth calls. Artifacts are private; a seal binds recorded bytes, not
independent ownership, archived claim truth, or all possible source availability.
"""
import argparse,json,hashlib
from dataclasses import asdict
from datetime import datetime,timedelta,timezone
from pathlib import Path
from .contracts import CompanySeed,RunRequest,ResearchRequest
from .guards import CallBudget,TemporalGateway,BudgetStopped
from .archive_process import IsolatedArchiveHTTPClient
from .archived_publisher import ArchivedPublisherVerifier,YC_PROFILE_TOPIC
from .discovery_workflow import DeferredRecordingExecutor
from .profile_response_recorder import ResponseRecorder
from .sealed_profile_config import validate_sealed_profile_config
from .sealed_profile_bundle import load_sealed_profile_bundle

CUTOFF=datetime(2024,4,4,23,59,59,tzinfo=timezone.utc)

def validate_acquisition_config(config):
    if type(config) is not dict or not {'company','original_url'}<=set(config) or set(config)-{'company','original_url','max_seconds'}:
        raise ValueError('EXACT_IDENTITY_ACQUISITION_CONFIG_REQUIRED')
    company=CompanySeed.from_dict(config['company'])
    checked=validate_sealed_profile_config(dict(manifest_path='not-read',trusted_manifest_sha256='0'*64,original_url=config['original_url']))
    seconds=config.get('max_seconds',30)
    if type(seconds) is not int or not 1<=seconds<=45:raise ValueError('BOUNDED_ACQUISITION_SECONDS_REQUIRED')
    return company,checked['original_url'],seconds

def _write(path,value):
    with path.open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2);stream.write('\n')

def acquire_profile(*,config,output_dir,approved=False,http_client_factory=None):
    if approved is not True:raise PermissionError('EXPLICIT_SOURCE_HTTP_APPROVAL_REQUIRED')
    company,url,seconds=validate_acquisition_config(config)
    if http_client_factory is not None and not callable(http_client_factory):raise ValueError('EXPLICIT_HTTP_FACTORY_REQUIRED')
    root=Path(output_dir)
    if root.exists() or root.is_symlink():raise ValueError('OUTPUT_MUST_BE_NEW')
    request=RunRequest(company,'Acquire only the original historical profile; no analysis or outcome inference.',
        CUTOFF,'yc-profile-acquisition-v1','NO_MODEL','source-only-profile-collector-v1',
        datetime.now(timezone.utc)+timedelta(seconds=seconds),0,2,1,1)
    root.mkdir(parents=True,exist_ok=False)
    _write(root/'acquisition_protocol.json',dict(company=asdict(company),original_url=url,as_of=CUTOFF.isoformat(),
        max_seconds=seconds,max_source_gets=2,per_request_seconds=10,max_body_bytes=524288,
        model_calls=0,retries=False,current_page_fallback=False,Y_read=False,training=False))
    budget=CallBudget(request);gateway=TemporalGateway(request,[]);recorder=provider=None
    result=dict(status='SOURCE_CHECK_NOT_DISPATCHED',model_calls=0,Y_changed=False,training=False,
        archive_absence_proven=False,claim_truth_verified=False,legal_ownership_verified=False,
        transport_independently_authenticated=False)
    try:
        client=(http_client_factory(root) if http_client_factory is not None else
            IsolatedArchiveHTTPClient(executor=DeferredRecordingExecutor(root/'archive_wire')))
        recorder=ResponseRecorder(client,root/'responses',max_requests=2)
        provider=ArchivedPublisherVerifier(request,gateway,budget,client=recorder,max_requests=2,
            per_request_timeout=10,max_body_bytes=524288,enable_yc_profiles=True)
        candidate=provider.verify_discovered_url(ResearchRequest('product','Read original historical profile',company.company_id),url)
        if candidate is None:
            result['status']='SOURCE_CHECK_STOPPED' if budget.stopped else 'PROFILE_CONTEXT_UNKNOWN'
        else:
            fact,error=gateway.admit(candidate)
            if error is not None or fact is None or candidate.topic!=YC_PROFILE_TOPIC:raise ValueError('PROFILE_GATE_REJECTED')
            rows=recorder.entries()
            if len(rows)!=2:raise ValueError('TWO_RECORDED_RESPONSES_REQUIRED')
            pending=root/'responses'/'manifest.pending.json';final=root/'responses'/'manifest.json'
            _write(pending,dict(version=1,responses=rows));sha=hashlib.sha256(pending.read_bytes()).hexdigest()
            sealed=dict(manifest_path=str(pending.resolve()),trusted_manifest_sha256=sha,original_url=url)
            replay,record,receipt=load_sealed_profile_bundle(request=request,**sealed)
            replay_fact,rejection=TemporalGateway(request,[record]).admit(replay)
            if rejection is not None or replay_fact is None or replay_fact.fact_id!=fact.fact_id or replay_fact.content_sha256!=fact.content_sha256:
                raise ValueError('SEALED_PROFILE_REPRODUCTION_MISMATCH')
            sealed['manifest_path']=str(final.resolve())
            _write(root/'profile_receipt.json',receipt)
            pending_options=root/'workflow_options.pending.json'
            _write(pending_options,dict(verify_publishers=True,enable_yc_profiles=True,sealed_profile_bundle=sealed))
            budget.check()
            pending.rename(final)
            pending_options.rename(root/'workflow_options.json')
            result.update(status='PROFILE_CONTEXT_ADMITTED_AND_REPRODUCED',fact_id=fact.fact_id,
                source_id=fact.source_id,context_sha256=fact.content_sha256,context_chars=len(fact.text),
                available_by=fact.availability_upper_bound.isoformat(),manifest_sha256=sha,
                workflow_options_file=str((root/'workflow_options.json').resolve()),local_reproduction_gets=receipt['local_replay_gets'])
    except BudgetStopped as exc:
        budget.stop(str(exc));result.update(status='SOURCE_CHECK_STOPPED',error_type=type(exc).__name__)
    except Exception as exc:
        result.update(status='SOURCE_CHECK_FAILED',error_type=type(exc).__name__)
    finally:
        if provider is not None:_write(root/'source_diagnostics.json',dict(attempts=provider.attempts,receipts=provider.receipts))
        result.update(logical_budget=budget.snapshot(),stop_reason=budget.stop_reason if budget.stopped else None,
            recorded_source_attempts=len(list((root/'responses').glob('response_*.attempt.json'))),
            completed_responses=len(recorder.entries()) if recorder else 0)
        _write(root/'acquisition_result.json',result)
    return result

def _pairs(items):
    out={}
    for key,value in items:
        if key in out:raise ValueError('DUPLICATE_CONFIG_KEY')
        out[key]=value
    return out

def _reject_constant(_):raise ValueError('NONFINITE_CONFIG_VALUE')

def main(argv=None):
    parser=argparse.ArgumentParser(description='Acquire one original pre-cutoff profile; no model calls or retries.')
    parser.add_argument('--config',required=True);parser.add_argument('--output-dir',required=True)
    parser.add_argument('--approve-source-http',action='store_true');args=parser.parse_args(argv)
    if not args.approve_source_http:
        print('APPROVAL_REQUIRED: no output, HTTP, auth or model action taken.');return 2
    try:
        with Path(args.config).open('rb') as stream:raw=stream.read(16385)
        if len(raw)>16384:raise ValueError('BOUNDED_CONFIG_REQUIRED')
        config=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_pairs,parse_constant=_reject_constant)
        validate_acquisition_config(config)
        result=acquire_profile(config=config,output_dir=args.output_dir,approved=True)
    except Exception:
        print('REJECTED: invalid config/output or acquisition could not be saved.');return 1
    print(json.dumps(result))
    return 0 if result['status']=='PROFILE_CONTEXT_ADMITTED_AND_REPRODUCED' else 1

if __name__=='__main__':raise SystemExit(main())
