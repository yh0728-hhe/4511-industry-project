import copy,json,tempfile,unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch
import test_prepare_quality_inputs as fixtures
from closed_loop.fixtures import request,source
from closed_loop.contracts import CompanySeed
from closed_loop.prepare_quality_inputs import prepare
from closed_loop.quality_dispatch_gate import Ledger,Limits
from closed_loop.complete_report_review import COMPLETE_CLASSIFICATION_INSTRUCTION,COMPLETE_AUDIT_INSTRUCTION
from closed_loop.development_review_execution import execute_development_review


class FakeInvoker:
    """Invented annotations and counter only. No model-quality evidence."""
    def __init__(self,folder,fail_stage=None,disagree=False):
        self.folder=folder;self.process_count=0;self.seen=[];self.fail_stage=fail_stage;self.disagree=disagree
    def invoke(self,schema,prompt,stage):
        self.process_count+=1;self.seen.append((stage,prompt))
        if stage==self.fail_stage:raise TimeoutError('Invented transport timeout')
        if stage.startswith('reference_'):
            if 'REPORT_ONLY_SENTINEL' in prompt:raise AssertionError('Report leaked to source-only fixture role')
            if stage=='reference_draft':
                return dict(answers=[dict(question_id='q'+str(i),answerability='UNANSWERABLE',answer='',support_quotes=[],attribution='NONE',limitations=['Invented unanswerable fixture.']) for i in range(1,6)])
            return dict(items=[dict(question_id='q'+str(i),verdict='UNRESOLVED' if self.disagree and i==1 else 'ACCEPT',reason='Invented fixture audit.') for i in range(1,6)])
        if stage.endswith('_classification'):
            value=json.loads(prompt[len(COMPLETE_CLASSIFICATION_INSTRUCTION):]);c=value['classification_input']
            return dict(report_input_sha256=value['report_input_sha256'],review=dict(packet_sha256=c['packet_sha256'],input_sha256=c['input_sha256'],fields=[dict(field_id=f['field_id'],spans=[dict(end_anchor=None,final=True,kind='F',sources=f['allowed_sources'],verdict='N',reason='Invented supplied annotation.')]) for f in c['fields']]),coverage=[dict(question_id='q'+str(i),assessment='UNANSWERABLE_REFERENCE',report_quote='',reason='Invented unanswerable fixture.') for i in range(1,6)])
        value=json.loads(prompt[len(COMPLETE_AUDIT_INSTRUCTION):]);a=value['review_audit_input']
        return dict(report_audit_input_sha256=value['report_audit_input_sha256'],review_audit=dict(audit_input_sha256=a['audit_input_sha256'],units=[dict(unit_index=u['unit_index'],judgment='A',reason='Invented fixture audit.') for u in a['units']]),coverage_audit=[dict(question_id='q'+str(i),judgment='AGREE',reason='Invented fixture audit.') for i in range(1,6)])


