"""Versioned disclosure-only enrichment; never equate publication with closing."""
import csv
import hashlib
import json
from pathlib import Path
from datetime import date

BASE = Path("results/candidates/funding_y_multisource_v1/company_labels.csv")
EVIDENCE = Path("data/metadata/y_evidence_expansion_20261113/approved_public_disclosures.json")
OUT = Path("results/candidates/funding_y_evidence_expansion_v1")
START, END = date(2024, 4, 5), date(2026, 4, 4)


def enrich(labels, disclosures):
    ids = {r["company_id"] for r in labels}
    if len(ids) != len(labels):
        raise ValueError("Duplicate cohort ID")
    by_company, seen = {}, set()
    for event in disclosures:
        if event["company_id"] not in ids:
            raise ValueError("Unrecognized cohort company")
        if event["event_id"] in seen:
            raise ValueError("Duplicate event ID")
        seen.add(event["event_id"])
        if event.get("review_status") != "APPROVED_DISCLOSURE_ONLY" or event.get("identity_verified") is not True:
            raise ValueError("Reviewed identity and disclosure approval required")
        if event.get("evidence_class") != "PRIMARY_ROUND_LEVEL":
            raise ValueError("SPV and indirect evidence cannot create issuer disclosure labels")
        if event.get("date_semantics") != "OFFICIAL_SOCIAL_POST_PUBLICATION_DATE" and event.get("date_semantics") != "DATED_FOUNDER_INTERVIEW_PUBLICATION_DATE" and event.get("date_semantics") != "DATED_FOUNDER_BLOG_PUBLICATION_DATE":
            raise ValueError("Publication date semantics must be explicitly registered")
        if not event.get("source_url", "").startswith("https://") or not event.get("verification_receipts"):
            raise ValueError("Source URL and verification receipt required")
        if event.get("occurrence_in_window") != "UNKNOWN" or event.get("occurrence_date") is not None:
            raise ValueError("This disclosure-only builder cannot promote transaction conclusions")
        if not START <= date.fromisoformat(event["event_date"]) <= END:
            raise ValueError("Disclosure outside accepted window")
        by_company.setdefault(event["company_id"], []).append(event)
    rows = []
    for old in labels:
        events = by_company.get(old["company_id"], [])
        public_yes = old["disclosure_in_window"] == "YES" or bool(events)
        rows.append(dict(company_id=old["company_id"], name_at_decision=old["name_at_decision"],
            baseline_disclosure_in_window=old["disclosure_in_window"],
            disclosure_in_window="YES" if public_yes else "UNKNOWN",
            baseline_transaction_in_window_confirmed=old["transaction_in_window_confirmed"],
            baseline_evidence_status=old["funding_evidence_status"],
            newly_supported_disclosure="YES" if events and old["disclosure_in_window"] != "YES" else "NO",
            new_disclosure_dates="|".join(e["event_date"] for e in events),
            new_disclosure_sources="|".join(e["source_url"] for e in events),
            new_occurrence_in_window="UNKNOWN"))
    return rows


def main():
    with BASE.open(encoding="utf-8-sig") as stream:
        baseline = list(csv.DictReader(stream))
    events = json.loads(EVIDENCE.read_text(encoding="utf-8"))
    rows = enrich(baseline, events)
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "company_labels.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    summary = dict(cohort=len(rows), disclosure_positive=sum(r["disclosure_in_window"] == "YES" for r in rows),
        baseline_disclosure_positive=sum(r["disclosure_in_window"] == "YES" for r in baseline),
        added_companies=[r["company_id"] for r in rows if r["newly_supported_disclosure"] == "YES"],
        transaction_confirmation_from_new_disclosures=0, verified_financing_negatives=0,
        unknown_disclosure=sum(r["disclosure_in_window"] == "UNKNOWN" for r in rows),
        source_date_policy="Actual publication dates; no arithmetic backshift; occurrence remains separate.",
        inputs_sha256={str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in (BASE,EVIDENCE)},
        note="Candidate enrichment, not frozen v2. New public disclosure is not proof of a new in-window closing or additional capital.")
    summary["disclosure_coverage_pct"] = 100 * summary["disclosure_positive"] / len(rows)
    (OUT / "manifest.json").write_text(json.dumps(summary,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps(summary,indent=2))


if __name__ == "__main__":
    main()
