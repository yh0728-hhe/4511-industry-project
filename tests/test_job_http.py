import http.client,json,threading,unittest
from closed_loop.job_console import JobCommands
from closed_loop.job_http import ResearchHTTPServer

class FakeService:
 def __init__(self):self.calls=[]
 def companies(self):self.calls.append('companies');return [dict(company_ref='sample',name='Synthetic company')]
 def submit(self,ref):
  if ref!='sample':raise ValueError('private error detail')
  self.calls.append('submit');return dict(job_id='id-1',status='QUEUED')
 def status(self,jid):self.calls.append('status');return dict(job_id=jid,status='SUCCEEDED')
 def report(self,jid):self.calls.append('report');return dict(decision='MORE_DILIGENCE',rationale='Synthetic test only')
 def cancel(self,jid):self.calls.append('cancel');return dict(job_id=jid,status='CANCELLED')

class HTTPJobTests(unittest.TestCase):
 def setUp(self):
  self.service=FakeService();self.server=ResearchHTTPServer(JobCommands(self.service))
  self.worker=threading.Thread(target=self.server.serve_forever,kwargs={'poll_interval':.01})
  self.worker.start();self.addCleanup(self.close)
 def close(self):
  self.server.shutdown();self.server.server_close();self.worker.join(3)
  self.assertFalse(self.worker.is_alive())
 def request(self,body=None,method='POST',path='/api/jobs',**changes):
  c=http.client.HTTPConnection('127.0.0.1',self.server.server_address[1],timeout=3)
  headers={'Origin':self.server.origin,'X-Research-Token':self.server.session_token,'Content-Type':'application/json'}
  headers.update(changes)
  data=json.dumps(body).encode() if isinstance(body,dict) else body
  c.request(method,path,body=data,headers=headers)
  response=c.getresponse();status=response.status;result=json.loads(response.read());c.close()
  return status,result
 def test_full_command_roundtrip(self):
  for request in [dict(operation='list_companies'),dict(operation='start_research',company_ref='sample'),dict(operation='job_status',job_id='id-1'),dict(operation='job_report',job_id='id-1'),dict(operation='cancel_research',job_id='id-1')]:
   status,result=self.request(request);self.assertEqual(status,200);self.assertTrue(result['ok'])
  self.assertEqual(self.service.calls,['companies','submit','status','report','cancel'])
 def test_foreign_origin_token_or_host_cannot_dispatch(self):
  for headers in [{'Origin':'https://foreign.example'},{'X-Research-Token':'wrong'},{'X-Research-Token':'é'},{'Host':'foreign.example'}]:
   status,_=self.request(dict(operation='start_research',company_ref='sample'),**headers)
   self.assertEqual(status,403)
  self.assertEqual(self.service.calls,[])
 def test_duplicate_keys_nonfinite_and_oversized_body_rejected(self):
  for data in [b'{"operation":"list_companies","operation":"start_research"}',b'{"operation":NaN}',b' '*16385]:
   status,_=self.request(data);self.assertIn(status,(400,413))
  self.assertEqual(self.service.calls,[])
 def test_no_paths_or_runtime_configuration_through_commands(self):
  for body in [dict(operation='start_research',company_ref='sample',max_model_calls=999),dict(operation='job_report',job_id='id-1',path='../private'),dict(operation='start_research',company_ref='unknown')]:
   status,result=self.request(body);self.assertEqual(status,400);self.assertNotIn('private error detail',json.dumps(result))
  self.assertEqual(self.service.calls,[])
 def test_same_origin_page_and_assets_are_served_without_dispatch(self):
  for path,mime in [('/','text/html'),('/assets/research.js','text/javascript'),('/assets/research.css','text/css')]:
   conn=http.client.HTTPConnection('127.0.0.1',self.server.server_address[1],timeout=3)
   conn.request('GET',path);response=conn.getresponse();raw=response.read();conn.close()
   self.assertEqual(response.status,200);self.assertIn(mime,response.getheader('Content-Type'))
   self.assertIn("script-src 'self'",response.getheader('Content-Security-Policy'))
   self.assertEqual(response.getheader('Cache-Control'),'no-store')
   if path=='/':self.assertIn(self.server.session_token.encode(),raw)
  self.assertEqual(self.service.calls,[])
 def test_owner_shutdown_closes_incomplete_body_without_waiting_for_client(self):
  import socket,time
  conn=socket.create_connection(self.server.server_address,timeout=3)
  header=("POST /api/jobs HTTP/1.1\r\nHost: "+self.server.expected_host+"\r\nOrigin: "+self.server.origin+"\r\nX-Research-Token: "+self.server.session_token+"\r\nContent-Type: application/json\r\nContent-Length: 1000\r\n\r\n{").encode()
  try:
   conn.sendall(header);self.server.shutdown();start=time.monotonic();self.server.server_close();self.worker.join(2)
   self.assertLess(time.monotonic()-start,2);self.assertFalse(self.worker.is_alive());self.assertEqual(self.service.calls,[])
  finally:conn.close()
 def test_health_no_job_dispatch_or_quality_claim(self):
  status,result=self.request(method='GET',path='/health')
  self.assertEqual(status,200);self.assertFalse(result['quality_gate_passed']);self.assertEqual(self.service.calls,[])
 def test_only_fixed_paths_and_methods(self):
  for method,path in [('GET','/private'),('POST','/other'),('OPTIONS','/api/jobs')]:
   status,_=self.request(b'{}',method=method,path=path);self.assertIn(status,(404,405))
  self.assertEqual(self.service.calls,[])
