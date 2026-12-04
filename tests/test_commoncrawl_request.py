"""Pure request policy; invented archive pointers, zero HTTP/model calls."""
from dataclasses import replace
from datetime import timezone,timedelta
from urllib.parse import urlsplit,parse_qs
import unittest
from closed_loop.commoncrawl_request import build_index_request,build_record_request
from test_commoncrawl_record import fixture,COLLECTION


class CommonCrawlRequestTests(unittest.TestCase):
 def test_index_is_exact_public_endpoint_with_both_filters(self):
  url,headers=build_index_request('https://exampleco.com',COLLECTION)
  parts=urlsplit(url);self.assertEqual(parts.scheme,'https');self.assertEqual(parts.netloc,'index.commoncrawl.org')
  self.assertEqual(parts.path,'/'+COLLECTION+'-index')
  q=parse_qs(parts.query);self.assertEqual(q['url'],['https://exampleco.com/'])
  self.assertEqual(q['filter'],['status:200','mime:text/html']);self.assertEqual(q['matchType'],['exact'])
  self.assertEqual(headers,{'Accept-Encoding':'identity'})
 def test_invalid_homepage_or_collection_cannot_change_egress(self):
  for url,collection in [('file:///etc/passwd',COLLECTION),('https://exampleco.com/?url=bad',COLLECTION),
    ('https://user:pass@exampleco.com/',COLLECTION),('https://exampleco.com/',True),
    ('https://exampleco.com/','../other'),('https://localhost/',COLLECTION)]:
   with self.subTest(url=url,collection=collection),self.assertRaisesRegex(ValueError,'INVALID_COMMONCRAWL_REQUEST'):
    build_index_request(url,collection)
 def test_record_request_has_only_exact_range_and_encoding_headers(self):
  pointer,response,_=fixture();url,headers=build_record_request(pointer,COLLECTION)
  self.assertEqual(url,response.url);self.assertEqual(urlsplit(url).netloc,'data.commoncrawl.org')
  self.assertEqual(headers,{'Accept-Encoding':'identity','Range':pointer.range_header})
  self.assertFalse(pointer.source_admission_allowed)
 def test_boolean_negative_oversized_or_overflowing_ranges_rejected(self):
  p,_,_=fixture()
  for change in [dict(offset=True),dict(length=True),dict(offset=-1),dict(length=0),
    dict(length=262145),dict(offset=2**63),dict(offset=2**63-1,length=2)]:
   with self.subTest(change=change),self.assertRaisesRegex(ValueError,'INVALID_COMMONCRAWL_REQUEST'):
    build_record_request(replace(p,**change),COLLECTION)
 def test_filename_url_digest_and_naive_date_revalidated(self):
  p,_,_=fixture()
  for change in [dict(filename='../bad.gz'),dict(url='https://exampleco.com/not-home'),
    dict(digest_sha1_base32='bogus'),dict(captured_at=p.captured_at.replace(tzinfo=None))]:
   with self.subTest(change=change),self.assertRaisesRegex(ValueError,'INVALID_COMMONCRAWL_REQUEST'):
    build_record_request(replace(p,**change),COLLECTION)
 def test_equivalent_aware_timezone_preserves_the_requested_record(self):
  p,_,_=fixture();other=replace(p,captured_at=p.captured_at.astimezone(timezone(timedelta(hours=2))))
  self.assertEqual(build_record_request(p,COLLECTION),build_record_request(other,COLLECTION))
 def test_collection_mismatch_or_untyped_pointer_rejected(self):
  p,_,_=fixture()
  for pointer,collection in [(p,'CC-MAIN-2024-18'),(object(),COLLECTION)]:
   with self.subTest(collection=collection),self.assertRaisesRegex(ValueError,'INVALID_COMMONCRAWL_REQUEST'):
    build_record_request(pointer,collection)


if __name__=='__main__':unittest.main()
