"""Bind a separately supplied audit to every typed-review span.

No inference, reviewer authentication, human-gold certification or decision release.
An agreeing audit is still only a supplied judgment, not proof of truth.
"""
import hashlib
import json
from .typed_claim_inventory import summarize_typed_review


def canonical_sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()


def build_audit_packet(packet,review):
    summary=summarize_typed_review(packet,review)
    units=[]
    for field in review["fields"]:
        for span in field["spans"]:
            units.append(dict(field_id=field["field_id"],start=span["start"],end=span["end"],
                annotation_sha256=canonical_sha(span)))
    return dict(packet_sha256=packet["packet_sha256"],review_sha256=canonical_sha(review),
        classifier_id=review["reviewer_id"],units=units,
        diagnostic_only=True,source_truth_verified=False)


def summarize_typed_audit(packet,review,audit):
    expected=build_audit_packet(packet,review)
    if type(audit) is not dict or set(audit)!={"packet_sha256","review_sha256","auditor_id","units"}:
        raise ValueError("AUDIT_SCHEMA")
    if any(audit[k]!=expected[k] for k in ("packet_sha256","review_sha256")):
        raise ValueError("AUDIT_BINDING")
    auditor=audit["auditor_id"]
    if type(auditor) is not str or not auditor.strip() or auditor==review["reviewer_id"]:
        raise ValueError("SEPARATE_AUDITOR_ID_REQUIRED")
    if type(audit["units"]) is not list or len(audit["units"])!=len(expected["units"]):
        raise ValueError("EXHAUSTIVE_AUDIT_REQUIRED")
    counts={"AGREE":0,"DISAGREE":0,"UNRESOLVED":0}
    for wanted,supplied in zip(expected["units"],audit["units"]):
        if type(supplied) is not dict or set(supplied)!=set(wanted)|{"judgment","rationale"}:
            raise ValueError("AUDIT_UNIT_SCHEMA")
        if any(type(supplied[k]) is not type(v) or supplied[k]!=v for k,v in wanted.items()):
            raise ValueError("AUDIT_UNIT_BINDING")
        judgment=supplied["judgment"]
        if type(judgment) is not str or judgment not in counts:
            raise ValueError("AUDIT_JUDGMENT")
        if type(supplied["rationale"]) is not str or not supplied["rationale"].strip():
            raise ValueError("AUDIT_RATIONALE_REQUIRED")
        counts[judgment]+=1
    complete_agreement=not counts["DISAGREE"] and not counts["UNRESOLVED"]
    summary=summarize_typed_review(packet,review)
    return dict(status="SUPPLIED_AUDIT_DIAGNOSTIC_ONLY",packet_sha256=expected["packet_sha256"],
        review_sha256=expected["review_sha256"],auditor_id=auditor,judgment_counts=counts,
        all_spans_audited=True,all_supplied_judgments_agree=complete_agreement,
        conditional_factual_support_rate=summary["factual_support_rate"] if complete_agreement else None,
        disputed_or_unresolved_spans=counts["DISAGREE"]+counts["UNRESOLVED"],
        reviewer_independence_authenticated=False,atomicity_verified=False,
        source_truth_verified=False,quality_gate_passed=False)
