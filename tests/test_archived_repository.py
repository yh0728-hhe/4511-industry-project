"""Opt-in historical repository association, invented I/O and strict bridge."""
import json,unittest
from dataclasses import replace
from datetime import datetime,timezone,timedelta
from email.utils import format_datetime
from urllib.parse import urlparse,parse_qs
from closed_loop.archived_repository import ArchivedLinkedRepositoryVerifier,RepositoryAssociation,_validate_repository_url,TOPIC
from closed_loop.archived_publisher import ArchivedPublisherVerifier
from closed_loop.archive_transport import HTTPResponse
from closed_loop.guards import CallBudget,TemporalGateway,BudgetStopped
from closed_loop.contracts import ResearchRequest
from test_commoncrawl_record import fixture,verify
URL='https://github.com/exampleorg/exampleco'
CAPTURE=datetime(2024,3,20,tzinfo=timezone.utc)
HTML=b'<html><head><title>Example Co repository</title></head><body><article><h1>Example Co</h1><p>This repository publishes a detailed invented product description for testing the exact historical association, not adoption or ownership.</p></article></body></html>'
class RepositoryHTTP:
 def __init__(self,html=HTML,status=200,memento=None):self.html=html;self.status=status;self.memento=memento;self.calls=[]
 def get(self,url,timeout,max_bytes,check_deadline=lambda:None):
  check_deadline();self.calls.append(url)
  if '/cdx/' in url:
   original='https://'+parse_qs(urlparse(url).query)['url'][0]
   return HTTPResponse(200,url,{},json.dumps([['timestamp','original','statuscode','mimetype'],[CAPTURE.strftime('%Y%m%d%H%M%S'),original,'200','text/html']]).encode())
  return HTTPResponse(self.status,url,{'Memento-Datetime':self.memento or format_datetime(CAPTURE,usegmt=True),'Content-Type':'text/html'},self.html)
