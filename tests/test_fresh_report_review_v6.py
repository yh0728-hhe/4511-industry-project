import importlib.util,sys,unittest,copy
from pathlib import Path
import test_typed_claim_inventory as fixtures
spec=importlib.util.spec_from_file_location('fresh_report_review',Path(__file__).parents[1]/'scripts/review_fresh_committee_v6b.py')
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module;spec.loader.exec_module(module)
class ReviewNormalizationTests(unittest.TestCase):
 def test_offsets_derived_only_from_literal_unchanged_spans(self):
  packet,review=fixtures.TypedInventoryTests().setup_packet()
  raw={'fields':[{'field_id':f['field_id'],'spans':[{k:v for k,v in s.items() if k not in ('start','end')} for s in f['spans']]} for f in review['fields']]}
  normalized=module.normalized_review(packet,raw)
  self.assertEqual(normalized['fields'],review['fields'])
  raw['fields'][0]['spans'][0]['text']='rewritten'
  with self.assertRaises(ValueError):module.normalized_review(packet,raw)
 def test_no_omission_even_if_classifier_claims_supported(self):
  packet,review=fixtures.TypedInventoryTests().setup_packet()
  with self.assertRaises(ValueError):module.normalized_review(packet,{'fields':[]})

 def test_all_model_output_schemas_supported_before_dispatch(self):
  from closed_loop.cli_backend import schema_for
  for schema in [module.Classification,module.Audit]:
   self.assertEqual(schema_for(schema)['type'],'object')
