import unittest
from src.outcome_tracking.build_outcome_coverage import build


class OutcomeCoverageTests(unittest.TestCase):
    def fixture(self, funding='UNKNOWN'):
        return ([dict(company_id='a', name_at_decision='A', funding_y=funding)],
            [dict(company_id='a', outcome_cutoff='2026-04-04', directory_status_proxy='Active')])

    def closure(self, row):
        row.update(historical_company_shutdown_declaration='YES', historical_shutdown_evidenced_by='2026-03-12',
            historical_shutdown_evidence_kind='ARCHIVED_FIRST_PARTY_STATEMENT', reviewed_evidence_urls=['https://example.com/notice'])

    def test_shutdown_covers_unknown_funding_without_relabeling(self):
        f, s = self.fixture(); self.closure(s[0]); r = build(f, s)[0]
        self.assertEqual(r['outcome_covered'], 'YES')
        self.assertEqual(r['financing_y'], 'UNKNOWN')
        self.assertEqual(r['financing_negative_inferred'], 'NO')

    def test_funding_and_shutdown_is_one_company(self):
        f, s = self.fixture('YES'); self.closure(s[0]); rows = build(f, s)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['coverage_basis'], 'FINANCING_OBSERVED|COMPANY_SHUTDOWN_DECLARATION')

    def test_active_or_directory_inactive_alone_not_covered(self):
        for proxy in ['Active', 'Inactive', 'Acquired']:
            f, s = self.fixture(); s[0]['directory_status_proxy'] = proxy
            self.assertEqual(build(f, s)[0]['outcome_covered'], 'NO')

    def test_post_cutoff_shutdown_not_backdated(self):
        f, s = self.fixture(); self.closure(s[0]); s[0]['historical_shutdown_evidenced_by'] = '2026-10-01'
        self.assertEqual(build(f, s)[0]['outcome_covered'], 'NO')

    def test_approved_silence_rule_counts_but_remains_presumed(self):
        f, s = self.fixture(); s[0].update(jeff_presumed_dead_at_cutoff='YES', reviewed_evidence_urls=['https://example.com/review'])
        r = build(f, s)[0]
        self.assertEqual(r['outcome_covered'], 'YES')
        self.assertEqual(r['shutdown_declaration_by_status_cutoff'], 'UNKNOWN')

    def test_cohort_mismatch_rejected(self):
        f, s = self.fixture(); s[0]['company_id'] = 'other'
        with self.assertRaises(ValueError): build(f, s)

    def provider(self, **updates):
        r = dict(company_id='a', reported_status='Out of Business', reported_status_date='2025-06-21',
            review_status='APPROVED_PROVIDER_STATUS', identity_verified=True, coverage_eligible=True,
            evidence_receipts=['user-image-hash.json'], source_url='https://example.com/profile')
        r.update(updates)
        return r

    def test_provider_screenshot_status_covers_without_fabricating_declaration(self):
        f, s = self.fixture(); r = build(f, s, [self.provider()])[0]
        self.assertEqual(r['outcome_covered'], 'YES')
        self.assertEqual(r['shutdown_declaration_by_status_cutoff'], 'UNKNOWN')
        self.assertEqual(r['financing_y'], 'UNKNOWN')
        self.assertEqual(r['coverage_basis'], 'REVIEWED_PROVIDER_OUT_OF_BUSINESS')

    def test_provider_conflict_or_post_cutoff_not_admitted(self):
        f, s = self.fixture()
        for change in [dict(coverage_eligible=False), dict(reported_status_date='2026-10-01')]:
            self.assertEqual(build(f, s, [self.provider(**change)])[0]['outcome_covered'], 'NO')

    def test_funding_and_provider_status_not_double_counted(self):
        f, s = self.fixture('YES'); rows = build(f, s, [self.provider()])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['outcome_covered'], 'YES')

    def test_unreviewed_or_duplicate_provider_identity_rejected(self):
        f, s = self.fixture()
        for reviews in [[self.provider(identity_verified=False)], [self.provider(), self.provider()]]:
            with self.assertRaises(ValueError): build(f, s, reviews)
