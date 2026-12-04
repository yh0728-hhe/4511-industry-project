"""Exhaustive report span classification for diagnostic factual-support metrics.

Accepts supplied annotations; never infers labels, certifies atomization, calls
models, authenticates reviewers, or releases an investment decision. Character
partitions prevent silent text omission, not semantic misclassification.
"""
import hashlib
import json
from .analysis_acceptance import build_analysis_review_packet

KINDS=("FACTUAL_ASSERTION","INFERENCE","QUESTION","RECOMMENDATION","QUALIFIED_UNKNOWN")
VERDICTS=("SUPPORTED","NOT_SUPPORTED","CONTRADICTED","UNRESOLVED")

def sha(text):return hashlib.sha256(text.encode("utf-8")).hexdigest()

def build_typed_review_packet(result, run_fingerprint):
    original=build_analysis_review_packet(result,run_fingerprint)
    fields=[dict(field_id=c["claim_id"],text=c["text"],text_sha256=sha(c["text"]),
                 allowed_fact_ids=list(c["cited_fact_ids"])) for c in original["claims"]]
    payload=dict(source_analysis_sha256=original["analysis_sha256"],
                 source_run_fingerprint=original["source_run_fingerprint"],fields=fields)
    payload["packet_sha256"]=sha(json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False))
    return payload

def summarize_typed_review(packet, review):
    if type(packet) is not dict or set(packet)!={"source_analysis_sha256","source_run_fingerprint","fields","packet_sha256"}:
        raise ValueError("TYPED_PACKET_FIELDS")
    unsigned={k:v for k,v in packet.items() if k!="packet_sha256"}
    if sha(json.dumps(unsigned,sort_keys=True,separators=(",",":"),ensure_ascii=False))!=packet["packet_sha256"]:
        raise ValueError("TYPED_PACKET_CHANGED")
    if type(review) is not dict or set(review)!={"packet_sha256","reviewer_id","fields"} or review["packet_sha256"]!=packet["packet_sha256"]:
        raise ValueError("TYPED_REVIEW_BINDING")
    if type(review["reviewer_id"]) is not str or not review["reviewer_id"].strip():raise ValueError("REVIEWER_REQUIRED")
    if type(packet["fields"]) is not list or not packet["fields"]:raise ValueError("PACKET_FIELDS_REQUIRED")
    if type(review["fields"]) is not list or len(review["fields"])!=len(packet["fields"]):raise ValueError("ALL_FIELDS_REQUIRED")
    counts={k:0 for k in KINDS};verdicts={v:0 for v in VERDICTS};units=[];field_ids=set()
    for field, supplied in zip(packet["fields"],review["fields"]):
        if type(field) is not dict or set(field)!={"field_id","text","text_sha256","allowed_fact_ids"}:raise ValueError("PACKET_FIELD_SCHEMA")
        text=field["text"];fid=field["field_id"]
        if type(fid) is not str or not fid or fid in field_ids:raise ValueError("PACKET_FIELD_ID")
        field_ids.add(fid)
        if type(text) is not str or not text.strip() or sha(text)!=field["text_sha256"]:raise ValueError("FIELD_TEXT_CHANGED")
        if type(field["allowed_fact_ids"]) is not list or any(type(v) is not str or not v for v in field["allowed_fact_ids"]) or len(set(field["allowed_fact_ids"]))!=len(field["allowed_fact_ids"]):raise ValueError("FIELD_CITATIONS")
        if type(supplied) is not dict or set(supplied)!={"field_id","text_sha256","spans"} or supplied["field_id"]!=fid or supplied["text_sha256"]!=field["text_sha256"]:raise ValueError("FIELD_BINDING")
        spans=supplied["spans"]
        if type(spans) is not list or not spans:raise ValueError("SPANS_REQUIRED")
        cursor=0
        for span in spans:
            if type(span) is not dict or set(span)!={"start","end","text","kind","cited_fact_ids","verdict","rationale"}:raise ValueError("SPAN_SCHEMA")
            start,end=span["start"],span["end"]
            if type(start) is not int or type(end) is not int or start!=cursor or not start<end<=len(text):raise ValueError("EXHAUSTIVE_ORDERED_PARTITION_REQUIRED")
            if span["text"]!=text[start:end] or not span["text"].strip():raise ValueError("EXACT_NONEMPTY_SPAN_REQUIRED")
            cursor=end;kind=span["kind"];verdict=span["verdict"];cited=span["cited_fact_ids"]
            if type(kind) is not str or kind not in KINDS:raise ValueError("SPAN_KIND")
            if type(cited) is not list or any(type(c) is not str for c in cited) or len(set(cited))!=len(cited) or not set(cited)<=set(field["allowed_fact_ids"]):raise ValueError("SPAN_CITATION_SCOPE")
            if type(span["rationale"]) is not str or not span["rationale"].strip():raise ValueError("SPAN_RATIONALE")
            if kind=="FACTUAL_ASSERTION":
                if verdict not in VERDICTS or (verdict=="SUPPORTED" and not cited):raise ValueError("FACTUAL_VERDICT_REQUIRED")
                verdicts[verdict]+=1
            elif verdict is not None:raise ValueError("NONFACTUAL_NOT_A_SUPPORTED_FACT")
            counts[kind]+=1
            units.append(dict(field_id=fid,start=start,end=end,text_sha256=sha(span["text"]),kind=kind,verdict=verdict))
        if cursor!=len(text):raise ValueError("UNCLASSIFIED_TRAILING_TEXT")
    total=counts["FACTUAL_ASSERTION"]
    return dict(status="SUPPLIED_CLASSIFICATION_DIAGNOSTIC_ONLY",packet_sha256=packet["packet_sha256"],
                reviewer_id=review["reviewer_id"],kind_counts=counts,factual_verdict_counts=verdicts,
                factual_support_rate=verdicts["SUPPORTED"]/total if total else None,
                asserted_factual_units=total,units=units,exhaustive_character_partition=True,
                semantic_classification_verified=False,atomicity_verified=False,
                semantic_truth_verified=False,quality_gate_passed=False)
