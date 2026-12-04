"""User-approved source-specific funding Y; retain observed date semantics."""
import csv, json, hashlib
import calendar
from datetime import date
from pathlib import Path
START="2024-04-05"
SEC_END="2026-04-04"
DISCLOSURE_END="2026-07-04"
BASE=Path("results/candidates/funding_y_multisource_v1/company_labels.csv")
EXPANDED=Path("results/candidates/funding_y_evidence_expansion_v1/company_labels.csv")
LATE=Path("data/metadata/source_aware_y_20261113/late_disclosure_events.json")
ADDITIONAL=Path("data/metadata/y_july_sweep_20261114/approved_additional_disclosures.json")
RESOLUTIONS=Path("data/metadata/y_four_conflicts_resolution_20261114/source_choices.json")
POLICY=Path("docs/source_specific_timing_policy.md")
OUT=Path("results/candidates/funding_y_source_grace_v1")
def read_csv(path):
    with path.open(encoding="utf-8-sig",newline="") as f:return list(csv.DictReader(f))
def non_sec_date_within_window(value,precision=None):
    """Use explicit precision; never infer year-only from January1 shape."""
    try:
        if precision=="year" or (precision is None and len(value)==4):
            year=int(value[:4]);first,last=date(year,1,1),date(year,12,31)
        elif precision=="month" or (precision is None and len(value)==7):
            year,month=map(int,value[:7].split("-"));first=date(year,month,1);last=date(year,month,calendar.monthrange(year,month)[1])
        elif precision in (None,"day"):
            first=last=date.fromisoformat(value)
        else:return False
        return date.fromisoformat(START)<=first<=last<=date.fromisoformat(DISCLOSURE_END)
    except (ValueError,TypeError):return False

def build(baseline,expanded,events,additional=()):
    ids={r["company_id"] for r in baseline}
    if len(ids)!=len(baseline) or ids!={r["company_id"] for r in expanded}:raise ValueError("Cohort mismatch")
    late={};ledger=[];seen=set()
    for e in events:
        if e["company_id"] not in ids:raise ValueError("Unknown company")
        if e["event_id"] in seen:continue
        seen.add(e["event_id"])
        eligible=(SEC_END<e["event_date"]<=DISCLOSURE_END and e.get("identity_review")=="MATCHED_CACHED_DOMAIN" and e.get("date_boundary_risk")!="YES" and e.get("evidence_class")=="PRIMARY_ROUND_LEVEL" and e.get("evidence_tier")=="CRUNCHBASE_EVENT" and e.get("date_semantics")=="PROVIDER_ANNOUNCED_ON")
        ledger.append(dict(company_id=e["company_id"],event_id=e["event_id"],source_url=e["source_url"],original_date=e["event_date"],date_semantics=e["date_semantics"],accepted="YES" if eligible else "HELD",occurrence_date="",reason="Non-SEC disclosure grace accepted; no closing-date proof required" if eligible else "Source, identity, date, or evidence-class hold"))
        if eligible:late.setdefault(e["company_id"],[]).append(e)
    for e in additional:
        if e["company_id"] not in ids:raise ValueError("Unknown additional company")
        if e.get("review_status")!="APPROVED_SOURCE_GRACE_DISCLOSURE" or e.get("identity_verified") is not True or e.get("evidence_class")!="PRIMARY_ROUND_LEVEL" or not e.get("verification_receipts"):
            raise ValueError("Reviewed original evidence and identity required")
        if e.get("date_semantics") not in ("PROVIDER_REPORTED_FINANCING_ROUND_DATE","SOURCE_PUBLICATION_DATE","PROVIDER_ANNOUNCED_ON","SOURCE_DISPLAYED_DATE_MEANING_UNSTATED") or not non_sec_date_within_window(e["event_date"],e.get("explicit_source_precision")):
            raise ValueError("Unregistered non-SEC semantics or date outside window")
        if e["event_id"] in seen:continue
        seen.add(e["event_id"])
        late.setdefault(e["company_id"],[]).append(e)
        ledger.append(dict(company_id=e["company_id"],event_id=e["event_id"],source_url=e["source_url"],original_date=e["event_date"],date_semantics=e["date_semantics"],accepted="YES",occurrence_date="",reason="Root-reviewed non-SEC financing source under approved grace policy"))
    expanded={r["company_id"]:r for r in expanded};rows=[]
    for b in baseline:
        cid=b["company_id"];old=expanded[cid]["disclosure_in_window"]=="YES";sec=b["transaction_in_window_confirmed"]=="YES";extra=late.get(cid,[]);disclosure=old or bool(extra);grace=[e for e in extra if e["event_date"]>SEC_END]
        rows.append(dict(company_id=cid,name_at_decision=b["name_at_decision"],funding_y="YES" if disclosure or sec else "UNKNOWN",non_sec_disclosure_y="YES" if disclosure else "UNKNOWN",sec_first_sale_y="YES" if sec else "UNKNOWN",previous_disclosure_y=expanded[cid]["disclosure_in_window"],new_disclosure_company_from_grace="YES" if grace and not old else "NO",late_disclosure_dates="|".join(e["event_date"] for e in grace),late_disclosure_sources="|".join(e["source_url"] for e in grace),additional_non_sec_dates="|".join(e["event_date"] for e in extra),additional_non_sec_sources="|".join(e["source_url"] for e in extra),additional_financing_details=json.dumps([dict(event_id=e["event_id"],source_date=e["event_date"],explicit_source_precision=e.get("explicit_source_precision"),round_type=e.get("round_type"),amount_usd=e.get("amount_usd"),source_url=e["source_url"]) for e in extra],sort_keys=True) if extra else "",provider_date_shape_hold_withdrawn="YES" if any(e.get("date_acceptance_basis")=="PROVIDER_DATE_AS_REPORTED" for e in extra) else "NO",independent_date_confirmation_for_restored_events="NOT_ESTABLISHED" if any(e.get("date_acceptance_basis")=="PROVIDER_DATE_AS_REPORTED" for e in extra) else "NOT_APPLICABLE",sec_first_sale_dates=b["transaction_first_sale_dates"],sec_sources=b["transaction_sources"],original_disclosure_sources=b["disclosure_sources"],reviewed_additional_sources=expanded[cid]["new_disclosure_sources"],negative_label_approved="NO"))
    return rows,ledger
