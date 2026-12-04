import unittest
from closed_loop.job_mcp import job_status_with_wait
from closed_loop.job_console import JobCommands
class Service:
 def __init__(self):self.status_value='RUNNING';self.waits=[]
 def status(self,job):
  if job!='known':raise ValueError('private detail')
  return {'job_id':job,'status':self.status_value}
 def wait(self,job,timeout):self.waits.append((job,timeout));self.status_value='SUCCEEDED';return True
class WaitTests(unittest.TestCase):
 def test_wait_observes_existing_job_completion(self):
  s=Service();r=job_status_with_wait(s,JobCommands(s),'known',10);self.assertEqual(r['result']['status'],'SUCCEEDED');self.assertEqual(s.waits,[('known',10)])
 def test_default_and_terminal_status_do_not_wait(self):
  s=Service();job_status_with_wait(s,JobCommands(s),'known');self.assertFalse(s.waits)
  s.status_value='FAILED';job_status_with_wait(s,JobCommands(s),'known',10);self.assertFalse(s.waits)
 def test_invalid_wait_never_calls_service(self):
  for invalid in (True,-1,11,1.5,'2',None):
   s=Service();self.assertFalse(job_status_with_wait(s,JobCommands(s),'known',invalid)['ok']);self.assertFalse(s.waits)
 def test_unknown_job_and_wait_error_sanitized(self):
  s=Service();r=job_status_with_wait(s,JobCommands(s),'unknown',10);self.assertFalse(r['ok']);self.assertFalse(s.waits)
  def broken(*args,**kwargs):raise RuntimeError('private detail')
  s.wait=broken;self.assertNotIn('private detail',str(job_status_with_wait(s,JobCommands(s),'known',10)))
if __name__=='__main__':unittest.main()
