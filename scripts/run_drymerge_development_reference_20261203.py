"""One-shot exposed DryMerge development reference; not a held-out retest."""
from dataclasses import asdict
from datetime import datetime,timezone,timedelta
import hashlib,json,time
from pathlib import Path
from types import SimpleNamespace
from closed_loop.fresh_phase_gate import approved_fresh_phase
from closed_loop.automated_review_gate import BASE,inside
from closed_loop.quality_dispatch_gate import canonical_sha
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.automated_reference import DraftReference,BlindReferenceAudit,draft_prompt,audit_prompt,validate_audit
from closed_loop.ai_reference_validation import validate_reference
from closed_loop.guards import CallBudget
from closed_loop.native_support import NativeBinding,get_llm,HumanMessage
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.package_workflow import _forbidden_env_present,_verify_subscription_auth
EXE=r"C:\Users\user1\.local\bin\claude.exe"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):
    with p.open('x',encoding='utf-8') as f:json.dump(o,f,indent=2,ensure_ascii=False);f.write('\n')
def main():
    root=Path(__file__).resolve().parents[1]
    protocol,ledger=approved_fresh_phase(root,BASE+'protocol_fresh_retest_v6.json',BASE+'protocol_fresh_retest_v6_freeze.json')
    binding=json.loads(inside(root,BASE+'drymerge_development_reference_bindings_20261203.json').read_text(encoding='utf-8'))
    if binding['protocol_sha256']!=canonical_sha(protocol):raise ValueError('PROTOCOL_BINDING')
    for rel,expected in binding['code_sha256'].items():
        if sha(inside(root,rel))!=expected:raise ValueError('CODE_BINDING_CHANGED')
    factpath=inside(root,binding['fact_path'])
    if sha(factpath)!=binding['fact_sha256']:raise ValueError('FACT_BINDING_CHANGED')
    fact=json.loads(factpath.read_text(encoding='utf-8'))
    if hashlib.sha256(fact['text'].encode()).hexdigest()!=fact['content_sha256']:raise ValueError('CONTEXT_CHANGED')
    case=dict(company_ref='drymerge',name='DryMerge',domain='www.drymerge.com')
    req=RunRequest(CompanySeed(case['company_ref'],case['name'],case['domain']),
        'Prepare source-first reference questions using only supplied historical publisher text. No evaluated report or outside knowledge.',
        datetime.fromisoformat(protocol['historical_cutoff'].replace('Z','+00:00')),'FRESH_V6_ARCHIVED_PUBLISHER_ONLY',protocol['model'],
        'fresh-source-reference-v6',datetime.now(timezone.utc)+timedelta(seconds=140),2,0,1,1)
    sources=[dict(source_id=fact['source_id'],text=fact['text'],content_sha256=fact['content_sha256'],publisher_claim_only=True)]
    out=inside(root,'results/scratch/workflow_20261130/drymerge_heading_development_20261203_001/reference')
    out.parent.mkdir(parents=True,exist_ok=True)
    questions=[dict(question_id="q"+str(i+1),question=q) for i,q in enumerate(protocol["questions"])];qids=[q["question_id"] for q in questions]
    if out.exists():raise ValueError("OUTPUT_EXISTS_NO_RETRY")
    if _forbidden_env_present() or not _verify_subscription_auth(EXE):raise ValueError("SUBSCRIPTION_AUTH_NOT_VERIFIED")
    from closed_loop.openai_backend import schema_for
    schema_for(DraftReference);schema_for(BlindReferenceAudit)
    unit="evaluator|drymerge-repaired-source-development-reference|DEV-DRYMERGE-REFERENCE-20261203-001"
    ledger.start(unit,"evaluator",2,0)
    start=time.monotonic();backends=[];end_status="FAILED"
    result=dict(case=case["company_ref"],protocol_sha256=canonical_sha(protocol),bindings_sha256=canonical_sha(binding),
        public_context_sha256=fact["content_sha256"],source_available_by=fact["availability_upper_bound"],
        source_type="ARCHIVED_YC_PUBLISHER_ASSOCIATED_VISIBLE_FIELDS",private_saved_reports_read_or_sent=False,private_repo_source_sent=False,Y_labels_read_or_sent=False,
        source_HTTP=0,human_truth_verified=False,fresh_holdout=False,development_exposed=True,original_frozen_results_unchanged=True,quality_gate_passed=False,Y_changed=False)
    try:
        out.mkdir(parents=True,exist_ok=False);write(out/"started.json",dict(unit=unit,no_report_inputs=True))
        budget=CallBudget(req)
        view=SimpleNamespace(company_id=case["company_ref"],mandate=req.mandate,as_of=req.as_of.isoformat(),fact_revision=0,argument_revision=0,qa_pairs=())
        for name,schema in (("draft",DraftReference),("audit",BlindReferenceAudit)):
            prompt=draft_prompt(sources,questions) if name=="draft" else audit_prompt(sources,questions,mechanical["payload"])
            backend=make_backend_factory(req,EXE,stream_output=True,effort="low")(budget,out/name);backend.max_process_count=1;backends.append(backend)
            with NativeBinding(backend,budget,view).activate():value=get_llm(temperature=0).with_structured_output(schema).invoke([HumanMessage(prompt)])
            raw=asdict(value);write(out/(name+"_raw.json"),raw)
            if name=="draft":mechanical=validate_reference(raw,sources,qids);write(out/"mechanical_check.json",mechanical)
            else:audit=validate_audit(raw,qids);write(out/"blind_audit_check.json",audit)
        result.update(status="AI_PUBLIC_SOURCE_REFERENCE_CROSSCHECKED" if audit["all_accepted"] else "AI_PUBLIC_REFERENCE_DISAGREEMENT_HOLD",
            answerability_counts={k:sum(a["answerability"]==k for a in mechanical["payload"]["answers"]) for k in ("ANSWERABLE","PARTIAL","UNANSWERABLE")},
            audit_verdict_counts={k:sum(i["verdict"]==k for i in audit["items"]) for k in ("ACCEPT","REJECT","UNRESOLVED")})
        end_status="COMPLETED"
    except Exception as exc:
        result.update(status="PUBLIC_REFERENCE_FAILED_SEALED_NO_RETRY",error_type=type(exc).__name__)
    finally:
        actual=sum(b.process_count for b in backends)
        ledger.end(unit,actual,0,end_status)
        result.update(actual_outer_CLI=actual,ledger_end_status=end_status,elapsed_seconds=round(time.monotonic()-start,3),charged_usage=ledger.usage())
        if out.exists():write(out/"receipt.json",result)
        print(json.dumps(result))
    return 0 if end_status=="COMPLETED" else 1
if __name__=="__main__":raise SystemExit(main())
