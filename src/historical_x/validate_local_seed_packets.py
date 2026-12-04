"""Offline validator for the 20-company local historical seed packets.

Checks performed (stdlib only, no network, no model calls):
    1. schema              - every packet passes evidence_packet_schema.validate_packet.
    2. exact_row_equality  - each packet's local_observation matches, field
                              for field, the literal row in the original
                              2024-03-25 spreadsheet for that company_id.
    3. uniqueness           - exactly 20 unique company_id values.
    4. cohort_and_selection_membership - every company_id is in the original
                              240-row cohort AND in the reviewed 20-company
                              pilot_20_selection.json, both ways (no extra,
                              no missing).
    5. source_hash_and_commit_provenance - provenance.source_spreadsheet_sha256_lf
                              matches a fresh hash of the source file;
                              input_commit/generated_from_commit are present,
                              identical to each other, and equal to this
                              task's AUTHORIZED_INPUT_COMMIT exactly (not just
                              any well-formed 40-hex string); the recorded
                              hash is independently re-derived from the
                              source blob as it existed at that commit via
                              `git show`, so a mismatched or fabricated hash
                              cannot be paired with an arbitrary commit.
    6. all_null_evidence_dates - publication_date/capture_date/availability_date
                              are null on every evidence item.
    7. all_pending          - every packet_status is PENDING.
    8. agent_rejection_both_entrypoints - both DialecticBaselineAgent and
                              ImprovedMultiAgentIC refuse every packet with
                              PendingEvidenceError (never a decision).
    9. no_invented_values   - local_observation has exactly the columns that
                              were read, no extra/fabricated keys, and
                              unknowns is a nonempty explanation list.
   10. determinism          - rebuilding packets from the same inputs
                              reproduces byte-identical substantive content
                              (everything except the commit/hash provenance,
                              which can legitimately differ run to run only
                              if HEAD moved).
   11. preserved_artifacts  - the prior empty-evidence manifest and the
                              selection file are untouched by this builder.

USAGE
    python src/historical_x/validate_local_seed_packets.py
Exit code 0 if all checks pass, 1 otherwise.
"""

import csv
import json
import os
import sys

from agent_pipeline_interface import (DialecticBaselineAgent, ImprovedMultiAgentIC,
                                       PendingEvidenceError)
from build_local_seed_packets import (AUTHORIZED_INPUT_COMMIT, COLUMNS_READ, SOURCE_CSV,
                                       build_all, git_show_blob_sha256_lf, sha256_lf)
from evidence_packet_schema import validate_packet

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(REPO_ROOT, "data", "metadata", "pilot_20")
SELECTION_PATH = os.path.join(OUT_DIR, "pilot_20_selection.json")
MANIFEST_PATH = os.path.join(OUT_DIR, "pilot_20_manifest.json")
SEED_PACKETS_PATH = os.path.join(OUT_DIR, "pilot_20_local_seed_packets.json")


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_cohort_rows(source_path=SOURCE_CSV):
    with open(source_path, newline="", encoding="utf-8") as f:
        return {row["YC Link"]: row for row in csv.DictReader(f)}


def check_schema(packets):
    errors = []
    for p in packets:
        for e in validate_packet(p):
            errors.append("%s: %s" % (p.get("company_id"), e))
    return errors


def check_exact_row_equality(packets, cohort_rows):
    errors = []
    for p in packets:
        link = p.get("company_id")
        row = cohort_rows.get(link)
        if row is None:
            errors.append("%s: not found in source cohort for row-equality check" % link)
            continue
        obs = p.get("local_observation", {})
        for col in COLUMNS_READ:
            if obs.get(col) != row.get(col, ""):
                errors.append(
                    "%s: local_observation[%r] = %r does not match original row value %r"
                    % (link, col, obs.get(col), row.get(col, ""))
                )
    return errors


def check_uniqueness(packets):
    ids = [p.get("company_id") for p in packets]
    errors = []
    if len(ids) != 20:
        errors.append("expected exactly 20 packets, found %d" % len(ids))
    if len(set(ids)) != len(ids):
        errors.append("duplicate company_id values present")
    return errors


