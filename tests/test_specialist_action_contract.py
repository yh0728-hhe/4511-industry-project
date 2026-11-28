"""Offline action-wire regression for a real observed invalid decision; no model call."""
import unittest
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
 def test_nonstring_literal_schema_and_boolean_values_fail_closed(self):
  with self.assertRaises(ValueError):schema_for(Literal[1,2])
  with self.assertRaises(ValueError):decode_as(Literal['STOP'],True)

if __name__=='__main__':unittest.main()
