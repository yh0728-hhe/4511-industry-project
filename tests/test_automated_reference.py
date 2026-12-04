import unittest
from closed_loop.automated_reference import validate_audit,draft_prompt,audit_prompt,reference_config
class AuditTests(unittest.TestCase):
    def test_reference_config_complete_before_reservation(self):
        from closed_loop.discovery_workflow import _parse_config
        protocol={"historical_cutoff":"2024-04-04T23:59:59+00:00","model_binding":{"requested_alias":"claude-sonnet-5"}}
        req,_=_parse_config(reference_config("hatchet-2","Hatchet","hatchet.run",protocol))
        self.assertEqual(req.max_model_calls,2)
    def test_disagreement_preserved_not_repaired(self):
        result=validate_audit({"items":[dict(question_id="q1",verdict="REJECT",reason="Unsupported inference.")]},["q1"])
        self.assertFalse(result["all_accepted"])
        self.assertFalse(result["quality_gate_passed"])
    def test_accept_is_not_truth(self):
        result=validate_audit({"items":[dict(question_id="q1",verdict="ACCEPT",reason="Attributed to publisher.")]},["q1"])
        self.assertTrue(result["all_accepted"])
        self.assertFalse(result["human_truth_verified"])
    def test_wrong_question_rejected(self):
        with self.assertRaisesRegex(ValueError,"ORDER"):
            validate_audit({"items":[dict(question_id="q2",verdict="ACCEPT",reason="Reason")]},["q1"])
    def test_unsupported_verdict_rejected(self):
        with self.assertRaisesRegex(ValueError,"VERDICT"):
            validate_audit({"items":[dict(question_id="q1",verdict="PASS",reason="Reason")]},["q1"])
    def test_prompts_receive_only_explicit_inputs(self):
        self.assertNotIn("report_output",draft_prompt([],[]))
        self.assertIn("draft_reference",audit_prompt([],[],{}))
if __name__ == "__main__": unittest.main()
