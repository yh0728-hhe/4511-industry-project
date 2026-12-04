import copy,unittest
import test_namespaced_review as fixtures
import test_complete_report_review as complete
from closed_loop.namespaced_review_execution import review_report
from closed_loop.namespaced_review import normalize_namespaced_classification
class ExecutionTests(unittest.TestCase):
 def fixture(self):
  p,prepared,old,view,raw=fixtures.NamespacedReviewTests().fixture();c=normalize_namespaced_classification(p,raw,prepared_input=prepared,presentation=view,reviewer_id='classifier');audit=complete.CompleteReviewTests().audit(p,c,prepared)
  return p,prepared,raw,audit
 def test_both_stages_bound_without_quality_claim(self):
  p,v,c,a=self.fixture();calls=[]
  def classifier(schema,prompt):calls.append('classification');self.assertIn('response_bindings',prompt);return c
  def auditor(schema,prompt):calls.append('audit');self.assertIn('report_audit_input_sha256',prompt);return a
  result=review_report(p,v,classifier=classifier,auditor=auditor,classifier_id='classifier',auditor_id='auditor')
  self.assertEqual(calls,['classification','audit']);self.assertFalse(result['quality_gate_passed']);self.assertIsNone(result['summary']['whole_workflow_accuracy']);self.assertEqual(result['summary']['coverage_denominator'],2)
 def test_binding_failure_never_calls_auditor(self):
  p,v,c,a=self.fixture();c['review']['report_packet_sha256']=v['source_context_sha256']
  def forbidden(*args):self.fail('audit dispatched after invalid classification')
  with self.assertRaisesRegex(ValueError,'REPORT_PACKET_BINDING'):review_report(p,v,classifier=lambda *args:c,auditor=forbidden,classifier_id='classifier',auditor_id='auditor')
 def test_changed_input_and_same_roles_rejected_before_dispatch(self):
  for bad_input in [True,False]:
   p,v,c,a=self.fixture()
   if bad_input:v['reference']['answers'][0]['answer']='tampered'
   def forbidden(*args):self.fail('invalid preflight dispatched')
   with self.assertRaises(ValueError):review_report(p,v,classifier=forbidden,auditor=forbidden,classifier_id='classifier',auditor_id='auditor' if bad_input else 'classifier')
 def test_audit_failure_not_retried_or_replaced(self):
  p,v,c,a=self.fixture();a['coverage_audit'].pop();calls=[]
  def auditor(*args):calls.append(1);return a
  with self.assertRaisesRegex(ValueError,'ALL_COVERAGE_AUDITS_REQUIRED'):review_report(p,v,classifier=lambda *args:c,auditor=auditor,classifier_id='classifier',auditor_id='auditor')
  self.assertEqual(len(calls),1)
if __name__=='__main__':unittest.main()
