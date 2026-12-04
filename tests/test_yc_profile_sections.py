import unittest
from closed_loop.yc_profile_context import extract_profile_context
from test_yc_profile_context import ROOT,TEXT

LAUNCH='Target Co describes its public product launch. '+('Launch description only. '*5)
FOUNDERS='Active Founders Example Founder. '+('Publisher biography only. '*5)
def page(*,hero_extra='',launch_name='Target Co - Launch',extra='',founders=True,launch=True,hero=True):
    head='<section><h1>Target Co</h1><a href="https://company.example">Target Co</a><section><div class="prose">'+TEXT+'</div></section>'+hero_extra+'</section>'
    if not hero:head=head.replace('<section><h1>','<div><h1>',1).replace(hero_extra+'</section>',hero_extra+'</div>',1)
    team='<section><h3>Active Founders</h3><h3>Example Founder</h3><div>'+FOUNDERS+'</div></section>' if founders else ''
    story='<section><h3>Company Launches</h3><div class="prose"><h3>'+launch_name+'</h3></div><div class="prose">'+LAUNCH+'</div></section>' if launch else ''
    return ('<html><body><div id="'+ROOT+'">'+head+team+story+extra+'</div></body></html>').encode()
def parse(body):return extract_profile_context(body,'Target Co','company.example')

class TypedProfileTests(unittest.TestCase):
    def test_description_founder_launch_kept_in_distinct_scopes(self):
        text,reason=parse(page())
        self.assertEqual(reason,'PROFILE_CONTEXT_SELECTED_TYPED_SECTIONS')
        for marker in ('PROFILE_DESCRIPTION','FOUNDER_BIOS','COMPANY_LAUNCH'):
            self.assertIn(marker,text)
        self.assertIn(TEXT.strip(),text);self.assertIn(LAUNCH.strip(),text);self.assertIn(FOUNDERS.strip(),text)
    def test_exact_colon_and_rocket_launch_heading_variants(self):
        for heading in ('Target Co: Launch','\U0001f680 Target Co: Launch'):
            text,reason=parse(page(launch_name=heading))
            self.assertEqual(reason,'PROFILE_CONTEXT_SELECTED_TYPED_SECTIONS')
            self.assertIn(LAUNCH.strip(),text)
    def test_colon_variant_does_not_admit_name_mentions_or_other_company(self):
        for heading in ('Other Company: Target Co','About Target Co: Launch','Target CoPlus: Launch','\U0001f680 Other Company: Target Co'):
            self.assertIsNone(parse(page(launch_name=heading))[0])
    def test_duplicate_mixed_heading_variants_still_rejected(self):
        body=page().replace(b'<h3>Target Co - Launch</h3>',b'<h3>Target Co - Launch</h3><h3>Target Co: Another launch</h3>')
        self.assertIsNone(parse(body)[0])
    def test_wrong_company_launch_is_not_admitted(self):
        self.assertIsNone(parse(page(launch_name='Other Company - Launch'))[0])
    def test_duplicate_launch_title_is_ambiguous(self):
        body=page().replace(b'<h3>Target Co - Launch</h3>',b'<h3>Target Co - Launch</h3><h3>Target Co - Second</h3>')
        self.assertIsNone(parse(body)[0])
    def test_two_hero_descriptions_not_first_match(self):
        self.assertIsNone(parse(page(hero_extra='<div class="prose">'+TEXT+'</div>'))[0])
    def test_duplicate_named_section_not_merged(self):
        self.assertIsNone(parse(page(extra='<section><h3>Active Founders</h3><h3>Another Person</h3>'+FOUNDERS+'</section>'))[0])
    def test_unrelated_prose_does_not_enter_selected_context(self):
        text,_=parse(page(extra='<section><h3>Related Companies</h3><div class="prose">Target Co OTHER_COMPANY_SECRET '+('irrelevant '*12)+'</div></section>'))
        self.assertNotIn('OTHER_COMPANY_SECRET',text)
    def test_hidden_launch_cannot_resolve_ambiguity(self):
        body=page().replace(b'<h3>Target Co - Launch</h3>',b'<h3 hidden>Target Co - Launch</h3>')
        self.assertIsNone(parse(body)[0])
    def test_exact_official_domain_still_required(self):
        self.assertIsNone(parse(page().replace(b'https://company.example',b'https://company.example.evil'))[0])
    def test_duplicate_root_and_headline_still_rejected(self):
        self.assertIsNone(parse(page()+page())[0])
        self.assertIsNone(parse(page(extra='<h1>Target Co</h1>'))[0])
    def test_no_silent_truncation(self):
        body=page().replace(LAUNCH.encode(),('Target Co '+('x'*12000)).encode())
        self.assertIsNone(parse(body)[0])
    def test_nested_prose_still_rejected(self):
        self.assertIsNone(parse(page().replace(TEXT.encode(),('<div class="prose">'+TEXT+'</div>').encode()))[0])
if __name__=='__main__':unittest.main()
