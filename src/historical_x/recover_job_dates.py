"""Offline X-03 job-date recovery from cached Crunchbase jobs responses.

Reads only the local raw_cache JSON files already fetched (no API calls, no
keys). Produces per-job dated evidence, a cohort-staff/company feature table,
and a repeat-founder candidate table, all tagged RETROSPECTIVELY_RECORDED. A
missing ended_on means "no end was exported", never "verified ongoing";
nothing here is model-ready.
"""
import argparse
import calendar
import csv
from collections import defaultdict
from datetime import date
import hashlib
import json
from pathlib import Path
import re

CUTOFF = date(2024, 4, 4)
RAW_DIR = "data/interim/crunchbase/raw_cache"
EXPECTED_RAW_FILE_COUNTS = {"jobsorg_*.json": 10, "jobsper_*.json": 13}
IDENTITIES = "results/candidates/funding_y_crunchbase_unified/company_labels.csv"
OUT = "results/candidates/historical_x_jobs_dated"

STAFF_JOB_TYPES = {"executive", "employee"}
QUARANTINED_JOB_TYPES = {"board_member", "advisor", "board_observer"}
FOUNDER_RE = re.compile(r"\b(?:co[\s-]*)?founder\b", re.I)
EXTERNAL_TITLE_RE = re.compile(r"\b(?:investor|board|advis[oe]r)\b", re.I)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def date_bounds(value, precision):
    """Full possible interval for a Crunchbase {value, precision} date; never
    treat year/month placeholders as exact days."""
    if not isinstance(value, str) or not value or not isinstance(precision, str) or not precision:
        raise ValueError("Missing date value/precision")
    d = date.fromisoformat(value)
    if d.isoformat() != value:
        raise ValueError("Noncanonical date")
    if precision == "day":
        return d, d
    if precision == "month":
        return date(d.year, d.month, 1), date(d.year, d.month, calendar.monthrange(d.year, d.month)[1])
    if precision == "year":
        return date(d.year, 1, 1), date(d.year, 12, 31)
    raise ValueError("Unknown date precision")


