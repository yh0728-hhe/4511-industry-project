"""Invented private capture fixtures; zero model/network/billing operations."""
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from closed_loop.contracts import digest

SCRIPT=Path(__file__).parents[1]/'scripts/experiments/audit_equal_allowance_usage.py'
spec=importlib.util.spec_from_file_location('equal_usage_audit',SCRIPT)
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


class EqualUsageAuditTests(unittest.TestCase):
 def setUp(self):
  self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)/'pair';self.root.mkdir();self.seal=Path(self.temp.name)/'seal.json'
  self.plan=dict(mode='EQUAL_ALLOWANCE_FIXED_EVIDENCE_NOT_QUALITY_VALIDATION',arm_order=['single_analyst','committee'],per_arm_calls=12,max_total_model_calls=24,model='fixture-model',evidence_sha256='e'*64)
  self.plan['fingerprint']=digest(json.dumps(self.plan,sort_keys=True))
  self.result=dict(status='EQUAL_ALLOWANCE_EXECUTION_RECORDED_NOT_A_QUALITY_RESULT',plan_fingerprint=self.plan['fingerprint'],model_reservations=2,max_total_model_calls=24,arms=[])
  self.events={}
  for name in self.plan['arm_order']:
   parent=self.root/name;wire=parent/'wire';wire.mkdir(parents=True);stdin=b'system: synthetic public context';(wire/'call_001.stdin').write_bytes(stdin)
   usage=dict(input_tokens=2,output_tokens=7,cache_creation_input_tokens=10,cache_read_input_tokens=0)
   start=dict(status='DISPATCHING',process_count=1,attempt_id=name,prompt_hash=audit.sha(stdin),model_id='fixture-model',output_format='stream-json')
   failed=name=='single_analyst';end=dict(start,status='PROCESS_TIMEOUT' if failed else 'SUCCEEDED',actual_usage='UNKNOWN' if failed else usage)
   self.events[name]=[start,end];self.write_journal(name)
   event=dict(type='thinking_tokens',thinking_tokens=999) if failed else dict(type='result',is_error=False,usage=usage)
   (wire/'call_001.stdout').write_text(json.dumps(event)+chr(10),encoding='utf-8')
   self.result['arms'].append(dict(arm=name,status='STOPPED_NO_RETRY' if failed else 'EXECUTED_REVIEW_PENDING',model_reservations=1,cli_process_attempts=1,evidence_sha256='e'*64))
  self.write_result();(self.root/'plan.json').write_text(json.dumps(self.plan),encoding='utf-8');self.reseal()
 def write_journal(self,name):
  (self.root/name/'dispatch.jsonl').write_text(chr(10).join(json.dumps(x) for x in self.events[name])+chr(10),encoding='utf-8')
 def write_result(self):(self.root/'result.json').write_text(json.dumps(self.result),encoding='utf-8')
 def reseal(self):
  if self.seal.exists():self.seal.unlink()
  audit.seal_inputs(self.root,self.seal)
 def run_audit(self):return audit.audit(self.root,self.seal)
 def test_failed_arm_remains_present_and_unknown_usage_is_not_zero(self):
  value=self.run_audit();first,second=value['arms']
  self.assertEqual(first['run_status'],'STOPPED_NO_RETRY');self.assertIsNone(first['reported_counter_sums']['output_tokens'])
  self.assertEqual(first['counter_coverage']['output_tokens'],0);self.assertEqual(second['reported_counter_sums']['output_tokens'],7)
  self.assertEqual(value['amount_charged'],'UNKNOWN');self.assertFalse(value['predictive_accuracy_evaluated'])
 def test_partially_known_counters_are_subtotals_not_whole_arm_totals(self):
  start=dict(self.events['committee'][0],process_count=2,attempt_id='committee-2')
  end=dict(start,status='PROCESS_TIMEOUT',actual_usage='UNKNOWN');self.events['committee'] += [start,end]
  self.write_journal('committee');wire=self.root/'committee/wire'
  (wire/'call_002.stdin').write_bytes((wire/'call_001.stdin').read_bytes())
  (wire/'call_002.stdout').write_text(json.dumps(dict(type='thinking_tokens',thinking_tokens=5000)),encoding='utf-8')
  self.result['arms'][1].update(status='STOPPED_NO_RETRY',model_reservations=2,cli_process_attempts=2)
  self.result['model_reservations']=3;self.write_result();self.reseal();arm=self.run_audit()['arms'][1]
  self.assertEqual(arm['counter_coverage']['output_tokens'],1);self.assertIsNone(arm['reported_counter_sums']['output_tokens'])
  self.assertEqual(arm['known_counter_subtotals']['output_tokens'],7)
 def test_missing_cache_counter_is_unknown_even_when_other_counters_reconcile(self):
  usage=self.events['committee'][1]['actual_usage'];del usage['cache_read_input_tokens'];self.write_journal('committee')
  p=self.root/'committee/wire/call_001.stdout';p.write_text(json.dumps(dict(type='result',is_error=False,usage=usage)),encoding='utf-8');self.reseal()
  arm=self.run_audit()['arms'][1];self.assertIsNone(arm['reported_counter_sums']['cache_read_input_tokens'])
  self.assertEqual(arm['reported_counter_sums']['output_tokens'],7)
 def test_not_run_arm_is_retained_without_a_fake_success_or_usage_zero(self):
  import shutil
  old=self.root;self.root=old.parent/'notrun_pair';self.root.mkdir()
  shutil.copytree(old/'single_analyst',self.root/'single_analyst')
  (self.root/'plan.json').write_bytes((old/'plan.json').read_bytes())
  self.result['arms'][1].update(status='NOT_RUN_GLOBAL_STOP',model_reservations=0,cli_process_attempts=None)
  self.result['model_reservations']=1;self.write_result();self.reseal();arm=self.run_audit()['arms'][1]
  self.assertEqual(arm['run_status'],'NOT_RUN_GLOBAL_STOP');self.assertEqual(arm['observed_dispatch_intents'],0)
  self.assertIsNone(arm['reported_counter_sums']['output_tokens'])
 def test_changed_capture_rejected_before_counter_admission(self):
  p=self.root/'committee/wire/call_001.stdout';p.write_bytes(p.read_bytes()+b'changed')
  with self.assertRaisesRegex(ValueError,'SEALED_CAPTURE_MISMATCH'):self.run_audit()
 def test_journal_counter_conflict_is_not_summed(self):
  self.events['committee'][1]['actual_usage']['output_tokens']=8;self.write_journal('committee');self.reseal()
  with self.assertRaisesRegex(ValueError,'REPORTED_USAGE_MISSING_OR_CONFLICTING'):self.run_audit()
 def test_duplicate_terminal_record_cannot_double_count(self):
  self.events['committee'].append(dict(self.events['committee'][1]));self.write_journal('committee');self.reseal()
  with self.assertRaisesRegex(ValueError,'UNRECONCILED_DISPATCH_JOURNAL'):self.run_audit()
 def test_prompt_mismatch_rejected_even_under_new_local_seal(self):
  (self.root/'committee/wire/call_001.stdin').write_bytes(b'changed synthetic input');self.reseal()
  with self.assertRaisesRegex(ValueError,'PROMPT_HASH_MISMATCH'):self.run_audit()
 def test_single_arm_snapshot_cannot_be_sealed_as_finished_pair(self):
  self.result['arms']=self.result['arms'][:1];self.result['model_reservations']=1;self.write_result()
  with self.assertRaisesRegex(ValueError,'TWO_TERMINAL_ARMS_REQUIRED'):self.reseal()
 def test_success_without_provider_usage_stays_unknown(self):
  self.events['committee'][1]['actual_usage']='UNKNOWN';self.write_journal('committee')
  (self.root/'committee/wire/call_001.stdout').write_text(json.dumps(dict(type='result',is_error=False))+chr(10),encoding='utf-8');self.reseal()
  self.assertIsNone(self.run_audit()['arms'][1]['reported_counter_sums']['output_tokens'])
 def test_boolean_attempt_count_is_not_one_dispatch(self):
  self.result['arms'][1]['cli_process_attempts']=True;self.write_result();self.reseal()
  with self.assertRaisesRegex(ValueError,'CLI_ATTEMPT_COUNT_MISMATCH'):self.run_audit()
 def test_zero_reported_calls_cannot_hide_existing_wire_capture(self):
  self.result['arms'][0]['model_reservations']=0;self.result['model_reservations']=1;self.write_result()
  with self.assertRaisesRegex(ValueError,'UNRECONCILED_WIRE_CALL'):self.reseal()
 def test_executed_arm_cannot_hide_failed_terminal_status(self):
  self.result['arms'][0]['status']='EXECUTED_REVIEW_PENDING';self.write_result();self.reseal()
  with self.assertRaisesRegex(ValueError,'EXECUTED_ARM_WITH_FAILED_DISPATCH'):self.run_audit()


 def test_unknown_terminal_status_is_not_a_recorded_failure(self):
  self.events['single_analyst'][1]['status']='UNRECOGNIZED_STATUS';self.write_journal('single_analyst');self.reseal()
  with self.assertRaisesRegex(ValueError,'UNKNOWN_TERMINAL_DISPATCH_STATUS'):self.run_audit()
 def test_unknown_output_mode_is_rejected_even_for_failed_call(self):
  self.events['single_analyst'][0]['output_format']='made-up';self.write_journal('single_analyst');self.reseal()
  with self.assertRaisesRegex(ValueError,'UNKNOWN_OUTPUT_FORMAT'):self.run_audit()


 def add_second_success(self):
  import copy
  start=copy.deepcopy(self.events['committee'][0]);start.update(process_count=2,attempt_id='committee-2')
  end=copy.deepcopy(self.events['committee'][1]);end.update(process_count=2,attempt_id='committee-2')
  self.events['committee'] += [start,end]
  wire=self.root/'committee/wire'
  for suffix in ('stdin','stdout'):(wire/('call_002.'+suffix)).write_bytes((wire/('call_001.'+suffix)).read_bytes())
  self.result['arms'][1].update(model_reservations=2,cli_process_attempts=2);self.result['model_reservations']=3
  self.write_journal('committee');self.write_result();self.reseal()
 def test_identical_contents_with_distinct_intents_are_not_deduplicated(self):
  self.add_second_success();value=self.run_audit()
  self.assertEqual(value['arms'][1]['reported_counter_sums']['output_tokens'],14)
  self.assertFalse(value['independently_authenticated_billing'])
 def test_terminal_before_dispatch_is_not_a_valid_serial_journal(self):
  self.events['single_analyst'].reverse();self.write_journal('single_analyst');self.reseal()
  with self.assertRaisesRegex(ValueError,'NON_SERIAL_DISPATCH_JOURNAL'):self.run_audit()
 def test_overlapping_starts_are_not_a_valid_serial_backend_history(self):
  self.add_second_success();rows=self.events['committee'];self.events['committee']=[rows[0],rows[2],rows[1],rows[3]]
  self.write_journal('committee');self.reseal()
  with self.assertRaisesRegex(ValueError,'NON_SERIAL_DISPATCH_JOURNAL'):self.run_audit()
 def test_swapped_terminals_do_not_match_the_current_attempt(self):
  self.add_second_success();rows=self.events['committee'];self.events['committee']=[rows[0],rows[3],rows[2],rows[1]]
  self.write_journal('committee');self.reseal()
  with self.assertRaisesRegex(ValueError,'NON_SERIAL_DISPATCH_JOURNAL'):self.run_audit()


if __name__=='__main__':unittest.main()
