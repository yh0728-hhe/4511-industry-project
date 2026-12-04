# -*- coding: utf-8 -*-
"""Validation for the SEC Form D sweep and its entry into Funding Y.

The sweep's whole risk is misattribution: EDGAR holds hundreds of issuers whose
names begin with Titan, Lumina, Paradigm, Forge or Lantern, and admitting one of
them would invent a funding outcome for a company that may have had none. These
tests are therefore mostly rejection controls, built from cases found in the real
harvest rather than invented:

    Lantern LLC          a Florida LLC formed in 2025 and 2026, one officer,
                         name identical to the cohort's lantern.dev. Rejected on
                         entity profile, not admitted on name.
    Veles Inc.           correctly matched issuer, notice SIGNED inside the
                         window but reporting a FIRST SALE before the cutoff.
                         Not a window event.
    Titan Moon SPV XIV   a fund whose name merely starts with a cohort name.
    Lumina Sep 2025      a genuinely dedicated vehicle, but "Lumina" matches 83
                         EDGAR filers, so the name cannot carry the attribution.
    Trellis Bioscience   a 2001-vintage biotech sharing a cohort name.

And the invariants that keep the evidence honest once admitted: an SEC dollar
figure never becomes a round amount, an SEC notice never makes a company a
primary positive, absence never becomes a negative, every event sits inside the
window, and the rebuild is byte-identical.
"""
import csv
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(SRC))
sys.path.insert(0, os.path.dirname(SRC))
sys.path.insert(0, SRC)

import classify_sec_form_d as cls  # noqa: E402
import sec_form_d_sweep as sweep  # noqa: E402

GRADED = os.path.join(REPO, "results/candidates/funding_y_sec_form_d/sec_form_d_graded.csv")
OUT = os.path.join(REPO, "results/candidates/funding_y_multisource_v1")
SEC_TIERS = ("SEC_FORM_D_SUPPLEMENTARY", "SEC_FORM_D_SPV_SUPPLEMENTARY")


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


class TestDedicatedVehicleNaming(unittest.TestCase):
    """The rule that decides whether a fund's name points at one company."""

    def test_sydecar_deal_vehicle_is_dedicated(self):
        for legal, target in (
            ("Zaymo Apr 2024 a Series of CoBuild Partners I GP LLC", "zaymo"),
            ("Andy AI Apr 2024 a Series of CGF2021 LLC", "andy ai"),
            ("Meticulate May 2024 a Series of CGF2021 LLC", "meticulate"),
            ("Elodin Leonis a Series of CGF2021 LLC", "elodin"),
        ):
            self.assertTrue(cls.dedicated_vehicle(legal, target), legal)

    def test_fund_that_merely_starts_with_the_name_is_not_dedicated(self):
        for legal, target in (
            ("Titan Moon SPV XIV 802350935 a Series of CGF2021 LLC", "titan"),
            ("Lumina Strategic Solutions Fund III (B), LP", "lumina"),
            ("Garage Syndicate ELN SPV, a series of SPV Platform LLC", "garage"),
            ("Infinity I T1V SPV Apr 2026 a Series of CGF2021 LLC", "infinity"),
            ("Open AI a Series of OORI LLC", "open"),
            ("Aether Partners SPV 1 a Series of Aether Funds LLC", "aether"),
        ):
            self.assertFalse(cls.dedicated_vehicle(legal, target), legal)

    def test_a_plain_operating_company_is_not_a_vehicle(self):
        self.assertFalse(cls.dedicated_vehicle("Legora, Inc.", "legora"))


class TestExactFilingType(unittest.TestCase):
    def test_d_prefix_is_not_a_form_d_type_check(self):
        for form in ("D", "D/A"):
            self.assertTrue(sweep.is_form_d(form))
        for form in ("DRS", "DRS/A", "DRSLTR", "DFAN14A", "", None):
            self.assertFalse(sweep.is_form_d(form), form)

    def test_browse_prefix_matches_are_separated_before_document_fetch(self):
        # These DRS forms/accessions come from the real Aether Holdings harvest.
        body = """<feed><conformed-name>Aether Holdings, Inc.</conformed-name>
        <entry><accession-number>0001493152-24-025619</accession-number>
        <filing-date>2024-06-28</filing-date><filing-type>DRS</filing-type></entry>
        <entry><accession-number>0001493152-24-031236</accession-number>
        <filing-date>2024-08-12</filing-date><filing-type>DRSLTR</filing-type></entry>
        </feed>"""
        with patch.object(sweep, "fetch", return_value=(200, body)) as fetch:
            result = sweep.filings_for_cik("0002026353", Path("unused-cache"))
        self.assertEqual(fetch.call_count, 1)
        self.assertEqual(result["filings"], [])
        self.assertEqual([r["form"] for r in result["excluded_non_form_d"]], ["DRS", "DRSLTR"])

    def test_six_historical_failures_are_preserved_as_non_form_d_exclusions(self):
        rows = read(os.path.join(REPO, "results/candidates/funding_y_sec_form_d/sec_form_d_excluded_types.csv"))
        self.assertEqual(len(rows), 6)
        self.assertEqual({r["cik"] for r in rows}, {"0002026353"})
        self.assertEqual({r["form"] for r in rows}, {"DRS", "DRS/A", "DRSLTR"})
        self.assertTrue(all(r["reason"] == "EXCLUDED_NON_FORM_D_FILING_TYPE" for r in rows))


