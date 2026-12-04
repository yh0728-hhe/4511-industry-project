"""Offline X-02 role/date review; candidate start eligibility is not tenure proof."""
import argparse
import calendar
from collections import Counter, defaultdict
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import subprocess

CUTOFF = date(2024, 4, 4)
INPUT_COMMIT = "85f8b5a241d0d74b10b48bc4529fff62861e199d"
PEOPLE = "data/interim/historical_x/x_founders_people.csv"
COMPANIES = "data/interim/historical_x/x_founders_company.csv"
IDENTITIES = "results/candidates/funding_y_crunchbase_unified/company_labels.csv"
OUT = "results/candidates/historical_x_people_review"


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def date_bounds(value, precision):
    """Full possible interval, never interpret year/month placeholders as exact."""
    d = date.fromisoformat(value)
    if d.isoformat() != value:
        raise ValueError("Noncanonical date")
    if precision == "day":
        return d, d
    if precision == "month":
        return date(d.year, d.month, 1), date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])
    if precision == "year":
        return date(d.year, 1, 1), date(d.year, 12, 31)
    raise ValueError("Missing/unknown date precision")


def classify(row, identity):
    reasons = []
    try:
        low, high = date_bounds(row["started_on"], row["date_precision"])
        if low > CUTOFF:
            reasons.append("START_AFTER_CUTOFF")
        elif high > CUTOFF:
            reasons.append("START_INTERVAL_CROSSES_CUTOFF")
    except (ValueError, TypeError):
        low = high = None
        reasons.append("START_DATE_UNVERIFIABLE")
    title = row["role_title"].strip().lower()
    founder = bool(re.search(r"\b(?:co[\s-]*)?founder\b", title))
    external = bool(re.search(r"\b(?:investor|board|advis[oe]r)\b", title))
    if external:
        reasons.append("NON_OPERATING_TITLE_OR_MIXED_ROLE")
    if row["job_type"] not in {"executive", "employee"}:
        reasons.append("NON_OPERATING_JOB_TYPE")
        if founder or re.search(r"\b(?:ceo|cto|coo|president)\b", title):
            reasons.append("OPERATING_TITLE_JOB_TYPE_CONFLICT")
    if not title:
        reasons.append("MISSING_ROLE_TITLE")
    if not row["person_permalink"]:
        reasons.append("MISSING_PERSON_ID")
    if (not identity["cb_permalink"] or row["cb_permalink"] != identity["cb_permalink"]
            or identity["identity_review_required"] == "YES"):
        reasons.append("COMPANY_IDENTITY_UNVERIFIED_OR_CONFLICTING")
    # The producer's flag is independently recomputed, never trusted alone.
    if row["cutoff_boundary_risk"] not in {"YES", "NO"}:
        reasons.append("INVALID_UPSTREAM_BOUNDARY_FLAG")
    return dict(row, start_earliest=low.isoformat() if low else "",
                start_latest=high.isoformat() if high else "",
                founder_title_detected="YES" if founder else "NO",
                review_reasons="|".join(reasons),
                candidate_start_and_role_eligible="NO" if reasons else "YES",
                tenure_at_cutoff_verified="UNKNOWN_END_DATE_NOT_EXPORTED",
                prior_experience_verified="UNKNOWN_PRIOR_ROLE_DATES_NOT_EXPORTED",
                model_ready="NO")


