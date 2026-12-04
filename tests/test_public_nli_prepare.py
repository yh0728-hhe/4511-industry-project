import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("prepare", Path(__file__).resolve().parents[1] / "scripts/experiments/public_nli_prepare_20261202.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

class SelectionTests(unittest.TestCase):
    def data(self):
        sources, rows = {}, []
        for n in range(7):
            sid = str(n)
            sources[sid] = {"task_type": "QA", "source_info": {"question": "question " + sid, "passages": "context " + sid}}
            for k in range(6):
                rows.append({"id": f"{n}-{k}", "source_id": sid, "split": "test", "quality": "good", "response": f"response {n} {k}", "labels": [] if k < 3 else [{"implicit_true": True}]})
        return rows, sources

    def test_balanced_isolated_and_deterministic(self):
        rows, sources = self.data()
        a, gold = m.select(rows, sources, {"0", "1"})
        self.assertEqual((a, gold), m.select(list(reversed(rows)), sources, {"0", "1"}))
        self.assertEqual(len(a), 4)
        self.assertEqual(len(gold), 16)
        self.assertFalse({b["source_id"] for b in a} & {"0", "1"})
        self.assertEqual(sum(g["expected_supported"] for g in gold), 8)
        for batch in a:
            self.assertEqual(set(batch), {"source_id", "question", "context", "responses"})
            self.assertTrue(all(set(r) == {"case_id", "response"} for r in batch["responses"]))
            self.assertEqual(sum(g["expected_supported"] for g in gold if g["source_id"] == batch["source_id"]), 2)

    def test_insufficient_groups_fail(self):
        rows, sources = self.data()
        with self.assertRaises(ValueError):
            m.select(rows, sources, {"0", "1", "2", "3"})

    def test_bounds_and_bad_labels_excluded(self):
        rows, sources = self.data()
        for row in rows:
            if row["source_id"] in {"0", "1", "2", "3"}:
                row["response"] = "x" * 1201
        with self.assertRaises(ValueError):
            m.select(rows, sources, set())

    def test_repeated_context_is_not_independent_source(self):
        rows, sources = self.data()
        for src in sources.values():
            src["source_info"] = {"question": "same", "passages": "same"}
        with self.assertRaises(ValueError):
            m.select(rows, sources, set())

if __name__ == "__main__":
    unittest.main()
