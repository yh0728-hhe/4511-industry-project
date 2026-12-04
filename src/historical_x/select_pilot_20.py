"""Deterministic, outcome-blind, tag-stratified selection of 20 companies.

PURPOSE
    Select exactly 20 unique companies from the dated 2024-03-25 W24
    spreadsheet for the Historical X pilot skeleton. The sample is a
    diagnostic cross-section of the cohort's primary-tag mix, NOT a claim
    of statistical representativeness.

INPUT (the only file this script reads)
    data/processed/w24_spreadsheet_2024-03-25.csv (240 rows, locked cohort)
    No outcome data, current YC directory, funding data, or any
    post-2024-03-25 file is read. Selection must not depend on anything
    that happened after the decision point.

METHOD
    1. primary_tag(row) = first entry of the Tags column (order as written
       in the source file), or "NO_TAG" if the Tags column is empty.
    2. The NUM_EXPLICIT_STRATA most frequent primary tags become their own
       strata; tie-break on frequency ties is alphabetical ascending. Every
       other primary tag (the long tail) is pooled into one "Other" stratum.
       NUM_EXPLICIT_STRATA=6 is a fixed design constant: with 43 distinct
       primary tags in this cohort, finer stratification would push many
       quotas toward zero; 6 keeps each explicit stratum and "Other" at
       quota >= 1 out of a 20-slot budget.
    3. Each stratum's quota is 20 * stratum_size / 240, rounded by the
       largest-remainder (Hare) method so quotas sum to exactly 20.
       Remainder ties are broken alphabetically by stratum name ascending.
    4. Within a stratum, rows are ordered by SHA-256 of a fixed versioned
       seed + YC Link (URL breaks digest ties). First `quota` rows are selected.
       This tie-break uses only information already in the source row
       (the YC company-page URL) and no outcome, date-of-collection, or
       funding signal, so the selection remains outcome-blind.

OUTPUT
    data/metadata/pilot_20/pilot_20_selection.json  (full machine-readable
        record: strata, quotas, tie-break rule, selected company list)
    data/metadata/pilot_20/pilot_20_selection.csv   (human-readable table)

USAGE
    python src/historical_x/select_pilot_20.py
"""

import argparse
import csv
import datetime
import hashlib
import json
import os
from collections import Counter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOURCE_CSV = os.path.join(REPO_ROOT, "data", "processed", "w24_spreadsheet_2024-03-25.csv")
OUT_DIR = os.path.join(REPO_ROOT, "data", "metadata", "pilot_20")
EXPECTED_COHORT_SIZE = 240
PILOT_SIZE = 20
NUM_EXPLICIT_STRATA = 6
SELECTION_VERSION = "pilot_20_v2"
SELECTION_SEED = "w24-historical-pilot-diagnostic-v2"


def selection_key(row):
    url = row["YC Link"]
    return hashlib.sha256((SELECTION_SEED + "|" + url).encode("utf-8")).hexdigest(), url


def sha256_lf(path):
    """SHA-256 over LF-normalised bytes, matching the repo's existing
    cross-platform checksum convention (docs/metadata/w24_backtest_datasets.md)."""
    with open(path, "rb") as f:
        raw = f.read()
    lf = raw.replace(b"\r\n", b"\n")
    return hashlib.sha256(lf).hexdigest(), len(lf)


