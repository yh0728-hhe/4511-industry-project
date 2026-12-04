"""Regression checks for sampling skew and the agent evidence boundary."""
import copy
import json
import os
import sys
import unittest

SRC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SRC)
from agent_pipeline_interface import (BaseICAgent, InvalidEvidenceError,
                                     DialecticBaselineAgent, run_pipeline_comparison)
from evidence_packet_schema import validate_packet, validate_evidence_item
from select_pilot_20 import (SOURCE_CSV, load_cohort, compute_strata,
                            allocate_quota, select_companies, run_selection)


class ProbeAgent(BaseICAgent):
    pipeline_name = 'test_probe_only'
    def _decide_from_collected_packet(self, packet):
        return 'entered_test_stub'


def packet():
    path = os.path.join(SRC, '..', '..', 'data', 'metadata', 'pilot_20', 'pilot_20_manifest.json')
    with open(path, encoding='utf-8') as f:
        p = json.load(f)['packets'][0]
    p['packet_status'] = 'COLLECTED'
    p['evidence_items'] = [dict(source_type='NEWS_ARTICLE',
        source_url='https://example.invalid/dated-test-fixture', publication_date='2024-04-03',
        capture_date='2024-04-04', availability_date='2024-04-03',
        content_summary='Synthetic unit-test fixture, never a company fact.', notes='test only')]
    return p


class SelectionGuards(unittest.TestCase):
    def test_selection_is_independent_of_source_row_order(self):
        rows = load_cohort(SOURCE_CSV)
        def select(rs):
            mapping, counts, explicit = compute_strata(rs)
            return select_companies(rs, mapping, allocate_quota(counts), explicit)
        self.assertEqual(select(rows), select(list(reversed(rows))))

    def test_sample_is_not_confined_to_alphabetical_prefix(self):
        rows = run_selection()['selected']
        self.assertTrue(any(not row['company_name'].upper().startswith(('A', 'B')) for row in rows))
        self.assertGreater(len({row['company_name'][0].upper() for row in rows}), 2)

    def test_stratum_quotas_are_preserved(self):
        result = run_selection()
        from collections import Counter
        self.assertEqual(dict(Counter(row['stratum'] for row in result['selected'])), result['quota'])


class AgentEvidenceGuards(unittest.TestCase):
    def test_valid_collected_packet_reaches_only_test_stub(self):
        self.assertEqual(ProbeAgent().decide(packet()), 'entered_test_stub')

    def test_collected_flag_alone_is_not_enough(self):
        p = packet(); p['evidence_items'] = []
        with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)

    def test_each_future_date_blocks_agent_entry(self):
        for field in ('publication_date', 'capture_date', 'availability_date'):
            with self.subTest(field=field):
                p = packet(); p['evidence_items'][0][field] = '2024-04-05'
                with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)

    def test_unknown_availability_cannot_be_collected(self):
        p = packet(); p['evidence_items'][0]['availability_date'] = None
        with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)

    def test_no_dated_basis_cannot_be_collected(self):
        p = packet(); p['evidence_items'][0]['publication_date'] = None
        p['evidence_items'][0]['capture_date'] = None
        with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)

    def test_missing_provenance_and_source_url_block(self):
        p = packet(); p['provenance'] = {}
        with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)

    def test_malformed_source_urls_do_not_reach_decision_logic(self):
        for url in ('https:// ', 'https://user@', 'https://example.com:invalid',
                    'https://example.com:70000', 'https://example.com\n/path',
                    'https:///path', 'https://example.com/\x7f'):
            with self.subTest(url=url):
                p = packet(); p['evidence_items'][0]['source_url'] = url
                with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)
        p = packet(); p['evidence_items'][0]['source_url'] = ''
        with self.assertRaises(InvalidEvidenceError): ProbeAgent().decide(p)

    def test_malformed_evidence_returns_errors_not_crash(self):
        self.assertTrue(validate_evidence_item(None))
        self.assertTrue(validate_packet([]))
        p = packet(); p['evidence_items'] = ['not an object']
        self.assertTrue(validate_packet(p, allowed_statuses=['COLLECTED']))

    def test_batch_records_invalid_input_without_fabricating_decision(self):
        p = packet(); p['evidence_items'] = []
        result = run_pipeline_comparison([p], [ProbeAgent()])[0]
        self.assertEqual(result.status, 'NOT_RUN: invalid evidence')
        self.assertIsNone(result.decision)


if __name__ == '__main__': unittest.main()
