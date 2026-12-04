"""Offline validator for the 20-company Historical X pilot skeleton.

Checks performed (stdlib only, no network, no model calls):
    1. Determinism      - re-running the selection logic against the same
                           source file reproduces the committed selection
                           exactly (same 20 IDs, same order).
    2. Cohort membership - every packet's company_id is present verbatim in
                           the original 240-row 2024-03-25 spreadsheet.
    3. Uniqueness        - exactly 20 unique company_id values.
    4. Status            - every packet's packet_status is PENDING.
    5. Schema            - every packet passes evidence_packet_schema.validate_packet.
    6. Leakage rejection - validate_evidence_item rejects a synthetic
                           evidence item dated after the 2024-04-04 cutoff,
                           and accepts one dated on/before it.

USAGE
    python src/historical_x/validate_pilot_packets.py
Exit code 0 if all checks pass, 1 otherwise.
"""

import csv
import json
import os
import sys

from evidence_packet_schema import CUTOFF_DATE, validate_evidence_item, validate_packet
from select_pilot_20 import run_selection

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE_CSV = os.path.join(REPO_ROOT, "data", "processed", "w24_spreadsheet_2024-03-25.csv")
OUT_DIR = os.path.join(REPO_ROOT, "data", "metadata", "pilot_20")
SELECTION_PATH = os.path.join(OUT_DIR, "pilot_20_selection.json")
MANIFEST_PATH = os.path.join(OUT_DIR, "pilot_20_manifest.json")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_cohort_ids(source_path=SOURCE_CSV):
    with open(source_path, newline="", encoding="utf-8") as f:
        return {row["YC Link"] for row in csv.DictReader(f)}


def check_determinism(selection):
    fresh = run_selection(SOURCE_CSV)
    committed_ids = [s["yc_link"] for s in selection["selected"]]
    fresh_ids = [s["yc_link"] for s in fresh["selected"]]
    if committed_ids != fresh_ids:
        return ["determinism FAILED: re-run selection differs from committed selection"]
    return []


def check_cohort_membership(manifest, cohort_ids):
    errors = []
    for p in manifest["packets"]:
        if p["company_id"] not in cohort_ids:
            errors.append("company_id not found in original 240-row cohort: %s" % p["company_id"])
    return errors


def check_uniqueness(manifest):
    ids = [p["company_id"] for p in manifest["packets"]]
    errors = []
    if len(ids) != 20:
        errors.append("manifest has %d packets, expected exactly 20" % len(ids))
    if len(set(ids)) != len(ids):
        errors.append("manifest contains duplicate company_id values")
    return errors


def check_all_pending(manifest):
    errors = []
    for p in manifest["packets"]:
        if p["packet_status"] != "PENDING":
            errors.append("packet %s has status %r, expected PENDING" % (p["company_id"], p["packet_status"]))
    return errors


def check_schema(manifest):
    errors = []
    for p in manifest["packets"]:
        for e in validate_packet(p):
            errors.append("%s: %s" % (p["company_id"], e))
    return errors


def check_leakage_rejection():
    future_item = {
        "source_type": "YC_COMPANY_PAGE", "source_url": "https://example.invalid/future",
        "publication_date": None, "capture_date": "2024-04-05", "availability_date": None,
        "content_summary": "synthetic test item", "notes": "must be rejected",
    }
    past_item = {
        "source_type": "YC_COMPANY_PAGE", "source_url": "https://example.invalid/past",
        "publication_date": None, "capture_date": "2024-04-01", "availability_date": None,
        "content_summary": "synthetic test item", "notes": "must pass",
    }
    errors = []
    future_errors = validate_evidence_item(future_item, CUTOFF_DATE)
    if not any("LEAKAGE REJECTED" in e for e in future_errors):
        errors.append("leakage check FAILED: a post-cutoff evidence item was not rejected")
    past_errors = validate_evidence_item(past_item, CUTOFF_DATE)
    if past_errors:
        errors.append("leakage check FAILED: a valid pre-cutoff evidence item was wrongly rejected: %s" % past_errors)
    return errors


def main():
    selection = load_json(SELECTION_PATH)
    manifest = load_json(MANIFEST_PATH)
    cohort_ids = load_cohort_ids()

    results = {
        "determinism": check_determinism(selection),
        "cohort_membership": check_cohort_membership(manifest, cohort_ids),
        "uniqueness": check_uniqueness(manifest),
        "all_pending": check_all_pending(manifest),
        "schema": check_schema(manifest),
        "leakage_rejection": check_leakage_rejection(),
    }

    all_ok = True
    for name, errors in results.items():
        status = "PASS" if not errors else "FAIL"
        if errors:
            all_ok = False
        print("[%s] %s" % (status, name))
        for e in errors:
            print("    - %s" % e)

    print("RESULT: %s" % ("ALL PASS" if all_ok else "FAILURES PRESENT"))
    sys.exit(0 if all_ok else 1)


if __name__ == "__main__":
    main()
