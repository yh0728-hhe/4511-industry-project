import copy,unittest
from closed_loop.review_metrics import summarize_reviews

def row(case='one',claim='claim',verdict='SUPPORTED',**changes):
 r=dict(case_id=case,claim_id=claim,verdict=verdict,citation_valid=True,critical_violation=False);r.update(changes);return r

class ReviewMetricsTests(unittest.TestCase):
 def test_no_reviews_is_not_perfect_or_zero_quality(self):
  s=summarize_reviews([],['one','two']);self.assertIsNone(s['support_rate']);self.assertIsNone(s['citation_valid_rate']);self.assertEqual(s['cases_without_reviews'],['one','two']);self.assertFalse(s['semantic_truth_verified']);self.assertEqual(s['acceptance_decision'],'NOT_ASSESSED')
 def test_unresolved_is_in_denominator(self):
  s=summarize_reviews([row(claim='a'),row(claim='b',verdict='UNRESOLVED')],['one']);self.assertEqual(s['support_rate'],.5);self.assertEqual(s['unresolved'],1)
 def test_pooled_counts_not_mean_of_case_percentages(self):
  rows=[row(claim=str(i)) for i in range(9)]+[row(case='two',verdict='NOT_SUPPORTED')]
  s=summarize_reviews(rows,['one','two','three']);self.assertEqual(s['support_rate'],.9);self.assertEqual(s['cases_without_reviews'],['three']);self.assertIsNone(s['per_case'][2]['support_rate'])
 def test_membership_critical_and_support_are_distinct(self):
  s=summarize_reviews([row(critical_violation=True,citation_valid=False)],['one']);self.assertEqual(s['support_rate'],1);self.assertEqual(s['citation_valid_rate'],0);self.assertEqual(s['critical_violations'],1);self.assertEqual(s['acceptance_decision'],'NOT_ASSESSED')
 def test_duplicate_or_unlisted_claim_rejected(self):
  for rows,cases in [([row(),row()],['one']),([row(case='outside')],['one']),([] ,['one','one']),([],[])]:
   with self.assertRaises(ValueError):summarize_reviews(rows,cases)
 def test_missing_extra_or_wrong_types_fail(self):
  samples=[row(verdict='GUESS'),row(citation_valid=1),row(critical_violation=0),row(extra='PRIVATE_TEXT'),row(case_id=True)]
  r=row();del r['claim_id'];samples.append(r)
  for r in samples:
   with self.subTest(row=r),self.assertRaises(ValueError):summarize_reviews([r],['one'])
 def test_detached_and_does_not_mutate_input(self):
  rows=[row()];before=copy.deepcopy(rows);s=summarize_reviews(rows,['one']);s['per_case'][0]['supported']=999
  self.assertEqual(rows,before);self.assertEqual(summarize_reviews(rows,['one'])['supported'],1)

if __name__=='__main__':unittest.main()
