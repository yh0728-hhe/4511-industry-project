import copy,unittest
from closed_loop.compact_typed_review import normalize_compact_review
from closed_loop.compact_review_audit import compact_audit_input,normalize_compact_audit,CompactAudit
from closed_loop.typed_review_audit import summarize_typed_audit
from closed_loop.openai_backend import schema_for
import test_compact_typed_review as fixtures

class CompactAuditTests(unittest.TestCase):
 def fixture(self):
  helper=fixtures.CompactReviewTests();packet,raw,fact=helper.fixture();inp=helper.prepared(packet,fact);review=normalize_compact_review(packet,raw,input_packet=inp,reviewer_id='classifier')
  prepared=compact_audit_input(packet,review,input_packet=inp)
  response=dict(audit_input_sha256=prepared['audit_input_sha256'],units=[dict(unit_index=i+1,judgment='A',reason='Synthetic supplied judgment.') for i in range(len(prepared['units']))])
  return packet,review,inp,response
 def test_complete_audit_normalizes_without_certifying_truth(self):
  self.assertIsInstance(schema_for(CompactAudit),dict)
  packet,review,inp,raw=self.fixture();audit=normalize_compact_audit(packet,review,raw,input_packet=inp,auditor_id='auditor');result=summarize_typed_audit(packet,review,audit)
  self.assertTrue(result['all_spans_audited']);self.assertFalse(result['quality_gate_passed']);self.assertFalse(result['source_truth_verified']);self.assertFalse(result['atomicity_verified'])
 def test_missing_duplicate_out_of_order_and_boolean_indexes_rejected(self):
  for change in [lambda r:r['units'].pop(),lambda r:r['units'][1].update(unit_index=1),lambda r:r['units'].reverse(),lambda r:r['units'][0].update(unit_index=True)]:
   p,r,i,a=self.fixture();change(a)
   with self.assertRaises(ValueError):normalize_compact_audit(p,r,a,input_packet=i,auditor_id='auditor')
 def test_disagreement_blocks_conditional_score(self):
  p,r,i,a=self.fixture();a['units'][0]['judgment']='D';audit=normalize_compact_audit(p,r,a,input_packet=i,auditor_id='auditor');result=summarize_typed_audit(p,r,audit)
  self.assertIsNone(result['conditional_factual_support_rate']);self.assertEqual(result['disputed_or_unresolved_spans'],1)
 def test_same_auditor_id_and_changed_review_or_context_rejected(self):
  p,r,i,a=self.fixture()
  with self.assertRaises(ValueError):normalize_compact_audit(p,r,a,input_packet=i,auditor_id='classifier')
  r['fields'][0]['spans'][0]['rationale']='Changed classifier rationale.'
  with self.assertRaisesRegex(ValueError,'AUDIT_BINDING'):normalize_compact_audit(p,r,a,input_packet=i,auditor_id='auditor')
 def test_unknown_judgment_and_overlong_reason_rejected(self):
  for values in [dict(judgment='SUPPORTED'),dict(reason='x'*201)]:
   p,r,i,a=self.fixture();a['units'][0].update(values)
   with self.assertRaises(ValueError):normalize_compact_audit(p,r,a,input_packet=i,auditor_id='auditor')
if __name__=='__main__':unittest.main()