class TestFounderMatching(unittest.TestCase):
    def test_both_first_and_last_name_must_appear(self):
        founders = ["Aditya Jayaprakash"]
        self.assertEqual(cls.person_matches("Aditya Jayaprakash", founders),
                         "Aditya Jayaprakash")
        self.assertIsNone(cls.person_matches("Aditya Kumar", founders))
        self.assertIsNone(cls.person_matches("Rahul Jayaprakash", founders))

    def test_a_single_token_founder_name_never_matches(self):
        self.assertIsNone(cls.person_matches("Taylor Hughes", ["Taylor"]))


class TestWindowBoundaries(unittest.TestCase):
    def test_the_cutoff_day_itself_is_outside_the_window(self):
        self.assertEqual(cls.window_class("2024-04-04"), "PRE_CUTOFF")
        self.assertEqual(cls.window_class("2024-04-05"), "IN_WINDOW")

    def test_the_last_window_day_is_inside_and_the_next_is_not(self):
        self.assertEqual(cls.window_class("2026-04-04"), "IN_WINDOW")
        self.assertEqual(cls.window_class("2026-04-05"), "AFTER_WINDOW")

    def test_a_missing_date_is_not_silently_treated_as_in_window(self):
        self.assertEqual(cls.window_class(None), "NO_DATE")
        self.assertEqual(cls.window_class("true"), "UNPARSEABLE_DATE")


class TestRejectionControls(unittest.TestCase):
    """Real namesakes from the harvest that must not reach Y."""

    @classmethod
    def setUpClass(cls_):
        cls_.rows = read(GRADED)

    def rows_for(self, issuer):
        return [r for r in self.rows if r["issuer_legal_name"].strip() == issuer]

    def test_lantern_llc_is_rejected_on_entity_profile_not_admitted_on_name(self):
        rows = self.rows_for("Lantern LLC")
        self.assertTrue(rows, "the Lantern LLC notices must still be graded")
        for r in rows:
            self.assertEqual(r["exact_core_name_match"], "YES")
            self.assertEqual(r["identity_verdict"], "REJECTED_ENTITY_PROFILE_MISMATCH")
            self.assertEqual(r["admitted"], "NO")

    def test_no_notice_is_admitted_for_lantern_at_all(self):
        self.assertEqual([r for r in self.rows
                          if r["company_id"] == "lantern-2" and r["admitted"] == "YES"], [])

    def test_veles_signed_inside_the_window_is_not_a_window_event(self):
        rows = [r for r in self.rows if r["company_id"] == "veles"]
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["first_sale_window"], "PRE_CUTOFF")
            self.assertEqual(r["admitted"], "NO")
        signed_in_window = [r for r in rows if r["filing_signature_date"] > "2024-04-04"]
        self.assertTrue(signed_in_window,
                        "the point of this control is a signature inside the window")

    def test_a_vehicle_is_held_when_another_company_could_be_the_referent(self):
        rows = [r for r in self.rows
                if r["identity_verdict"] == "SPV_DEDICATED_NAME_NOT_DISTINCTIVE"]
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["admitted"], "NO")
            self.assertGreater(int(r["rival_operating_companies"]),
                               cls.DEDICATED_MAX_RIVAL_COMPANIES)
            self.assertNotEqual(r["rival_operating_company_names"], "")
        held = {r["company_id"] for r in rows}
        # Lumina shares its name with 17 other operating companies; Topo with a
        # biotech that raised $10.5M in the same period.
        self.assertIn("RM-lumina-2", held)
        self.assertIn("topo", held)

    def test_admitted_vehicles_have_no_rival_operating_company(self):
        admitted_any = False
        for r in self.rows:
            if r["identity_verdict"] == "SPV_DEDICATED_TO_COMPANY":
                admitted_any = True
                self.assertEqual(int(r["rival_operating_companies"]), 0,
                                 r["issuer_legal_name"])
                self.assertNotEqual(r["matched_alias"], "")
        self.assertTrue(admitted_any)

    def test_a_vehicle_is_matched_through_a_domain_alias_then_held_on_its_merits(self):
        """"Navier Inc. Mar 2024" resolves by alias but is not attributed.

        The alias navier.ai finds the vehicle that the cohort name "NavierAI"
        misses. It is still held, because EDGAR's own "Navier, Inc." filed
        notices in 2022 and 2023 and no notice of its names a known NavierAI
        founder, so an older separate firm of that name could be the referent.
        """
        rows = [r for r in self.rows if r["company_id"] == "navier-ai"
                and r["matched_alias"] == "navier"]
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["identity_verdict"], "SPV_DEDICATED_NAME_NOT_DISTINCTIVE")
            self.assertEqual(r["admitted"], "NO")
            self.assertIn("Navier", r["rival_operating_company_names"])

    def test_an_exact_name_filer_is_not_assumed_to_be_this_company(self):
        """The rival test must not take a shared legal name on trust."""
        self.assertTrue([r for r in self.rows
                         if r["rival_operating_company_names"]
                         and any(n.lower().startswith("navier,")
                                 for n in r["rival_operating_company_names"].split("|"))])

    def test_nothing_outside_the_window_is_admitted(self):
        for r in self.rows:
            if r["admitted"] == "YES":
                self.assertEqual(r["first_sale_window"], "IN_WINDOW")

    def test_a_notice_with_nothing_sold_is_not_admitted(self):
        for r in self.rows:
            if r["admitted"] == "YES":
                self.assertNotIn(r["total_sold_usd"], ("", "0", "Indefinite"))

    def test_unretrieved_notices_are_recorded_rather_than_dropped(self):
        failures = read(os.path.join(
            REPO, "results/candidates/funding_y_sec_form_d/sec_form_d_unretrieved.csv"))
        for r in failures:
            self.assertEqual(r["reason"], "NOTICE_DOCUMENT_NOT_RETRIEVED")
            self.assertNotEqual(r["status"], "200")


