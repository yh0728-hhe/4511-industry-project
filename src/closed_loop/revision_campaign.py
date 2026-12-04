"""Verify a pre-frozen evaluation revision against a non-reset campaign ledger."""
import hashlib
import json
from pathlib import Path
from .automated_review_gate import inside,BASE
from .quality_dispatch_gate import Ledger,Limits,canonical_sha,count,LedgerError

def revision_campaign(root,protocol_path,freeze_path):
    root=Path(root).resolve()
    load=lambda rel:json.loads(inside(root,rel).read_text(encoding="utf-8"))
    protocol=load(protocol_path);freeze=load(freeze_path)
    if canonical_sha(protocol)!=freeze["canonical_sha256"] or protocol["protocol_id"]!=freeze["protocol_id"]:
        raise ValueError("REVISION_FREEZE_CHANGED")
    parent=load(protocol["parent_protocol"]["path"])
    if canonical_sha(parent)!=protocol["parent_protocol"]["canonical_sha256"]:
        raise ValueError("REVISION_PARENT_CHANGED")
    original=load(BASE+"protocol.json")
    if canonical_sha(original)!=load(BASE+"protocol_freeze.json")["canonical_sha256"]:
        raise ValueError("ORIGINAL_PROTOCOL_CHANGED")
    if canonical_sha(load(BASE+"case_manifest.json"))!=freeze["original_case_manifest_sha256"]:
        raise ValueError("ORIGINAL_CASE_MANIFEST_CHANGED")
    limits=Limits(protocol["resources"]);old=Limits(original["resources"])
    if limits.total!=old.total or limits.http!=old.http:
        raise ValueError("AGGREGATE_CAP_CHANGED")
    binding=protocol["shared_budget_checkpoint"]
    cp=load(binding["path"])
    if canonical_sha(cp)!=binding["canonical_sha256"]:
        raise ValueError("REVISION_CHECKPOINT_CHANGED")
    if cp["ledger_relative_path"]!=binding["ledger_relative_path"]:
        raise ValueError("REVISION_LEDGER_PATH_CHANGED")
    path=inside(root,binding["ledger_relative_path"])
    if not path.is_file():raise ValueError("LEDGER_MISSING_NO_RESET")
    raw=path.read_bytes();n=count(cp["ledger_prefix_bytes"],"PREFIX")
    if n==0 or len(raw)<n or hashlib.sha256(raw[:n]).hexdigest()!=cp["ledger_prefix_sha256"]:
        raise ValueError("REVISION_LEDGER_PREFIX_CHANGED")
    ledger=Ledger(path,limits);usage=ledger.usage()
    if usage["total_cli"]<count(cp["charged_cli_floor"],"FLOOR") or usage["http"]<count(cp["charged_source_http_floor"],"FLOOR"):
        raise ValueError("PRIOR_USAGE_MISSING")
    problems=ledger.ready_problems()
    if usage["unfinished"]:problems.append("UNFINISHED_UNIT_NO_RESTART")
    if problems:raise LedgerError("REVISION_NOT_READY:"+";".join(problems))
    return protocol,ledger


def require_report_transfer_approval(root, report_sha256):
    """Operator records this only after an explicit user reply, never inferred.
    A local declaration does not replace the host approval review or authenticate
    a human; it prevents accidental report dispatch while the reply is pending.
    """
    root=Path(root).resolve()
    path=inside(root,BASE+"saved_report_transfer_authorization.json")
    if not path.is_file():raise PermissionError("EXPLICIT_REPORT_TRANSFER_APPROVAL_REQUIRED")
    approval=json.loads(path.read_text(encoding="utf-8"))
    if (type(approval) is not dict or approval.get("status")!="EXPLICIT_USER_APPROVAL"
        or approval.get("report_sha256")!=report_sha256
        or approval.get("destination")!="EXISTING_CLAUDE_SUBSCRIPTION"
        or type(approval.get("max_calls")) is not int or approval["max_calls"]!=12
        or type(approval.get("user_approval_quote")) is not str
        or not approval["user_approval_quote"].strip()):
        raise PermissionError("REPORT_TRANSFER_APPROVAL_SCOPE_MISMATCH")
    return approval


def verify_progress_checkpoint(root,ledger,binding):
    """An already frozen method may use a later shared-budget allocation.
    Bind the latest consumed prefix as well, so a restored worktree cannot
    accidentally erase completed newer units. This does not authorise a run.
    """
    root=Path(root).resolve()
    checkpoint=json.loads(inside(root,binding["path"]).read_text(encoding="utf-8"))
    if canonical_sha(checkpoint)!=binding["canonical_sha256"]:
        raise ValueError("LATEST_CHECKPOINT_CHANGED")
    if inside(root,checkpoint["ledger_relative_path"])!=ledger.path.resolve():
        raise ValueError("LATEST_CHECKPOINT_LEDGER_MISMATCH")
    raw=ledger.path.read_bytes();n=count(checkpoint["ledger_prefix_bytes"],"PREFIX")
    if n==0 or len(raw)<n or hashlib.sha256(raw[:n]).hexdigest()!=checkpoint["ledger_prefix_sha256"]:
        raise ValueError("LATEST_LEDGER_PREFIX_CHANGED")
    usage=ledger.usage()
    if usage["total_cli"]<count(checkpoint["charged_cli_floor"],"FLOOR") or usage["http"]<count(checkpoint["charged_source_http_floor"],"FLOOR"):
        raise ValueError("LATEST_USAGE_MISSING")
    return usage
