"""Local synthetic file hashes only; never a model or company-quality evaluation."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from closed_loop import source_inventory as inventory

class SourceInventoryTests(unittest.TestCase):
 def setUp(self):
  self.temp=TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
  self.scope=patch.object(inventory,'PACKAGE_ROOT',self.root);self.scope.start();self.addCleanup(self.scope.stop)
 def write(self,name,raw):
  p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);return p
 def test_nested_paths_stable_and_crlf_is_explicitly_normalized(self):
  self.write('a.py',b'x=1\r\n');self.write('vendor/a.py',b'x=1\n')
  result=inventory.local_source_inventory()
  self.assertEqual(list(result),['a.py','vendor/a.py']);self.assertEqual(result['a.py'],result['vendor/a.py'])
  self.assertEqual(result['a.py'],hashlib.sha256(b'x=1\n').hexdigest())
 def test_final_acceptance_mutation_changes_inventory_without_execution(self):
  p=self.write('analysis_acceptance.py',b'raise RuntimeError("must never execute this fixture")\n')
  before=inventory.local_source_inventory();p.write_bytes(b'raise RuntimeError("changed fixture")\n')
  after=inventory.local_source_inventory();self.assertNotEqual(before,after)
 def test_empty_inventory_is_not_an_attestation(self):
  with self.assertRaisesRegex(ValueError,'SOURCE_INVENTORY_FILE_COUNT'):inventory.local_source_inventory()
 def test_file_count_and_file_and_total_size_caps_fail_closed(self):
  self.write('a.py',b'aa');self.write('b.py',b'bb')
  for name,value,error in [('MAX_ENTRIES',1,'ENTRY_COUNT'),('MAX_FILES',1,'FILE_COUNT'),('MAX_FILE_BYTES',1,'FILE_BYTES'),('MAX_TOTAL_BYTES',3,'TOTAL_BYTES')]:
   with self.subTest(name=name),patch.object(inventory,name,value),self.assertRaisesRegex(ValueError,error):inventory.local_source_inventory()
 def test_linked_source_is_rejected_before_read(self):
  self.write('linked.py',b'not loaded');original=Path.is_symlink
  with patch.object(Path,'is_symlink',lambda p:p.name=='linked.py' or original(p)):
   with self.assertRaisesRegex(ValueError,'SOURCE_INVENTORY_PATH'):inventory.local_source_inventory()
 def test_linked_directory_cannot_silently_hide_importable_source(self):
  self.write('linked_dir/module.py',b'x=1');original=Path.is_symlink
  with patch.object(Path,'is_symlink',lambda p:p.name=='linked_dir' or original(p)):
   with self.assertRaisesRegex(ValueError,'SOURCE_INVENTORY_PATH'):inventory.local_source_inventory()
 def test_unrelated_nonpython_files_are_not_disclosed_or_executed(self):
  self.write('safe.py',b'x=1');self.write('private.env',b'secret fixture, not real credential')
  self.assertEqual(set(inventory.local_source_inventory()),{'safe.py'})

if __name__=='__main__':unittest.main()