class TestEntryIntoY(unittest.TestCase):
    @classmethod
    def setUpClass(cls_):
        cls_.companies = read(os.path.join(OUT, "company_labels.csv"))
        cls_.events = read(os.path.join(OUT, "funding_events.csv"))
        cls_.manifest = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))

    def test_cohort_is_still_exactly_240_companies(self):
        self.assertEqual(len(self.companies), 240)
        self.assertEqual(len({r["company_id"] for r in self.companies}), 240)

    def test_no_sec_dollar_figure_is_recorded_as_a_round_amount(self):
        for e in self.events:
            if e["evidence_tier"] in SEC_TIERS:
                self.assertEqual(e["money_raised_usd"], "", e["event_id"])
                self.assertNotEqual(e["sec_amount_sold_usd"], "", e["event_id"])

    def test_round_level_events_never_carry_an_sec_amount(self):
        for e in self.events:
            if e["evidence_tier"] not in SEC_TIERS:
                self.assertEqual(e["sec_amount_sold_usd"], "", e["event_id"])

    def test_known_amount_sum_excludes_sec_figures(self):
        """A company whose only evidence is a Form D reports no round amount."""
        by_id = {r["company_id"]: r for r in self.companies}
        sec_only = [cid for cid, r in by_id.items()
                    if r["funding_evidence_status"] == "IN_WINDOW_ISSUER_SEC_TRANSACTION_ONLY"]
        self.assertTrue(sec_only)
        for cid in sec_only:
            self.assertEqual(by_id[cid]["known_amount_sum_usd"], "", cid)
            self.assertNotEqual(by_id[cid]["sec_amount_sold_sum_usd"], "", cid)

    def test_an_sec_notice_never_makes_a_company_a_primary_positive(self):
        classes = {}
        for e in self.events:
            classes.setdefault(e["company_id"], set()).add(e["evidence_class"])
        for r in self.companies:
            seen = classes.get(r["company_id"], set())
            if seen == {"ISSUER_SEC_SUPPLEMENTARY"}:
                self.assertEqual(r["disclosure_in_window"], "UNKNOWN",
                                 r["company_id"])
                self.assertEqual(r["transaction_in_window_confirmed"], "YES",
                                 r["company_id"])


    def test_every_event_date_is_inside_the_window(self):
        for e in self.events:
            self.assertGreater(e["event_date"], "2024-04-04", e["event_id"])
            self.assertLessEqual(e["event_date"], "2026-04-04", e["event_id"])

    def test_no_event_is_counted_twice(self):
        ids = [e["event_id"] for e in self.events]
        self.assertEqual(len(ids), len(set(ids)))
        pairs = [(e["company_id"], e["source_url"]) for e in self.events]
        self.assertEqual(len(pairs), len(set(pairs)),
                         "the same source URL must not back two events for one company")

    def test_one_source_url_is_never_shared_by_two_companies(self):
        owners = {}
        for e in self.events:
            owners.setdefault(e["source_url"], set()).add(e["company_id"])
        for url, who in owners.items():
            self.assertEqual(len(who), 1, url)

    def test_absence_is_never_recorded_as_a_negative(self):
        for r in self.companies:
            self.assertEqual(r["negative_label_approved"], "NO")
            if (r["disclosure_in_window"] == "UNKNOWN"
                    and r["transaction_in_window_confirmed"] == "UNKNOWN"):
                self.assertEqual(r["outcome_without_observed_positive"], "UNKNOWN_NOT_ZERO")
        self.assertEqual(self.manifest["verified_negative_companies"], 0)

    def test_the_ninety_percent_target_is_not_claimed(self):
        self.assertEqual(self.manifest["target_confirmed_outcome_coverage_90_percent"],
                         "NOT_CLAIMED")

    def test_api_budget_was_not_reset_or_exceeded(self):
        self.assertLessEqual(self.manifest["API_requests_reserved"],
                             self.manifest["API_request_cap"])
        self.assertGreaterEqual(self.manifest["API_requests_reserved"], 9)

    def test_rebuild_is_byte_identical(self):
        # Git may convert text checkout line endings. Compare two actual builds
        # byte for byte, and compare committed tables as parsed records. Never
        # overwrite the candidate dataset merely to run a test.
        names = ("company_labels.csv", "funding_events.csv",
                 "known_unknown.csv", "manifest.json")
        before = {name: (Path(OUT)/name).read_bytes() for name in names}
        with tempfile.TemporaryDirectory() as temp:
            first, second = Path(temp)/"first", Path(temp)/"second"
            for destination in (first, second):
                subprocess.run([sys.executable, "-I",
                                os.path.join(SRC, "build_multisource_y.py"),
                                "--output-dir", str(destination)],
                               cwd=REPO, check=True, capture_output=True)
            for name in names:
                self.assertEqual((first/name).read_bytes(),
                                 (second/name).read_bytes(), name)
                self.assertEqual((Path(OUT)/name).read_bytes(), before[name],
                                 "test changed committed candidate: " + name)
            for name in names[:-1]:
                self.assertEqual(read(str(first/name)), read(os.path.join(OUT, name)), name)
            manifest = json.loads((first/"manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["class_counts"], self.manifest["class_counts"])
            for name in names[:-1]:
                self.assertEqual(manifest["output_sha256"][name],
                                 hashlib.sha256((first/name).read_bytes()).hexdigest())

    def test_magic_hour_investor_disclosure_does_not_invent_a_closing_or_amount(self):
        company = next(r for r in self.companies if r["company_id"] == "magic-hour")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "magic-hour"]
        self.assertEqual(len(events), 1, "June17 repost must not become a second round")
        event = events[0]
        self.assertEqual(event["event_date"], "2024-06-05")
        self.assertEqual(event["date_semantics"], "INVESTOR_PUBLIC_ANNOUNCEMENT")
        self.assertEqual(event["money_raised_usd"], "")
        self.assertEqual(event["investors"], "DG Daiwa Ventures")
        self.assertEqual(event["round_type"], "undisclosed_investment")
        self.assertEqual(event["source_url"],
                         "https://prtimes.jp/main/html/rd/p/000000060.000076641.html")

    def test_dime_investor_statement_does_not_copy_yc_amount_or_invent_closing(self):
        company = next(r for r in self.companies if r["company_id"] == "dime-2")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "dime-2"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_date"], "2024-06-10")
        self.assertEqual(events[0]["money_raised_usd"], "")
        self.assertEqual(events[0]["investors"], "Tekedia Capital")

    def test_retell_archive_keeps_original_disclosure_and_one_round_amount(self):
        company = next(r for r in self.companies if r["company_id"] == "retell-ai")
        self.assertEqual(company["disclosure_in_window"], "YES")
        events = [r for r in self.events if r["company_id"] == "retell-ai"]
        self.assertEqual(len(events), 1, "Current site revision must not be another round")
        event = events[0]
        self.assertEqual(event["event_date"], "2024-08-27")
        self.assertEqual(event["money_raised_usd"], "4600000")
        self.assertEqual(event["date_semantics"], "ARCHIVED_FIRST_PARTY_ANNOUNCEMENT")
        self.assertTrue(event["source_url"].startswith("https://web.archive.org/web/20251217193943id_/"))

    def test_superagent_founder_post_is_disclosure_not_exact_execution(self):
        company = next(r for r in self.companies if r["company_id"] == "superagent")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "superagent"]
        self.assertEqual(len(events), 1, "Alternate dates/renderings must not create another round")
        event = events[0]
        self.assertEqual(event["event_date"], "2024-06-20")
        self.assertEqual(event["date_semantics"], "FOUNDER_PUBLIC_ANNOUNCEMENT")
        self.assertEqual(event["money_raised_usd"], "1600000")
        self.assertEqual(event["amount_semantics"], "REPORTED_SEED_ROUND_TOTAL_NOT_PROVEN_POST_CUTOFF_INCREMENT")

    def test_yondu_archive_uses_availability_bound_not_invented_closing_day(self):
        company = next(r for r in self.companies if r["company_id"] == "yondu")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "yondu"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["date_semantics"], "ARCHIVED_FINANCING_DISCLOSURE_AVAILABLE_BY")
        self.assertEqual(events[0]["event_date"], "2025-12-09")
        self.assertEqual(events[0]["money_raised_usd"], "")
        self.assertEqual(events[0]["investors"], "")
        self.assertNotEqual(events[0]["event_date"], "2024-05-01")

    def test_aftercare_investor_safe_is_not_total_round_or_exact_closing(self):
        company = next(r for r in self.companies if r["company_id"] == "aftercare")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "aftercare"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_date"], "2024-05-10")
        self.assertEqual(events[0]["money_raised_usd"], "")
        self.assertEqual(events[0]["round_type"], "safe")
        self.assertIn("INVESTOR_SAFE_USD150000", events[0]["amount_semantics"])
        self.assertNotEqual(company["all_observed_amounts_known"], "YES")

    def test_infinity_repeat_reports_are_one_disclosure_not_two_closings(self):
        company = next(r for r in self.companies if r["company_id"] == "infinity")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "infinity"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_date"], "2024-12-10")
        self.assertEqual(events[0]["money_raised_usd"], "1900000")
        self.assertIn("NOT_PROVEN_POST_CUTOFF_INCREMENT", events[0]["amount_semantics"])

    def test_aether_alias_chain_does_not_import_unrelated_fuel_round(self):
        company = next(r for r in self.companies if r["company_id"] == "feldy")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "feldy"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["money_raised_usd"], "2500000")
        self.assertEqual(events[0]["event_date"], "2024-10-24")
        self.assertIn("aethernrg.com", events[0]["source_url"])
        self.assertNotIn("aetherfuels", events[0]["source_url"])

    def test_raindrop_seed_does_not_include_later_series_a_or_namesake_focal(self):
        company = next(r for r in self.companies if r["company_id"] == "RM-dawn")
        self.assertEqual(company["disclosure_in_window"], "YES")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        events = [r for r in self.events if r["company_id"] == "RM-dawn"]
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["money_raised_usd"], "15000000")
        self.assertEqual(events[0]["event_date"], "2025-12-01")
        for cid in ["focal", "hatchet-run"]:
            self.assertEqual([r for r in self.events if r["company_id"] == cid], [])

    def test_quivr_known_total_survives_without_fabricated_window_round(self):
        company = next(r for r in self.companies if r["company_id"] == "quivr")
        self.assertEqual(company["disclosure_in_window"], "UNKNOWN")
        self.assertEqual(company["transaction_in_window_confirmed"], "UNKNOWN")
        self.assertEqual([r for r in self.events if r["company_id"] == "quivr"], [])
        known = next(r for r in read(os.path.join(OUT, "known_unknown.csv")) if r["company_id"] == "quivr")
        self.assertIn("USD1.7M", known["additional_known_evidence"])
        self.assertIn("July1,2023", known["unresolved_questions"])


