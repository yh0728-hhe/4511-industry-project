"""Synthetic acceptance fixtures frozen before saved real profile replay."""
import unittest
from closed_loop.yc_profile_context import extract_profile_context

ROOT='ycdc_new/pages/Companies/ShowPage-react-component-11111111-2222-3333-4444-555555555555'
TEXT='Target Co builds a historical example product. '+('Bounded product description. '*4)
def html(*,prose=None,heading='Target Co',link='https://company.example',label='Target Co',extra='',root=ROOT):
    return (f'<html><body><div id="{root}"><h1>{heading}</h1><a href="{link}">{label}</a>'
            f'<section><div class="prose max-w-full">{TEXT if prose is None else prose}</div></section>{extra}</div></body></html>').encode()
def parse(body):return extract_profile_context(body,'Target Co','company.example')
class YCProfileContextTests(unittest.TestCase):
    def test_exact_static_profile_selects_only_description(self):
        self.assertEqual(parse(html()),(TEXT.strip(),'PROFILE_CONTEXT_SELECTED'))
    def test_unknown_layout_does_not_fallback_to_body(self):
        self.assertEqual(parse(html(root='anything')),(None,'PROFILE_ROOT_MISSING'))
    def test_navigation_root_is_not_identity_evidence(self):
        self.assertEqual(parse(b'<nav>'+html()+b'</nav>')[0],None)
    def test_script_only_profile_is_not_visible(self):
        self.assertIsNone(parse(b'<script>'+html()+b'</script>')[0])
    def test_hidden_profile_is_not_visible(self):
        for attr in ['hidden','aria-hidden="true"','style="display: none"','style="visibility:hidden"']:
            with self.subTest(attr=attr):self.assertIsNone(parse(('<div '+attr+'>').encode()+html()+b'</div>')[0])
    def test_wrong_or_multiple_headlines_held(self):
        self.assertIsNone(parse(html(heading='Other Co'))[0])
        self.assertIsNone(parse(html(extra='<h1>Other Co</h1>'))[0])
    def test_duplicate_roots_held(self):self.assertIsNone(parse(html()+html())[0])
    def test_wrong_domain_or_unsafe_link_held(self):
        for link in ['https://other.example','https://company.example.evil','https://u:p@company.example','https://company.example:444','https://company.example/?q=1','https://company.example/#frag','javascript:alert(1)']:
            with self.subTest(link=link):self.assertIsNone(parse(html(link=link))[0])
    def test_unlabelled_or_hidden_label_held(self):
        for label in ['Click here','<span hidden>Target Co</span>']:
            self.assertIsNone(parse(html(label=label))[0])
    def test_template_only_or_short_prose_held(self):self.assertIsNone(parse(html(prose='Target Co'))[0])
    def test_company_not_assembled_across_sections(self):
        self.assertIsNone(parse(html(prose='Unrelated '+('x '*80),extra='<section><div class="prose">Target Co</div></section>'))[0])
    def test_ambiguous_or_nested_prose_held(self):
        for extra in ['<section><div class="prose">'+TEXT+'</div></section>']:
            self.assertIsNone(parse(html(extra=extra))[0])
        self.assertIsNone(parse(html(prose='<div class="prose">'+TEXT+'</div>'))[0])
    def test_prose_outside_section_held(self):
        self.assertIsNone(parse(html().replace(b'<section>',b'<div>').replace(b'</section>',b'</div>'))[0])
    def test_duplicate_attributes_and_unclosed_root_held(self):
        self.assertIsNone(parse(html().replace(b'<h1>',b'<h1 class="x" class="y">'))[0])
        self.assertIsNone(parse(html().replace(b'</div></body></html>',b''))[0])
    def test_malformed_nesting_held(self):
        self.assertIsNone(parse(html(prose='<span>'+TEXT+'</div></span>'))[0])
    def test_unicode_boundary_prevents_partial_company_match(self):
        self.assertIsNone(parse(html(prose='éTarget Co '+('x '*90)))[0])
    def test_size_depth_and_encoding_bounds(self):
        for body in [b'x'*524289,b'\xff',html(prose='Target Co '+('x'*12001)),html(prose='<div>'*66+TEXT+'</div>'*66)]:
            with self.subTest(size=len(body)):self.assertIsNone(parse(body)[0])
    def test_void_nodes_do_not_break_valid_profile(self):
        self.assertEqual(parse(html(prose='<br><img alt="x">'+TEXT))[1],'PROFILE_CONTEXT_SELECTED')
    def test_hidden_subtree_cannot_supply_company_name(self):
        self.assertIsNone(parse(html(prose='<span hidden>Target Co</span>'+('other '*50)))[0])
    def test_hidden_noncontent_not_in_selected_text(self):
        text,reason=parse(html(prose=TEXT+'<script>FUTURE_SECRET</script><nav>NOT_DESCRIPTION</nav>'))
        self.assertEqual(reason,'PROFILE_CONTEXT_SELECTED');self.assertNotIn('FUTURE_SECRET',text);self.assertNotIn('NOT_DESCRIPTION',text)

if __name__=='__main__':unittest.main()
