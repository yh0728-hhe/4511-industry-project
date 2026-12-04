"""Subordinate source verifier, invented WARC and injected HTTP only."""
from dataclasses import replace
import json,unittest
from closed_loop.commoncrawl_website import CommonCrawlWebsiteVerifier
from closed_loop.commoncrawl_request import build_index_request
from closed_loop.archive_transport import HTTPResponse
from closed_loop.guards import CallBudget,TemporalGateway,BudgetStopped
from closed_loop.contracts import ResearchRequest
from test_commoncrawl_record import fixture,COLLECTION,verify


class Client:
 def __init__(self,req,budget,index_status=200,index_body=None,record_body=None,error=None):
  self.p,self.response,_=fixture();self.req=req;self.budget=budget;self.calls=[];self.error=error
  p=self.p;row=dict(url=p.url,timestamp=p.captured_at.strftime('%Y%m%d%H%M%S'),digest=p.digest_sha1_base32,filename=p.filename,offset=str(p.offset),length=str(p.length),status='200',mime='text/html')
  self.index_status=index_status;self.index_body=json.dumps(row).encode() if index_body is None else index_body
  self.record_body=self.response.body if record_body is None else record_body
 def fetch_index(self,url,collection,**kw):
  self.calls.append(dict(kind='index',argument=url,budget=self.budget.snapshot(),**kw))
  if self.error:raise self.error
  return HTTPResponse(self.index_status,build_index_request(url,collection)[0],{},self.index_body)
 def fetch_record(self,pointer,collection,**kw):
  self.calls.append(dict(kind='record',argument=pointer,budget=self.budget.snapshot(),**kw))
  return HTTPResponse(206,self.p.data_url,self.response.headers,self.record_body)


