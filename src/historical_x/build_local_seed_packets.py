"""Build local historical spreadsheet OBSERVATION seeds for the reviewed 20.

PURPOSE
    For the 20 companies already selected and reviewed in
    pilot_20_selection.json (pilot_20_v2), record the *literal* cell values
    that exist in the locked 2024-03-25 W24 spreadsheet row for each company,
    as a PENDING Evidence Packet seed. This is NOT independently verified
    point-in-time external evidence: it is a local observation of one
    already-committed spreadsheet, nothing more.

WHAT THIS DOES NOT DO
    - It does not fetch, scrape, or search anything external.
    - It does not infer founder identity, traction, funding, current status
      or market size from a link or a blank cell.
    - It does not set any evidence date. publication_date, capture_date and
      availability_date are always null: the spreadsheet's 2024-03-25
      snapshot label is not proof those cells were externally published,
      captured, or available on that date.
    - It never sets packet_status to COLLECTED.

INPUT (the only files this script reads)
    data/processed/w24_spreadsheet_2024-03-25.csv   (original 240-row cohort)
    data/metadata/pilot_20/pilot_20_selection.json   (reviewed pilot_20_v2 selection)

OUTPUT
    data/metadata/pilot_20/pilot_20_local_seed_packets.json
    (data/metadata/pilot_20/pilot_20_manifest.json, the prior empty-evidence
    manifest, is never written by this script.)

USAGE
    python src/historical_x/build_local_seed_packets.py                  # all 20
    python src/historical_x/build_local_seed_packets.py --only-company heypurple
    python src/historical_x/build_local_seed_packets.py --commit <sha>    # pin a different authorized input commit

    Provenance defaults to AUTHORIZED_INPUT_COMMIT (this task's controller
    input commit), not the current HEAD, so rerunning after the controller
    stages or commits further work does not silently change provenance or
    the mirror URL away from the commit that was actually authorized.
"""

import argparse
import csv
import json
import os
import subprocess

from evidence_packet_schema import CUTOFF_DATE, SCHEMA_VERSION, validate_packet

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE_CSV = os.path.join(REPO_ROOT, "data", "processed", "w24_spreadsheet_2024-03-25.csv")
OUT_DIR = os.path.join(REPO_ROOT, "data", "metadata", "pilot_20")
SELECTION_PATH = os.path.join(OUT_DIR, "pilot_20_selection.json")
OUTPUT_PATH = os.path.join(OUT_DIR, "pilot_20_local_seed_packets.json")

# The only columns read. Founder-link cells are carried verbatim and never
# used to infer a founder's identity.
COLUMNS_READ = [
    "Company Name", "Company Website", "YC Link", "Short Description",
    "Tags", "Location", "Date Launched",
    "Founder Link 1", "Founder Link 2", "Founder Link 3",
]

GITHUB_REPO_SLUG = "YueYu-Rose/4511-industry-project"

# The controller's input commit that defined this bounded 30-minute task
# (coordination/results/AUTO30-SEED-TASK.md). Provenance must stay pinned to
# this commit, not to whatever HEAD happens to be when the builder is rerun
# after the controller makes further commits (e.g. staging/review commits).
# A future task with a new authorized input commit must update this constant
# explicitly, not drift to it implicitly via HEAD.
AUTHORIZED_INPUT_COMMIT = "bc6d829a0ab24cac6d3cd3b74d9a9cff4a869beb"


def git_head_commit():
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
            capture_output=True, text=True, timeout=10,
        )
        if out.returncode == 0:
            return out.stdout.strip()
    except Exception:
        pass
    return "unknown"


def git_show_blob_sha256_lf(commit, source_rel_path, cwd=REPO_ROOT):
    """SHA256 (LF-normalized) of source_rel_path as it existed at commit,
    read straight from git history rather than the working tree. Returns
    None if git cannot produce that blob (bad commit, bad path, etc.)."""
    import hashlib
    try:
        out = subprocess.run(
            ["git", "show", "%s:%s" % (commit, source_rel_path)],
            cwd=cwd, capture_output=True, timeout=10,
        )
    except Exception:
        return None
    if out.returncode != 0:
        return None
    lf = out.stdout.replace(b"\r\n", b"\n")
    return hashlib.sha256(lf).hexdigest()


