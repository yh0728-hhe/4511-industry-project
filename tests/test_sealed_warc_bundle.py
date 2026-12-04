"""Invented fixture bundles only; zero network/model calls."""
from pathlib import Path
from tempfile import TemporaryDirectory
from dataclasses import replace,asdict
import hashlib,json,unittest
from datetime import timedelta
from closed_loop.sealed_warc_bundle import load_sealed_warc_bundle
from closed_loop.guards import TemporalGateway
from closed_loop.contracts import CompanySeed
from test_commoncrawl_record import fixture,COLLECTION


class SealedWarcBundleTests(unittest.TestCase):
 def setUp(self):
  self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  pointer,response,self.req=fixture()
  self.manifest=dict(company=asdict(self.req.company),as_of=self.req.as_of.isoformat(),collection=COLLECTION,
   original_url=pointer.url,capture_timestamp=pointer.captured_at.strftime('%Y%m%d%H%M%S'),
   response_status=response.status,response_url=response.url,response_headers=response.headers,
   acquisition_note='Invented WARC, not real acquisition evidence.')
  self.row=dict(url=pointer.url,timestamp=self.manifest['capture_timestamp'],digest=pointer.digest_sha1_base32,
   filename=pointer.filename,offset=str(pointer.offset),length=str(pointer.length),status='200',mime='text/html')
  (self.root/'record.gz').write_bytes(response.body);self.write_metadata();self.reseal()
 def write_metadata(self):
  (self.root/'manifest.json').write_text(json.dumps(self.manifest),encoding='utf-8')
  (self.root/'selected_index.jsonl').write_text(json.dumps(self.row)+chr(10),encoding='utf-8')
 def reseal(self):self.hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in self.root.iterdir() if p.is_file()}
 def load(self,**kwargs):return load_sealed_warc_bundle(self.root,request=kwargs.get('request',self.req),trusted_sha256=kwargs.get('hashes',self.hashes))
 def test_verified_bytes_reach_same_gateway_without_automatic_registration(self):
  candidate,record,receipt=self.load();empty=TemporalGateway(self.req,[])
  self.assertIsNone(empty.admit(candidate)[0]);fact,error=TemporalGateway(self.req,[record]).admit(candidate)
  self.assertIsNone(error);self.assertIsNotNone(fact)
  self.assertEqual(receipt['bundle_input_sha256'],self.hashes)
  for flag in ['transport_independently_authenticated','model_input_released','ledger_registration_allowed','semantic_claim_truth_certified']:
   self.assertFalse(receipt[flag])
 def test_changed_bytes_fail_under_original_operator_seal(self):
  for name in ['manifest.json','selected_index.jsonl','record.gz']:
   path=self.root/name;old=path.read_bytes();path.write_bytes(old+b'x')
   with self.subTest(name=name),self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load()
   path.write_bytes(old)
 def test_identity_and_cutoff_must_match_even_with_valid_hashes(self):
  for req in [replace(self.req,company=CompanySeed('OTHER','Example Co','exampleco.com')),
              replace(self.req,as_of=self.req.as_of+timedelta(days=1))]:
   with self.subTest(req=req.company.company_id),self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load(request=req)
 def test_new_seal_does_not_bypass_warc_integrity(self):
  p=self.root/'record.gz';raw=bytearray(p.read_bytes());raw[-5]^=1;p.write_bytes(raw);self.reseal()
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load()
 def test_extra_seal_paths_and_unbounded_manifest_keys_rejected(self):
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load(hashes=dict(self.hashes,extra='0'*64))
  self.manifest['body_file']='outside.gz';self.write_metadata();self.reseal()
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load()
 def test_duplicate_manifest_keys_rejected_after_hash_check(self):
  p=self.root/'manifest.json';p.write_text('{"company":{},"company":{}}',encoding='utf-8');self.reseal()
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load()
 def test_symlink_file_rejected_even_when_hash_matches(self):
  p=self.root/'record.gz';outside=self.root.parent/(self.root.name+'-body');outside.write_bytes(p.read_bytes());self.addCleanup(lambda:outside.unlink(missing_ok=True));p.unlink()
  try:p.symlink_to(outside)
  except OSError:self.skipTest('symlink privilege unavailable')
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load()
 def test_bound_exceeded_before_any_parse(self):
  p=self.root/'manifest.json';p.write_bytes(b' '*65537);self.reseal()
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):self.load()

 def execute_bootstrap(self,folder_name='run',backend_factory=None,**changes):
  from datetime import datetime,timezone
  from closed_loop.discovery_runner import execute_discovery_run
  from closed_loop.native_fixture import NativeFixtureBackend
  from test_discovered_research import FakeDiscoveryAgent,discovery_result
  req=replace(self.req,deadline=datetime.now(timezone.utc)+timedelta(seconds=120),
   max_model_calls=24,max_search_calls=12,max_research_passes=1)
  backend=NativeFixtureBackend();self.backend=backend;self.run_request=req
  class NoHTTP:
   def get(*args,**kwargs):raise AssertionError('No unselected HTTP allowed')
  args=dict(request=req,output_dir=self.root/folder_name,
   backend_factory=backend_factory or (lambda budget,root:backend),
   discovery_factory=lambda task,budget,root:FakeDiscoveryAgent(req,budget,discovery_result()),
   http_client=NoHTTP(),approved=True,check_argument_support=False,
   sealed_warc_bundle=dict(bundle_dir=str(self.root),trusted_sha256=dict(self.hashes)))
  args.update(changes);return execute_discovery_run(**args)
 def install_hint_fixture(self,extra=b''):
  from test_commoncrawl_record import HTML
  html=HTML.replace(b'</body>',b'<a href="/team">Team</a>'+extra+b'</body>')
  pointer,response,_=fixture(html=html)
  self.row.update(digest=pointer.digest_sha1_base32,length=str(pointer.length))
  self.manifest['response_headers']=response.headers
  (self.root/'record.gz').write_bytes(response.body);self.write_metadata();self.reseal()
 def test_linked_repository_optin_reaches_formal_runtime_without_general_alias(self):
  from test_archived_repository import RepositoryHTTP,URL
  from test_discovered_research import FakeDiscoveryAgent,discovery_result
  self.install_hint_fixture(('<a href="'+URL+'">Community repository</a>').encode())
  http=RepositoryHTTP()
  discovery=lambda t,b,p:FakeDiscoveryAgent(self.run_request,b,discovery_result([URL]))
  default=self.execute_bootstrap('default_repo_disabled',discovery_factory=discovery)
  self.assertEqual(len(default['admitted_fact_ids']),1);self.assertEqual(default['direct_source_http_attempts'],0)
  enabled=self.execute_bootstrap('repo_enabled',http_client=http,discovery_factory=discovery,verify_linked_repositories=True)
  self.assertEqual(enabled['status'],'DISCOVERY_RUNTIME_EXECUTED',enabled)
  self.assertEqual(len(enabled['admitted_fact_ids']),2)
  self.assertEqual(enabled['direct_source_http_attempts'],2)
  self.assertEqual(enabled['decision'],'MORE_DILIGENCE')
  receipts=json.loads((self.root/'repo_enabled/linked_repository_receipts.json').read_text(encoding='utf-8'))
  self.assertEqual(receipts[0]['source_scope'],'ASSOCIATED_REPOSITORY_CONTEXT_ONLY')
  self.assertEqual(receipts[0]['ownership'],'UNKNOWN');self.assertEqual(receipts[0]['independent_adoption'],'UNKNOWN')
  plan=json.loads((self.root/'repo_enabled/plan.json').read_text(encoding='utf-8'))
  self.assertEqual(plan['linked_repository_targets'],[URL]);self.assertEqual(plan['domain_anchors'][self.req.company.company_id],self.req.company.domain)

 def test_first_lead_receives_source_bound_bootstrap_paths_without_http(self):
  from closed_loop.native_fixture import NativeFixtureBackend
  from closed_loop.model_lead import LeadPlanOutput
  self.install_hint_fixture();seen=[]
  class CaptureBackend(NativeFixtureBackend):
   def generate(inner,schema,messages,temperature):
    if schema is LeadPlanOutput:seen.append(json.loads(messages[-1].content)['historical_link_hints'])
    return super().generate(schema,messages,temperature)
  result=self.execute_bootstrap(backend_factory=lambda b,p:CaptureBackend())
  self.assertEqual(result['direct_source_http_attempts'],0)
  self.assertEqual(len(seen[0]),1);self.assertEqual(seen[0][0]['path'],'/team')
  self.assertFalse(seen[0][0]['target_content_verified'])
  receipt=json.loads((self.root/'run/sealed_warc_receipt.json').read_text(encoding='utf-8'))
  self.assertEqual(seen[0][0]['found_in_source_id'],receipt['observed_link_hints'][0]['found_in_source_id'])
 def test_unsafe_hint_is_omitted_without_rejecting_verified_context(self):
  self.install_hint_fixture(b'<a href="/%2e%2e/private">Unsafe</a>')
  result=self.execute_bootstrap()
  self.assertEqual(len(result['admitted_fact_ids']),1)
  plan=json.loads((self.root/'run/plan.json').read_text(encoding='utf-8'))
  self.assertEqual(plan['bootstrap_observed_link_hint_count'],1)
  self.assertEqual(plan['bootstrap_rejected_link_hint_count'],1)
 def test_bootstrap_hints_do_not_reread_files_after_backend_construction(self):
  from closed_loop.native_fixture import NativeFixtureBackend
  from closed_loop.model_lead import LeadPlanOutput
  self.install_hint_fixture();seen=[]
  class CaptureBackend(NativeFixtureBackend):
   def generate(inner,schema,messages,temperature):
    if schema is LeadPlanOutput:seen.append(json.loads(messages[-1].content)['historical_link_hints'])
    return super().generate(schema,messages,temperature)
  def backend(budget,root):
   (self.root/'record.gz').write_bytes(b'invalid after trusted one-time load')
   return CaptureBackend()
  result=self.execute_bootstrap(backend_factory=backend)
  self.assertEqual(len(result['admitted_fact_ids']),1);self.assertEqual(seen[0][0]['path'],'/team')

 def test_formal_runner_lead_receives_bootstrap_before_discovery(self):
  value=self.execute_bootstrap()
  self.assertEqual(value['status'],'DISCOVERY_RUNTIME_EXECUTED')
  self.assertEqual(value['decision'],'MORE_DILIGENCE')
  self.assertEqual(value['direct_source_http_attempts'],0)
  self.assertEqual(len(self.backend.calls[0]['fact_ids']),1)
  self.assertEqual(value['admitted_fact_ids'],self.backend.calls[0]['fact_ids'])
  self.assertEqual(value['sealed_warc_bootstrap_fact_ids'],value['admitted_fact_ids'])
  proposal=json.loads((self.root/'run/proposal.json').read_text(encoding='utf-8'))
  self.assertEqual(proposal['trace'][1]['event'],'INITIAL_SOURCES_ADMITTED')
 def test_invalid_seal_rejected_before_backend_or_output_creation(self):
  from unittest.mock import Mock
  backend=Mock();p=self.root/'record.gz';p.write_bytes(p.read_bytes()+b'x')
  with self.assertRaisesRegex(ValueError,'INVALID_SEALED_WARC_BUNDLE'):
   self.execute_bootstrap(backend_factory=backend)
  backend.assert_not_called();self.assertFalse((self.root/'run').exists())
 def test_bundle_hashes_enter_run_fingerprint_without_changing_fact_identity(self):
  first=self.execute_bootstrap('first');a=json.loads((self.root/'first/plan.json').read_text(encoding='utf-8'))
  self.manifest['acquisition_note']='A different operator receipt note, same invented WARC.'
  self.write_metadata();self.hashes={name:hashlib.sha256((self.root/name).read_bytes()).hexdigest()
   for name in ['manifest.json','selected_index.jsonl','record.gz']}
  second=self.execute_bootstrap('second');b=json.loads((self.root/'second/plan.json').read_text(encoding='utf-8'))
  self.assertNotEqual(a['fingerprint'],b['fingerprint'])
  self.assertEqual(first['admitted_fact_ids'],second['admitted_fact_ids'])
 def test_config_is_pure_explicit_and_changes_only_opt_in_prompt_identity(self):
  from closed_loop.discovery_workflow import _parse_config
  from test_discovery_workflow import config
  cfg=config();base,_=_parse_config(cfg);cfg['sealed_warc_bundle']=None
  disabled,_=_parse_config(cfg);self.assertEqual(base.prompt_version,disabled.prompt_version)
  cfg['sealed_warc_bundle']=dict(bundle_dir='not-read-during-parse',trusted_sha256=dict(self.hashes))
  enabled,extra=_parse_config(cfg);self.assertNotEqual(base.prompt_version,enabled.prompt_version)
  self.assertEqual(extra['sealed_warc_bundle']['bundle_dir'],'not-read-during-parse')
 def test_bad_bundle_config_fails_before_authentication(self):
  from closed_loop import discovery_workflow as cli
  from test_discovery_workflow import config
  from unittest.mock import patch
  import io
  from contextlib import redirect_stdout
  cfg=config();cfg['sealed_warc_bundle']=dict(bundle_dir=True,trusted_sha256=dict(self.hashes))
  path=self.root/'command.json';path.write_text(json.dumps(cfg),encoding='utf-8')
  with patch.object(cli,'_verify_subscription_auth') as auth,redirect_stdout(io.StringIO()):
   code=cli.main(['--config',str(path),'--output-dir',str(self.root/'output'),'--approve-cli'])
  self.assertEqual(code,1);auth.assert_not_called();self.assertFalse((self.root/'output').exists())

 def test_bootstrap_run_can_be_exported_for_separate_final_review(self):
  from closed_loop.saved_analysis_review import review_saved_run
  self.execute_bootstrap()
  value=review_saved_run(self.root/'run',self.root/'separate-review')
  self.assertEqual(value['acceptance']['decision'],'MORE_DILIGENCE')
  self.assertFalse(value['review_supplied']);self.assertFalse(value['semantic_support_certified'])
  self.assertEqual(value['model_calls'],0);self.assertEqual(value['network_calls'],0)


if __name__=='__main__':unittest.main()
