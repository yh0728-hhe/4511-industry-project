"""Adversarial tests for offline job-date recovery: boundaries, missing
ends, duplicate/conflicting jobs, wrong person/org, repeat-founder timing."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("recover_job_dates", ROOT / "src/historical_x/recover_job_dates.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def entity(uuid, person_uuid, person_perm, org_uuid, org_perm, title, job_type,
           started=None, ended=None, job_perm=None):
    props = dict(
        person_identifier=dict(uuid=person_uuid, permalink=person_perm, value=person_perm),
        organization_identifier=dict(uuid=org_uuid, permalink=org_perm, value=org_perm),
        identifier=dict(uuid=uuid, permalink=job_perm or uuid, value=title),
        title=title, job_type=job_type)
    if started is not None:
        props["started_on"] = started
    if ended is not None:
        props["ended_on"] = ended
    return {"uuid": uuid, "properties": props}


IDENTITY_ROW = dict(
    company_id="RM-x", name_at_decision="X", our_domains="", resolution="", cb_permalink="x-org",
    cb_name="X", cb_legal_name="", cb_website="", cb_operating_status="", cb_num_funding_rounds="",
    cb_last_funding_at="", rounds_seen="", rounds_in_window="", cumulative_usd_in_window="",
    first_in_window_date="", last_in_window_date="", y_class="", our_survival="", note="",
    base_y_class="", recovery_outcome="", recovery_note="", identity_review_required="NO",
    identity_source="", known_amount_sum_usd="", events_with_amount="", amounts_complete="",
    binary_y_confirmed_positive_only="", candidate_evaluation_member="", negative_definition="")


class RecoverJobDatesTests(unittest.TestCase):
    def identities(self, **overrides):
        row = dict(IDENTITY_ROW, **overrides)
        return {row["company_id"]: row}, ({row["cb_permalink"]: row["company_id"]}
                                           if row["identity_review_required"] == "NO" and row["cb_permalink"] else {})

    def test_start_interval_crossing_cutoff_is_not_start_ok(self):
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2024-04-01", "precision": "month"}), "f.json", "h")
        self.assertEqual(m.start_tier(row)[2], "START_INTERVAL_CROSSES_CUTOFF")

    def test_exact_cutoff_day_is_start_ok(self):
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2024-04-04", "precision": "day"}), "f.json", "h")
        self.assertEqual(m.start_tier(row)[2], "START_OK")

    def test_missing_ended_on_is_conditional_not_verified_ongoing(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2023-01-01", "precision": "day"}), "f.json", "h")
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["end_known"], "NO")
        self.assertEqual(classified["held_at_cutoff_conditional"], "CONDITIONAL_PER_SOURCE_NOT_VERIFIED")

    def test_end_interval_overlapping_cutoff_is_uncertain_not_ended_or_held(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2023-01-01", "precision": "day"},
                                ended={"value": "2024-01-01", "precision": "year"}), "f.json", "h")
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["end_tier"], "END_INTERVAL_UNCERTAIN_AT_CUTOFF")
        self.assertEqual(classified["held_at_cutoff_conditional"], "UNCERTAIN")

    def test_end_known_fully_after_cutoff_qualifies_as_held(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2023-01-01", "precision": "day"},
                                ended={"value": "2024-05-01", "precision": "day"}), "f.json", "h")
        self.assertEqual(m.classify_job(row, org_map, ids)["held_at_cutoff_conditional"], "YES")

    def test_end_known_fully_before_cutoff_is_not_held(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2022-01-01", "precision": "day"},
                                ended={"value": "2023-01-01", "precision": "day"}), "f.json", "h")
        self.assertEqual(m.classify_job(row, org_map, ids)["held_at_cutoff_conditional"], "NO")

    def test_board_member_with_founder_title_quarantined_not_staff(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "Founder & Board Member", "board_member",
                                started={"value": "2022-01-01", "precision": "day"}), "f.json", "h")
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["role_category"], "NON_STAFF_QUARANTINED")
        self.assertEqual(classified["founder_title_detected"], "YES")

    def test_org_not_in_verified_identity_is_not_matched_to_company(self):
        ids, org_map = self.identities(identity_review_required="YES")
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2022-01-01", "precision": "day"}), "f.json", "h")
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["company_id"], "")
        self.assertIn("ORG_NOT_IN_VERIFIED_COHORT_IDENTITY", classified["review_reasons"])

    def test_wrong_org_permalink_does_not_match_company(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "not-x-org", "CEO", "executive",
                                started={"value": "2022-01-01", "precision": "day"}), "f.json", "h")
        self.assertEqual(m.classify_job(row, org_map, ids)["company_id"], "")

    def test_duplicate_job_uuid_identical_content_kept_once(self):
        rows = [m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                  started={"value": "2022-01-01", "precision": "day"}), f, "h")
                for f in ("f1.json", "f2.json")]
        kept, conflicted = m.dedup(rows)
        self.assertEqual(len(kept), 1)
        self.assertEqual(conflicted, [])

    def test_conflicting_duplicate_job_uuid_is_quarantined_not_last_write_wins(self):
        rows = [m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                  started={"value": "2022-01-01", "precision": "day"}), "f1.json", "h1"),
                m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CTO", "executive",
                                  started={"value": "2022-01-01", "precision": "day"}), "f2.json", "h2")]
        kept, conflicted = m.dedup(rows)
        self.assertEqual(kept, [])
        self.assertEqual(len(conflicted), 2)

    def test_repeat_founder_prior_role_strictly_before_current_qualifies(self):
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2023-06-01", "precision": "month"}), "f.json", "h"), org_map, ids)
        prior = m.classify_job(m.extract(entity("pri", "p1", "per1", "o2", "other-org", "Founder", "executive",
            started={"value": "2020-01-01", "precision": "day"},
            ended={"value": "2022-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        pairs = m.repeat_founder_candidates([current, prior])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["repeat_founder_qualifies"], "YES")

    def test_prior_founding_concurrent_or_after_current_start_excluded(self):
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2022-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        later = m.classify_job(m.extract(entity("lat", "p1", "per1", "o2", "other-org", "Founder", "executive",
            started={"value": "2023-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        pairs = m.repeat_founder_candidates([current, later])
        self.assertEqual(pairs[0]["repeat_founder_qualifies"], "NO")

    def test_ambiguous_overlapping_prior_start_is_excluded_not_assumed_prior(self):
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2022-06-01", "precision": "month"}), "f.json", "h"), org_map, ids)
        prior = m.classify_job(m.extract(entity("pri", "p1", "per1", "o2", "other-org", "Founder", "executive",
            started={"value": "2022-01-01", "precision": "year"}), "f.json", "h"), org_map, ids)
        pairs = m.repeat_founder_candidates([current, prior])
        self.assertEqual(pairs[0]["repeat_founder_qualifies"], "NO")
        self.assertEqual(pairs[0]["note"], "AMBIGUOUS_OVERLAP_EXCLUDED")

    def test_prior_role_for_different_person_is_not_joined_as_repeat_founder(self):
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2023-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        other_person_prior = m.classify_job(m.extract(entity("pri", "p2", "per2", "o2", "other-org", "Founder", "executive",
            started={"value": "2020-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        self.assertEqual(m.repeat_founder_candidates([current, other_person_prior]), [])

    def test_prior_role_for_same_uuid_different_permalink_is_not_silently_trusted(self):
        """Equality for joins is by person_uuid; a spoofed/renamed permalink
        with the same uuid still joins on uuid, never on permalink alone."""
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2023-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        prior = m.classify_job(m.extract(entity("pri", "p1", "per1-renamed", "o2", "other-org", "Founder", "executive",
            started={"value": "2020-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        pairs = m.repeat_founder_candidates([current, prior])
        self.assertEqual(len(pairs), 1)

    def test_investor_title_with_staff_jobtype_is_quarantined_not_staff(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "Investor", "executive",
                                started={"value": "2022-01-01", "precision": "day"}), "f.json", "h")
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["role_category"], "NON_STAFF_QUARANTINED")
        self.assertEqual(classified["external_title_detected"], "YES")
        self.assertIn("TITLE_JOBTYPE_CONFLICT_EXTERNAL_TITLE_STAFF_JOBTYPE", classified["review_reasons"])

    def test_missing_title_is_not_flagged_external_or_founder(self):
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "", "executive",
                                started={"value": "2022-01-01", "precision": "day"}), "f.json", "h")
        ids, org_map = self.identities()
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["external_title_detected"], "NO")
        self.assertEqual(classified["founder_title_detected"], "NO")

    def test_current_role_already_ended_before_cutoff_is_not_valid_repeat_founder_anchor(self):
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2018-01-01", "precision": "day"},
            ended={"value": "2020-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        prior = m.classify_job(m.extract(entity("pri", "p1", "per1", "o2", "other-org", "Founder", "executive",
            started={"value": "2010-01-01", "precision": "day"},
            ended={"value": "2015-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        self.assertEqual(m.repeat_founder_candidates([current, prior]), [])

    def test_prior_founding_at_other_cohort_company_qualifies_not_excluded_as_unknown_other(self):
        """A prior founder role at a DIFFERENT, also-trusted cohort company
        must still qualify; it is not merely "no company_id" OTHER evidence."""
        row2 = dict(IDENTITY_ROW, company_id="RM-y", cb_permalink="y-org")
        ids = {"RM-x": IDENTITY_ROW, "RM-y": row2}
        org_map = {"x-org": "RM-x", "y-org": "RM-y"}
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2023-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        prior = m.classify_job(m.extract(entity("pri", "p1", "per1", "o2", "y-org", "Founder", "executive",
            started={"value": "2018-01-01", "precision": "day"},
            ended={"value": "2020-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        pairs = m.repeat_founder_candidates([current, prior])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["repeat_founder_qualifies"], "YES")
        self.assertEqual(pairs[0]["prior_company_id"], "RM-y")

    def test_prior_org_identity_review_required_is_blocked_not_assumed_prior(self):
        ids, org_map = self.identities()
        org_review_required = {"ambiguous-org": "YES"}
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2023-01-01", "precision": "day"}), "f.json", "h"), org_map, ids, org_review_required)
        prior = m.classify_job(m.extract(entity("pri", "p1", "per1", "o2", "ambiguous-org", "Founder", "executive",
            started={"value": "2018-01-01", "precision": "day"}), "f.json", "h"), org_map, ids, org_review_required)
        self.assertEqual(prior["org_identity_ambiguous"], "YES")
        pairs = m.repeat_founder_candidates([current, prior])
        self.assertEqual(pairs[0]["repeat_founder_qualifies"], "NO")
        self.assertEqual(pairs[0]["note"], "AMBIGUOUS_ORG_IDENTITY_REVIEW_REQUIRED_BLOCKED")

    def test_same_org_uuid_different_permalink_is_not_treated_as_different_prior_org(self):
        """A permalink rename at the SAME org_uuid is still the current
        company, never a distinct prior org."""
        ids, org_map = self.identities()
        current = m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", "Founder & CEO", "executive",
            started={"value": "2023-01-01", "precision": "day"}), "f.json", "h"), org_map, ids)
        same_org_renamed = m.classify_job(m.extract(entity("alt", "p1", "per1", "o1", "x-org-renamed",
            "Founder", "executive", started={"value": "2010-01-01", "precision": "day"}), "f.json", "h"),
            org_map, ids)
        self.assertEqual(m.repeat_founder_candidates([current, same_org_renamed]), [])

    def test_inverted_end_before_start_is_blocked_from_held_and_repeat_founder(self):
        ids, org_map = self.identities()
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
            started={"value": "2022-06-01", "precision": "day"},
            ended={"value": "2020-01-01", "precision": "day"}), "f.json", "h")
        classified = m.classify_job(row, org_map, ids)
        self.assertEqual(classified["date_consistency"], "INVERTED_END_BEFORE_START_BLOCKED")
        self.assertEqual(classified["held_at_cutoff_conditional"], "INVALID_BLOCKED")

    def test_duplicate_company_id_in_identity_csv_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            out_dir = repo / Path(m.IDENTITIES).parent
            out_dir.mkdir(parents=True)
            with (out_dir / "company_labels.csv").open("w", encoding="utf-8", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=list(IDENTITY_ROW), lineterminator="\n")
                writer.writeheader()
                writer.writerow(IDENTITY_ROW)
                writer.writerow(IDENTITY_ROW)
            with self.assertRaises(ValueError):
                m.load_identities(repo)

    def test_missing_expected_raw_cache_file_fails_build_not_silent_partial(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            (repo / m.RAW_DIR).mkdir(parents=True)
            with self.assertRaises(ValueError):
                m.load_raw_jobs(repo)

    def test_missing_started_on_field_entirely_is_excluded_not_zero(self):
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive"), "f.json", "h")
        self.assertEqual(row["started_on_value"], "")
        self.assertEqual(m.start_tier(row)[2], "START_MISSING")

    def test_invalid_calendar_date_is_unverifiable_not_silently_coerced(self):
        row = m.extract(entity("j1", "p1", "per1", "o1", "x-org", "CEO", "executive",
                                started={"value": "2024-02-30", "precision": "day"}), "f.json", "h")
        self.assertEqual(m.start_tier(row)[2], "START_DATE_UNVERIFIABLE")

    @unittest.skipUnless(all(len(list((ROOT / m.RAW_DIR).glob(pattern))) == count
        for pattern, count in m.EXPECTED_RAW_FILE_COUNTS.items()),
        "Existing ignored jobs caches required; tests never fetch data")
    def test_build_is_reproducible_byte_identical_on_repeat_run(self):
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            m.build(ROOT, out)
            before = {p.name: p.read_bytes() for p in out.iterdir()}
            m.build(ROOT, out)
            self.assertEqual(before, {p.name: p.read_bytes() for p in out.iterdir()})

    @unittest.skipUnless(all(len(list((ROOT / m.RAW_DIR).glob(pattern))) == count
        for pattern, count in m.EXPECTED_RAW_FILE_COUNTS.items()),
        "Existing ignored jobs caches required; tests never fetch data")
    def test_build_manifest_has_zero_api_and_model_calls(self):
        with tempfile.TemporaryDirectory() as temp:
            manifest = m.build(ROOT, Path(temp))
            self.assertEqual(manifest["api_calls"], 0)
            self.assertEqual(manifest["model_calls"], 0)
            self.assertNotEqual(manifest["total_raw_job_entities"], 0)


class RootIntegrationRegressions(unittest.TestCase):
    def classified(self, title="Founder & CEO", start="2023-01-01", ended=None):
        ids = {"RM-x": IDENTITY_ROW}
        return m.classify_job(m.extract(entity("cur", "p1", "per1", "o1", "x-org", title, "executive",
            started={"value": start, "precision": "day"}, ended=ended), "cache.json", "sha"),
            {"x-org": "RM-x"}, ids)

    def test_future_hire_never_appears_in_company_features(self):
        rows = m.company_job_features({"RM-x": IDENTITY_ROW}, [self.classified(start="2025-01-01")], [])
        self.assertEqual(rows[0]["eligible_cohort_staff_unique_people_observed"], 0)
        self.assertEqual(rows[0]["cohort_staff_held_conditional_not_verified_unique_people"], "")

    def test_no_cached_history_is_unknown_not_false_repeat_founder(self):
        row = m.company_job_features({"RM-x": IDENTITY_ROW}, [], [])[0]
        self.assertEqual(row["repeat_founder_qualifying_unique_people"], "")
        self.assertEqual(row["repeat_founder_evidence_status"], "UNKNOWN_NO_QUALIFYING_CACHED_EVIDENCE")

    def test_missing_title_cannot_be_staff(self):
        self.assertNotEqual(self.classified(title="")["role_category"], "STAFF")

    def test_source_lineage_preserves_filename_hash_pairs(self):
        raw = dict(self.classified())
        kept, _ = m.dedup([dict(raw, source_cache_file="a.json", source_cache_sha256="z"),
                           dict(raw, source_cache_file="b.json", source_cache_sha256="a")])
        self.assertEqual(json.loads(kept[0]["source_observations_json"]), [["a.json", "z"], ["b.json", "a"]])

    def test_missing_uuid_is_rejected(self):
        raw = entity("cur", "", "per1", "o1", "x-org", "CEO", "executive")
        with self.assertRaises(ValueError):
            m.extract(raw, "cache.json", "sha")


if __name__ == "__main__":
    unittest.main()
