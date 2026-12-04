import csv,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from closed_loop.job_web import main,serve_web

def identities(path):
    with path.open('w',newline='',encoding='utf-8') as f:
        writer=csv.writer(f);writer.writerow(['Company Name','Company Website','YC Link']);writer.writerow(['Synthetic Company','https://sample.example','https://www.ycombinator.com/companies/sample'])

class WebEntrypointTests(unittest.TestCase):
 def test_listing_never_constructs_service_or_checks_cli(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'identities.csv';identities(p)
   with patch('closed_loop.job_web.ResearchJobService') as service,patch('closed_loop.job_web._resolve_executable') as exe,patch('sys.stdout',new_callable=io.StringIO) as stdout:
    self.assertEqual(main(['--identity-csv',str(p),'--list-companies']),0)
    self.assertEqual(len(json.loads(stdout.getvalue())['companies']),1);service.assert_not_called();exe.assert_not_called()
 def test_live_entry_requires_explicit_approval_root_and_allowlist(self):
  with patch('closed_loop.job_web.load_company_catalog') as catalog,patch('sys.stdout',new_callable=io.StringIO):
   self.assertEqual(main(['--identity-csv','unused']),1);catalog.assert_not_called()
 def test_unknown_or_duplicate_allowlist_rejected_before_cli(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'identities.csv';identities(p)
   for refs in (['unknown'],['sample','sample']):
    argv=['--identity-csv',str(p),'--session-root',str(Path(d)/'new'),'--approve-cli']
    for ref in refs:argv+=['--company-ref',ref]
    with patch('closed_loop.job_web._resolve_executable') as exe,patch('sys.stdout',new_callable=io.StringIO):
     self.assertEqual(main(argv),1);exe.assert_not_called()
 def test_allowlisted_service_is_passed_to_local_server_without_submit(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'identities.csv';identities(p)
   service=Mock()
   with patch('closed_loop.job_web._resolve_executable',return_value='fixture-cli'),patch('closed_loop.job_web.ResearchJobService',return_value=service) as factory,patch('closed_loop.job_web.serve_web',return_value=0) as serve:
    self.assertEqual(main(['--identity-csv',str(p),'--session-root',str(Path(d)/'new'),'--approve-cli','--company-ref','sample']),0)
    self.assertEqual(set(factory.call_args.args[1]),{'sample'});serve.assert_called_once();service.submit.assert_not_called()
 def test_keyboard_interrupt_closes_listener_and_waits_for_workers(self):
  service=Mock();service.drain.return_value=True;server=Mock(origin='http://127.0.0.1:1234');server.serve_forever.side_effect=KeyboardInterrupt
  output=io.StringIO();self.assertEqual(serve_web(service,output=output,server_factory=Mock(return_value=server)),0)
  server.server_close.assert_called_once();service.drain.assert_called_once_with(45);service.submit.assert_not_called()
  self.assertTrue(json.loads(output.getvalue().splitlines()[-1])['worker_cleanup_confirmed'])
 def test_bind_failure_and_uncertain_drain_are_not_success(self):
  for bind_fails in (True,False):
   service=Mock();service.drain.return_value=False;server=Mock(origin='http://127.0.0.1:1234');server.serve_forever.side_effect=KeyboardInterrupt
   factory=Mock(side_effect=OSError('private path')) if bind_fails else Mock(return_value=server)
   output=io.StringIO();self.assertEqual(serve_web(service,output=output,server_factory=factory),2)
   self.assertNotIn('private path',output.getvalue());self.assertFalse(json.loads(output.getvalue().splitlines()[-1])['worker_cleanup_confirmed'])
if __name__=='__main__':unittest.main()
