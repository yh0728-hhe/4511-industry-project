"""Source-specific timing reconstruction, per docs/source_specific_timing_policy.md.

User-approved rule (2026-11-13): SEC first-sale dates are timely. Media and
Crunchbase announcement dates are read as THREE CALENDAR MONTHS late (month-end
clamped), not a 90-day sensitivity. Direct issuer/investor posts with no stated
lag are flagged, not shifted. SPV-only evidence is never promoted to issuer
capital. Explicit original-source closing evidence overrides the project rule
for that event. Existing reviewed date/identity holds remain held; a January 1
shape alone does not establish year precision.

Inputs (read only): results/candidates/funding_y_multisource_v1/{funding_events,
company_labels}.csv.
Outputs: results/candidates/funding_y_jeff_source_adjusted_v1/
  event_ledger.csv, company_adjusted_labels.csv, manifest.json
No network, no API, no model call. Original YA/YB (funding_y_multisource_v1)
untouched; frozen v1 untouched.
"""
import csv
import hashlib
import json
import os
from datetime import date
from urllib.parse import urlsplit

DECISION_CUTOFF = date(2024, 4, 4)
WIN_START = date(2024, 4, 5)
WIN_END = date(2026, 4, 4)
LATE_DISCOVERY_END = date(2026, 7, 4)

IN_DIR = "results/candidates/funding_y_multisource_v1"
EVENTS_IN = os.path.join(IN_DIR, "funding_events.csv")
LABELS_IN = os.path.join(IN_DIR, "company_labels.csv")
OUT = "results/candidates/funding_y_jeff_source_adjusted_v1"
LATE_EVENTS = "data/metadata/source_aware_y_20261113/late_disclosure_events.json"
INTERVAL_REVIEWS = "data/metadata/y_continuous_20261109/primary_occurrence_interval_reviews.json"
INTERVAL_EVENT_IDS = {
    "retell-ai": "retell-seed-disclosure-20240827",
    "yondu": "yondu-seed-disclosure-available-by-20251209",
    "aftercare": "kontractify-hub-safe-public-disclosure-20240510",
}

# Original-source text evidence found during the November 11 handoffs
# (coordination/results/USER-Y28-EARLY-WINDOW-20261111.md, USER-Y-TAIL-CHECK-20261111.md,
# private-repo, read-only). "before_cutoff" means the source itself states the
# transaction closed before Demo Day (2024-04-03/04), independent of the Jeff rule.
EXPLICIT_CLOSING_EVIDENCE = {
    ("RM-hona-2", "2024-05-03"): (
        "before_cutoff",
        'TechCrunch 2024-05-03: "by the time Hona graduated from YC and did its '
        'famed Demo Day, it had already raised a $3 million seed round."',
    ),
    ("fluently", "2024-06-28"): (
        "before_cutoff",
        'TechCrunch 2024-06-28: seed closed "even before Demo Day" (extracted fragment).',
    ),
}

def host_of(url):
    return (urlsplit(url).hostname or "").lower().removeprefix("www.")


def classify_source(ev):
    if ev["evidence_class"] == "SPV_INDIRECT_LEAD":
        return "SPV"
    if ev["evidence_class"] == "ISSUER_SEC_SUPPLEMENTARY" and ev["date_semantics"] in ("SEC_FIRST_SALE_DATE", "TRANSACTION_FIRST_SALE_DATE"):
        return "SEC_ISSUER_FIRST_SALE"
    tier = ev.get("evidence_tier", "")
    if tier in {"COMPANY_ISSUED_ANNOUNCEMENT", "FIRST_PARTY_INVESTOR", "FIRST_PARTY_FOUNDER", "ARCHIVED_SNAPSHOT_FIRST_PARTY"}:
        return "DIRECT_ISSUER_INVESTOR"
    host = host_of(ev["source_url"])
    if host == "crunchbase.com":
        return "CRUNCHBASE"
    if not host:
        return "UNKNOWN"
    if host in {"techcrunch.com", "techinside.com", "fortune.com", "economictimes.indiatimes.com"}:
        return "MEDIA"
    return "UNKNOWN"


def subtract_three_calendar_months(d):
    """Month-end clamped: day is kept unless it overflows the shorter month."""
    y, m = d.year, d.month - 3
    while m <= 0:
        m += 12
        y -= 1
    day = d.day
    last_day = [31, 29 if (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)) else 28,
                31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1]
    return date(y, m, min(day, last_day))


def is_low_precision(ev):
    # Preserve reviewed holds, including Artos's April1 boundary risk. A January1
    # shape alone neither establishes a year-only date nor invalidates a real day.
    return ev.get("date_boundary_risk") == "YES" or ev.get("identity_review") == "HELD"


def window_membership(d, cutoff_check=False):
    if cutoff_check:
        return "OUTSIDE" if d < WIN_START else ("INSIDE" if d <= WIN_END else "OUTSIDE")
    if d < WIN_START or d > WIN_END:
        return "OUTSIDE"
    return "INSIDE"


