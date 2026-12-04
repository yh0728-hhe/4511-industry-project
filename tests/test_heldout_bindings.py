import json
from datetime import datetime,timezone,timedelta
from pathlib import Path
import tempfile
import unittest
from closed_loop.heldout_bindings import load_frozen_candidate,bound_sources,BASE,CANDIDATE_PATH
from closed_loop.quality_dispatch_gate import canonical_sha
import hashlib
from closed_loop.contracts import CompanySeed,RunRequest
from closed_loop.paired_evaluation import execute_no_evidence_pair

class HeldoutBindingsTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        original=Path(__file__).resolve().parents[1]
        self.candidate=json.loads((original/CANDIDATE_PATH).read_text())
        basefiles=["protocol.json","protocol_automated_v2.json","protocol_automated_v2_freeze.json","case_manifest.json","shared_budget_checkpoint_20261202.json","shared_budget_progress_20261202_reference.json","heldout_candidate_v2_20261202.json","heldout_candidate_v2_20261202_freeze.json"]
        files=[BASE+f for f in basefiles]+list(self.candidate["code_sha256"])
        for rel in files:
            target=self.root/rel;target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes((original/rel).read_bytes())
        self.candidate["code_sha256"]={rel:hashlib.sha256((self.root/rel).read_bytes()).hexdigest() for rel in self.candidate["code_sha256"]}
        # Synthetic receipts only: CI must never depend on ignored company artifacts.
        for cid,case in self.candidate["cases"].items():
            result={"company_ref":cid,"sources":[],"source_diagnostics":{"receipts":[]}}
            target=self.root/case["source_result_path"]
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_text(json.dumps(result),encoding="utf-8")
            case["source_result_sha256"]=hashlib.sha256(target.read_bytes()).hexdigest()
            case["admitted_source_count"]=0
        (self.root/CANDIDATE_PATH).write_text(json.dumps(self.candidate),encoding="utf-8")
        envelope=self.root/CANDIDATE_PATH.replace(".json","_freeze.json")
        envelope.write_text(json.dumps({"canonical_sha256":canonical_sha(self.candidate)}),encoding="utf-8")
        checkpoint=json.loads((self.root/BASE/"shared_budget_progress_20261202_reference.json").read_text())
        self.ledger=self.root/"results/scratch/workflow_20261130/quality_campaign_001/budget.jsonl"
        self.ledger.parent.mkdir(parents=True)
        self.ledger.write_bytes("".join(json.dumps(e,sort_keys=True)+"\r\n" for e in checkpoint["events"]).encode())
    def request(self):
        return RunRequest(CompanySeed("attunement","Attunement","attunement.ai"),"Historical evidence only",
            datetime(2024,4,4,23,59,59,tzinfo=timezone.utc),"NO_RETRIEVAL","test-model","test-prompt",
            datetime.now(timezone.utc)+timedelta(seconds=120),20,0,1,1)
    def test_new_checkpoint_preserves_failed_reservation(self):
        _,_,ledger=load_frozen_candidate(self.root)
        self.assertEqual(ledger.usage()["total_cli"],4)
        self.assertEqual(ledger.usage()["http"],7)
    def test_old_valid_prefix_cannot_erase_new_calls(self):
        cp=json.loads((self.root/BASE/"shared_budget_checkpoint_20261202.json").read_text())
        self.ledger.write_bytes(self.ledger.read_bytes()[:cp["ledger_prefix_bytes"]])
        with self.assertRaisesRegex(ValueError,"PROGRESS_LEDGER_RESET_OR_CHANGED"):load_frozen_candidate(self.root)
    def test_code_drift_blocks_execution(self):
        rel=next(iter(self.candidate["code_sha256"]))
        p=self.root/rel;p.write_bytes(p.read_bytes()+b"# changed")
        with self.assertRaisesRegex(ValueError,"CODE_CHANGED"):load_frozen_candidate(self.root)
    def test_changed_acquisition_record_rejected(self):
        case=self.candidate["cases"]["attunement"]
        p=self.root/case["source_result_path"];p.write_bytes(b"{}")
        with self.assertRaisesRegex(ValueError,"ACQUISITION_RESULT_CHANGED"):bound_sources(self.root,case,self.request())
    def test_empty_source_is_unknown_and_zero_inference_both_arms(self):
        pairs,sources=bound_sources(self.root,self.candidate["cases"]["attunement"],self.request())
        self.assertEqual((pairs,sources),((),[]))
        result=execute_no_evidence_pair(request=self.request(),output_dir=self.root/"pair",approved=True)
        self.assertEqual(result["cli_process_attempts"],0)
        self.assertEqual(result["logical_call_budget"]["used"]["model"],0)
        self.assertTrue(all(a["proposal"]["decision"]=="MORE_DILIGENCE" for a in result["arms"]))
        self.assertTrue(all(a["proposal"]["essential_gaps"]==["minimum_historical_evidence"] for a in result["arms"]))
if __name__=="__main__":unittest.main()
