import hashlib,importlib.util,json,tempfile,unittest,zipfile
from pathlib import Path
from unittest.mock import patch
spec=importlib.util.spec_from_file_location('package_install_verifier',Path(__file__).resolve().parents[1]/'scripts/verify_mcp_package_install.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class PackageInstallVerifierTests(unittest.TestCase):
 def archive(self,root,*,name='src/closed_loop/example.py',raw=b'invented',hash_override=None):
  manifest=dict(entrypoint='stdio_MCP',source_commit='SYNTHETIC',private_reports_or_Y_bundled=False,files_sha256={name:hash_override or hashlib.sha256(raw).hexdigest()})
  path=root/'candidate.zip'
  with zipfile.ZipFile(path,'w') as z:z.writestr(name,raw);z.writestr('BUNDLE_MANIFEST.json',json.dumps(manifest))
  return path
 def test_exact_payloads_verified_without_starting_a_process(self):
  with tempfile.TemporaryDirectory() as folder:
   path=self.archive(Path(folder))
   with patch.object(m.subprocess,'run',side_effect=AssertionError('No process in payload check')):payloads,manifest=m.checked_payloads(path)
   self.assertEqual(manifest['source_commit'],'SYNTHETIC');self.assertEqual(payloads['src/closed_loop/example.py'],b'invented')
 def test_path_escape_and_single_backslash_refused_before_extraction(self):
  for name in ('../outside.py','/outside.py','C:/outside.py','src'+chr(92)+'..'+chr(92)+'outside.py'):
   with tempfile.TemporaryDirectory() as folder:
    root=Path(folder);path=self.archive(root,name=name)
    with patch.object(m.subprocess,'run',side_effect=AssertionError('Must reject before process')):
     with self.assertRaisesRegex(ValueError,'UNSAFE_ARCHIVE_MEMBER'):m.verify(path,root/'out')
    self.assertFalse((root/'out').exists())
 def test_corrupt_hash_and_unlisted_file_refused(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);path=self.archive(root,hash_override='wrong')
   with self.assertRaisesRegex(ValueError,'PAYLOAD_HASH'):m.checked_payloads(path)
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);path=self.archive(root)
   with zipfile.ZipFile(path,'a') as z:z.writestr('unexpected.txt','not in manifest')
   with self.assertRaisesRegex(ValueError,'FILE_SET'):m.checked_payloads(path)
 def test_existing_output_is_not_overwritten(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);out=root/'existing';out.mkdir();marker=out/'preserve';marker.write_text('saved')
   with self.assertRaisesRegex(ValueError,'NEW_OUTPUT_REQUIRED'):m.verify(root/'nonexistent.zip',out)
   self.assertEqual(marker.read_text(),'saved')
 def test_embedded_driver_compiles_and_cannot_import_original_tests(self):
  compile(m.DRIVER,'isolated_package_driver','exec')
  self.assertNotIn('from test_',m.DRIVER);self.assertNotIn('import test_',m.DRIVER)
  self.assertIn('all_runtime_modules_from_extracted_package',m.DRIVER)

if __name__=='__main__':unittest.main()
