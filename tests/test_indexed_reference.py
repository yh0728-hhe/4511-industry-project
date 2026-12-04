import copy,unittest
from unittest.mock import patch
import test_complete_report_review as fixtures
from closed_loop.indexed_reference import quote_catalog,checked_catalog,indexed_draft_prompt,normalize_indexed_reference,IndexedDraftReference
from closed_loop.dated_reference_context import dated_audit_prompt
from closed_loop.complete_report_review import complete_review_input
from closed_loop.openai_backend import schema_for
from closed_loop.contracts import digest
from closed_loop.quality_dispatch_gate import canonical_sha

class IndexedReferenceTests(unittest.TestCase):
 def fixture(self):
  p,i,q,b,prepared,response=fixtures.CompleteReviewTests().fixture()
  context=i['source_context'];catalog=quote_catalog(context)
  raw=dict(catalog_sha256=catalog['catalog_sha256'],answers=[dict(question_id=a['question_id'],answerability=a['answerability'],answer=a['answer'],quote_unit_ids=[catalog['units'][0]['unit_id']] if a['answerability']!='UNANSWERABLE' else [],attribution=a['attribution'],limitations=a['limitations']) for a in b['draft']['answers']])
  return p,i,q,b,context,catalog,raw
 def normalize(self,raw,c,q,k):return normalize_indexed_reference(raw,context=c,questions=q,catalog=k)
 def test_exact_source_extraction_is_offline_and_not_semantic_acceptance(self):
  p,i,q,b,c,k,raw=self.fixture()
  with patch('subprocess.Popen',side_effect=AssertionError('No process')),patch('socket.socket.connect',side_effect=AssertionError('No network')):r=self.normalize(raw,c,q,k)
  quote=r['payload']['answers'][0]['support_quotes'][0]
  self.assertEqual(quote['quote'],c['packet']['sources'][0]['text']);self.assertFalse(r['source_text_modified']);self.assertFalse(r['semantic_truth_verified']);self.assertFalse(r['quality_gate_passed']);self.assertIsInstance(schema_for(IndexedDraftReference),dict)
 def test_windows_reconstruct_whole_unicode_source_without_dropping_tail(self):
  p,i,q,b,c,k,raw=self.fixture();c=copy.deepcopy(c);text='汉字。A sentence. '*81;c['packet']['sources'][0].update(text=text,content_sha256=digest(text));c['packet_sha256']=canonical_sha(c['packet'])
  k=quote_catalog(c,window_chars=37)
  self.assertEqual(''.join(u['text'] for u in k['units']),text)
  for u in k['units']:self.assertEqual(text[u['start']:u['end']],u['text']);self.assertTrue(8<=len(u['text'])<=37)
 def test_unknown_duplicate_or_wrong_catalog_ids_are_rejected(self):
  p,i,q,b,c,k,original=self.fixture()
  for change in (lambda r:r.update(catalog_sha256='wrong'),lambda r:r['answers'][0].update(quote_unit_ids=['unknown']),lambda r:r['answers'][0].update(quote_unit_ids=['u1','u1']),lambda r:r['answers'].reverse()):
   raw=copy.deepcopy(original);change(raw)
   with self.assertRaises(ValueError):self.normalize(raw,c,q,k)
 def test_catalog_offsets_and_rehashed_tampering_cannot_change_extraction(self):
  p,i,q,b,c,k,raw=self.fixture();k['units'][0]['text']='Invented replacement';k['units'][0]['text_sha256']=digest(k['units'][0]['text']);k['catalog_sha256']=canonical_sha({a:v for a,v in k.items() if a!='catalog_sha256'});raw['catalog_sha256']=k['catalog_sha256']
  with self.assertRaisesRegex(ValueError,'CATALOG_CHANGED'):self.normalize(raw,c,q,k)
 def test_old_free_text_quote_is_not_repaired_or_accepted(self):
  p,i,q,b,c,k,raw=self.fixture();legacy=copy.deepcopy(b['draft']);legacy['answers'][0]['support_quotes'][0]['quote']='Altered quotation'
  with self.assertRaisesRegex(ValueError,'INDEXED_REFERENCE_BINDING'):self.normalize(legacy,c,q,k)
 def test_new_reference_format_requires_real_new_prompt_and_raw_binding(self):
  p,i,q,b,c,k,raw=self.fixture();result=self.normalize(raw,c,q,k);b.update(reference_transport='INDEXED_QUOTE_UNITS_V1',indexed_draft=raw,quote_catalog=k,draft=result['payload'],draft_prompt_sha256=digest(indexed_draft_prompt(c,q,k)),audit_prompt_sha256=digest(dated_audit_prompt(c,q,result['payload'])))
  value=complete_review_input(p,input_packet=i,questions=q,reference_bundle=b);self.assertFalse(value['quality_gate_passed'])
  b['draft']['answers'][0]['answer']='Changed after extraction.'
  with self.assertRaisesRegex(ValueError,'INDEXED_DRAFT_CHANGED'):complete_review_input(p,input_packet=i,questions=q,reference_bundle=b)
 def test_window_limits_are_strict(self):
  p,i,q,b,c,k,raw=self.fixture()
  for v in (True,15,1001,600.0):
   with self.assertRaises(ValueError):quote_catalog(c,v)
 def test_publisher_truth_flag_cannot_be_upgraded(self):
  p,i,q,b,c,k,raw=self.fixture();raw['answers'][0]['attribution']='INDEPENDENT_CORROBORATION'
  with self.assertRaises(ValueError):self.normalize(raw,c,q,k)

if __name__=='__main__':unittest.main()
