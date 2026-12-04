"""Regression for the observed unsupported NanoCorp full-body-read claim."""
import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from import_issuer_source_batches import import_run

class WorkerClaimTrustBoundary(unittest.TestCase):
    def test_excerpt_cannot_become_verified_body_or_accept_unassigned_company(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);repo=root/'repo';run=root/'run';batch=run/'batch-1'
            (repo/'coordination/tasks').mkdir(parents=True)
            (repo/'data/metadata/systematic_y_20261110').mkdir(parents=True)
            batch.mkdir(parents=True)
            task=dict(task_id='ISSUER-SOURCES-20261110',assignments=[dict(batch=1,company_ids=['nanocorp'])])
            (repo/'coordination/tasks/ISSUER-SOURCES-20261110.json').write_text(json.dumps(task))
            state=dict(status='QUEUE_COMPLETE',started_utc='2026-11-10T21:57:22Z',deadline_utc='2026-11-10T22:52:17Z',calls=[dict(batch=1,status='COMPLETED',started_utc='2026-11-10T21:57:22Z')])
            (run/'state.json').write_text(json.dumps(state))
            (batch/'stdout.jsonl').write_text(json.dumps(dict(type='result',subtype='success'))+'\n')
            (batch/'submitted_task.txt').write_text('BATCH INPUT\nBATCH 1\n'+json.dumps([dict(company_id='nanocorp',excerpt_is_complete_visible_text=False)]))
            claim=dict(company_id='nanocorp',sources_read=[dict(url='https://nanocorp.so/',read_status='BODY_READ')])
            (batch/'findings.json').write_text(json.dumps(dict(records=[claim,claim,dict(company_id='not-assigned') ])))
            result=import_run(repo,run)
            data=json.loads((repo/'data/metadata/systematic_y_20261110/issuer_batch_reviews.json').read_text())
            self.assertEqual(result['imported_company_records'],1)
            self.assertEqual(len(result['schema_errors']),2)
            source=data['records'][0]['sources_read'][0]
            self.assertEqual(source['reported_read_status'],'BODY_READ')
            self.assertEqual(source['read_status'],'EXCERPT_ONLY')
            self.assertFalse(data['financing_labels_changed'])
            self.assertTrue(data['root_review_required'])
