"""Source-only reference from public captured publisher fields, no report input."""
from dataclasses import asdict
from datetime import datetime,timezone,timedelta
import hashlib,json,time
from pathlib import Path
from types import SimpleNamespace
from closed_loop.revision_campaign import revision_campaign
from closed_loop.automated_review_gate import BASE,inside
from closed_loop.quality_dispatch_gate import canonical_sha
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.yc_profile_payload import load_sealed_profile_payload
from closed_loop.automated_reference import DraftReference,BlindReferenceAudit,draft_prompt,audit_prompt,validate_audit
from closed_loop.ai_reference_validation import validate_reference
from closed_loop.guards import CallBudget,TemporalGateway
from closed_loop.native_support import NativeBinding,get_llm,HumanMessage
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.package_workflow import _forbidden_env_present,_verify_subscription_auth

PP=BASE+"protocol_public_reference_v4.json";FP=BASE+"protocol_public_reference_v4_freeze.json";BP=BASE+"public_source_reference_v4_bindings.json"
EXE=r"C:\Users\user1\.local\bin\claude.exe"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,o):p.write_text(json.dumps(o,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def main():
    root=Path(__file__).resolve().parents[1];protocol,ledger=revision_campaign(root,PP,FP)
    binding=json.loads(inside(root,BP).read_text(encoding="utf-8"))
    if binding["protocol_sha256"]!=canonical_sha(protocol):raise ValueError("PUBLIC_REFERENCE_PROTOCOL_CHANGED")
    for rel,expected in binding["code_sha256"].items():
        if sha(inside(root,rel))!=expected:raise ValueError("PUBLIC_REFERENCE_CODE_CHANGED")
    options_path=inside(root,protocol["source_options_path"]);metadata_path=inside(root,protocol["source_metadata_path"])
    if sha(options_path)!=binding["source_options_sha256"] or sha(metadata_path)!=binding["source_metadata_sha256"]:raise ValueError("SOURCE_METADATA_CHANGED")
    options=json.loads(options_path.read_text(encoding="utf-8"));metadata=json.loads(metadata_path.read_text(encoding="utf-8"))
    case=protocol["case"]
    req=RunRequest(CompanySeed(case["company_ref"],case["name"],case["domain"]),
        "Prepare source-first reference questions using only the supplied public historical publisher fields. No report analysis or outside knowledge.",
        datetime.fromisoformat(protocol["historical_cutoff"]),"PUBLIC_CAPTURED_PUBLISHER_FIELDS_ONLY",protocol["model_binding"]["requested_alias"],
        "public-source-reference-v4",datetime.now(timezone.utc)+timedelta(seconds=140),2,0,1,1)
    candidate,record,receipt=load_sealed_profile_payload(request=req,**options["sealed_profile_payload_bundle"])
    fact,error=TemporalGateway(req,[record]).admit(candidate)
    if error or fact is None or fact.content_sha256!=metadata["context_sha256"] or fact.fact_id!=metadata["fact_id"]:raise ValueError("PUBLIC_SOURCE_PROOF_CHANGED")
    if fact.content_sha256!=binding["public_context_sha256"]:raise ValueError("PUBLIC_CONTEXT_CHANGED")
    sources=[dict(source_id=fact.source_id,text=fact.text,content_sha256=fact.content_sha256,publisher_claim_only=True)]
    questions=[dict(question_id="q"+str(i+1),question=q) for i,q in enumerate(protocol["questions"])];qids=[q["question_id"] for q in questions]
    out=inside(root,protocol["output_dir"])
    if out.exists():raise ValueError("OUTPUT_EXISTS_NO_RETRY")
    if _forbidden_env_present() or not _verify_subscription_auth(EXE):raise ValueError("SUBSCRIPTION_AUTH_NOT_VERIFIED")
    unit="evaluator|attunement-public-payload-reference|"+protocol["protocol_id"]
    ledger.start(unit,"evaluator",2,0)
    start=time.monotonic();backends=[];end_status="FAILED"
    result=dict(case=case["company_ref"],protocol_sha256=canonical_sha(protocol),bindings_sha256=canonical_sha(binding),
        public_context_sha256=fact.content_sha256,source_available_by=fact.availability_upper_bound.isoformat(),
        source_type="PUBLIC_ARCHIVED_PUBLISHER_FIELDS",private_saved_reports_read_or_sent=False,private_repo_source_sent=False,Y_labels_read_or_sent=False,
        source_HTTP=0,human_truth_verified=False,fresh_holdout=False,quality_gate_passed=False,Y_changed=False)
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
