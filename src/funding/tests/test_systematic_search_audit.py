import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build_systematic_search_audit as audit

class SearchExecutionIsNotOutcome(unittest.TestCase):
    def test_draft_cannot_certify_unexecuted_search_or_unread_body(self):
        c=dict(channel='PRESS',status='BODY_READ',queries=['invented'],
            sources=[dict(url='https://example.org/a',read_status='BODY_READ')])
        r=audit.supported_check(c,dict(queries=[],fetches=[]))
        self.assertEqual(r['status'],'NOT_CHECKED_UNSUPPORTED_DRAFT_CLAIM')
        self.assertEqual(r['sources'][0]['read_status'],'UNVERIFIED_WORKER_READ_CLAIM')
        r=audit.supported_check(c,dict(queries=['invented'],fetches=[dict(url='https://example.org/a',result_present=True,is_error=True)]))
        self.assertEqual(r['status'],'LEAD_ONLY_NO_CONFIRMED_FETCH_BODY')
        self.assertFalse(r['root_verified'])

    def test_full_cohort_audit_preserves_pending_and_never_creates_negatives(self):
        repo=Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as folder:
            m=audit.build(repo,folder);path=Path(folder)/'company_search_audit.json';first=path.read_bytes()
            rows=json.loads(first)
            self.assertEqual(len({r['company_id'] for r in rows}),240)
            self.assertEqual(sum(r['assigned_new_pass'] for r in rows),139)
            self.assertEqual(m['target_companies_with_executed_query']+m['target_companies_still_missing_documented_query'],139)
            self.assertTrue(all(not r['negative_label_assigned'] and not r['fully_exhaustive_search_certified'] for r in rows))
            audit.build(repo,folder);self.assertEqual(first,path.read_bytes())
