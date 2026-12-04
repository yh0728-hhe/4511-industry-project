"""Invented WARC integration only; no real network or model dispatch."""
from dataclasses import replace
from datetime import datetime,timedelta,timezone
import json,tempfile,unittest
from pathlib import Path
from closed_loop.archive_transport import ArchivedWebsiteProvider,HTTPResponse
from closed_loop.commoncrawl_website import CommonCrawlWebsiteVerifier
from closed_loop.discovered_research import DiscoveredResearchProvider
from closed_loop.discovery_runner import execute_discovery_run
from closed_loop.discovery_workflow import _parse_config
from closed_loop.guards import CallBudget,TemporalGateway,BudgetStopped
from closed_loop.native_fixture import NativeFixtureBackend
from test_commoncrawl_record import fixture,COLLECTION
from test_commoncrawl_website import Client
from test_discovered_research import FakeDiscoveryAgent,discovery_result,task
from test_discovery_workflow import config

class EmptyArchive:
 def __init__(self,status=200,body=b'[]',error=None):self.status=status;self.body=body;self.error=error;self.calls=[]
 def get(self,url,timeout,max_bytes,check_deadline=lambda:None):
  self.calls.append(url)
  if self.error:raise self.error
  return HTTPResponse(self.status,url,{},self.body)

class IntegrationTests(unittest.TestCase):
 def build(self,http=None):
  _,_,req=fixture();req=replace(req,max_search_calls=12,max_model_calls=24,max_research_passes=1,deadline=datetime.now(timezone.utc)+timedelta(seconds=120))
  budget=CallBudget(req);gateway=TemporalGateway(req,[]);http=http or EmptyArchive()
  archive=ArchivedWebsiteProvider(req,gateway,budget,client=http,max_requests=12)
  client=Client(req,budget);cc=CommonCrawlWebsiteVerifier(req,gateway,budget,client,collection=COLLECTION)
  provider=DiscoveredResearchProvider(req,gateway,budget,lambda t:FakeDiscoveryAgent(req,budget,discovery_result(['https://exampleco.com/'])),archive,commoncrawl_verifier=cc)
  return req,budget,gateway,http,client,cc,provider
 def test_empty_primary_routes_through_shared_budget_and_gateway(self):
  req,b,g,h,c,cc,p=self.build();found=p.search(task(req))
  self.assertEqual(len(found),1);self.assertIsNotNone(g.admit(found[0])[0])
  self.assertEqual(len(h.calls),1);self.assertEqual(len(c.calls),2)
  self.assertEqual(b.used['search'],3);self.assertEqual(b.active,0)
  self.assertTrue(any(x['event']=='COMMONCRAWL_ROUTE_STARTED' for x in p.trace))
 def test_restriction_malformed_error_and_timeout_do_not_change_channels(self):
  for http in [EmptyArchive(403),EmptyArchive(429),EmptyArchive(500),EmptyArchive(body=b'not-json'),EmptyArchive(error=BudgetStopped('ARCHIVE_REQUEST_TIMEOUT'))]:
   req,b,g,h,c,cc,p=self.build(http)
   try:found=p.search(task(req))
   except BudgetStopped:found=()
   self.assertEqual(found,());self.assertFalse(c.calls)
 def test_disabled_route_does_not_call_secondary(self):
  req,b,g,h,c,cc,p=self.build();p.commoncrawl_verifier=None
  self.assertEqual(p.search(task(req)),());self.assertFalse(c.calls)
 def test_wrong_context_is_rejected_before_dispatch(self):
  req,b,g,h,c,cc,p=self.build();cc.gateway=TemporalGateway(req,[])
  with self.assertRaises(ValueError):DiscoveredResearchProvider(req,g,b,p.discovery_factory,p.archive_provider,commoncrawl_verifier=cc)
  self.assertFalse(h.calls);self.assertFalse(c.calls)
 def test_formal_runner_records_all_three_physical_source_attempts(self):
  req,b,g,h,c,cc,p=self.build()
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)/'run';holder={}
   def backend(budget,path):
    c.budget=budget;holder['budget']=budget;return NativeFixtureBackend()
   result=execute_discovery_run(request=req,output_dir=root,backend_factory=backend,
    discovery_factory=lambda t,b,p:FakeDiscoveryAgent(req,b,discovery_result(['https://exampleco.com/'])),
    http_client=h,approved=True,check_argument_support=False,verify_commoncrawl=True,
    commoncrawl_http_client=c,commoncrawl_collection=COLLECTION,max_specialists=2)
   self.assertEqual(result['status'],'DISCOVERY_RUNTIME_EXECUTED',result)
   self.assertEqual(len(result['admitted_fact_ids']),1)
   self.assertEqual(result['direct_commoncrawl_http_attempts'],2)
   self.assertEqual(result['direct_archive_http_attempts'],1)
   self.assertEqual(result['direct_source_http_attempts'],3)
   self.assertEqual(result['logical_call_budget']['used']['search'],3)
   self.assertTrue((root/'commoncrawl_http_002.body').is_file())
   record=json.loads((root/'commoncrawl_http_002.attempt.json').read_text())
   self.assertEqual(record['headers']['Range'],c.p.range_header)
   self.assertEqual(len(json.loads((root/'commoncrawl_receipts.json').read_text())),1)
   self.assertEqual(json.loads((root/'commoncrawl_holds.json').read_text()),[])
   self.assertFalse(result['Y_changed']);self.assertFalse(result['training_run'])
 def test_config_opt_in_and_explicit_collection_are_required(self):
  base=config();base['company']['domain']='exampleco.com'
  req,extra=_parse_config(base);self.assertFalse(extra['verify_commoncrawl'])
  for delta in [dict(verify_commoncrawl=1),dict(verify_commoncrawl=True),dict(commoncrawl_collection=COLLECTION),dict(verify_commoncrawl=True,commoncrawl_collection='bogus')]:
   c=dict(base,**delta)
   with self.assertRaises(ValueError):_parse_config(c)
  enabled,extra=_parse_config(dict(base,verify_commoncrawl=True,commoncrawl_collection=COLLECTION))
  self.assertNotEqual(req.prompt_version,enabled.prompt_version)
  self.assertEqual(req.max_search_calls,enabled.max_search_calls)
 def test_runner_bad_optin_creates_no_output_or_backend(self):
  req,b,g,h,c,cc,p=self.build()
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp)/'run';seen=[]
   with self.assertRaises(ValueError):execute_discovery_run(request=req,output_dir=root,backend_factory=lambda *a:seen.append(1),discovery_factory=lambda *a:None,http_client=h,approved=True,commoncrawl_collection=COLLECTION)
   self.assertFalse(root.exists());self.assertFalse(seen);self.assertFalse(h.calls)

