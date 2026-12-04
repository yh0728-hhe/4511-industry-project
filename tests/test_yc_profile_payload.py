"""Synthetic payloads only; no captured real company, network or live model."""
import copy,hashlib,html,json,tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from closed_loop.yc_profile_payload import extract_captured_profile_payload,_CapturedPayloadVerifier,load_sealed_profile_payload,PAYLOAD_TOPIC,COMPONENT
from closed_loop.sealed_profile_bundle import load_sealed_profile_bundle
from closed_loop.contracts import CompanySeed,ResearchRequest
from closed_loop.guards import CallBudget,TemporalGateway
from closed_loop.fixtures import request
from closed_loop.offline_network import OfflineSocketGuard
from test_yc_profile_context import ROOT
from test_archived_publisher import FakeClient

URL='https://www.ycombinator.com/companies/target-co'
def payload():
    return dict(component=COMPONENT,url='/companies/target-co',props=dict(company=dict(name='Target Co',slug='target-co',website='https://company.example',one_liner='Target Co builds a useful synthetic product.',long_description='A synthetic publisher description with enough detail to establish the intended product and its users.',founders=[dict(full_name='Example Founder',founder_bio='Publisher biography, not independent execution proof.',has_email='PRIVATE_EMAIL_SENTINEL',latest_yc_company='OTHER_COMPANY_SENTINEL')],ycdc_status='OUTCOME_SENTINEL',app_answers='PRIVATE_APPLICATION_SENTINEL'),currentUser=dict(email='PRIVATE_ACCOUNT_SENTINEL')))
def page(data=None,*,extra='',visible=''):
    raw=json.dumps(payload() if data is None else data)
    return ('<html><body><div id="'+ROOT+'" data-page="'+html.escape(raw,quote=True)+'">'+visible+'</div>'+extra+'</body></html>').encode()
def extract(body):return extract_captured_profile_payload(body,'Target Co','company.example',URL)

class CapturedPayloadTests(unittest.TestCase):
    def test_explicit_identity_and_public_projection_only(self):
        context,reason=extract(page())
        self.assertEqual(reason,'PROFILE_CAPTURED_PAYLOAD_SELECTED')
        self.assertIn('NOT rendered prose',context)
        self.assertIn('Example Founder',context)
        for sentinel in ('PRIVATE_EMAIL_SENTINEL','OTHER_COMPANY_SENTINEL','OUTCOME_SENTINEL','PRIVATE_APPLICATION_SENTINEL','PRIVATE_ACCOUNT_SENTINEL'):
            self.assertNotIn(sentinel,context)
    def test_identity_fields_must_all_match(self):
        for field,value in [('name','Other Co'),('slug','other-co'),('website','https://other.example')]:
            p=payload();p['props']['company'][field]=value
            self.assertIsNone(extract(page(p))[0])
    def test_component_and_path_exact(self):
        for field,value in [('component','OtherComponent'),('url','/companies/other-co'),('url','/companies/target-co?future=1')]:
            p=payload();p[field]=value
            self.assertIsNone(extract(page(p))[0])
    def test_credentials_ports_suffix_host_query_rejected(self):
        for website in ('https://u:p@company.example','https://company.example:444','https://company.example.evil','https://company.example/?x=1','javascript:alert(1)'):
            p=payload();p['props']['company']['website']=website
            self.assertIsNone(extract(page(p))[0])
    def test_visible_identity_cannot_be_overridden_by_hidden_payload(self):
        self.assertEqual(extract(page(visible='<h1>Other Co</h1>'))[1],'PROFILE_PAYLOAD_REQUIRES_UNRENDERED_ROOT')
    def test_duplicate_roots_hidden_and_unclosed_root_rejected(self):
        self.assertIsNone(extract(page()+page())[0])
        self.assertIsNone(extract(page().replace(b'<div id=',b'<div hidden id='))[0])
        self.assertIsNone(extract(page().replace(b'</div>',b''))[0])
    def test_duplicate_json_keys_not_silently_overwritten(self):
        raw=json.dumps(payload()).replace('"component":', '"component":"Other", "component":',1)
        body=('<div id="'+ROOT+'" data-page="'+html.escape(raw,quote=True)+'"></div>').encode()
        self.assertIsNone(extract(body)[0])
    def test_short_or_malformed_description_is_unknown(self):
        for desc in ('short',{},12):
            p=payload();p['props']['company'].update(one_liner=None,long_description=desc)
            self.assertIsNone(extract(page(p))[0])
    def test_bad_founder_or_size_is_not_coerced_or_truncated(self):
        for founders in ([dict(full_name='',founder_bio='x')],{},[dict(full_name='Name')]*13):
            p=payload();p['props']['company']['founders']=founders
            self.assertIsNone(extract(page(p))[0])
        p=payload();p['props']['company']['long_description']='x'*8001
        self.assertIsNone(extract(page(p))[0])
    def test_nonfinite_values_bad_encoding_and_byte_bound(self):
        p=payload();p['unused']=float('nan')
        for body in (page(p),b'\xff',b'x'*524289):self.assertIsNone(extract(body)[0])
    def test_original_url_cannot_change_host_or_slug(self):
        for url in ('https://other.example/companies/target-co',URL+'?x=1',URL.replace('target-co','other-co')):
            self.assertIsNone(extract_captured_profile_payload(page(),'Target Co','company.example',url)[0])

class CapturedPayloadReplayTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
        self.req=request(company=CompanySeed('target','Target Co','company.example'),max_model_calls=0,max_search_calls=2,deadline=datetime.now(timezone.utc)+timedelta(seconds=60))
        self.client=FakeClient();self.client.html=page()
        gateway=TemporalGateway(self.req,[])
        verifier=_CapturedPayloadVerifier(self.req,gateway,CallBudget(self.req),client=self.client,enable_yc_profiles=True,max_requests=2,original_url=URL)
        with OfflineSocketGuard():
            self.candidate=verifier.verify_discovered_url(ResearchRequest('product','Captured data','target'),URL)
        self.assertIsNotNone(self.candidate)
        self.manifest=dict(version=1,responses=[])
        for i,url in enumerate(list(self.client.calls)):
            response=self.client.get(url,1,524288);name='body_'+str(i)+'.bin';(self.root/name).write_bytes(response.body)
            self.manifest['responses'].append(dict(request_url=url,response_url=url,status=response.status,headers=response.headers,body_file=name,body_sha256=hashlib.sha256(response.body).hexdigest()))
        self.seal()
    def seal(self):
        path=self.root/'manifest.json';path.write_text(json.dumps(self.manifest),encoding='utf-8')
        self.cfg=dict(manifest_path=str(path),trusted_manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),original_url=URL)
    def test_explicit_route_reuses_identity_capture_and_temporal_gate(self):
        with OfflineSocketGuard():candidate,record,receipt=load_sealed_profile_payload(request=self.req,**self.cfg)
        fact,error=TemporalGateway(self.req,[record]).admit(candidate)
        self.assertIsNotNone(fact);self.assertIsNone(error)
        self.assertEqual(candidate.topic,PAYLOAD_TOPIC);self.assertEqual(receipt['local_replay_gets'],2)
        self.assertEqual(receipt['source_http'],0);self.assertEqual(receipt['model_calls'],0)
        self.assertEqual(receipt['source_receipts'][0]['source_rendering'],'CAPTURED_PUBLISHER_FIELDS_NOT_VISIBLE_PROSE')
    def test_default_visible_route_does_not_automatically_accept_payload(self):
        with OfflineSocketGuard(),self.assertRaises(ValueError):load_sealed_profile_bundle(request=self.req,**self.cfg)
    def test_configuration_is_explicit_and_cache_identity_distinct(self):
        from closed_loop.discovery_workflow import _parse_config
        from test_discovery_workflow import config
        c=config();c.update(verify_publishers=True,enable_yc_profiles=True)
        original,_=_parse_config(c)
        c['sealed_profile_payload_bundle']=self.cfg
        changed,extra=_parse_config(c)
        self.assertNotEqual(original.prompt_version,changed.prompt_version)
        self.assertIn('sealed_profile_payload=',changed.prompt_version)
        self.assertEqual(extra['sealed_profile_payload_bundle'],self.cfg)
        c['sealed_profile_bundle']=self.cfg
        with self.assertRaisesRegex(ValueError,'ONE_BOOTSTRAP_KIND_REQUIRED'):_parse_config(c)
    def test_invalid_opt_in_refuses_before_authentication(self):
        from closed_loop import discovery_workflow as cli
        from test_discovery_workflow import config
        from unittest.mock import patch
        from contextlib import redirect_stdout
        import io
        c=config();c.update(verify_publishers=True,enable_yc_profiles=False,sealed_profile_payload_bundle=self.cfg)
        f=self.root/'invalid_config.json';f.write_text(json.dumps(c),encoding='utf-8')
        with patch.object(cli,'_verify_subscription_auth') as auth,redirect_stdout(io.StringIO()):
            self.assertEqual(cli.main(['--config',str(f),'--output-dir',str(self.root/'bad'),'--approve-cli']),1)
        auth.assert_not_called();self.assertFalse((self.root/'bad').exists())
    def test_payload_reaches_formal_workflow_before_backend_construction(self):
        from dataclasses import replace
        from closed_loop.discovery_runner import execute_discovery_run
        from closed_loop.native_fixture import NativeFixtureBackend
        from test_discovered_research import FakeDiscoveryAgent,discovery_result
        req=replace(self.req,max_model_calls=24,max_search_calls=12,max_research_passes=2)
        backends=[]
        def backend_factory(budget,folder):
            self.assertTrue((folder/'sealed_profile_receipt.json').is_file())
            backend=NativeFixtureBackend();backends.append(backend);return backend
        class NeverHTTP:
            def get(self,*args,**kwargs):raise AssertionError('Unexpected live source access')
        with OfflineSocketGuard():
            result=execute_discovery_run(request=req,output_dir=self.root/'workflow',backend_factory=backend_factory,
                discovery_factory=lambda t,b,p:FakeDiscoveryAgent(req,b,discovery_result([])),http_client=NeverHTTP(),
                approved=True,verify_publishers=True,enable_yc_profiles=True,sealed_profile_payload_bundle=self.cfg,check_argument_support=False)
        self.assertEqual(result['direct_source_http_attempts'],0)
        self.assertEqual(result['bootstrap_source_format'],'CAPTURED_PUBLISHER_DATA')
        self.assertEqual(result['bootstrap_local_replay_gets'],2)
        self.assertEqual(backends[0].calls[0]['fact_ids'],result['sealed_profile_bootstrap_fact_ids'])
        self.assertEqual(result['decision'],'MORE_DILIGENCE')
        self.assertFalse(result['semantic_support_certified'])
        plan=json.loads((self.root/'workflow/plan.json').read_text())
        self.assertTrue(plan['yc_profile_payload_context_enabled'])

    def test_changed_body_is_still_rejected(self):
        (self.root/'body_1.bin').write_bytes(b'tampered')
        with OfflineSocketGuard(),self.assertRaises(ValueError):load_sealed_profile_payload(request=self.req,**self.cfg)
    def test_refrozen_wrong_capture_header_does_not_prove_availability(self):
        self.manifest['responses'][1]['headers']['Memento-Datetime']='Thu, 20 Mar 2025 00:00:00 GMT';self.seal()
        with OfflineSocketGuard(),self.assertRaises(ValueError):load_sealed_profile_payload(request=self.req,**self.cfg)
if __name__=='__main__':unittest.main()
