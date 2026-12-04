"""Completed child deadline normalization across all three source transports."""
import io,json,tempfile,unittest,urllib.error
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from closed_loop.source_process_errors import completed_source_timeout
from closed_loop.guards import BudgetStopped,CallBudget,TemporalGateway
from closed_loop.commoncrawl_transport import IsolatedCommonCrawlHTTPClient
from closed_loop.commoncrawl_website import CommonCrawlWebsiteVerifier
from closed_loop.package_registry import RegistryHTTPClient,RegistryTransportError,RegistryTransportTimeout,PackageRegistryCollector
from closed_loop.registry_process import IsolatedRegistryHTTPClient
from closed_loop.contracts import ResearchRequest
from closed_loop.fixtures import request
from test_commoncrawl_record import fixture,COLLECTION
REGISTRY_URL='https://registry.npmjs.org/sample-sdk'
def envelope(worker):return json.dumps(dict(status='error',error=worker.upper()+'_WORKER_FAILED',diagnostic_code='TIMEOUT')).encode()
class Child:
 def __init__(self,output):self.output=output;self.calls=[]
 def run(self,*args):self.calls.append(args);return 2,self.output,b''
class SourceProcessErrorsTests(unittest.TestCase):
 def test_only_exact_completed_deadline_envelopes_are_recognized(self):
  for worker in ['archive','registry']:self.assertTrue(completed_source_timeout(2,envelope(worker),worker=worker))
  for value in [dict(error='COMMONCRAWL_WORKER_FAILURE',error_type='TimeoutError'),dict(error='COMMONCRAWL_WORKER_FAILURE',error_type='URLError',diagnostic_code='TIMEOUT')]:self.assertTrue(completed_source_timeout(2,json.dumps(value).encode(),worker='commoncrawl'))
 def test_extra_duplicate_partial_large_or_wrong_status_cannot_be_recovered(self):
  good=envelope('archive')
  for code,raw in [(0,good),(True,good),(2,good[:-1]),(2,good+b' '*513),(2,good[:-1]+b',"extra":true}'),(2,good[:-1]+b',"diagnostic_code":"TIMEOUT"}'),(2,b'{"status":NaN}')]:
   with self.subTest(code=code,bytes=len(raw)):self.assertFalse(completed_source_timeout(code,raw,worker='archive'))
 def test_commoncrawl_completed_timeout_stops_same_budget_before_record(self):
  _,_,req=fixture();budget=CallBudget(req);gateway=TemporalGateway(req,[])
  child=Child(json.dumps(dict(error='COMMONCRAWL_WORKER_FAILURE',error_type='TimeoutError')).encode())
  verifier=CommonCrawlWebsiteVerifier(req,gateway,budget,IsolatedCommonCrawlHTTPClient(child),collection=COLLECTION)
  task=ResearchRequest('product','q',req.company.company_id)
  with self.assertRaisesRegex(BudgetStopped,'COMMONCRAWL_REQUEST_TIMEOUT'):verifier.verify_discovered_url(task,'https://exampleco.com/')
  self.assertEqual(len(child.calls),1);self.assertTrue(budget.stopped);self.assertEqual(budget.active,0);self.assertFalse(verifier.receipts)
 def test_commoncrawl_wrapped_timeout_child_uses_fixed_category(self):
  from closed_loop import commoncrawl_worker
  output=io.StringIO();payload=json.dumps(dict(mode='index',homepage='https://exampleco.com/',collection=COLLECTION,timeout=1)).encode()
  with patch.object(commoncrawl_worker.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(payload))),patch.object(commoncrawl_worker.sys,'stdout',output),patch.object(commoncrawl_worker,'perform',side_effect=urllib.error.URLError(TimeoutError('SENSITIVE_DETAIL'))):code=commoncrawl_worker.main()
  raw=output.getvalue().encode();self.assertEqual(code,2);self.assertTrue(completed_source_timeout(code,raw,worker='commoncrawl'));self.assertNotIn('SENSITIVE_DETAIL',raw.decode())
 def test_registry_raw_timeout_has_typed_terminal_error_without_details(self):
  error=urllib.error.URLError(TimeoutError('SENSITIVE_DETAIL'))
  opener=SimpleNamespace(open=lambda *a,**kw:(_ for _ in ()).throw(error))
  with patch('urllib.request.build_opener',return_value=opener),self.assertRaises(RegistryTransportTimeout) as caught:RegistryHTTPClient().get(REGISTRY_URL,1,100)
  self.assertEqual(str(caught.exception),'REGISTRY_REQUEST_TIMEOUT');self.assertNotIn('SENSITIVE_DETAIL',repr(caught.exception))
 def test_registry_worker_preserves_typed_timeout_as_private_fixed_error(self):
  from closed_loop import registry_worker
  output=io.BytesIO();payload=json.dumps(dict(url=REGISTRY_URL,timeout=1,max_bytes=100)).encode()
  client=SimpleNamespace(get=lambda *a,**kw:(_ for _ in ()).throw(RegistryTransportTimeout('PRIVATE_DETAIL')))
  with patch.object(registry_worker.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(payload))),patch.object(registry_worker.sys,'stdout',SimpleNamespace(buffer=output)),patch('closed_loop.package_registry.RegistryHTTPClient',return_value=client):code=registry_worker.main()
  raw=output.getvalue();self.assertEqual(code,2);self.assertTrue(completed_source_timeout(code,raw,worker='registry'));self.assertNotIn(b'PRIVATE_DETAIL',raw)
 def test_registry_collector_stops_after_one_completed_child_timeout(self):
  req=request(max_model_calls=0,max_search_calls=4);budget=CallBudget(req);child=Child(envelope('registry'));client=IsolatedRegistryHTTPClient(child)
  with tempfile.TemporaryDirectory() as tmp:
   collector=PackageRegistryCollector(req,budget,client,Path(tmp)/'registry.jsonl')
   try:
    with self.assertRaisesRegex(BudgetStopped,'REGISTRY_REQUEST_TIMEOUT'):collector._dispatch(REGISTRY_URL,100,'invented fixture')
    with self.assertRaises(BudgetStopped):collector._dispatch(REGISTRY_URL,100,'not a retry')
    self.assertEqual(len(child.calls),1);self.assertTrue(budget.stopped);self.assertEqual(budget.active,0)
   finally:collector._journal_file.close()
 def test_registry_extra_error_fields_remain_generic_failed_transport(self):
  altered=envelope('registry')[:-1]+b',"extra":true}'
  with self.assertRaises(RegistryTransportError) as caught:IsolatedRegistryHTTPClient._parse_response(2,altered,REGISTRY_URL,100)
  self.assertNotIsInstance(caught.exception,RegistryTransportTimeout)
if __name__=='__main__':unittest.main()