class TestSpvLeadIsNotAFundingOutcome(unittest.TestCase):
    """An SPV closing is the fund's sale, not the company's funding."""

    @classmethod
    def setUpClass(cls_):
        cls_.companies = read(os.path.join(OUT, "company_labels.csv"))
        cls_.events = read(os.path.join(OUT, "funding_events.csv"))
        cls_.manifest = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))

    def spv_only(self):
        return [r for r in self.companies
                if r["funding_evidence_status"] == "INDIRECT_LEAD_SPV_ONLY"]

    def test_spv_only_companies_exist_and_are_not_positive(self):
        rows = self.spv_only()
        self.assertTrue(rows)
        for r in rows:
            self.assertEqual(r["disclosure_in_window"], "UNKNOWN", r["company_id"])
            self.assertEqual(r["disclosure_in_window"], "UNKNOWN")
            self.assertEqual(r["transaction_in_window_confirmed"], "UNKNOWN")
            self.assertEqual(r["spv_indirect_lead"], "YES")
            self.assertEqual(r["outcome_without_observed_positive"], "UNKNOWN_NOT_ZERO")

    def test_spv_evidence_is_kept_not_discarded(self):
        for r in self.spv_only():
            self.assertGreater(int(r["spv_lead_window_events"]), 0, r["company_id"])
            self.assertNotEqual(r["source_urls"], "", r["company_id"])
            self.assertNotEqual(r["sec_amount_sold_sum_usd"], "", r["company_id"])

    def test_spv_only_companies_are_excluded_from_the_positive_count(self):
        either = sum(r["disclosure_in_window"] == "YES"
                     or r["transaction_in_window_confirmed"] == "YES"
                     for r in self.companies)
        self.assertEqual(
            either,
            self.manifest["companies_with_any_in_window_evidence_either_dimension"])
        # An SPV-only company answers UNKNOWN on both, so it cannot reach this count.
        for r in self.companies:
            if r["funding_evidence_status"] == "INDIRECT_LEAD_SPV_ONLY":
                self.assertEqual(r["disclosure_in_window"], "UNKNOWN")
                self.assertEqual(r["transaction_in_window_confirmed"], "UNKNOWN")
        self.assertGreater(self.manifest["companies_with_spv_indirect_lead_only"], 0)

    def test_the_classes_are_reported_separately_and_sum_to_the_cohort(self):
        m = self.manifest
        self.assertEqual(sum(m["class_counts"].values()), 240)
        self.assertEqual(
            m["companies_with_in_window_public_disclosure"]
            + m["companies_with_issuer_sec_transaction_only"]
            + m["companies_with_spv_indirect_lead_only"]
            + m["companies_funding_known_window_undetermined"]
            + m["companies_conflict_held"] + m["companies_unknown"], 240)


