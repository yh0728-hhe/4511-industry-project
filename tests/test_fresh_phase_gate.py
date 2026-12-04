import copy,json,tempfile,unittest
from pathlib import Path
from closed_loop.fresh_phase_gate import approved_fresh_phase,PROPOSAL,ROSTER,AUTHORIZATION
from closed_loop.automated_review_gate import BASE
from closed_loop.quality_dispatch_gate import canonical_sha,LedgerError

class FreshPhaseTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name);source=Path(__file__).resolve().parents[1]
  folder=self.root/BASE;folder.mkdir(parents=True)
  for name in ['protocol.json','protocol_freeze.json','protocol_automated_v2.json','protocol_automated_v2_freeze.json','protocol_saved_report_v3.json','protocol_public_reference_v4.json','protocol_public_nli_v5.json','protocol_public_nli_v5_freeze.json','case_manifest.json','fresh_retest_phase_budget_proposal_20261202.json','fresh_retest_case_manifest_20261202.json','shared_budget_progress_20261202_public_nli.json']:
   (folder/name).write_bytes((source/BASE/name).read_bytes())
  self.cp=self.read(BASE+'shared_budget_progress_20261202_public_nli.json');path=self.root/self.cp['ledger_relative_path'];path.parent.mkdir(parents=True);path.write_bytes(''.join(json.dumps(e,sort_keys=True)+'\r\n' for e in self.cp['events']).encode())
  self.parent=self.read(BASE+'protocol_public_nli_v5.json');res=copy.deepcopy(self.parent['resources'])
  res.update(max_evaluation_outer_cli_total=72,max_new_source_http_total=20,allocation_ceiling=dict(held_out_fixed_evidence_pairs=44,evaluator_items_batched=28,managed_retrieval_discovery=0),per_pair_max_outer_cli=16)
  self.protocol=dict(protocol_id='SYNTHETIC-FRESH-PHASE-TEST-ONLY',proposal_sha256=canonical_sha(self.read(PROPOSAL)),case_manifest_sha256=canonical_sha(self.read(ROSTER)),parent_protocol=dict(path=BASE+'protocol_public_nli_v5.json',canonical_sha256=canonical_sha(self.parent)),historical_cutoff=self.read(BASE+'protocol_automated_v2.json')['historical_cutoff'],acceptance=self.read(BASE+'protocol_automated_v2.json')['acceptance'],metrics=self.read(BASE+'protocol_automated_v2.json')['metrics'],questions=self.read(BASE+'protocol_automated_v2.json')['questions'],reference_requirements=self.read(BASE+'protocol_automated_v2.json')['cases']['reference_requirements'],resources=res,required_progress_checkpoint=dict(path=BASE+'shared_budget_progress_20261202_public_nli.json',canonical_sha256=canonical_sha(self.cp)))
  self.pp=BASE+'synthetic_protocol.json';self.fp=BASE+'synthetic_freeze.json';self.freeze()
  self.approval=dict(status='EXPLICIT_USER_APPROVAL',proposal_sha256=canonical_sha(self.read(PROPOSAL)),case_manifest_sha256=canonical_sha(self.read(ROSTER)),destination='EXISTING_CLAUDE_SUBSCRIPTION',caps=dict(outer_CLI=72,source_HTTP=20),allow_new_report_crosscheck=True,exclude_legacy_reports=True,exclude_source_code_Y_credentials=True,user_approval_quote='Synthetic fixture consent only, never a real user authorization.',source_user_message_id='synthetic-fixture-only')
 def read(self,p):return json.loads((self.root/p).read_text(encoding='utf-8'))
 def write(self,p,v):(self.root/p).write_text(json.dumps(v),encoding='utf-8')
 def freeze(self):
  self.write(self.pp,self.protocol);self.write(self.fp,dict(protocol_id=self.protocol['protocol_id'],canonical_sha256=canonical_sha(self.protocol),original_case_manifest_sha256=canonical_sha(self.read(BASE+'case_manifest.json'))))
 def verify(self):return approved_fresh_phase(self.root,self.pp,self.fp)
 def approve_fixture(self):self.write(AUTHORIZATION,self.approval)
 def test_missing_real_approval_blocks_before_any_change(self):
  ledger=self.root/self.cp['ledger_relative_path'];before=ledger.read_bytes()
  with self.assertRaisesRegex(PermissionError,'EXPLICIT_FRESH_PHASE_APPROVAL_REQUIRED'):self.verify()
  self.assertEqual(ledger.read_bytes(),before)
 def test_scope_flags_and_strict_caps_required(self):
  for mutation,error in [(lambda a:a.update(exclude_legacy_reports=False),PermissionError),(lambda a:a['caps'].update(outer_CLI=True),LedgerError),(lambda a:a.update(proposal_sha256='wrong'),PermissionError),(lambda a:a.update(user_approval_quote=''),PermissionError)]:
   self.approval=copy.deepcopy(self.approval);saved=copy.deepcopy(self.approval);mutation(self.approval);self.approve_fixture()
   with self.assertRaises(error):self.verify()
   self.approval=saved
 def test_approved_limits_preserve_all_charges_and_allow_only_prospective_growth(self):
  self.approve_fixture();_,ledger=self.verify();self.assertEqual(ledger.usage()['total_cli'],24)
  for cid in ['marr-labs','drymerge']:
   unit='pair|'+cid+'|synthetic-fresh-test';ledger.start(unit,'pair',16);ledger.end(unit,16,0,'COMPLETED')
  _,again=self.verify();self.assertEqual(again.usage()['total_cli'],56);self.assertEqual(again.limits.total,72);self.assertEqual(again.limits.http,20)
 def test_refreezing_weaker_acceptance_or_shifted_cutoff_rejected(self):
  self.approve_fixture();original=copy.deepcopy(self.protocol)
  for mutate in [lambda p:p['acceptance'].update(support_rate_min=.1),lambda p:p.update(historical_cutoff='2025-04-04T23:59:59+00:00')]:
   self.protocol=copy.deepcopy(original);mutate(self.protocol);self.freeze()
   with self.assertRaises(ValueError):self.verify()
 def test_refreezing_easier_questions_or_metrics_is_not_a_budget_amendment(self):
  self.approve_fixture();original=copy.deepcopy(self.protocol)
  for mutate in [lambda p:p['metrics'].update(claim_unit='Whole report'),lambda p:p['questions'].pop(),lambda p:p['reference_requirements'].clear()]:
   self.protocol=copy.deepcopy(original);mutate(self.protocol);self.freeze()
   with self.assertRaisesRegex(ValueError,'FRESH_METRICS_OR_REFERENCE_SCOPE_CHANGED'):self.verify()
 def test_existing_ledger_cannot_be_replaced_or_unit_resumed(self):
  self.approve_fixture();_,ledger=self.verify();ledger.start('pair|synthetic|unfinished','pair',1)
  with self.assertRaisesRegex(LedgerError,'FRESH_LEDGER_NOT_READY'):self.verify()
  ledger.path.write_bytes(b'')
  with self.assertRaises(ValueError):self.verify()
 def test_old_parent_and_changed_roster_rejected(self):
  self.approve_fixture();original=copy.deepcopy(self.protocol)
  self.protocol['parent_protocol']=self.parent['parent_protocol'];self.freeze()
  with self.assertRaisesRegex(ValueError,'FRESH_PARENT_NOT_CURRENT_PHASE'):self.verify()
  self.protocol=original;self.freeze();roster=self.read(ROSTER);roster['cases'][0]['company_ref']='resonance';self.write(ROSTER,roster)
  with self.assertRaises(PermissionError):self.verify()

if __name__=='__main__':unittest.main()
