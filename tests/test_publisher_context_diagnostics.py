"""Static context diagnostics preserve article/main selection and hold policy."""
import unittest
from closed_loop.archived_publisher import _publisher_context,_publisher_context_result

class PublisherContextDiagnosticsTests(unittest.TestCase):
    def test_missing_semantic_container_does_not_admit_body_or_script(self):
        body=b'<div>Target Co '+b'x'*100+b'</div><script><main>Target Co '+b'x'*100+b'</main></script>'
        self.assertEqual(_publisher_context_result(body,'Target Co','company.example'),(None,'NO_STATIC_ARTICLE_OR_MAIN'))
    def test_short_matching_container_stays_held(self):
        self.assertEqual(_publisher_context_result(b'<main>Target Co</main>','Target Co','company.example'),(None,'STATIC_CONTEXT_TOO_SHORT'))
    def test_long_unrelated_context_does_not_use_heading_outside_container(self):
        body=b'<h1>Target Co</h1><article>'+b'unrelated '*20+b'</article>'
        self.assertEqual(_publisher_context_result(body,'Target Co','company.example'),(None,'STATIC_CONTEXT_COMPANY_NOT_MATCHED'))
    def test_article_precedes_main_even_when_main_is_first(self):
        article='Target Co article '+('a '*60)
        body=('<main>Target Co '+('b '*60)+'</main><article>'+article+'</article>').encode()
        selected,reason=_publisher_context_result(body,'Target Co','company.example')
        self.assertEqual(selected,' '.join(article.split()));self.assertEqual(reason,'CONTEXT_SELECTED')
        self.assertEqual(_publisher_context(body,'Target Co','company.example'),selected)
    def test_unicode_boundary_and_domain_case_semantics_unchanged(self):
        for text in ['éTarget Co '+('x '*60),'COMPANY.EXAMPLE '+('x '*60)]:
            self.assertEqual(_publisher_context_result(('<main>'+text+'</main>').encode(),'Target Co','company.example')[1],'STATIC_CONTEXT_COMPANY_NOT_MATCHED')
        self.assertEqual(_publisher_context_result(('<main>company.example '+('x '*60)+'</main>').encode(),'Target Co','company.example')[1],'CONTEXT_SELECTED')
    def test_hidden_navigation_does_not_supply_company_match(self):
        body=b'<main><nav>Target Co</nav>'+b'unrelated '*20+b'</main>'
        self.assertEqual(_publisher_context_result(body,'Target Co','company.example')[1],'STATIC_CONTEXT_COMPANY_NOT_MATCHED')

if __name__=='__main__':unittest.main()
