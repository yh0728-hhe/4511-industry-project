"""V2 preflight: preserve frozen rules and previously charged campaign usage.
No network, inference, human-review assertion or quality pass is performed here.
"""
import hashlib
import json
from pathlib import Path
from .quality_dispatch_gate import Ledger, Limits, LedgerError, canonical_sha, count

BASE = "coordination/quality_20261130/"

def inside(root, relative):
    p = (root / relative).resolve()
    if root not in p.parents:
        raise ValueError("PATH_ESCAPES_ROOT")
    return p

def verified_campaign(root):
    """Return V2 protocol and same ledger only when immutable bindings match.
    Future appends are allowed; replacing, truncating or resetting the prefix is not.
    This preflight does not reserve a unit: Ledger.start remains mandatory.
    """
    root = Path(root).resolve()
    def load(rel):
        return json.loads(inside(root, rel).read_text(encoding="utf-8"))
    protocol = load(BASE + "protocol_automated_v2.json")
    freeze = load(BASE + "protocol_automated_v2_freeze.json")
    if canonical_sha(protocol) != freeze["canonical_sha256"]:
        raise ValueError("PROTOCOL_HASH_MISMATCH")
    if protocol["protocol_id"] != freeze["protocol_id"]:
        raise ValueError("PROTOCOL_ID_MISMATCH")
    parent = load(protocol["parent_protocol"]["path"])
    if canonical_sha(parent) != protocol["parent_protocol"]["canonical_sha256"]:
        raise ValueError("PARENT_PROTOCOL_HASH_MISMATCH")
    if canonical_sha(load(BASE + "case_manifest.json")) != freeze["case_manifest_sha256"]:
        raise ValueError("CASE_MANIFEST_HASH_MISMATCH")
    binding = protocol["shared_budget_checkpoint"]
    checkpoint = load(binding["path"])
    if canonical_sha(checkpoint) != binding["canonical_sha256"]:
        raise ValueError("CHECKPOINT_HASH_MISMATCH")
    if checkpoint["protocol_sha256"] != canonical_sha(parent):
        raise ValueError("CHECKPOINT_PARENT_MISMATCH")
    if checkpoint["ledger_relative_path"] != binding["ledger_relative_path"]:
        raise ValueError("LEDGER_PATH_MISMATCH")
    ledger_path = inside(root, binding["ledger_relative_path"])
    if not ledger_path.is_file():
        raise ValueError("CAMPAIGN_LEDGER_MISSING_NO_RESET")
    prefix_len = count(checkpoint["ledger_prefix_bytes"], "PREFIX_LENGTH")
    raw = ledger_path.read_bytes()
    if prefix_len == 0 or len(raw) < prefix_len:
        raise ValueError("LEDGER_PREFIX_TRUNCATED")
    if hashlib.sha256(raw[:prefix_len]).hexdigest() != checkpoint["ledger_prefix_sha256"]:
        raise ValueError("LEDGER_PREFIX_CHANGED")
    limits = Limits(protocol["resources"])
    original = Limits(parent["resources"])
    if limits.total != original.total or limits.http != original.http:
        raise ValueError("AGGREGATE_CAP_CHANGED")
    ledger = Ledger(ledger_path, limits)
    usage = ledger.usage()
    for key, floor_key in (("total_cli", "charged_cli_floor"), ("http", "charged_source_http_floor")):
        floor = count(checkpoint[floor_key], "FLOOR")
        if floor != count(binding[floor_key], "FLOOR") or usage[key] < floor:
            raise ValueError("PRIOR_USAGE_MISSING")
    problems = ledger.ready_problems()
    if usage["unfinished"]:
        problems.append("UNFINISHED_UNIT_NO_RESTART")
    if problems:
        raise LedgerError("CAMPAIGN_NOT_READY:" + ";".join(problems))
    return protocol, ledger