def assemble(people, companies, identities):
    def index(rows):
        d = {r["company_id"]: r for r in rows}
        if len(d) != len(rows):
            raise ValueError("Duplicate company ID")
        return d
    co, ids = index(companies), index(identities)
    if len(co) != 240 or set(co) != set(ids):
        raise ValueError("Exact 240-company membership required")
    audit, eligible, seen = [], [], set()
    for ordinal, row in enumerate(people, 1):
        cid = row["company_id"]
        if cid not in co:
            raise ValueError("Non-cohort person record")
        record = classify(row, ids[cid])
        record["input_data_row"] = str(ordinal)
        key = (cid, row["person_permalink"], row["role_title"], row["started_on"], row["job_type"])
        if key in seen:
            record["candidate_start_and_role_eligible"] = "NO"
            record["review_reasons"] = "|".join(filter(None, [record["review_reasons"], "DUPLICATE_ROLE_RECORD"]))
        seen.add(key)
        audit.append(record)
        if record["candidate_start_and_role_eligible"] == "YES":
            # Prior experience raw strings remain in audit only, not model features.
            eligible.append({k: record[k] for k in (
                "company_id", "cb_permalink", "person_permalink", "person_name",
                "role_title", "job_type", "started_on", "date_precision",
                "start_earliest", "start_latest", "founder_title_detected",
                "tenure_at_cutoff_verified", "model_ready", "evidence_tier", "input_data_row")})
    grouped = defaultdict(list)
    for row in eligible:
        grouped[row["company_id"]].append(row)
    output = []
    for cid in sorted(co):
        rows = grouped[cid]
        people_ids = {r["person_permalink"] for r in rows}
        founders = {r["person_permalink"] for r in rows if r["founder_title_detected"] == "YES"}
        output.append(dict(company_id=cid, name_at_decision=co[cid]["name_at_decision"],
            candidate_role_records=len(rows), candidate_unique_people=len(people_ids),
            candidate_unique_founders=len(founders),
            people_at_cutoff_verified="", repeat_founder_verified="",
            prior_experience_verified="", model_ready="NO",
            evidence_tier="RETROSPECTIVELY_RECORDED" if rows else "NONE_ADMITTED",
            note="Candidate counts are selected registry records, not headcount or verified absence; tenure end dates unavailable."))
    return output, eligible, audit


def build(repo, output=None):
    repo = Path(repo)
    names = [PEOPLE, COMPANIES, IDENTITIES]
    before = {name: sha(repo/name) for name in names}
    for name in names:
        original = subprocess.check_output(["git", "show", INPUT_COMMIT+":"+name], cwd=repo)
        if original.replace(b"\r\n", b"\n") != (repo/name).read_bytes().replace(b"\r\n", b"\n"):
            raise ValueError("Reviewed input modified: " + name)
    companies, eligible, audit = assemble(*(read(repo/name) for name in names))
    output = Path(output) if output else repo/OUT
    output.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for name, rows in (("company_features.csv", companies), ("eligible_people.csv", eligible), ("role_audit.csv", audit)):
        with (output/name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        hashes[name] = sha(output/name)
    manifest = dict(status="CONDITIONAL_CANDIDATE_NOT_MODEL_READY", cutoff_inclusive=CUTOFF.isoformat(),
        input_commit=INPUT_COMMIT, input_sha256=before, output_sha256=hashes,
        cohort=len(companies), input_role_records=len(audit), eligible_role_records=len(eligible),
        excluded_role_records=len(audit)-len(eligible),
        companies_with_candidate_person=sum(r["candidate_unique_people"] > 0 for r in companies),
        companies_with_candidate_founder=sum(r["candidate_unique_founders"] > 0 for r in companies),
        unique_eligible_people=len({r["person_permalink"] for r in eligible}),
        reason_counts=dict(sorted(Counter(reason for r in audit for reason in r["review_reasons"].split("|") if reason).items())),
        model_ready_companies=0, api_calls=0, model_calls=0,
        limitations=[
            "Role end dates were not exported. Eligible means start interval/role eligible, not independently verified tenure at cutoff.",
            "Prior job dates and titles were flattened away; repeat-founder and prior-experience features are withheld, not false/zero.",
            "Board/advisor/investor roles or contradictory job types are quarantined; founder title evidence retained in audit.",
            "Missing or crossing-cutoff start precision is excluded; coarse dates wholly before cutoff can be conditionally eligible.",
            "Candidate counts use unique person IDs, not role counts; zero admitted records is not zero actual employees/founders.",
            "Retrospective registry evidence is not a historical archived snapshot; no model experiment or full X completion claimed."])
    if before != {name: sha(repo/name) for name in names}:
        raise ValueError("Inputs changed during review")
    (output/"manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True)+"\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=".")
    p.add_argument("--output")
    args = p.parse_args()
    manifest = build(args.repo, args.output)
    print(json.dumps({k: manifest[k] for k in ("cohort", "input_role_records", "eligible_role_records", "excluded_role_records", "companies_with_candidate_person", "companies_with_candidate_founder", "reason_counts", "model_ready_companies")}))
