import json,tempfile,unittest
from pathlib import Path
from closed_loop.project_spend import ProjectSpendLedger
from closed_loop.guards import BudgetStopped
class SpendTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.path=Path(self.temp.name)/'spend.jsonl';self.ledger=ProjectSpendLedger(self.path,'a'*64)
 def test_shared_providers_restart_and_failures_never_reset(self):
  self.ledger.reserve('one','openai',3_000_000)
  second=ProjectSpendLedger(self.path,'a'*64);second.reserve('two','other',2_000_000)
  second.record_usage('two',1)
  self.assertEqual(second.snapshot()['remaining_micro_usd'],0)
  with self.assertRaisesRegex(BudgetStopped,'USD5_CAP'):second.reserve('three','openai',1)
 def test_bad_numbers_do_not_write(self):
  for x in [-1,True,3.0,float('nan'),'3',None]:
   with self.assertRaises(ValueError):self.ledger.reserve('x','openai',x)
  self.assertFalse(self.path.exists())
 def test_overreservation_keeps_violation_and_blocks_next_call(self):
  self.ledger.reserve('one','openai',1)
  with self.assertRaisesRegex(BudgetStopped,'RESERVATION_EXCEEDED'):self.ledger.record_usage('one',2)
  self.assertEqual(self.ledger.snapshot()['violations'],['one'])
  with self.assertRaisesRegex(BudgetStopped,'PRIOR_VIOLATION'):self.ledger.reserve('two','openai',1)
 def test_corrupt_or_other_approval_blocks(self):
  self.ledger.reserve('one','openai',1)
  with self.assertRaisesRegex(BudgetStopped,'CORRUPT'):ProjectSpendLedger(self.path,'b'*64).snapshot()
  self.path.write_text('{bad\n',encoding='utf-8')
  with self.assertRaisesRegex(BudgetStopped,'CORRUPT'):self.ledger.snapshot()
 def test_no_retry_or_parallel_append(self):
  self.ledger.reserve('one','openai',1)
  with self.assertRaisesRegex(BudgetStopped,'DUPLICATE'):self.ledger.reserve('one','openai',1)
  self.path.with_suffix('.jsonl.lock').touch()
  with self.assertRaisesRegex(BudgetStopped,'SERIAL_LOCKED'):self.ledger.reserve('two','openai',1)
if __name__=='__main__':unittest.main()
