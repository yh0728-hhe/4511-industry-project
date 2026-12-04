import copy
import hashlib
import unittest
from closed_loop.ai_reference_validation import validate_reference

class ReferenceValidationTests(unittest.TestCase):
    def setUp(self):
        text = "aaaaaaaaaa: publisher says useful tool"
        self.sources = [dict(source_id="s1", text=text, content_sha256=hashlib.sha256(text.encode()).hexdigest(), publisher_claim_only=True)]
        self.payload = {"answers": [dict(question_id="q1", answerability="PARTIAL", answer="Publisher describes a tool.", support_quotes=[dict(source_id="s1", quote="aaaaaaaa")], attribution="PUBLISHER_CLAIM", limitations=["Publisher claim only."])]}
    def run_check(self):
        return validate_reference(self.payload, self.sources, ["q1"])
    def test_literal_spans_and_overlapping_occurrences(self):
        result=self.run_check()
        self.assertEqual(result["quote_spans"][0]["occurrences"], 3)
        self.assertFalse(result["semantic_truth_verified"])
        self.assertFalse(result["quality_gate_passed"])
    def test_no_attribution_upgrade(self):
        self.payload["answers"][0]["attribution"]="INDEPENDENT_CORROBORATION"
        with self.assertRaisesRegex(ValueError,"UPGRADE_FORBIDDEN"): self.run_check()
    def test_missing_quote_rejected(self):
        self.payload["answers"][0]["support_quotes"][0]["quote"]="not in source"
        with self.assertRaisesRegex(ValueError,"NOT_FOUND"): self.run_check()
    def test_changed_source_rejected(self):
        self.sources[0]["text"] += "changed"
        with self.assertRaisesRegex(ValueError,"HASH_MISMATCH"): self.run_check()
    def test_unanswerable_is_valid_without_inventing_support(self):
        a=self.payload["answers"][0]
        a.update(answerability="UNANSWERABLE",answer="",support_quotes=[],attribution="NONE")
        self.assertEqual(self.run_check()["quote_spans"],[])
    def test_output_detached(self):
        result=self.run_check()
        result["payload"]["answers"][0]["limitations"].append("new")
        self.assertEqual(len(self.payload["answers"][0]["limitations"]),1)
    def test_wrong_question_rejected(self):
        self.payload["answers"][0]["question_id"]="q2"
        with self.assertRaisesRegex(ValueError,"ORDER_MISMATCH"): self.run_check()
    def test_hash_trailing_newline_rejected(self):
        self.sources[0]["content_sha256"] += "\n"
        with self.assertRaisesRegex(ValueError,"HASH_FORMAT"): self.run_check()

if __name__ == "__main__": unittest.main()
