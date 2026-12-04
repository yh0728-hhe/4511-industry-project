import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from closed_loop.revision_campaign import revision_campaign,require_report_transfer_approval,verify_progress_checkpoint
from closed_loop.automated_review_gate import BASE
from closed_loop.quality_dispatch_gate import canonical_sha

class RevisionCampaignTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        source=Path(__file__).resolve().parents[1]
        target=self.root/BASE;target.mkdir(parents=True)
        for name in ("protocol.json","protocol_freeze.json","protocol_automated_v2.json","case_manifest.json","protocol_saved_report_v3.json","protocol_saved_report_v3_freeze.json","shared_budget_progress_20261202_heldout.json"):
            (target/name).write_bytes((source/BASE/name).read_bytes())
        cp=json.loads((target/"shared_budget_progress_20261202_heldout.json").read_text())
        self.ledger=self.root/cp["ledger_relative_path"];self.ledger.parent.mkdir(parents=True)
        self.ledger.write_bytes("".join(json.dumps(e,sort_keys=True)+"\r\n" for e in cp["events"]).encode())
        self.pp=BASE+"protocol_saved_report_v3.json";self.fp=BASE+"protocol_saved_report_v3_freeze.json"
    def verify(self):return revision_campaign(self.root,self.pp,self.fp)
    def test_missing_explicit_report_approval_refuses(self):
        with self.assertRaisesRegex(PermissionError,"EXPLICIT_REPORT_TRANSFER_APPROVAL_REQUIRED"):
            require_report_transfer_approval(self.root,"a"*64)
    def test_report_approval_is_bound_to_exact_saved_report(self):
        path=self.root/BASE/"saved_report_transfer_authorization.json"
        payload=dict(status="EXPLICIT_USER_APPROVAL",report_sha256="a"*64,destination="EXISTING_CLAUDE_SUBSCRIPTION",max_calls=12,user_approval_quote="Synthetic approval for this fixture only.")
        path.write_text(json.dumps(payload))
        self.assertEqual(require_report_transfer_approval(self.root,"a"*64)["max_calls"],12)
        with self.assertRaisesRegex(PermissionError,"SCOPE_MISMATCH"):require_report_transfer_approval(self.root,"b"*64)
        payload["max_calls"]=True;path.write_text(json.dumps(payload))
        with self.assertRaises(PermissionError):require_report_transfer_approval(self.root,"a"*64)
    def prepare_public_progress(self):
        source=Path(__file__).resolve().parents[1]
        for name in ("protocol_public_reference_v4.json","protocol_public_reference_v4_freeze.json"):
            (self.root/BASE/name).write_bytes((source/BASE/name).read_bytes())
        _,ledger=revision_campaign(self.root,BASE+"protocol_public_reference_v4.json",BASE+"protocol_public_reference_v4_freeze.json")
        before=ledger.path.read_bytes()
        ledger.start("evaluator|synthetic-public-reference|v4","evaluator",2)
        ledger.end("evaluator|synthetic-public-reference|v4",2,0,"COMPLETED")
        raw=ledger.path.read_bytes()
        cp=dict(ledger_relative_path="results/scratch/workflow_20261130/quality_campaign_001/budget.jsonl",ledger_prefix_bytes=len(raw),ledger_prefix_sha256=hashlib.sha256(raw).hexdigest(),charged_cli_floor=20,charged_source_http_floor=7)
        rel=BASE+"synthetic_latest_checkpoint.json";(self.root/rel).write_text(json.dumps(cp))
        return ledger,before,dict(path=rel,canonical_sha256=canonical_sha(cp))
    def test_latest_checkpoint_refuses_rollback_to_valid_older_prefix(self):
        ledger,before,binding=self.prepare_public_progress()
        self.assertEqual(verify_progress_checkpoint(self.root,ledger,binding)["total_cli"],20)
        ledger.path.write_bytes(before)
        with self.assertRaisesRegex(ValueError,"LATEST_LEDGER_PREFIX_CHANGED"):
            verify_progress_checkpoint(self.root,ledger,binding)
    def test_full_private_audit_allowance_fits_without_budget_reset(self):
        ledger,_,binding=self.prepare_public_progress()
        for arm in ("synthetic-committee","synthetic-baseline"):
            ledger.start("evaluator|"+arm+"|v3","evaluator",6)
            ledger.end("evaluator|"+arm+"|v3",6,0,"COMPLETED")
        usage=verify_progress_checkpoint(self.root,ledger,binding)
        self.assertEqual(usage["total_cli"],32)
        self.assertEqual(usage["by_kind"]["evaluator"],20)
        self.assertEqual(usage["http"],7)
        self.assertEqual(ledger.ready_problems(),[])
        self.assertEqual(ledger.limits.total,48)
    def test_v5_real_checkpoint_preserves_new_calls_and_private_allowance(self):
        source=Path(__file__).resolve().parents[1]
        for name in ("protocol_public_reference_v4.json","protocol_public_reference_v4_freeze.json","protocol_public_nli_v5.json","protocol_public_nli_v5_freeze.json","shared_budget_progress_20261202_public_reference.json","shared_budget_progress_20261202_public_nli.json"):
            (self.root/BASE/name).write_bytes((source/BASE/name).read_bytes())
        cp=json.loads((self.root/BASE/"shared_budget_progress_20261202_public_nli.json").read_text())
        self.ledger.write_bytes("".join(json.dumps(e,sort_keys=True)+"\r\n" for e in cp["events"]).encode())
        _,ledger=revision_campaign(self.root,BASE+"protocol_public_nli_v5.json",BASE+"protocol_public_nli_v5_freeze.json")
        binding=dict(path=BASE+"shared_budget_progress_20261202_public_nli.json",canonical_sha256=canonical_sha(cp))
        self.assertEqual(verify_progress_checkpoint(self.root,ledger,binding)["total_cli"],24)
        self.assertEqual(ledger.limits.alloc["evaluator"]-ledger.usage()["by_kind"]["evaluator"],12)
        for arm in ("synthetic-committee-v5","synthetic-baseline-v5"):
            ledger.start("evaluator|"+arm+"|v3","evaluator",6)
            ledger.end("evaluator|"+arm+"|v3",6,0,"COMPLETED")
        self.assertEqual(ledger.usage()["total_cli"],36)
        self.assertEqual(ledger.ready_problems(),[])
        ledger.path.write_bytes(ledger.path.read_bytes()[:cp["ledger_prefix_bytes"]-1])
        with self.assertRaisesRegex(ValueError,"LATEST_LEDGER_PREFIX_CHANGED"):
            verify_progress_checkpoint(self.root,ledger,binding)
    def test_no_reset_and_actual_new_allocation(self):
        p,l=self.verify()
        self.assertEqual(l.usage()["total_cli"],18)
        self.assertEqual(l.usage()["http"],7)
        self.assertEqual(l.limits.total,48)
        self.assertEqual(l.limits.alloc["evaluator"],18)
    def test_missing_or_truncated_ledger_rejected(self):
        self.ledger.write_bytes(b"")
        with self.assertRaisesRegex(ValueError,"PREFIX_CHANGED"):self.verify()
        self.ledger.unlink()
        with self.assertRaisesRegex(ValueError,"MISSING_NO_RESET"):self.verify()
    def test_appends_respected_with_revised_limits(self):
        _,l=self.verify();l.start("evaluator|synthetic|v3","evaluator",1)
        with self.assertRaisesRegex(Exception,"UNFINISHED"):self.verify()
        l.end("evaluator|synthetic|v3",1,0,"COMPLETED")
        _,again=self.verify()
        self.assertEqual(again.usage()["total_cli"],19)
        self.assertEqual(again.usage()["by_kind"]["evaluator"],7)
    def test_parent_tamper_rejected(self):
        f=self.root/BASE/"protocol_automated_v2.json";f.write_text("{}")
        with self.assertRaisesRegex(ValueError,"PARENT_CHANGED"):self.verify()
    def test_even_refrozen_aggregate_expansion_rejected(self):
        f=self.root/self.pp;p=json.loads(f.read_text());p["resources"]["max_evaluation_outer_cli_total"]=49
        f.write_text(json.dumps(p))
        freeze=self.root/self.fp;o=json.loads(freeze.read_text());o["canonical_sha256"]=canonical_sha(p);freeze.write_text(json.dumps(o))
        with self.assertRaisesRegex(ValueError,"AGGREGATE_CAP_CHANGED"):self.verify()
if __name__=="__main__":unittest.main()
