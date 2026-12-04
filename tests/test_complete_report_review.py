import copy,unittest
import test_compact_typed_review as fixtures
from closed_loop.complete_report_review import complete_review_input,normalize_complete_classification,complete_audit_input,summarize_complete_audit,CompleteReportClassification,CompleteReportAudit
from closed_loop.openai_backend import schema_for
from closed_loop.dated_reference_context import dated_draft_prompt,dated_audit_prompt
from closed_loop.ai_reference_validation import validate_reference
from closed_loop.contracts import digest

class CompleteReviewTests(unittest.TestCase):
 def fixture(self):
  helper=fixtures.CompactReviewTests();packet,raw,fact=helper.fixture();inp=helper.prepared(packet,fact)
  questions=[dict(question_id='q'+str(i),question='Frozen synthetic question '+str(i)) for i in range(1,6)]
  statuses=['ANSWERABLE','PARTIAL','UNANSWERABLE','ANSWERABLE','UNANSWERABLE'];answers=[]
  for i,status in enumerate(statuses,1):
   answers.append(dict(question_id='q'+str(i),answerability=status,answer=fact.text if status!='UNANSWERABLE' else '',support_quotes=[dict(source_id=fact.source_id,quote=fact.text)] if status!='UNANSWERABLE' else [],attribution='PUBLISHER_CLAIM' if status!='UNANSWERABLE' else 'NONE',limitations=['Synthetic reference only, not independently verified.']))
  bundle=dict(source_context_sha256=inp['source_context']['packet_sha256'],draft=dict(answers=answers),audit=dict(items=[dict(question_id=q['question_id'],verdict='ACCEPT',reason='Supplied synthetic audit.') for q in questions]),drafter_id='source-only-drafter',auditor_id='source-only-auditor',source_only_declared=True)
  normalized=validate_reference(bundle['draft'],inp['source_context']['packet']['sources'],[q['question_id'] for q in questions])['payload']
  bundle['draft_prompt_sha256']=digest(dated_draft_prompt(inp['source_context'],questions));bundle['audit_prompt_sha256']=digest(dated_audit_prompt(inp['source_context'],questions,normalized))
  prepared=complete_review_input(packet,input_packet=inp,questions=questions,reference_bundle=bundle)
  coverage=[dict(question_id='q'+str(i+1),assessment=('COVERED' if status=='ANSWERABLE' else 'PARTIAL' if status=='PARTIAL' else 'UNANSWERABLE_REFERENCE'),report_quote='A documented fact.' if status!='UNANSWERABLE' else '',reason='Supplied synthetic judgment.') for i,status in enumerate(statuses)]
  response=dict(report_input_sha256=prepared['report_input_sha256'],review=raw,coverage=coverage)
  return packet,inp,questions,bundle,prepared,response
 def audit(self,packet,classification,prepared):
  value=complete_audit_input(packet,classification,prepared_input=prepared);span=value['review_audit_input']
  return dict(report_audit_input_sha256=value['report_audit_input_sha256'],review_audit=dict(audit_input_sha256=span['audit_input_sha256'],units=[dict(unit_index=u['unit_index'],judgment='A',reason='Supplied synthetic judgment.') for u in span['units']]),coverage_audit=[dict(question_id='q'+str(i),judgment='AGREE',reason='Supplied synthetic judgment.') for i in range(1,6)])
 def test_both_schemas_preflight_and_complete_denominator_kept(self):
  for schema in (CompleteReportClassification,CompleteReportAudit):self.assertIsInstance(schema_for(schema),dict)
  p,i,q,b,prepared,raw=self.fixture();classification=normalize_complete_classification(p,raw,prepared_input=prepared,reviewer_id='classifier');audit=self.audit(p,classification,prepared);summary=summarize_complete_audit(p,classification,audit,prepared_input=prepared,auditor_id='auditor')
  self.assertEqual(summary['coverage_denominator'],2);self.assertEqual(summary['coverage_numerator'],2);self.assertEqual(summary['conditional_coverage_rate'],1)
  self.assertTrue(summary['all_five_questions_audited']);self.assertFalse(summary['quality_gate_passed']);self.assertIsNone(summary['whole_workflow_accuracy']);self.assertFalse(summary['reference_independence_authenticated'])
 def test_coverage_requires_all_questions_and_literal_nonempty_quotes(self):
  for change in [lambda r:r['coverage'].pop(),lambda r:r['coverage'][0].update(report_quote=''),lambda r:r['coverage'][0].update(report_quote='fabricated quote'),lambda r:r['coverage'].reverse()]:
   p,i,q,b,prepared,raw=self.fixture();change(raw)
   with self.assertRaises(ValueError):normalize_complete_classification(p,raw,prepared_input=prepared,reviewer_id='classifier')
 def test_partial_or_unanswerable_reference_cannot_be_counted_as_full(self):
  for index in (1,2):
   p,i,q,b,prepared,raw=self.fixture();raw['coverage'][index].update(assessment='COVERED',report_quote='A documented fact.')
   with self.assertRaises(ValueError):normalize_complete_classification(p,raw,prepared_input=prepared,reviewer_id='classifier')
 def test_reference_dates_separate_roles_and_disagreements_are_checked(self):
  for change in [lambda b:b.update(draft_prompt_sha256='old-undated-request'),lambda b:b.update(source_context_sha256='old-undated-context'),lambda b:b.update(auditor_id=b['drafter_id']),lambda b:b['audit']['items'][0].update(verdict='UNRESOLVED')]:
   p,i,q,b,prepared,raw=self.fixture();change(b)
   with self.assertRaises(ValueError):complete_review_input(p,input_packet=i,questions=q,reference_bundle=b)
 def test_coverage_disagreement_blocks_rate_without_dropping_question(self):
  p,i,q,b,prepared,raw=self.fixture();classification=normalize_complete_classification(p,raw,prepared_input=prepared,reviewer_id='classifier');audit=self.audit(p,classification,prepared);audit['coverage_audit'][-1]['judgment']='UNRESOLVED'
  summary=summarize_complete_audit(p,classification,audit,prepared_input=prepared,auditor_id='auditor');self.assertIsNone(summary['conditional_coverage_rate']);self.assertEqual(summary['coverage_denominator'],2);self.assertTrue(summary['coverage_disputed'])
 def test_changed_normalized_classification_and_missing_audits_rejected(self):
  p,i,q,b,prepared,raw=self.fixture();classification=normalize_complete_classification(p,raw,prepared_input=prepared,reviewer_id='classifier');audit=self.audit(p,classification,prepared)
  audit['coverage_audit'].pop()
  with self.assertRaises(ValueError):summarize_complete_audit(p,classification,audit,prepared_input=prepared,auditor_id='auditor')
  classification['coverage'][0]['reason']='Changed after sealing.'
  with self.assertRaisesRegex(ValueError,'NORMALIZED_CLASSIFICATION_CHANGED'):complete_audit_input(p,classification,prepared_input=prepared)
if __name__=='__main__':unittest.main()
