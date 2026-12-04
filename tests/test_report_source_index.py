"""Report metadata is derived only from admitted immutable facts, not raw text."""
import tempfile,unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
from closed_loop.fixtures import request
from closed_loop.discovery_runner import execute_discovery_run
from closed_loop.native_fixture import NativeFixtureBackend
from test_discovered_research import DiscoveryHTTP,FakeDiscoveryAgent,discovery_result,GOOD_URL
class ReportSourceIndexTests(unittest.TestCase):
 def test_runtime_exposes_source_metadata_without_full_text_or_company_id(self):
  req=request(deadline=datetime.now(timezone.utc)+timedelta(seconds=120),max_model_calls=24,max_search_calls=12,max_research_passes=2)
  with tempfile.TemporaryDirectory() as d:
   result=execute_discovery_run(request=req,output_dir=Path(d)/'run',approved=True,backend_factory=lambda b,p:NativeFixtureBackend(),discovery_factory=lambda t,b,p:FakeDiscoveryAgent(req,b,discovery_result([GOOD_URL])),http_client=DiscoveryHTTP(),check_argument_support=False)
  self.assertEqual([x['fact_id'] for x in result['source_index']],result['admitted_fact_ids'])
  self.assertEqual(len(result['source_index']),1)
  self.assertEqual(set(result['source_index'][0]),{'fact_id','source_id','topic','url','available_by','content_sha256','proof_kind'})
  self.assertIsInstance(result['elapsed_seconds'],float);self.assertGreaterEqual(result['elapsed_seconds'],0)
 def test_empty_evidence_has_empty_catalog_not_unverified_search_urls(self):
  req=request(deadline=datetime.now(timezone.utc)+timedelta(seconds=120),max_model_calls=24,max_search_calls=12,max_research_passes=2)
  with tempfile.TemporaryDirectory() as d:
   r=execute_discovery_run(request=req,output_dir=Path(d)/'run',approved=True,backend_factory=lambda b,p:NativeFixtureBackend(),discovery_factory=lambda t,b,p:FakeDiscoveryAgent(req,b,discovery_result([])),http_client=DiscoveryHTTP(),check_argument_support=False)
  self.assertEqual(r['source_index'],[]);self.assertEqual(r['admitted_fact_ids'],[]);self.assertEqual(r['decision'],'MORE_DILIGENCE')
if __name__=='__main__':unittest.main()
