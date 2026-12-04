"""Complete textual bundles for diagnosis of a saved report, including invalid syntax.
No repair, source admission, model call, semantic verdict or quality pass occurs here.
"""
import hashlib
import json

KEYS={"decision","rationale","essential_gaps","thesis","admitted_fact_ids"}
THESIS_LISTS=("pro_case","con_case","uncertainty_notes","decision_changing_questions","next_checks")

def report_bundles(proposal):
    if type(proposal) is not dict or set(proposal)!=KEYS:
        raise ValueError("SAVED_REPORT_SHAPE")
    if proposal["decision"] not in ("INVEST","PASS","MORE_DILIGENCE"):
        raise ValueError("SAVED_DECISION")
    def text(value):
        if type(value) is not str or not value.strip():raise ValueError("SAVED_TEXT")
        return value
    gaps=proposal["essential_gaps"]
    ids=proposal["admitted_fact_ids"]
    if type(gaps) is not list or type(ids) is not list or any(type(i) is not str or not i for i in ids) or len(set(ids))!=len(ids):
        raise ValueError("SAVED_LISTS")
    groups=[("rationale",[("rationale",text(proposal["rationale"]))])]
    if gaps:groups.append(("essential_gaps",[("essential_gaps/"+str(i),text(g)) for i,g in enumerate(gaps)]))
    thesis=proposal["thesis"]
    if thesis is not None:
        if type(thesis) is not dict or set(thesis)!={"summary","cited_fact_ids",*THESIS_LISTS}:
            raise ValueError("SAVED_THESIS")
        groups.append(("thesis.summary",[("thesis.summary",text(thesis["summary"]))]))
        for key in THESIS_LISTS:
            values=thesis[key]
            if type(values) is not list:raise ValueError("SAVED_THESIS_LIST")
            if values:groups.append(("thesis."+key,[("thesis."+key+"/"+str(i),text(v)) for i,v in enumerate(values)]))
    bundles=[]
    for name,rows in groups:
        response="\n\n".join(path+":\n"+value for path,value in rows)
        if len(response.encode())>16000:raise ValueError("AUDIT_RESPONSE_BOUND")
        bundles.append(dict(bundle_id=name,response=response,response_sha256=hashlib.sha256(response.encode()).hexdigest(),
            field_paths=[p for p,_ in rows],original_field_sha256={p:hashlib.sha256(v.encode()).hexdigest() for p,v in rows}))
    return bundles
