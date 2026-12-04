"""Stdlib unittest suite for the 20-company Historical X pilot skeleton.

USAGE
    python -m unittest discover -s src/historical_x/tests -t src/historical_x/tests -v
or simply:
    python src/historical_x/tests/test_pilot_skeleton.py
"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agent_pipeline_interface import (DialecticBaselineAgent, ImprovedMultiAgentIC,
                                       PendingEvidenceError, run_pipeline_comparison)
from evidence_packet_schema import CUTOFF_DATE, validate_evidence_item, validate_packet
from select_pilot_20 import EXPECTED_COHORT_SIZE, PILOT_SIZE, SOURCE_CSV, run_selection
from validate_pilot_packets import load_cohort_ids, load_json

OUT_DIR = os.path.join(os.path.dirname(SOURCE_CSV), "..", "metadata", "pilot_20")
OUT_DIR = os.path.normpath(OUT_DIR)
SELECTION_PATH = os.path.join(OUT_DIR, "pilot_20_selection.json")
MANIFEST_PATH = os.path.join(OUT_DIR, "pilot_20_manifest.json")


class TestSelectionDeterminism(unittest.TestCase):
    def test_source_cohort_size(self):
        result = run_selection(SOURCE_CSV)
        total = sum(result["stratum_counts"].values())
        self.assertEqual(total, EXPECTED_COHORT_SIZE)

    def test_repeated_runs_are_identical(self):
        a = run_selection(SOURCE_CSV)
        b = run_selection(SOURCE_CSV)
        ids_a = [s["yc_link"] for s in a["selected"]]
        ids_b = [s["yc_link"] for s in b["selected"]]
        self.assertEqual(ids_a, ids_b)

    def test_matches_committed_selection_file(self):
        committed = load_json(SELECTION_PATH)
        fresh = run_selection(SOURCE_CSV)
        committed_ids = [s["yc_link"] for s in committed["selected"]]
        fresh_ids = [s["yc_link"] for s in fresh["selected"]]
        self.assertEqual(committed_ids, fresh_ids)

    def test_selection_size_and_uniqueness(self):
        result = run_selection(SOURCE_CSV)
        ids = [s["yc_link"] for s in result["selected"]]
        self.assertEqual(len(ids), PILOT_SIZE)
        self.assertEqual(len(set(ids)), PILOT_SIZE)


class TestManifestIntegrity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = load_json(MANIFEST_PATH)
        cls.cohort_ids = load_cohort_ids(SOURCE_CSV)

    def test_exactly_twenty_packets(self):
        self.assertEqual(len(self.manifest["packets"]), PILOT_SIZE)

    def test_unique_company_ids(self):
        ids = [p["company_id"] for p in self.manifest["packets"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_members_of_original_cohort(self):
        for p in self.manifest["packets"]:
            self.assertIn(p["company_id"], self.cohort_ids)

    def test_all_packets_pending(self):
        for p in self.manifest["packets"]:
            self.assertEqual(p["packet_status"], "PENDING")

    def test_all_packets_schema_valid(self):
        for p in self.manifest["packets"]:
            self.assertEqual(validate_packet(p), [])

    def test_no_fabricated_evidence(self):
        for p in self.manifest["packets"]:
            self.assertEqual(p["evidence_items"], [])


class TestLeakageRejection(unittest.TestCase):
    def test_future_dated_evidence_is_rejected(self):
        item = {
            "source_type": "YC_COMPANY_PAGE", "source_url": "https://example.invalid/future",
            "publication_date": None, "capture_date": "2024-04-05", "availability_date": None,
            "content_summary": "x", "notes": "x",
        }
        errors = validate_evidence_item(item, CUTOFF_DATE)
        self.assertTrue(any("LEAKAGE REJECTED" in e for e in errors))

    def test_pre_cutoff_evidence_is_accepted(self):
        item = {
            "source_type": "YC_COMPANY_PAGE", "source_url": "https://example.invalid/past",
            "publication_date": None, "capture_date": "2024-04-04", "availability_date": None,
            "content_summary": "x", "notes": "x",
        }
        self.assertEqual(validate_evidence_item(item, CUTOFF_DATE), [])


class TestAgentPipelineInterface(unittest.TestCase):
    def test_pending_packet_raises_not_fabricates(self):
        packet = {"company_id": "https://www.ycombinator.com/companies/example", "packet_status": "PENDING"}
        with self.assertRaises(PendingEvidenceError):
            DialecticBaselineAgent().decide(packet)
        with self.assertRaises(PendingEvidenceError):
            ImprovedMultiAgentIC().decide(packet)

    def test_comparison_run_never_fabricates_a_decision(self):
        manifest = load_json(MANIFEST_PATH)
        agents = [DialecticBaselineAgent(), ImprovedMultiAgentIC()]
        results = run_pipeline_comparison(manifest["packets"], agents)
        self.assertEqual(len(results), len(manifest["packets"]) * len(agents))
        for r in results:
            self.assertEqual(r.status, "NOT_RUN: pending evidence")
            self.assertIsNone(r.decision)


if __name__ == "__main__":
    unittest.main()
