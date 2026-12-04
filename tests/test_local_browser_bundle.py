import csv,hashlib,importlib.util,io,unittest,zipfile
from unittest.mock import patch
from pathlib import Path
spec=importlib.util.spec_from_file_location('builder',Path(__file__).resolve().parents[1]/'scripts/build_local_browser_bundle.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class BundleTests(unittest.TestCase):
 def test_runtime_whitelist_excludes_credentials_artifacts_and_paths(self):
  for path in ['src/closed_loop/job_web.py','src/closed_loop/vendor/LICENSE-RAGAS']:
   self.assertTrue(m.runtime_path_allowed(path))
  for path in ['src/closed_loop/.env','src/closed_loop/report.json','src/closed_loop/../private.py','results/scratch/a.py','src/closed_loop/__pycache__/a.pyc','/src/closed_loop/a.py']:
   self.assertFalse(m.runtime_path_allowed(path),path)
 def test_identity_projection_drops_labels_and_contacts(self):
  raw=b'Company Name,Company Website,YC Link,Y,Founder Email\nSample,https://sample.example,https://www.ycombinator.com/companies/sample,SECRET_LABEL,private@example.com\n'
  projected,count=m.projected_identities(raw);self.assertEqual(count,1)
  self.assertNotIn(b'SECRET_LABEL',projected);self.assertNotIn(b'private@example.com',projected)
  self.assertEqual(next(csv.reader(io.StringIO(projected.decode()))),['Company Name','Company Website','YC Link'])
 def test_zip_bytes_are_deterministic_and_preserve_exact_content(self):
  first=m.zip_bytes({'b.txt':b'b','a.txt':b'a'});second=m.zip_bytes({'a.txt':b'a','b.txt':b'b'})
  self.assertEqual(hashlib.sha256(first).digest(),hashlib.sha256(second).digest())
  with zipfile.ZipFile(io.BytesIO(first)) as archive:
   self.assertEqual(archive.namelist(),['a.txt','b.txt']);self.assertEqual(archive.read('a.txt'),b'a')
 def test_zip_platform_origin_is_fixed_not_host_dependent(self):
  original=zipfile.ZipInfo
  class WindowsInfo(original):
   def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.create_system=0
  class UnixInfo(original):
   def __init__(self,*args,**kwargs):super().__init__(*args,**kwargs);self.create_system=3
  with patch.object(m.zipfile,'ZipInfo',WindowsInfo):windows=m.zip_bytes({'a.txt':b'invented'})
  with patch.object(m.zipfile,'ZipInfo',UnixInfo):unix=m.zip_bytes({'a.txt':b'invented'})
  self.assertEqual(windows,unix)
  with zipfile.ZipFile(io.BytesIO(windows)) as archive:self.assertEqual(archive.infolist()[0].create_system,3)

class EntrypointPayloadTests(unittest.TestCase):
 def test_browser_payload_selection_preserves_original_default(self):
  with patch.object(m,'git',return_value=b'guide') as git:
   result=m.entrypoint_payloads('root','commit','browser')
  self.assertEqual(result,{'README.md':b'guide'})
  self.assertEqual(git.call_count,1)
 def test_mcp_payload_includes_guidance_and_pinned_dependencies_only(self):
  with patch.object(m,'git',side_effect=[b'guide',b'mcp==2.3.0',b'locked']) as git:
   result=m.entrypoint_payloads('root','commit','mcp')
  self.assertEqual(set(result),{'README.md','requirements-mcp.txt','requirements-mcp-windows-py313.lock.txt'})
  self.assertIn('MCP_INSTALLATION_DEVELOPMENT.md',git.call_args_list[0].args[-1])
 def test_unknown_entrypoint_rejected_before_git(self):
  with patch.object(m,'git') as git:
   with self.assertRaises(ValueError):m.entrypoint_payloads('root','commit','remote')
   git.assert_not_called()
if __name__=='__main__':unittest.main()
