"""Synthetic adapter, temporal gate, opt-in and formal runtime checks."""
import json,tempfile,unittest
from datetime import datetime,timedelta,timezone
from pathlib import Path
from closed_loop.archived_publisher import ArchivedPublisherVerifier,YC_PROFILE_TOPIC
from closed_loop.contracts import CompanySeed,ResearchRequest
from closed_loop.fixtures import request
from closed_loop.guards import TemporalGateway,CallBudget
from closed_loop.discovery_runner import execute_discovery_run
from closed_loop.discovery_workflow import _parse_config
from closed_loop.native_fixture import NativeFixtureBackend
from test_archived_publisher import FakeClient
from test_yc_profile_context import html
from test_discovery_workflow import config
from test_discovered_research import FakeDiscoveryAgent,discovery_result
URL='https://www.ycombinator.com/companies/target-co'
def setup(enabled=True,**client_kwargs):
    req=request(company=CompanySeed('target','Target Co','company.example'),max_search_calls=12,max_model_calls=24,max_research_passes=2,deadline=datetime.now(timezone.utc)+timedelta(seconds=120))
    gateway=TemporalGateway(req,[]);budget=CallBudget(req);client=FakeClient(**client_kwargs);client.html=html()
    verifier=ArchivedPublisherVerifier(req,gateway,budget,client=client,max_requests=12,enable_yc_profiles=enabled)
    return req,gateway,budget,client,verifier
class YCProfileVerifierTests(unittest.TestCase):
    def test_explicit_opt_in_admits_scoped_new_topic(self):
        req,gateway,budget,client,v=setup();candidate=v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL)
        self.assertIsNotNone(candidate);self.assertEqual(candidate.topic,YC_PROFILE_TOPIC)
        fact,error=gateway.admit(candidate);self.assertIsNotNone(fact);self.assertIsNone(error)
        self.assertEqual(len(client.calls),2);self.assertEqual(v.receipts[0]['context_source_id'],candidate.source_id)
        self.assertEqual(v.link_hints(),())
    def test_default_retains_generic_missing_container_hold(self):
        req,gateway,budget,client,v=setup(False)
        self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL))
        self.assertEqual(v.attempts[-1]['diagnostic_code'],'NO_STATIC_ARTICLE_OR_MAIN')
    def test_invalid_yc_url_rejected_before_io(self):
        for url in [URL+'/',URL+'?x=1',URL+'#frag',URL.replace('https:','http:'),'https://www.ycombinator.com/companies/']:
            req,gateway,budget,client,v=setup();self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),url));self.assertEqual(client.calls,[])
    def test_original_scheme_mismatch_not_relabelled(self):
        req,gateway,budget,client,v=setup(cdx_original=URL.replace('https:','http:'))
        self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL));self.assertEqual(len(client.calls),1)
    def test_future_capture_held_before_body(self):
        req,gateway,budget,client,v=setup(cdx_ts='20250401000000')
        self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL));self.assertEqual(len(client.calls),1)
    def test_missing_memento_holds_even_valid_profile(self):
        req,gateway,budget,client,v=setup(memento=None)
        self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL));self.assertEqual(v.receipts,[])
    def test_no_claim_truncation_when_context_cap_too_small(self):
        req,gateway,budget,client,v=setup();v.max_text_chars=100
        self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL));self.assertEqual(v.attempts[-1]['status'],'YC_PROFILE_CONTEXT_TEXT_CAP_TOO_SMALL')
    def test_hidden_profile_never_registers_admissible_candidate(self):
        req,gateway,budget,client,v=setup();client.html=b'<nav>'+html()+b'</nav>'
        self.assertIsNone(v.verify_discovered_url(ResearchRequest('product','profile',req.company.company_id),URL));self.assertEqual(v.receipts,[])
    def test_profile_flag_exact_bool(self):
        with self.assertRaises(ValueError):setup(1)
    def test_config_default_and_cache_identity(self):
        c=config();c['verify_publishers']=True
        req,extra=_parse_config(c);self.assertFalse(extra['enable_yc_profiles'])
        c['enable_yc_profiles']=True;other,extra=_parse_config(c)
        self.assertTrue(extra['enable_yc_profiles']);self.assertNotEqual(req.prompt_version,other.prompt_version)
    def test_config_rejects_wrong_type_or_missing_publisher(self):
        for delta in [{'enable_yc_profiles':1},{'enable_yc_profiles':True,'verify_publishers':False}]:
            c=config();c.update(delta)
            with self.assertRaises(ValueError):_parse_config(c)
    def test_library_source_policy_fingerprint_binds_profile_opt_in(self):
        from closed_loop.archive_transport import ArchivedWebsiteProvider
        from closed_loop.discovered_research import DiscoveredResearchProvider
        req,gateway,budget,client,v=setup();archive=ArchivedWebsiteProvider(req,gateway,budget,client=client)
        generic=ArchivedPublisherVerifier(req,gateway,budget,client=client)
        first=DiscoveredResearchProvider(req,gateway,budget,lambda task:None,archive,publisher_verifier=generic)
        second=DiscoveredResearchProvider(req,gateway,budget,lambda task:None,archive,publisher_verifier=v)
        self.assertNotEqual(first.cache_namespace,second.cache_namespace)
        self.assertEqual(client.calls,[])
    def test_formal_runtime_receives_profile_fact_under_same_budget(self):
        req,gateway,budget,client,v=setup();seen=[]
        def backend(b,p):seen.append(b);return NativeFixtureBackend()
        def discovery(task,b,p):seen.append(b);return FakeDiscoveryAgent(req,b,discovery_result([URL]))
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)/'run'
            result=execute_discovery_run(request=req,output_dir=root,backend_factory=backend,discovery_factory=discovery,http_client=client,approved=True,verify_publishers=True,enable_yc_profiles=True,check_argument_support=False)
            self.assertEqual(result['status'],'DISCOVERY_RUNTIME_EXECUTED');self.assertEqual(len(result['admitted_fact_ids']),1)
            self.assertEqual(result['decision'],'MORE_DILIGENCE');self.assertTrue(all(b is seen[0] for b in seen))
            plan=json.loads((root/'plan.json').read_text());self.assertTrue(plan['yc_profile_context_enabled']);self.assertIn('yc_profile_context.py',plan['component_sha256'])

if __name__=='__main__':unittest.main()