def build_event_row(ev, occurrence_review=None):
    cid, eid = ev["company_id"], ev["event_id"]
    orig_date = date.fromisoformat(ev["event_date"])
    source_class = classify_source(ev)
    key = (cid, ev["event_date"])
    explicit_kind, explicit_text = EXPLICIT_CLOSING_EVIDENCE.get(key, ("", ""))

    row = {
        "company_id": cid, "event_id": eid, "original_date": ev["event_date"],
        "original_date_semantics": ev["date_semantics"], "source_url": ev["source_url"],
        "source_class": source_class, "evidence_class": ev["evidence_class"],
        "date_boundary_held": "YES" if is_low_precision(ev) else "NO",
        "occurrence_lower_bound": "", "occurrence_upper_bound": "",
        "explicit_closing_evidence": explicit_text,
        "project_rule": "", "adjusted_date": "", "adjusted_date_type": "",
        "window_membership": "", "membership_reason": "",
    }

    if is_low_precision(ev):
        row.update(project_rule="PRESERVE_EXISTING_REVIEW_HOLD", adjusted_date_type="HELD",
            window_membership="HELD", membership_reason="Existing date/identity review remains unresolved; source timing does not resolve it.")
        return row

    if occurrence_review:
        lo = date.fromisoformat(occurrence_review["occurrence_interval_lower"])
        hi = date.fromisoformat(occurrence_review["occurrence_interval_upper"])
        membership = "INSIDE" if WIN_START <= lo <= hi <= WIN_END else ("OUTSIDE" if hi < WIN_START or lo > WIN_END else "HELD")
        row.update(project_rule="EXPLICIT_SOURCE_INTERVAL_OVERRIDE", adjusted_date_type="OBSERVED_SOURCE_INTERVAL",
            occurrence_lower_bound=lo.isoformat(), occurrence_upper_bound=hi.isoformat(),
            explicit_closing_evidence=occurrence_review["source_claim"] if "source_claim" in occurrence_review else occurrence_review["occurrence_date_semantics"],
            window_membership=membership, membership_reason="Source-reported financing interval; bounds are not invented closing days.")
        return row

    if explicit_kind == "before_cutoff":
        row["project_rule"] = "EXPLICIT_SOURCE_OVERRIDE"
        row["adjusted_date"] = ""
        row["adjusted_date_type"] = "OBSERVED"
        row["window_membership"] = "OUTSIDE"
        row["membership_reason"] = "Original source states transaction closed before decision cutoff; overrides any project-rule estimate."
        return row

    if source_class == "SEC_ISSUER_FIRST_SALE":
        row["project_rule"] = "SEC_TIMELY_NO_SHIFT"
        row["adjusted_date"] = orig_date.isoformat()
        row["adjusted_date_type"] = "OBSERVED"
        row["window_membership"] = window_membership(orig_date)
        row["membership_reason"] = "SEC first-sale date used as-is (timely source)."
        return row

    if source_class in ("CRUNCHBASE", "MEDIA"):
        adj = subtract_three_calendar_months(orig_date)
        row["project_rule"] = "MEDIA_CB_MINUS_3_CAL_MONTHS"
        row["adjusted_date"] = adj.isoformat()
        row["adjusted_date_type"] = "PROJECT_RULE_ESTIMATE"
        row["window_membership"] = window_membership(adj)
        row["membership_reason"] = "Project-rule estimate (disclosure date minus 3 calendar months); not an observed closing."
        return row

    if source_class == "DIRECT_ISSUER_INVESTOR":
        row["project_rule"] = "NO_SPECIFIED_LAG"
        row["adjusted_date"] = ""
        row["adjusted_date_type"] = "HELD"
        row["window_membership"] = "HELD"
        row["membership_reason"] = "Direct issuer/investor announcement; Jeff's rule gives no lag for this source class. Held, not shifted."
        return row

    if source_class == "SPV":
        row["project_rule"] = "SPV_NOT_ISSUER_CAPITAL"
        row["adjusted_date"] = ""
        row["adjusted_date_type"] = "HELD"
        row["window_membership"] = "HELD"
        row["membership_reason"] = "SPV/indirect-lead evidence is not issuer capital; not promoted to a transaction date."
        return row

    row["project_rule"] = "UNKNOWN_SOURCE"
    row["adjusted_date"] = ""
    row["adjusted_date_type"] = "HELD"
    row["window_membership"] = "HELD"
    row["membership_reason"] = "Source class could not be determined from the URL/evidence_class; held, not assumed zero."
    return row


