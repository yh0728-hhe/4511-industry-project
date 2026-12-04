"""Stdlib unittest suite for the local historical seed packets.

USAGE
    python -m unittest discover -s src/historical_x/tests -t src/historical_x/tests -v
"""

import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent_pipeline_interface import (DialecticBaselineAgent, ImprovedMultiAgentIC,
                                       PendingEvidenceError)
from build_local_seed_packets import (AUTHORIZED_INPUT_COMMIT, COLUMNS_READ, SELECTION_PATH,
                                       SOURCE_CSV, build_all, load_cohort_rows_by_link)
from evidence_packet_schema import validate_packet
from validate_local_seed_packets import (check_agent_rejection_both_entrypoints,
                                          check_all_null_evidence_dates,
                                          check_all_pending,
                                          check_cohort_and_selection_membership,
                                          check_exact_row_equality,
                                          check_no_invented_values,
                                          check_schema,
                                          check_source_hash_and_commit_provenance,
                                          check_uniqueness,
                                          load_cohort_rows, load_json)


def load_selection():
    return load_json(SELECTION_PATH)


class TestSingleCompanyFirst(unittest.TestCase):
    def test_single_company_build_matches_source_row(self):
        selection = load_selection()
        first = selection["selected"][0]
        packets = build_all(selection=selection, only_company=first["yc_link"])
        self.assertEqual(len(packets), 1)
        p = packets[0]
        self.assertEqual(p["company_id"], first["yc_link"])
        self.assertEqual(validate_packet(p), [])
        rows_by_link = load_cohort_rows_by_link(SOURCE_CSV)
        row, ordinal = rows_by_link[first["yc_link"]]
        for col in COLUMNS_READ:
            self.assertEqual(p["local_observation"][col], row.get(col, ""))
        self.assertEqual(p["provenance"]["source_data_row_ordinal"], ordinal)

    def test_only_company_filter_rejects_unknown_name(self):
        with self.assertRaises(ValueError):
            build_all(selection=load_selection(), only_company="definitely-not-a-selected-company")


