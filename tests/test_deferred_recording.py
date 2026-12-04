"""Deferred private source-wire recording, no external process/auth/network."""
import json,tempfile,unittest,subprocess
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
from closed_loop import discovery_workflow as cli
from test_discovery_workflow import config
from contextlib import redirect_stdout
from io import StringIO
class DeferredRecordingTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)/'not_created'
 def test_constructor_has_no_filesystem_or_factory_side_effect(self):
  called=[]
  with patch.object(Path,'mkdir',side_effect=AssertionError('eager mkdir')),patch.object(Path,'resolve',side_effect=AssertionError('eager resolve')):
   recorder=cli.DeferredRecordingExecutor(self.root,recorder_factory=lambda p:called.append(p))
  self.assertFalse(self.root.exists());self.assertFalse(called);self.assertIsNone(recorder._inner)
 def test_one_recorder_preserves_argument_and_return_identity(self):
  argv=['worker'];raw=b'opaque-request';answer=(0,b'opaque-response',b'');called=[];seen=[]
  class Inner:
   def run(self,*args):seen.append(args);return answer
  def factory(path):called.append(path);return Inner()
  recorder=cli.DeferredRecordingExecutor(self.root,recorder_factory=factory)
  for _ in range(2):self.assertIs(recorder.run(argv,raw,3),answer)
  self.assertEqual(called,[self.root]);self.assertIs(seen[0][0],argv);self.assertIs(seen[0][1],raw);self.assertEqual(seen[0][2],3)
 def test_failed_request_keeps_partial_wire_and_reuses_recorder_without_retry(self):
  timeout=subprocess.TimeoutExpired('invented-worker',1,output=b'partial stdout',stderr=b'partial stderr');calls=[];created=[]
  class Worker:
   def run(self,*args):
    calls.append(args)
    if len(calls)==1:raise timeout
    return (0,b'next response',b'')
  def factory(path):
   created.append(path);recorder=cli.RecordingExecutor(path);recorder._inner=Worker();return recorder
  recorder=cli.DeferredRecordingExecutor(self.root,recorder_factory=factory)
  with self.assertRaises(subprocess.TimeoutExpired) as error:recorder.run(['first'],b'request',1)
  self.assertIs(error.exception,timeout);self.assertEqual(len(calls),1)
  self.assertEqual((self.root/'call_001.stdout').read_bytes(),b'partial stdout')
  self.assertEqual((self.root/'call_001.stderr').read_bytes(),b'partial stderr')
  self.assertEqual(json.loads((self.root/'call_001.json').read_text())['status'],'FAILED')
  self.assertEqual(recorder.run(['different-request'],b'next',2),(0,b'next response',b''))
  self.assertEqual(len(created),1);self.assertEqual(len(calls),2)
 def test_threaded_calls_initialize_exactly_one_recorder(self):
  created=[]
  class Inner:
   def run(self,argv,raw,timeout):return argv[0]
  def factory(path):created.append(path);return Inner()
  recorder=cli.DeferredRecordingExecutor(self.root,recorder_factory=factory)
  with ThreadPoolExecutor(max_workers=4) as pool:results=list(pool.map(lambda n:recorder.run([n],b'x',1),range(8)))
  self.assertEqual(results,list(range(8)));self.assertEqual(len(created),1)
 def test_invalid_factory_is_rejected_without_outputs(self):
  with self.assertRaises(TypeError):cli.DeferredRecordingExecutor(self.root,recorder_factory=3)
  self.assertFalse(self.root.exists())
 def test_cli_attaches_distinct_lazy_recorders_without_creating_output(self):
  cfg=config();cfg['company']['domain']='exampleco.com';cfg.update(verify_packages=True,verify_commoncrawl=True,commoncrawl_collection='CC-MAIN-2024-10')
  cfgpath=Path(self.temp.name)/'config.json';cfgpath.write_text(json.dumps(cfg),encoding='utf-8');seen=[]
  def execute(**kwargs):
   for key,name in [('http_client','archive_wire'),('registry_http_client','registry_wire'),('commoncrawl_http_client','commoncrawl_wire')]:
    recorder=kwargs[key].executor;self.assertIsInstance(recorder,cli.DeferredRecordingExecutor);self.assertEqual(recorder._capture_dir,self.root/name);self.assertIsNone(recorder._inner)
   self.assertFalse(self.root.exists());seen.append(True)
   return dict(status='DISCOVERY_RUNTIME_EXECUTED',decision='MORE_DILIGENCE')
  with patch.object(cli,'_forbidden_env_present',return_value=False),patch.object(cli,'_resolve_executable',return_value='fake-cli'),patch.object(cli,'_verify_subscription_auth',return_value=True),patch.object(cli,'execute_discovery_run',side_effect=execute),redirect_stdout(StringIO()):
   self.assertEqual(cli.main(['--config',str(cfgpath),'--output-dir',str(self.root),'--approve-cli']),0)
  self.assertEqual(seen,[True]);self.assertFalse(self.root.exists())
if __name__=='__main__':unittest.main()
