import subprocess,sys,threading,time,unittest
from unittest.mock import patch,MagicMock
from closed_loop.cancellable_executor import CancellableProcessExecutor,ExecutionCancelled,CleanupFailed

class CancellableExecutorTests(unittest.TestCase):
    def test_small_process_and_input(self):
        ex=CancellableProcessExecutor(threading.Event())
        code,out,err=ex.run([sys.executable,'-c','import sys;print(sys.stdin.read())'],b'hello',5)
        self.assertEqual(code,0);self.assertEqual(out.strip(),b'hello')
    def test_multiple_observation_timeouts_do_not_restart_or_resend_input(self):
        ex=CancellableProcessExecutor(threading.Event())
        code,out,err=ex.run([sys.executable,'-c','import time,sys;v=sys.stdin.read();time.sleep(.6);print(v)'],b'once',5)
        self.assertEqual(code,0);self.assertEqual(out.strip(),b'once')
    def test_cancel_before_dispatch(self):
        event=threading.Event();event.set();ex=CancellableProcessExecutor(event)
        with patch('subprocess.Popen') as spawn:
            with self.assertRaises(ExecutionCancelled):ex.run(['unused'],b'',1)
            spawn.assert_not_called()
    def test_cancel_running_real_process(self):
        event=threading.Event();timer=threading.Timer(.5,event.set);timer.start();self.addCleanup(timer.cancel)
        with self.assertRaises(ExecutionCancelled):
            CancellableProcessExecutor(event).run([sys.executable,'-c','import time;time.sleep(30)'],b'',5)
    def test_real_deadline_preserves_output(self):
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            CancellableProcessExecutor(threading.Event()).run([sys.executable,'-u','-c','import time;print("begun");time.sleep(30)'],b'',.6)
        self.assertIn(b'begun',caught.exception.output)
    def test_invalid_inputs_no_dispatch(self):
        ex=CancellableProcessExecutor(threading.Event())
        with patch('subprocess.Popen') as spawn:
            for timeout in [True,0,-1,float('nan'),float('inf')]:
                with self.subTest(timeout=timeout),self.assertRaises((ValueError,TypeError)):ex.run(['unused'],b'',timeout)
            spawn.assert_not_called()
    def test_failed_reap_is_not_reported_as_timeout_success(self):
        proc=MagicMock();proc.communicate.side_effect=subprocess.TimeoutExpired('x',1)
        ex=CancellableProcessExecutor(threading.Event())
        with patch.object(ex,'_terminate'),self.assertRaises(CleanupFailed):ex._cleanup_drain(proc)

if __name__=='__main__':unittest.main()
