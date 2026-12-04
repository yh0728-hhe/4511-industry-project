import unittest
from src.funding.build_late_disclosure_followup import build, late_event_row

class LateDisclosureTests(unittest.TestCase):
    def event(self, **kwargs):
        e=dict(company_id="x",event_id="e",event_date="2026-07-04",source_url="https://example.org",date_semantics="PROVIDER_ANNOUNCED_ON",identity_review="MATCHED_CACHED_DOMAIN",date_boundary_risk="NO",evidence_class="PRIMARY_ROUND_LEVEL")
        e.update(kwargs);return e
    def test_late_date_never_invented(self):
        r=late_event_row(self.event());self.assertEqual(r["late_candidate"],"YES");self.assertEqual(r["occurrence_date"],"");self.assertEqual(r["occurrence_in_window"],"UNKNOWN")
    def test_range(self):
        for day in ("2024-07-04","2026-04-04","2026-07-05"):
            self.assertEqual(late_event_row(self.event(event_date=day))["late_candidate"],"HELD")
    def test_existing_holds_and_spv(self):
        for kw in (dict(identity_review="HELD"),dict(date_boundary_risk="YES"),dict(evidence_class="SPV_INDIRECT_LEAD")):
            self.assertEqual(late_event_row(self.event(**kw))["late_candidate"],"HELD")
    def test_early_disclosure_retained_and_no_negative(self):
        baseline=[dict(company_id="x",name_at_decision="X",disclosure_in_window="YES",transaction_in_window_confirmed="UNKNOWN")]
        rows,_=build(baseline,[self.event()]);self.assertEqual(rows[0]["disclosure_in_window"],"YES");self.assertEqual(rows[0]["late_occurrence_confirmed"],"UNKNOWN")
