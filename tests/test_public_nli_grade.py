import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location("grade",Path(__file__).resolve().parents[1]/"scripts/experiments/public_nli_grade_20261202.py")
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class GradeTests(unittest.TestCase):
 def data(self):
  inputs=[{"source_id":"s","responses":[{"case_id":"a","response":"yes"},{"case_id":"b","response":"no"}]}]
  gold=[{"source_id":"s","case_id":"a","expected_supported":1},{"source_id":"s","case_id":"b","expected_supported":0}]
  pred=[{"source_id":"s","case_id":"a","statement":"yes","verdict":1},{"source_id":"s","case_id":"b","statement":"no","verdict":1}]
  return inputs,gold,pred
 def test_confusion_and_complete_only_accuracy(self):
  i,g,p=self.data();r=m.grade(i,g,p)
  self.assertEqual(r["accuracy"],.5);self.assertEqual(r["confusion"]["false_supported"],1);self.assertFalse(r["quality_gate_passed"])
 def test_missing_not_silently_dropped(self):
  i,g,p=self.data();r=m.grade(i,g,p[:1]);self.assertIsNone(r["accuracy"]);self.assertEqual(r["correct_over_all_expected"],.5);self.assertEqual(r["missing_case_ids"],["b"])
 def test_invalid_outputs_fail(self):
  for field,value in [("statement","changed"),("source_id","other"),("verdict",True),("verdict",1.0),("verdict","1")]:
   i,g,p=self.data();p[0][field]=value
   with self.subTest(field=field,value=value),self.assertRaises(ValueError):m.grade(i,g,p)
 def test_duplicate_and_missing_gold_fail(self):
  i,g,p=self.data()
  with self.assertRaises(ValueError):m.grade(i,g,p+p[:1])
  with self.assertRaises(ValueError):m.grade(i,g[:1],p)
if __name__=="__main__":unittest.main()
