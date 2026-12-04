import json,unittest
from dataclasses import replace
from closed_loop.fixtures import request,source,stamp
from closed_loop.guards import TemporalGateway
from closed_loop.dated_reference_context import build_dated_reference_context,dated_draft_prompt,dated_audit_prompt,DATE_SEMANTICS
class DatedReferenceTests(unittest.TestCase):
 def fact(self):
  req=request();candidate,record=source('reference-source','team','A founder biography reported on the archived page.')
  fact,error=TemporalGateway(req,[record]).admit(candidate);self.assertIsNone(error);return fact
 def context(self,facts=None):return build_dated_reference_context(facts or [self.fact()],company_id='SYNTHETIC_COMPANY',as_of=request().as_of)
 def test_date_is_bound_separately_from_unchanged_quoteable_text(self):
  fact=self.fact();ctx=self.context([fact]);packet=ctx['packet'];self.assertEqual(packet['sources'][0]['text'],fact.text)
  self.assertEqual(set(packet['sources'][0]),{'source_id','text','content_sha256','publisher_claim_only'})
  meta=packet['source_provenance'][0];self.assertEqual(meta['available_by'],fact.availability_upper_bound.isoformat());self.assertEqual(meta['date_semantics'],DATE_SEMANTICS);self.assertIsNone(meta['event_date']);self.assertEqual(meta['claim_truth'],'UNKNOWN')
  for prompt in (dated_draft_prompt(ctx,[]),dated_audit_prompt(ctx,[],{'answers':[]})):
   self.assertIn(ctx['packet_sha256'],prompt);self.assertIn(fact.availability_upper_bound.isoformat(),prompt)
 def test_future_wrong_subject_corrupt_content_and_duplicate_rejected(self):
  fact=self.fact()
  for bad in [replace(fact,availability_upper_bound=stamp('2025-01-01T00:00:00Z')),replace(fact,company_id='OTHER'),replace(fact,text='Changed text'),replace(fact,fact_id='0'*64)]:
   with self.assertRaises(ValueError):self.context([bad])
  with self.assertRaises(ValueError):self.context([fact,fact])
 def test_changed_date_cannot_reuse_old_packet_binding(self):
  ctx=self.context();ctx['packet']['source_provenance'][0]['available_by']='2020-01-01T00:00:00+00:00'
  with self.assertRaisesRegex(ValueError,'PACKET_CHANGED'):dated_draft_prompt(ctx,[])
if __name__=='__main__':unittest.main()
