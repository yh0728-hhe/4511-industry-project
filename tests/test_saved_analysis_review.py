import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from closed_loop.saved_analysis_review import review_saved_run,main
from closed_loop.analysis_acceptance import build_analysis_review_packet
from test_analysis_acceptance import make_result,make_full_review


class SavedAnalysisReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.source=self.root/'run';self.source.mkdir()
        self.target=self.root/'review'
        self.plan={'status':'SOURCE_ADMITTED_BEFORE_MODEL_CONSTRUCTION','source_sha256':'fixture'}
        self.plan['fingerprint']=hashlib.sha256(json.dumps(self.plan,sort_keys=True).encode()).hexdigest()
        self.result=make_result()
        self.write('plan.json',self.plan);self.write('proposal.json',self.result)

    def write(self,name,value):
        (self.source/name).write_text(json.dumps(value),encoding='utf-8')

    def test_export_is_offline_and_preserves_source_bytes(self):
        before={p.name:p.read_bytes() for p in self.source.iterdir()}
        out=review_saved_run(self.source,self.target)
        self.assertEqual(out['acceptance']['decision'],'MORE_DILIGENCE')
        self.assertEqual(out['acceptance']['acceptance_state'],'NOT_REVIEWED')
        self.assertEqual(out['model_calls'],0);self.assertEqual(out['network_calls'],0)
        self.assertFalse(out['review_validated'])
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.source.iterdir()})

    def test_typed_review_export_and_application_do_not_release_decision(self):
        from closed_loop.typed_claim_inventory import build_typed_review_packet
        packet=build_typed_review_packet(self.result,self.plan['fingerprint'])
        fields=[]
        for field in packet['fields']:
            text=field['text']
            fields.append(dict(field_id=field['field_id'],text_sha256=field['text_sha256'],spans=[
                dict(start=0,end=len(text),text=text,kind='QUALIFIED_UNKNOWN',verdict=None,cited_fact_ids=[],rationale='Synthetic test annotation, not semantic review')]))
        annotation=dict(packet_sha256=packet['packet_sha256'],reviewer_id='synthetic-test',fields=fields)
        path=self.root/'typed.json';path.write_text(json.dumps(annotation),encoding='utf-8')
        out=review_saved_run(self.source,self.target,typed_review_path=path)
        self.assertIsNotNone(out['typed_audit_packet'])
        self.assertIsNone(out['typed_audit_summary'])
        audit_binding=out['typed_audit_packet']
        audit=dict(packet_sha256=audit_binding['packet_sha256'],review_sha256=audit_binding['review_sha256'],auditor_id='separate-synthetic-auditor',units=[dict(u,judgment='UNRESOLVED',rationale='Synthetic unresolved classification') for u in audit_binding['units']])
        audit_path=self.root/'audit.json';audit_path.write_text(json.dumps(audit),encoding='utf-8')
        audited=review_saved_run(self.source,self.root/'audited',typed_review_path=path,typed_audit_path=audit_path)
        self.assertIsNone(audited['typed_audit_summary']['conditional_factual_support_rate'])
        self.assertFalse(audited['typed_audit_summary']['quality_gate_passed'])
        self.assertEqual(audited['acceptance']['decision'],'MORE_DILIGENCE')
        self.assertEqual(out['typed_review_packet'],packet)
        self.assertTrue(out['typed_review_completed'])
        self.assertIsNone(out['typed_review_summary']['factual_support_rate'])
        self.assertEqual(out['acceptance']['decision'],'MORE_DILIGENCE')
        self.assertFalse(out['typed_review_summary']['quality_gate_passed'])
    def test_incomplete_typed_review_fails_before_output(self):
        from closed_loop.typed_claim_inventory import build_typed_review_packet
        packet=build_typed_review_packet(self.result,self.plan['fingerprint'])
        path=self.root/'typed-invalid.json'
        path.write_text(json.dumps(dict(packet_sha256=packet['packet_sha256'],reviewer_id='synthetic-test',fields=[])))
        with self.assertRaises(ValueError):review_saved_run(self.source,self.target,typed_review_path=path)
        self.assertFalse(self.target.exists())
    def test_complete_review_works_without_rerun(self):
        packet=build_analysis_review_packet(self.result,self.plan['fingerprint'])
        review_file=self.root/'supplied.json';review_file.write_text(json.dumps(make_full_review(packet)))
        out=review_saved_run(self.source,self.target,review_path=review_file)
        self.assertEqual(out['acceptance']['decision'],'INVEST')
        self.assertTrue(out['review_validated'])
        self.assertFalse(out['semantic_support_certified'])

    def test_partial_review_stays_blocked(self):
        packet=build_analysis_review_packet(self.result,self.plan['fingerprint'])
        review=make_full_review(packet);review['items'].pop()
        review_file=self.root/'partial.json';review_file.write_text(json.dumps(review))
        out=review_saved_run(self.source,self.target,review_path=review_file)
        self.assertEqual(out['acceptance']['decision'],'MORE_DILIGENCE')
        self.assertEqual(out['acceptance']['acceptance_state'],'INVALID_REVIEW')

    def test_changed_plan_rejected_before_output(self):
        self.plan['source_sha256']='changed';self.write('plan.json',self.plan)
        with self.assertRaises(ValueError):review_saved_run(self.source,self.target)
        self.assertFalse(self.target.exists())

    def test_no_automatic_legacy_fallback(self):
        (self.source/'proposal.json').rename(self.source/'result.json')
        with self.assertRaises(ValueError):review_saved_run(self.source,self.target)
        out=review_saved_run(self.source,self.target,proposal_name='result.json')
        self.assertTrue(out['legacy_source_explicit'])

    def test_gated_result_not_mistaken_for_original(self):
        self.result['proposed_decision']='INVEST';self.write('proposal.json',self.result)
        with self.assertRaises(ValueError):review_saved_run(self.source,self.target)

    def test_existing_output_cannot_be_overwritten(self):
        review_saved_run(self.source,self.target)
        before=(self.target/'review_result.json').read_bytes()
        with self.assertRaises(ValueError):review_saved_run(self.source,self.target)
        self.assertEqual(before,(self.target/'review_result.json').read_bytes())

    def test_source_directory_cannot_receive_review_files(self):
        with self.assertRaises(ValueError):review_saved_run(self.source,self.source/'review')
        self.assertFalse((self.source/'review').exists())

    def test_duplicate_json_keys_and_nan_rejected(self):
        for text in ['{"decision":"INVEST","decision":"PASS"}', '{"x":NaN}']:
            (self.source/'proposal.json').write_text(text)
            with self.assertRaisesRegex(ValueError,'INVALID_SAVED_REVIEW_INPUT'):
                review_saved_run(self.source,self.target)

    def test_cli_failure_is_explicit(self):
        self.assertEqual(main(['--run-dir',str(self.source),'--output-dir',str(self.source)]),2)


    def test_deep_proposal_json_is_invalid_without_output_or_source_mutation(self):
        raw=('{"x":'+'['*10000+'0'+']'*10000+'}').encode()
        path=self.source/'proposal.json';path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'INVALID_SAVED_REVIEW_INPUT'):
            review_saved_run(self.source,self.target)
        self.assertFalse(self.target.exists());self.assertEqual(path.read_bytes(),raw)

    def test_review_decoder_recursion_has_stable_cli_error_not_traceback(self):
        import io
        from contextlib import redirect_stdout
        path=self.root/'deep_review.json';path.write_text('{"x":'+'['*10000+'0'+']'*10000+'}',encoding='utf-8')
        from unittest.mock import patch
        # Decoder recursion thresholds differ between Python runtimes. Exercise
        # the precise exception contract instead of assuming a numeric threshold.
        original_loads=json.loads;review_text=path.read_text(encoding='utf-8')
        def decode(value,*args,**kwargs):
            if value==review_text:raise RecursionError('fixture decoder failure')
            return original_loads(value,*args,**kwargs)
        output=io.StringIO()
        with patch('closed_loop.saved_analysis_review.json.loads',side_effect=decode), redirect_stdout(output):
            code=main(['--run-dir',str(self.source),'--output-dir',str(self.target),'--review',str(path)])
        self.assertEqual(code,2);self.assertEqual(json.loads(output.getvalue())['status'],'INVALID_SAVED_REVIEW_INPUT')
        self.assertFalse(self.target.exists())

if __name__=='__main__':unittest.main()