class TestTwentyCompanyBuild(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selection = load_selection()
        cls.packets = build_all(selection=cls.selection)
        cls.cohort_rows = load_cohort_rows()
        cls.cohort_ids = set(cls.cohort_rows.keys())
        cls.selection_ids = {r["yc_link"] for r in cls.selection["selected"]}

    def test_exactly_twenty_unique_packets(self):
        self.assertEqual(check_uniqueness(self.packets), [])

    def test_schema_valid_and_pending(self):
        self.assertEqual(check_schema(self.packets), [])
        self.assertEqual(check_all_pending(self.packets), [])

    def test_exact_original_row_equality(self):
        self.assertEqual(check_exact_row_equality(self.packets, self.cohort_rows), [])

    def test_cohort_and_selection_membership(self):
        self.assertEqual(
            check_cohort_and_selection_membership(self.packets, self.cohort_ids, self.selection_ids), [])

    def test_source_hash_and_commit_provenance(self):
        self.assertEqual(check_source_hash_and_commit_provenance(self.packets), [])

    def test_all_evidence_dates_null(self):
        self.assertEqual(check_all_null_evidence_dates(self.packets), [])

    def test_no_invented_values(self):
        self.assertEqual(check_no_invented_values(self.packets), [])

    def test_rejected_at_both_agent_entrypoints(self):
        self.assertEqual(check_agent_rejection_both_entrypoints(self.packets), [])
        for p in self.packets:
            with self.assertRaises(PendingEvidenceError):
                DialecticBaselineAgent().decide(p)
            with self.assertRaises(PendingEvidenceError):
                ImprovedMultiAgentIC().decide(p)

    def test_determinism_of_substantive_data(self):
        again = build_all(selection=self.selection, commit=self.packets[0]["provenance"]["generated_from_commit"])
        for a, b in zip(self.packets, again):
            a_sub = {k: v for k, v in a.items() if k != "provenance"}
            b_sub = {k: v for k, v in b.items() if k != "provenance"}
            self.assertEqual(a_sub, b_sub)
            self.assertEqual(a["provenance"], b["provenance"])


class TestPreservedArtifacts(unittest.TestCase):
    def test_prior_manifest_is_untouched_empty_pending(self):
        manifest_path = os.path.join(os.path.dirname(SELECTION_PATH), "pilot_20_manifest.json")
        manifest = load_json(manifest_path)
        for p in manifest["packets"]:
            self.assertEqual(p["evidence_items"], [])
            self.assertEqual(p["packet_status"], "PENDING")

    def test_selection_file_still_has_pilot_20_v2_version(self):
        selection = load_selection()
        self.assertEqual(selection["selection_version"], "pilot_20_v2")


class TestNegativeAlteration(unittest.TestCase):
    """A single valid packet, then one altered field at a time: every
    alteration must be caught by schema validation or by the row-equality /
    all-pending / all-null-dates checks."""

    @classmethod
    def setUpClass(cls):
        selection = load_selection()
        cls.cohort_rows = load_cohort_rows()
        cls.valid = build_all(selection=selection, only_company=selection["selected"][0]["yc_link"])[0]

    def test_valid_packet_has_no_errors(self):
        self.assertEqual(validate_packet(self.valid), [])
        self.assertEqual(check_exact_row_equality([self.valid], self.cohort_rows), [])

    def test_altered_fact_is_caught_by_row_equality(self):
        mutated = copy.deepcopy(self.valid)
        mutated["local_observation"]["Company Name"] = "A Fabricated Name"
        self.assertTrue(check_exact_row_equality([mutated], self.cohort_rows))

    def test_altered_date_is_caught_by_schema_or_null_date_check(self):
        mutated = copy.deepcopy(self.valid)
        mutated["evidence_items"][0]["capture_date"] = "2024-04-05"
        errors = validate_packet(mutated)
        self.assertTrue(any("LEAKAGE REJECTED" in e for e in errors))

        mutated2 = copy.deepcopy(self.valid)
        mutated2["evidence_items"][0]["availability_date"] = "2024-04-01"
        self.assertEqual(check_all_null_evidence_dates([mutated2]),
                          ["%s: evidence_items[0].availability_date is '2024-04-01', expected null"
                           % mutated2["company_id"]])

    def test_altered_status_is_caught(self):
        mutated = copy.deepcopy(self.valid)
        mutated["packet_status"] = "COLLECTED"
        self.assertTrue(check_all_pending([mutated]))
        # COLLECTED with no real sourced dates must also fail schema-level
        # eligibility, so a status flip alone can never admit a decision.
        self.assertTrue(validate_packet(mutated, allowed_statuses=["PENDING", "COLLECTED"]))

    def test_altered_provenance_hash_is_caught(self):
        mutated = copy.deepcopy(self.valid)
        mutated["provenance"]["source_spreadsheet_sha256_lf"] = "0" * 64
        self.assertTrue(check_source_hash_and_commit_provenance([mutated]))

    def test_altered_commit_is_caught_even_when_well_formed(self):
        """A well-formed-looking but wrong commit (e.g. the all-zero SHA)
        replacing every packet's commit AND mirror URL together must still
        be rejected, not merely accepted because it is 40 hex digits."""
        mutated = copy.deepcopy(self.valid)
        all_zero = "0" * 40
        real_commit = self.valid["provenance"]["generated_from_commit"]
        mutated["provenance"]["generated_from_commit"] = all_zero
        mutated["provenance"]["input_commit"] = all_zero
        mutated["provenance"]["mirror_source_url"] = (
            mutated["provenance"]["mirror_source_url"].replace(real_commit, all_zero)
        )
        errors = check_source_hash_and_commit_provenance([mutated])
        self.assertTrue(errors)
        self.assertTrue(any(AUTHORIZED_INPUT_COMMIT in e for e in errors))

    def test_build_with_unauthorized_commit_override_is_still_caught(self):
        """build_all's --commit override exists for a future task's own
        authorized input commit, not to let this task's provenance drift:
        if misused to build with an unauthorized commit, the determinism
        check alone would stay green (it is deterministic for that commit),
        but the provenance check must independently reject it."""
        selection = load_selection()
        all_zero = "0" * 40
        packet = build_all(selection=selection, only_company=selection["selected"][0]["yc_link"],
                            commit=all_zero)[0]
        self.assertNotEqual(all_zero, AUTHORIZED_INPUT_COMMIT)
        self.assertTrue(check_source_hash_and_commit_provenance([packet]))


if __name__ == "__main__":
    unittest.main()
