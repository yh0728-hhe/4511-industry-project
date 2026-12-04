"""Frozen reference and fixed-evidence held-out phases. No retrieval or tuning."""
import argparse
from dataclasses import asdict
from datetime import datetime,timezone,timedelta
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import time
from closed_loop.heldout_bindings import load_frozen_candidate,bound_sources,inside,BASE,canonical_sha
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.agent_prompts import VERSION
from closed_loop.automated_reference import DraftReference,BlindReferenceAudit,draft_prompt,audit_prompt,validate_audit
from closed_loop.ai_reference_validation import validate_reference
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.guards import CallBudget
from closed_loop.native_support import NativeBinding,get_llm,HumanMessage
from closed_loop.package_workflow import _verify_subscription_auth,_forbidden_env_present
from closed_loop.paired_evaluation import execute_verified_evidence_pair,execute_no_evidence_pair

EXE=r"C:\Users\user1\.local\bin\claude.exe"
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")
def file_sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def request_for(case,protocol,phase):
    return RunRequest(CompanySeed(case["company_ref"],case["name"],case["domain"]),
        "Assess a seed-stage software investment using only admitted historical evidence; preserve uncertainty and identify decision-changing next checks.",
        datetime.fromisoformat(protocol["historical_cutoff"]),"BOUND_HISTORICAL_SOURCES_NO_RETRIEVAL",
        protocol["model_binding"]["requested_alias"],VERSION,
        datetime.now(timezone.utc)+timedelta(seconds=140 if phase=="reference" else 480),
        2 if phase=="reference" else 20,0,1,1)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--phase",choices=("reference","compare"),required=True)
    parser.add_argument("--case",choices=("resonance","attunement"),required=True)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    candidate,protocol,ledger=load_frozen_candidate(root)
    case=candidate["cases"][args.case]
    req=request_for(case,protocol,args.phase)
    pairs,sources=bound_sources(root,case,req)
    out=inside(root,case[args.phase+"_output_dir"])
    if out.exists():raise ValueError("OUTPUT_EXISTS_NO_RETRY")
    ref_receipt=None
    if args.phase=="compare":
        rp=inside(root,case["reference_output_dir"])/"receipt.json"
        ref_receipt=json.loads(rp.read_text(encoding="utf-8"))
        if ref_receipt.get("candidate_sha256")!=canonical_sha(candidate):raise ValueError("REFERENCE_CANDIDATE_MISMATCH")
        required="AI_REFERENCE_CROSSCHECKED" if pairs else "NO_ADMITTED_SOURCE_REFERENCE_UNAVAILABLE"
        if ref_receipt.get("status")!=required:raise ValueError("REFERENCE_NOT_READY")
    if pairs and (_forbidden_env_present() or not _verify_subscription_auth(EXE)):
        raise ValueError("SUBSCRIPTION_AUTH_NOT_VERIFIED")
    # Failures in the actual unit retain full reservation. No zero-cost retry.
    unit=("evaluator" if args.phase=="reference" else "pair")+"|"+args.case+"|"+protocol["protocol_id"]
    reserved=(2 if args.phase=="reference" else 20) if pairs else 0
    if reserved:ledger.start(unit,"evaluator" if args.phase=="reference" else "pair",reserved,0)
    start=time.monotonic();actual=0;end_status="FAILED";backends=[]
    receipt=dict(case=args.case,phase=args.phase,candidate_sha256=canonical_sha(candidate),protocol_sha256=canonical_sha(protocol),
        reference_answers_in_report_inputs=False,source_http=0,Y_changed=False,training=False,human_truth_verified=False,
        quality_gate_passed=False,requested_model=req.model_version,source_count=len(sources),retries=False)
    try:
        if args.phase=="reference":
            out.mkdir(parents=True,exist_ok=False)
            write(out/"started.json",dict(unit=unit,source_count=len(sources)))
            if not pairs:
                receipt.update(status="NO_ADMITTED_SOURCE_REFERENCE_UNAVAILABLE",answerable_questions=None,
                    explanation="No admitted historical source. Not proof of absence, closure or financing negative.")
            else:
                questions=[dict(question_id="q"+str(i+1),question=q) for i,q in enumerate(protocol["questions"])]
                qids=[q["question_id"] for q in questions]
                budget=CallBudget(req)
                view=SimpleNamespace(company_id=args.case,mandate=req.mandate,as_of=req.as_of.isoformat(),fact_revision=0,argument_revision=0,qa_pairs=())
                for name,schema in (("draft",DraftReference),("audit",BlindReferenceAudit)):
                    prompt=draft_prompt(sources,questions) if name=="draft" else audit_prompt(sources,questions,mechanical["payload"])
                    backend=make_backend_factory(req,EXE,stream_output=True,effort="low")(budget,out/name)
                    backend.max_process_count=1;backends.append(backend)
                    with NativeBinding(backend,budget,view).activate():
                        value=get_llm(temperature=0).with_structured_output(schema).invoke([HumanMessage(prompt)])
                    raw=asdict(value);write(out/(name+"_raw.json"),raw)
                    if name=="draft":
                        mechanical=validate_reference(raw,sources,qids);write(out/"draft_mechanical_check.json",mechanical)
                    else:
                        audit=validate_audit(raw,qids);write(out/"blind_audit_check.json",audit)
                receipt.update(status="AI_REFERENCE_CROSSCHECKED" if audit["all_accepted"] else "AI_REFERENCE_DISAGREEMENT_HOLD",
                    answerability_counts={k:sum(a["answerability"]==k for a in mechanical["payload"]["answers"]) for k in ("ANSWERABLE","PARTIAL","UNANSWERABLE")},
                    audit_verdict_counts={k:sum(i["verdict"]==k for i in audit["items"]) for k in ("ACCEPT","REJECT","UNRESOLVED")})
        else:
            order=tuple("committee" if arm=="workflow" else arm for arm in case["arm_order"])
            if not pairs:
                result=execute_no_evidence_pair(request=req,output_dir=out,approved=True,arm_order=order)
            else:
                def factory(budget,folder):
                    backend=make_backend_factory(req,EXE,stream_output=True,effort="low")(budget,folder)
                    backends.append(backend);return backend
                result=execute_verified_evidence_pair(request=req,source_items=pairs,output_dir=out,backend_factory=factory,approved=True,arm_order=order)
            actual=result["cli_process_attempts"] or 0
            receipt.update(status=result["status"],arm_statuses=[dict(arm=a["arm"],status=a["status"],model_reservations=a["model_reservations"]) for a in result["arms"]],
                reference_receipt_sha256=file_sha(inside(root,case["reference_output_dir"])/"receipt.json"),
                both_arms_same_evidence=len({a["evidence_sha256"] for a in result["arms"]})==1,
                report_evidence_sha256=result["arms"][0]["evidence_sha256"])
            if any(a["status"]!="EXECUTED_REVIEW_PENDING" for a in result["arms"]):
                raise RuntimeError("ARM_FAILED_SEALED_NO_RETRY")
        end_status="COMPLETED"
    except Exception as exc:
        receipt.update(status="FAILED_SEALED_NO_RETRY",error_type=type(exc).__name__)
    finally:
        actual=sum(b.process_count for b in backends) if backends else actual
        if reserved:ledger.end(unit,actual,0,end_status)
        receipt.update(actual_outer_cli=actual,ledger_end_status=end_status,charged_usage=ledger.usage(),elapsed_seconds=round(time.monotonic()-start,3))
        if out.exists():write(out/"receipt.json",receipt)
        print(json.dumps(receipt))
    return 0 if end_status=="COMPLETED" else 1

if __name__=="__main__":raise SystemExit(main())
