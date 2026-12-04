"""Bounded discovery -> independent archive verification -> research/debate entry.

Caller verifies existing CLI authentication/billing. No implicit network/model
clients, credentials, training inputs, or outcome labels are constructed here.
"""
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
import json
import hashlib
import time

from .agent_prompts import prompt_fingerprint
from .source_inventory import local_source_inventory
from .source_hints import validate_source_hints
from .sealed_warc_bundle import load_sealed_warc_bundle, validate_sealed_warc_config
from .sealed_profile_config import validate_sealed_profile_config
from .sealed_profile_bundle import load_sealed_profile_bundle
from .yc_profile_payload import load_sealed_profile_payload
from .analysis_acceptance import gate_analysis
from .archive_transport import ArchivedWebsiteProvider
from .archived_publisher import ArchivedPublisherVerifier
from .archived_repository import ArchivedLinkedRepositoryVerifier, RepositoryAssociation
from .discovered_package import DiscoveredPackageVerifier
from .commoncrawl_website import CommonCrawlWebsiteVerifier
from .commoncrawl_request import build_index_request, build_record_request
from .contracts import RunRequest, CompanySeed, digest
from .discovered_research import DiscoveredResearchProvider
from .guards import BudgetStopped, CallBudget, TemporalGateway
from .model_lead import ModelLead
from .native_committee import NativeConfig, NativeDialecticCommittee
from .progressive_committee import ProgressiveCommittee
from .runtime import ClosedLoopRuntime
from .single_analyst import SingleAnalystBaseline
from .thesis_synthesis import ThesisSynthesizer

_NORMAL_STOPS={'EVIDENCE_REVIEW_COMPLETE','NO_NEW_EVIDENCE','RESEARCH_PASS_CAP','NO_RESEARCH_TASKS','NO_ADMITTED_FACTS'}

