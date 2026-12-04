"""Survival rules must not convert funding/website missingness into death."""
import html
import importlib.util
import json
import tempfile
import shutil
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('audit', Path(__file__).with_name('audit_no_funding_survival.py'))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
spec2 = importlib.util.spec_from_file_location('activity', Path(__file__).with_name('extract_survival_activity_leads.py'))
activity = importlib.util.module_from_spec(spec2)
spec2.loader.exec_module(activity)


class SurvivalSafety(unittest.TestCase):
    def test_historical_acquisition_needs_dated_issuer_or_acquirer_evidence(self):
        review={'acquisition_announcement_by_cutoff':'YES',
            'acquisition_identity_verified':True,'acquisition_source_proof_verified':True,
            'urls':['https://issuer.example/'],
            'acquisition_announcement_date_semantics':'ARCHIVED_FIRST_PARTY_DECLARATION_AVAILABLE_BY',
            'acquisition_evidenced_by':'2026-04-02'}
        m.validate_historical_acquisition(review)
        review['acquisition_evidenced_by']='2026-04-05'
        with self.assertRaises(ValueError):m.validate_historical_acquisition(review)
        review['acquisition_evidenced_by']='2026-04-02'
        review['acquisition_source_proof_verified']=False
        with self.assertRaises(ValueError):m.validate_historical_acquisition(review)
        review['acquisition_source_proof_verified']=True
        review['acquisition_announcement_date_semantics']='SOCIAL_ID_INFERRED'
        with self.assertRaises(ValueError):m.validate_historical_acquisition(review)

    def test_quivr_archive_and_after_cutoff_pivot_do_not_become_historical_death(self):
        repo = Path(__file__).resolve().parents[2]
        path = repo/'data/metadata/survival_no_funding_20261107/root_domain_chronology_reviews.json'
        review = next(r for r in json.loads(path.read_text(encoding='utf-8')) if r['company_id']=='quivr')
        m.validate_historical_declaration(review)
        self.assertEqual(review['shutdown_by_cutoff'], 'UNKNOWN')
        self.assertEqual(review['shutdown_announcement_by_cutoff'], 'UNKNOWN')
        # Capture timestamps are deliberately not supplied as last meaningful
        # information/update dates, so neither silence rule becomes established.
        self.assertEqual(m.jeff_rules(review), ('NOT_ESTABLISHED', 'NOT_ESTABLISHED'))

    def test_no_observation_is_not_death(self):
        self.assertEqual(m.jeff_rules({}), ('NOT_ESTABLISHED', 'NOT_ESTABLISHED'))
        self.assertEqual(m.classify({}, '', {}), 'UNDETERMINED')

    def test_inactive_is_not_shutdown_or_acquisition(self):
        self.assertEqual(m.classify({}, 'Inactive', {}), 'YC_REPORTED_INACTIVE_NOT_SHUTDOWN_CONFIRMED')
        self.assertEqual(m.classify({}, 'Inactive', {'current_status': 'ACQUISITION_CONFIRMED_NOT_FAILURE_DEATH'}), 'ACQUISITION_CONFIRMED_NOT_FAILURE_DEATH')

    def test_old_last_information_requires_search_coverage(self):
        review = {'last_verified_information_date': '2024-04-04'}
        self.assertEqual(m.jeff_rules(review)[1], 'NOT_ESTABLISHED')
        review['information_search_review_complete'] = True
        self.assertEqual(m.jeff_rules(review)[1], 'YES')

    def test_current_evidence_does_not_invalidate_historical_silence(self):
        self.assertEqual(m.jeff_rules({'last_verified_information_date': '2026-11-07'})[1], 'NOT_ESTABLISHED')
        self.assertEqual(m.jeff_rules({'last_verified_information_date': '2025-01-15'})[1], 'NO_RECENT_INFORMATION_EXISTS')

    def test_website_rule_requires_identity_and_endpoint_comparison(self):
        review = {'verified_website_unchanged_since': '2025-04-04', 'website_content_compared_through': '2026-04-04'}
        self.assertEqual(m.jeff_rules(review)[0], 'NOT_ESTABLISHED')
        review['website_identity_verified'] = True
        self.assertEqual(m.jeff_rules(review)[0], 'YES')
        review['website_content_compared_through'] = '2025-11-01'
        self.assertEqual(m.jeff_rules(review)[0], 'NOT_ESTABLISHED')

    def test_yc_parser_only_company_own_status(self):
        data = {'props': {'company': {'ycdc_status': 'Active', 'name': 'A'}, 'related': {'ycdc_status': 'Inactive'}}}
        body = '<div data-page="'+html.escape(json.dumps(data), quote=True)+'"></div>'
        self.assertEqual(m.yc_fields(body)['ycdc_status'], 'Active')
        self.assertEqual(m.yc_fields('Forbidden'), {})

    def test_shutdown_phrase_is_review_marker_only(self):
        fields = m.site_fields('<script>shutting down</script><p>We are shutting down.</p>')
        self.assertEqual(len(fields['review_markers']), 1)
        self.assertNotIn('current_status', fields)

    def test_activity_rejects_namesake_company_and_nonpublic_launch(self):
        props = {'company': {'id': 1}, 'launches': [
            {'company': {'id': 2}, 'state': 'public', 'created_at': '2025-01-01'},
            {'company': {'id': 1}, 'state': 'draft', 'created_at': '2025-01-01'}]}
        self.assertEqual(activity.extract(props, 'a', 'url'), [])

    def test_activity_creation_not_publication_or_survival(self):
        props = {'company': {'id': 1}, 'launches': [
            {'company': {'id': 1}, 'state': 'public', 'created_at': '2025-01-01', 'url': 'https://example.org/launch'}]}
        event = activity.extract(props, 'a', 'url')[0]
        self.assertEqual(event['date_semantics'], 'YC_LAUNCH_CREATED_AT_NOT_PUBLICATION')
        self.assertEqual(event['archived_replay_verified'], 'NO')
        self.assertEqual(event['assessment'], 'DATED_ACTIVITY_LEAD_NOT_ENDPOINT_SURVIVAL_PROOF')

    def test_news_date_does_not_verify_article(self):
        props = {'company': {'id': 1}, 'newsItems': [{'date': 'May 01, 2026', 'url': 'https://example.org/?tracking=xyz'}]}
        event = activity.extract(props, 'a', 'url')[0]
        self.assertIn('ARTICLE_IDENTITY_DATE_AND_CONTENT_REVIEW_REQUIRED', event['assessment'])
        self.assertEqual(event['source_url'], 'https://example.org/')

    def test_historical_shutdown_needs_pre_cutoff_content_and_identity(self):
        good={'shutdown_announcement_by_cutoff':'YES','closure_evidence_kind':'ARCHIVED_FIRST_PARTY_STATEMENT',
            'identity_verified':True,'proof_verified':True,'closure_evidenced_by':'2026-03-12','urls':['archive-url']}
        m.validate_historical_declaration(good)
        for changes in ({'proof_verified':False}, {'identity_verified':False},
                        {'closure_evidence_kind':'CURRENT_DIRECTORY_INACTIVE'}, {'closure_evidenced_by':'2026-04-05'}):
            with self.assertRaises(ValueError):
                m.validate_historical_declaration(good | changes)

    def test_legal_dissolution_does_not_establish_operational_death(self):
        root=Path(__file__).resolve().parents[2]
        manifest=json.loads((root/m.OUT/'manifest.json').read_text(encoding='utf-8'))
        with tempfile.TemporaryDirectory() as tmp:
            target=Path(tmp)
            for name in manifest['input_sha256']:
                path=target/name
                path.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(root/name,path)
            rebuilt=m.build(target)
            record=next(r for r in m.rows(target/m.OUT/'company_survival_triage.csv') if r['company_id']=='stitch-technologies')
            self.assertEqual(record['legal_entity_status'],'DISSOLVED')
            self.assertEqual(record['historical_shutdown_confirmed'],'UNKNOWN')
            self.assertEqual(record['shutdown_announcement_by_cutoff'],'UNKNOWN')
            self.assertEqual(rebuilt['company_shutdown_declarations_before_cutoff'],2)

    def test_activity_offline_rebuild_without_raw_html(self):
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as tmp:
            dst=Path(tmp)
            (dst/activity.META).mkdir(parents=True)
            (dst/activity.OUT).mkdir(parents=True)
            for name in ('public_observations.json','yc_activity_parsed_inputs.json'):
                shutil.copyfile(root/activity.META/name,dst/activity.META/name)
            first=activity.run(dst)
            before=(dst/activity.META/'dated_activity_leads.json').read_bytes()
            self.assertEqual(first,activity.run(dst))
            self.assertEqual(before,(dst/activity.META/'dated_activity_leads.json').read_bytes())
            self.assertEqual(first['events'],167)


if __name__ == '__main__':
    unittest.main()
