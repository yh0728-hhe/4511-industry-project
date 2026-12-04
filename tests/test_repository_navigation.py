"""No-search navigation to exact already-observed repository, invented I/O."""
import unittest
import test_archived_repository as fixtures
from closed_loop.archive_transport import ArchivedWebsiteProvider
from closed_loop.discovered_research import DiscoveredResearchProvider
from closed_loop.contracts import ResearchRequest
from closed_loop.guards import BudgetStopped
class NeverHTTP:
 def get(self,*args,**kwargs):raise AssertionError('No company-site fallback allowed')
class RepositoryNavigationTests(unittest.TestCase):
 def setup_provider(self,initial=None):
  case=fixtures.RepositoryTests();repo=case.build();self.case=case;self.discoveries=[]
  archive=ArchivedWebsiteProvider(case.req,case.gateway,case.budget,client=NeverHTTP(),max_requests=12)
  def discover(task):self.discoveries.append(task);raise AssertionError('No managed search expected')
  provider=DiscoveredResearchProvider(case.req,case.gateway,case.budget,discover,archive,repository_verifier=repo,initial_hint_source=initial(case) if initial else None)
  return provider,repo
 def test_link_metadata_is_bounded_copied_and_not_target_proof(self):
  provider,repo=self.setup_provider();hints=provider.link_hints()
  self.assertEqual(len(hints),1);hint=hints[0]
  self.assertEqual(hint['url'],fixtures.URL);self.assertFalse(hint['target_content_verified'])
  self.assertEqual(hint['found_in_source_id'],self.case.candidate.source_id)
  hint['path']='/tampered';self.assertEqual(repo.link_hints()[0]['path'],'/exampleorg/exampleco')
  self.assertFalse(self.case.http.calls);self.assertFalse(self.discoveries)
 def test_selected_observed_repository_path_avoids_managed_search(self):
  provider,repo=self.setup_provider();task=ResearchRequest('product','Inspect observed repository',self.case.req.company.company_id,source_path='/exampleorg/exampleco')
  candidates=provider.search(task);self.assertEqual(len(candidates),1)
  self.assertEqual(candidates[0].topic,fixtures.TOPIC)
  self.assertEqual(len(self.case.http.calls),2);self.assertEqual(self.case.budget.used,dict(model=0,search=2));self.assertFalse(self.discoveries)
 def test_ambiguous_same_path_across_origins_is_held_before_io(self):
  def initial(case):return (case.candidate,(dict(subject_id=case.req.company.company_id,url='https://exampleco.com/exampleorg/exampleco',path='/exampleorg/exampleco',label='Company page',observed_at=case.association.observed_at.isoformat(),found_in_source_id=case.candidate.source_id,target_content_verified=False),))
  provider,repo=self.setup_provider(initial);self.assertEqual(len(provider.link_hints()),2)
  task=ResearchRequest('product','Inspect observed path',self.case.req.company.company_id,source_path='/exampleorg/exampleco')
  self.assertEqual(provider.search(task),());self.assertFalse(self.case.http.calls);self.assertFalse(self.discoveries)
  self.assertEqual(provider.trace[-1]['reason'],'AMBIGUOUS_OBSERVED_SOURCE_PATH')
 def test_stopped_budget_does_not_release_repository_selectors(self):
  provider,repo=self.setup_provider();self.case.budget.stop('EXISTING_STOP')
  with self.assertRaisesRegex(BudgetStopped,'EXISTING_STOP'):provider.link_hints()
  self.assertFalse(self.case.http.calls);self.assertFalse(self.discoveries)
if __name__=='__main__':unittest.main()
