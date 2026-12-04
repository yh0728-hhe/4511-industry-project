"""Synthetic pinned profile bundles; no live network, real models or Y inputs."""
from pathlib import Path
from datetime import datetime,timedelta,timezone
import hashlib,json,tempfile,unittest
from unittest.mock import Mock,patch
from closed_loop.fixtures import request
from closed_loop.contracts import CompanySeed,ResearchRequest
from closed_loop.guards import TemporalGateway,CallBudget,BudgetStopped
from closed_loop.archived_publisher import ArchivedPublisherVerifier
from closed_loop.sealed_profile_bundle import load_sealed_profile_bundle
from closed_loop.discovery_runner import execute_discovery_run
from closed_loop.discovery_workflow import _parse_config
from closed_loop.native_fixture import NativeFixtureBackend
from closed_loop.offline_network import OfflineSocketGuard
from test_archived_publisher import FakeClient
from test_yc_profile_context import html
from test_discovery_workflow import config
from test_discovered_research import FakeDiscoveryAgent,discovery_result
URL='https://www.ycombinator.com/companies/target-co'
class SealedProfileBundleTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  self.req=request(company=CompanySeed('target','Target Co','company.example'),max_model_calls=24,max_search_calls=12,max_research_passes=2,deadline=datetime.now(timezone.utc)+timedelta(seconds=120))
  client=FakeClient();client.html=html();gateway=TemporalGateway(self.req,[])
  v=ArchivedPublisherVerifier(self.req,gateway,CallBudget(self.req),client=client,enable_yc_profiles=True)
  self.assertIsNotNone(v.verify_discovered_url(ResearchRequest('product','profile','target'),URL))
  self.manifest=dict(version=1,responses=[])
  for i,url in enumerate(list(client.calls)):
   response=client.get(url,1,524288);name=f'body_{i}.bin';(self.root/name).write_bytes(response.body)
   self.manifest['responses'].append(dict(request_url=url,response_url=url,status=response.status,headers=response.headers,body_file=name,body_sha256=hashlib.sha256(response.body).hexdigest()))
  self.seal()
 def seal(self):
  path=self.root/'manifest.json';path.write_text(json.dumps(self.manifest),encoding='utf-8');self.cfg=dict(manifest_path=str(path),trusted_manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),original_url=URL)
 def load(self,**kwargs):return load_sealed_profile_bundle(request=kwargs.pop('request',self.req),**dict(self.cfg,**kwargs))
 def test_valid_bundle_rechecks_context_without_network(self):
  with OfflineSocketGuard():candidate,record,receipt=self.load()
  fact,error=TemporalGateway(self.req,[record]).admit(candidate)
  self.assertIsNotNone(fact);self.assertIsNone(error);self.assertEqual(receipt['local_replay_gets'],2);self.assertEqual(receipt['source_http'],0);self.assertEqual(receipt['observed_link_hints'],[])
 def test_changed_manifest_or_body_rejected(self):
  with self.assertRaises(ValueError):self.load(trusted_manifest_sha256='0'*64)
  (self.root/'body_1.bin').write_bytes(b'changed')
  with self.assertRaises(ValueError):self.load()
 def test_wrong_identity_or_domain_not_admitted(self):
  from dataclasses import replace
  for seed in [CompanySeed('target','Wrong Co','company.example'),CompanySeed('target','Target Co','other.example')]:
   with self.assertRaises(ValueError):self.load(request=replace(self.req,company=seed))
 def test_wrong_memento_not_accepted_from_pinned_manifest(self):
  self.manifest['responses'][1]['headers']['Memento-Datetime']='Tue, 20 Mar 2025 00:00:00 GMT';self.seal()
  with self.assertRaises(ValueError):self.load()
 def test_extra_response_catalogue_rejected(self):
  self.manifest['responses'].append(self.manifest['responses'][0]);self.seal()
  with self.assertRaises(ValueError):self.load()
 def test_changed_url_does_not_use_network_fallback(self):
  with OfflineSocketGuard(),self.assertRaisesRegex(BudgetStopped,'SEALED_REPLAY_CACHE_MISS'):self.load(original_url=URL+'-different')
 def execute(self,root,backend_factory):
  class NeverHTTP:
   def get(self,*a,**k):raise AssertionError('No new HTTP expected')
  return execute_discovery_run(request=self.req,output_dir=root,backend_factory=backend_factory,discovery_factory=lambda t,b,p:FakeDiscoveryAgent(self.req,b,discovery_result([])),http_client=NeverHTTP(),approved=True,verify_publishers=True,enable_yc_profiles=True,sealed_profile_bundle=self.cfg,check_argument_support=False)
 def test_invalid_bundle_holds_before_backend_or_output(self):
  backend=Mock();(self.root/'body_1.bin').write_bytes(b'changed')
  with self.assertRaises(ValueError):self.execute(self.root/'run',backend)
  backend.assert_not_called();self.assertFalse((self.root/'run').exists())
 def test_formal_runtime_first_lead_receives_verified_profile(self):
  backends=[]
  def backend(b,p):
   self.assertTrue((p/'sealed_profile_receipt.json').is_file());x=NativeFixtureBackend();backends.append(x);return x
  with OfflineSocketGuard():result=self.execute(self.root/'run',backend)
  self.assertEqual(len(result['sealed_profile_bootstrap_fact_ids']),1);self.assertEqual(result['direct_source_http_attempts'],0);self.assertEqual(result['bootstrap_local_replay_gets'],2)
  first=backends[0].calls[0];self.assertEqual(first['schema'],'LeadPlanOutput');self.assertEqual(first['fact_ids'],result['sealed_profile_bootstrap_fact_ids']);self.assertEqual(result['decision'],'MORE_DILIGENCE')
 def test_config_requires_both_opt_ins_and_changes_prompt_identity(self):
  c=config();c.update(verify_publishers=True,enable_yc_profiles=True);base,_=_parse_config(c);c['sealed_profile_bundle']=self.cfg
  changed,extra=_parse_config(c);self.assertNotEqual(base.prompt_version,changed.prompt_version);self.assertEqual(extra['sealed_profile_bundle'],self.cfg)
  c['enable_yc_profiles']=False
  with self.assertRaises(ValueError):_parse_config(c)
 def test_profile_and_warc_bootstrap_cannot_silently_override(self):
  c=config();c.update(verify_publishers=True,enable_yc_profiles=True,sealed_profile_bundle=self.cfg,sealed_warc_bundle=dict(bundle_dir='unused',trusted_sha256={k:'a'*64 for k in ['manifest.json','selected_index.jsonl','record.gz']}))
  with self.assertRaises(ValueError):_parse_config(c)
 def test_bad_config_rejected_before_auth(self):
  from closed_loop import discovery_workflow as cli
  from contextlib import redirect_stdout
  import io
  c=config();c.update(verify_publishers=True,enable_yc_profiles=True,sealed_profile_bundle=dict(self.cfg,original_url=URL+'\n'));path=self.root/'command.json';path.write_text(json.dumps(c),encoding='utf-8')
  with patch.object(cli,'_verify_subscription_auth') as auth,redirect_stdout(io.StringIO()):
   self.assertEqual(cli.main(['--config',str(path),'--output-dir',str(self.root/'run'),'--approve-cli']),1)
  auth.assert_not_called();self.assertFalse((self.root/'run').exists())

if __name__=='__main__':unittest.main()
