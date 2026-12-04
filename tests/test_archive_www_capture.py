"""Offline regression for CDX www canonicalization; not ownership evidence."""
import json,unittest
from dataclasses import replace
from urllib.parse import urlparse
from closed_loop.fixtures import request
from closed_loop.contracts import ResearchRequest
from closed_loop.guards import CallBudget,TemporalGateway
from closed_loop.archive_transport import ArchivedWebsiteProvider,HTTPResponse
from test_archive_transport import ArchiveFixtureHTTP

class WWWCaptureTests(unittest.TestCase):
 def verify(self,anchor,capture_host,variant='ok',*,explicit_anchor=None):
  req=request();req=replace(req,company=replace(req.company,domain=anchor))
  budget=CallBudget(req);gateway=TemporalGateway(req,[]);base=ArchiveFixtureHTTP(variant)
  class CaptureClient:
   def get(inner,url,*args,**kwargs):
    response=base.get(url,*args,**kwargs)
    if '/cdx/' in url and response.status==200:
     rows=json.loads(response.body)
     for row in rows[1:]:row[1]=row[1].replace('synthetic.example',capture_host)
     response=HTTPResponse(response.status,response.url,response.headers,json.dumps(rows).encode())
    return response
  provider=ArchivedWebsiteProvider(req,gateway,budget,client=CaptureClient(),max_requests=2,domain_anchors={req.company.company_id:explicit_anchor or anchor})
  candidate=provider.verify_discovered_url(ResearchRequest('product','source',req.company.company_id),'https://'+(explicit_anchor or anchor)+'/')
  return candidate,provider,base,gateway
 def test_explicit_bare_anchor_override_requires_exact_capture_and_replay(self):
  candidate,p,http,g=self.verify('www.synthetic.example','synthetic.example',explicit_anchor='synthetic.example')
  self.assertIsNotNone(candidate);self.assertEqual(len(http.calls),2)
  self.assertTrue(candidate.url.endswith('/https://synthetic.example/'))
  fact,error=g.admit(candidate);self.assertIsNone(error);self.assertIsNotNone(fact)
  self.assertEqual(p.receipts[0]['identity_proof'],'CALLER_SUPPLIED_DOMAIN_ANCHOR_NOT_INDEPENDENT_OWNERSHIP_CHECK')
 def test_default_anchor_never_automatically_adopts_www_alias(self):
  candidate,p,http,g=self.verify('synthetic.example','www.synthetic.example')
  self.assertIsNone(candidate);self.assertEqual(len(http.calls),1)
 def test_arbitrary_subdomain_still_rejected_before_replay(self):
  for host in ('other.synthetic.example','synthetic.example.evil.example','www.www.synthetic.example'):
   candidate,p,http,g=self.verify('synthetic.example',host)
   self.assertIsNone(candidate);self.assertEqual(len(http.calls),1)
 def test_alias_does_not_relax_capture_date_or_memento(self):
  for variant in ('future','no_memento','substitute'):
   candidate,p,http,g=self.verify('www.synthetic.example','synthetic.example',variant)
   self.assertIsNone(candidate)
if __name__=='__main__':unittest.main()
