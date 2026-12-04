import unittest
from src.funding.build_evidence_expansion_y import enrich

class DisclosureEnrichmentTests(unittest.TestCase):
    def labels(self):
        return [dict(company_id="spv_only",name_at_decision="X",disclosure_in_window="UNKNOWN",transaction_in_window_confirmed="UNKNOWN",funding_evidence_status="INDIRECT_LEAD_SPV_ONLY"),dict(company_id="old_yes",name_at_decision="Y",disclosure_in_window="YES",transaction_in_window_confirmed="YES",funding_evidence_status="IN_WINDOW_PUBLIC_DISCLOSURE"),dict(company_id="unknown",name_at_decision="Z",disclosure_in_window="UNKNOWN",transaction_in_window_confirmed="UNKNOWN",funding_evidence_status="UNKNOWN_NO_PUBLIC_EVENT_RETURNED")]
    def event(self, **kwargs):
        e=dict(company_id="spv_only",event_id="issuer-post",event_date="2024-10-09",date_semantics="OFFICIAL_SOCIAL_POST_PUBLICATION_DATE",source_url="https://example.org/post",verification_receipts=["receipt"],review_status="APPROVED_DISCLOSURE_ONLY",identity_verified=True,evidence_class="PRIMARY_ROUND_LEVEL",occurrence_in_window="UNKNOWN",occurrence_date=None)
        e.update(kwargs);return e
    def test_new_issuer_evidence_can_resolve_spv_only_without_claiming_transaction(self):
        rows=enrich(self.labels(),[self.event()]);self.assertEqual(rows[0]["disclosure_in_window"],"YES");self.assertEqual(rows[0]["new_occurrence_in_window"],"UNKNOWN");self.assertEqual(rows[0]["baseline_transaction_in_window_confirmed"],"UNKNOWN");self.assertEqual(rows[1]["baseline_transaction_in_window_confirmed"],"YES");self.assertEqual(rows[2]["disclosure_in_window"],"UNKNOWN")
    def test_spv_evidence_cannot_be_promoted(self):
        with self.assertRaises(ValueError):enrich(self.labels(),[self.event(evidence_class="SPV_INDIRECT_LEAD")])
    def test_late_announcement_cannot_be_backshifted(self):
        with self.assertRaises(ValueError):enrich(self.labels(),[self.event(event_date="2026-05-12")])
    def test_wrong_identity_or_unreviewed_evidence_rejected(self):
        for kwargs in (dict(company_id="not_in_cohort"),dict(identity_verified=False),dict(review_status="PENDING")):
            with self.assertRaises(ValueError):enrich(self.labels(),[self.event(**kwargs)])
    def test_duplicate_event_cannot_inflate_counts(self):
        with self.assertRaises(ValueError):enrich(self.labels(),[self.event(),self.event()])
    def test_closing_claim_cannot_be_created_by_disclosure_builder(self):
        with self.assertRaises(ValueError):enrich(self.labels(),[self.event(occurrence_in_window="YES",occurrence_date="2024-10-09")])
