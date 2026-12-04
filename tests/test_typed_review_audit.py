import copy,unittest
import test_typed_claim_inventory as fixtures
from closed_loop.typed_review_audit import build_audit_packet,summarize_typed_audit


class AuditTests(unittest.TestCase):
 def inputs(self):
  packet,review=fixtures.TypedInventoryTests().setup_packet()
  binding=build_audit_packet(packet,review)
  audit=dict(packet_sha256=binding['packet_sha256'],review_sha256=binding['review_sha256'],auditor_id='separate-synthetic-auditor',units=[dict(u,judgment='AGREE',rationale='Synthetic check only') for u in binding['units']])
  return packet,review,audit
 def test_all_agree_is_conditional_not_truth_or_quality(self):
  p,r,a=self.inputs();out=summarize_typed_audit(p,r,a)
  self.assertEqual(out['conditional_factual_support_rate'],1)
  self.assertTrue(out['all_spans_audited'])
  for key in ['source_truth_verified','quality_gate_passed','atomicity_verified','reviewer_independence_authenticated']:self.assertFalse(out[key])
 def test_disagreement_or_unknown_blocks_rate(self):
  for judgment in ['DISAGREE','UNRESOLVED']:
   p,r,a=self.inputs();a['units'][1]['judgment']=judgment
   out=summarize_typed_audit(p,r,a)
   self.assertIsNone(out['conditional_factual_support_rate']);self.assertEqual(out['disputed_or_unresolved_spans'],1)
 def test_missing_duplicate_or_reordered_span_rejected(self):
  for change in [lambda a:a['units'].pop(),lambda a:a['units'].reverse(),lambda a:a['units'].__setitem__(1,copy.deepcopy(a['units'][0]))]:
   p,r,a=self.inputs();change(a)
   with self.assertRaises(ValueError):summarize_typed_audit(p,r,a)
 def test_review_verdict_change_invalidates_audit(self):
  p,r,a=self.inputs();r['fields'][0]['spans'][0]['verdict']='UNRESOLVED'
  with self.assertRaises(ValueError):summarize_typed_audit(p,r,a)
 def test_same_auditor_or_empty_reason_rejected(self):
  for change in [lambda a:a.update(auditor_id='synthetic-tool'),lambda a:a['units'][0].update(rationale='')]:
   p,r,a=self.inputs();change(a)
   with self.assertRaises(ValueError):summarize_typed_audit(p,r,a)