def write_csv(path,rows):
    with path.open("w",encoding="utf-8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def main():
    rows,ledger=build(read_csv(BASE),read_csv(EXPANDED),json.loads(LATE.read_text())["events"],json.loads(ADDITIONAL.read_text()))
    selected={r["company_id"]:r for r in json.loads(RESOLUTIONS.read_text())}
    for r in rows:
        choice=selected.get(r["company_id"],{})
        if choice and choice["decision"]!=r["funding_y"]:raise ValueError("Source decision and outputlabel disagree")
        r.update(source_review_status=choice.get("resolution_status",""),preferred_funding_source=choice.get("preferred_source_url",""),preferred_source_date=choice.get("preferred_date",""),preferred_date_semantics=choice.get("date_semantics",""),reported_financing_amount=choice.get("reported_amount",""),reported_amount_currency=choice.get("reported_currency",""),source_selection_reason=choice.get("reason",""),remaining_source_gap=choice.get("remaining_gap",""))
    OUT.mkdir(parents=True,exist_ok=True);write_csv(OUT/"company_labels.csv",rows);write_csv(OUT/"late_event_decisions.csv",ledger)
    summary=dict(cohort=len(rows),funding_y_positive=sum(r["funding_y"]=="YES" for r in rows),non_sec_disclosure_positive=sum(r["non_sec_disclosure_y"]=="YES" for r in rows),sec_first_sale_positive=sum(r["sec_first_sale_y"]=="YES" for r in rows),unknown=sum(r["funding_y"]=="UNKNOWN" for r in rows),new_disclosure_companies_from_grace=[r["company_id"] for r in rows if r["new_disclosure_company_from_grace"]=="YES"],restored_provider_date_companies=[r["company_id"] for r in rows if r["provider_date_shape_hold_withdrawn"]=="YES"],verified_negatives=0,start=START,sec_end=SEC_END,non_sec_end=DISCLOSURE_END,closing_confirmation_required_for_non_sec=False,mechanical_backshift=False,scope="Existing reviewed mapped evidence plus root-reviewed July-sweep additions; search coverage reported separately",inputs_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE,EXPANDED,LATE,ADDITIONAL,RESOLUTIONS,POLICY)})
    summary["coverage_pct"]=100*summary["funding_y_positive"]/len(rows)
    (OUT/"manifest.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n");print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
