"""Fixed failure categories; no secrets, network, retry or source admission."""
import io,json,ssl,unittest,urllib.error,zlib
from types import SimpleNamespace
from unittest.mock import patch
from closed_loop.archive_transport import ArchiveHTTPClient,RetrievalFailed,_transport_diagnostic_code
from closed_loop.archive_process import IsolatedArchiveHTTPClient
from closed_loop import archive_worker
URL='https://web.archive.org/web/20240302000000id_/https://exampleco.com/'
class ArchiveDiagnosticTests(unittest.TestCase):
 def test_tls_cause_is_classified_without_message_or_url(self):
  error=urllib.error.URLError(ssl.SSLCertVerificationError('SENSITIVE_DETAIL_MUST_NOT_ESCAPE'))
  opener=SimpleNamespace(open=lambda *a,**kw:(_ for _ in ()).throw(error))
  with patch('urllib.request.build_opener',return_value=opener),self.assertRaises(RetrievalFailed) as caught:ArchiveHTTPClient().get(URL,1,100)
  self.assertEqual(str(caught.exception),'HTTP_TRANSPORT_ERROR')
  self.assertEqual(caught.exception.diagnostic_code,'TLS_CERTIFICATE_VERIFICATION_FAILED')
  self.assertNotIn('SENSITIVE_DETAIL',repr(caught.exception))
 def test_fixed_categories_for_timeout_decode_io_and_unknown(self):
  for exc,code in [(TimeoutError('secret'),'TIMEOUT'),(zlib.error('secret'),'DECOMPRESSION_ERROR'),(OSError('secret'),'NETWORK_IO_ERROR'),(urllib.error.URLError('secret'),'URL_ERROR'),(RuntimeError('secret'),'UNCLASSIFIED_TRANSPORT_FAILURE')]:
   with self.subTest(code=code):self.assertEqual(_transport_diagnostic_code(exc),code)
 def worker(self,failure):
  output=io.BytesIO();request=json.dumps(dict(url=URL,timeout=1,max_bytes=100)).encode()
  client=SimpleNamespace(get=lambda *a,**kw:(_ for _ in ()).throw(failure))
  with patch.object(archive_worker.sys,'stdin',SimpleNamespace(buffer=io.BytesIO(request))),patch.object(archive_worker.sys,'stdout',SimpleNamespace(buffer=output)),patch('closed_loop.archive_transport.ArchiveHTTPClient',return_value=client):code=archive_worker.main()
  return code,json.loads(output.getvalue())
 def test_known_size_failure_is_diagnostic_but_still_not_http_response(self):
  code,envelope=self.worker(RetrievalFailed('BODY_LIMIT'))
  self.assertEqual(code,2);self.assertEqual(envelope['diagnostic_code'],'BODY_LIMIT')
  with self.assertRaises(RetrievalFailed):IsolatedArchiveHTTPClient._parse_response(code,json.dumps(envelope).encode(),URL,100)
 def test_transport_category_survives_child_without_raw_details(self):
  failure=RetrievalFailed('SENSITIVE_DETAIL_MUST_NOT_ESCAPE');failure.diagnostic_code='TLS_ERROR'
  code,envelope=self.worker(failure);self.assertEqual(code,2);self.assertEqual(envelope['diagnostic_code'],'TLS_ERROR')
  self.assertNotIn('SENSITIVE_DETAIL',json.dumps(envelope))
 def test_unallowlisted_failure_attribute_is_not_serialized(self):
  failure=RetrievalFailed('secret');failure.diagnostic_code='SENSITIVE_DETAIL_MUST_NOT_ESCAPE'
  code,envelope=self.worker(failure);self.assertEqual(code,2);self.assertNotIn('diagnostic_code',envelope)
  self.assertNotIn('SENSITIVE_DETAIL',json.dumps(envelope))
 def test_completed_child_timeout_has_same_terminal_policy_as_outer_timeout(self):
  from closed_loop.guards import BudgetStopped
  envelope=json.dumps(dict(status='error',error='ARCHIVE_WORKER_FAILED',diagnostic_code='TIMEOUT')).encode()
  with self.assertRaisesRegex(BudgetStopped,'ARCHIVE_REQUEST_TIMEOUT'):IsolatedArchiveHTTPClient._parse_response(2,envelope,URL,100)
  for changed in [envelope[:-1]+b',"extra":true}',envelope.replace(b'"TIMEOUT"',b'"TLS_ERROR"')]:
   with self.assertRaises(RetrievalFailed):IsolatedArchiveHTTPClient._parse_response(2,changed,URL,100)
 def test_completed_worker_timeout_stops_owner_before_second_source(self):
  from closed_loop.fixtures import request
  from closed_loop.guards import CallBudget,TemporalGateway
  from closed_loop.archive_transport import ArchivedWebsiteProvider
  from closed_loop.discovered_research import DiscoveredResearchProvider
  from closed_loop.contracts import ResearchRequest
  from test_discovered_research import FakeDiscoveryAgent,discovery_result
  calls=[]
  class TimedOutWorker:
   def run(self,*args):calls.append(args);return (2,json.dumps(dict(status='error',error='ARCHIVE_WORKER_FAILED',diagnostic_code='TIMEOUT')).encode(),b'')
  req=request(max_model_calls=0,max_search_calls=4);budget=CallBudget(req);gateway=TemporalGateway(req,[])
  archive=ArchivedWebsiteProvider(req,gateway,budget,client=IsolatedArchiveHTTPClient(executor=TimedOutWorker()),max_requests=4)
  urls=['https://'+req.company.domain+'/first','https://'+req.company.domain+'/second']
  provider=DiscoveredResearchProvider(req,gateway,budget,lambda t:FakeDiscoveryAgent(req,budget,discovery_result(urls)),archive)
  self.assertEqual(provider.search(ResearchRequest('product','q',req.company.company_id)),())
  self.assertEqual(budget.stop_reason,'ARCHIVE_REQUEST_TIMEOUT');self.assertEqual(len(calls),1)
  self.assertEqual(budget.active,0);self.assertEqual(budget.used['search'],1)

if __name__=='__main__':unittest.main()
