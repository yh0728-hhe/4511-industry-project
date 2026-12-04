"""Worker trust boundaries with injected HTTP only; never fetches real data."""
import base64,io,json,unittest
from email.message import Message
from types import SimpleNamespace
from unittest.mock import Mock,patch
from contextlib import redirect_stdout
from urllib.error import HTTPError
from closed_loop import commoncrawl_worker as worker
from closed_loop.commoncrawl_request import build_index_request
from test_commoncrawl_record import fixture,COLLECTION
from dataclasses import asdict


class Response:
 def __init__(self,url,body=b'[]',headers=None,status=200):
  self.url=url;self.body=body;self.status=status;self.read_sizes=[];self.headers=headers or Message()
 def read(self,n):self.read_sizes.append(n);return self.body[:n]
 def __enter__(self):return self
 def __exit__(self,*args):return False


class CommonCrawlWorkerTests(unittest.TestCase):
 def payload(self):return dict(mode='index',homepage='https://exampleco.com/',collection=COLLECTION,timeout=5)
 def execute(self,payload=None,response=None,error=None):
  payload=self.payload() if payload is None else payload
  response=response or Response(build_index_request('https://exampleco.com/',COLLECTION)[0])
  opener=Mock();opener.open=Mock(return_value=response,side_effect=error)
  with patch.object(worker.urllib.request,'build_opener',return_value=opener):value=worker.perform(payload)
  return value,opener,response
 def test_exact_index_request_has_bounded_read_and_no_extra_dispatch(self):
  value,opener,response=self.execute()
  self.assertEqual(base64.b64decode(value['body_b64']),b'[]');self.assertEqual(response.read_sizes,[65537])
  self.assertEqual(opener.open.call_count,1);request=opener.open.call_args.args[0]
  self.assertEqual(request.get_header('Accept-encoding'),'identity')
  self.assertIsNone(request.get_header('Authorization'));self.assertIsNone(request.get_header('Cookie'))
 def test_extra_payload_fields_rejected_before_http(self):
  payload=dict(self.payload(),extra=True)
  with patch.object(worker.urllib.request,'build_opener') as opener:
   with self.assertRaises(ValueError):worker.perform(payload)
   opener.assert_not_called()
 def test_duplicate_same_spelling_headers_not_collapsed_before_validation(self):
  h=Message();h.add_header('Content-Length','2');h.add_header('Content-Length','99')
  with self.assertRaises(ValueError):self.execute(response=Response(build_index_request('https://exampleco.com/',COLLECTION)[0],headers=h))
 def test_http_error_foreign_url_rejected(self):
  error=HTTPError('https://not-commoncrawl.example/redirect',302,'redirect',Message(),None)
  with self.assertRaises(ValueError):self.execute(error=error)
 def test_http_error_keeps_status_without_fetching_body(self):
  url=build_index_request('https://exampleco.com/',COLLECTION)[0]
  value,opener,_=self.execute(error=HTTPError(url,429,'restricted',Message(),io.BytesIO(b'ignored')))
  self.assertEqual(value['status'],429);self.assertEqual(value['body_b64'],'');self.assertEqual(opener.open.call_count,1)
 def test_oversized_body_and_changed_final_url_rejected(self):
  url=build_index_request('https://exampleco.com/',COLLECTION)[0]
  for response in [Response(url,b'x'*65537),Response('https://elsewhere.example/')]:
   with self.subTest(url=response.url),self.assertRaises(ValueError):self.execute(response=response)
 def test_record_range_is_derived_from_revalidated_pointer(self):
  p,response,_=fixture();data=asdict(p);data['captured_at']=p.captured_at.isoformat()
  value,opener,body=self.execute(dict(mode='record',pointer=data,collection=COLLECTION,timeout=3),Response(p.data_url,response.body,status=206))
  self.assertEqual(body.read_sizes,[p.length+1]);self.assertEqual(base64.b64decode(value['body_b64']),response.body)
  self.assertEqual(opener.open.call_args.args[0].get_header('Range'),p.range_header)
 def test_invalid_timeout_or_pointer_never_opens_http(self):
  for timeout in [True,0,-1,float('nan'),float('inf'),61]:
   with self.subTest(timeout=timeout),patch.object(worker.urllib.request,'build_opener') as opener:
    with self.assertRaises(ValueError):worker.perform(dict(self.payload(),timeout=timeout))
    opener.assert_not_called()
 def test_main_rejects_large_duplicate_and_nonfinite_inputs_safely(self):
  for raw in [b'x'*8193,b'{"mode":"index","mode":"record"}',b'{"timeout":NaN}']:
   stdout=io.StringIO()
   with patch.object(worker.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(raw))),redirect_stdout(stdout),patch.object(worker.urllib.request,'build_opener') as opener:
    self.assertEqual(worker.main(),2)
   value=json.loads(stdout.getvalue());self.assertEqual(value['error'],'COMMONCRAWL_WORKER_FAILURE')
   self.assertNotIn('message',value);opener.assert_not_called()


if __name__=='__main__':unittest.main()