class TestTwoDateRulesAreNotMixed(unittest.TestCase):
    """An announcement inside the window is not a transaction inside it."""

    @classmethod
    def setUpClass(cls_):
        cls_.companies = {r["company_id"]: r for r in
                          read(os.path.join(OUT, "company_labels.csv"))}
        cls_.events = read(os.path.join(OUT, "funding_events.csv"))

    def test_every_event_declares_an_evidence_class_and_a_date_rule(self):
        for e in self.events:
            self.assertIn(e["evidence_class"],
                          ("PRIMARY_ROUND_LEVEL", "ISSUER_SEC_SUPPLEMENTARY",
                           "SPV_INDIRECT_LEAD"), e["event_id"])
            self.assertIn(e["date_rule"],
                          ("SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE",
                           "TRANSACTION_FIRST_SALE_DATE"), e["event_id"])

    def test_a_registry_or_press_date_is_never_called_a_transaction_date(self):
        for e in self.events:
            if e["date_semantics"] in ("PROVIDER_ANNOUNCED_ON",
                                       "INVESTOR_PUBLIC_ANNOUNCEMENT",
                                       "CORROBORATED_PUBLIC_ANNOUNCEMENT",
                                       "COMPANY_PRESS_RELEASE"):
                self.assertEqual(e["date_rule"],
                                 "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE")

    def test_a_form_d_date_is_never_called_an_announcement(self):
        for e in self.events:
            if e["date_semantics"].startswith("SEC_"):
                self.assertEqual(e["date_rule"], "TRANSACTION_FIRST_SALE_DATE")

    def test_each_company_records_which_date_rules_support_it(self):
        for cid, r in self.companies.items():
            has_support = (r["disclosure_in_window"] == "YES" or r["transaction_in_window_confirmed"] == "YES"
                           or r["funding_evidence_status"]
                           == "FUNDING_KNOWN_WINDOW_UNDETERMINED")
            if has_support:
                self.assertNotEqual(r["in_window_date_rules"], "", cid)
            else:
                self.assertEqual(r["in_window_date_rules"], "", cid)

    def test_greenboard_and_octolane_are_held_on_the_date_rule(self):
        """Announced in window, recorded before the cutoff: not positives."""
        for cid in ("greenboard", "octolane-ai"):
            r = self.companies[cid]
            self.assertEqual(r["funding_evidence_status"], "CONFLICT_REVIEW_REQUIRED", cid)
            self.assertEqual(r["disclosure_in_window"], "UNKNOWN", cid)
            self.assertEqual(int(r["observed_window_events"]), 0, cid)
            self.assertEqual([e for e in self.events if e["company_id"] == cid], [])

    def test_the_retracted_evidence_is_preserved_not_deleted(self):
        conflicts = json.load(open(os.path.join(
            REPO, "data/metadata/y_recovery_20261107/public_time_conflicts_batch2.json"),
            encoding="utf-8"))
        held = {r["company_id"]: r for r in conflicts}
        for cid in ("greenboard", "octolane-ai"):
            self.assertIn(cid, held)
            row = held[cid]
            self.assertTrue(row["press_announcement_dates"])
            self.assertTrue(row["usd"])
            self.assertTrue(row["investors_from_press"])
            self.assertTrue(row["what_remains_unknown"])
            self.assertEqual(row["status"], "CONFLICT_REVIEW_REQUIRED")

    def test_low_precision_dates_near_a_boundary_are_flagged(self):
        flagged = [e for e in self.events if e["date_boundary_risk"] == "YES"]
        self.assertTrue(flagged)
        for e in flagged:
            self.assertTrue(e["event_date"].endswith("-01"), e["event_date"])
        # A placeholder inside 2025 crosses no boundary and must not be flagged.
        for e in self.events:
            if e["event_date"] == "2025-01-01":
                self.assertEqual(e["date_boundary_risk"], "NO")

    def test_a_company_dated_only_by_a_flagged_event_is_not_called_secure(self):
        by_company = {}
        for e in self.events:
            if e["evidence_class"] != "SPV_INDIRECT_LEAD":
                by_company.setdefault(e["company_id"], []).append(e)
        for cid, evs in by_company.items():
            row = self.companies[cid]
            if all(e["date_boundary_risk"] == "YES" for e in evs):
                # Shape-flagged throughout: either the review resolved it with
                # independent dated evidence, or the window stays undetermined.
                self.assertIn(row["date_precision_verdict"],
                              ("DATE_PASSES", "WINDOW_ATTRIBUTION_UNDETERMINED"), cid)
                self.assertEqual(
                    row["window_attribution"],
                    "ESTABLISHED_ONLY_FOR_THE_DIMENSIONS_MARKED_YES"
                    if row["date_precision_verdict"] == "DATE_PASSES"
                    else "UNDETERMINED_DATE_PRECISION", cid)
            else:
                self.assertEqual(row["window_attribution"], "ESTABLISHED_ONLY_FOR_THE_DIMENSIONS_MARKED_YES", cid)