def main():
    events = list(csv.DictReader(open(EVENTS_IN, encoding="utf-8")))
    labels = list(csv.DictReader(open(LABELS_IN, encoding="utf-8")))
    if os.path.exists(LATE_EVENTS):
        late_events = json.load(open(LATE_EVENTS, encoding="utf-8"))["events"]
        seen = {e["event_id"] for e in events}
        events.extend(e for e in late_events if e["event_id"] not in seen)
    reviews = json.load(open(INTERVAL_REVIEWS, encoding="utf-8")) if os.path.exists(INTERVAL_REVIEWS) else []
    intervals = {INTERVAL_EVENT_IDS[r["company_id"]]: r for r in reviews
        if r["company_id"] in INTERVAL_EVENT_IDS and r.get("claim_kind") == "EXECUTED_FINANCING"}
    os.makedirs(OUT, exist_ok=True)

    event_rows = [build_event_row(ev, intervals.get(ev["event_id"])) for ev in events]
    cols = list(event_rows[0])
    with open(os.path.join(OUT, "event_ledger.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(event_rows)

    by_company = {}
    for r in event_rows:
        by_company.setdefault(r["company_id"], []).append(r)

    orig_positive_ids = {x["company_id"] for x in labels if x["disclosure_in_window"] == "YES"}
    company_rows = []
    removed, added, held_only = [], [], []
    for x in labels:
        cid = x["company_id"]
        evs = by_company.get(cid, [])
        memberships = {e["window_membership"] for e in evs}
        was_positive = cid in orig_positive_ids
        if "INSIDE" in memberships:
            new_status = "INSIDE"
        elif "OUTSIDE" in memberships and "HELD" not in memberships:
            new_status = "OUTSIDE"
        elif "HELD" in memberships:
            new_status = "HELD"
        else:
            new_status = "NO_EVENT"
        is_adjusted_positive = new_status == "INSIDE"
        if was_positive and not is_adjusted_positive:
            removed.append(cid)
        if not was_positive and is_adjusted_positive:
            added.append(cid)
        if new_status == "HELD":
            held_only.append(cid)
        company_rows.append({
            "company_id": cid, "name_at_decision": x["name_at_decision"],
            "original_disclosure_in_window": x["disclosure_in_window"],
            "adjusted_window_status": new_status,
            "adjusted_positive": "YES" if is_adjusted_positive else "UNKNOWN",
            "status_changed": "YES" if was_positive != is_adjusted_positive else "NO",
            "event_count": len(evs),
            "has_observed_event": "YES" if any(e["adjusted_date_type"] == "OBSERVED" for e in evs) else "NO",
            "has_project_rule_estimate": "YES" if any(e["adjusted_date_type"] == "PROJECT_RULE_ESTIMATE" for e in evs) else "NO",
            "source_reported_in_window_occurrence": "YES" if any(e["window_membership"] == "INSIDE" and e["adjusted_date_type"].startswith("OBSERVED") for e in evs) else "UNKNOWN",
            "in_window_policy_estimate": "YES" if any(e["window_membership"] == "INSIDE" and e["adjusted_date_type"] == "PROJECT_RULE_ESTIMATE" for e in evs) else "UNKNOWN",
        })

    with open(os.path.join(OUT, "company_adjusted_labels.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(company_rows[0]))
        w.writeheader()
        w.writerows(company_rows)

    h = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    manifest = {
        "policy": "docs/source_specific_timing_policy.md (user-approved 2026-11-13)",
        "window": [WIN_START.isoformat(), WIN_END.isoformat()],
        "decision_cutoff": DECISION_CUTOFF.isoformat(),
        "late_discovery_end": LATE_DISCOVERY_END.isoformat(),
        "original_in_window_public_disclosure_count": len(orig_positive_ids),
        "adjusted_positive_count": sum(1 for r in company_rows if r["adjusted_positive"] == "YES"),
        "removed_from_positive": sorted(removed),
        "added_to_positive": sorted(added),
        "held_only_companies": len(held_only),
        "cohort": len(company_rows),
        "source_reported_in_window_companies": sum(r["source_reported_in_window_occurrence"] == "YES" for r in company_rows),
        "policy_estimate_only_companies": sum(r["adjusted_positive"] == "YES" and r["source_reported_in_window_occurrence"] != "YES" for r in company_rows),
        "unknown_companies": sum(r["adjusted_positive"] != "YES" for r in company_rows),
        "verified_financing_negatives": 0,
        "events_total": len(event_rows),
        "events_by_source_class": {},
        "events_by_adjusted_date_type": {},
        "builder_api_calls": 0, "builder_model_calls": 0,
        "collection_attempt_ledger": "data/metadata/source_aware_y_20261113/api_requests.json",
        "scope_audit": "data/metadata/source_aware_y_20261113/cache_scope_audit.json",
        "inputs_sha256": {EVENTS_IN: h(EVENTS_IN), LABELS_IN: h(LABELS_IN)},
        "note": "Candidate output only; original YA/YB and frozen v1 untouched. A project-rule estimate is not an observed closing.",
    }
    for path in (LATE_EVENTS, INTERVAL_REVIEWS, "docs/source_specific_timing_policy.md"):
        if os.path.exists(path):
            manifest["inputs_sha256"][path] = h(path)
    from collections import Counter
    manifest["events_by_source_class"] = dict(Counter(r["source_class"] for r in event_rows))
    manifest["events_by_adjusted_date_type"] = dict(Counter(r["adjusted_date_type"] for r in event_rows))
    json.dump(manifest, open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8", newline=""),
               indent=2, sort_keys=True)
    print(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    raise SystemExit("SUPERSEDED: both-edge lag interpretation withdrawn. Run src/funding/build_late_disclosure_followup.py instead.")
