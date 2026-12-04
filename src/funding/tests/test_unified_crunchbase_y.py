"""Mutation regressions against the reviewed 240-company exports; no network."""
import copy
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("unified", ROOT / "src/funding/build_unified_crunchbase_y.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class UnifiedYTest(unittest.TestCase):
    def setUp(self):
        self.data = [m.read_csv(ROOT/p) for p in m.INPUTS]
        self.ids = {r["entity_id"] for r in m.read_csv(ROOT/m.COHORT)}

    def assemble(self):
        return m.assemble(*self.data, cohort_ids=self.ids)

    def test_unknowns_never_become_negative_labels(self):
        companies, events, _ = self.assemble()
        unknown = [r for r in companies if r["y_class"] in {"UNRESOLVED", "RESOLVED_NO_ROUNDS_RECORDED"}]
        self.assertEqual(len(unknown), 27)
        self.assertTrue(all(r["binary_y_confirmed_positive_only"] == "" for r in unknown))
        self.assertEqual({r["company_id"] for r in events}, {r["company_id"] for r in companies if r["binary_y_confirmed_positive_only"] == "1"})

    def test_replaced_entity_does_not_keep_old_entity_metadata(self):
        cid = next(r["company_id"] for r in self.data[1] if r["outcome"] == "RECOVERED" and r["prior_permalink"])
        companies, _, _ = self.assemble()
        row = next(r for r in companies if r["company_id"] == cid)
        update = next(r for r in self.data[1] if r["company_id"] == cid)
        self.assertEqual(row["cb_permalink"], update["new_permalink"])
        for field in ("cb_name", "cb_legal_name", "cb_operating_status", "cb_num_funding_rounds", "cb_last_funding_at"):
            self.assertEqual(row[field], "")

    def test_wrong_company_event_is_rejected(self):
        self.data[2][0]["company_id"] = "retell-ai"
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            self.assemble()

    def test_window_boundaries_and_invalid_dates_rejected(self):
        original = copy.deepcopy(self.data)
        for value in ("2024-04-04", "2026-04-05", "2025-02-30", "20250401"):
            with self.subTest(value=value):
                self.data = copy.deepcopy(original)
                self.data[2][0]["announced_on"] = value
                with self.assertRaises(ValueError):
                    self.assemble()

    def test_inclusive_end_boundary_is_accepted(self):
        self.data[3][0]["announced_on"] = "2026-04-04"
        _, events, _ = self.assemble()
        self.assertTrue(any(r["announced_on"] == "2026-04-04" for r in events))

    def test_duplicate_event_removed_but_conflicting_ordinal_rejected(self):
        self.data[2].append(dict(self.data[2][0]))
        _, events, audit = self.assemble()
        self.assertEqual(len(events), 126)
        self.assertEqual(audit["duplicate_rows_removed"], 1)
        self.data[2][-1]["money_raised_usd"] = "123"
        with self.assertRaisesRegex(ValueError, "Conflicting same-ordinal"):
            self.assemble()

    def test_count_mismatch_is_rejected(self):
        self.data[2].pop(0)
        with self.assertRaisesRegex(ValueError, "count mismatch"):
            self.assemble()

    def test_unverified_recovery_domain_is_rejected(self):
        next(r for r in self.data[1] if r["outcome"] == "RECOVERED")["new_cb_website"] = "unrelated.example"
        with self.assertRaisesRegex(ValueError, "Unverified recovery domain"):
            self.assemble()

    def test_missing_and_duplicate_cohort_members_rejected(self):
        self.data[0].pop()
        with self.assertRaises(ValueError):
            self.assemble()

    def test_missing_amount_stays_blank(self):
        cid = next(r["company_id"] for r in self.data[3] if not r["money_raised_usd"])
        companies, _, _ = self.assemble()
        row = next(r for r in companies if r["company_id"] == cid)
        self.assertEqual(row["known_amount_sum_usd"], "")
        self.assertEqual(row["amounts_complete"], "NO")

    def test_rebuild_is_byte_identical_including_manifest_and_frozen_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            first = m.build(ROOT, out)
            before = {p.name: p.read_bytes() for p in out.iterdir()}
            second = m.build(ROOT, out)
            self.assertEqual(first, second)
            self.assertEqual(before, {p.name: p.read_bytes() for p in out.iterdir()})


if __name__ == "__main__":
    unittest.main()
