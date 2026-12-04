import copy, unittest
from closed_loop.typed_claim_inventory import build_typed_review_packet,summarize_typed_review

class TypedInventoryTests(unittest.TestCase):
 def setup_packet(self,text="A fact. Ask next."):
  result=dict(decision="MORE_DILIGENCE",rationale=text,admitted_fact_ids=["f"],essential_gaps=[],thesis=None)
  p=build_typed_review_packet(result,"run")
  field=p["fields"][0]
  def span(start,end,kind,verdict,cited):return dict(start=start,end=end,text=text[start:end],kind=kind,verdict=verdict,cited_fact_ids=cited,rationale="Synthetic annotation only")
  spans=[span(0,8,"FACTUAL_ASSERTION","SUPPORTED",["f"]),span(8,len(text),"RECOMMENDATION",None,[])]
  r=dict(packet_sha256=p["packet_sha256"],reviewer_id="synthetic-tool",fields=[dict(field_id=field["field_id"],text_sha256=field["text_sha256"],spans=spans)])
  return p,r
 def test_recommendation_not_counted_as_supported_fact(self):
  p,r=self.setup_packet();out=summarize_typed_review(p,r)
  self.assertEqual(out["asserted_factual_units"],1);self.assertEqual(out["kind_counts"]["RECOMMENDATION"],1)
  self.assertEqual(out["factual_support_rate"],1);self.assertFalse(out["quality_gate_passed"]);self.assertFalse(out["atomicity_verified"])
 def test_omitted_overlapping_or_rewritten_text_rejected(self):
  for change in (lambda s:s.pop(),lambda s:s[1].update(start=7),lambda s:s[0].update(text="edited"),lambda s:s[0].update(end=True)):
   p,r=self.setup_packet();change(r["fields"][0]["spans"])
   with self.assertRaises(ValueError):summarize_typed_review(p,r)
 def test_uncertain_facts_remain_in_denominator(self):
  p,r=self.setup_packet();r["fields"][0]["spans"][0]["verdict"]="UNRESOLVED"
  self.assertEqual(summarize_typed_review(p,r)["factual_support_rate"],0)
 def test_nonfacts_cannot_receive_supported_verdict(self):
  p,r=self.setup_packet();r["fields"][0]["spans"][1]["verdict"]="SUPPORTED"
  with self.assertRaises(ValueError):summarize_typed_review(p,r)
 def test_source_hash_and_citation_scope_rejected(self):
  for change in (lambda p,r:p["fields"][0].update(text="forged"),lambda p,r:r["fields"][0]["spans"][0].update(cited_fact_ids=["foreign"]),lambda p,r:r.update(packet_sha256="wrong")):
   p,r=self.setup_packet();change(p,r)
   with self.assertRaises(ValueError):summarize_typed_review(p,r)
 def test_no_factual_assertions_is_unknown_rate(self):
  p,r=self.setup_packet();r["fields"][0]["spans"][0].update(kind="QUALIFIED_UNKNOWN",verdict=None,cited_fact_ids=[])
  self.assertIsNone(summarize_typed_review(p,r)["factual_support_rate"])
 def test_unicode_coordinates_are_python_characters(self):
  p,r=self.setup_packet("证据已读。建议继续核对。")
  r["fields"][0]["spans"]=[dict(start=0,end=5,text="证据已读。",kind="FACTUAL_ASSERTION",verdict="SUPPORTED",cited_fact_ids=["f"],rationale="Synthetic"),dict(start=5,end=12,text="建议继续核对。",kind="RECOMMENDATION",verdict=None,cited_fact_ids=[],rationale="Synthetic")]
  self.assertTrue(summarize_typed_review(p,r)["exhaustive_character_partition"])
if __name__=="__main__":unittest.main()
