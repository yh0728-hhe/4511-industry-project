import importlib.util,json,tempfile,unittest
from pathlib import Path

spec=importlib.util.spec_from_file_location('status',Path(__file__).with_name('build_supplementary_status.py'))
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)

class FullCohortStatus(unittest.TestCase):
    def test_real_cohort_rebuild_preserves_unknowns_and_temporal_scope(self):
        root=Path(__file__).resolve().parents[2]
        with tempfile.TemporaryDirectory() as folder:
            result=s.build(root,folder)
            records=json.loads((Path(folder)/'company_status.json').read_text(encoding='utf-8'))
            self.assertEqual(len(records),240)
            self.assertEqual(len({r['company_id'] for r in records}),240)
            self.assertEqual(result['directory_proxy_available'],228)
            self.assertEqual(result['historical_company_shutdown_declarations'],2)
            self.assertEqual(result['jeff_presumed_dead_at_cutoff'],0)
            self.assertEqual(result['strict_status_coverage'],'NOT_YET_ESTABLISHED_FOR_FULL_COHORT')
            abel=next(r for r in records if r['company_id']=='abel')
            self.assertEqual(abel['directory_status_proxy'],'Inactive')
            self.assertEqual(abel['historical_company_shutdown_declaration'],'UNKNOWN')
            quivr=next(r for r in records if r['company_id']=='quivr')
            self.assertEqual(quivr['historical_company_shutdown_declaration'],'UNKNOWN')
            self.assertIn('AFTER_CUTOFF',quivr['reviewed_current_status'])
            browser=next(r for r in records if r['company_id']=='browser-buddy')
            self.assertEqual(browser['acquisition_announcement_by_cutoff'],'YES')
            self.assertEqual(browser['acquisition_announcement_date'],'2026-03-27')
            self.assertEqual(browser['reviewed_acquirer'],'Exa')
            self.assertEqual(browser['disclosure_in_window'],'UNKNOWN')
            speck=next(r for r in records if r['company_id']=='speck')
            self.assertEqual(speck['acquisition_announcement_by_cutoff'],'YES')
            self.assertEqual(speck['acquisition_evidenced_by'],'2026-04-02')
            self.assertEqual(speck['acquisition_announcement_date'],'')
            self.assertEqual(speck['reviewed_acquirer'],'')
            self.assertFalse(result['funding_labels_changed'])
            before=(Path(folder)/'company_status.json').read_bytes()
            s.build(root,folder)
            self.assertEqual(before,(Path(folder)/'company_status.json').read_bytes())

if __name__=='__main__':unittest.main()
