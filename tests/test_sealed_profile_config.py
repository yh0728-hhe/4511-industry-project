"""Pure bootstrap config checks, including defects caught in the original draft."""
import unittest
from unittest.mock import patch
from closed_loop.sealed_profile_config import validate_sealed_profile_config

def config():return dict(manifest_path='fixture/manifest.json',trusted_manifest_sha256='a'*64,original_url='https://www.ycombinator.com/companies/target-co')
class SealedProfileConfigTests(unittest.TestCase):
 def test_none_is_only_disabled_form(self):
  self.assertIsNone(validate_sealed_profile_config(None))
  for value in [{},False,[],0,'']:
   with self.subTest(value=value),self.assertRaises(ValueError):validate_sealed_profile_config(value)
 def test_returns_detached_unchanged_config(self):
  c=config();out=validate_sealed_profile_config(c);self.assertEqual(c,out);self.assertIsNot(c,out)
 def test_unknown_missing_and_nonstring_fields_rejected(self):
  for update in [dict(extra=True),dict(manifest_path=True),dict(original_url=None),dict(trusted_manifest_sha256=12)]:
   c=config();c.update(update)
   with self.assertRaises(ValueError):validate_sealed_profile_config(c)
  c=config();del c['original_url']
  with self.assertRaises(ValueError):validate_sealed_profile_config(c)
 def test_whitespace_and_control_paths_rejected(self):
  for path in ['','   ','\t','m\x00.json','m\x7f.json','x'*4097]:
   c=config();c['manifest_path']=path
   with self.subTest(path=repr(path)),self.assertRaises(ValueError):validate_sealed_profile_config(c)
 def test_digest_exactly_lowercase_64_characters(self):
  for sha in ['a'*63,'a'*65,'A'*64,'a'*64+'\n','g'*64]:
   c=config();c['trusted_manifest_sha256']=sha
   with self.assertRaises(ValueError):validate_sealed_profile_config(c)
 def test_exact_profile_url_without_alias_query_or_newline(self):
  for url in ['https://www.ycombinator.com/companies/x\n','https://www.ycombinator.com/companies/X','https://ycombinator.com/companies/x','http://www.ycombinator.com/companies/x','https://www.ycombinator.com/companies/x/','https://www.ycombinator.com/companies/x?q=1','https://www.ycombinator.com/companies/x#frag']:
   c=config();c['original_url']=url
   with self.subTest(url=url),self.assertRaises(ValueError):validate_sealed_profile_config(c)
 def test_validation_does_not_read_or_resolve_paths(self):
  with patch('builtins.open',side_effect=AssertionError('no I/O')),patch('pathlib.Path.resolve',side_effect=AssertionError('no resolve')):
   self.assertEqual(validate_sealed_profile_config(config()),config())

if __name__=='__main__':unittest.main()