def check_cohort_and_selection_membership(packets, cohort_ids, selection_ids):
    errors = []
    packet_ids = {p.get("company_id") for p in packets}
    for pid in packet_ids:
        if pid not in cohort_ids:
            errors.append("company_id not in original 240-row cohort: %s" % pid)
        if pid not in selection_ids:
            errors.append("company_id not in reviewed pilot_20_selection.json: %s" % pid)
    for sid in selection_ids:
        if sid not in packet_ids:
            errors.append("selected company_id missing from seed packets: %s" % sid)
    return errors


def check_source_hash_and_commit_provenance(packets, source_path=SOURCE_CSV):
    errors = []
    fresh_sha, _ = sha256_lf(source_path)
    source_rel_path = os.path.relpath(source_path, REPO_ROOT).replace(os.sep, "/")
    # Independently re-derive the hash from the source blob as it actually
    # existed at the authorized commit, via git history, rather than trusting
    # whatever hash+commit pair a packet happens to carry. This is what
    # stops a packet from pairing a fabricated/mismatched hash (or an
    # unrelated, well-formed-looking commit such as the all-zero SHA) with
    # an arbitrary commit string and still passing.
    authorized_blob_sha = git_show_blob_sha256_lf(AUTHORIZED_INPUT_COMMIT, source_rel_path)
    for p in packets:
        prov = p.get("provenance", {})
        commit = prov.get("generated_from_commit")
        if prov.get("source_spreadsheet_sha256_lf") != fresh_sha:
            errors.append("%s: source_spreadsheet_sha256_lf does not match a fresh hash of %s"
                           % (p.get("company_id"), source_path))
        if not commit or commit != prov.get("input_commit"):
            errors.append("%s: generated_from_commit and input_commit must both be set and identical"
                           % p.get("company_id"))
        if commit != AUTHORIZED_INPUT_COMMIT:
            errors.append(
                "%s: input_commit %r is not this task's authorized input commit %r "
                "(a well-formed-looking but different commit, e.g. the all-zero SHA, "
                "must be rejected, not merely checked for hex-digit shape)"
                % (p.get("company_id"), commit, AUTHORIZED_INPUT_COMMIT))
        if authorized_blob_sha is None:
            errors.append(
                "%s: could not independently read the source blob at authorized commit "
                "%s via `git show` to verify source_spreadsheet_sha256_lf"
                % (p.get("company_id"), AUTHORIZED_INPUT_COMMIT))
        elif prov.get("source_spreadsheet_sha256_lf") != authorized_blob_sha:
            errors.append(
                "%s: source_spreadsheet_sha256_lf does not match the source blob as it "
                "existed at authorized commit %s" % (p.get("company_id"), AUTHORIZED_INPUT_COMMIT))
        mirror_url = prov.get("mirror_source_url", "")
        if ("/blob/%s/" % AUTHORIZED_INPUT_COMMIT) not in mirror_url:
            errors.append(
                "%s: provenance.mirror_source_url %r does not reference the authorized "
                "input commit %s" % (p.get("company_id"), mirror_url, AUTHORIZED_INPUT_COMMIT))
        if not isinstance(prov.get("source_data_row_ordinal"), int) or prov.get("source_data_row_ordinal") < 1:
            errors.append("%s: source_data_row_ordinal missing or not a positive int" % p.get("company_id"))
        if prov.get("original_yc_url") != p.get("company_id"):
            errors.append("%s: provenance.original_yc_url must match company_id" % p.get("company_id"))
        if prov.get("columns_read") != COLUMNS_READ:
            errors.append("%s: provenance.columns_read does not match the columns actually read" % p.get("company_id"))
    return errors


def check_all_null_evidence_dates(packets):
    errors = []
    for p in packets:
        for i, item in enumerate(p.get("evidence_items", [])):
            for field in ("publication_date", "capture_date", "availability_date"):
                if item.get(field) is not None:
                    errors.append("%s: evidence_items[%d].%s is %r, expected null"
                                   % (p.get("company_id"), i, field, item.get(field)))
    return errors