class DevelopmentExecutionTests(unittest.TestCase):
    def fixture(self,folder):
        helper=fixtures.PreparationTests()
        def synthetic_source(*args,**kwargs):
            candidate,record=source(*args,**kwargs)
            return replace(candidate,company_id='marr-labs'),replace(record,company_id='marr-labs')
        req=request(company=CompanySeed('marr-labs','Marr Labs','synthetic.example'))
        with patch.object(fixtures,'request',return_value=req),patch.object(fixtures,'source',side_effect=synthetic_source):
            root,spec,paths,definition,values=helper.fixture(folder)
        rows=[]
        for arm in ('single_analyst','committee'):
            definition['arm']=arm;spec.write_text(json.dumps(definition),encoding='utf-8')
            # Keep one immutable spec per arm rather than rebinding earlier inputs.
            target=root/(arm+'_spec.json');target.write_bytes(spec.read_bytes())
            prepare(root,manifest_path=target,manifest_sha256=fixtures.sha(target),output_relative_path=arm)
            rows.append(dict(arm=arm,output=arm,preparation_manifest_sha256=fixtures.sha(root/arm/'PREPARATION_MANIFEST.json')))
        ledger=Ledger(root/'budget.jsonl',Limits(dict(max_evaluation_outer_cli_total=6,allocation_ceiling=dict(held_out_fixed_evidence_pairs=0,evaluator_items_batched=6,managed_retrieval_discovery=0),per_pair_max_outer_cli=0,max_new_source_http_total=0)))
        questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(values['protocol']['questions'])]
        return root,rows,ledger,questions
    def run_fixture(self,root,rows,ledger,questions,invoker,**kw):
        return execute_development_review(root=root,prepared=rows,questions=questions,ledger=ledger,invoker_factory=lambda output:invoker,output=root/'output',unit_namespace='SYNTHETIC-NOT-AUTHORIZATION',**kw)
    def test_full_fake_pipeline_keeps_source_only_roles_and_null_denominator(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows,ledger,q=self.fixture(folder);invoker=FakeInvoker(root)
            with patch('subprocess.Popen',side_effect=AssertionError('No real process')),patch('socket.socket.connect',side_effect=AssertionError('No network')):result=self.run_fixture(root,rows,ledger,q,invoker)
            self.assertEqual(result['actual_CLI'],6);self.assertEqual(ledger.usage()['total_cli'],6);self.assertFalse(result['quality_gate_passed']);self.assertIsNone(result['whole_workflow_accuracy'])
            self.assertEqual([s for s,_ in invoker.seen],['reference_draft','reference_audit','single_analyst_classification','single_analyst_audit','committee_classification','committee_audit'])
            self.assertEqual(len(result['arm_results']),2)
            for row in result['arm_results']:
                self.assertEqual(row['summary']['coverage_denominator'],0);self.assertIsNone(row['summary']['conditional_coverage_rate']);self.assertTrue(row['summary']['all_five_questions_audited'])
    def test_reference_dispute_stops_report_dispatch(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows,ledger,q=self.fixture(folder);invoker=FakeInvoker(root,disagree=True);r=self.run_fixture(root,rows,ledger,q,invoker)
            self.assertEqual(invoker.process_count,2);self.assertEqual(r['arm_results'],[]);self.assertEqual(ledger.usage()['total_cli'],2);self.assertEqual(r['status'],'DEVELOPMENT_FAILED_SEALED_NO_RETRY')
    def test_timeout_retains_reservation_and_cannot_repeat_output(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows,ledger,q=self.fixture(folder);invoker=FakeInvoker(root,fail_stage='single_analyst_classification');r=self.run_fixture(root,rows,ledger,q,invoker)
            self.assertEqual(invoker.process_count,3);self.assertEqual(ledger.usage()['total_cli'],4);self.assertEqual(ledger.usage()['unfinished'],[]);self.assertEqual(r['units'][-1]['status'],'TIMEOUT')
            with self.assertRaisesRegex(ValueError,'NEW_OUTPUT_REQUIRED'):self.run_fixture(root,rows,ledger,q,FakeInvoker(root))
            self.assertEqual(ledger.usage()['total_cli'],4)
    def test_stale_preparation_rejected_before_factory_and_ledger(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows,ledger,q=self.fixture(folder);(root/rows[0]['output']/'report/review_prompt.txt').write_text('changed')
            factory=lambda _:(_ for _ in ()).throw(AssertionError('Factory must not run'))
            with self.assertRaises(ValueError):execute_development_review(root=root,prepared=rows,questions=q,ledger=ledger,invoker_factory=factory,output=root/'output',unit_namespace='SYNTHETIC')
            self.assertFalse((root/'output').exists());self.assertFalse(ledger.path.exists())
    def test_global_deadline_failure_is_recorded_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows,ledger,q=self.fixture(folder);invoker=FakeInvoker(root)
            values=iter([0,0,421,422]);r=self.run_fixture(root,rows,ledger,q,invoker,clock=lambda:next(values))
            self.assertEqual(r['actual_CLI'],1);self.assertEqual(ledger.usage()['total_cli'],2);self.assertEqual(r['units'][0]['status'],'TIMEOUT');self.assertEqual(len(invoker.seen),1)

    def test_interrupt_is_recorded_aborted_and_propagated(self):
        with tempfile.TemporaryDirectory() as folder:
            root,rows,ledger,q=self.fixture(folder)
            class Interrupted(FakeInvoker):
                def invoke(self,schema,prompt,stage):
                    self.process_count+=1
                    raise KeyboardInterrupt()
            with self.assertRaises(KeyboardInterrupt):self.run_fixture(root,rows,ledger,q,Interrupted(root))
            result=json.loads((root/'output/result.json').read_text())
            self.assertEqual(result['status'],'DEVELOPMENT_ABORTED_SEALED_NO_RETRY');self.assertEqual(result['units'][0]['status'],'ABORTED')
            self.assertEqual(result['actual_CLI'],1);self.assertEqual(ledger.usage()['total_cli'],2);self.assertEqual(ledger.usage()['unfinished'],[])

if __name__=='__main__':unittest.main()
