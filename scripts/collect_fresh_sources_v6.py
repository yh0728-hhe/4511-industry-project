"""One-shot source-only fresh phase. No models/auth, retry or current-page fallback."""
import json
from dataclasses import asdict
from datetime import datetime,timedelta,timezone
from pathlib import Path
from closed_loop.fresh_phase_gate import approved_fresh_phase
from closed_loop.contracts import CompanySeed,RunRequest,ResearchRequest
from closed_loop.guards import CallBudget,TemporalGateway
from closed_loop.archived_publisher import ArchivedPublisherVerifier
from closed_loop.archive_process import IsolatedArchiveHTTPClient
from closed_loop.archive_transport import ArchivedWebsiteProvider
from closed_loop.profile_response_recorder import ResponseRecorder
from closed_loop.discovery_workflow import DeferredRecordingExecutor

BASE='coordination/quality_20261130/'
OUTPUT='results/scratch/workflow_20261130/fresh_retest_v6_20261203_001/sources'
def write(path,value):
    with path.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,default=str);f.write('\n')

def collect(root,client_factory=None):
    root=Path(root).resolve()
    protocol,ledger=approved_fresh_phase(root,BASE+'protocol_fresh_retest_v6.json',BASE+'protocol_fresh_retest_v6_freeze.json')
    roster=json.loads((root/BASE/'fresh_retest_case_manifest_20261202.json').read_text(encoding='utf-8'))
    output=root/OUTPUT;output.mkdir(parents=True,exist_ok=False)
    blocked=False;results=[]
    for case in roster['cases']:
        for i,url in enumerate([case['original_declared_url'],case['yc_url']]):
            row=dict(company_ref=case['company_ref'],original_url=url,status='NOT_ATTEMPTED',source_count=0,actual_http=0)
            if blocked:
                row['status']='SKIPPED_ARCHIVE_HOST_RESTRICTED';results.append(row);continue
            folder=output/(case['company_ref']+'-'+str(i));folder.mkdir()
            unit='retrieval|'+case['company_ref']+'-source-'+str(i)+'|'+protocol['protocol_id']
            ledger.start(unit,'retrieval',0,2)
            recorder=None;provider=None;state='FAILED'
            try:
                company=CompanySeed(case['company_ref'],case['name'],case['domain'])
                request=RunRequest(company,'Original historical source acquisition only; no outcome evidence.',datetime.fromisoformat(protocol['historical_cutoff'].replace('Z','+00:00')),'fresh-v6-original-sources','NO_MODEL','fresh-v6-source-only',datetime.now(timezone.utc)+timedelta(seconds=30),0,2,1,1)
                budget=CallBudget(request);gateway=TemporalGateway(request,[])
                inner=client_factory(folder) if client_factory else IsolatedArchiveHTTPClient(executor=DeferredRecordingExecutor(folder/'wire'))
                recorder=ResponseRecorder(inner,folder/'responses',max_requests=2)
                options=dict(client=recorder,max_requests=2,per_request_timeout=10,max_body_bytes=524288)
                provider=(ArchivedWebsiteProvider(request,gateway,budget,**options) if i==0 else ArchivedPublisherVerifier(request,gateway,budget,enable_yc_profiles=True,**options))
                candidate=provider.verify_discovered_url(ResearchRequest('product','Read original historical source',company.company_id),url)
                if candidate is None:
                    row['status']='SOURCE_UNAVAILABLE_OR_REJECTED'
                else:
                    fact,error=gateway.admit(candidate)
                    if fact is None or error is not None:raise ValueError('SOURCE_GATE_REJECTED')
                    write(folder/'candidate.json',asdict(candidate));write(folder/'fact.json',asdict(fact))
                    row.update(status='HISTORICAL_SOURCE_ADMITTED',source_count=1,fact_id=fact.fact_id,context_sha256=fact.content_sha256)
                state='COMPLETED'
            except Exception as exc:
                row.update(status='SOURCE_ATTEMPT_FAILED',error_type=type(exc).__name__)
            finally:
                attempts=list((folder/'responses').glob('response_*.attempt.json'))
                row['actual_http']=len(attempts)
                entries=recorder.entries() if recorder else []
                write(folder/'response_manifest.json',dict(responses=entries))
                if provider:write(folder/'diagnostics.json',dict(attempts=provider.attempts,receipts=provider.receipts))
                restricted=any(e.get('status') in (403,429) for e in entries)
                if restricted:blocked=True;row['archive_host_restricted']=True
                ledger.end(unit,0,len(attempts),state)
                write(folder/'result.json',row);results.append(row)
    receipt=dict(status='SOURCE_PHASE_COMPLETED_NO_MODEL',results=results,charged_usage=ledger.usage(),archive_host_restricted=blocked,quality_gate_passed=False,new_model_calls=0)
    write(output/'receipt.json',receipt)
    return receipt

if __name__=='__main__':
    print(json.dumps(collect(Path(__file__).resolve().parents[1]),indent=2))
