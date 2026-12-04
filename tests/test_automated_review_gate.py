import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from closed_loop.automated_review_gate import verified_campaign, BASE
from closed_loop.quality_dispatch_gate import canonical_sha

class CampaignGateTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.base=self.root/BASE
        self.base.mkdir(parents=True)
        original=Path(__file__).resolve().parents[1]
        for name in ("protocol.json","case_manifest.json","protocol_automated_v2.json","protocol_automated_v2_freeze.json","shared_budget_checkpoint_20261202.json"):
            (self.base/name).write_bytes((original/BASE/name).read_bytes())
        self.cp=self.read("shared_budget_checkpoint_20261202.json")
        self.ledger=self.root/self.cp["ledger_relative_path"]
        self.ledger.parent.mkdir(parents=True)
        data="".join(json.dumps(e,sort_keys=True)+"\r\n" for e in self.cp["events"]).encode()
        self.assertEqual(hashlib.sha256(data).hexdigest(),self.cp["ledger_prefix_sha256"])
        self.ledger.write_bytes(data)
    def read(self,n): return json.loads((self.base/n).read_text())
    def test_real_bindings_and_usage_preserved(self):
        p, ledger=verified_campaign(self.root)
        self.assertEqual(ledger.usage()["http"],7)
        self.assertEqual(ledger.limits.total,48)
        self.assertEqual(ledger.limits.alloc["evaluator"],6)
    def test_missing_ledger_not_recreated(self):
        self.ledger.unlink()
        with self.assertRaisesRegex(ValueError,"MISSING_NO_RESET"): verified_campaign(self.root)
        self.assertFalse(self.ledger.exists())
    def test_changed_prefix_rejected(self):
        self.ledger.write_bytes(self.ledger.read_bytes().replace(b"COMPLETED",b"ABORTED__",1))
        with self.assertRaisesRegex(ValueError,"PREFIX_CHANGED"): verified_campaign(self.root)
    def test_empty_ledger_rejected(self):
        self.ledger.write_bytes(b"")
        with self.assertRaisesRegex(ValueError,"TRUNCATED"): verified_campaign(self.root)
    def test_append_and_reopen_preserve_usage(self):
        _, ledger=verified_campaign(self.root)
        ledger.start("evaluator|dev|v2","evaluator",2)
        with self.assertRaisesRegex(Exception,"UNFINISHED"): verified_campaign(self.root)
        ledger.end("evaluator|dev|v2",2,0,"COMPLETED")
        _, reopened=verified_campaign(self.root)
        self.assertEqual(reopened.usage()["total_cli"],2)
        self.assertEqual(reopened.usage()["http"],7)
    def test_rule_edits_rejected(self):
        p=self.read("protocol_automated_v2.json")
        p["resources"]["max_evaluation_outer_cli_total"]=49
        (self.base/"protocol_automated_v2.json").write_text(json.dumps(p))
        with self.assertRaisesRegex(ValueError,"PROTOCOL_HASH_MISMATCH"): verified_campaign(self.root)

if __name__ == "__main__": unittest.main()
