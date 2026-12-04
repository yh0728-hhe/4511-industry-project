"""Pure hint validation: no proof/authentication or target-content claim."""
import unittest
from datetime import datetime,timezone,timedelta
from closed_loop.source_hints import validate_source_hints

DATE=datetime(2024,3,2,tzinfo=timezone.utc)
def hint(**changes):
 h=dict(subject_id='company',url='https://exampleco.com/team',path='/team',label='Team',observed_at=DATE.isoformat(),found_in_source_id='source',target_content_verified=False)
 h.update(changes);return h
def validate(hints,**changes):
 kw=dict(company_id='company',domain='exampleco.com',source_id='source',observed_at=DATE);kw.update(changes)
 return validate_source_hints(hints,**kw)
class HintTests(unittest.TestCase):
 def test_valid_copies_and_timezone_equivalence(self):
  h=hint(observed_at=DATE.astimezone(timezone(timedelta(hours=2))).isoformat());out=validate([h]);out[0]['label']='Changed';self.assertEqual(h['label'],'Team')
  self.assertEqual(validate([]),())
 def test_exact_container_and_bound(self):
  class Hints(list):pass
  for value in [Hints([hint()]),[hint()]*17,'bad',None]:
   with self.subTest(kind=type(value).__name__),self.assertRaises(ValueError):validate(value)
 def test_dot_segments_and_empty_fragments(self):
  for url,path in [('https://exampleco.com/./team','/./team'),('https://exampleco.com/a/../team','/a/../team'),('https://exampleco.com/team#','/team')]:
   with self.subTest(url=url),self.assertRaises(ValueError):validate([hint(url=url,path=path)])
 def test_origin_and_encoded_path_bypasses(self):
  for url,path in [('https://www.exampleco.com/team','/team'),('https://user@exampleco.com/team','/team'),('https://exampleco.com:80/team','/team'),('https://exampleco.com/%2e%2e/team','/%2e%2e/team'),('https://exampleco.com/team;params','/team;params')]:
   with self.subTest(url=url),self.assertRaises(ValueError):validate([hint(url=url,path=path)])
 def test_source_date_subject_and_verified_status(self):
  for delta in [dict(subject_id='other'),dict(found_in_source_id='other'),dict(target_content_verified=True),dict(target_content_verified=0),dict(observed_at='2024-03-02'),dict(observed_at='2024-03-03T00:00:00Z')]:
   with self.subTest(delta=delta),self.assertRaises(ValueError):validate([hint(**delta)])
 def test_sensitive_query_keys_and_duplicates(self):
  for query in ['api_key=x','auth_code=x','%74oken=x']:
   with self.subTest(query=query),self.assertRaises(ValueError):validate([hint(url='https://exampleco.com/team?'+query,path='/team?'+query)])
  with self.assertRaises(ValueError):validate([hint(),hint()])
 def test_exact_fields_and_control_characters(self):
  for delta in [dict(extra=True),dict(label='Bad'+chr(10)),dict(path=True),dict(url='https://exampleco.com/'+chr(10)+'team')]:
   with self.subTest(delta=delta),self.assertRaises(ValueError):validate([hint(**delta)])
 def test_invalid_binding_parameters(self):
  for delta in [dict(observed_at=datetime(2024,3,2)),dict(company_id=True),dict(domain=''),dict(source_id=None)]:
   with self.subTest(delta=delta),self.assertRaises(ValueError):validate([hint()],**delta)
if __name__=='__main__':unittest.main()
