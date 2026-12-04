"""Regression controls for the user's three-different-days requirement."""
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('history',Path(__file__).with_name('website_check_history.py'))
h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)

def row(day,code=404,url='https://example.com',hour='12'):
    return dict(company_id='company',url=url,observed_utc=f'2026-11-{day}T{hour}:00:00+00:00',http_status=code)

class DifferentDays(unittest.TestCase):
    def test_three_retries_same_day_do_not_satisfy_rule(self):
        result=h.summarize([row('10',hour=x) for x in ['12','14','18']],'company','example.com')
        self.assertEqual(result['distinct_check_days'],1)
        self.assertFalse(result['three_different_days_checked'])

    def test_calendar_day_uses_local_time_not_utc_midnight(self):
        self.assertEqual(h.check_day('2026-11-10T02:00:00Z'),'2026-11-09')
        with self.assertRaises(ValueError):h.check_day('2026-11-10T02:00:00')

    def test_three_days_still_do_not_assign_death_or_funding(self):
        result=h.summarize([row(x) for x in ['07','09','10']],'company','example.com')
        self.assertTrue(result['sustained_access_failure_observed'])
        self.assertEqual(result['presumed_dead'],'NOT_ESTABLISHED')
        self.assertEqual(result['confirmed_shutdown'],'NOT_ESTABLISHED')
        self.assertNotIn('funding',result)

    def test_access_denial_is_not_outage(self):
        result=h.summarize([row(x,403) for x in ['07','09','10']],'company','example.com')
        self.assertTrue(result['three_different_days_checked'])
        self.assertFalse(result['sustained_access_failure_observed'])

    def test_success_on_any_sampled_day_defeats_continuous_failure(self):
        checks=[row('07'),row('09'),row('10'),row('09',200)]
        self.assertFalse(h.summarize(checks,'company','example.com')['sustained_access_failure_observed'])

    def test_rebrand_host_does_not_count_as_third_day_of_old_host(self):
        checks=[row('07'),row('09'),row('10',url='https://new-domain.com')]
        self.assertEqual(h.summarize(checks,'company','example.com')['distinct_check_days'],2)

    def test_unfinished_reservation_does_not_become_observation(self):
        checks=[row('07'),row('09'),row('10')];checks[-1]['status']='RESERVED_NOT_COMPLETED'
        self.assertEqual(h.summarize(checks,'company','example.com')['distinct_check_days'],2)

if __name__=='__main__':unittest.main()