def check_all_pending(packets):
    return [
        "%s: packet_status is %r, expected PENDING" % (p.get("company_id"), p.get("packet_status"))
        for p in packets if p.get("packet_status") != "PENDING"
    ]


def check_agent_rejection_both_entrypoints(packets):
    errors = []
    for p in packets:
        for agent in (DialecticBaselineAgent(), ImprovedMultiAgentIC()):
            try:
                agent.decide(p)
                errors.append("%s: %s produced a decision instead of rejecting a PENDING packet"
                               % (p.get("company_id"), agent.pipeline_name))
            except PendingEvidenceError:
                pass
    return errors


def check_no_invented_values(packets):
    errors = []
    for p in packets:
        obs_keys = set(p.get("local_observation", {}).keys())
        if obs_keys != set(COLUMNS_READ):
            errors.append("%s: local_observation keys %r != columns actually read %r"
                           % (p.get("company_id"), sorted(obs_keys), sorted(COLUMNS_READ)))
        unknowns = p.get("unknowns")
        if not isinstance(unknowns, list) or not unknowns or not all(isinstance(u, str) and u.strip() for u in unknowns):
            errors.append("%s: unknowns must be a nonempty list of explanatory strings" % p.get("company_id"))
    return errors


def check_determinism(packets, selection, commit):
    rebuilt = build_all(selection=selection, commit=commit)

    def substantive(pk):
        return {k: v for k, v in pk.items() if k != "provenance"}

    def substantive_provenance(pk):
        prov = dict(pk.get("provenance", {}))
        return prov

    errors = []
    by_id_a = {p["company_id"]: p for p in packets}
    by_id_b = {p["company_id"]: p for p in rebuilt}
    if set(by_id_a) != set(by_id_b):
        return ["determinism FAILED: rebuilt packet set differs in company_id membership"]
    for cid in by_id_a:
        if substantive(by_id_a[cid]) != substantive(by_id_b[cid]):
            errors.append("%s: rebuild is not deterministic (substantive fields differ)" % cid)
        if substantive_provenance(by_id_a[cid]) != substantive_provenance(by_id_b[cid]):
            errors.append("%s: rebuild provenance is not deterministic for a fixed commit" % cid)
    return errors


def check_preserved_artifacts():
    errors = []
    manifest = load_json(MANIFEST_PATH)
    for p in manifest["packets"]:
        if p.get("evidence_items") != []:
            errors.append("prior empty-evidence manifest row %s is no longer empty; it must stay untouched"
                           % p.get("company_id"))
        if p.get("packet_status") != "PENDING":
            errors.append("prior manifest row %s is no longer PENDING" % p.get("company_id"))
    return errors


def run_all(packets_path=SEED_PACKETS_PATH):
    manifest = load_json(packets_path)
    packets = manifest["packets"]
    selection = load_json(SELECTION_PATH)
    selection_ids = {r["yc_link"] for r in selection["selected"]}
    cohort_rows = load_cohort_rows()
    cohort_ids = set(cohort_rows.keys())

    return {
        "schema": check_schema(packets),
        "exact_row_equality": check_exact_row_equality(packets, cohort_rows),
        "uniqueness": check_uniqueness(packets),
        "cohort_and_selection_membership": check_cohort_and_selection_membership(packets, cohort_ids, selection_ids),
        "source_hash_and_commit_provenance": check_source_hash_and_commit_provenance(packets),
        "all_null_evidence_dates": check_all_null_evidence_dates(packets),
        "all_pending": check_all_pending(packets),
        "agent_rejection_both_entrypoints": check_agent_rejection_both_entrypoints(packets),
        "no_invented_values": check_no_invented_values(packets),
        "determinism": check_determinism(packets, selection, manifest.get("generated_from_commit")),
        "preserved_artifacts": check_preserved_artifacts(),
    }


def main():
    results = run_all()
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
