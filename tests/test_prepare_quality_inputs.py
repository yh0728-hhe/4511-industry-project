import hashlib,json,socket,subprocess,tempfile,unittest
from dataclasses import asdict,replace
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from closed_loop.fixtures import request,source
from closed_loop.guards import TemporalGateway
from closed_loop.runtime import FactStore,committee_input
from closed_loop.contracts import digest
from closed_loop.prepare_quality_inputs import prepare,verify_prepared,SCHEMA

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
class PreparationTests(unittest.TestCase):
 def fixture(self,folder):
  root=Path(folder);data=root/'inputs';data.mkdir();req=request();candidate,record=source('bound-source','team','An invented source-only biography and product description.')
  fact,error=TemporalGateway(req,[record]).admit(candidate);self.assertIsNone(error);store=FactStore();store.merge([fact]);view=committee_input(req,store,1);evidence=digest(json.dumps(list(view.qa_pairs),sort_keys=True))
  plan=dict(company=asdict(req.company),mandate=req.mandate,as_of=req.as_of.isoformat(),evidence_sha256=evidence,Y_read=False,source_proofs=[dict(source_id=fact.source_id,proof_kind=fact.proof_kind,availability_upper_bound=fact.availability_upper_bound.isoformat(),content_sha256=fact.content_sha256)])
  plan['fingerprint']=digest(json.dumps(plan,sort_keys=True))
  def proposal(text):return dict(decision='MORE_DILIGENCE',rationale=text,admitted_fact_ids=[fact.fact_id],essential_gaps=[],thesis=None)
  result=dict(plan_fingerprint=plan['fingerprint'],arms=[dict(arm='single_analyst',status='EXECUTED_REVIEW_PENDING',evidence_sha256=evidence,proposal=proposal('SELECTED_REPORT_ONLY_SENTINEL: inspect source evidence.')),dict(arm='committee',status='EXECUTED_REVIEW_PENDING',evidence_sha256=evidence,proposal=proposal('OTHER_REPORT_ONLY_SENTINEL: separate analysis.'))])
  values={'plan':plan,'result':result,'fact':asdict(fact),'protocol':dict(historical_cutoff=req.as_of.isoformat(),questions=['Frozen question '+str(i) for i in range(5)])}
  paths={}
  for name,value in values.items():
   path=data/(name+'.json');path.write_text(json.dumps(value,default=str),encoding='utf-8');paths[name]=path
  binding=lambda name:dict(path=paths[name].relative_to(root).as_posix(),sha256=sha(paths[name]))
  spec=dict(schema=SCHEMA,scope='EXPOSED_DEVELOPMENT_ONLY',company_id=fact.company_id,arm='single_analyst',pair_result=binding('result'),pair_plan=binding('plan'),facts=[binding('fact')],protocol=binding('protocol'))
  path=root/'spec.json';path.write_text(json.dumps(spec),encoding='utf-8')
  return root,path,paths,spec,values
 def run_prepare(self,root,spec):return prepare(root,manifest_path=spec,manifest_sha256=sha(spec),output_relative_path='prepared')
 def test_complete_preparation_is_offline_and_reference_has_no_reports(self):
  with tempfile.TemporaryDirectory() as folder:
   root,spec,paths,_,_=self.fixture(folder)
   with patch('subprocess.Popen',side_effect=AssertionError('no process')),patch('socket.socket.connect',side_effect=AssertionError('no network')):receipt=self.run_prepare(root,spec)
   self.assertEqual(receipt['status'],'PREPARED_NOT_EXECUTED');self.assertFalse(receipt['independent_holdout']);self.assertFalse(receipt['quality_gate_passed']);self.assertEqual(receipt['model_calls'],0)
   reference=(root/'prepared/reference/draft_prompt.txt').read_text(encoding='utf-8');report=(root/'prepared/report/review_prompt.txt').read_text(encoding='utf-8')
   self.assertNotIn('SELECTED_REPORT_ONLY_SENTINEL',reference);self.assertNotIn('OTHER_REPORT_ONLY_SENTINEL',reference);self.assertIn('SELECTED_REPORT_ONLY_SENTINEL',report);self.assertNotIn('OTHER_REPORT_ONLY_SENTINEL',report)
   self.assertIn(receipt['source_dates'][0],reference);self.assertFalse(receipt['question_coverage_reference_included'])
   verified=verify_prepared(root,'prepared',expected_manifest_sha256=sha(root/'prepared/PREPARATION_MANIFEST.json'));self.assertFalse(verified['quality_gate_passed'])
 def test_no_overwrite_and_tamper_detected(self):
  with tempfile.TemporaryDirectory() as folder:
   root,spec,*_=self.fixture(folder);self.run_prepare(root,spec);manifest_sha=sha(root/'prepared/PREPARATION_MANIFEST.json')
   with self.assertRaises(ValueError):self.run_prepare(root,spec)
   (root/'prepared/reference/draft_prompt.txt').write_text('Changed',encoding='utf-8')
   with self.assertRaisesRegex(ValueError,'OUTPUT_CHANGED'):verify_prepared(root,'prepared',expected_manifest_sha256=manifest_sha)
 def test_changed_input_and_duplicate_keys_rejected_before_output(self):
  for duplicate in (False,True):
   with tempfile.TemporaryDirectory() as folder:
    root,spec,paths,definition,_=self.fixture(folder)
    if duplicate:
     raw=paths['result'].read_text();paths['result'].write_text(raw[:-1]+',"arms":[]}');definition['pair_result']['sha256']=sha(paths['result']);spec.write_text(json.dumps(definition))
    else:paths['result'].write_text('{}')
    with self.assertRaises(ValueError):self.run_prepare(root,spec)
    self.assertFalse((root/'prepared').exists())
 def test_rebound_source_content_cannot_silently_change_original_evidence(self):
  with tempfile.TemporaryDirectory() as folder:
   root,spec,paths,definition,values=self.fixture(folder);fact=values['fact'];fact['text']='Changed source contents.';fact['content_sha256']=digest(fact['text']);fact['fact_id']=digest('|'.join((fact['company_id'],fact['topic'],fact['source_id'],fact['content_sha256'])))
   plan=values['plan'];plan['source_proofs'][0]['content_sha256']=fact['content_sha256'];plan.pop('fingerprint');plan['fingerprint']=digest(json.dumps(plan,sort_keys=True));values['result']['plan_fingerprint']=plan['fingerprint']
   for name,key in [('fact','facts'),('plan','pair_plan'),('result','pair_result')]:
    paths[name].write_text(json.dumps(values[name],default=str));entry=definition[key][0] if key=='facts' else definition[key];entry['sha256']=sha(paths[name])
   spec.write_text(json.dumps(definition))
   with self.assertRaisesRegex(ValueError,'EVIDENCE_CONTEXT_CHANGED'):self.run_prepare(root,spec)
   self.assertFalse((root/'prepared').exists())
 def test_failed_arm_and_wrong_cutoff_not_deleted_or_prepared(self):
  for name in ('result','protocol'):
   with tempfile.TemporaryDirectory() as folder:
    root,spec,paths,definition,values=self.fixture(folder)
    if name=='result':values[name]['arms'][0]['status']='FAILED'
    else:values[name]['historical_cutoff']='2025-01-01T00:00:00+00:00'
    paths[name].write_text(json.dumps(values[name]));definition['pair_result' if name=='result' else 'protocol']['sha256']=sha(paths[name]);spec.write_text(json.dumps(definition))
    with self.assertRaises(ValueError):self.run_prepare(root,spec)
    self.assertFalse((root/'prepared').exists());self.assertTrue(paths[name].exists())
 def test_path_escape_and_false_holdout_scope_refused(self):
  for change in (lambda s:s.update(scope='INDEPENDENT_HOLDOUT'),lambda s:s['pair_result'].update(path='../outside.json')):
   with tempfile.TemporaryDirectory() as folder:
    root,spec,_,definition,_=self.fixture(folder);change(definition);spec.write_text(json.dumps(definition))
    with self.assertRaises(ValueError):self.run_prepare(root,spec)
    self.assertFalse((root/'prepared').exists())
 def test_stale_candidate_is_rejected_before_dispatch(self):
  with tempfile.TemporaryDirectory() as folder:
   root,spec,*_=self.fixture(folder);self.run_prepare(root,spec);expected=sha(root/'prepared/PREPARATION_MANIFEST.json')
   with patch('closed_loop.prepare_quality_inputs._candidate_code_bindings',return_value={'new-version':'changed'}):
    with self.assertRaisesRegex(ValueError,'CANDIDATE_CODE_CHANGED'):verify_prepared(root,'prepared',expected_manifest_sha256=expected)
 def test_rehashed_wrong_prompt_still_fails_input_consistency(self):
  with tempfile.TemporaryDirectory() as folder:
   root,spec,*_=self.fixture(folder);self.run_prepare(root,spec)
   target=root/'prepared/report/review_prompt.txt';target.write_text('Wrong prompt, not the bound dated input.',encoding='utf-8')
   manifest=root/'prepared/PREPARATION_MANIFEST.json';value=json.loads(manifest.read_text());value['files_sha256']['report/review_prompt.txt']=sha(target);manifest.write_text(json.dumps(value))
   with self.assertRaisesRegex(ValueError,'PROMPT_INPUT_MISMATCH'):verify_prepared(root,'prepared',expected_manifest_sha256=sha(manifest))
 def test_changed_reference_validator_invalidates_prepared_candidate(self):
  import closed_loop.prepare_quality_inputs as module
  with tempfile.TemporaryDirectory() as folder:
   root,spec,*_=self.fixture(folder);code=root/'candidate-code';code.mkdir()
   original=Path(module.__file__).resolve().parent
   for name in module._CODE_FILES:(code/name).write_bytes((original/name).read_bytes())
   with patch.object(module,'__file__',str(code/'prepare_quality_inputs.py')):
    self.run_prepare(root,spec);expected=sha(root/'prepared/PREPARATION_MANIFEST.json')
    validator=code/'ai_reference_validation.py';validator.write_bytes(validator.read_bytes()+b'\n# Changed reference validation candidate.\n')
    with self.assertRaisesRegex(ValueError,'CANDIDATE_CODE_CHANGED'):verify_prepared(root,'prepared',expected_manifest_sha256=expected)
if __name__=='__main__':unittest.main()
