import copy, importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest
spec=importlib.util.spec_from_file_location("runner",Path(__file__).resolve().parents[1]/"scripts/run_public_nli_v5.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class RunnerTests(unittest.TestCase):
 def groups(self):
  return [dict(source_id=str(n),question="q"+str(n),context="c"+str(n),responses=[dict(case_id=f"{n}-{j}",response=f"text {n} {j}") for j in range(4)]) for n in range(4)]
 def test_input_labels_or_overlap_rejected(self):
  groups=self.groups();self.assertEqual(m.validate_inputs(groups,set()),groups)
  for edit in (lambda g:g[0].update(labels=[]),lambda g:g[0]["responses"][0].update(expected_supported=1),lambda g:g[1].update(source_id="0")):
   bad=copy.deepcopy(groups);edit(bad)
   with self.assertRaises(ValueError):m.validate_inputs(bad,set())
  with self.assertRaises(ValueError):m.validate_inputs(groups,{"0"})
 def test_exact_statement_order_and_binary(self):
  group=self.groups()[0]
  good=[SimpleNamespace(statement=r["response"],verdict=1,reason="supported") for r in group["responses"]]
  self.assertEqual(len(m.validate_verdicts(group,SimpleNamespace(statements=good))),4)
  with self.assertRaises(ValueError):m.validate_verdicts(group,SimpleNamespace(statements=list(reversed(good))))
  for value in (True,1.0,"1",2):
   bad=copy.deepcopy(good);bad[0].verdict=value
   with self.assertRaises(ValueError):m.validate_verdicts(group,SimpleNamespace(statements=bad))
 def test_empty_reason_missing_or_duplicate_rejected(self):
  group=self.groups()[0]
  good=[SimpleNamespace(statement=r["response"],verdict=0,reason="reason") for r in group["responses"]]
  for bad in (good[:3],[good[0]]*4):
   with self.assertRaises(ValueError):m.validate_verdicts(group,SimpleNamespace(statements=bad))
  good[0].reason=" "
  with self.assertRaises(ValueError):m.validate_verdicts(group,SimpleNamespace(statements=good))
if __name__=="__main__":unittest.main()
