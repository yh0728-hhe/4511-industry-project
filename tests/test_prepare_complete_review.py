import hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import test_prepare_quality_inputs as fixtures
from closed_loop.prepare_quality_inputs import prepare
from closed_loop.prepare_complete_review import prepare_complete,verify_complete
from closed_loop.dated_reference_context import dated_draft_prompt,dated_audit_prompt
from closed_loop.ai_reference_validation import validate_reference
from closed_loop.contracts import digest

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
class CompletePreparationTests(unittest.TestCase):
 def fixture(self,folder):
  helper=fixtures.PreparationTests();root,spec,paths,definition,values=helper.fixture(folder)
  prepare(root,manifest_path=spec,manifest_sha256=sha(spec),output_relative_path='base')
  context=json.loads((root/'base/reference/source_context.json').read_text());questions=[dict(question_id='q'+str(i+1),question=q) for i,q in enumerate(values['protocol']['questions'])]
  draft=dict(answers=[dict(question_id=q['question_id'],answerability='UNANSWERABLE',answer='',support_quotes=[],attribution='NONE',limitations=['Synthetic unknown-question fixture.']) for q in questions])
  normalized=validate_reference(draft,context['packet']['sources'],[q['question_id'] for q in questions])['payload']
  bundle=dict(source_context_sha256=context['packet_sha256'],draft=draft,audit=dict(items=[dict(question_id=q['question_id'],verdict='ACCEPT',reason='Supplied synthetic audit.') for q in questions]),drafter_id='draft-role',auditor_id='audit-role',source_only_declared=True,draft_prompt_sha256=digest(dated_draft_prompt(context,questions)),audit_prompt_sha256=digest(dated_audit_prompt(context,questions,normalized)))
  ref=root/'reference.json';ref.write_text(json.dumps(bundle),encoding='utf-8');return root,ref,bundle
 def run_prepare(self,root,ref,output='complete'):return prepare_complete(root,base_relative='base',base_manifest_sha256=sha(root/'base/PREPARATION_MANIFEST.json'),reference_binding=dict(path=ref.relative_to(root).as_posix(),sha256=sha(ref)),output_relative=output)
 def test_full_inputs_prepared_without_dispatch_or_false_sufficiency(self):
  with tempfile.TemporaryDirectory() as folder:
   root,ref,_=self.fixture(folder)
   with patch('subprocess.Popen',side_effect=AssertionError('no process')),patch('socket.socket.connect',side_effect=AssertionError('no network')):receipt=self.run_prepare(root,ref)
   self.assertTrue(receipt['all_five_questions_included']);self.assertEqual(receipt['source_sufficiency_answerable_questions'],0);self.assertFalse(receipt['three_question_reference_threshold_met']);self.assertFalse(receipt['quality_gate_passed']);self.assertEqual(receipt['model_calls'],0)
   result=verify_complete(root,'complete',expected_manifest_sha256=sha(root/'complete/COMPLETE_PREPARATION_MANIFEST.json'));self.assertFalse(result['quality_gate_passed']);self.assertEqual(result['model_calls'],0)
 def test_old_undated_reference_cannot_be_relabelled_as_current(self):
  with tempfile.TemporaryDirectory() as folder:
   root,ref,bundle=self.fixture(folder);bundle['draft_prompt_sha256']='old-undated-prompt';ref.write_text(json.dumps(bundle))
   with self.assertRaisesRegex(ValueError,'DATED_PROMPT_BINDING'):self.run_prepare(root,ref)
   self.assertFalse((root/'complete').exists())
 def test_changed_reference_and_completed_output_detected(self):
  with tempfile.TemporaryDirectory() as folder:
   root,ref,_=self.fixture(folder);self.run_prepare(root,ref);expected=sha(root/'complete/COMPLETE_PREPARATION_MANIFEST.json');ref.write_text('{}')
   with self.assertRaisesRegex(ValueError,'INPUT_CHANGED'):verify_complete(root,'complete',expected_manifest_sha256=expected)
 def test_source_only_reference_and_no_input_directory_overwrite(self):
  with tempfile.TemporaryDirectory() as folder:
   root,ref,bundle=self.fixture(folder)
   with self.assertRaises(ValueError):self.run_prepare(root,ref,output='base/complete')
   bundle['source_only_declared']=False;ref.write_text(json.dumps(bundle))
   with self.assertRaisesRegex(ValueError,'SOURCE_ONLY_REFERENCE_REQUIRED'):self.run_prepare(root,ref)
   self.assertFalse((root/'complete').exists())
 def test_rehashed_incomplete_prompt_or_input_still_rejected(self):
  with tempfile.TemporaryDirectory() as folder:
   root,ref,_=self.fixture(folder);self.run_prepare(root,ref);target=root/'complete/classification_input.json';value=json.loads(target.read_text());value['questions'].pop();target.write_text(json.dumps(value))
   manifest=root/'complete/COMPLETE_PREPARATION_MANIFEST.json';receipt=json.loads(manifest.read_text());receipt['files_sha256']['classification_input.json']=sha(target);manifest.write_text(json.dumps(receipt))
   with self.assertRaisesRegex(ValueError,'INPUT_CHANGED'):verify_complete(root,'complete',expected_manifest_sha256=sha(manifest))
if __name__=='__main__':unittest.main()
