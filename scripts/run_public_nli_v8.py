"""Bounded public-only calibration. Prediction process never opens gold labels."""
from dataclasses import asdict
from datetime import datetime, timezone, timedelta
import hashlib, json, time
from pathlib import Path
from types import SimpleNamespace
from closed_loop.automated_review_gate import BASE, inside
from closed_loop.fresh_phase_gate import approved_fresh_phase
from closed_loop.revision_campaign import verify_progress_checkpoint
from closed_loop.quality_dispatch_gate import canonical_sha
from closed_loop.contracts import CompanySeed, RunRequest
from closed_loop.guards import CallBudget
from closed_loop.native_support import NativeBinding, HumanMessage, get_llm
from closed_loop.ragas_faithfulness import (NLI_STATEMENT_INSTRUCTION, BINDING_INSTRUCTION, NLI_OUTPUT_BINDING, FaithfulnessVerdicts)
from closed_loop.discovery_workflow import make_backend_factory
from closed_loop.package_workflow import _forbidden_env_present, _verify_subscription_auth

PP=BASE+"protocol_public_nli_v8.json"
FP=BASE+"protocol_public_nli_v8_freeze.json"
EXE=r"C:\Users\user1\.local\bin\claude.exe"

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, obj): path.write_text(json.dumps(obj, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")

def validate_inputs(groups, excluded):
    if not isinstance(groups, list) or len(groups)!=4: raise ValueError("EXACTLY_FOUR_FRESH_GROUPS")
    sids, cids, contexts, texts = set(), set(), set(), set()
    for group in groups:
        if not isinstance(group, dict) or set(group)!={"source_id","question","context","responses"}: raise ValueError("INPUT_FIELDS")
        sid=group["source_id"]
        if not isinstance(sid,str) or not sid or sid in sids or sid in excluded: raise ValueError("SOURCE_ISOLATION")
        for key,cap in (("question",1024),("context",6000)):
            value=group[key]
            if not isinstance(value,str) or not value.strip() or len(value.encode())>cap: raise ValueError("INPUT_BOUND")
        pair=(group["question"],group["context"])
        if pair in contexts: raise ValueError("DUPLICATE_CONTEXT")
        rows=group["responses"]
        if not isinstance(rows,list) or len(rows)!=4: raise ValueError("EXACTLY_FOUR_RESPONSES")
        for row in rows:
            if not isinstance(row,dict) or set(row)!={"case_id","response"}: raise ValueError("NO_LABEL_FIELDS")
            cid,text=row["case_id"],row["response"]
            if not isinstance(cid,str) or not cid or cid in cids: raise ValueError("CASE_ISOLATION")
            if not isinstance(text,str) or not text.strip() or len(text.encode())>1200 or text in texts: raise ValueError("RESPONSE_BOUND_OR_DUPLICATE")
            cids.add(cid);texts.add(text)
        sids.add(sid);contexts.add(pair)
    return groups

def validate_verdicts(group, value):
    rows=value.statements
    if not isinstance(rows,list) or len(rows)!=4: raise ValueError("VERDICT_COUNT")
    output=[]
    for expected,item in zip(group["responses"],rows):
        if item.statement!=expected["response"]: raise ValueError("STATEMENT_ORDER_OR_TEXT_CHANGED")
        if type(item.verdict) is not int or item.verdict not in (0,1): raise ValueError("BINARY_VERDICT")
        if not isinstance(item.reason,str) or not item.reason.strip(): raise ValueError("REASON_REQUIRED")
        output.append(dict(case_id=expected["case_id"],source_id=group["source_id"],statement=item.statement,verdict=item.verdict))
    return output

def main():
    root=Path(__file__).resolve().parents[1]
    parent,ledger=approved_fresh_phase(root,BASE+'protocol_fresh_retest_v6.json',BASE+'protocol_fresh_retest_v6_freeze.json')
    protocol=json.loads(inside(root,PP).read_text(encoding='utf-8'))
    freeze=json.loads(inside(root,FP).read_text(encoding='utf-8'))
    if freeze['canonical_sha256']!=canonical_sha(protocol) or protocol['parent_phase_sha256']!=canonical_sha(parent):raise ValueError('PUBLIC_PHASE_BINDING_CHANGED')
    if protocol['max_new_outer_CLI']!=4 or protocol['max_new_source_HTTP']!=0:raise ValueError('PUBLIC_PHASE_CAP_CHANGED')
    verify_progress_checkpoint(root,ledger,protocol['required_progress_checkpoint'])
    for rel,expected in protocol["code_sha256"].items():
        if sha(inside(root,rel))!=expected: raise ValueError("CODE_CHANGED:"+rel)
    ip=inside(root,protocol["input_path"])
    if sha(ip)!=protocol["inputs_sha256"]: raise ValueError("INPUT_CHANGED")
    groups=validate_inputs(json.loads(ip.read_text(encoding="utf-8")),set(protocol["excluded_source_ids"]))
    if [g["source_id"] for g in groups]!=protocol["source_ids"]: raise ValueError("SOURCE_ORDER_CHANGED")
    out=inside(root,protocol["output_dir"])
    if out.exists(): raise ValueError("NO_RETRY_OR_OVERWRITE")
    import sys
    if '--preflight-only' in sys.argv:
        print(json.dumps(dict(status='PUBLIC_NLI_PREFLIGHT_PASSED',groups=len(groups),labels_read=False,model_calls=0)));return 0
    if _forbidden_env_present() or not _verify_subscription_auth(EXE): raise ValueError("SUBSCRIPTION_NOT_VERIFIED")
    out.mkdir(parents=True,exist_ok=False)
    predictions=[];receipts=[];started=time.monotonic()
    cutoff=datetime.fromisoformat(protocol["benchmark_snapshot_utc"])
    for group in groups:
        if time.monotonic()-started>250: break
        sid=group["source_id"];unit="evaluator|ragtruth-source-"+sid+"|"+protocol["protocol_id"]
        ledger.start(unit,"evaluator",1,0)
        backend=None;status="FAILED";error=None
        try:
            req=RunRequest(CompanySeed("public-nli-"+sid,"Public QA benchmark","benchmark.example"),
                "Public QA NLI calibration only; not company research or a historic company claim.",cutoff,
                "PUBLIC_HUMAN_LABELLED_BENCHMARK_INPUTS_NO_GOLD",protocol["model"],protocol["protocol_id"],
                datetime.now(timezone.utc)+timedelta(seconds=65),1,0,1,1)
            budget=CallBudget(req)
            view=SimpleNamespace(company_id=req.company.company_id,mandate=req.mandate,as_of=cutoff.isoformat(),fact_revision=0,argument_revision=0,
                qa_pairs=({"question":group["question"],"answer":group["context"],"fact_id":"public-corpus-"+sid,"available_by":cutoff.isoformat()},))
            backend=make_backend_factory(req,EXE,stream_output=True,effort="low")(budget,out/sid)
            backend.max_process_count=1
            prompt=NLI_STATEMENT_INSTRUCTION+"\n\n"+BINDING_INSTRUCTION+"\n"+NLI_OUTPUT_BINDING+"\n\nInput JSON: "+json.dumps({"context":group["context"],"statements":[r["response"] for r in group["responses"]]},ensure_ascii=False)
            with NativeBinding(backend,budget,view).activate():
                value=get_llm(temperature=0).with_structured_output(FaithfulnessVerdicts).invoke([HumanMessage(prompt)])
            write(out/(sid+"_raw.json"),asdict(value))
            predictions.extend(validate_verdicts(group,value));status="COMPLETED"
        except Exception as exc:
            error=type(exc).__name__+":"+str(exc)[:160]
        finally:
            actual=backend.process_count if backend is not None else 0
            ledger.end(unit,actual,0,status)
            receipts.append(dict(source_id=sid,status=status,actual_outer_CLI=actual,error=error))
            write(out/"predictions.json",predictions)
            write(out/"receipt.json",dict(protocol_sha256=canonical_sha(protocol),inputs_sha256=protocol["inputs_sha256"],
                status="SEALED_COMPLETE" if len(predictions)==16 else "SEALED_INCOMPLETE",receipts=receipts,
                charged_usage=ledger.usage(),elapsed_seconds=round(time.monotonic()-started,3),new_source_HTTP=0,
                gold_read=False,private_reports_read_or_sent=False,quality_gate_passed=False))
        if status!="COMPLETED": break
    print(json.dumps(dict(predictions=len(predictions),receipts=receipts,charged_usage=ledger.usage())))
    return 0 if len(predictions)==16 else 1

if __name__=="__main__": raise SystemExit(main())
