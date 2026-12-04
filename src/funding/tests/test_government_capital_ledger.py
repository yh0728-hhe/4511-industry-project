"""Prevent old project starts and duplicate applications inflating award evidence."""
import copy
import json
from pathlib import Path
import sys
import tempfile
import unittest

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
from build_government_capital_ledger import build, notice_relation, records

REPO = SRC.parents[1]
META = REPO/"data/metadata/y_continuous_20261109"


class GovernmentCapitalLedgerTests(unittest.TestCase):
    def setUp(self):
        self.nsf = json.loads((META/"synsory_nsf_selected_fields.json").read_text(encoding="utf-8"))
        self.nih = json.loads((META/"nih_selected_fields.json").read_text(encoding="utf-8"))

    def test_nih_continuation_uses_notice_not_shared_old_project_start(self):
        rows = records(self.nsf, self.nih)
        older = next(r for r in rows if r["award_record_id"] == "11066672")
        later = next(r for r in rows if r["award_record_id"] == "11345350")
        self.assertEqual(older["project_start_date"], later["project_start_date"])
        self.assertEqual(older["notice_in_window"], "INSIDE")
        self.assertEqual(later["notice_in_window"], "OUTSIDE")
        self.assertEqual(sum(int(r["amount_usd"]) for r in rows
                             if r["company_id"] == "velorum-therapeutics"
                             and r["notice_in_window"] == "INSIDE"), 772293)

    def test_absent_notice_remains_unknown_even_with_in_window_start(self):
        changed = copy.deepcopy(self.nih)
        changed["results"][0]["award_notice_date"] = None
        row = next(r for r in records(self.nsf, changed) if r["award_record_id"] == "11345350")
        self.assertEqual(row["notice_in_window"], "UNKNOWN")
        self.assertEqual(notice_relation("2024-04-04"), "OUTSIDE")
        self.assertEqual(notice_relation("2024-04-05"), "INSIDE")
        self.assertEqual(notice_relation("2026-04-04"), "INSIDE")

    def test_duplicate_applications_and_unreviewed_organizations_are_rejected(self):
        duplicate = copy.deepcopy(self.nih)
        duplicate["results"].append(copy.deepcopy(duplicate["results"][0]))
        with self.assertRaises(ValueError):
            records(self.nsf, duplicate)
        wrong = copy.deepcopy(self.nih)
        wrong["results"][0]["organization"]["org_name"] = "UNRELATED COMPANY"
        with self.assertRaises(ValueError):
            records(self.nsf, wrong)

    def test_rebuild_matches_committed_ledger_without_touching_main_y(self):
        candidate = REPO/"results/candidates/funding_y_multisource_v1/manifest.json"
        before = candidate.read_bytes()
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)/"award_ledger.csv"
            rows = build(REPO, output)
            committed = REPO/"results/candidates/government_capital_review_v1/award_ledger.csv"
            self.assertEqual(output.read_text(encoding="utf-8"), committed.read_text(encoding="utf-8"))
        self.assertEqual(candidate.read_bytes(), before)
        self.assertTrue(all(r["main_y_label_changed"] == "NO" and
                            r["financing_negative_assigned"] == "NO" for r in rows))


if __name__ == "__main__":
    unittest.main()
