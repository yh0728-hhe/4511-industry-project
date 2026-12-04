"""Compose compact span review with all five question-coverage judgments.

Consumes supplied AI references/reviews. Never dispatches, authenticates
independence, repairs labels, drops unanswerable questions or passes a gate.
"""
from dataclasses import dataclass
from .quality_dispatch_gate import canonical_sha
from .compact_typed_review import CompactReview,validate_compact_input,normalize_compact_review,COMPACT_INSTRUCTION
from .compact_review_audit import CompactAudit,compact_audit_input,normalize_compact_audit,COMPACT_AUDIT_INSTRUCTION
from .typed_review_audit import summarize_typed_audit
from .ai_reference_validation import validate_reference
from .automated_reference import validate_audit
from .dated_reference_context import dated_draft_prompt,dated_audit_prompt
from .contracts import digest

@dataclass
class QuestionCoverage:
    question_id: str
    assessment: str
    report_quote: str
    reason: str

@dataclass
class QuestionCoverageAudit:
    question_id: str
    judgment: str
    reason: str

@dataclass
class CompleteReportClassification:
    report_input_sha256: str
    review: CompactReview
    coverage: list[QuestionCoverage]

@dataclass
class CompleteReportAudit:
    report_audit_input_sha256: str
    review_audit: CompactAudit
    coverage_audit: list[QuestionCoverageAudit]

COVERAGE_LABELS=('COVERED','PARTIAL','NOT_COVERED','UNANSWERABLE_REFERENCE')
COVERAGE_JUDGMENTS=('AGREE','DISAGREE','UNRESOLVED')

def _reference(input_packet,questions,bundle):
    if type(questions) is not list or len(questions)!=5 or any(type(q) is not dict or set(q)!={'question_id','question'} or q['question_id']!='q'+str(i+1) or type(q['question']) is not str or not q['question'].strip() for i,q in enumerate(questions)):raise ValueError('COMPLETE_REVIEW_FIVE_QUESTIONS_REQUIRED')
    required={'source_context_sha256','draft','audit','drafter_id','auditor_id','source_only_declared','draft_prompt_sha256','audit_prompt_sha256'}
    indexed_fields={'reference_transport','indexed_draft','quote_catalog'}
    indexed=type(bundle) is dict and set(bundle)==required|indexed_fields and bundle.get('reference_transport')=='INDEXED_QUOTE_UNITS_V1'
    if type(bundle) is not dict or (set(bundle)!=required and not indexed) or bundle['source_only_declared'] is not True:raise ValueError('COMPLETE_REVIEW_SOURCE_ONLY_REFERENCE_REQUIRED')
    context=input_packet['source_context']
    if bundle['source_context_sha256']!=context['packet_sha256']:raise ValueError('COMPLETE_REVIEW_DATED_REFERENCE_MISMATCH')
    if any(type(bundle[k]) is not str or not bundle[k].strip() for k in ('drafter_id','auditor_id')) or bundle['drafter_id']==bundle['auditor_id']:raise ValueError('COMPLETE_REVIEW_SEPARATE_REFERENCE_ROLES_REQUIRED')
    ids=[q['question_id'] for q in questions]
    validated=validate_reference(bundle['draft'],context['packet']['sources'],ids)
    expected_draft=dated_draft_prompt(context,questions)
    if indexed:
        from .indexed_reference import indexed_draft_prompt,normalize_indexed_reference
        normalized=normalize_indexed_reference(bundle['indexed_draft'],context=context,questions=questions,catalog=bundle['quote_catalog'])
        if normalized['payload']!=validated['payload']:raise ValueError('COMPLETE_REVIEW_INDEXED_DRAFT_CHANGED')
        expected_draft=indexed_draft_prompt(context,questions,bundle['quote_catalog'])
    if bundle['draft_prompt_sha256']!=digest(expected_draft) or bundle['audit_prompt_sha256']!=digest(dated_audit_prompt(context,questions,validated['payload'])):raise ValueError('COMPLETE_REVIEW_DATED_PROMPT_BINDING')
    audit=validate_audit(bundle['audit'],ids)
    if not audit['all_accepted']:raise ValueError('COMPLETE_REVIEW_REFERENCE_DISPUTE')
    return validated['payload']