def sha256_lf(path):
    import hashlib
    with open(path, "rb") as f:
        raw = f.read()
    lf = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(lf).hexdigest(), len(lf)


def load_cohort_rows_by_link(source_path=SOURCE_CSV):
    """Return {yc_link: (row_dict, 1-based_data_row_ordinal)}.

    The ordinal counts CSV *data rows* as parsed by csv.DictReader (quoted
    fields with embedded commas/newlines count as one row), not raw text
    lines, and not the header.
    """
    with open(source_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    return {row["YC Link"]: (row, ordinal) for ordinal, row in enumerate(rows, start=1)}


def mirror_source_url(commit, source_rel_path):
    return "https://github.com/%s/blob/%s/%s" % (GITHUB_REPO_SLUG, commit, source_rel_path)


def build_local_observation(row):
    """Literal cell values only, keyed exactly by the original column names.
    Blank cells are kept as '' (not inferred, not replaced with null)."""
    return {col: row.get(col, "") for col in COLUMNS_READ}


def build_packet(selection_row, cohort_row, row_ordinal, commit, source_sha, source_rel_path):
    mirror_url = mirror_source_url(commit, source_rel_path)
    local_observation = build_local_observation(cohort_row)
    evidence_item = {
        "source_type": "OTHER",
        "source_url": mirror_url,
        "publication_date": None,
        "capture_date": None,
        "availability_date": None,
        "content_summary": (
            "Local observation of this company's own row in the original "
            "2024-03-25 W24 cohort spreadsheet (literal name/website/short "
            "description/tags/location/launch-date/founder-link cells only). "
            "source_url is a present-day GitHub mirror of that spreadsheet "
            "file, NOT a 2024-dated capture and NOT the original YC company "
            "page; it is not evidence that any cell was externally "
            "published, captured, or available on 2024-03-25 or earlier."
        ),
        "notes": (
            "Not independently verified point-in-time external evidence. "
            "No founder identity, traction, funding, current status, or "
            "market size is inferred from this row's links or blank cells."
        ),
    }
    unknowns = [
        "This is a local spreadsheet observation only, not independently "
        "verified point-in-time external evidence; no packet built from it "
        "may be admitted to a model or decision.",
        "publication_date/capture_date/availability_date are null: the "
        "2024-03-25 snapshot label on the source file is not proof these "
        "cells were externally published, captured, or available on or "
        "before that date.",
        "Founder identity is not inferred from Founder Link cells; a blank "
        "Founder Link cell is not evidence that a company has no founder.",
        "Traction, funding, current status, and market size are not read "
        "from or inferred from this row; they are out of scope for this "
        "seed packet.",
        "The mirror_source_url in provenance is a present-day GitHub blob "
        "URL and was never available at the 2024-04-04 decision cutoff; it "
        "must not be read as an original YC page or a dated capture.",
    ]
    provenance = {
        "source_spreadsheet": source_rel_path,
        "source_spreadsheet_sha256_lf": source_sha,
        "generated_from_commit": commit,
        "selection_file": "data/metadata/pilot_20/pilot_20_selection.json",
        "input_commit": commit,
        "source_data_row_ordinal": row_ordinal,
        "original_yc_url": selection_row["yc_link"],
        "columns_read": COLUMNS_READ,
        "mirror_source_url": mirror_url,
        "mirror_source_url_label": (
            "present-day GitHub mirror of the original spreadsheet file at "
            "the controller's input commit; NOT a 2024 capture and NOT the "
            "original YC company page"
        ),
    }
    return {
        "schema_version": SCHEMA_VERSION,
        "company_id": selection_row["yc_link"],
        "company_name": selection_row["company_name"],
        "company_website": selection_row["company_website"],
        "tags": selection_row["tags"],
        "primary_tag_stratum": selection_row["stratum"],
        "cutoff_date": CUTOFF_DATE,
        "packet_status": "PENDING",
        "evidence_items": [evidence_item],
        "unknowns": unknowns,
        "provenance": provenance,
        "local_observation": local_observation,
    }


def build_all(selection=None, only_company=None, source_path=SOURCE_CSV,
              selection_path=SELECTION_PATH, commit=None):
    """Pure function: inputs in, packet list out. Re-callable by the
    validator/tests/orchestration script without writing to disk."""
    if selection is None:
        with open(selection_path, encoding="utf-8") as f:
            selection = json.load(f)
    rows_by_link = load_cohort_rows_by_link(source_path)
    source_rel_path = os.path.relpath(source_path, REPO_ROOT).replace(os.sep, "/")
    source_sha, _ = sha256_lf(source_path)
    # Default to the authorized controller input commit for this task, not
    # HEAD: HEAD drifts as the controller stages/commits further work, which
    # would silently move provenance away from the commit that was actually
    # authorized. Callers (e.g. a future task) can still pass an explicit
    # commit to pin to a different authorized input.
    commit = commit or AUTHORIZED_INPUT_COMMIT

    selected = selection["selected"]
    if only_company is not None:
        needle = only_company.strip().lower()
        selected = [
            r for r in selected
            if needle == r["yc_link"].strip().lower()
            or needle == r["company_name"].strip().lower()
            or needle in r["yc_link"].strip().lower()
        ]
        if not selected:
            raise ValueError("no selected company matches --only-company=%r" % only_company)

    packets = []
    for row in selected:
        link = row["yc_link"]
        if link not in rows_by_link:
            raise ValueError("selected company_id not found in source cohort: %s" % link)
        cohort_row, ordinal = rows_by_link[link]
        packets.append(build_packet(row, cohort_row, ordinal, commit, source_sha, source_rel_path))
    return packets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", default=SELECTION_PATH)
    parser.add_argument("--source", default=SOURCE_CSV)
    parser.add_argument("--out", default=OUTPUT_PATH)
    parser.add_argument("--commit", default=AUTHORIZED_INPUT_COMMIT,
                         help="Controller input commit to record in provenance. Defaults to "
                              "this task's authorized input commit (%s); only override to pin "
                              "to a different, separately authorized input commit." % AUTHORIZED_INPUT_COMMIT)
    parser.add_argument("--only-company", default=None,
                         help="Build/validate a single company by YC link or name, printing the packet instead of writing the full 20-company file.")
    args = parser.parse_args()

    packets = build_all(only_company=args.only_company, source_path=args.source,
                         selection_path=args.selection, commit=args.commit)

    errors = []
    for i, p in enumerate(packets):
        for e in validate_packet(p):
            errors.append("packet[%d] (%s): %s" % (i, p["company_id"], e))
    if errors:
        raise SystemExit("seed packet(s) failed schema validation:\n" + "\n".join(errors))

    if args.only_company:
        print(json.dumps(packets[0], indent=2, ensure_ascii=False))
        print("\n0 schema errors for 1 company (--only-company=%r); not written to disk." % args.only_company)
        return

    with open(args.out, "w", encoding="utf-8", newline="\n") as f:
        json.dump({
            "schema_version": SCHEMA_VERSION,
            "cutoff_date": CUTOFF_DATE,
            "generated_from_commit": args.commit,
            "packet_count": len(packets),
            "note": (
                "Local historical spreadsheet OBSERVATION seeds. NOT "
                "independently verified point-in-time external evidence. "
                "All packets are PENDING with null evidence dates."
            ),
            "packets": packets,
        }, f, indent=2, ensure_ascii=False)
        f.write("\n")

    print("wrote %s (%d packets, all PENDING, 0 schema errors)" % (args.out, len(packets)))


if __name__ == "__main__":
    main()
