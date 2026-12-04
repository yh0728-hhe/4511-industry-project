import csv,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import Mock,patch
from closed_loop.historical_identity_parser import parse_historical_identities
from closed_loop.job_presets import load_company_catalog
from closed_loop.job_console import JobCommands,serve_console,main

def identity_bytes(**changes):
    row={'Company Name':'Original Name','Company Website':'https://www.original.example/?utm_source=yc','YC Link':'https://www.ycombinator.com/companies/original-name/','funding_y':'SECRET_LABEL','modern_name':'FUTURE_NAME'};row.update(changes)
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(row));writer.writeheader();writer.writerow(row)
    return stream.getvalue().encode()

class JobEntrypointTests(unittest.TestCase):
    def test_projection_preserves_original_host_and_omits_labels(self):
        result=parse_historical_identities(identity_bytes())[0]
        self.assertEqual(result['domain'],'www.original.example');self.assertEqual(result['company_ref'],'original-name')
        self.assertNotIn('SECRET_LABEL',json.dumps(result));self.assertNotIn('FUTURE_NAME',json.dumps(result))
    def test_bad_identity_does_not_invent_or_normalize(self):
        for value in ['http://user:pass@example.com','https://example.com:443/','https://example.com/#frag','https://localhost/']:
            with self.subTest(value=value),self.assertRaises(ValueError):parse_historical_identities(identity_bytes(**{'Company Website':value}))
        with self.assertRaises(ValueError):parse_historical_identities(identity_bytes(**{'YC Link':'https://www.ycombinator.com/companies/original-name\n'}))
    def test_malformed_csv_and_duplicate_reference_rejected(self):
        raw=identity_bytes();lines=raw.splitlines(keepends=True)
        with self.assertRaises(ValueError):parse_historical_identities(raw+lines[1])
        with self.assertRaises(ValueError):parse_historical_identities(b'Company Name,Company Website,YC Link\n"unterminated')
        with self.assertRaises(ValueError):parse_historical_identities(b'x'*1048577)
    def test_actual_catalog_is_identity_only_and_holds_redirector(self):
        root=Path(__file__).resolve().parents[1]
        c=load_company_catalog(root/'data/processed/w24_spreadsheet_2024-03-25.csv')
        self.assertEqual(c['identity_count'],240);self.assertEqual(len(c['presets']),239)
        self.assertEqual([r['company_ref'] for r in c['held']],['bitesight'])
        self.assertNotIn('bitesight',c['presets'])
        self.assertEqual(c['presets']['adagy-robotics']['company']['name'],'Adagy Robotics')
        for ref,cfg in c['presets'].items():
            self.assertEqual(set(cfg['company']),{'company_id','name','domain'})
            self.assertEqual(cfg['max_model_calls'],24);self.assertEqual(cfg['max_search_reservations'],12)
    def test_commands_reject_paths_and_extra_config_fields_before_service(self):
        service=Mock();commands=JobCommands(service)
        for request in [[],{'operation':[]},{'operation':'start_research','company_ref':'example','max_model_calls':999},{'operation':'job_report','job_id':'abc','path':'../x'}]:
            self.assertFalse(commands.handle(request)['ok'])
        service.submit.assert_not_called();service.report.assert_not_called()
    def test_console_duplicate_keys_and_request_bound(self):
        service=Mock();service.companies.return_value=[];out=io.StringIO()
        serve_console(JobCommands(service),io.StringIO('{"operation":"a","operation":"list_companies"}\n{"operation":"list_companies"}\n'),out)
        rows=[json.loads(x) for x in out.getvalue().splitlines()];self.assertEqual(rows[0]['error'],'INVALID_JSON');self.assertTrue(rows[1]['ok'])
        out=io.StringIO();serve_console(JobCommands(service),io.StringIO('x'*20000),out)
        self.assertEqual(json.loads(out.getvalue())['error'],'REQUEST_TOO_LARGE')
    def test_listing_never_constructs_service_or_authenticates(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'identities.csv';p.write_bytes(identity_bytes())
            with patch('closed_loop.job_console.ResearchJobService') as service,patch('closed_loop.job_console._resolve_executable') as executable,patch('sys.stdout',new_callable=io.StringIO) as stdout:
                self.assertEqual(main(['--identity-csv',str(p),'--list-companies']),0)
                self.assertEqual(len(json.loads(stdout.getvalue())['companies']),1)
                service.assert_not_called();executable.assert_not_called()

if __name__=='__main__':unittest.main()
