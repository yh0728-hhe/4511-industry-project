"""Source-only reusable acquisition: preflight, held evidence and exact replay."""
from pathlib import Path
import io,json,tempfile,unittest
from contextlib import redirect_stdout
from unittest.mock import Mock,patch
from datetime import datetime,timedelta,timezone
from closed_loop import profile_archive_acquisition as cli
from closed_loop.archive_transport import HTTPResponse
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.guards import BudgetStopped
from closed_loop.offline_network import OfflineSocketGuard
from closed_loop.sealed_profile_bundle import load_sealed_profile_bundle
from test_archived_publisher import FakeClient
from test_yc_profile_context import html

def config():return dict(company=dict(company_id='target',name='Target Co',domain='company.example'),original_url='https://www.ycombinator.com/companies/target-co',max_seconds=30)
class ProfileArchiveAcquisitionTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);self.output=self.root/'out';self.client=FakeClient();self.client.html=html();self.factory=Mock(return_value=self.client)
 def acquire(self,**kwargs):
  args=dict(config=config(),output_dir=self.output,approved=True,http_client_factory=self.factory);args.update(kwargs)
  with OfflineSocketGuard():return cli.acquire_profile(**args)
 def test_approval_and_invalid_config_before_output_or_factory(self):
  with self.assertRaises(PermissionError):self.acquire(approved=False)
  for delta in [dict(composite_y=1),dict(max_seconds=46),dict(max_seconds=True),dict(original_url=config()['original_url']+'\n')]:
   c=config();c.update(delta)
   with self.assertRaises(ValueError):self.acquire(config=c)
  self.factory.assert_not_called();self.assertFalse(self.output.exists())
 def test_existing_output_never_overwritten(self):
  self.output.mkdir();marker=self.output/'keep';marker.write_bytes(b'unchanged')
  with self.assertRaises(ValueError):self.acquire()
  self.factory.assert_not_called();self.assertEqual(marker.read_bytes(),b'unchanged')
 def test_success_exports_reproducible_two_response_bundle(self):
  result=self.acquire();self.assertEqual(result['status'],'PROFILE_CONTEXT_ADMITTED_AND_REPRODUCED');self.assertEqual(len(self.client.calls),2)
  options=json.loads((self.output/'workflow_options.json').read_text());self.assertTrue(options['enable_yc_profiles']);self.assertTrue(options['verify_publishers'])
  manifest=json.loads((self.output/'responses/manifest.json').read_text());self.assertEqual(len(manifest['responses']),2);self.assertFalse((self.output/'responses/manifest.pending.json').exists())
  req=RunRequest(CompanySeed(**config()['company']),'Replay only',cli.CUTOFF,'test','NO_MODEL','test',datetime.now(timezone.utc)+timedelta(seconds=30),0,2)
  with OfflineSocketGuard():candidate,record,receipt=load_sealed_profile_bundle(request=req,**options['sealed_profile_bundle'])
  self.assertEqual(candidate.source_id,result['source_id']);self.assertEqual(receipt['fact_id'],result['fact_id']);self.assertEqual(receipt['context_sha256'],result['context_sha256']);self.assertEqual(len(self.client.calls),2)
  self.assertEqual(result['model_calls'],0);self.assertFalse(result['Y_changed'])
 def test_empty_index_is_unknown_and_does_not_export(self):
  self.client.cdx_ts='20250101000000';r=self.acquire()
  self.assertEqual(r['status'],'PROFILE_CONTEXT_UNKNOWN');self.assertEqual(len(self.client.calls),1);self.assertFalse(r['archive_absence_proven']);self.assertFalse((self.output/'workflow_options.json').exists())
 def test_wrong_profile_headline_held_not_renamed(self):
  self.client.html=html(heading='Different Company');r=self.acquire()
  self.assertEqual(r['status'],'PROFILE_CONTEXT_UNKNOWN');self.assertEqual(r['completed_responses'],2);self.assertFalse((self.output/'responses/manifest.json').exists())
 def test_missing_memento_does_not_export_config(self):
  self.client.memento=None;r=self.acquire();self.assertEqual(r['status'],'PROFILE_CONTEXT_UNKNOWN');self.assertFalse((self.output/'workflow_options.json').exists())
 def test_access_restriction_stops_after_one_request(self):
  calls=[]
  class Restricted:
   def get(self,url,*a):calls.append(url);return HTTPResponse(429,url,{},b'limited')
  self.factory.return_value=Restricted();r=self.acquire()
  self.assertEqual(len(calls),1);self.assertEqual(r['status'],'SOURCE_CHECK_STOPPED');self.assertIsNotNone(r['stop_reason']);self.assertFalse((self.output/'workflow_options.json').exists())
 def test_transport_timeout_preserves_partial_failure_no_retry(self):
  calls=[]
  class Timeout:
   def get(self,*args):calls.append(1);raise BudgetStopped('ARCHIVE_REQUEST_TIMEOUT')
  self.factory.return_value=Timeout();r=self.acquire()
  self.assertEqual(len(calls),1);self.assertEqual(r['status'],'SOURCE_CHECK_STOPPED');self.assertEqual(r['recorded_source_attempts'],1);self.assertEqual(r['completed_responses'],0)
  attempt=json.loads((self.output/'responses/response_001.attempt.json').read_text());self.assertEqual(attempt['status'],'FAILED')
 def test_self_reproduction_failure_keeps_only_pending_manifest(self):
  with patch.object(cli,'load_sealed_profile_bundle',side_effect=ValueError('PRIVATE_EXCEPTION_TEXT')):r=self.acquire()
  self.assertEqual(r['status'],'SOURCE_CHECK_FAILED');self.assertTrue((self.output/'responses/manifest.pending.json').is_file());self.assertFalse((self.output/'responses/manifest.json').exists());self.assertFalse((self.output/'workflow_options.json').exists());self.assertNotIn('PRIVATE_EXCEPTION_TEXT',(self.output/'acquisition_result.json').read_text())
 def test_receipt_write_failure_does_not_publish_ready_config(self):
  original=cli._write
  def fail(path,value):
   if path.name=='profile_receipt.json':raise OSError('PRIVATE_ERROR')
   return original(path,value)
  with patch.object(cli,'_write',side_effect=fail):r=self.acquire()
  self.assertEqual(r['status'],'SOURCE_CHECK_FAILED');self.assertFalse((self.output/'workflow_options.json').exists());self.assertFalse((self.output/'responses/manifest.json').exists())
 def test_options_write_failure_does_not_publish_ready_config(self):
  original=cli._write
  def fail(path,value):
   if path.name=='workflow_options.pending.json':raise OSError('PRIVATE_ERROR')
   return original(path,value)
  with patch.object(cli,'_write',side_effect=fail):r=self.acquire()
  self.assertEqual(r['status'],'SOURCE_CHECK_FAILED');self.assertFalse((self.output/'workflow_options.json').exists());self.assertFalse((self.output/'responses/manifest.json').exists())
 def test_default_client_uses_lazy_child_wire_recorder_without_auth(self):
  with patch.object(cli,'IsolatedArchiveHTTPClient',return_value=self.client) as constructor:
   with OfflineSocketGuard():r=cli.acquire_profile(config=config(),output_dir=self.output,approved=True)
  self.assertEqual(r['status'],'PROFILE_CONTEXT_ADMITTED_AND_REPRODUCED');self.assertIsInstance(constructor.call_args.kwargs['executor'],cli.DeferredRecordingExecutor);self.assertFalse((self.output/'archive_wire').exists())
 def test_help_and_no_approval_do_not_construct_client(self):
  with patch.object(cli,'IsolatedArchiveHTTPClient') as client,redirect_stdout(io.StringIO()):
   with self.assertRaises(SystemExit):cli.main(['--help'])
   self.assertEqual(cli.main(['--config','missing','--output-dir',str(self.output)]),2)
  client.assert_not_called();self.assertFalse(self.output.exists())
 def test_command_config_rejects_duplicate_or_unknown_keys_without_io(self):
  for text in ['{"company":{},"company":{}}',json.dumps(dict(config(),funding_y='YES'))]:
   path=self.root/'bad.json';path.write_text(text)
   with patch.object(cli,'IsolatedArchiveHTTPClient') as client,redirect_stdout(io.StringIO()):
    self.assertEqual(cli.main(['--config',str(path),'--output-dir',str(self.output),'--approve-source-http']),1)
   client.assert_not_called();self.assertFalse(self.output.exists())
 def test_command_success_with_injected_source_client(self):
  path=self.root/'config.json';path.write_text(json.dumps(config()))
  with patch.object(cli,'IsolatedArchiveHTTPClient',return_value=self.client),redirect_stdout(io.StringIO()) as output,OfflineSocketGuard():
   self.assertEqual(cli.main(['--config',str(path),'--output-dir',str(self.output),'--approve-source-http']),0)
  self.assertEqual(json.loads(output.getvalue())['status'],'PROFILE_CONTEXT_ADMITTED_AND_REPRODUCED')

if __name__=='__main__':unittest.main()
