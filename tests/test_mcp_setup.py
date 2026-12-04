import csv,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from closed_loop.mcp_setup import configuration,main

class MCPSetupTests(unittest.TestCase):
    def test_config_preserves_spaces_no_research_or_file_edits(self):
        with tempfile.TemporaryDirectory(prefix='mcp setup ') as folder:
            root=Path(folder);python=root/'python.exe';claude=root/'claude.exe';identity=root/'identity.csv';parent=root/'new sessions'
            python.write_bytes(b'');claude.write_bytes(b'')
            with identity.open('w',newline='',encoding='utf-8') as f:
                w=csv.writer(f);w.writerow(['Company Name','Company Website','YC Link']);w.writerow(['Synthetic','https://synthetic.example','https://www.ycombinator.com/companies/synthetic'])
            with patch('subprocess.Popen',side_effect=AssertionError('No processes allowed')):
                result=configuration(python=python,claude=claude,identity_csv=identity,session_parent=parent,company_refs=['synthetic'],repository=root,max_model_calls=6,max_search_reservations=2,max_seconds=120)
            self.assertEqual(result['args'][result['args'].index('--max-model-calls')+1],'6');self.assertEqual(result['args'][result['args'].index('--max-search-reservations')+1],'2');self.assertEqual(result['args'][result['args'].index('--max-seconds')+1],'120')
            self.assertEqual(result['command'],str(python));self.assertIn(str(parent),result['args']);self.assertIn('--session-parent',result['args'])
            self.assertEqual(Path(result['env']['PYTHONPATH']).resolve(),(root/'src').resolve());self.assertFalse(parent.exists())
            for limits in (dict(max_model_calls=0),dict(max_model_calls=25),dict(max_model_calls=True),dict(max_search_reservations=13),dict(max_seconds=481)):
                with self.assertRaises(ValueError):configuration(python=python,claude=claude,identity_csv=identity,session_parent=parent,company_refs=['synthetic'],repository=root,**limits)
            with self.assertRaisesRegex(ValueError,'ALLOWLIST'):
                configuration(python=python,claude=claude,identity_csv=identity,session_parent=parent,company_refs=['unapproved'],repository=root)
    def test_relative_paths_refused(self):
        with self.assertRaisesRegex(ValueError,'ABSOLUTE'):
            configuration(python='python',claude='claude',identity_csv='data.csv',session_parent='sessions',company_refs=['a'])
if __name__=='__main__':unittest.main()
