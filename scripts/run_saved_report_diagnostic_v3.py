"""One-shot Ragas diagnosis of immutable saved output; no analysis replay."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone,timedelta
import hashlib
import json
from pathlib import Path
import time
from closed_loop.revision_campaign import revision_campaign,require_report_transfer_approval,verify_progress_checkpoint
from closed_loop.automated_review_gate import BASE,inside
from closed_loop.quality_dispatch_gate import canonical_sha
from closed_loop.saved_report_audit import report_bundles
from closed_loop.heldout_bindings import bound_sources
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.agent_prompts import VERSION
from closed_loop.guards import TemporalGateway,CallBudget
from closed_loop.runtime import FactStore,committee_input
from closed_loop.ragas_faithfulness import RagasFaithfulnessChecker
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.package_workflow import _forbidden_env_present,_verify_subscription_auth

PP=BASE+"protocol_saved_report_v3.json"
FP=BASE+"protocol_saved_report_v3_freeze.json"
BP=BASE+"saved_report_audit_v3_bindings_005.json"
EXE=r"C:\Users\user1\.local\bin\claude.exe"
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def main():
    parser=argparse.ArgumentParser();parser.add_argument("--arm",required=True,choices=("committee","single_analyst"));args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    budget_protocol,ledger=revision_campaign(root,BASE+"protocol_public_nli_v5.json",BASE+"protocol_public_nli_v5_freeze.json")
    parent=json.loads(inside(root,budget_protocol["parent_protocol"]["path"]).read_text(encoding="utf-8"))
    if canonical_sha(parent)!=budget_protocol["parent_protocol"]["canonical_sha256"]:raise ValueError("AUDIT_BUDGET_PARENT_CHANGED")
    protocol=json.loads(inside(root,PP).read_text(encoding="utf-8"))
    method_freeze=json.loads(inside(root,FP).read_text(encoding="utf-8"))
    if canonical_sha(protocol)!=method_freeze["canonical_sha256"] or parent["parent_protocol"]["canonical_sha256"]!=canonical_sha(protocol):
        raise ValueError("FROZEN_AUDIT_METHOD_CHANGED")
    frozen=json.loads(inside(root,BP).read_text(encoding="utf-8"))
    if frozen["protocol_sha256"]!=canonical_sha(protocol):raise ValueError("AUDIT_PROTOCOL_CHANGED")
    for rel,expected in frozen["code_sha256"].items():
        if sha(inside(root,rel))!=expected:raise ValueError("AUDIT_CODE_CHANGED")
    if frozen["campaign_budget_protocol_sha256"]!=canonical_sha(budget_protocol):raise ValueError("AUDIT_BUDGET_REVISION_CHANGED")
    verify_progress_checkpoint(root,ledger,frozen["required_progress_checkpoint"])
    require_report_transfer_approval(root,frozen["report_sha256"])
    arm=frozen["arms"][args.arm]
    report_path=inside(root,frozen["report_path"])
    if sha(report_path)!=frozen["report_sha256"]:raise ValueError("SAVED_REPORT_CHANGED")
    saved=json.loads(report_path.read_text(encoding="utf-8"))
    proposal=next(a["proposal"] for a in saved["arms"] if a["arm"]==args.arm)
    bundles=report_bundles(proposal)
    if canonical_sha(bundles)!=arm["bundle_sha256"] or len(bundles)!=2:raise ValueError("AUDIT_BUNDLES_CHANGED")
    case=frozen["source_case"]
    req=RunRequest(CompanySeed(case["company_ref"],case["name"],case["domain"]),
        "Diagnose support of every saved-report proposition using only the bound historical source. No company memory or new research.",
        datetime.fromisoformat(protocol["historical_cutoff"]),"FROZEN_SOURCE_REPORT_DIAGNOSIS_ONLY",protocol["model_binding"]["requested_alias"],VERSION,
        datetime.now(timezone.utc)+timedelta(seconds=360),6,0,1,1)
    pairs,_=bound_sources(root,case,req)
    if not pairs:raise ValueError("NO_SOURCE_ENTAILMENT_NOT_ESTIMABLE")
    gateway=TemporalGateway(req,[record for _,record in pairs]);store=FactStore()
    for candidate,record in pairs:
        fact,error=gateway.admit(candidate)
        if error or fact is None:raise ValueError("AUDIT_SOURCE_GATE_FAILED")
        store.merge([fact])
    ids=[f.fact_id for f in store.facts]
    if proposal["admitted_fact_ids"]!=ids:raise ValueError("REPORT_CITATIONS_CHANGED")
    view=committee_input(req,store,1)
    out=inside(root,arm["output_dir"])
    if out.exists():raise ValueError("OUTPUT_EXISTS_NO_RETRY")
    if _forbidden_env_present() or not _verify_subscription_auth(EXE):raise ValueError("SUBSCRIPTION_AUTH_NOT_VERIFIED")
    unit="evaluator|resonance-saved-"+args.arm+"|"+protocol["protocol_id"]
    ledger.start(unit,"evaluator",6,0)
    started=time.monotonic();backend=None;status="FAILED";checker=None;rows=[]
    receipt=dict(arm=args.arm,protocol_sha256=canonical_sha(protocol),campaign_budget_protocol_sha256=canonical_sha(budget_protocol),bindings_sha256=canonical_sha(frozen),original_report_sha256=frozen["report_sha256"],
        requested_model=req.model_version,source_HTTP=0,report_replayed=False,report_repaired=False,human_review=False,semantic_truth_verified=False,quality_gate_passed=False,Y_changed=False)
    try:
        out.mkdir(parents=True,exist_ok=False);write(out/"started.json",dict(unit=unit,retries=False))
        budget=CallBudget(req)
        backend=make_backend_factory(req,EXE,stream_output=True,effort="low")(budget,out)
        checker=RagasFaithfulnessChecker(backend,budget,max_statements_per_call=16)
        for bundle in bundles:
            question="What propositions are contained in this saved report's "+bundle["bundle_id"]+"? Transcribe what it says, not whether it is correct."
            result=checker.assess(view,question=question,response=bundle["response"],cited_fact_ids=ids)
            write(out/(bundle["bundle_id"]+"_ragas.json"),result)
            write(out/(bundle["bundle_id"]+"_trace.json"),checker.last_trace)
            rows.append(dict(bundle_id=bundle["bundle_id"],field_paths=bundle["field_paths"],response_sha256=bundle["response_sha256"],
                statement_count=len(result["judgments"]),supported=sum(j["verdict"] for j in result["judgments"]),diagnostic_entailment_rate=result["score"]))
        count=sum(r["statement_count"] for r in rows);supported=sum(r["supported"] for r in rows)
        receipt.update(status="AUTOMATED_DIAGNOSTIC_RECORDED_NOT_QUALITY_PASS",bundles=rows,complete_field_coverage=True,statement_count=count,supported=supported,
            diagnostic_entailment_rate=supported/count if count else None,atomic_factual_support_rate=None,
            denominator_limitation="All extracted propositions, including unknown/method/recommendation text when extracted; not an externally reviewed atomic-fact denominator.")
        status="COMPLETED"
    except Exception as exc:
        receipt.update(status="AUDIT_FAILED_SEALED_NO_RETRY",error_type=type(exc).__name__,completed_bundles=rows,diagnostic_entailment_rate=None)
        if checker is not None and out.exists():write(out/"partial_trace.json",checker.last_trace)
    finally:
        actual=getattr(backend,"process_count",0)
        ledger.end(unit,actual,0,status)
        receipt.update(actual_outer_CLI=actual,ledger_end_status=status,elapsed_seconds=round(time.monotonic()-started,3),charged_usage=ledger.usage())
        if out.exists():write(out/"receipt.json",receipt)
        print(json.dumps(receipt))
    return 0 if status=="COMPLETED" else 1

if __name__=="__main__":raise SystemExit(main())