class WarcHintTests(unittest.TestCase):
 build=IntegrationTests.build
 # Reuse setup only; inherited integration checks remain in the original class.
 def install_links(self,client):
  from test_commoncrawl_record import HTML
  html=HTML.replace(b'</body>',b'<a href="/team">Our team</a><a href="https://foreign.example/x">Foreign</a><a href="https://www.exampleco.com/alias">Alias</a><a href="/private?token=secret">Secret</a></body>')
  pointer,response,_=fixture(html=html);client.p=pointer;client.response=response;client.record_body=response.body
  client.index_body=json.dumps(dict(url=pointer.url,timestamp=pointer.captured_at.strftime('%Y%m%d%H%M%S'),digest=pointer.digest_sha1_base32,filename=pointer.filename,offset=str(pointer.offset),length=str(pointer.length),status='200',mime='text/html')).encode()
 def test_warc_links_are_bound_to_admitted_source_not_target_facts(self):
  req,b,g,h,c,cc,p=self.build();self.install_links(c)
  found=p.search(task(req));hints=p.link_hints()
  self.assertEqual(len(hints),1);hint=hints[0]
  self.assertEqual(hint['path'],'/team');self.assertEqual(hint['found_in_source_id'],found[0].source_id)
  self.assertEqual(hint['observed_at'],c.p.captured_at.isoformat());self.assertFalse(hint['target_content_verified'])
  hints[0]['path']='/tampered';self.assertEqual(cc.link_hints()[0]['path'],'/team')
  self.assertEqual(len(c.calls),2);self.assertEqual(len(h.calls),1)
 def test_observed_path_uses_existing_archive_verifier_without_new_search(self):
  req,b,g,h,c,cc,p=self.build();self.install_links(c);p.search(task(req))
  from closed_loop.contracts import ResearchRequest
  path_task=ResearchRequest('team','Who founded the company?',req.company.company_id,source_path='/team')
  self.assertEqual(p.search(path_task),());self.assertEqual(len(h.calls),2)
  self.assertIn('team',h.calls[-1]);self.assertEqual(len(c.calls),2)
  self.assertEqual(sum(x['event']=='DISCOVERY_COMPLETE' for x in p.trace),1)
 def test_rejected_or_invalid_warc_releases_no_hints(self):
  from unittest.mock import patch
  for invalid in [False,True]:
   req,b,g,h,c,cc,p=self.build();self.install_links(c)
   if invalid:c.record_body=b'bad-gzip'
   with patch.object(g,'admit',return_value=(None,dict(reason='HELD'))):
    self.assertEqual(p.search(task(req)),())
   self.assertEqual(cc.link_hints(),());self.assertEqual(cc.receipts,[])
 def test_stopped_budget_never_releases_cached_link_hints(self):
  req,b,g,h,c,cc,p=self.build();self.install_links(c);p.search(task(req));b.stop('EXISTING_STOP')
  with self.assertRaisesRegex(BudgetStopped,'EXISTING_STOP'):cc.link_hints()

if __name__=='__main__':unittest.main()
