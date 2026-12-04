import unittest
from src.funding.build_source_grace_y import build
class SourceGraceTests(unittest.TestCase):
    def fixture(self):
        b=[dict(company_id="a",name_at_decision="A",transaction_in_window_confirmed="UNKNOWN",transaction_first_sale_dates="",transaction_sources="",disclosure_sources="")]
        x=[dict(company_id="a",disclosure_in_window="UNKNOWN",new_disclosure_sources="")]
        e=dict(company_id="a",event_id="e",event_date="2026-07-04",identity_review="MATCHED_CACHED_DOMAIN",date_boundary_risk="NO",evidence_class="PRIMARY_ROUND_LEVEL",evidence_tier="CRUNCHBASE_EVENT",date_semantics="PROVIDER_ANNOUNCED_ON",source_url="https://example.com/e")
        return b,x,e
    def test_late_disclosure_needs_no_closing_proof(self):
        b,x,e=self.fixture();rows,ledger=build(b,x,[e,e]);self.assertEqual(rows[0]["funding_y"],"YES");self.assertEqual(rows[0]["sec_first_sale_y"],"UNKNOWN");self.assertEqual(len(ledger),1);self.assertEqual(ledger[0]["occurrence_date"],"")
    def test_july_fifth_and_spv_remain_unknown(self):
        for changes in [dict(event_date="2026-07-05"),dict(evidence_class="SPV_INDIRECT"),dict(date_boundary_risk="YES"),dict(evidence_tier="SEC_FORM_D")]:
            b,x,e=self.fixture();e.update(changes);self.assertEqual(build(b,x,[e])[0][0]["funding_y"],"UNKNOWN")
    def test_sec_only_and_previous_disclosures_retained(self):
        b,x,e=self.fixture();b[0]["transaction_in_window_confirmed"]="YES";rows,_=build(b,x,[]);self.assertEqual(rows[0]["funding_y"],"YES");self.assertEqual(rows[0]["non_sec_disclosure_y"],"UNKNOWN")
        b[0]["transaction_in_window_confirmed"]="UNKNOWN";x[0]["disclosure_in_window"]="YES";self.assertEqual(build(b,x,[])[0][0]["funding_y"],"YES")
    def test_unknown_identity_rejected(self):
        b,x,e=self.fixture();e["company_id"]="other"
        with self.assertRaises(ValueError):build(b,x,[e])

    def test_reviewed_registry_event_without_amount_or_closing_is_eligible(self):
        b,x,_=self.fixture();e=dict(company_id="a",event_id="reviewed",event_date="2026-05-11",review_status="APPROVED_SOURCE_GRACE_DISCLOSURE",identity_verified=True,evidence_class="PRIMARY_ROUND_LEVEL",verification_receipts=["receipt.json"],date_semantics="PROVIDER_REPORTED_FINANCING_ROUND_DATE",source_url="https://example.com/round",amount_usd=None,occurrence_date=None)
        rows,ledger=build(b,x,[],[e]);self.assertEqual(rows[0]["funding_y"],"YES");self.assertEqual(ledger[0]["occurrence_date"],"")
        for changes in [dict(identity_verified=False),dict(date_semantics="TRANSACTION_FIRST_SALE_DATE"),dict(event_date="2026-07-05"),dict(review_status="HELD")]:
            bad=dict(e,**changes)
            with self.assertRaises(ValueError):build(b,x,[],[bad])

    def test_date_shape_is_not_inferred_year_precision(self):
        from src.funding.build_source_grace_y import non_sec_date_within_window as within
        self.assertTrue(within("2026-01-01"))
        self.assertTrue(within("2026-04-01"))
        self.assertTrue(within("2026-04","month"))
        self.assertFalse(within("2026-07","month"))
        self.assertFalse(within("2024-04","month"))
        self.assertFalse(within("2026-01-01","year"))
        self.assertFalse(within("2026"))
        self.assertFalse(within("2026-99-01"))
    def test_restored_provider_date_is_not_a_late_grace_event(self):
        b,x,_=self.fixture();e=dict(company_id="a",event_id="restored",event_date="2026-01-01",review_status="APPROVED_SOURCE_GRACE_DISCLOSURE",identity_verified=True,evidence_class="PRIMARY_ROUND_LEVEL",verification_receipts=["review.json"],date_semantics="PROVIDER_ANNOUNCED_ON",source_url="https://example.com/round",date_acceptance_basis="PROVIDER_DATE_AS_REPORTED")
        r=build(b,x,[],[e])[0][0]
        self.assertEqual(r["funding_y"],"YES")
        self.assertEqual(r["new_disclosure_company_from_grace"],"NO")
        self.assertEqual(r["late_disclosure_dates"],"")
        self.assertEqual(r["additional_non_sec_dates"],"2026-01-01")
        self.assertEqual(r["independent_date_confirmation_for_restored_events"],"NOT_ESTABLISHED")

    def test_dated_issuer_disclosure_not_blocked_by_amount_reconciliation(self):
        b,x,_=self.fixture();b[0]["funding_evidence_status"]="CONFLICT_REVIEW_REQUIRED"
        e=dict(company_id="a",event_id="issuer-announcement",event_date="2025-04-14",review_status="APPROVED_SOURCE_GRACE_DISCLOSURE",identity_verified=True,evidence_class="PRIMARY_ROUND_LEVEL",verification_receipts=["issuer-release-body.json"],date_semantics="SOURCE_PUBLICATION_DATE",source_url="https://example.com/issuer-release",amount_usd=2600000,occurrence_date=None,review_note="Potential overlap with older tranches retained separately")
        r=build(b,x,[],[e])[0][0]
        self.assertEqual(r["funding_y"],"YES")
        self.assertEqual(r["sec_first_sale_y"],"UNKNOWN")
        self.assertEqual(r["negative_label_approved"],"NO")

    def test_displayed_date_with_unstated_meaning_is_registered_and_window_checked(self):
        b,x,_=self.fixture()
        e=dict(company_id="a",event_id="displayed",event_date="2025-08-24",review_status="APPROVED_SOURCE_GRACE_DISCLOSURE",identity_verified=True,evidence_class="PRIMARY_ROUND_LEVEL",verification_receipts=["r"],date_semantics="SOURCE_DISPLAYED_DATE_MEANING_UNSTATED",source_url="https://example.test/x",occurrence_date=None)
        rows,ledger=build(b,x,[],[e]);self.assertEqual(rows[0]["funding_y"],"YES");self.assertEqual(ledger[0]["date_semantics"],"SOURCE_DISPLAYED_DATE_MEANING_UNSTATED")
        for bad in [dict(e,event_date="2026-07-05"),dict(e,event_date="2024-04-04")]:
            with self.assertRaises(ValueError):build(b,x,[],[bad])
