"""Offline safety regressions: collection failures and financing-label semantics."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


def module(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / ('src/funding/'+name+'.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


c = module('recollect_y_targets')
b = module('build_multisource_y')


class Fake(c.Client):
    def __init__(self, responses):
        self.responses = iter(responses)
        self.payloads = []

    def request(self, path, body=None):
        self.payloads.append(copy.deepcopy(body))
        result = next(self.responses)
        if isinstance(result, Exception):
            raise result
        return result


def page(count, *ids):
    return dict(count=count, entities=[dict(uuid=u, properties={}) for u in ids])


class CollectionSafety(unittest.TestCase):
    def test_pagination_uses_last_uuid_until_complete(self):
        client = Fake([page(3, 'a', 'b'), page(3, 'c')])
        self.assertEqual(len(client.search('funding_rounds', [], [])), 3)
        self.assertEqual(client.payloads[1]['after_id'], 'b')

    def test_failure_is_not_no_rounds(self):
        for responses in ([{}], [page(2, 'a'), page(2)],
                          [page(2, 'a'), RuntimeError('HTTP_ERROR_429')],
                          [page(2, 'a'), page(3, 'b')],
                          [page(2, 'a'), page(2, 'a'), page(2, 'a')]):
            with self.subTest(responses=responses), self.assertRaises(RuntimeError):
                Fake(responses).search('funding_rounds', [], [])

    def test_duplicate_uuid_conflict_rejected(self):
        response = page(2, 'a', 'a')
        response['entities'][1]['properties'] = {'changed': True}
        with self.assertRaisesRegex(RuntimeError, 'CONFLICTING'):
            Fake([response]).search('funding_rounds', [], [])

    def test_zero_budget_stops_before_reading_key_or_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, 'BUDGET'):
                c.Client(tmp, cap=0).request('/test')

    def test_empty_is_valid_only_with_declared_zero(self):
        self.assertEqual(Fake([page(0)]).search('funding_rounds', [], []), [])
        with self.assertRaises(RuntimeError):
            Fake([page(1)]).search('funding_rounds', [], [])


class FundingSemantics(unittest.TestCase):
    def setUp(self):
        self.companies = {'a': {'name_at_decision': 'A'}}
        # Every event must now declare its date semantics as well as its tier,
        # because the build derives the evidence class and the date rule from
        # them and refuses to guess either one.
        self.event = dict(company_id='a', event_id='one', event_date='2025-01-01',
            date_semantics='INVESTOR_PUBLIC_ANNOUNCEMENT',
            money_raised_usd='', sec_amount_sold_usd='', investors='',
            source_url='https://example.org/round',
            evidence_tier='FIRST_PARTY_INVESTOR')

    def finish(self, events, history=None):
        return b.finalize(self.companies, events, {'a': 'UNRESOLVED'}, history or {}, {}, set())

    def test_absence_does_not_assign_zero(self):
        for history in ({}, {'a': 2}):
            row = self.finish([], history)[0][0]
            # UNKNOWN on both dimensions, and never a negative.
            self.assertEqual(row['disclosure_in_window'], 'UNKNOWN')
            self.assertEqual(row['transaction_in_window_confirmed'], 'UNKNOWN')
            self.assertEqual(row['window_attribution'], 'NOT_ESTABLISHED')
            self.assertEqual(row['negative_label_approved'], 'NO')
            self.assertEqual(row['outcome_without_observed_positive'], 'UNKNOWN_NOT_ZERO')

    def test_undisclosed_money_does_not_erase_the_disclosure_or_become_zero(self):
        row = self.finish([self.event])[0][0]
        self.assertEqual(row['disclosure_in_window'], 'YES')
        self.assertEqual(row['known_amount_sum_usd'], '')
        self.assertEqual(row['all_observed_amounts_known'], 'NO')

    def test_issuer_sec_is_supplementary_only(self):
        self.event['evidence_tier'] = 'SEC_FORM_D_SUPPLEMENTARY'
        self.event['date_semantics'] = 'SEC_FIRST_SALE_DATE'
        row = self.finish([self.event])[0][0]
        self.assertEqual(row['funding_evidence_status'],
                         'IN_WINDOW_ISSUER_SEC_TRANSACTION_ONLY')
        # A Form D answers the TRANSACTION dimension, never the disclosure one.
        self.assertEqual(row['disclosure_in_window'], 'UNKNOWN')
        self.assertEqual(row['transaction_in_window_confirmed'], 'YES')
        self.assertEqual(row['transaction_date_semantics'], 'SEC_FIRST_SALE_DATE')

    def test_an_spv_lead_is_not_a_positive_at_any_level(self):
        self.event['evidence_tier'] = 'SEC_FORM_D_SPV_SUPPLEMENTARY'
        self.event['date_semantics'] = 'SEC_SPV_FIRST_SALE_DATE'
        row = self.finish([self.event])[0][0]
        self.assertEqual(row['funding_evidence_status'], 'INDIRECT_LEAD_SPV_ONLY')
        # Answers NEITHER dimension.
        self.assertEqual(row['disclosure_in_window'], 'UNKNOWN')
        self.assertEqual(row['transaction_in_window_confirmed'], 'UNKNOWN')
        self.assertEqual(row['spv_indirect_lead'], 'YES')
        # The evidence survives even though the label does not.
        self.assertEqual(int(row['spv_lead_window_events']), 1)
        self.assertEqual(row['source_urls'], 'https://example.org/round')

    def test_boundary_outside_and_invalid_dates_fail(self):
        for value in ('2024-04-04', '2026-04-05', '2026-06-23', '2025-02-30', '20250101'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.finish([dict(self.event, event_date=value)])
        self.assertTrue(b.valid_window('2026-04-04'))

    def test_duplicate_event_and_conflicting_ownership(self):
        self.assertEqual(len(self.finish([self.event, copy.deepcopy(self.event)])[1]), 1)
        with self.assertRaises(ValueError):
            self.finish([self.event, dict(self.event, money_raised_usd=1)])
        with self.assertRaises(ValueError):
            self.finish([dict(self.event, company_id='other')])

    def test_conflicting_round_not_overwritten(self):
        with self.assertRaises(ValueError):
            b.merge_rounds({'a': {'amount': 1}}, {'a': {'amount': 2}})

    def test_review_rejects_shortlink_provider_and_wrong_pointone(self):
        reviews = json.loads((ROOT/b.META/'identity_reviews.json').read_text(encoding='utf-8'))
        by_id = {r['company_id']: r for r in reviews}
        self.assertEqual({r['permalink'] for r in by_id['bitesight']['accepted_candidates']}, {'bitesight'})
        self.assertEqual({r['permalink'] for r in by_id['pointone']['accepted_candidates']}, {'pointone-technologies'})

    def test_rebuild_is_byte_reproducible_and_excludes_future_round(self):
        # Run in an isolated copy; the checked-in candidate is not mutated by tests.
        with tempfile.TemporaryDirectory() as tmp:
            target = Path(tmp)
            manifest = json.loads((ROOT/b.OUT/'manifest.json').read_text())
            for name in manifest['input_sha256']:
                path = target/name
                path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT/name, path)
            first = b.build(target)
            second = b.build(target)
            self.assertEqual(first, second)
            self.assertEqual(first['verified_negative_companies'], 0)
            self.assertEqual(first['target_confirmed_outcome_coverage_90_percent'], 'NOT_CLAIMED')
            events = b.read_csv(target/b.OUT/'funding_events.csv')
            self.assertTrue(all(b.valid_window(r['event_date']) for r in events))
            self.assertEqual(len(b.read_csv(target/b.OUT/'known_unknown.csv')), 240)


if __name__ == '__main__':
    unittest.main()
