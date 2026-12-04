import unittest
from closed_loop.saved_report_audit import report_bundles
class SavedAuditTests(unittest.TestCase):
    def proposal(self):return dict(decision="MORE_DILIGENCE",rationale="Original rationale.</rationale>\n",essential_gaps=["First gap.","Second gap?"],thesis=None,admitted_fact_ids=["f1"])
    def test_all_saved_fields_retained_including_defect(self):
        p=self.proposal();rows=report_bundles(p)
        self.assertEqual([p for r in rows for p in r["field_paths"]],["rationale","essential_gaps/0","essential_gaps/1"])
        self.assertIn("</rationale>\n",rows[0]["response"])
        self.assertEqual(p["rationale"],"Original rationale.</rationale>\n")
    def test_full_thesis_is_not_silently_omitted(self):
        p=self.proposal();p["thesis"]=dict(summary="Summary.",cited_fact_ids=["f1"],pro_case=["Pro."],con_case=["Con."],uncertainty_notes=["Unknown."],decision_changing_questions=["Question?"],next_checks=["Check."])
        paths=[p for r in report_bundles(p) for p in r["field_paths"]]
        self.assertEqual(len(paths),9)
        self.assertIn("thesis.next_checks/0",paths)
    def test_extra_field_rejected(self):
        p=self.proposal();p["hidden_claim"]="Would be omitted."
        with self.assertRaisesRegex(ValueError,"SHAPE"):report_bundles(p)
    def test_oversized_text_not_truncated(self):
        p=self.proposal();p["rationale"]="x"*17000
        with self.assertRaisesRegex(ValueError,"BOUND"):report_bundles(p)
if __name__=="__main__":unittest.main()