def complete_review_input(packet,*,input_packet,questions,reference_bundle):
    validate_compact_input(packet,input_packet);reference=_reference(input_packet,questions,reference_bundle)
    value=dict(classification_input=input_packet,questions=questions,reference=reference,reference_bundle_sha256=canonical_sha(reference_bundle),source_context_sha256=input_packet['source_context']['packet_sha256'],complete_instruction_sha256=canonical_sha(COMPLETE_CLASSIFICATION_INSTRUCTION),reference_independence_authenticated=False,semantic_truth_verified=False,quality_gate_passed=False)
    return dict(value,report_input_sha256=canonical_sha(value))

def _complete_input(packet,prepared):
    if type(prepared) is not dict or 'report_input_sha256' not in prepared or canonical_sha({k:v for k,v in prepared.items() if k!='report_input_sha256'})!=prepared['report_input_sha256']:raise ValueError('COMPLETE_REVIEW_INPUT_CHANGED')
    if prepared.get('complete_instruction_sha256')!=canonical_sha(COMPLETE_CLASSIFICATION_INSTRUCTION):raise ValueError('COMPLETE_REVIEW_INSTRUCTION_CHANGED')
    validate_compact_input(packet,prepared['classification_input'])

def _coverage(packet,rows,reference):
    if type(rows) is not list or len(rows)!=5:raise ValueError('COMPLETE_REVIEW_ALL_COVERAGE_REQUIRED')
    by_id={a['question_id']:a['answerability'] for a in reference['answers']}
    for i,row in enumerate(rows,1):
        if type(row) is not dict or set(row)!={'question_id','assessment','report_quote','reason'} or row['question_id']!='q'+str(i):raise ValueError('COMPLETE_REVIEW_COVERAGE_ORDER')
        label=row['assessment'];quote=row['report_quote'];reason=row['reason'];answerability=by_id[row['question_id']]
        if type(label) is not str or label not in COVERAGE_LABELS or type(quote) is not str or len(quote)>2000 or type(reason) is not str or not reason.strip() or len(reason)>200:raise ValueError('COMPLETE_REVIEW_COVERAGE_SCHEMA')
        if label in ('COVERED','PARTIAL') and not quote.strip():raise ValueError('COMPLETE_REVIEW_QUOTE_REQUIRED')
        if quote and not any(quote in field['text'] for field in packet['fields']):raise ValueError('COMPLETE_REVIEW_LITERAL_FIELD_QUOTE_REQUIRED')
        if (answerability=='UNANSWERABLE')!=(label=='UNANSWERABLE_REFERENCE'):raise ValueError('COMPLETE_REVIEW_UNANSWERABLE_SCOPE')
        if label=='COVERED' and answerability!='ANSWERABLE':raise ValueError('COMPLETE_REVIEW_FULL_REFERENCE_REQUIRED')
    return [dict(row) for row in rows]

def normalize_complete_classification(packet,raw,*,prepared_input,reviewer_id):
    _complete_input(packet,prepared_input)
    if type(raw) is not dict or set(raw)!={'report_input_sha256','review','coverage'} or raw['report_input_sha256']!=prepared_input['report_input_sha256']:raise ValueError('COMPLETE_REVIEW_RESPONSE_BINDING')
    review=normalize_compact_review(packet,raw['review'],input_packet=prepared_input['classification_input'],reviewer_id=reviewer_id)
    coverage=_coverage(packet,raw['coverage'],prepared_input['reference'])
    normalized=dict(review=review,coverage=coverage,classification_sha256=canonical_sha(raw),quality_gate_passed=False)
    return dict(normalized,normalized_sha256=canonical_sha(normalized))

