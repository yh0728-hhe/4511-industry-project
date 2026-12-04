"""One-shot fixed-evidence fresh comparison; no references in report prompts."""
import argparse,json,hashlib,time
from pathlib import Path
from datetime import datetime,timedelta,timezone
from closed_loop.fresh_phase_gate import approved_fresh_phase
from closed_loop.automated_review_gate import BASE,inside
from closed_loop.quality_dispatch_gate import canonical_sha
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.agent_prompts import VERSION
from closed_loop.sealed_profile_bundle import load_sealed_profile_bundle
from closed_loop.guards import TemporalGateway
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.paired_evaluation import execute_verified_evidence_pair,execute_no_evidence_pair
from closed_loop.package_workflow import _forbidden_env_present,_verify_subscription_auth
EXE=r"C:\Users\user1\.local\bin\claude.exe"
ROOT='results/scratch/workflow_20261130/fresh_retest_v6_20261203_001/'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    with p.open('x',encoding='utf-8') as f:json.dump(v,f,indent=2,default=str);f.write('\n')
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--case',choices=['marr-labs','drymerge'],required=True);args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    protocol,ledger=approved_fresh_phase(root,BASE+'protocol_fresh_retest_v6.json',BASE+'protocol_fresh_retest_v6_freeze.json')
    binding=json.loads(inside(root,BASE+'fresh_pair_v6_bindings.json').read_text())
    if canonical_sha(protocol)!=binding['protocol_sha256']:raise ValueError('PROTOCOL_CHANGED')
    for rel,expected in binding['files_sha256'].items():
        if sha(inside(root,rel))!=expected:raise ValueError('FROZEN_FILE_CHANGED')
    case=next(c for c in binding['cases'] if c['company_ref']==args.case)
    req=RunRequest(CompanySeed(case['company_ref'],case['name'],case['domain']),
        'Assess a seed-stage software investment using only admitted historical evidence; preserve uncertainty and identify decision-changing next checks.',
        datetime.fromisoformat(protocol['historical_cutoff'].replace('Z','+00:00')),'FRESH_BOUND_SOURCES_NO_RETRIEVAL',protocol['model'],VERSION,
        datetime.now(timezone.utc)+timedelta(seconds=480),16,0,1,1)
    out=inside(root,ROOT+args.case+'/compare')
    if out.exists():raise ValueError('OUTPUT_EXISTS_NO_RETRY')
    out.parent.mkdir(parents=True,exist_ok=True)
    pairs=()
    if args.case=='marr-labs':
        options=case['sealed_profile_bundle']
        candidate,record,proof=load_sealed_profile_bundle(request=req,**options)
        fact,error=TemporalGateway(req,[record]).admit(candidate)
        if fact is None or error or fact.fact_id!=case['fact_id'] or fact.content_sha256!=case['context_sha256']:raise ValueError('SOURCE_REPLAY_CHANGED')
        pairs=((candidate,record),)
        reference=json.loads(inside(root,case['reference_receipt']).read_text())
        if reference['status']!='AI_PUBLIC_SOURCE_REFERENCE_CROSSCHECKED':raise ValueError('REFERENCE_NOT_CROSSCHECKED')
        if _forbidden_env_present() or not _verify_subscription_auth(EXE):raise ValueError('AUTH_NOT_VERIFIED')
    unit='pair|'+args.case+'|'+protocol['protocol_id'];reserved=16 if pairs else 0
    if reserved:ledger.start(unit,'pair',reserved,0)
    actual=0;backends=[];state='FAILED';start=time.monotonic()
    receipt=dict(case=args.case,protocol_sha256=canonical_sha(protocol),binding_sha256=canonical_sha(binding),reference_answers_in_report_inputs=False,source_count=len(pairs),source_HTTP=0,quality_gate_passed=False,human_truth_verified=False,retries=False)
    try:
        order=tuple('committee' if a=='workflow' else a for a in case['arm_order'])
        if pairs:
            def factory(budget,folder):
                backend=make_backend_factory(req,EXE,stream_output=True,effort='low')(budget,folder);backends.append(backend);return backend
            result=execute_verified_evidence_pair(request=req,source_items=pairs,output_dir=out,backend_factory=factory,approved=True,arm_order=order)
        else:result=execute_no_evidence_pair(request=req,output_dir=out,approved=True,arm_order=order)
        actual=result.get('cli_process_attempts') or 0
        receipt.update(status=result['status'],arm_statuses=[dict(arm=a['arm'],status=a['status']) for a in result['arms']],same_evidence=len({a['evidence_sha256'] for a in result['arms']})==1)
        if pairs and any(a['status']!='EXECUTED_REVIEW_PENDING' for a in result['arms']):raise RuntimeError('ARM_FAILED_NO_RETRY')
        state='COMPLETED'
    except Exception as exc:receipt.update(status='PAIR_FAILED_SEALED_NO_RETRY',error_type=type(exc).__name__)
    finally:
        actual=max(actual,sum(b.process_count for b in backends))
        if reserved:ledger.end(unit,actual,0,state)
        receipt.update(actual_outer_CLI=actual,ledger_status=state,seconds=round(time.monotonic()-start,3),charged_usage=ledger.usage())
        if out.exists():write(out/'fresh_receipt.json',receipt)
        print(json.dumps(receipt))
    return 0 if state=='COMPLETED' else 1
if __name__=='__main__':raise SystemExit(main())
