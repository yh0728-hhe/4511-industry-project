"""One-shot source-first reference + blind audit for frozen DEVELOPMENT cases.
No retrieval, no held-out case access, no report generation, no retries.
"""
import argparse
from dataclasses import asdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import time
from closed_loop.automated_review_gate import verified_campaign, inside, BASE
from closed_loop.quality_dispatch_gate import canonical_sha
from closed_loop.automated_reference import DraftReference, BlindReferenceAudit, draft_prompt, audit_prompt, validate_audit, reference_config
from closed_loop.ai_reference_validation import validate_reference
from closed_loop.discovery_workflow import _parse_config, make_backend_factory
from closed_loop.package_workflow import _verify_subscription_auth, _forbidden_env_present
from closed_loop.native_support import NativeBinding, get_llm, HumanMessage
from closed_loop.guards import CallBudget


def file_sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o): p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--case",required=True,choices=("million-js","hatchet-2"))
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    protocol,ledger=verified_campaign(root)
    frozen=json.loads((root/BASE/"development_reference_v2_bindings_002.json").read_text())
    if frozen["protocol_sha256"]!=canonical_sha(protocol): raise ValueError("STAGE_PROTOCOL_MISMATCH")
    for rel,expected in frozen["code_sha256"].items():
        if file_sha(inside(root,rel))!=expected: raise ValueError("STAGE_CODE_CHANGED")
    case=frozen["cases"][args.case]
    metadata_path=inside(root,case["source_metadata_path"])
    if file_sha(metadata_path)!=case["source_metadata_sha256"]: raise ValueError("SOURCE_METADATA_CHANGED")
    metadata=json.loads(metadata_path.read_text())
    source=next(s for s in metadata["sources"] if s["company_ref"]==args.case)
    text=inside(root,case["source_text_path"]).read_text(encoding="utf-8")
    if hashlib.sha256(text.encode()).hexdigest()!=source["context_sha256"]: raise ValueError("SOURCE_TEXT_CHANGED")
    if datetime.fromisoformat(source["available_by"])>datetime.fromisoformat(protocol["historical_cutoff"]): raise ValueError("SOURCE_AFTER_CUTOFF")
    sources=[dict(source_id=source["source_id"],text=text,content_sha256=source["context_sha256"],publisher_claim_only=True)]
    questions=[dict(question_id="q"+str(i+1),question=q) for i,q in enumerate(protocol["questions"])]
    qids=[q["question_id"] for q in questions]
    out=inside(root,case["output_dir"])
    if out.exists(): raise ValueError("OUTPUT_EXISTS_NO_RETRY")
    config=reference_config(args.case,case["original_name"],case["original_domain"],protocol)
    request,_=_parse_config(config)
    exe=r"C:\Users\user1\.local\bin\claude.exe"
    if _forbidden_env_present() or not _verify_subscription_auth(exe): raise ValueError("SUBSCRIPTION_AUTH_NOT_VERIFIED")
    unit="evaluator|"+args.case+"|"+protocol["protocol_id"]
    ledger.start(unit,"evaluator",2,0)
    started=time.monotonic()
    actual=0
    status="FAILED"
    receipt=dict(case=args.case,protocol_sha256=canonical_sha(protocol),stage_bindings_sha256=canonical_sha(frozen),
        source_text_sha256=source["context_sha256"],source_hash_semantics="UTF8_LF_NORMALIZED_TEXT",
        source_http=0,model_alias=protocol["model_binding"]["requested_alias"],human_review_complete=False,
        semantic_truth_verified=False,quality_gate_passed=False,Y_changed=False,training=False,
        heldout_accessed=False,same_provider_correlated_errors_possible=True)
    backend=None
    try:
        out.mkdir(parents=True,exist_ok=False)
        write(out/"started.json",dict(unit=unit,retries=False))
        budget=CallBudget(request)
        view=SimpleNamespace(company_id=args.case,mandate=config["mandate"],as_of=config["as_of"],fact_revision=0,argument_revision=0,qa_pairs=())
        for name,schema,prompt in [("draft",DraftReference,draft_prompt(sources,questions)),("audit",BlindReferenceAudit,None)]:
            if name=="audit": prompt=audit_prompt(sources,questions,mechanical["payload"])
            backend=make_backend_factory(request,exe,stream_output=True,effort="low")(budget,out/name)
            backend.max_process_count=1
            try:
                with NativeBinding(backend,budget,view).activate():
                    value=get_llm(temperature=0).with_structured_output(schema).invoke([HumanMessage(prompt)])
            finally:
                actual+=backend.process_count
            raw=asdict(value)
            write(out/(name+"_raw.json"),raw)
            if name=="draft":
                mechanical=validate_reference(raw,sources,qids)
                write(out/"draft_mechanical_check.json",mechanical)
            else:
                audit=validate_audit(raw,qids)
                write(out/"blind_audit_check.json",audit)
        receipt.update(status="AI_REFERENCE_CROSSCHECKED" if audit["all_accepted"] else "AI_REFERENCE_DISAGREEMENT_HOLD",
            answerability_counts={k:sum(a["answerability"]==k for a in mechanical["payload"]["answers"]) for k in ("ANSWERABLE","PARTIAL","UNANSWERABLE")},
            audit_verdict_counts={k:sum(i["verdict"]==k for i in audit["items"]) for k in ("ACCEPT","REJECT","UNRESOLVED")},
            all_audit_items_accepted=audit["all_accepted"],observed_model_ids="UNKNOWN_PENDING_WIRE_EXTRACTION")
        status="COMPLETED"
    except Exception as exc:
        receipt.update(status="FAILED_SEALED_NO_RETRY",error_type=type(exc).__name__)
    finally:
        ledger.end(unit,actual,0,status)
        receipt.update(actual_outer_cli=actual,ledger_end_status=status,elapsed_seconds=round(time.monotonic()-started,3),
            ledger_usage=ledger.usage())
        if out.exists(): write(out/"receipt.json",receipt)
        print(json.dumps(receipt))
    return 0 if status=="COMPLETED" else 1

if __name__=="__main__": raise SystemExit(main())