def load_cohort(source_path):
    with open(source_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != EXPECTED_COHORT_SIZE:
        raise ValueError(
            "source cohort has %d rows, expected %d; refusing to select "
            "from an unexpected input" % (len(rows), EXPECTED_COHORT_SIZE)
        )
    return rows


def primary_tag(row):
    tags = [t.strip() for t in row.get("Tags", "").split(",") if t.strip()]
    return tags[0] if tags else "NO_TAG"


def compute_strata(rows, num_explicit=NUM_EXPLICIT_STRATA):
    counts = Counter(primary_tag(r) for r in rows)
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    explicit = [name for name, _ in ranked[:num_explicit]]
    stratum_of = {}
    for r in rows:
        tag = primary_tag(r)
        stratum_of[r["YC Link"]] = tag if tag in explicit else "Other"
    stratum_counts = Counter(stratum_of.values())
    return stratum_of, dict(stratum_counts), explicit


def allocate_quota(stratum_counts, total=PILOT_SIZE):
    cohort_size = sum(stratum_counts.values())
    exact = {name: total * count / cohort_size for name, count in stratum_counts.items()}
    floors = {name: int(v) for name, v in exact.items()}
    remainders = {name: exact[name] - floors[name] for name in exact}
    seats_left = total - sum(floors.values())
    order = sorted(remainders.items(), key=lambda kv: (-kv[1], kv[0]))
    quota = dict(floors)
    for name, _ in order[:seats_left]:
        quota[name] += 1
    assert sum(quota.values()) == total
    return quota


def select_companies(rows, stratum_of, quota, explicit_strata):
    stratum_order = explicit_strata + ["Other"]
    by_stratum = {s: [] for s in stratum_order}
    for r in rows:
        by_stratum[stratum_of[r["YC Link"]]].append(r)
    for s in by_stratum:
        by_stratum[s].sort(key=selection_key)

    selected = []
    for s in stratum_order:
        take = quota.get(s, 0)
        for r in by_stratum[s][:take]:
            selected.append((s, r))

    rank = 1
    out = []
    for stratum, r in selected:
        out.append({
            "selection_rank": rank,
            "stratum": stratum,
            "company_name": r["Company Name"],
            "company_website": r["Company Website"],
            "yc_link": r["YC Link"],
            "tags": r["Tags"],
            "primary_tag": primary_tag(r),
            "date_launched": r["Date Launched"],
        })
        rank += 1
    return out


def run_selection(source_path=SOURCE_CSV):
    """Pure function: source path in, selection result out. Re-callable by
    the validator/tests to check determinism without touching disk."""
    rows = load_cohort(source_path)
    stratum_of, stratum_counts, explicit_strata = compute_strata(rows)
    quota = allocate_quota(stratum_counts)
    selected = select_companies(rows, stratum_of, quota, explicit_strata)
    if len(selected) != PILOT_SIZE:
        raise ValueError("selection produced %d rows, expected %d" % (len(selected), PILOT_SIZE))
    ids = [s["yc_link"] for s in selected]
    if len(set(ids)) != len(ids):
        raise ValueError("selection contains duplicate YC Link IDs")
    return {
        "explicit_strata": explicit_strata,
        "stratum_counts": stratum_counts,
        "quota": quota,
        "selected": selected,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", default=SOURCE_CSV)
    parser.add_argument("--out-dir", default=OUT_DIR)
    args = parser.parse_args()

    result = run_selection(args.source)
    sha, size_lf = sha256_lf(args.source)

    os.makedirs(args.out_dir, exist_ok=True)

    metadata = {
        "generated_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "purpose": "diagnostic, outcome-blind, tag-stratified 20-company pilot sample; NOT population-representative",
        "source_file": os.path.relpath(args.source, REPO_ROOT).replace(os.sep, "/"),
        "source_sha256_lf": sha,
        "source_bytes_lf": size_lf,
        "cohort_size": EXPECTED_COHORT_SIZE,
        "pilot_size": PILOT_SIZE,
        "selection_version": SELECTION_VERSION,
        "selection_seed": SELECTION_SEED,
        "num_explicit_strata": NUM_EXPLICIT_STRATA,
        "explicit_strata_by_rank": result["explicit_strata"],
        "stratum_counts": result["stratum_counts"],
        "quota": result["quota"],
        "tie_break_rule": (
            "Explicit-strata selection: tag frequency desc, then tag name asc. "
            "Quota remainder ties: remainder desc, then stratum name asc. "
            "Within-stratum company pick: SHA256(fixed selection_seed + '|' + YC Link), then URL. "
            "No outcome, funding, or post-cutoff data is used anywhere in this rule."
        ),
        "selected": result["selected"],
    }

    json_path = os.path.join(args.out_dir, "pilot_20_selection.json")
    with open(json_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(metadata, f, indent=2, ensure_ascii=False)
        f.write("\n")

    csv_path = os.path.join(args.out_dir, "pilot_20_selection.csv")
    fieldnames = ["selection_rank", "stratum", "company_name", "company_website",
                  "yc_link", "tags", "primary_tag", "date_launched"]
    with open(csv_path, "w", encoding="utf-8", newline="\n") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in result["selected"]:
            writer.writerow(row)

    print("wrote %s (%d selected)" % (json_path, len(result["selected"])))
    print("wrote %s" % csv_path)


if __name__ == "__main__":
    main()
