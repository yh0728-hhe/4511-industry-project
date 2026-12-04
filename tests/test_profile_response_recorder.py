"""Bounded provenance recording, exact bytes and failure journal behavior."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from closed_loop.archive_transport import HTTPResponse
from closed_loop.guards import BudgetStopped
from closed_loop.profile_response_recorder import ResponseRecorder

URL='https://web.archive.org/example'
class FakeInner:
 def __init__(self):self.calls=[];self.exception=None;self.override=None;self.last_response=None
 def get(self,url,timeout,max_bytes,check_deadline):
  self.calls.append((url,timeout,max_bytes,check_deadline))
  if self.exception is not None:raise self.exception
  self.last_response=self.override or HTTPResponse(200,url,{'Content-Type':'text/html'},b'exact \x00 bytes')
  return self.last_response
class ProfileResponseRecorderTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)/'responses';self.inner=FakeInner()
 def rec(self,**kwargs):return ResponseRecorder(self.inner,self.root,**kwargs)
 def attempt(self,n=1):return json.loads((self.root/f'response_{n:03}.attempt.json').read_text())
 def test_constructor_and_invalid_input_have_no_io(self):
  rec=self.rec();self.assertFalse(self.root.exists());self.assertEqual(self.inner.calls,[])
  for args in [(URL,True,100),(URL,float('nan'),100),(URL,11,100),(URL,1,True),(URL,1,524289),(' ',1,100)]:
   with self.assertRaises(ValueError):rec.get(*args)
  self.assertFalse(self.root.exists());self.assertEqual(self.inner.calls,[])
 def test_deadline_before_io_and_existing_output_preserved(self):
  error=BudgetStopped('SECRET')
  def stop():raise error
  with self.assertRaises(BudgetStopped) as caught:self.rec().get(URL,1,100,stop)
  self.assertIs(caught.exception,error);self.assertFalse(self.root.exists())
  self.root.mkdir();marker=self.root/'marker';marker.write_bytes(b'keep')
  with self.assertRaises(FileExistsError):self.rec().get(URL,1,100)
  self.assertEqual(marker.read_bytes(),b'keep');self.assertEqual(self.inner.calls,[])
 def test_exact_body_response_identity_and_detached_entries(self):
  rec=self.rec();response=rec.get(URL,2.5,100);self.assertIs(response,self.inner.last_response)
  self.assertEqual((self.root/'response_001.body').read_bytes(),response.body);self.assertEqual(self.attempt()['status'],'COMPLETED')
  entry=rec.entries()[0];self.assertEqual(set(entry),{'request_url','response_url','status','headers','body_file','body_sha256'})
  entry['headers']['mutation']='outside';self.assertNotIn('mutation',rec.entries()[0]['headers'])
  response.headers['Content-Type']='changed';self.assertEqual(rec.entries()[0]['headers']['Content-Type'],'text/html')
 def test_transport_exception_identity_and_failed_journal(self):
  error=OSError('SECRET_URL_OR_CREDENTIAL');self.inner.exception=error;rec=self.rec()
  with self.assertRaises(OSError) as caught:rec.get(URL,1,100)
  self.assertIs(caught.exception,error);self.assertEqual(self.attempt()['status'],'FAILED');self.assertEqual(rec.entries(),[])
  self.assertNotIn('SECRET_URL_OR_CREDENTIAL',(self.root/'response_001.attempt.json').read_text())
 def test_bad_response_validation_records_failure(self):
  bad=[HTTPResponse(True,URL,{},b'x'),HTTPResponse(200,URL+'wrong',{},b'x'),HTTPResponse(200,URL,None,b'x'),HTTPResponse(200,URL,{'x':1},b'x'),HTTPResponse(200,URL,{},bytearray(b'x')),HTTPResponse(200,URL,{},b'x'*101)]
  for i,response in enumerate(bad):
   self.root=Path(self.temp.name)/str(i);self.inner.override=response;rec=self.rec()
   with self.assertRaises(ValueError):rec.get(URL,1,100)
   self.assertEqual(self.attempt()['status'],'FAILED');self.assertEqual(rec.entries(),[])
 def test_post_response_deadline_preserves_failure(self):
  seen=[];error=BudgetStopped('SECRET')
  def check():
   seen.append(1)
   if len(seen)==2:raise error
  rec=self.rec()
  with self.assertRaises(BudgetStopped) as caught:rec.get(URL,1,100,check)
  self.assertIs(caught.exception,error);self.assertEqual(self.attempt()['status'],'FAILED');self.assertEqual(rec.entries(),[])
 def test_body_write_failure_recorded(self):
  rec=self.rec();error=OSError('SECRET')
  with patch.object(Path,'write_bytes',side_effect=error),self.assertRaises(OSError) as caught:rec.get(URL,1,100)
  self.assertIs(caught.exception,error);self.assertEqual(self.attempt()['status'],'FAILED');self.assertEqual(rec.entries(),[])
 def test_completed_write_failure_never_publishes_entry(self):
  rec=self.rec();original=Path.write_text;error=OSError('SECRET')
  def write(path,data,*args,**kwargs):
   if path.name.endswith('attempt.json') and json.loads(data)['status']=='COMPLETED':raise error
   return original(path,data,*args,**kwargs)
  with patch.object(Path,'write_text',write),self.assertRaises(OSError) as caught:rec.get(URL,1,100)
  self.assertIs(caught.exception,error);self.assertEqual(self.attempt()['status'],'FAILED');self.assertEqual(rec.entries(),[])
 def test_failed_diagnostic_write_does_not_mask_original(self):
  error=TimeoutError('SECRET');self.inner.exception=error;original=Path.write_text
  def write(path,data,*args,**kwargs):
   if path.name.endswith('attempt.json') and json.loads(data)['status']=='FAILED':raise OSError('secondary')
   return original(path,data,*args,**kwargs)
  with patch.object(Path,'write_text',write),self.assertRaises(TimeoutError) as caught:self.rec().get(URL,1,100)
  self.assertIs(caught.exception,error)
 def test_repeat_and_cap_reject_before_another_request(self):
  rec=self.rec();rec.get(URL,1,100)
  with self.assertRaises(ValueError):rec.get(URL,1,100)
  rec.get(URL+'2',1,100)
  with self.assertRaises(ValueError):rec.get(URL+'3',1,100)
  self.assertEqual(len(self.inner.calls),2);self.assertEqual(len(rec.entries()),2)
 def test_non200_is_recorded_not_implicitly_admitted(self):
  self.inner.override=HTTPResponse(429,URL,{},b'rate limited');rec=self.rec();response=rec.get(URL,1,100)
  self.assertEqual(response.status,429);self.assertEqual(rec.entries()[0]['status'],429)
 def test_header_limits_and_exact_type(self):
  class DictSubclass(dict):pass
  for i,headers in enumerate([DictSubclass(x='y'),{str(n):'x' for n in range(101)},{'x':'y'*65537}]):
   self.root=Path(self.temp.name)/str(i);self.inner.override=HTTPResponse(200,URL,headers,b'x');rec=self.rec()
   with self.assertRaises(ValueError):rec.get(URL,1,100)
   self.assertEqual(self.attempt()['status'],'FAILED')

if __name__=='__main__':unittest.main()