def complete_audit_input(packet,classification,*,prepared_input):
    _complete_input(packet,prepared_input)
    if type(classification) is not dict or set(classification)!={'review','coverage','classification_sha256','quality_gate_passed','normalized_sha256'}:raise ValueError('COMPLETE_REVIEW_CLASSIFICATION_SCHEMA')
    if classification['quality_gate_passed'] is not False or canonical_sha({k:v for k,v in classification.items() if k!='normalized_sha256'})!=classification['normalized_sha256']:raise ValueError('COMPLETE_REVIEW_NORMALIZED_CLASSIFICATION_CHANGED')
    _coverage(packet,classification['coverage'],prepared_input['reference'])
    compact=compact_audit_input(packet,classification['review'],input_packet=prepared_input['classification_input'])
    value=dict(review_audit_input=compact,questions=prepared_input['questions'],reference=prepared_input['reference'],coverage=classification['coverage'],classification_sha256=classification['classification_sha256'],report_input_sha256=prepared_input['report_input_sha256'],audit_instruction_sha256=canonical_sha(COMPLETE_AUDIT_INSTRUCTION),quality_gate_passed=False)
    return dict(value,report_audit_input_sha256=canonical_sha(value))

def summarize_complete_audit(packet,classification,raw,*,prepared_input,auditor_id):
    wanted=complete_audit_input(packet,classification,prepared_input=prepared_input)
    if type(raw) is not dict or set(raw)!={'report_audit_input_sha256','review_audit','coverage_audit'} or raw['report_audit_input_sha256']!=wanted['report_audit_input_sha256']:raise ValueError('COMPLETE_REVIEW_AUDIT_BINDING')
    audit=normalize_compact_audit(packet,classification['review'],raw['review_audit'],input_packet=prepared_input['classification_input'],auditor_id=auditor_id)
    span_summary=summarize_typed_audit(packet,classification['review'],audit)
    rows=raw['coverage_audit']
    if type(rows) is not list or len(rows)!=5:raise ValueError('COMPLETE_REVIEW_ALL_COVERAGE_AUDITS_REQUIRED')
    for i,row in enumerate(rows,1):
        if type(row) is not dict or set(row)!={'question_id','judgment','reason'} or row['question_id']!='q'+str(i) or row['judgment'] not in COVERAGE_JUDGMENTS or type(row['reason']) is not str or not row['reason'].strip() or len(row['reason'])>200:raise ValueError('COMPLETE_REVIEW_COVERAGE_AUDIT_SCHEMA')
    answerable={a['question_id'] for a in prepared_input['reference']['answers'] if a['answerability']=='ANSWERABLE'}
    numerator=sum(c['question_id'] in answerable and c['assessment']=='COVERED' for c in classification['coverage']);disputed=any(c['judgment']!='AGREE' for c in rows)
    return dict(status='SUPPLIED_COMPLETE_REVIEW_DIAGNOSTIC_ONLY',span_audit=span_summary,coverage_numerator=numerator,coverage_denominator=len(answerable),coverage_disputed=disputed,conditional_coverage_rate=numerator/len(answerable) if answerable and not disputed else None,all_five_questions_audited=True,source_sufficiency_answerable_questions=len(answerable),reference_independence_authenticated=False,semantic_truth_verified=False,whole_workflow_accuracy=None,quality_gate_passed=False)

COMPLETE_CLASSIFICATION_INSTRUCTION=COMPACT_INSTRUCTION+(
    'Also judge all q1..q5 against the supplied source-first AI reference. Use COVERED only for a fully ANSWERABLE reference and a correctly answered question; topic mention alone is insufficient. '
    'Use PARTIAL for only partial answers or only PARTIAL reference evidence. Use NOT_COVERED where available reference evidence is not addressed. '
    'Use UNANSWERABLE_REFERENCE exactly when the reference is UNANSWERABLE; keep these questions present but outside the fully-answerable denominator. '
    'COVERED and PARTIAL require a nonempty exact quotation wholly within one report field. Give a short reason, at most200characters. '
    'Echo report_input_sha256 and return CompleteReportClassification with both review and all five coverage entries.')
COMPLETE_AUDIT_INSTRUCTION=COMPACT_AUDIT_INSTRUCTION+(
    'Also independently audit all q1..q5 coverage labels and quotations against the supplied AI reference and report text reconstructed from the ordered spans. '
    'Return AGREE/DISAGREE/UNRESOLVED with a short reason for each question. Do not omit unanswerable reference questions or change the denominator. '
    'A source-first AI reference is an evaluation aid, not independent truth. Echo report_audit_input_sha256 and return CompleteReportAudit with both review_audit and all five coverage_audit entries.')
