"""Prospective unambiguous classification binding names; no legacy repair.

The failed response with a source-context hash remains rejected. A future model
must emit the new schema and match every qualified binding exactly.
"""
import copy,json
from dataclasses import dataclass
from .strict_review_schema import StrictReview as NamespacedReview
from .complete_report_review import QuestionCoverage,_complete_input,normalize_complete_classification,COMPLETE_CLASSIFICATION_INSTRUCTION
from .quality_dispatch_gate import canonical_sha
from .contracts import digest
from .openai_backend import decode_as
from dataclasses import asdict

@dataclass
class NamespacedReportClassification:
    complete_report_input_sha256: str
    review: NamespacedReview
    coverage: list[QuestionCoverage]

NAMESPACED_INSTRUCTION=(COMPLETE_CLASSIFICATION_INSTRUCTION
 .replace('packet_sha256 and input_sha256','report_packet_sha256 and classification_input_sha256 from response_bindings')
 .replace('Echo report_input_sha256','Echo complete_report_input_sha256 from response_bindings')
 .replace('nonfactual spans require verdict=null.', 'nonfactual span variants omit the verdict key entirely.')
 .replace('Return only the CompactReview schema.', 'Populate the nested review object using the NamespacedReview schema.')
 .replace('CompactReview','NamespacedReview')
 .replace('CompleteReportClassification','NamespacedReportClassification')
 +'Kind U means qualified unknown, not a factual support verdict. Every I/Q/R/U span must omit the verdict key; the adapter supplies the internal null invariant. Only F spans use S/N/C/U verdicts. '
 +'Binding names are qualified: source_context_sha256 is never report_packet_sha256. Copy each value only from response_bindings; do not infer,calculate,rename or swap hashes. ')


def namespaced_input(packet,prepared):
    _complete_input(packet,prepared);value=copy.deepcopy(prepared);inner=value['classification_input']
    bindings=dict(report_packet_sha256=inner.pop('packet_sha256'),classification_input_sha256=inner.pop('input_sha256'),complete_report_input_sha256=value.pop('report_input_sha256'))
    inner['report_packet_sha256']=bindings['report_packet_sha256'];inner['classification_input_sha256']=bindings['classification_input_sha256']
    inner['legacy_normalizer_instructions_sha256']=inner.pop('instructions_sha256')
    context=inner['source_context'];context['source_context_sha256']=context.pop('packet_sha256')
    value.update(response_bindings=bindings,presentation_version='NAMESPACED_REPORT_CLASSIFICATION_V4_NONFACT_NO_VERDICT',model_instruction_sha256=digest(NAMESPACED_INSTRUCTION))
    return dict(value,presentation_sha256=canonical_sha(value))


def namespaced_prompt(packet,prepared):
    return NAMESPACED_INSTRUCTION+json.dumps(namespaced_input(packet,prepared),ensure_ascii=False)


def normalize_namespaced_classification(packet,raw,*,prepared_input,presentation,reviewer_id):
    expected=namespaced_input(packet,prepared_input)
    if presentation!=expected:raise ValueError('NAMESPACED_PRESENTATION_CHANGED')
    if type(raw) is not dict or set(raw)!={'complete_report_input_sha256','review','coverage'}:raise ValueError('NAMESPACED_RESPONSE_SCHEMA')
    review=raw['review']
    if type(review) is not dict or set(review)!={'report_packet_sha256','classification_input_sha256','fields'}:raise ValueError('NAMESPACED_REVIEW_SCHEMA')
    wanted=expected['response_bindings']
    if raw['complete_report_input_sha256']!=wanted['complete_report_input_sha256']:raise ValueError('NAMESPACED_COMPLETE_INPUT_BINDING')
    if review['report_packet_sha256']!=wanted['report_packet_sha256']:raise ValueError('NAMESPACED_REPORT_PACKET_BINDING')
    if review['classification_input_sha256']!=wanted['classification_input_sha256']:raise ValueError('NAMESPACED_CLASSIFICATION_INPUT_BINDING')
    # Validate the exact new external variant before adding its internal null invariant.
    checked=asdict(decode_as(NamespacedReportClassification,raw))
    fields=checked['review']['fields']
    for field in fields:
        for span in field['spans']:
            if span['kind']!='F':span['verdict']=None
    # Map only names; every value comes from the new model response, not a
    # substituted expected hash. Existing exhaustive/semantic-scope guards run.
    legacy=dict(report_input_sha256=raw['complete_report_input_sha256'],review=dict(packet_sha256=review['report_packet_sha256'],input_sha256=review['classification_input_sha256'],fields=fields),coverage=raw['coverage'])
    return normalize_complete_classification(packet,legacy,prepared_input=prepared_input,reviewer_id=reviewer_id)
