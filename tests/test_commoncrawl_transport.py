"""IPC/timeout boundaries; injected executors, no real HTTP/model calls."""
import base64,json,subprocess,unittest
from dataclasses import replace
from closed_loop.commoncrawl_transport import IsolatedCommonCrawlHTTPClient,worker_argv
from closed_loop.commoncrawl_request import build_index_request
from closed_loop.archive_transport import RetrievalFailed
from closed_loop.guards import BudgetStopped
from closed_loop.cli_backend import ProcessExecutor
from test_commoncrawl_record import fixture,COLLECTION

URL=build_index_request('https://exampleco.com/',COLLECTION)[0]
def envelope(**changes):
 value=dict(status=200,url=URL,headers={},body_b64=base64.b64encode(b'[]').decode());value.update(changes)
 return json.dumps(value).encode()
class Executor:
 def __init__(self,stdout=None,code=0,error=None):self.stdout=envelope() if stdout is None else stdout;self.code=code;self.error=error;self.calls=[]
 def run(self,*args):
  self.calls.append(args)
  if self.error is not None:raise self.error
  return self.code,self.stdout,b''


class CommonCrawlTransportTests(unittest.TestCase):
 def fetch(self,executor,**changes):return IsolatedCommonCrawlHTTPClient(executor).fetch_index('https://exampleco.com/',COLLECTION,timeout=changes.get('timeout',3),check_deadline=changes.get('check_deadline',lambda:None))
 def test_one_bounded_child_and_valid_response(self):
  e=Executor();checks=[];response=self.fetch(e,check_deadline=lambda:checks.append(1))
  self.assertEqual(response.body,b'[]');self.assertEqual(len(e.calls),1);self.assertEqual(checks,[1,1])
  argv,stdin,timeout=e.calls[0];self.assertEqual(timeout,3);self.assertIn('-X',argv)
  self.assertEqual(json.loads(stdin)['mode'],'index');self.assertNotIn('shell',json.loads(stdin))
 def test_record_payload_uses_existing_validated_pointer(self):
  p,response,_=fixture();e=Executor(envelope(status=206,url=p.data_url,body_b64=base64.b64encode(response.body).decode()))
  got=IsolatedCommonCrawlHTTPClient(e).fetch_record(p,COLLECTION,timeout=4)
  self.assertEqual(got.body,response.body);payload=json.loads(e.calls[0][1])
  self.assertEqual(payload['pointer']['captured_at'],p.captured_at.isoformat())
 def test_invalid_request_or_timeout_never_dispatches(self):
  for value in [True,0,-1,float('inf'),float('nan'),61,10**1000]:
   e=Executor()
   with self.subTest(value='huge-int' if type(value) is int and value>60 else value),self.assertRaises(RetrievalFailed):self.fetch(e,timeout=value)
   self.assertFalse(e.calls)
  e=Executor()
  with self.assertRaises(ValueError):IsolatedCommonCrawlHTTPClient(e).fetch_index('file:///bad',COLLECTION,timeout=1)
  self.assertFalse(e.calls)
 def test_invalid_record_range_never_dispatches(self):
  p,_,_=fixture();e=Executor()
  with self.assertRaises(ValueError):IsolatedCommonCrawlHTTPClient(e).fetch_record(replace(p,length=True),COLLECTION,timeout=1)
  self.assertFalse(e.calls)
 def test_timeout_is_terminal_without_in_process_fallback(self):
  e=Executor(error=subprocess.TimeoutExpired('fixture',3))
  with self.assertRaisesRegex(BudgetStopped,'COMMONCRAWL_REQUEST_TIMEOUT'):self.fetch(e)
  self.assertEqual(len(e.calls),1)
 def test_existing_budget_stop_propagates_without_dispatch(self):
  e=Executor()
  def stopped():raise BudgetStopped('EXISTING_STOP')
  with self.assertRaisesRegex(BudgetStopped,'EXISTING_STOP'):self.fetch(e,check_deadline=stopped)
  self.assertFalse(e.calls)
 def test_nonzero_malformed_duplicate_or_nonfinite_response_rejected(self):
  for raw in [b'not-json',b'[]',b'{"status":200,"status":201}',b'{"x":NaN}',envelope(status=True)]:
   with self.subTest(raw=raw),self.assertRaises(RetrievalFailed):self.fetch(Executor(raw))
  with self.assertRaises(RetrievalFailed):self.fetch(Executor(code=2))
 def test_child_cannot_change_url_or_response_headers(self):
  for changes in [dict(url='https://other.example/'),dict(headers={'A':'one','a':'two'}),dict(headers={'A':1})]:
   with self.subTest(changes=changes),self.assertRaises(RetrievalFailed):self.fetch(Executor(envelope(**changes)))
 def test_invalid_or_oversized_body_rejected(self):
  for encoded in ['not base64',base64.b64encode(b'x'*65537).decode()]:
   with self.subTest(size=len(encoded)),self.assertRaises(RetrievalFailed):self.fetch(Executor(envelope(body_b64=encoded)))
  with self.assertRaises(RetrievalFailed):self.fetch(Executor(b'x'*524289))
 def test_restricted_status_is_returned_for_policy_owner_not_retried(self):
  e=Executor(envelope(status=403,body_b64=''));response=self.fetch(e)
  self.assertEqual(response.status,403);self.assertEqual(len(e.calls),1)
 def test_real_child_import_and_invalid_mode_exit_are_offline(self):
  code,stdout,stderr=ProcessExecutor().run(worker_argv(),b'{"mode":"invalid-no-url"}',5)
  self.assertEqual(code,2);self.assertEqual(json.loads(stdout)['error'],'COMMONCRAWL_WORKER_FAILURE')
  self.assertFalse(stderr)


if __name__=='__main__':unittest.main()
