import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import closed_loop.development_reallocation_gate as gate
from closed_loop.quality_dispatch_gate import canonical_sha,Ledger,Limits,LedgerError

class DevelopmentReallocationTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        source=Path(__file__).resolve().parents[1];(self.root/gate.BASE).mkdir(parents=True)
        self.protocol=json.loads((source/gate.PARENT).read_text())
        checkpoint=json.loads((source/gate.BASE/'shared_budget_progress_20261203_drymerge_development.json').read_text())
        path=self.root/'synthetic_ledger.jsonl';path.write_text(''.join(json.dumps(e,sort_keys=True)+'\n' for e in checkpoint['events']),encoding='utf-8')
        self.ledger=Ledger(path,Limits(self.protocol['resources']));self.original=path.read_bytes()
        self.proposal=json.loads((source/gate.PROPOSAL).read_text())
        self.proposal['checkpoint']=dict(path=path.relative_to(self.root).as_posix(),bytes=len(self.original),sha256=hashlib.sha256(self.original).hexdigest(),charged_usage=self.ledger.usage())
        self.proposal['inputs']=[]
        for arm in ('single_analyst','committee'):
            path=self.root/arm/'PREPARATION_MANIFEST.json';path.parent.mkdir();path.write_text(json.dumps(dict(company_id='marr-labs',arm=arm)),encoding='utf-8')
            self.proposal['inputs'].append(dict(arm=arm,path=path.relative_to(self.root).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
        dest=self.root/'src/closed_loop';dest.mkdir(parents=True)
        for p in (source/'src/closed_loop').glob('*.py'):(dest/p.name).write_bytes(p.read_bytes())
        script=self.root/'scripts/run_marr_complete_review_development_20261203.py';script.parent.mkdir();script.write_bytes((source/'scripts/run_marr_complete_review_development_20261203.py').read_bytes())
        self.approval=dict(status='EXPLICIT_USER_APPROVAL',proposal_sha256='',destination='EXISTING_CLAUDE_SUBSCRIPTION',caps=dict(outer_CLI=72,source_HTTP=20),allocation=dict(pair=38,evaluator=34,retrieval=0),user_approval_quote='Synthetic fixture only, never real consent.',source_user_message_id='synthetic-fixture')
        self.refreeze()
    def write(self,path,value):(self.root/path).write_text(json.dumps(value),encoding='utf-8')
    def refreeze(self):
        self.write(gate.PROPOSAL,self.proposal);self.approval['proposal_sha256']=canonical_sha(self.proposal)
        self.write(gate.FREEZE,dict(status='FROZEN_CANDIDATE_NOT_EXECUTION_AUTHORIZATION',proposal_sha256=canonical_sha(self.proposal),code_sha256_lf=gate.execution_code_hashes(self.root)))
    def approve_fixture(self):self.write(gate.APPROVAL,self.approval)
    def verify(self):
        with patch.object(gate,'approved_fresh_phase',return_value=(self.protocol,self.ledger)),patch.object(gate,'verify_prepared',return_value=dict(status='SYNTHETIC_INPUT_VERIFIER')):
            return gate.approved_development_reallocation(self.root)
    def test_no_consent_blocks_before_parent_or_any_process(self):
        with patch.object(gate,'approved_fresh_phase',side_effect=AssertionError('Parent must not be consulted')),patch('subprocess.Popen',side_effect=AssertionError('No process')),patch('socket.socket.connect',side_effect=AssertionError('No network')):
            with self.assertRaisesRegex(PermissionError,'EXPLICIT_SIX_CALL'):gate.approved_development_reallocation(self.root)
        self.assertEqual(self.ledger.path.read_bytes(),self.original)
    def test_synthetic_approval_preserves_usage_changes_only_category_ceiling(self):
        self.approve_fixture();ctx=self.verify();self.assertEqual(ctx['ledger'].usage()['total_cli'],52);self.assertEqual(ctx['ledger'].limits.total,72);self.assertEqual(ctx['ledger'].limits.http,20)
        self.assertEqual(ctx['ledger'].limits.alloc,dict(pair=38,evaluator=34,retrieval=0));self.assertEqual(self.ledger.path.read_bytes(),self.original);self.assertEqual(self.ledger.limits.alloc['evaluator'],28)
    def test_wrong_binding_and_bool_cap_are_not_consent(self):
        self.approval['proposal_sha256']='wrong';self.approve_fixture()
        with self.assertRaises(PermissionError):self.verify()
        self.refreeze();self.approval['caps']['outer_CLI']=True;self.approve_fixture()
        with self.assertRaises(LedgerError):self.verify()
    def test_candidate_change_blocks_without_touching_ledger(self):
        self.approve_fixture();p=self.root/'src/closed_loop/development_review_execution.py';p.write_bytes(p.read_bytes()+b'\n# altered fixture\n')
        with self.assertRaisesRegex(ValueError,'CANDIDATE_CHANGED'):self.verify()
        self.assertEqual(self.ledger.path.read_bytes(),self.original)
    def test_refreezing_easier_rules_or_different_scope_is_rejected(self):
        original=copy.deepcopy(self.proposal)
        for change in (lambda p:p['unchanged_rules'].update(acceptance_sha256='weaker'),lambda p:p['case_scope'].update(independent_holdout=True),lambda p:p['new_run_ceiling'].update(outer_CLI=7)):
            self.proposal=copy.deepcopy(original);change(self.proposal);self.refreeze();self.approve_fixture()
            with self.assertRaises(ValueError):self.verify()
    def test_changed_source_manifest_or_prior_ledger_rejected(self):
        self.approve_fixture();p=self.root/self.proposal['inputs'][0]['path'];prior=p.read_bytes();p.write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError,'INPUT_CHANGED'):self.verify()
        p.write_bytes(prior);self.ledger.path.write_bytes(b'x'+self.original[1:])
        with self.assertRaisesRegex(ValueError,'LEDGER_PREFIX_CHANGED'):self.verify()

    def test_production_entrypoint_declines_before_live_auth_or_client(self):
        import importlib.util,contextlib,io
        path=Path(__file__).resolve().parents[1]/'scripts/run_marr_complete_review_development_20261203.py'
        spec=importlib.util.spec_from_file_location('synthetic_runner_import',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with patch.object(gate,'approved_development_reallocation',side_effect=PermissionError('Pending synthetic scope')),patch('subprocess.Popen',side_effect=AssertionError('No process')),patch('socket.socket.connect',side_effect=AssertionError('No network')),contextlib.redirect_stdout(io.StringIO()) as output:
            self.assertEqual(module.main(['--execute']),1)
        self.assertEqual(json.loads(output.getvalue())['model_calls'],0)

if __name__=='__main__':unittest.main()
