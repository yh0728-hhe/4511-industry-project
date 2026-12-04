"""Preserve baseline disclosure Y; audit late announcements without invented dates."""
import csv
import hashlib
import json
from pathlib import Path

BASE = Path("results/candidates/funding_y_multisource_v1/company_labels.csv")
LATE = Path("data/metadata/source_aware_y_20261113/late_disclosure_events.json")
POLICY = Path("docs/source_specific_timing_policy.md")
OUT = Path("results/candidates/funding_y_late_disclosure_followup_v1")


def late_event_row(event):
    # This collection has no original-source occurrence review attached. Never
    # turn its publication date into a purported transaction date by arithmetic.
    eligible = ("2026-04-04" < event["event_date"] <= "2026-07-04"
        and event.get("identity_review") == "MATCHED_CACHED_DOMAIN"
        and event.get("date_boundary_risk") != "YES"
        and event.get("evidence_class") == "PRIMARY_ROUND_LEVEL")
    return dict(company_id=event["company_id"], event_id=event["event_id"],
        original_disclosure_date=event["event_date"], source_url=event["source_url"],
        source_date_semantics=event["date_semantics"],
        late_candidate="YES" if eligible else "HELD",
        occurrence_date="", occurrence_in_window="UNKNOWN",
        reason="Late discovery only; no source-established occurrence date supplied.")


def build(labels, events):
    ledger = [late_event_row(event) for event in events]
    ids = {r["company_id"] for r in ledger if r["late_candidate"] == "YES"}
    rows = [dict(company_id=r["company_id"], name_at_decision=r["name_at_decision"],
        disclosure_in_window=r["disclosure_in_window"],
        transaction_in_window_confirmed=r["transaction_in_window_confirmed"],
        has_late_disclosure_candidate="YES" if r["company_id"] in ids else "NO",
        late_occurrence_confirmed="UNKNOWN") for r in labels]
    known = {r["company_id"] for r in labels}
    if len(known) != len(labels) or not ids <= known:
        raise ValueError("Cohort identity mismatch")
    return rows, ledger


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)


def main():
    labels = list(csv.DictReader(BASE.open(encoding="utf-8-sig")))
    rows, ledger = build(labels, json.loads(LATE.read_text())["events"])
    OUT.mkdir(parents=True, exist_ok=True)
    write_csv(OUT / "company_labels.csv", rows)
    write_csv(OUT / "late_disclosure_review.csv", ledger)
    positive = {r["company_id"] for r in rows if r["disclosure_in_window"] == "YES"}
    candidates = {r["company_id"] for r in ledger if r["late_candidate"] == "YES"}
    summary = dict(cohort=len(rows), disclosure_positive=len(positive),
        disclosure_coverage_pct=100 * len(positive) / len(rows),
        baseline_transaction_positive=sum(r["transaction_in_window_confirmed"] == "YES" for r in rows),
        late_candidate_companies=len(candidates),
        late_candidates_not_already_disclosure_positive=sorted(candidates-positive),
        confirmed_additions_from_late_disclosures=0,
        verified_financing_negatives=0, api_calls_this_correction=0,
        supersedes="13ec713 both-edge 72/240 candidate; withdrawn interpretation",
        note="Baseline disclosure and transaction dimensions remain separate. Late candidates do not increase coverage without occurrence evidence.",
        inputs_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE,LATE,POLICY)})
    (OUT / "manifest.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
