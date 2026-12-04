"""Boundary and false-promotion controls for source-claim review, not Y policy."""
from datetime import date
from dataclasses import replace
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from evidence_intervals import DateInterval, FinancingClaim, WindowRelation, explicit_interval, relation, review_disposition


class TestEvidenceIntervals(unittest.TestCase):
    def test_exclusive_start_and_inclusive_end(self):
        for day, result in [("2024-04-04", WindowRelation.OUTSIDE),
                            ("2024-04-05", WindowRelation.INSIDE),
                            ("2026-04-04", WindowRelation.INSIDE),
                            ("2026-04-05", WindowRelation.OUTSIDE)]:
            self.assertEqual(relation(explicit_interval(day, "DAY")), result)

    def test_explicit_month_can_establish_window_without_fabricated_day(self):
        interval = explicit_interval("2025-02", "MONTH")
        self.assertEqual(interval, DateInterval(date(2025, 2, 1), date(2025, 2, 28)))
        self.assertEqual(relation(interval), WindowRelation.INSIDE)
        self.assertEqual(relation(explicit_interval("2026-04", "MONTH")), WindowRelation.UNDETERMINED)
        self.assertEqual(relation(explicit_interval("2024-04", "MONTH")), WindowRelation.UNDETERMINED)

    def test_explicit_year_and_unknown_precision_are_different_claims(self):
        self.assertEqual(relation(explicit_interval("2025", "YEAR")), WindowRelation.INSIDE)
        self.assertEqual(relation(explicit_interval("2026", "YEAR")), WindowRelation.UNDETERMINED)
        self.assertEqual(relation(explicit_interval("2026-01-01", "NOT_SUPPLIED")), WindowRelation.UNDETERMINED)

    def test_one_sided_bounds_do_not_invent_a_closing(self):
        self.assertEqual(relation(DateInterval(None, date(2024, 6, 5))), WindowRelation.UNDETERMINED)
        self.assertEqual(relation(DateInterval(date(2026, 4, 5), None)), WindowRelation.OUTSIDE)
        with self.assertRaises(ValueError):
            DateInterval(date(2025, 2, 1), date(2024, 2, 1))

    def test_date_semantics_and_recipient_prevent_false_promotions(self):
        unknown = DateInterval(None, None)
        claim = FinancingClaim("company", "https://example.org/announcement", "Founder and domain match",
                               "EXECUTED_FINANCING", "ISSUER_COMPANY", unknown,
                               explicit_interval("2024-06-05", "DAY"))
        self.assertEqual(review_disposition(claim), "REVIEWABLE_DISCLOSURE_ONLY")
        for kind in ("CONDITIONAL_AWARD", "INVESTMENT_DECISION", "CUMULATIVE_TOTAL"):
            self.assertEqual(review_disposition(replace(claim, claim_kind=kind)), "EXECUTION_NOT_ESTABLISHED")
        self.assertEqual(review_disposition(replace(claim, capital_recipient="SPV_OR_FUND")), "INDIRECT_OR_IDENTITY_LEAD_ONLY")
        # A November disclosure alone does not place the transaction after April.
        self.assertEqual(review_disposition(replace(claim, disclosure=explicit_interval("2026-11-09", "DAY"))),
                         "EXECUTION_KNOWN_WINDOW_UNDETERMINED")
        self.assertEqual(review_disposition(replace(claim, occurrence=explicit_interval("2025-05", "MONTH"),
                                                   disclosure=explicit_interval("2025-06-01", "DAY"))),
                         "REVIEWABLE_IN_WINDOW_OCCURRENCE")
        self.assertEqual(review_disposition(replace(claim, occurrence=explicit_interval("2025-05", "MONTH"))),
                         "INCONSISTENT_EXECUTION_AND_DISCLOSURE_TIMING")

    def test_invalid_precision_and_unidentified_entities_fail_closed(self):
        for value, precision in [("2025-2", "MONTH"), ("2025-02-01", "MONTH"),
                                 ("2025-13", "MONTH"), ("2025", "GUESSED")]:
            with self.assertRaises(ValueError):
                explicit_interval(value, precision)
        claim = FinancingClaim("company", "https://example.org/announcement", "",
                               "EXECUTED_FINANCING", "ISSUER_COMPANY",
                               DateInterval(None, None), DateInterval(None, None))
        with self.assertRaises(ValueError):
            review_disposition(claim)
        with self.assertRaises(ValueError):
            DateInterval("2025-01-01", None)
