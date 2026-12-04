"""Offline tests for the one-command MCP entry point; no server, model or network."""
import io, json, tempfile, unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parents[1] / 'src'))
from closed_loop import mcp_entry


class McpEntryTests(unittest.TestCase):
    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = mcp_entry.main(list(argv))
        return code, out.getvalue(), err.getvalue()

    def test_bundled_identity_list_has_no_outcome_columns(self):
        header = mcp_entry.bundled_identity_csv().read_text(encoding='utf-8').splitlines()[0]
        self.assertEqual(header, 'Company Name,Company Website,YC Link')

    def test_list_companies_excludes_reserved_and_starts_nothing(self):
        code, out, _ = self.run_main('--list-companies')
        self.assertEqual(code, 0)
        d = json.loads(out)
        refs = {c['company_ref'] for c in d['companies']}
        self.assertFalse(refs & set(mcp_entry.RESERVED_FOR_EVALUATION))
        self.assertEqual(d['available'], len(refs))
        self.assertEqual(d['status'], 'COMPATIBILITY_PREVIEW_NOT_QUALITY_ACCEPTED')

    def test_reserved_or_unknown_company_rejected(self):
        for ref in ('resonance', 'no-such-company'):
            code, _, err = self.run_main('--company-ref', ref, '--list-companies')
            self.assertEqual(code, 1)
            self.assertIn('UNKNOWN_OR_RESERVED_COMPANY', err)

    def test_explicit_allowlist_is_honoured(self):
        code, out, _ = self.run_main('--company-ref', 'abel', '--company-ref', 'abel', '--list-companies')
        self.assertEqual(code, 0)
        self.assertEqual([c['company_ref'] for c in json.loads(out)['companies']], ['abel'])

    def test_session_folder_falls_back_when_owned(self):
        seen = []
        def opener(folder):
            seen.append(Path(folder).name)
            if len(seen) < 3:
                raise RuntimeError('SESSION_PARENT_ALREADY_OWNED')
            return folder
        got = mcp_entry.acquire_session_parent('home', opener=opener)
        self.assertEqual(seen, ['sessions', 'sessions-2', 'sessions-3'])
        self.assertEqual(Path(got).name, 'sessions-3')

    def test_session_folder_other_errors_not_masked_and_limit_enforced(self):
        def broken(folder): raise RuntimeError('SESSION_LOCK_REJECTED')
        with self.assertRaises(RuntimeError) as ctx:
            mcp_entry.acquire_session_parent('home', opener=broken)
        self.assertIn('SESSION_LOCK_REJECTED', str(ctx.exception))
        def owned(folder): raise RuntimeError('SESSION_PARENT_ALREADY_OWNED')
        with self.assertRaises(RuntimeError) as ctx:
            mcp_entry.acquire_session_parent('home', opener=owned, limit=3)
        self.assertIn('ALL_SESSION_FOLDERS_IN_USE', str(ctx.exception))

    def test_real_session_parent_second_owner_gets_next_folder(self):
        with tempfile.TemporaryDirectory() as tmp:
            first = mcp_entry.acquire_session_parent(tmp)
            try:
                second = mcp_entry.acquire_session_parent(tmp)
                try:
                    self.assertEqual(first.root.name, 'sessions')
                    self.assertEqual(second.root.name, 'sessions-2')
                finally:
                    second.close()
            finally:
                first.close()

    def test_home_env_override(self):
        import os
        old = os.environ.get('CLOSED_LOOP_RESEARCH_HOME')
        os.environ['CLOSED_LOOP_RESEARCH_HOME'] = 'X:/somewhere'
        try:
            self.assertEqual(mcp_entry.default_home(), Path('X:/somewhere'))
        finally:
            if old is None: os.environ.pop('CLOSED_LOOP_RESEARCH_HOME')
            else: os.environ['CLOSED_LOOP_RESEARCH_HOME'] = old


if __name__ == '__main__':
    unittest.main()
