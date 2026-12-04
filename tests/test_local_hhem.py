import math,unittest,tempfile
from unittest.mock import patch
from pathlib import Path
from closed_loop.local_hhem import verdict_from_score,check_text_pair,verify_artifacts,LocalHHEMScorer
class LocalHHEMTests(unittest.TestCase):
 def test_score_threshold_and_invalid_values(self):
  self.assertEqual(verdict_from_score(.5),1);self.assertEqual(verdict_from_score(.499),0)
  for x in [True,float('nan'),float('inf'),-1,2,'0.8']:
   with self.assertRaises(ValueError):verdict_from_score(x)
 def test_text_not_silently_truncated(self):
  check_text_pair('source','claim')
  for pair in [('', 'claim'),('source',''),('x'*50001,'claim'),('source','x'*16001)]:
   with self.assertRaises(ValueError):check_text_pair(*pair)
 def test_no_model_import_or_load_without_offline_and_owned_artifacts(self):
  with patch.dict('os.environ',{},clear=True):
   with self.assertRaises(PermissionError):LocalHHEMScorer('absent','0'*64)
  with tempfile.TemporaryDirectory() as d:
   with self.assertRaises(ValueError):verify_artifacts(Path(d),'0'*64)
 def test_resource_bounds_strict(self):
  for options in [dict(cpu_threads=True),dict(max_input_tokens=0),dict(max_input_tokens=4097)]:
   with self.assertRaises(ValueError):LocalHHEMScorer('unused','0'*64,**options)
