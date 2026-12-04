import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from closed_loop.job_registry import JobRegistry

class JobRegistryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)/'session';self.registry=JobRegistry(self.root)
    def test_success_and_detached_snapshot(self):
        row=self.registry.create('example-company');jid=row['job_id'];row['status']='FORGED'
        self.assertEqual(self.registry.get(jid)['status'],'QUEUED')
        self.registry.claim(jid);self.registry.finish(jid,True)
        self.assertEqual(self.registry.get(jid)['status'],'SUCCEEDED')
        saved=json.loads((self.root/jid/'status.json').read_text(encoding='utf-8'))
        self.assertEqual(saved['status'],'SUCCEEDED')
        self.assertEqual(self.registry.create('next-company')['status'],'QUEUED')
    def test_one_nonterminal_and_cancel_is_request(self):
        jid=self.registry.create('example')['job_id']
        with self.assertRaises(RuntimeError):self.registry.create('other')
        self.registry.claim(jid);self.registry.cancel(jid)
        self.assertEqual(self.registry.get(jid)['status'],'CANCELLING')
        with self.assertRaises(RuntimeError):self.registry.create('other')
        self.registry.acknowledge_cancel(jid)
        self.assertEqual(self.registry.get(jid)['status'],'CANCELLED')
    def test_shutdown_does_not_claim_process_termination(self):
        jid=self.registry.create('example')['job_id'];self.registry.claim(jid);self.registry.shutdown()
        self.assertEqual(self.registry.get(jid)['status'],'INTERRUPTED')
        with self.assertRaises(RuntimeError):self.registry.create('other')
    def test_no_resume_and_input_paths_rejected(self):
        with self.assertRaises((ValueError,FileExistsError)):JobRegistry(self.root)
        for bad in ['../escape','Example','x\n','x/y','',True]:
            with self.subTest(bad=bad),self.assertRaises((ValueError,TypeError)):self.registry.create(bad)
        for bad in ['../escape','a'*32+'\n','A'*32,'0'*32]:
            with self.subTest(bad=bad),self.assertRaises((ValueError,KeyError)):self.registry.get(bad)
    def test_write_failure_does_not_advance_state(self):
        jid=self.registry.create('example')['job_id']
        with patch('os.replace',side_effect=OSError('disk unavailable')):
            with self.assertRaises(OSError):self.registry.claim(jid)
        self.assertEqual(self.registry.get(jid)['status'],'QUEUED')
    def test_replaced_root_is_rejected(self):
        jid=self.registry.create('example')['job_id']
        old=self.root.with_name('old-session');self.root.rename(old);self.root.mkdir()
        with self.assertRaises(RuntimeError):self.registry.get(jid)
        with self.assertRaises(RuntimeError):self.registry.claim(jid)
        self.assertFalse((self.root/jid).exists())
    def test_concurrent_create_has_only_one_winner(self):
        from concurrent.futures import ThreadPoolExecutor
        def create(_):
            try:return self.registry.create('example')['job_id']
            except RuntimeError:return None
        with ThreadPoolExecutor(max_workers=8) as pool:results=list(pool.map(create,range(16)))
        self.assertEqual(sum(row is not None for row in results),1)
    def test_terminal_state_and_strict_success(self):
        jid=self.registry.create('example')['job_id'];self.registry.claim(jid)
        with self.assertRaises((ValueError,TypeError)):self.registry.finish(jid,1)
        self.registry.finish(jid,False)
        with self.assertRaises((ValueError,RuntimeError)):self.registry.claim(jid)
        self.registry.cancel(jid)
        self.assertEqual(self.registry.get(jid)['status'],'FAILED')

if __name__=='__main__':unittest.main()
