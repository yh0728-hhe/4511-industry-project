"""Prospective report classification/audit orchestration with qualified bindings.

Only injected, caller-budgeted invokers. No provider construction, authorization,
source acquisition, retry, file mutation or quality-gate passage.
"""
import json
from dataclasses import asdict,is_dataclass
from .namespaced_review import NamespacedReportClassification,namespaced_input,namespaced_prompt,normalize_namespaced_classification
from .complete_report_review import CompleteReportAudit,complete_audit_input,summarize_complete_audit,COMPLETE_AUDIT_INSTRUCTION
from .contracts import digest

def review_report(packet,prepared,*,classifier,auditor,classifier_id,auditor_id):
    for value in (classifier_id,auditor_id):
        if type(value) is not str or not value.strip():raise ValueError('EXPLICIT_ROLE_ID_REQUIRED')
    if classifier_id==auditor_id:raise ValueError('SEPARATE_REVIEW_ROLES_REQUIRED')
    if not callable(classifier) or not callable(auditor):raise ValueError('INJECTED_INVOKERS_REQUIRED')
    # All bindings validate before the first invocation. A classification failure
    # propagates without dispatching the audit or replacing model-provided hashes.
    presentation=namespaced_input(packet,prepared);prompt=namespaced_prompt(packet,prepared)
    raw=classifier(NamespacedReportClassification,prompt)
    if is_dataclass(raw):raw=asdict(raw)
    classification=normalize_namespaced_classification(packet,raw,prepared_input=prepared,presentation=presentation,reviewer_id=classifier_id)
    audit_input=complete_audit_input(packet,classification,prepared_input=prepared)
    audit_prompt=COMPLETE_AUDIT_INSTRUCTION+json.dumps(audit_input,ensure_ascii=False)
    audit=auditor(CompleteReportAudit,audit_prompt)
    if is_dataclass(audit):audit=asdict(audit)
    summary=summarize_complete_audit(packet,classification,audit,prepared_input=prepared,auditor_id=auditor_id)
    return dict(classification_raw=raw,classification=classification,audit_raw=audit,summary=summary,classification_prompt_sha256=digest(prompt),audit_prompt_sha256=digest(audit_prompt),independence_authenticated=False,quality_gate_passed=False)
