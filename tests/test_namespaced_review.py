import copy,unittest
import test_complete_report_review as fixtures
from closed_loop.namespaced_review import NamespacedReportClassification,NAMESPACED_INSTRUCTION,namespaced_input,namespaced_prompt,normalize_namespaced_classification
from closed_loop.complete_report_review import normalize_complete_classification
from closed_loop.openai_backend import schema_for

class NamespacedReviewTests(unittest.TestCase):
 def fixture(self):
  p,i,q,b,prepared,old=fixtures.CompleteReviewTests().fixture();view=namespaced_input(p,prepared)
  raw=dict(complete_report_input_sha256=old['report_input_sha256'],review=dict(report_packet_sha256=old['review']['packet_sha256'],classification_input_sha256=old['review']['input_sha256'],fields=old['review']['fields']),coverage=old['coverage'])
  raw=copy.deepcopy(raw)
  for field in raw['review']['fields']:
   for span in field['spans']:
    if span['kind']!='F':span.pop('verdict')
  return p,prepared,old,view,raw
 def normalize(self,p,prepared,view,raw):return normalize_namespaced_classification(p,raw,prepared_input=prepared,presentation=view,reviewer_id='synthetic-classifier')
 def test_only_names_change_and_existing_guards_remain(self):
  p,prepared,old,view,raw=self.fixture();a=self.normalize(p,prepared,view,raw);b=normalize_complete_classification(p,old,prepared_input=prepared,reviewer_id='synthetic-classifier');self.assertEqual(a,b);self.assertFalse(a['quality_gate_passed']);self.assertIsInstance(schema_for(NamespacedReportClassification),dict)
 def test_source_hash_cannot_be_used_as_report_hash(self):
  p,prepared,old,view,raw=self.fixture();raw['review']['report_packet_sha256']=prepared['source_context_sha256']
  with self.assertRaisesRegex(ValueError,'REPORT_PACKET_BINDING'):self.normalize(p,prepared,view,raw)
 def test_legacy_failed_response_is_not_accepted_or_repaired(self):
  p,prepared,old,view,raw=self.fixture();old['review']['packet_sha256']=prepared['source_context_sha256']
  with self.assertRaisesRegex(ValueError,'RESPONSE_SCHEMA'):self.normalize(p,prepared,view,old)
 def test_no_ambiguous_generic_packet_hash_key_in_presentation(self):
  p,prepared,old,view,raw=self.fixture()
  def walk(value):
   if isinstance(value,dict):
    self.assertNotIn('packet_sha256',value)
    for v in value.values():walk(v)
   elif isinstance(value,list):
    for v in value:walk(v)
  walk(view);self.assertIn('response_bindings',namespaced_prompt(p,prepared))
 def test_tampered_presentation_or_binding_rejected(self):
  for change in (lambda v,r:v['response_bindings'].update(report_packet_sha256='wrong'),lambda v,r:r.update(complete_report_input_sha256='wrong'),lambda v,r:r['review'].update(classification_input_sha256='wrong')):
   p,prepared,old,view,raw=self.fixture();change(view,raw)
   with self.assertRaises(ValueError):self.normalize(p,prepared,view,raw)
 def test_prompt_requires_one_outer_schema_not_two_conflicting_outputs(self):
  self.assertNotIn('Return only the NamespacedReview schema',NAMESPACED_INSTRUCTION)
  self.assertIn('nested review object',NAMESPACED_INSTRUCTION)
  self.assertIn('return NamespacedReportClassification with both review and all five coverage entries',NAMESPACED_INSTRUCTION)
 def test_all_question_coverage_still_required(self):
  p,prepared,old,view,raw=self.fixture();raw['coverage'].pop()
  with self.assertRaises(ValueError):self.normalize(p,prepared,view,raw)

if __name__=='__main__':unittest.main()
