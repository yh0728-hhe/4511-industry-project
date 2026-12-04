"""Frozen held-out execution bindings; no calls or source acquisition."""
import hashlib
import json
from pathlib import Path
from datetime import datetime
from .automated_review_gate import verified_campaign, inside, BASE
from .quality_dispatch_gate import canonical_sha, count
from .guards import SourceCandidate, VerifiedRecord, TemporalGateway

CANDIDATE_PATH = BASE + "heldout_candidate_v2_20261202.json"

def read_json(path): return json.loads(path.read_text(encoding="utf-8"))
def file_sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def load_frozen_candidate(root):
    root=Path(root).resolve()
    protocol,ledger=verified_campaign(root)
    candidate=read_json(inside(root,CANDIDATE_PATH))
    envelope=read_json(inside(root,CANDIDATE_PATH.replace(".json","_freeze.json")))
    if canonical_sha(candidate)!=envelope["canonical_sha256"]:
        raise ValueError("CANDIDATE_FREEZE_CHANGED")
    if candidate["protocol_sha256"]!=canonical_sha(protocol):
        raise ValueError("CANDIDATE_PROTOCOL_CHANGED")
    if candidate["case_manifest_sha256"]!=canonical_sha(read_json(inside(root,BASE+"case_manifest.json"))):
        raise ValueError("CANDIDATE_CASES_CHANGED")
    for rel,expected in candidate["code_sha256"].items():
        if file_sha(inside(root,rel))!=expected:
            raise ValueError("CANDIDATE_CODE_CHANGED")
    cp=read_json(inside(root,candidate["progress_checkpoint"]["path"]))
    if canonical_sha(cp)!=candidate["progress_checkpoint"]["canonical_sha256"]:
        raise ValueError("PROGRESS_CHECKPOINT_CHANGED")
    n=count(cp["ledger_prefix_bytes"],"PREFIX")
    raw=ledger.path.read_bytes()
    if n==0 or len(raw)<n or hashlib.sha256(raw[:n]).hexdigest()!=cp["ledger_prefix_sha256"]:
        raise ValueError("PROGRESS_LEDGER_RESET_OR_CHANGED")
    usage=ledger.usage()
    if usage["total_cli"]<count(cp["charged_cli_floor"],"FLOOR") or usage["http"]<count(cp["charged_source_http_floor"],"FLOOR"):
        raise ValueError("PROGRESS_USAGE_MISSING")
    return candidate,protocol,ledger

def bound_sources(root, case, request):
    """Restore original trusted acquisition receipt; no model-generated proof."""
    root=Path(root).resolve()
    p=inside(root,case["source_result_path"])
    if file_sha(p)!=case["source_result_sha256"]:
        raise ValueError("ACQUISITION_RESULT_CHANGED")
    result=read_json(p)
    if result["company_ref"]!=request.company.company_id:
        raise ValueError("SOURCE_SUBJECT_CHANGED")
    pairs=[]
    sources=[]
    receipts=result["source_diagnostics"]["receipts"]
    for source in result["sources"]:
        text_path=inside(root,source["context_file"])
        text=text_path.read_text(encoding="utf-8")
        if hashlib.sha256(text.encode()).hexdigest()!=source["context_sha256"]:
            raise ValueError("SOURCE_CONTEXT_CHANGED")
        receipt=next((r for r in receipts if r["source_id"]==source["source_id"]),None)
        if receipt is None or receipt["availability_proof"]!="READABLE_REPLAY_MATCHING_MEMENTO":
            raise ValueError("MISSING_ORIGINAL_REPLAY_PROOF")
        if receipt["subject_id"]!=request.company.company_id or receipt["replay_url"]!=source["source_url"] or receipt["visible_text_sha256"]!=source["context_sha256"]:
            raise ValueError("ACQUISITION_PROOF_MISMATCH")
        when=datetime.fromisoformat(source["available_by"])
        capture=datetime.strptime(receipt["selected_capture"],"%Y%m%d%H%M%S").replace(tzinfo=when.tzinfo)
        served=datetime.fromisoformat(receipt["memento_datetime"])
        candidate=SourceCandidate(source["source_id"],source["source_url"],request.company.company_id,"ARCHIVED_WEBSITE_CONTENT",text)
        record=VerifiedRecord(candidate.source_id,candidate.url,candidate.company_id,candidate.topic,source["context_sha256"],when,"READABLE_ARCHIVE",True,capture,served)
        fact,error=TemporalGateway(request,[record]).admit(candidate)
        if error or fact is None or fact.fact_id!=source["fact_id"]:
            raise ValueError("SOURCE_GATE_OR_FACT_BINDING_FAILED")
        pairs.append((candidate,record))
        sources.append(dict(source_id=candidate.source_id,text=text,content_sha256=record.content_sha256,publisher_claim_only=True))
    if len(pairs)!=case["admitted_source_count"]:
        raise ValueError("SOURCE_COUNT_CHANGED")
    return tuple(pairs),sources
