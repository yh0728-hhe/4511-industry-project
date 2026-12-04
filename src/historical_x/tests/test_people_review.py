"""Time and role counterexamples, distinct people and non-imputed missingness."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("people_review", ROOT/"src/historical_x/review_crunchbase_people.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class PeopleReviewTests(unittest.TestCase):
    def setUp(self):
        self.people, self.companies, self.identities = [m.read(ROOT/p) for p in (m.PEOPLE, m.COMPANIES, m.IDENTITIES)]
        self.row = dict(self.people[0], role_title="Founder & CEO", job_type="executive",
                        started_on="2023-01-01", date_precision="year", cutoff_boundary_risk="NO")
        self.identity = next(r for r in self.identities if r["company_id"] == self.row["company_id"])

    def test_year_and_month_intervals_crossing_cutoff_are_not_admitted(self):
        for start, precision in (("2024-01-01", "year"), ("2024-04-01", "month")):
            row = dict(self.row, started_on=start, date_precision=precision, cutoff_boundary_risk="NO")
            self.assertIn("START_INTERVAL_CROSSES_CUTOFF", m.classify(row, self.identity)["review_reasons"])

    def test_exact_cutoff_and_wholly_prior_month_pass_start_gate_only(self):
        for start, precision in (("2024-04-04", "day"), ("2024-03-01", "month"), ("2023-01-01", "year")):
            result = m.classify(dict(self.row, started_on=start, date_precision=precision), self.identity)
            self.assertEqual(result["candidate_start_and_role_eligible"], "YES")
            self.assertEqual(result["tenure_at_cutoff_verified"], "UNKNOWN_END_DATE_NOT_EXPORTED")
            self.assertEqual(result["model_ready"], "NO")

    def test_invalid_missing_and_future_dates_excluded(self):
        for start, precision in (("", "day"), ("2024-02-30", "day"), ("2024-04-05", "day"), ("2023-01-01", "")):
            self.assertEqual(m.classify(dict(self.row, started_on=start, date_precision=precision), self.identity)["candidate_start_and_role_eligible"], "NO")

    def test_external_titles_excluded_even_when_tagged_employee(self):
        for title in ("Investor", "Angel Investor", "CRO, Board Advisor", "Advisor", "Founder & Board Member"):
            row = dict(self.row, role_title=title, job_type="employee")
            self.assertIn("NON_OPERATING_TITLE_OR_MIXED_ROLE", m.classify(row, self.identity)["review_reasons"])

    def test_board_metadata_with_founder_title_quarantined_not_erased(self):
        result = m.classify(dict(self.row, job_type="board_member"), self.identity)
        self.assertEqual(result["candidate_start_and_role_eligible"], "NO")
        self.assertEqual(result["founder_title_detected"], "YES")
        self.assertIn("OPERATING_TITLE_JOB_TYPE_CONFLICT", result["review_reasons"])

    def test_identity_conflict_blocks_admission(self):
        result = m.classify(self.row, dict(self.identity, cb_permalink="unrelated"))
        self.assertIn("COMPANY_IDENTITY_UNVERIFIED_OR_CONFLICTING", result["review_reasons"])

    def test_multiple_roles_are_not_multiple_people(self):
        duplicate = dict(self.row, role_title="CTO")
        companies, _, _ = m.assemble([self.row, duplicate], self.companies, self.identities)
        row = next(r for r in companies if r["company_id"] == self.row["company_id"])
        self.assertEqual(row["candidate_role_records"], 2)
        self.assertEqual(row["candidate_unique_people"], 1)

    def test_no_records_does_not_mean_no_staff_or_no_repeat_founder(self):
        companies, _, _ = m.assemble([], self.companies, self.identities)
        self.assertTrue(all(r["people_at_cutoff_verified"] == r["repeat_founder_verified"] == "" for r in companies))

    def test_full_audit_preserves_all_records_and_withholds_prior_features(self):
        companies, eligible, audit = m.assemble(self.people, self.companies, self.identities)
        self.assertEqual(len(audit), len(self.people))
        self.assertEqual(len(companies), 240)
        self.assertTrue(all(r["model_ready"] == "NO" for r in companies))
        self.assertTrue(all("prior_orgs" not in r for r in eligible))
        self.assertTrue(all(r["start_latest"] <= "2024-04-04" for r in eligible))

    def test_repeat_build_byte_identical(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            m.build(ROOT, out)
            before = {p.name: p.read_bytes() for p in out.iterdir()}
            m.build(ROOT, out)
            self.assertEqual(before, {p.name: p.read_bytes() for p in out.iterdir()})


if __name__ == "__main__":
    unittest.main()