def execute_discovery_run(*,request,output_dir,backend_factory,discovery_factory,http_client,
                          approved=False,domain_anchors=None,check_argument_support=True,max_sources=2,verify_publishers=False,
                          max_specialists=2,publisher_max_body_bytes=262144,preliminary_screen=False,
                          verify_packages=False,registry_http_client=None,sealed_warc_bundle=None,
                          verify_commoncrawl=False,commoncrawl_http_client=None,commoncrawl_collection=None,verify_linked_repositories=False,enable_yc_profiles=False,sealed_profile_bundle=None,sealed_profile_payload_bundle=None,seed_official_root=False):
    """One exclusive bounded run; no retry, fallback, scheduler or resume.

    Search reservations count managed discovery invocations plus direct archive
    requests; managed internal HTTP/inference counts remain unknown.
    """
    execution_started=time.monotonic()
    if approved is not True:raise PermissionError('explicit existing-agent usage approval required')
    if not isinstance(request,RunRequest):raise ValueError('explicit validated request required')
    if request.as_of.astimezone(timezone.utc).isoformat()!='2024-04-04T23:59:59+00:00':
        raise ValueError('project historical cutoff required')
    remaining=(request.deadline-datetime.now(timezone.utc)).total_seconds()
    if (not 0<remaining<=1800 or not 1<=request.max_model_calls<=24 or
        not 1<=request.max_search_calls<=12 or request.concurrency!=1 or
        not 1<=request.max_research_passes<=2):raise ValueError('bounded discovery request required')
    if type(max_specialists) is not int or not 1<=max_specialists<=2:
        raise ValueError('max_specialists must be 1..2')
    if type(publisher_max_body_bytes) is not int or not 128<=publisher_max_body_bytes<=1048576:
        raise ValueError('publisher body bound must be 128..1048576 bytes')
    if type(verify_packages) is not bool:raise ValueError('explicit package-verification boolean required')
    if verify_packages and not callable(getattr(registry_http_client,'get',None)):
        raise ValueError('explicit registry HTTP client required for package verification')
    if not verify_packages and registry_http_client is not None:
        raise ValueError('registry client requires explicit package-verification opt-in')
    if type(verify_linked_repositories) is not bool:
        raise ValueError('explicit linked-repository verification boolean required')
    if type(verify_commoncrawl) is not bool:
        raise ValueError('explicit Common Crawl verification boolean required')
    if verify_commoncrawl:
        build_index_request('https://'+request.company.domain+'/',commoncrawl_collection)
        if not all(callable(getattr(commoncrawl_http_client,name,None))
                   for name in ('fetch_index','fetch_record')):
            raise ValueError('explicit Common Crawl client required')
    elif commoncrawl_http_client is not None or commoncrawl_collection is not None:
        raise ValueError('Common Crawl options require explicit opt-in')
    if type(verify_publishers) is not bool:raise ValueError('explicit publisher-verification boolean required')
    if type(enable_yc_profiles) is not bool:raise ValueError('explicit YC profile boolean required')
    if enable_yc_profiles and not verify_publishers:raise ValueError('YC profile requires publisher opt-in')
    if type(preliminary_screen) is not bool:raise ValueError('explicit preliminary-screen boolean required')
    if type(check_argument_support) is not bool:raise ValueError('explicit support boolean required')
    if type(seed_official_root) is not bool:raise ValueError('explicit official-root seed boolean required')
    if type(max_sources) is not int or not 1<=max_sources<=3:raise ValueError('max_sources must be 1..3')
    if not callable(backend_factory) or not callable(discovery_factory) or not callable(getattr(http_client,'get',None)):
        raise ValueError('explicit backend, discovery and HTTP implementations required')
    anchors=dict(domain_anchors) if domain_anchors is not None else {request.company.company_id:request.company.domain}
    for subject,domain in anchors.items():CompanySeed(subject,subject,domain)
    if anchors.get(request.company.company_id)!=request.company.domain:
        raise ValueError('run company anchor must match seed')
    bundle_config=validate_sealed_warc_config(sealed_warc_bundle)
    visible_profile_config=validate_sealed_profile_config(sealed_profile_bundle)
    payload_profile_config=validate_sealed_profile_config(sealed_profile_payload_bundle)
    if visible_profile_config is not None and payload_profile_config is not None:raise ValueError('one bootstrap kind required')
    profile_config=visible_profile_config if visible_profile_config is not None else payload_profile_config
    if profile_config is not None and not enable_yc_profiles:raise ValueError('sealed profile requires opt-in')
    if profile_config is not None and bundle_config is not None:raise ValueError('one bootstrap kind required')
    if verify_linked_repositories and bundle_config is None:
        raise ValueError('linked repository verification requires explicit sealed WARC bridge')
    bootstrap=None;bootstrap_hints=[];bootstrap_hint_rejections=0
    if bundle_config is not None or profile_config is not None:
        bootstrap=(load_sealed_warc_bundle(request=request,**bundle_config) if bundle_config is not None
                   else (load_sealed_profile_payload(request=request,**profile_config) if payload_profile_config is not None
                         else load_sealed_profile_bundle(request=request,**profile_config)))
        fact,error=TemporalGateway(request,[bootstrap[1]]).admit(bootstrap[0])
        if error is not None or fact is None:raise ValueError('sealed bootstrap source not admitted')
        for hint in bootstrap[2]['observed_link_hints']:
            try:
                validated=validate_source_hints([hint],company_id=request.company.company_id,
                    domain=request.company.domain,source_id=fact.source_id,
                    observed_at=fact.availability_upper_bound)
                bootstrap_hints.extend(validated)
            except ValueError:
                bootstrap_hint_rejections+=1

    root=Path(output_dir);root.mkdir(parents=True,exist_ok=False)
    def save(name,value):
        (root/name).write_text(json.dumps(value,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    code_names=('discovery_runner.py','discovery_workflow.py','discovered_research.py','web_discovery.py','archive_transport.py',
        'ragas_faithfulness.py','evidence_checked_committee.py','native_committee.py','model_lead.py',
        'source_process_errors.py','archive_process.py','archive_worker.py','agent_prompts.py','cli_backend.py','cli_stream.py','openai_backend.py','cli_limits.py','thesis_synthesis.py','evidence_gap_triage.py','archived_publisher.py','yc_profile_context.py','yc_profile_sections.py','yc_profile_payload.py','runtime.py','guards.py','contracts.py','native_support.py','model_identity.py',
        'sealed_warc_bundle.py','sealed_profile_config.py','sealed_profile_bundle.py','sealed_archive_replay.py','commoncrawl_index.py','commoncrawl_record.py',
        'archived_repository.py','source_hints.py','historical_links.py','commoncrawl_website.py','commoncrawl_request.py','commoncrawl_transport.py','commoncrawl_worker.py',
        'progressive_committee.py','single_analyst.py','discovered_package.py','package_registry.py','package_source.py','npm_source.py','npm_names.py','registry_process.py','registry_worker.py')
    plan=dict(company=asdict(request.company),mandate=request.mandate,as_of=request.as_of.isoformat(),
        model=request.model_version,source_policy=request.source_policy,prompt_version=request.prompt_version,
        prompt_bundle_sha256=prompt_fingerprint(),
        local_package_source_sha256=local_source_inventory(),
        component_sha256={name:digest(Path(__file__).with_name(name).read_text(encoding='utf-8')) for name in code_names},
        domain_anchors=anchors,deadline=request.deadline.isoformat(),max_model_calls=request.max_model_calls,
        max_search_reservations=request.max_search_calls,max_research_passes=request.max_research_passes,
        max_sources=max_sources,argument_support_check_enabled=check_argument_support,official_root_seed_enabled=seed_official_root,
        commoncrawl_verification_enabled=verify_commoncrawl,commoncrawl_collection=commoncrawl_collection,
        linked_repository_verification_enabled=verify_linked_repositories,
        linked_repository_targets=([item['repository_url'] for item in bootstrap[2]['observed_repository_links']] if bootstrap and verify_linked_repositories else []),
        publisher_verification_enabled=verify_publishers,yc_profile_context_enabled=enable_yc_profiles,yc_profile_payload_context_enabled=payload_profile_config is not None,package_verification_enabled=verify_packages,max_specialists=max_specialists,
        publisher_max_body_bytes=publisher_max_body_bytes,
        preliminary_screen_enabled=preliminary_screen,
        analysis_strategy='baseline_first' if preliminary_screen else 'full_committee',
        resource_units='Search=managed discovery invocation OR direct archive/registry HTTP attempt; model=outer dispatch reservation. Managed internal HTTP/inferences UNKNOWN.',
        historical_domain_ownership_independently_proven=False,Y_read=False,training=False)
    if bootstrap is not None:
        plan['status']='SOURCE_ADMITTED_BEFORE_MODEL_CONSTRUCTION'
        plan['bootstrap_observed_link_hint_count']=len(bootstrap_hints)
        plan['bootstrap_rejected_link_hint_count']=bootstrap_hint_rejections
        plan['sealed_profile_bootstrap' if profile_config is not None else 'sealed_warc_bootstrap']=dict(input_sha256=bootstrap[2]['bundle_input_sha256'],
            source_id=bootstrap[0].source_id,fact_id=fact.fact_id,
            availability_upper_bound=fact.availability_upper_bound.isoformat(),
            transport_independently_authenticated=False)
        if profile_config is not None:plan['sealed_profile_bootstrap']['source_format']='CAPTURED_PUBLISHER_DATA' if payload_profile_config is not None else 'VISIBLE_PROFILE_PROSE'
    plan['fingerprint']=digest(json.dumps(plan,sort_keys=True));save('plan.json',plan)
    if bootstrap is not None:save('sealed_profile_receipt.json' if profile_config is not None else 'sealed_warc_receipt.json',bootstrap[2])
    budget=CallBudget(request);gateway=TemporalGateway(request,[bootstrap[1]] if bootstrap else [])
    class RecordingHTTP:
        def __init__(self,client,prefix):self.count=0;self.client=client;self.prefix=prefix
        def get(self,url,timeout,max_bytes,check_deadline=lambda:None):
            self.count+=1
            name=f'{self.prefix}_http_{self.count:03d}'
            attempt=dict(status='DISPATCHING',url=url,timeout_seconds=timeout,max_bytes=max_bytes)
            save(name+'.attempt.json',attempt)
            try:
                response=self.client.get(url,timeout,max_bytes,check_deadline=check_deadline)
                if len(response.body)>max_bytes:raise ValueError('oversized HTTP response')
            except Exception as exc:
                attempt.update(status='FAILED',error_type=type(exc).__name__)
                try:save(name+'.attempt.json',attempt)
                except OSError:pass  # Keep original exception and prior dispatch intent.
                raise
            attempt.update(status='COMPLETED',http_status=response.status)
            save(name+'.attempt.json',attempt)
            (root/(name+'.body')).write_bytes(response.body)
            save(name+'.json',dict(url=response.url,status=response.status,headers=response.headers,
                body_sha256=hashlib.sha256(response.body).hexdigest()))
            return response
    class RecordingCommonCrawlHTTP:
        def __init__(self,client):self.client=client;self.count=0
        def _fetch(self,kind,argument,collection,*,timeout,check_deadline):
            url,headers=(build_index_request(argument,collection) if kind=='index'
                         else build_record_request(argument,collection))
            self.count+=1
            name=f'commoncrawl_http_{self.count:03d}'
            attempt=dict(status='DISPATCHING',kind=kind,url=url,headers=headers,
                         timeout_seconds=timeout)
            save(name+'.attempt.json',attempt)
            try:
                method=self.client.fetch_index if kind=='index' else self.client.fetch_record
                response=method(argument,collection,timeout=timeout,check_deadline=check_deadline)
                limit=65536 if kind=='index' else argument.length
                if len(response.body)>limit:raise ValueError('oversized Common Crawl response')
            except Exception as exc:
                attempt.update(status='FAILED',error_type=type(exc).__name__)
                try:save(name+'.attempt.json',attempt)
                except OSError:pass
                raise
            attempt.update(status='COMPLETED',http_status=response.status)
            save(name+'.attempt.json',attempt)
            (root/(name+'.body')).write_bytes(response.body)
            save(name+'.json',dict(url=response.url,status=response.status,headers=response.headers,
                                  body_sha256=hashlib.sha256(response.body).hexdigest()))
            return response
        def fetch_index(self,*args,**kwargs):return self._fetch('index',*args,**kwargs)
        def fetch_record(self,*args,**kwargs):return self._fetch('record',*args,**kwargs)
    cc_recording=RecordingCommonCrawlHTTP(commoncrawl_http_client) if verify_commoncrawl else None
    cc_verifier=(CommonCrawlWebsiteVerifier(request,gateway,budget,cc_recording,
        collection=commoncrawl_collection,max_requests=request.max_search_calls) if verify_commoncrawl else None)
    recording=RecordingHTTP(http_client,'archive')
    registry_recording=RecordingHTTP(registry_http_client,'registry') if verify_packages else None
    archive=ArchivedWebsiteProvider(request,gateway,budget,client=recording,domain_anchors=anchors,
                                    max_requests=request.max_search_calls)
    publisher=ArchivedPublisherVerifier(request,gateway,budget,client=recording,domain_anchors=anchors,
        max_requests=request.max_search_calls,max_body_bytes=publisher_max_body_bytes,enable_yc_profiles=enable_yc_profiles) if verify_publishers else None
    associations=(tuple(RepositoryAssociation(bootstrap[0],item['repository_url'],
        datetime.fromisoformat(item['observed_at']),item['html_sha256'])
        for item in bootstrap[2]['observed_repository_links']) if verify_linked_repositories else ())
    repository=(ArchivedLinkedRepositoryVerifier(request,gateway,budget,associations,client=recording,
        domain_anchors=anchors,max_requests=request.max_search_calls,
        max_body_bytes=publisher_max_body_bytes) if associations else None)
    agents=[];backend=None;provider=None;proposal=None;committee=None;package=None
    try:
        backend=backend_factory(budget,root)
        if getattr(backend,'call_budget',budget) is not budget:raise ValueError('backend budget mismatch')
        def factory(task):
            agent=discovery_factory(task,budget,root);agents.append(agent);return agent
        if verify_packages:
            package=DiscoveredPackageVerifier(request,gateway,budget,registry_recording,root/'registry_verification')
        provider=DiscoveredResearchProvider(request,gateway,budget,factory,archive,max_sources=max_sources,publisher_verifier=publisher,package_verifier=package,commoncrawl_verifier=cc_verifier,
            initial_hint_source=(bootstrap[0],tuple(bootstrap_hints)) if bootstrap else None,
            repository_verifier=repository,seed_official_root=seed_official_root)
        committee=NativeDialecticCommittee(backend,budget,NativeConfig(selection_policy='balanced_per_side'))
        if check_argument_support:
            from .evidence_checked_committee import EvidenceCheckedCommittee
            from .ragas_faithfulness import RagasFaithfulnessChecker
            from .evidence_gap_triage import EvidenceGapTriage
            committee=EvidenceCheckedCommittee(committee,RagasFaithfulnessChecker(backend,budget),budget,
                gap_triage=EvidenceGapTriage(backend,budget))
        if preliminary_screen is True:
            committee=ProgressiveCommittee(SingleAnalystBaseline(backend,budget),committee,budget)
        runtime=ClosedLoopRuntime(request,gateway,budget,ModelLead(backend,budget,max_specialists=max_specialists),committee,provider,
                                  thesis=ThesisSynthesizer(backend,budget))
        proposal=runtime.run(initial_candidates=(bootstrap[0],)) if bootstrap else runtime.run()
        save('proposal.json',proposal)
        packet={key:proposal[key] for key in ('decision','rationale','admitted_fact_ids','essential_gaps','thesis')}
        acceptance=gate_analysis(packet,plan['fingerprint'])
        result=dict(proposal)
        result.update(status='DISCOVERY_RUNTIME_EXECUTED' if proposal['stop_reason'] in _NORMAL_STOPS else 'DISCOVERY_RUNTIME_STOPPED',
                      proposed_decision=proposal['decision'],decision=acceptance['decision'],acceptance=acceptance)
        if proposal['decision'] in ('INVEST','PASS') and acceptance['decision']=='MORE_DILIGENCE':
            result.update(proposed_thesis=proposal['thesis'],thesis=None,proposed_rationale=proposal['rationale'],
                rationale='Final source-bound analysis review is pending.',
                essential_gaps=list(dict.fromkeys([*proposal['essential_gaps'],'final_analysis_review'])))
    except BudgetStopped as exc:
        budget.stop(str(exc))
        result=dict(status='DISCOVERY_RUNTIME_STOPPED',decision='MORE_DILIGENCE',stop_reason=budget.stop_reason)
    except Exception as exc:
        budget.stop('DISCOVERY_RUN_FAILED')
        result=dict(status='DISCOVERY_RUNTIME_FAILED',decision='MORE_DILIGENCE',
                    stop_reason=budget.stop_reason,error_type=type(exc).__name__)
    result.update(elapsed_seconds=round(time.monotonic()-execution_started,3),
        logical_call_budget=budget.snapshot(),direct_archive_http_attempts=recording.count,
        direct_registry_http_attempts=registry_recording.count if registry_recording else 0,
        direct_commoncrawl_http_attempts=cc_recording.count if cc_recording else 0,
        direct_source_http_attempts=recording.count+(registry_recording.count if registry_recording else 0)+(cc_recording.count if cc_recording else 0),
        managed_discovery_process_attempts=(sum(a.process_count for a in agents)
            if all(type(getattr(a,'process_count',None)) is int for a in agents) else None),
        backend_process_attempts=getattr(backend,'process_count',None),managed_internal_http='UNKNOWN',
        internal_inference_requests='UNKNOWN',invoice='UNKNOWN',Y_changed=False,training_run=False,
        semantic_support_certified=False,predictive_accuracy_evaluated=False)
    if bootstrap is not None:
        result['sealed_profile_bootstrap_fact_ids' if profile_config is not None else 'sealed_warc_bootstrap_fact_ids']=[fact.fact_id]
        if profile_config is not None:
            result['bootstrap_local_replay_gets']=bootstrap[2]['local_replay_gets']
            result['bootstrap_source_format']='CAPTURED_PUBLISHER_DATA' if payload_profile_config is not None else 'VISIBLE_PROFILE_PROSE'
    save('committee_trace.json',list(getattr(committee,'last_trace',())))
    save('model_calls.json',list(getattr(committee,'last_calls',())))
    result['committee_trace_file']='committee_trace.json'
    save('provider_trace.json',provider.trace if provider else [])
    save('archive_receipts.json',archive.receipts);save('archive_attempts.json',archive.attempts)
    save('publisher_receipts.json',publisher.receipts if publisher else [])
    save('publisher_attempts.json',publisher.attempts if publisher else [])
    save('registry_receipts.json',package.receipts if package else [])
    save('registry_trace.json',package.trace if package else [])
    save('linked_repository_receipts.json',repository.receipts if repository else [])
    save('linked_repository_attempts.json',repository.attempts if repository else [])
    save('commoncrawl_receipts.json',cc_verifier.receipts if cc_verifier else [])
    save('commoncrawl_attempts.json',cc_verifier.attempts if cc_verifier else [])
    save('commoncrawl_holds.json',cc_verifier.holds if cc_verifier else [])
    save('result.json',result)
    return result
