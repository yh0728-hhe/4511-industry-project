"""Prospective dated-reference context; no model calls or legacy replay.

Adds gateway-admitted availability metadata beside unchanged quoteable source
text. Availability is never an event date or independent claim corroboration.
"""
import json
from .contracts import Fact,aware,digest
from .quality_dispatch_gate import canonical_sha
from .automated_reference import DRAFT_INSTRUCTION,AUDIT_INSTRUCTION

DATE_SEMANTICS='PUBLIC_AVAILABILITY_UPPER_BOUND_NOT_EVENT_DATE'
TEMPORAL_INSTRUCTION=('Source provenance is supplied separately from quoteable text. '
    'available_by is an upper bound on public availability established by the source gate. '
    'It is not a financing, employment, launch, publication or transaction date. '
    'You may describe a biography as reported by the archived page at that bound, '
    'but cannot infer the dates or truth of the employment itself. Publisher claims '
    'remain self-claims; source availability does not independently corroborate them. '
    'Quote only exact source-text substrings. Do not fabricate a quotation of metadata. ')

def build_dated_reference_context(facts,*,company_id,as_of):
    if not isinstance(facts,(list,tuple)) or not 1<=len(facts)<=8:raise ValueError('BOUNDED_ADMITTED_FACTS_REQUIRED')
    cutoff=aware(as_of);sources=[];provenance=[];seen=set()
    for fact in facts:
        if not isinstance(fact,Fact) or fact.company_id!=company_id:raise ValueError('REFERENCE_SUBJECT_MISMATCH')
        if fact.source_id in seen:raise ValueError('DUPLICATE_REFERENCE_SOURCE')
        seen.add(fact.source_id)
        if not isinstance(fact.text,str) or not 1<=len(fact.text)<=20000 or digest(fact.text)!=fact.content_sha256:raise ValueError('REFERENCE_CONTENT_CHANGED')
        expected=digest('|'.join((fact.company_id,fact.topic,fact.source_id,fact.content_sha256)))
        if fact.fact_id!=expected:raise ValueError('REFERENCE_FACT_BINDING')
        if fact.proof_kind not in ('READABLE_ARCHIVE','VERIFIED_ORIGINAL_PUBLICATION') or aware(fact.availability_upper_bound)>cutoff:raise ValueError('REFERENCE_DATE_OR_PROOF_REJECTED')
        sources.append(dict(source_id=fact.source_id,text=fact.text,content_sha256=fact.content_sha256,publisher_claim_only=True))
        provenance.append(dict(source_id=fact.source_id,fact_id=fact.fact_id,content_sha256=fact.content_sha256,available_by=aware(fact.availability_upper_bound).isoformat(),date_semantics=DATE_SEMANTICS,event_date=None,proof_kind=fact.proof_kind,claim_truth='UNKNOWN'))
    packet=dict(company_id=company_id,historical_cutoff=cutoff.isoformat(),sources=sources,source_provenance=provenance)
    return dict(packet=packet,packet_sha256=canonical_sha(packet))

def _payload(context,questions):
    if type(context) is not dict or set(context)!={'packet','packet_sha256'} or canonical_sha(context['packet'])!=context['packet_sha256']:raise ValueError('REFERENCE_PACKET_CHANGED')
    return dict(questions=questions,**context)

def dated_draft_prompt(context,questions):
    return DRAFT_INSTRUCTION+TEMPORAL_INSTRUCTION+json.dumps(_payload(context,questions),ensure_ascii=False)

def dated_audit_prompt(context,questions,draft):
    payload=_payload(context,questions);payload['draft_reference']=draft
    return AUDIT_INSTRUCTION+TEMPORAL_INSTRUCTION+json.dumps(payload,ensure_ascii=False)
