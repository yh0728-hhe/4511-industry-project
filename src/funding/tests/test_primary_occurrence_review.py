import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import build_primary_occurrence_review as review

class ActualTimelineClaims(unittest.TestCase):
    def test_month_precision_is_preserved_without_sec_promotion(self):
        repo=Path(__file__).resolve().parents[3]
        with tempfile.TemporaryDirectory() as folder:
            manifest=review.build(repo,folder)
            rows=json.loads((Path(folder)/'company_occurrence_claims.json').read_text(encoding='utf-8'))
            self.assertEqual(manifest['issuer_reported_in_window_occurrence'],2)
            self.assertFalse(manifest['production_labels_changed'])
            for cid in ['retell-ai','yondu']:
                row=next(r for r in rows if r['company_id']==cid)
                self.assertEqual(row['occurrence_value'],'2024-05')
                self.assertEqual(row['occurrence_precision'],'MONTH')
                self.assertEqual(row['occurrence_interval_lower'],'2024-05-01')
                self.assertEqual(row['occurrence_interval_upper'],'2024-05-31')
                self.assertNotEqual(row['occurrence_interval_lower'],row['occurrence_interval_upper'])
                self.assertFalse(row['main_transaction_label_changed'])
            held=next(r for r in rows if r['company_id']=='cocrafter')
            self.assertEqual(held['interval_relation'],'WHOLLY_IN_WINDOW')
            self.assertEqual(held['review_disposition'],'ISSUANCE_SCOPE_NOT_ESTABLISHED')
            boundary=next(r for r in rows if r['company_id']=='aftercare')
            self.assertEqual(boundary['occurrence_value'],'2024-04')
            self.assertEqual(boundary['interval_relation'],'WINDOW_UNDETERMINED')
            self.assertEqual(boundary['review_disposition'],'REVIEWABLE_DISCLOSURE_ONLY')

if __name__=='__main__':unittest.main()
