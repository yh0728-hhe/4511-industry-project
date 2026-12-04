"""Offline source-disagreement audit. Does not adjudicate or change any Y label."""
import csv
from datetime import date
import hashlib
import json
from pathlib import Path

INPUTS = ["results/verified/funding_y_v1/company_labels.csv",
          "results/candidates/funding_y_crunchbase_unified/company_labels.csv",
          "data/interim/funding_source_benchmark/funding_events_deduplicated.csv",
          "data/processed/w24_raw_outcomes_24m.csv"]
OUT = "results/candidates/funding_y_cross_source_audit"


def build(repo):
    repo = Path(repo)
    tables = []
    for name in INPUTS:
        with (repo/name).open(encoding="utf-8-sig", newline="") as f:
            tables.append(list(csv.DictReader(f)))
    frozen, current, events, outcomes = tables
    outcomes = {r["entity_id"]: r for r in outcomes}
    current = {r["company_id"]: r for r in current}
    if len(frozen) != 240 or len(current) != 240 or {r["company_id"] for r in frozen} != set(current):
        raise ValueError("Cohort mismatch")
    findings = []
    for old in frozen:
        cid = old["company_id"]
        new = current[cid]
        if old["confirmed_positive"] != "1" or new["y_class"] == "FUNDED_IN_WINDOW":
            continue
        evidence = [r for r in events if r["company_id"] == cid]
        if not evidence or len(evidence) != int(old["observed_event_count"]):
            raise ValueError("Frozen event support/count mismatch: " + cid)
        for event in evidence:
            d = date.fromisoformat(event["event_date"])
            if not date(2024, 4, 4) < d <= date(2026, 4, 4):
                raise ValueError("Old event outside locked window")
        findings.append(dict(company_id=cid, prior_snapshot_label="CONFIRMED_POSITIVE_CLAIM_NOT_READJUDICATED",
            crunchbase_class=new["y_class"], in_provisional_candidate_set=new["candidate_evaluation_member"],
            prior_event_count=len(evidence),
            prior_event_dates="|".join(sorted({r["event_date"] for r in evidence})),
            prior_sources="|".join(sorted({r["sources"] for r in evidence})),
            prior_evidence_urls="|".join(sorted({r["evidence_url"] for r in evidence if r["evidence_url"]})),
            prior_form_d_identity_caveat=outcomes[cid].get("funding_match_caveat", ""),
            prior_form_d_source=outcomes[cid].get("funding_source", ""),
            decision="HOLD_FOR_EVENT_DATE_AND_IDENTITY_REVIEW",
            verified_negative="NOT_ASSIGNED"))
    findings.sort(key=lambda r: r["company_id"])
    out = repo/OUT
    out.mkdir(parents=True, exist_ok=True)
    with (out/"source_disagreements.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(findings[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(findings)
    proxy_conflicts = sum(r["in_provisional_candidate_set"] == "YES" for r in findings)
    manifest = dict(status="DIAGNOSTIC_NOT_LABEL_ADJUDICATION", companies_with_disagreement=len(findings),
        provisional_proxy_set_conflicts=proxy_conflicts, already_unknown_conflicts=len(findings)-proxy_conflicts,
        provisional_set_size_before_audit=sum(r["candidate_evaluation_member"] == "YES" for r in current.values()),
        api_calls=0, model_calls=0,
        input_sha256={name: hashlib.sha256((repo/name).read_bytes()).hexdigest() for name in INPUTS},
        limitations=["Neither source is adjudicated as correct. Old snapshot may contain entity/date errors; do not blindly union positives.",
            "A prior positive claim disagrees with registry absence. Do not label these cases negative without event-level reconciliation.",
            "Unchanged original candidate evaluation flag is provisional, not model-use approval; this audit is an additional holdout list.",
            "Does not validate remaining registry-absence cases as negatives or infer that known funding outcomes exceed90%.",
            "No labels, frozen releases, source events or other inputs modified."])
    (out/"manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    print(json.dumps(build(Path(__file__).resolve().parents[2])))
