"""Offline action-wire regression for a real observed invalid decision; no model call."""
import unittest
import json
from closed_loop.guards import BudgetStopped
from closed_loop.native_support import HumanMessage
from test_cli_backend import setup,FakeExecutor
from unittest.mock import patch
from closed_loop import agent_prompts
from typing import Literal
from closed_loop.openai_backend import schema_for,decode_as
from closed_loop.specialist_loop import SpecialistAction

class SpecialistActionContractTests(unittest.TestCase):
 def test_schema_exposes_finite_actions_to_provider(self):
  self.assertEqual(schema_for(SpecialistAction)['properties']['decision'],{'type':'string','enum':['SUBMIT_FACT','FOLLOW_LINK','STOP']})
 def test_actual_observed_unsupported_action_is_rejected_not_coerced(self):
  with self.assertRaisesRegex(ValueError,'literal value mismatch'):
   decode_as(SpecialistAction,dict(decision='INSUFFICIENT_EVIDENCE',path='N/A',reason='No independent evidence.'))
 def test_stop_preserves_unknown_reason_and_null_path(self):
  x=decode_as(SpecialistAction,dict(decision='STOP',path=None,reason='Only company claims; independent adoption unknown.'))
  self.assertEqual(x.decision,'STOP');self.assertIsNone(x.path)
 def test_action_contract_changes_prompt_cache_fingerprint(self):
  before=agent_prompts.prompt_fingerprint()
  with patch.dict(agent_prompts.SPECIALIST_ACTION_CONTRACT,STOP='changed action instruction'):
   self.assertNotEqual(before,agent_prompts.prompt_fingerprint())
 def test_cli_refuses_invalid_literal_and_stops_without_retry(self):
  raw=(json.dumps(dict(type='result',is_error=False,structured_output=dict(decision='INSUFFICIENT_EVIDENCE',path=None,reason='Missing independent evidence.')))+'\n').encode()
  backend,executor,budget,journal=setup(executor=FakeExecutor([raw]),stream_output=True)
  for _ in range(2):
   with self.assertRaisesRegex(BudgetStopped,'CLI_MALFORMED_RESULT'):backend.generate(SpecialistAction,[HumanMessage('synthetic fixture')],0)
  self.assertEqual(len(executor.calls),1);self.assertEqual(budget.used['model'],1)
  self.assertTrue(budget.stopped)
 def test_cli_valid_stop_passes_enum_schema_and_null_path(self):
  raw=(json.dumps(dict(type='result',is_error=False,structured_output=dict(decision='STOP',path=None,reason='No admitted competitor source.')))+'\n').encode()
  backend,executor,budget,journal=setup(executor=FakeExecutor([raw]),stream_output=True)
  action=backend.generate(SpecialistAction,[HumanMessage('synthetic fixture')],0)
  self.assertEqual(action.decision,'STOP');self.assertIsNone(action.path)
  argv=executor.calls[0][0];wire=json.loads(argv[argv.index('--json-schema')+1])
  self.assertEqual(wire['properties']['decision']['enum'],['SUBMIT_FACT','FOLLOW_LINK','STOP'])
 def test_nonstring_literal_schema_and_boolean_values_fail_closed(self):
  with self.assertRaises(ValueError):schema_for(Literal[1,2])
  with self.assertRaises(ValueError):decode_as(Literal['STOP'],True)

if __name__=='__main__':unittest.main()
