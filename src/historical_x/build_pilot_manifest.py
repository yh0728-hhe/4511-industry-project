"""Build the 20-row PENDING Historical X Evidence Packet manifest.

PURPOSE
    Turn the committed pilot_20_selection.json into 20 structurally valid,
    outcome-blind, evidence-free Evidence Packet skeletons. No source is
    fabricated here: evidence_items is an empty list for every row, and
    unknowns records exactly what has not been collected yet. This is a
    structural placeholder, not a collected dataset.

INPUT
    data/metadata/pilot_20/pilot_20_selection.json (output of select_pilot_20.py)

OUTPUT
    data/metadata/pilot_20/pilot_20_manifest.json       (20 PENDING packets)
    data/metadata/pilot_20/evidence_packet.schema.v2.json (reference JSON Schema)

USAGE
    python src/historical_x/build_pilot_manifest.py
"""

import argparse
import json
import os
import subprocess

from evidence_packet_schema import (CUTOFF_DATE, SCHEMA_VERSION,
                                     build_json_schema, validate_packet)

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(REPO_ROOT, "data", "metadata", "pilot_20")
SELECTION_PATH = os.path.join(OUT_DIR, "pilot_20_selection.json")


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


def build_manifest(selection, generated_from_commit):
    provenance = {
        "source_spreadsheet": selection["source_file"],
        "source_spreadsheet_sha256_lf": selection["source_sha256_lf"],
        "selection_file": "data/metadata/pilot_20/pilot_20_selection.json",
        "generated_from_commit": generated_from_commit,
    }
    packets = []
    for row in selection["selected"]:
        packets.append({
            "schema_version": SCHEMA_VERSION,
            "company_id": row["yc_link"],
            "company_name": row["company_name"],
            "company_website": row["company_website"],
            "tags": row["tags"],
            "primary_tag_stratum": row["stratum"],
            "cutoff_date": CUTOFF_DATE,
            "packet_status": "PENDING",
            "evidence_items": [],
            "unknowns": [
                "No Historical X evidence has been collected for this company yet.",
                "Publication/capture/availability dates for any source are unknown until collection runs.",
                "No fetch, scrape, or search was performed to produce this manifest row.",
            ],
            "provenance": provenance,
        })
    return packets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--selection", default=SELECTION_PATH)
    parser.add_argument("--out-dir", default=OUT_DIR)
    args = parser.parse_args()

    with open(args.selection, encoding="utf-8") as f:
        selection = json.load(f)

    commit = git_head_commit()
    packets = build_manifest(selection, commit)

    errors = []
    for i, p in enumerate(packets):
        errs = validate_packet(p)
        for e in errs:
            errors.append("packet[%d] (%s): %s" % (i, p["company_id"], e))
    if errors:
        raise SystemExit("manifest failed schema validation:\n" + "\n".join(errors))

    manifest_path = os.path.join(args.out_dir, "pilot_20_manifest.json")
    with open(manifest_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump({
            "schema_version": SCHEMA_VERSION,
            "cutoff_date": CUTOFF_DATE,
            "generated_from_commit": commit,
            "packet_count": len(packets),
            "packets": packets,
        }, f, indent=2, ensure_ascii=False)
        f.write("\n")

    schema_path = os.path.join(args.out_dir, "evidence_packet.schema.v2.json")
    with open(schema_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(build_json_schema(), f, indent=2, ensure_ascii=False)
        f.write("\n")

    print("wrote %s (%d packets, all PENDING, 0 schema errors)" % (manifest_path, len(packets)))
    print("wrote %s" % schema_path)


if __name__ == "__main__":
    main()