class HTTPRealEngineTests(unittest.TestCase):
 def test_real_service_pipeline_and_report_through_http_with_injected_io(self):
  import tempfile
  from pathlib import Path
  from unittest.mock import patch
  from test_discovery_workflow import config
  from test_discovered_research import DiscoveryHTTP,FakeDiscoveryAgent,discovery_result,GOOD_URL
  from closed_loop.job_service import ResearchJobService
  from closed_loop.native_fixture import NativeFixtureBackend
  with tempfile.TemporaryDirectory() as directory:
   cfg=config();cfg['max_specialists']=2
   service=ResearchJobService(Path(directory)/'session',{'example':cfg},executable='fixture-cli',approved=True)
   server=ResearchHTTPServer(JobCommands(service));worker=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01});worker.start()
   def sources(req,exe,**options):return lambda task,budget,root:FakeDiscoveryAgent(req,budget,discovery_result([GOOD_URL]))
   def command(body):
    conn=http.client.HTTPConnection('127.0.0.1',server.server_address[1],timeout=3)
    conn.request('POST','/api/jobs',body=json.dumps(body).encode(),headers={'Origin':server.origin,'X-Research-Token':server.session_token,'Content-Type':'application/json'})
    response=conn.getresponse();value=json.loads(response.read());conn.close()
    self.assertEqual(response.status,200);return value['result']
   try:
    with patch('closed_loop.job_service._forbidden_env_present',return_value=False),patch('closed_loop.job_service._verify_subscription_auth',return_value=True),patch('closed_loop.job_service.make_backend_factory',return_value=lambda budget,root:NativeFixtureBackend()),patch('closed_loop.job_service.make_discovery_factory',side_effect=sources),patch('closed_loop.job_service.ArchiveHTTPClient',side_effect=lambda **kw:DiscoveryHTTP()):
     job=command(dict(operation='start_research',company_ref='example'))
     self.assertTrue(service.wait(job['job_id'],10))
     self.assertEqual(command(dict(operation='job_status',job_id=job['job_id']))['status'],'SUCCEEDED')
     report=command(dict(operation='job_report',job_id=job['job_id']))
     self.assertEqual(report['company_name'],'Synthetic Company')
     self.assertEqual(report['admitted_context_count'],1)
     self.assertFalse(report['admissible_as_new_evidence'])
   finally:
    server.shutdown();server.server_close();worker.join(3)
    self.assertTrue(service.drain(5));self.assertFalse(worker.is_alive())

if __name__=='__main__':unittest.main()