def load_identities(repo):
    """Trusted org_to_company only for identity_review_required == NO rows.
    Also returns a permalink->review_required map across *all* rows so
    ambiguous (review-required) orgs can be explicitly flagged rather than
    silently treated as unknown/ok OTHER evidence."""
    rows = {}
    org_to_company = {}
    org_review_required = {}
    company_ids_seen = []
    with (repo / IDENTITIES).open(encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            company_ids_seen.append(r["company_id"])
            rows[r["company_id"]] = r
            perm = r["cb_permalink"]
            if perm:
                if perm in org_review_required and org_review_required[perm] != r["identity_review_required"]:
                    raise ValueError("Inconsistent identity_review_required for same cb_permalink")
                org_review_required[perm] = r["identity_review_required"]
                if r["identity_review_required"] == "NO":
                    if perm in org_to_company and org_to_company[perm] != r["company_id"]:
                        raise ValueError("Ambiguous cb_permalink across company_id")
                    org_to_company[perm] = r["company_id"]
    if len(set(company_ids_seen)) != len(company_ids_seen):
        raise ValueError("Duplicate company_id in identity CSV")
    return rows, org_to_company, org_review_required


def load_raw_jobs(repo):
    """Every cached job entity, with its source cache file name/hash. No
    dedup here: duplicate/conflicting job uuids across files are detected by
    the caller, not silently collapsed. Cache completeness (declared `count`
    vs entities actually present) is recorded per file; a missing expected
    cache file fails the build rather than publishing a silently-incomplete
    dataset."""
    raw_dir = repo / RAW_DIR
    entries = []
    completeness = []
    for pattern, expected_n in EXPECTED_RAW_FILE_COUNTS.items():
        paths = sorted(raw_dir.glob(pattern))
        if len(paths) != expected_n:
            raise ValueError(
                f"Missing expected raw cache files for {pattern}: found {len(paths)}, expected {expected_n}")
        for path in paths:
            cache_sha = sha(path)
            data = json.loads(path.read_text(encoding="utf-8"))
            declared = data.get("count")
            actual = len(data["entities"])
            completeness.append(dict(file=path.name, declared_count=declared, entities_returned=actual,
                                      complete=declared == actual))
            for entity in data["entities"]:
                entries.append((entity, path.name, cache_sha))
    return entries, completeness


def extract(entity, cache_file, cache_sha):
    p = entity["properties"]
    job_uuid = p["identifier"]["uuid"]
    job_permalink = p["identifier"].get("permalink", "")
    person = p["person_identifier"]
    org = p["organization_identifier"]
    if not all(isinstance(value, str) and value.strip()
               for value in (job_uuid, person.get("uuid"), org.get("uuid"))):
        raise ValueError("Missing or invalid job/person/org UUID")
    started = p.get("started_on") or {}
    ended = p.get("ended_on") or {}
    return dict(
        job_uuid=job_uuid, job_permalink=job_permalink,
        person_uuid=person["uuid"], person_permalink=person.get("permalink", ""),
        person_name=person.get("value", ""),
        org_uuid=org["uuid"], org_permalink=org.get("permalink", ""),
        org_name=org.get("value", ""),
        title=p.get("title", "") or "", job_type=p.get("job_type", "") or "",
        started_on_value=started.get("value", ""), started_on_precision=started.get("precision", ""),
        ended_on_value=ended.get("value", ""), ended_on_precision=ended.get("precision", ""),
        source_cache_file=cache_file, source_cache_sha256=cache_sha,
    )


def dedup(records):
    """Dedup by job uuid. Conflicting observations (same uuid, different
    content) are quarantined, never last-write-wins. Other-file lineage for
    the kept copy is preserved (not dropped) even when content is identical
    across files."""
    by_uuid = defaultdict(list)
    aliases = {}
    for r in records:
        for kind in ("person", "org"):
            permalink = r[kind + "_permalink"]
            key = (kind, permalink)
            if permalink and key in aliases and aliases[key] != r[kind + "_uuid"]:
                raise ValueError("Identifier permalink maps to conflicting UUIDs")
            if permalink:
                aliases[key] = r[kind + "_uuid"]
        by_uuid[r["job_uuid"]].append(r)
    kept, conflicted = [], []
    compare_keys = ("person_uuid", "org_uuid", "title", "job_type",
                    "started_on_value", "started_on_precision",
                    "ended_on_value", "ended_on_precision")
    for job_uuid, group in by_uuid.items():
        first = {k: group[0][k] for k in compare_keys}
        if all({k: g[k] for k in compare_keys} == first for g in group):
            row = dict(group[0])
            row["all_source_cache_files"] = "|".join(sorted({g["source_cache_file"] for g in group}))
            row["all_source_cache_sha256"] = "|".join(sorted({g["source_cache_sha256"] for g in group}))
            row["source_observations_json"] = json.dumps(sorted({(g["source_cache_file"], g["source_cache_sha256"]) for g in group}), separators=(",", ":"))
            kept.append(row)
        else:
            for g in group:
                g = dict(g)
                g["all_source_cache_files"] = g["source_cache_file"]
                g["all_source_cache_sha256"] = g["source_cache_sha256"]
                g["source_observations_json"] = json.dumps([[g["source_cache_file"], g["source_cache_sha256"]]], separators=(",", ":"))
                conflicted.append(g)
    return kept, conflicted


def start_tier(row):
    value, precision = row["started_on_value"], row["started_on_precision"]
    if not value:
        return None, None, "START_MISSING"
    try:
        low, high = date_bounds(value, precision)
    except ValueError:
        return None, None, "START_DATE_UNVERIFIABLE"
    if low > CUTOFF:
        return low, high, "START_AFTER_CUTOFF"
    if high > CUTOFF:
        return low, high, "START_INTERVAL_CROSSES_CUTOFF"
    return low, high, "START_OK"


def end_tier(row):
    value, precision = row["ended_on_value"], row["ended_on_precision"]
    if not value:
        return None, None, "END_NOT_RECORDED"
    try:
        low, high = date_bounds(value, precision)
    except ValueError:
        return None, None, "END_DATE_UNVERIFIABLE"
    if low > CUTOFF:
        return low, high, "HELD_THROUGH_CUTOFF_END_KNOWN_AFTER"
    if high <= CUTOFF:
        return low, high, "ENDED_BEFORE_CUTOFF"
    return low, high, "END_INTERVAL_UNCERTAIN_AT_CUTOFF"


def classify_job(row, org_to_company, identities, org_review_required=None):
    org_review_required = org_review_required or {}
    s_low, s_high, s_tier = start_tier(row)
    e_low, e_high, e_tier = end_tier(row)
    title_lower = row["title"].lower()
    founder = bool(row["title"]) and bool(FOUNDER_RE.search(title_lower))
    # Missing title is excluded from both founder and external-title detection,
    # never coerced to "no external role".
    external_title = bool(row["title"]) and bool(EXTERNAL_TITLE_RE.search(title_lower))

    conflict_reasons = []
    if not row["title"].strip():
        role_category = "MISSING_TITLE_QUARANTINED"
        conflict_reasons.append("MISSING_ROLE_TITLE")
    elif row["job_type"] in QUARANTINED_JOB_TYPES:
        role_category = "NON_STAFF_QUARANTINED"
        if founder:
            conflict_reasons.append("TITLE_JOBTYPE_CONFLICT_FOUNDER_TITLE_QUARANTINED_JOBTYPE")
    elif external_title:
        # Title overrides job_type trust: an "Investor"/"Board"/"Advisor"
        # title is never counted as staff even when job_type says
        # executive/employee.
        role_category = "NON_STAFF_QUARANTINED"
        if row["job_type"] in STAFF_JOB_TYPES:
            conflict_reasons.append("TITLE_JOBTYPE_CONFLICT_EXTERNAL_TITLE_STAFF_JOBTYPE")
    elif row["job_type"] in STAFF_JOB_TYPES:
        role_category = "STAFF"
    else:
        role_category = "UNKNOWN_JOB_TYPE_QUARANTINED"

    company_id = org_to_company.get(row["org_permalink"], "")
    identity_reason = ""
    org_ambiguous = "NO"
    if not company_id:
        identity_reason = "ORG_NOT_IN_VERIFIED_COHORT_IDENTITY"
        if org_review_required.get(row["org_permalink"]) == "YES":
            org_ambiguous = "YES"
            identity_reason = "ORG_IDENTITY_REVIEW_REQUIRED_AMBIGUOUS"

    # held_at_cutoff is conditional: a missing end is "open per source", not
    # an independently verified ongoing role.
    date_consistency = "OK"
    if s_low is not None and e_low is not None and e_high < s_low:
        date_consistency = "INVERTED_END_BEFORE_START_BLOCKED"

    if date_consistency != "OK":
        held = "INVALID_BLOCKED"
    elif s_tier != "START_OK":
        held = "NO"
    elif e_tier == "END_NOT_RECORDED":
        held = "CONDITIONAL_PER_SOURCE_NOT_VERIFIED"
    elif e_tier == "HELD_THROUGH_CUTOFF_END_KNOWN_AFTER":
        held = "YES"
    elif e_tier == "ENDED_BEFORE_CUTOFF":
        held = "NO"
    else:
        held = "UNCERTAIN"

    reasons = [r for r in (
        s_tier if s_tier != "START_OK" else "", identity_reason, date_consistency if date_consistency != "OK" else "",
        *conflict_reasons) if r]
    return dict(row,
        company_id=company_id,
        start_earliest=s_low.isoformat() if s_low else "",
        start_latest=s_high.isoformat() if s_high else "",
        start_tier=s_tier,
        end_known="YES" if row["ended_on_value"] else "NO",
        end_earliest=e_low.isoformat() if e_low else "",
        end_latest=e_high.isoformat() if e_high else "",
        end_tier=e_tier,
        date_consistency=date_consistency,
        held_at_cutoff_conditional=held,
        role_category=role_category,
        founder_title_detected="YES" if founder else "NO",
        external_title_detected="YES" if external_title else "NO",
        org_identity_ambiguous=org_ambiguous,
        review_reasons="|".join(reasons),
        evidence_tier="RETROSPECTIVELY_RECORDED",
        model_ready="NO")


def repeat_founder_candidates(jobs):
    """Prior founding evidence: same person_uuid (never joined on permalink),
    a DIFFERENT org_uuid than the current cohort role, staff + explicit
    founder title, valid/consistent dates, whose full start interval ends
    strictly before the current role's start interval begins. "Current"
    requires the role to still be held (YES) or conditionally-held-per-source
    (not independently verified) at cutoff -- a role that had already ended
    before cutoff is not a valid "current company" anchor. Ambiguous
    (identity_review_required == YES) prior orgs are explicitly blocked, not
    silently admitted as unknown-OTHER evidence."""
    by_person = defaultdict(list)
    for j in jobs:
        by_person[j["person_uuid"]].append(j)
    out = []
    for person_uuid, rows in by_person.items():
        current = [r for r in rows if r["company_id"] and r["role_category"] == "STAFF"
                   and r["founder_title_detected"] == "YES" and r["start_tier"] == "START_OK"
                   and r["date_consistency"] == "OK"
                   and r["held_at_cutoff_conditional"] in ("YES", "CONDITIONAL_PER_SOURCE_NOT_VERIFIED")]
        for cur in current:
            others = [r for r in rows if r["org_uuid"] != cur["org_uuid"] and r["role_category"] == "STAFF"
                      and r["founder_title_detected"] == "YES" and r["start_tier"] == "START_OK"
                      and r["date_consistency"] == "OK"]
            for prior in others:
                if prior["org_identity_ambiguous"] == "YES":
                    qualifies, note = "NO", "AMBIGUOUS_ORG_IDENTITY_REVIEW_REQUIRED_BLOCKED"
                elif prior["start_latest"] < cur["start_earliest"]:
                    qualifies, note = "YES", "PRIOR_FOUNDING_STRICTLY_BEFORE_CURRENT_START"
                elif prior["start_earliest"] >= cur["start_earliest"]:
                    qualifies, note = "NO", "NOT_BEFORE_CURRENT_START_OR_CONCURRENT"
                else:
                    qualifies, note = "NO", "AMBIGUOUS_OVERLAP_EXCLUDED"
                out.append(dict(
                    company_id=cur["company_id"], person_uuid=person_uuid,
                    person_permalink=cur["person_permalink"],
                    current_job_uuid=cur["job_uuid"],
                    current_held_at_cutoff_conditional=cur["held_at_cutoff_conditional"],
                    current_start_earliest=cur["start_earliest"], current_start_latest=cur["start_latest"],
                    prior_job_uuid=prior["job_uuid"], prior_org_permalink=prior["org_permalink"],
                    prior_org_uuid=prior["org_uuid"], prior_company_id=prior["company_id"],
                    prior_org_identity_ambiguous=prior["org_identity_ambiguous"],
                    prior_start_earliest=prior["start_earliest"], prior_start_latest=prior["start_latest"],
                    prior_end_known=prior["end_known"], prior_end_tier=prior["end_tier"],
                    prior_relation_at_current_start=("COMPLETED_BEFORE_CURRENT_START" if prior["end_latest"] and prior["end_latest"] < cur["start_earliest"] else "CONCURRENT_AT_CURRENT_START" if prior["end_earliest"] and prior["end_earliest"] > cur["start_latest"] else "END_UNKNOWN_OR_INTERVAL_OVERLAP"),
                    repeat_founder_qualifies=qualifies, note=note,
                    evidence_tier="RETROSPECTIVELY_RECORDED"))
    return out


def company_job_features(identities, jobs, repeat_founders):
    """One row per cohort company_id (240 rows), cohort-staff only -- never
    mixing in OTHER-org/non-staff rows. Counts are unique person_uuid, not
    role-record counts; missing data is UNKNOWN, never coerced to zero."""
    by_company = defaultdict(list)
    for j in jobs:
        if (j["company_id"] and j["role_category"] == "STAFF"
                and j["held_at_cutoff_conditional"] in ("YES", "CONDITIONAL_PER_SOURCE_NOT_VERIFIED")):
            by_company[j["company_id"]].append(j)
    rf_qualifying_by_company = defaultdict(set)
    for r in repeat_founders:
        if r["repeat_founder_qualifies"] == "YES":
            rf_qualifying_by_company[r["company_id"]].add(r["person_uuid"])
    out = []
    for cid in sorted(identities):
        rows = by_company.get(cid, [])
        people = {r["person_uuid"] for r in rows}
        held_yes = {r["person_uuid"] for r in rows if r["held_at_cutoff_conditional"] == "YES"}
        held_conditional = {r["person_uuid"] for r in rows
                             if r["held_at_cutoff_conditional"] == "CONDITIONAL_PER_SOURCE_NOT_VERIFIED"}
        out.append(dict(
            company_id=cid,
            eligible_cohort_staff_role_records_observed=len(rows),
            eligible_cohort_staff_unique_people_observed=len(people),
            cohort_staff_held_yes_end_known_after_cutoff_unique_people=len(held_yes) if held_yes else "",
            cohort_staff_held_conditional_not_verified_unique_people=len(held_conditional) if held_conditional else "",
            repeat_founder_qualifying_unique_people=len(rf_qualifying_by_company[cid]) if rf_qualifying_by_company.get(cid) else "",
            repeat_founder_evidence_status="POSITIVE_DATED_EVIDENCE" if rf_qualifying_by_company.get(cid) else "UNKNOWN_NO_QUALIFYING_CACHED_EVIDENCE",
            observed_records_only="YES_NOT_MEASURED_HEADCOUNT",
            evidence_tier="RETROSPECTIVELY_RECORDED" if rows else "NONE_ADMITTED",
            model_ready="NO"))
    return out


def build(repo, output=None):
    repo = Path(repo)
    identities, org_to_company, org_review_required = load_identities(repo)
    if len(identities) != 240 or not all(identities):
        raise ValueError("Expected exact 240-company identity cohort")
    raw_entries, cache_completeness = load_raw_jobs(repo)
    extracted = [extract(e, f, h) for e, f, h in raw_entries]
    kept, conflicted = dedup(extracted)
    jobs = [classify_job(r, org_to_company, identities, org_review_required) for r in kept]
    conflicted_classified = []
    for r in conflicted:
        c = classify_job(r, org_to_company, identities, org_review_required)
        c["review_reasons"] = "|".join(filter(None, [c["review_reasons"], "CONFLICTING_DUPLICATE_JOB"]))
        conflicted_classified.append(c)
    repeat_founders = repeat_founder_candidates(jobs)
    company_features = company_job_features(identities, jobs, repeat_founders)

    output = Path(output) if output else repo / OUT
    output.mkdir(parents=True, exist_ok=True)
    job_fields = list(jobs[0]) if jobs else list(conflicted_classified[0]) if conflicted_classified else []
    with (output / "job_date_evidence.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=job_fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(jobs, key=lambda r: r["job_uuid"]))
    with (output / "conflicting_duplicate_jobs.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=job_fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(conflicted_classified, key=lambda r: r["job_uuid"]))
    rf_fields = list(repeat_founders[0]) if repeat_founders else [
        "company_id", "person_uuid", "person_permalink", "current_job_uuid",
        "current_held_at_cutoff_conditional", "current_start_earliest", "current_start_latest",
        "prior_job_uuid", "prior_org_permalink", "prior_org_uuid", "prior_company_id",
        "prior_org_identity_ambiguous", "prior_start_earliest",
        "prior_start_latest", "prior_end_known", "prior_end_tier", "prior_relation_at_current_start",
        "repeat_founder_qualifies", "note", "evidence_tier"]
    with (output / "repeat_founder_candidates.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rf_fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(sorted(repeat_founders, key=lambda r: (r["company_id"], r["person_uuid"])))
    cf_fields = list(company_features[0])
    with (output / "company_job_features.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cf_fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(company_features)

    hashes = {name: sha(output / name) for name in
              ("job_date_evidence.csv", "conflicting_duplicate_jobs.csv",
               "repeat_founder_candidates.csv", "company_job_features.csv")}
    source_files = sorted({f for _, f, _ in raw_entries})

    cohort_staff_jobs = [r for r in jobs if r["company_id"] and r["role_category"] == "STAFF"]
    held_yes_jobs = [r for r in cohort_staff_jobs if r["held_at_cutoff_conditional"] == "YES"]
    held_cond_jobs = [r for r in cohort_staff_jobs
                       if r["held_at_cutoff_conditional"] == "CONDITIONAL_PER_SOURCE_NOT_VERIFIED"]

    manifest = dict(
        status="DERIVED_EVIDENCE_NOT_MODEL_READY", cutoff_inclusive=CUTOFF.isoformat(),
        api_calls=0, model_calls=0,
        builder_source_sha256=sha(Path(__file__)),
        identity_csv_sha256=sha(repo / IDENTITIES),
        raw_cache_files_read=source_files,
        raw_cache_sha256={f: sha(repo / RAW_DIR / f) for f in source_files},
        raw_cache_completeness=cache_completeness,
        raw_cache_all_files_complete=all(c["complete"] for c in cache_completeness),
        output_sha256=hashes,
        total_raw_job_entities=len(extracted),
        unique_job_uuids=len(kept) + len({r["job_uuid"] for r in conflicted}),
        deduped_jobs_kept=len(kept),
        conflicting_duplicate_job_uuids=len({r["job_uuid"] for r in conflicted}),
        jobs_held_at_cutoff_yes=sum(r["held_at_cutoff_conditional"] == "YES" for r in jobs),
        jobs_held_at_cutoff_conditional_not_verified=sum(
            r["held_at_cutoff_conditional"] == "CONDITIONAL_PER_SOURCE_NOT_VERIFIED" for r in jobs),
        jobs_held_at_cutoff_uncertain=sum(r["held_at_cutoff_conditional"] == "UNCERTAIN" for r in jobs),
        jobs_blocked_invalid_date_inversion=sum(r["date_consistency"] != "OK" for r in jobs),
        jobs_title_jobtype_conflict=sum(bool(r["review_reasons"]) and "TITLE_JOBTYPE_CONFLICT" in r["review_reasons"]
                                         for r in jobs),
        jobs_org_identity_ambiguous=sum(r["org_identity_ambiguous"] == "YES" for r in jobs),
        jobs_quarantined_non_staff=sum(r["role_category"] == "NON_STAFF_QUARANTINED" for r in jobs),
        jobs_matched_to_cohort_company=sum(bool(r["company_id"]) for r in jobs),
        all_dates_cohort_staff_role_records_audit_only=len(cohort_staff_jobs),
        cohort_staff_held_yes_end_known_after_cutoff_role_records=len(held_yes_jobs),
        cohort_staff_held_conditional_not_verified_role_records=len(held_cond_jobs),
        all_dates_cohort_staff_unique_companies_audit_only=len({r["company_id"] for r in cohort_staff_jobs}),
        cohort_staff_unique_companies_held_yes=len({r["company_id"] for r in held_yes_jobs}),
        cohort_staff_unique_companies_held_conditional=len({r["company_id"] for r in held_cond_jobs}),
        cohort_staff_unique_companies_held_yes_or_conditional_union=len(
            {r["company_id"] for r in held_yes_jobs} | {r["company_id"] for r in held_cond_jobs}),
        all_dates_cohort_staff_unique_people_audit_only=len({r["person_uuid"] for r in cohort_staff_jobs}),
        repeat_founder_candidate_pairs=len(repeat_founders),
        repeat_founder_qualifying_pairs=sum(r["repeat_founder_qualifies"] == "YES" for r in repeat_founders),
        repeat_founder_qualifying_unique_companies=len(
            {r["company_id"] for r in repeat_founders if r["repeat_founder_qualifies"] == "YES"}),
        repeat_founder_qualifying_unique_people=len(
            {r["person_uuid"] for r in repeat_founders if r["repeat_founder_qualifies"] == "YES"}),
        limitations=[
            "Source is a previously-fetched raw jobs cache (jobsorg_*/jobsper_*), not a fresh API pull; "
            "coverage is whatever that cache happened to contain, not exhaustive. A missing expected cache "
            "file makes the build fail rather than publish a silently-incomplete dataset.",
            "Missing ended_on means no end was exported by the source, never independently verified ongoing.",
            "held_at_cutoff_conditional=CONDITIONAL_PER_SOURCE_NOT_VERIFIED must not be read as a confirmed "
            "active-at-cutoff headcount; it is a source-conditional count, not measured headcount.",
            "jobs_held_at_cutoff_yes/conditional totals are across ALL jobs in the cache (cohort staff, "
            "OTHER-org prior employers, and non-staff rows combined); only the cohort_staff_* counters are "
            "scoped to verified-identity cohort staff roles.",
            "Org identity is only trusted where company_labels.csv marks identity_review_required=NO; "
            "identity_review_required=YES orgs are explicitly flagged org_identity_ambiguous and blocked "
            "from repeat-founder qualification, never treated as unknown-but-ok OTHER evidence; all other "
            "unmatched jobs are kept as uncategorized OTHER-org evidence, not dropped.",
            "Board/advisor/board_observer job_type rows, and any row whose title matches "
            "investor|board|advisor regardless of job_type, are quarantined out of staff/founder role "
            "counts even when the title says founder/CEO or the job_type says executive/employee; the "
            "conflict is recorded in review_reasons, and the title is retained as evidence only.",
            "Repeat-founder qualification requires the prior role's full start interval to end strictly "
            "before the current role's start interval begins; overlapping or concurrent founding is "
            "excluded, not assumed prior. 'Current' additionally requires the cohort role to be held YES "
            "or CONDITIONAL_PER_SOURCE_NOT_VERIFIED at cutoff (not already ended before cutoff).",
            "Prior-founding dates with the start interval entirely after the end interval "
            "(date_consistency != OK) are blocked from both tenure and repeat-founder features, never "
            "silently used.",
            "Company feature records are restricted to cutoff-held/conditionally-held staff. Blank positive-history/end-tier counts mean unknown, not zero people or no prior experience.",
            "Raw provider JSON itself is not redistributed; only derived identifiers/dates/hashes are "
            "written here."])
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--repo", default=".")
    p.add_argument("--output")
    args = p.parse_args()
    manifest = build(args.repo, args.output)
    print(json.dumps({k: manifest[k] for k in (
        "total_raw_job_entities", "deduped_jobs_kept", "conflicting_duplicate_job_uuids",
        "all_dates_cohort_staff_role_records_audit_only", "cohort_staff_held_yes_end_known_after_cutoff_role_records",
        "cohort_staff_held_conditional_not_verified_role_records",
        "all_dates_cohort_staff_unique_companies_audit_only", "all_dates_cohort_staff_unique_people_audit_only",
        "jobs_matched_to_cohort_company", "repeat_founder_qualifying_pairs",
        "repeat_founder_qualifying_unique_companies", "repeat_founder_qualifying_unique_people")}))
