import importlib.util,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from closed_loop.archive_transport import HTTPResponse
from closed_loop.offline_network import OfflineSocketGuard
spec=importlib.util.spec_from_file_location('collector',Path(__file__).parents[1]/'scripts/collect_fresh_sources_v6.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
class Ledger:
 def __init__(self):self.starts=[];self.ends=[]
 def start(self,*args):self.starts.append(args)
 def end(self,*args):self.ends.append(args)
 def usage(self):return {'test_only':True}
class CollectorTests(unittest.TestCase):
 def test_restricted_host_stops_all_following_requests_and_keeps_rows(self):
  with tempfile.TemporaryDirectory() as folder:
   root=Path(folder);base=root/module.BASE;base.mkdir(parents=True)
   cases=[dict(company_ref='marr-labs',name='Marr Labs',domain='www.marrlabs.com',original_declared_url='https://www.marrlabs.com/',yc_url='https://www.ycombinator.com/companies/marr-labs'),dict(company_ref='drymerge',name='DryMerge',domain='www.drymerge.com',original_declared_url='https://www.drymerge.com',yc_url='https://www.ycombinator.com/companies/drymerge')]
   (base/'fresh_retest_case_manifest_20261202.json').write_text(json.dumps({'cases':cases}))
   ledger=Ledger();calls=[]
   class Client:
    def get(self,url,timeout,max_bytes,check_deadline):
     calls.append(url);return HTTPResponse(403,url,{},b'restricted')
   with OfflineSocketGuard(),patch.object(module,'approved_fresh_phase',return_value=({'protocol_id':'synthetic','historical_cutoff':'2024-04-04T23:59:59+00:00'},ledger)):
    result=module.collect(root,lambda _:Client())
    self.assertEqual(len(calls),1);self.assertTrue(result['archive_host_restricted'])
    self.assertEqual(len(result['results']),4)
    self.assertTrue(all(r['status']=='SKIPPED_ARCHIVE_HOST_RESTRICTED' for r in result['results'][1:]),result['results'])
    self.assertEqual(ledger.ends[0][2],1)
    with self.assertRaises(FileExistsError):module.collect(root,lambda _:Client())
    self.assertEqual(len(calls),1)