class RepositoryTests(unittest.TestCase):
 def build(self,**changes):
  pointer,_,req=fixture();candidate,record,receipt=verify();self.req=replace(req,max_search_calls=12,max_model_calls=0)
  self.budget=CallBudget(self.req);self.gateway=TemporalGateway(self.req,[record]);self.candidate=candidate
  self.association=RepositoryAssociation(candidate,URL,record.availability_upper_bound,receipt['html_sha256'])
  self.http=RepositoryHTTP(**changes);self.task=ResearchRequest('product','Inspect linked repository',self.req.company.company_id)
  self.verifier=ArchivedLinkedRepositoryVerifier(self.req,self.gateway,self.budget,(self.association,),client=self.http,max_requests=12)
  return self.verifier
 def test_valid_root_is_not_rejected_as_containing_scheme_colon(self):
  _validate_repository_url(URL)
 def test_nominal_associated_context_is_dated_and_distinct(self):
  v=self.build();candidate=v.verify_discovered_url(self.task,URL)
  self.assertIsNotNone(candidate);fact,error=self.gateway.admit(candidate)
  self.assertIsNone(error);self.assertEqual(fact.availability_upper_bound,CAPTURE)
  self.assertEqual(candidate.topic,TOPIC);self.assertIn('not ownership',candidate.text)
  self.assertEqual(self.budget.used['search'],2);self.assertEqual(self.budget.active,0)
  json.dumps(v.receipts)
 def test_default_publisher_still_holds_same_page(self):
  self.build();default=ArchivedPublisherVerifier(self.req,self.gateway,self.budget,client=self.http,max_requests=12)
  self.assertIsNone(default.verify_discovered_url(self.task,URL));self.assertEqual(len(self.http.calls),2)
 def test_alias_query_fragment_and_subpath_are_never_accepted(self):
  v=self.build()
  for url in [URL+'/',URL+'/blob/main/LICENSE',URL+'?',URL+'#',URL+'.git',URL.replace('github.com','www.github.com'),URL.replace('github.com','user@github.com'),URL.replace('https:','http:'),URL.replace('exampleco','%65xampleco')]:
   with self.subTest(url=url),self.assertRaises(ValueError):_validate_repository_url(url)
   self.assertFalse(v.accepts_url(url));self.assertIsNone(v.verify_discovered_url(self.task,url))
  self.assertFalse(self.http.calls)
 def test_unregistered_bridge_and_duplicate_targets_rejected_before_http(self):
  self.build();empty=TemporalGateway(self.req,[])
  with self.assertRaises(ValueError):ArchivedLinkedRepositoryVerifier(self.req,empty,self.budget,(self.association,),client=self.http)
  with self.assertRaises(ValueError):ArchivedLinkedRepositoryVerifier(self.req,self.gateway,self.budget,(self.association,self.association),client=self.http)
  self.assertFalse(self.http.calls)
 def test_capture_before_bridge_not_eligible(self):
  from unittest.mock import patch
  self.build()
  with patch(__name__+'.CAPTURE',datetime(2024,2,1,tzinfo=timezone.utc)):
   self.assertIsNone(self.verifier.verify_discovered_url(self.task,URL))
  self.assertEqual(len(self.http.calls),2)
 def test_memento_mismatch_and_split_headline_are_held(self):
  cases=[dict(memento='Thu, 21 Mar 2024 00:00:00 GMT'),dict(html=HTML.replace(b'<title>Example Co repository</title>',b'<title>Example</title><title>Co</title>').replace(b'<h1>Example Co</h1>',b'<h1>Example</h1><h1>Co</h1>'))]
  for changes in cases:
   v=self.build(**changes);self.assertIsNone(v.verify_discovered_url(self.task,URL))
 def test_access_block_and_stopped_budget_do_not_retry(self):
  v=self.build(status=429);self.assertIsNone(v.verify_discovered_url(self.task,URL));self.assertTrue(self.budget.stopped)
  with self.assertRaises(BudgetStopped):v.verify_discovered_url(self.task,URL)
  self.assertEqual(len(self.http.calls),2)
 def test_unknown_url_and_non_string_dispatch_nothing(self):
  v=self.build()
  for value in [None,[],{},URL+'/other','https://github.com/other/repo']:
   self.assertFalse(v.accepts_url(value));self.assertIsNone(v.verify_discovered_url(self.task,value))
  self.assertFalse(self.http.calls)
 def test_invalid_association_metadata_is_not_accepted(self):
  self.build()
  for delta in [dict(observed_at=CAPTURE+timedelta(days=20)),dict(observed_at=datetime(2024,3,2)),dict(observed_at='2024-03-02'),dict(html_sha256='a'*64+chr(10)),dict(source_candidate=replace(self.candidate,company_id='other'))]:
   with self.subTest(delta=delta),self.assertRaises(ValueError):ArchivedLinkedRepositoryVerifier(self.req,self.gateway,self.budget,(replace(self.association,**delta),),client=self.http)
  self.assertFalse(self.http.calls)
 def test_duplicate_memento_is_held_and_new_identity_uses_bridge(self):
  v=self.build()
  original_get=self.http.get
  def duplicate(*a,**kw):
   response=original_get(*a,**kw)
   return response if '/cdx/' in response.url else replace(response,headers=dict(response.headers,**{'memento-datetime':response.headers['Memento-Datetime']}))
  self.http.get=duplicate
  self.assertIsNone(v.verify_discovered_url(self.task,URL));self.assertEqual(v.receipts,[])
 def test_linked_repository_cli_flag_requires_explicit_sealed_bridge(self):
  from closed_loop.discovery_workflow import _parse_config
  from test_discovery_workflow import config
  base=config();req,extra=_parse_config(base);self.assertFalse(extra['verify_linked_repositories'])
  for delta in [dict(verify_linked_repositories=True),dict(verify_linked_repositories=1)]:
   with self.assertRaises(ValueError):_parse_config(dict(base,**delta))
  bundle=dict(bundle_dir='not-read-by-pure-config',trusted_sha256={k:'0'*64 for k in ['manifest.json','selected_index.jsonl','record.gz']})
  baseline,_=_parse_config(dict(base,sealed_warc_bundle=bundle))
  enabled,extra=_parse_config(dict(base,sealed_warc_bundle=bundle,verify_linked_repositories=True))
  self.assertTrue(extra['verify_linked_repositories']);self.assertNotEqual(baseline.prompt_version,enabled.prompt_version)
  self.assertEqual(baseline.max_search_calls,enabled.max_search_calls)

if __name__=='__main__':unittest.main()
