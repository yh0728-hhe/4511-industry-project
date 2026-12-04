import copy,json,unittest
from dataclasses import replace
from closed_loop.typed_claim_inventory import build_typed_review_packet,summarize_typed_review
from closed_loop.compact_typed_review import CompactReview,normalize_compact_review,compact_existing_review,compact_review_input
from closed_loop.openai_backend import schema_for
from closed_loop.fixtures import request,source,stamp
from closed_loop.guards import TemporalGateway

class CompactReviewTests(unittest.TestCase):
 def fixture(self,text='A documented fact. Ask next.'):
  req=request();candidate,record=source('source','team','A documented synthetic source fact.')
  fact,error=TemporalGateway(req,[record]).admit(candidate);self.assertIsNone(error)
  packet=build_typed_review_packet(dict(decision='MORE_DILIGENCE',rationale=text,admitted_fact_ids=[fact.fact_id],essential_gaps=[],thesis=None),'synthetic-run')
  field=packet['fields'][0]
  raw=dict(packet_sha256=packet['packet_sha256'],fields=[dict(field_id=field['field_id'],spans=[dict(end_anchor='fact.',final=False,kind='F',sources=[1],verdict='S',reason='Synthetic supplied annotation.'),dict(end_anchor=None,final=True,kind='R',sources=[],verdict=None,reason='Recommendation, not evidence.')])])
  raw['input_sha256']=self.prepared(packet,fact)['input_sha256']
  return packet,raw,fact
 def prepared(self,packet,fact):return compact_review_input(packet,facts=[fact],company_id=fact.company_id,as_of=request().as_of)
 def test_schema_preflight_and_exact_expansion(self):
  self.assertIsInstance(schema_for(CompactReview),dict)
  packet,raw,fact=self.fixture();review=normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
  spans=review['fields'][0]['spans'];self.assertEqual(''.join(s['text'] for s in spans),packet['fields'][0]['text']);self.assertEqual(spans[1]['start'],len('A documented fact.'))
  result=summarize_typed_review(packet,review);self.assertEqual(result['asserted_factual_units'],1);self.assertEqual(result['kind_counts']['RECOMMENDATION'],1);self.assertFalse(result['quality_gate_passed']);self.assertFalse(result['atomicity_verified'])
 def test_ambiguous_or_missing_anchors_never_choose_first(self):
  for text,anchor in [('A fact. Another fact. Ask next.','fact.'),('A documented fact. Ask next.','missing')]:
   packet,raw,fact=self.fixture(text);raw['fields'][0]['spans'][0]['end_anchor']=anchor
   with self.assertRaisesRegex(ValueError,'ANCHOR_MISSING_OR_AMBIGUOUS'):normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
 def test_final_span_and_all_fields_are_mandatory(self):
  for change in [lambda r:r.update(fields=[]),lambda r:r['fields'][0]['spans'][-1].update(final=False),lambda r:r['fields'][0]['spans'][-1].update(end_anchor='next.'),lambda r:r['fields'][0]['spans'][0].update(final=1)]:
   packet,raw,fact=self.fixture();change(raw)
   with self.assertRaises(ValueError):normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
 def test_citation_indexes_are_strict_and_field_scoped(self):
  for value in ([True],[0],[2],[1,1]):
   packet,raw,fact=self.fixture();raw['fields'][0]['spans'][0]['sources']=value
   with self.assertRaises(ValueError):normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
  packet,raw,fact=self.fixture();raw['fields'][0]['spans'][0]['sources']=[2]
  with self.assertRaises(ValueError):normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
 def test_nonfacts_and_unsupported_or_unresolved_remain_distinct(self):
  packet,raw,fact=self.fixture();raw['fields'][0]['spans'][0]['verdict']='U'
  result=summarize_typed_review(packet,normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test'));self.assertEqual(result['factual_support_rate'],0)
  raw['fields'][0]['spans'][1]['verdict']='S'
  with self.assertRaisesRegex(ValueError,'NONFACTUAL'):normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
 def test_hash_reason_and_report_mutations_rejected(self):
  for change in [lambda p,r:r.update(packet_sha256='bad'),lambda p,r:p['fields'][0].update(text='changed'),lambda p,r:r['fields'][0]['spans'][0].update(reason='x'*201)]:
   packet,raw,fact=self.fixture();change(packet,raw)
   with self.assertRaises(ValueError):normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test')
 def test_unicode_roundtrip_and_compact_output_size(self):
  text='A documented '+('long invented phrase '*35)+'fact. Ask next.'
  packet,raw,fact=self.fixture(text);review=normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test');encoded=compact_existing_review(packet,review,input_packet=self.prepared(packet,fact))
  self.assertEqual(normalize_compact_review(packet,encoded,input_packet=self.prepared(packet,fact),reviewer_id='test'),review)
  self.assertLess(len(json.dumps(encoded)),len(json.dumps(review)))
  packet,raw,fact=self.fixture('证据完整。请继续核对。');raw['fields'][0]['spans'][0]['end_anchor']='完整。';review=normalize_compact_review(packet,raw,input_packet=self.prepared(packet,fact),reviewer_id='test');self.assertEqual(review['fields'][0]['spans'][0]['end'],5)
 def test_real_input_boundary_preserves_dates_and_rejects_unavailable_source(self):
  packet,raw,fact=self.fixture();value=compact_review_input(packet,facts=[fact],company_id=fact.company_id,as_of=request().as_of)
  self.assertEqual(value['source_context']['packet']['source_provenance'][0]['available_by'],fact.availability_upper_bound.isoformat());self.assertEqual(value['fields'][0]['allowed_sources'],[1]);self.assertFalse(value['quality_gate_passed'])
  with self.assertRaises(ValueError):compact_review_input(packet,facts=[replace(fact,availability_upper_bound=stamp('2025-01-01T00:00:00Z'))],company_id=fact.company_id,as_of=request().as_of)
 def test_same_fact_set_in_different_order_cannot_reinterpret_indexes(self):
  packet,raw,fact=self.fixture();req=request();candidate,record=source('second-source','team','Second synthetic source.')
  second,error=TemporalGateway(req,[record]).admit(candidate);self.assertIsNone(error)
  first_input=compact_review_input(packet,facts=[fact,second],company_id=fact.company_id,as_of=req.as_of)
  raw['input_sha256']=first_input['input_sha256']
  normalize_compact_review(packet,raw,input_packet=first_input,reviewer_id='test')
  reversed_input=compact_review_input(packet,facts=[second,fact],company_id=fact.company_id,as_of=req.as_of)
  with self.assertRaisesRegex(ValueError,'REVIEW_BINDING'):normalize_compact_review(packet,raw,input_packet=reversed_input,reviewer_id='test')
 def test_changed_context_date_or_input_content_rejected(self):
  packet,raw,fact=self.fixture();prepared=self.prepared(packet,fact)
  prepared['source_context']['packet']['source_provenance'][0]['available_by']='2020-01-01T00:00:00+00:00'
  with self.assertRaisesRegex(ValueError,'INPUT_CHANGED'):normalize_compact_review(packet,raw,input_packet=prepared,reviewer_id='test')
 def test_repeated_identical_assertion_boundaries_are_explicitly_unrepresentable(self):
  packet,raw,fact=self.fixture('fact. fact.')
  field=packet['fields'][0];review=dict(packet_sha256=packet['packet_sha256'],reviewer_id='test',fields=[dict(field_id=field['field_id'],text_sha256=field['text_sha256'],spans=[dict(start=0,end=5,text='fact.',kind='FACTUAL_ASSERTION',cited_fact_ids=[fact.fact_id],verdict='SUPPORTED',rationale='Supplied synthetic annotation.'),dict(start=5,end=11,text=' fact.',kind='FACTUAL_ASSERTION',cited_fact_ids=[fact.fact_id],verdict='SUPPORTED',rationale='Supplied synthetic annotation.')])])
  summarize_typed_review(packet,review)
  with self.assertRaisesRegex(ValueError,'BOUNDARY_NOT_REPRESENTABLE'):compact_existing_review(packet,review,input_packet=self.prepared(packet,fact))
 def test_current_instruction_binding_is_required(self):
  from closed_loop.quality_dispatch_gate import canonical_sha
  packet,raw,fact=self.fixture();prepared=self.prepared(packet,fact);prepared['instructions_sha256']='old-candidate'
  prepared['input_sha256']=canonical_sha({k:v for k,v in prepared.items() if k!='input_sha256'})
  raw['input_sha256']=prepared['input_sha256']
  with self.assertRaisesRegex(ValueError,'INPUT_BINDING'):normalize_compact_review(packet,raw,input_packet=prepared,reviewer_id='test')
if __name__=='__main__':unittest.main()
