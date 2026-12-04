import time
import unittest
from pathlib import Path
from unittest.mock import patch
from src.funding.collect_company_primary_pages import Page, candidate_links, collect_company, safe_public_url

class PrimaryPageCollectorTests(unittest.TestCase):
    def test_external_script_mail_and_fragment_links_never_followed(self):
        page=Page();page.feed('<a href="https://other.example/funding">funding</a><a href="javascript:funding()">news</a><a href="mailto:funding@example.org">news</a><a href="/blog#funding">blog</a><a href="/blog?token=private">blog</a><a href="/blog/seed">Seed round</a>')
        self.assertEqual(candidate_links(page,"https://company.example/"),["https://company.example/blog/seed"])
    def test_script_claims_are_not_visible_body_evidence(self):
        page=Page();page.feed('<script>we raised $90M</script><style>seed round</style><p>Product documentation.</p>')
        self.assertNotIn("raised"," ".join(page.text));self.assertIn("Product documentation."," ".join(page.text))
    def test_financing_language_cannot_assign_an_outcome(self):
        page=Page();page.feed('<p>We raised $90M.</p>')
        with patch('src.funding.collect_company_primary_pages.fetch',return_value=({"http_status":200,"final_url":"https://company.example/","funding_candidate_excerpt":"We raised $90M."},page)):
            result=collect_company(dict(company_id="x",website="https://company.example/"),Path("."),time.time()+20)
        self.assertEqual(result["funding_label"],"UNKNOWN");self.assertEqual(result["candidate_pages"],1)
    def test_private_destination_and_credential_urls_rejected(self):
        with patch('src.funding.collect_company_primary_pages.socket.getaddrinfo',return_value=[(None,None,None,None,("127.0.0.1",443))]):
            with self.assertRaises(ValueError):safe_public_url("https://company.example/")
        with self.assertRaises(ValueError):safe_public_url("https://user:password@company.example/")