class CommonCrawlWebsiteTests(unittest.TestCase):
 def setup_verifier(self,**changes):
  _,_,req=fixture();self.req=replace(req,max_model_calls=0,max_search_calls=changes.get('search_cap',2))
  self.budget=CallBudget(self.req);self.gateway=TemporalGateway(self.req,[])
  self.client=Client(self.req,self.budget,**{k:v for k,v in changes.items() if k in ['index_status','index_body','record_body','error']})
  self.verifier=CommonCrawlWebsiteVerifier(self.req,self.gateway,self.budget,self.client,collection=COLLECTION,max_requests=changes.get('max_requests',2))
  self.task=ResearchRequest('product','What did the historical site claim?',self.req.company.company_id)
  return self.verifier
 def test_success_uses_real_task_api_and_active_shared_reservations(self):
  v=self.setup_verifier();candidate=v.verify_discovered_url(self.task,'https://exampleco.com/')
  self.assertIsNotNone(candidate);self.assertIsNotNone(self.gateway.admit(candidate)[0])
  self.assertEqual(self.budget.used,{'model':0,'search':2})
  self.assertEqual([x['budget']['active'] for x in self.client.calls],[1,1])
  self.assertEqual([x['budget']['used']['search'] for x in self.client.calls],[1,2])
  self.assertEqual(self.budget.active,0)
  self.assertEqual(self.client.calls[1]['argument'],self.client.p)
 def test_success_and_empty_results_cached_without_retries(self):
  for empty in [False,True]:
   v=self.setup_verifier(index_body=b'' if empty else None)
   first=v.verify_discovered_url(self.task,'https://exampleco.com/')
   second=v.verify_discovered_url(self.task,'https://exampleco.com/')
   self.assertIs(first,second);self.assertEqual(len(self.client.calls),1 if empty else 2)
 def test_stopped_budget_does_not_release_cached_evidence(self):
  v=self.setup_verifier();candidate,_,_=verify();v._cache['https://exampleco.com/']=candidate
  self.budget.stop('EXISTING_STOP')
  with self.assertRaisesRegex(BudgetStopped,'EXISTING_STOP'):v.verify_discovered_url(self.task,'https://exampleco.com/')
  self.assertFalse(self.client.calls)
 def test_access_restrictions_stop_budget_without_record_or_retry(self):
  for status in [403,429]:
   v=self.setup_verifier(index_status=status)
   with self.subTest(status=status),self.assertRaises(BudgetStopped):v.verify_discovered_url(self.task,'https://exampleco.com/')
   self.assertTrue(self.budget.stopped);self.assertEqual(len(self.client.calls),1)
 def test_client_timeout_preserves_terminal_reason(self):
  v=self.setup_verifier(error=BudgetStopped('COMMONCRAWL_REQUEST_TIMEOUT'))
  with self.assertRaisesRegex(BudgetStopped,'COMMONCRAWL_REQUEST_TIMEOUT'):v.verify_discovered_url(self.task,'https://exampleco.com/')
  self.assertTrue(self.budget.stopped);self.assertEqual(self.budget.stop_reason,'COMMONCRAWL_REQUEST_TIMEOUT')
 def test_local_request_cap_is_terminal_before_second_request(self):
  v=self.setup_verifier(max_requests=1)
  with self.assertRaises(BudgetStopped):v.verify_discovered_url(self.task,'https://exampleco.com/')
  self.assertEqual(len(self.client.calls),1);self.assertEqual(self.budget.used['search'],1)
 def test_invalid_index_and_record_never_admitted(self):
  for changes in [dict(index_body=b'bad-json'),dict(record_body=b'bad-gzip')]:
   v=self.setup_verifier(**changes);candidate=v.verify_discovered_url(self.task,'https://exampleco.com/')
   self.assertIsNone(candidate);original,_,_=verify();self.assertIsNone(self.gateway.admit(original)[0])
 def test_foreign_subject_and_deep_or_alias_urls_do_not_dispatch(self):
  v=self.setup_verifier()
  with self.assertRaises(ValueError):v.verify_discovered_url(ResearchRequest('product','q','OTHER'),'https://exampleco.com/')
  for url in ['https://exampleco.com/deep','https://www.exampleco.com/','https://otherco.com/']:
   self.assertIsNone(v.verify_discovered_url(self.task,url))
  self.assertFalse(self.client.calls)
 def test_constructor_rejects_nonfinite_boolean_and_huge_timeouts(self):
  for value in [True,0,float('nan'),float('inf'),10**1000]:
   self.setup_verifier()
   with self.subTest(kind=type(value).__name__),self.assertRaises(ValueError):CommonCrawlWebsiteVerifier(self.req,self.gateway,self.budget,self.client,collection=COLLECTION,per_request_timeout=value)

 def test_global_rejection_does_not_log_or_count_a_phantom_dispatch(self):
  v=self.setup_verifier(search_cap=0)
  with self.assertRaises(BudgetStopped):v.verify_discovered_url(self.task,'https://exampleco.com/')
  self.assertTrue(self.budget.stopped);self.assertFalse(self.client.calls)
  self.assertEqual(v.attempts,[]);self.assertEqual(self.budget.used['search'],0)
 def test_gateway_must_return_a_real_fact_without_rejection(self):
  from unittest.mock import patch
  for bad_kind in ['bool','fact_with_rejection']:
   v=self.setup_verifier();candidate,record,_=verify();fact,_=TemporalGateway(self.req,[record]).admit(candidate)
   bad=True if bad_kind=='bool' else (fact,{'reason':'HELD'})
   with self.subTest(kind=bad_kind),patch.object(self.gateway,'admit',return_value=bad):
    self.assertIsNone(v.verify_discovered_url(self.task,'https://exampleco.com/'))
    self.assertFalse(v.receipts)


 def test_hold_reasons_distinguish_empty_index_invalid_index_and_record(self):
  cases=[(dict(index_body=b''),'index','NO_ELIGIBLE_RETURNED_POINTER'),(dict(index_body=b'invalid'),'index','INVALID_INDEX'),(dict(record_body=b'bad'),'record','INVALID_RECORD'),(dict(index_status=500),'index','HTTP_STATUS_NOT_200')]
  for changes,stage,reason in cases:
   v=self.setup_verifier(**changes)
   self.assertIsNone(v.verify_discovered_url(self.task,'https://exampleco.com/'))
   self.assertEqual(v.holds,[dict(stage=stage,reason=reason,availability='UNKNOWN',archive_absence_proven=False)])
   before=list(v.holds);v.verify_discovered_url(self.task,'https://exampleco.com/');self.assertEqual(v.holds,before)
 def test_retrieval_hold_never_serializes_private_exception_text(self):
  from closed_loop.archive_transport import RetrievalFailed
  v=self.setup_verifier(error=RetrievalFailed('private diagnostic must not be retained'))
  self.assertIsNone(v.verify_discovered_url(self.task,'https://exampleco.com/'))
  self.assertEqual(v.holds[0]['reason'],'RETRIEVAL_FAILED')
  self.assertNotIn('private diagnostic',json.dumps(v.holds))
 def test_gateway_hold_is_separate_from_successful_transport(self):
  from unittest.mock import patch
  v=self.setup_verifier()
  with patch.object(self.gateway,'admit',return_value=(None,dict(reason='DO_NOT_COPY_DETAIL'))):
   self.assertIsNone(v.verify_discovered_url(self.task,'https://exampleco.com/'))
  self.assertEqual(v.holds[0]['stage'],'gateway');self.assertEqual(v.holds[0]['reason'],'NOT_ADMITTED')
  self.assertFalse(v.receipts);self.assertEqual(len(self.client.calls),2)

if __name__=='__main__':unittest.main()
