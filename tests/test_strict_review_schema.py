import unittest
from closed_loop.strict_review_schema import FactualSpan,NonfactualSpan,StrictReview
from closed_loop.openai_backend import decode_as,schema_for
class StrictSpanTests(unittest.TestCase):
 def test_all_kind_verdict_combinations(self):
  for kind in 'FIQRU':
   for verdict in ['S','N','C','U',None]:
    with self.subTest(kind=kind,verdict=verdict):
     raw=dict(end_anchor=None,final=True,kind=kind,sources=[],verdict=verdict,reason='Synthetic transport-only sample.')
     valid=(kind=='F' and verdict in 'SNCU') if verdict is not None else kind!='F'
     if valid:
      if kind!='F':raw.pop('verdict')
      decode_as(FactualSpan|NonfactualSpan,raw)
     else:
      with self.assertRaises(ValueError):decode_as(FactualSpan|NonfactualSpan,raw)
 def test_unknown_kind_cannot_carry_unresolved_verdict(self):
  raw=dict(report_packet_sha256='x',classification_input_sha256='y',fields=[dict(field_id='rationale',spans=[dict(end_anchor=None,final=True,kind='U',sources=[],verdict='U',reason='Prior defect shape, not reused model output.')])])
  with self.assertRaises(ValueError):decode_as(StrictReview,raw)
 def test_schema_expresses_two_disjoint_alternatives(self):
  schema=schema_for(StrictReview);branches=schema['properties']['fields']['items']['properties']['spans']['items']['anyOf']
  self.assertEqual(len(branches),2)
  self.assertEqual(branches[0]['properties']['kind']['enum'],['F'])
  self.assertNotIn('verdict',branches[1]['properties'])

class BoundedSpanTextTests(unittest.TestCase):
 def test_bounds_are_present_after_resolving_dataclass_hints(self):
  branches=schema_for(StrictReview)['properties']['fields']['items']['properties']['spans']['items']['anyOf']
  for branch in branches:
   anchor=branch['properties']['end_anchor']['anyOf'][0]
   self.assertEqual(anchor,{'type':'string','minLength':1,'maxLength':64})
   self.assertEqual(branch['properties']['reason']['maxLength'],200)
 def test_unicode_boundaries_and_overlong_real_defect_shape(self):
  for length,valid in [(0,False),(1,True),(64,True),(65,False),(85,False)]:
   raw=dict(end_anchor='界'*length,final=False,kind='F',sources=[1],verdict='S',reason='Synthetic bound check.')
   if valid:decode_as(FactualSpan,raw)
   else:
    with self.assertRaises(ValueError):decode_as(FactualSpan,raw)
  raw['end_anchor']=None;raw['reason']='x'*201
  with self.assertRaises(ValueError):decode_as(FactualSpan,raw)

if __name__=='__main__':unittest.main()