class TestUnclassifiedEvidenceFailsClosed(unittest.TestCase):
    def test_an_unknown_tier_raises_rather_than_defaulting(self):
        import build_multisource_y as build
        with self.assertRaises(ValueError):
            build.decorate([{"evidence_tier": "SOME_NEW_SOURCE",
                             "date_semantics": "PROVIDER_ANNOUNCED_ON",
                             "event_date": "2025-01-01"}])

    def test_an_unknown_date_semantics_raises_rather_than_defaulting(self):
        import build_multisource_y as build
        with self.assertRaises(ValueError):
            build.decorate([{"evidence_tier": "CRUNCHBASE_EVENT",
                             "date_semantics": "SOMEONE_GUESSED",
                             "event_date": "2025-01-01"}])

class TestFrozenV1IsUntouched(unittest.TestCase):
    def test_funding_y_v1_is_not_modified_by_this_work(self):
        proc = subprocess.run(["git", "status", "--porcelain"], cwd=REPO,
                              capture_output=True, text=True, check=True)
        touched = [line[3:].strip() for line in proc.stdout.splitlines()]
        for path in touched:
            self.assertNotIn("funding_y_v1", path)
            self.assertNotIn("results/verified", path)


if __name__ == "__main__":
    unittest.main()


class TestDatePrecisionReview(unittest.TestCase):
    """Window attribution must be earned, not inferred from a date's shape."""

    @classmethod
    def setUpClass(cls_):
        cls_.companies = {r["company_id"]: r for r in
                          read(os.path.join(OUT, "company_labels.csv"))}
        cls_.events = read(os.path.join(OUT, "funding_events.csv"))
        cls_.manifest = json.load(open(os.path.join(OUT, "manifest.json"), encoding="utf-8"))
        cls_.review = {r["company_id"]: r for r in json.load(open(os.path.join(
            REPO, "data/metadata/y_recovery_20261107/date_precision_review_batch2.json"),
            encoding="utf-8"))}

    def test_the_raw_field_value_is_recorded_for_every_flagged_company(self):
        self.assertEqual(len(self.review), 14)
        for cid, r in self.review.items():
            self.assertIn(r["raw_announced_on"], ("2026-01-01", "2026-04-01"), cid)
            self.assertEqual(r["source_date_precision"], "NOT_SUPPLIED_BY_SOURCE", cid)
            self.assertTrue(r["registry_round_url"].startswith("https://"), cid)

    def test_the_interval_test_is_recorded_not_just_a_verdict(self):
        for cid, r in self.review.items():
            self.assertTrue(r["interval_wholly_inside_window_if_day"], cid)
            self.assertFalse(r["interval_wholly_inside_window_if_year"], cid)
            # Only a 1 January value survives a month-level reading.
            self.assertEqual(r["interval_wholly_inside_window_if_month"],
                             r["raw_announced_on"] == "2026-01-01", cid)

    def test_an_undetermined_company_keeps_its_funding_and_loses_only_the_window(self):
        rows = [r for r in self.companies.values()
                if r["funding_evidence_status"] == "FUNDING_KNOWN_WINDOW_UNDETERMINED"]
        self.assertEqual(len(rows), 13)
        for r in rows:
            self.assertEqual(r["funding_event_known"], "YES", r["company_id"])
            self.assertGreater(int(r["observed_window_events"]), 0, r["company_id"])
            self.assertNotEqual(r["source_urls"], "", r["company_id"])
            self.assertEqual(r["disclosure_in_window"], "UNKNOWN", r["company_id"])
            self.assertEqual(r["transaction_in_window_confirmed"], "UNKNOWN",
                             r["company_id"])
            self.assertEqual(r["window_attribution"],
                             "UNDETERMINED_DATE_PRECISION", r["company_id"])
            self.assertEqual(r["outcome_without_observed_positive"], "UNKNOWN_NOT_ZERO")

    def test_undetermined_companies_are_not_assigned_to_either_side(self):
        for r in self.companies.values():
            if r["funding_evidence_status"] == "FUNDING_KNOWN_WINDOW_UNDETERMINED":
                self.assertEqual(r["negative_label_approved"], "NO", r["company_id"])
        self.assertEqual(self.manifest["verified_negative_companies"], 0)
        self.assertEqual(
            self.manifest["companies_with_any_in_window_evidence_either_dimension"],
            self.manifest["companies_with_in_window_public_disclosure"]
            + self.manifest["companies_with_issuer_sec_transaction_only"])
        # The two dimensions must be reported separately, and only 12 of 240
        # companies have a confirmed transaction date against 93 disclosures.
        self.assertLess(self.manifest["companies_with_confirmed_in_window_transaction"],
                        self.manifest["companies_with_in_window_public_disclosure"])
        self.assertEqual(
            self.manifest["companies_with_disclosure_but_no_confirmed_transaction"]
            + self.manifest["companies_with_both_dimensions_yes"],
            self.manifest["companies_with_in_window_public_disclosure"])

    def test_every_class_is_counted_once_and_they_sum_to_the_cohort(self):
        m = self.manifest
        self.assertEqual(
            m["companies_with_in_window_public_disclosure"]
            + m["companies_with_issuer_sec_transaction_only"]
            + m["companies_with_spv_indirect_lead_only"]
            + m["companies_funding_known_window_undetermined"]
            + m["companies_conflict_held"] + m["companies_unknown"], 240)

    def test_buster_is_resolved_by_an_archived_first_party_post(self):
        r = self.companies["keystroke"]
        self.assertEqual(r["funding_evidence_status"], "IN_WINDOW_PUBLIC_DISCLOSURE")
        self.assertEqual(r["date_precision_verdict"], "DATE_PASSES")
        self.assertEqual(r["window_attribution"], "ESTABLISHED_ONLY_FOR_THE_DIMENSIONS_MARKED_YES")
        archived = [e for e in self.events if e["company_id"] == "keystroke"
                    and e["evidence_tier"] == "ARCHIVED_SNAPSHOT_FIRST_PARTY"]
        self.assertEqual(len(archived), 1)
        self.assertEqual(archived[0]["event_date"], "2025-04-21")
        self.assertEqual(archived[0]["money_raised_usd"], "2400000")
        # An archived announcement is still an announcement date, not a sale date.
        self.assertEqual(archived[0]["date_rule"],
                         "SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE")

    def test_a_flagged_company_without_a_verdict_fails_the_build(self):
        import build_multisource_y as build
        event = dict(company_id="a", event_id="one", event_date="2026-01-01",
                     date_semantics="PROVIDER_ANNOUNCED_ON", money_raised_usd="",
                     sec_amount_sold_usd="", investors="",
                     source_url="https://example.org/r",
                     evidence_tier="CRUNCHBASE_EVENT")
        with self.assertRaises(ValueError):
            build.finalize({"a": {"name_at_decision": "A"}}, [event],
                           {"a": "UNRESOLVED"}, {}, {}, set(), [])

    def test_a_2025_placeholder_needs_no_verdict_because_it_crosses_nothing(self):
        import build_multisource_y as build
        event = dict(company_id="a", event_id="one", event_date="2025-01-01",
                     date_semantics="PROVIDER_ANNOUNCED_ON", money_raised_usd="",
                     sec_amount_sold_usd="", investors="",
                     source_url="https://example.org/r",
                     evidence_tier="CRUNCHBASE_EVENT")
        row = build.finalize({"a": {"name_at_decision": "A"}}, [event],
                             {"a": "UNRESOLVED"}, {}, {}, set(), [])[0][0]
        self.assertEqual(row["funding_evidence_status"], "IN_WINDOW_PUBLIC_DISCLOSURE")
        self.assertEqual(row["window_attribution"], "ESTABLISHED_ONLY_FOR_THE_DIMENSIONS_MARKED_YES")
