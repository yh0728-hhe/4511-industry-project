import os,subprocess,sys,tempfile,unittest
from pathlib import Path
from closed_loop.session_parent import SessionParent

class SessionParentTests(unittest.TestCase):
    def test_restart_uses_new_child_preserves_old_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            first=SessionParent(folder);old=first.session_root;old.mkdir();(old/'evidence.txt').write_text('kept');first.close()
            second=SessionParent(folder)
            try:
                self.assertNotEqual(second.session_root,old)
                self.assertFalse(second.session_root.exists())
                self.assertEqual((old/'evidence.txt').read_text(),'kept')
            finally:second.close()
    def test_second_process_blocked_then_os_releases_on_crash(self):
        with tempfile.TemporaryDirectory() as folder:
            child=subprocess.Popen([sys.executable,'-u','-c',"import sys;from closed_loop.session_parent import SessionParent;p=SessionParent(sys.argv[1]);print('READY',flush=True);sys.stdin.read()",folder],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src')})
            try:
                self.assertEqual(child.stdout.readline().strip(),'READY')
                with self.assertRaisesRegex(RuntimeError,'ALREADY_OWNED'):SessionParent(folder)
            finally:
                child.kill();child.communicate(timeout=10)
            lease=SessionParent(folder);lease.close()
    def test_uncertain_cleanup_keeps_lock_in_process(self):
        # Run in a child so retained OS handles are released before temp cleanup.
        with tempfile.TemporaryDirectory() as folder:
            result=subprocess.run([sys.executable,'-c',"import sys;from closed_loop.session_parent import SessionParent;p=SessionParent(sys.argv[1]);p.close(clean=False)\ntry:SessionParent(sys.argv[1])\nexcept RuntimeError:sys.exit(0)\nelse:sys.exit(9)",folder],env={**os.environ,'PYTHONPATH':str(Path(__file__).resolve().parents[1]/'src')},timeout=10)
            self.assertEqual(result.returncode,0)
            lease=SessionParent(folder);lease.close()
if __name__=='__main__':unittest.main()
