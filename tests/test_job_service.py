import json,sys,tempfile,threading,unittest
from pathlib import Path
from unittest.mock import patch
from test_discovery_workflow import config
from closed_loop.job_service import ResearchJobService
from closed_loop.cancellable_executor import CleanupFailed

class JobServiceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)/'session'
        for name,value in [('_forbidden_env_present',False),('_verify_subscription_auth',True)]:
            p=patch('closed_loop.job_service.'+name,return_value=value);p.start();self.addCleanup(p.stop)
    def service(self):return ResearchJobService(self.root,{'example':config()},executable='fixture-cli',approved=True)
    def test_real_engine_and_report_with_injected_io(self):
        from closed_loop.native_fixture import NativeFixtureBackend
        from closed_loop.offline_network import OfflineSocketGuard
        from test_discovered_research import DiscoveryHTTP,FakeDiscoveryAgent,discovery_result,GOOD_URL
        cfg=config();cfg['max_specialists']=2
        service=ResearchJobService(self.root,{'example':cfg},executable='fixture-cli',approved=True)
        def sources(req,exe,**options):
            return lambda task,budget,root:FakeDiscoveryAgent(req,budget,discovery_result([GOOD_URL]))
        with OfflineSocketGuard(),patch('closed_loop.job_service.make_backend_factory',return_value=lambda budget,root:NativeFixtureBackend()),patch('closed_loop.job_service.make_discovery_factory',side_effect=sources),patch('closed_loop.job_service.ArchiveHTTPClient',side_effect=lambda **kw:DiscoveryHTTP()):
            jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,10))
        self.assertEqual(service.status(jid)['status'],'SUCCEEDED',service._failure_types)
        report=service.report(jid)
        self.assertEqual(report['company_name'],'Synthetic Company')
        self.assertEqual(report['admitted_context_count'],1)
        self.assertFalse(report['admissible_as_new_evidence'])
        self.assertTrue((self.root/jid/'report'/'report.html').is_file())
    def test_auth_rejected_before_engine(self):
        service=self.service()
        with patch('closed_loop.job_service._verify_subscription_auth',return_value=False),patch('closed_loop.job_service.execute_discovery_run') as engine:
            row=service.submit('example');self.assertTrue(service.wait(row['job_id'],5));engine.assert_not_called()
        st=service.status(row['job_id'])
        self.assertEqual(st['status'],'FAILED')
        self.assertEqual(st['failure_reason'],'CLAUDE_LOGIN_NOT_VERIFIED');self.assertIn('sign in',st['hint'])
    def test_api_routing_env_refusal_has_readable_reason(self):
        service=self.service()
        with patch('closed_loop.job_service._forbidden_env_present',return_value=True),patch('closed_loop.job_service.execute_discovery_run') as engine:
            row=service.submit('example');self.assertTrue(service.wait(row['job_id'],5));engine.assert_not_called()
        st=service.status(row['job_id'])
        self.assertEqual((st['status'],st['failure_reason']),('FAILED','API_ROUTING_ENV_PRESENT'))
        self.assertIn('ANTHROPIC_BASE_URL',st['hint'])
    def test_internal_failure_reason_is_generic_and_success_has_none(self):
        service=self.service()
        with patch('closed_loop.job_service.execute_discovery_run',side_effect=ValueError('secret path C:/x')):
            jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,5))
        st=service.status(jid)
        self.assertEqual(st['failure_reason'],'RUN_FAILED');self.assertNotIn('secret',json.dumps(st))
    def test_completed_report_and_detachment(self):
        service=self.service();seen=[]
        def engine(**kw):
            seen.append(kw);return {'status':'DISCOVERY_RUNTIME_EXECUTED'}
        def export(root,output):
            output.mkdir();(output/'report.json').write_text(json.dumps({'schema':'fixture-report','sources':[]}))
        with patch('closed_loop.job_service.execute_discovery_run',side_effect=engine),patch('closed_loop.job_service.export_saved_report',side_effect=export):
            jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,5))
        self.assertEqual(service.status(jid)['status'],'SUCCEEDED',service._failure_types)
        self.assertNotIn('failure_reason',service.status(jid))
        result=service.report(jid);result['sources'].append('forged');self.assertEqual(service.report(jid)['sources'],[])
        self.assertEqual(seen[0]['request'].max_model_calls,24)
        self.assertEqual(seen[0]['request'].as_of.isoformat(),'2024-04-04T23:59:59+00:00')
    def test_cancel_real_transport_child_through_engine(self):
        service=self.service();started=threading.Event()
        def engine(**kw):
            # Exercise exactly the recorder/executor used for source transport,
            # substituting only a harmless sleeping Python child for HTTP.
            root=kw['output_dir'];root.mkdir();started.set()
            kw['http_client'].executor.run([sys.executable,'-c','import time;time.sleep(30)'],b'',5)
            return {'status':'DISCOVERY_RUNTIME_EXECUTED'}
        with patch('closed_loop.job_service.execute_discovery_run',side_effect=engine):
            jid=service.submit('example')['job_id'];self.assertTrue(started.wait(3))
            row=service.cancel(jid);self.assertIn(row['status'],('CANCELLING','CANCELLED'))
            self.assertTrue(service.wait(jid,10))
        self.assertEqual(service.status(jid)['status'],'CANCELLED')
        with self.assertRaises(RuntimeError):service.report(jid)
    def test_cleanup_failure_closes_service_and_retains_uncertainty(self):
        service=self.service()
        def engine(**kw):
            root=kw['output_dir'];root.mkdir()
            with patch('closed_loop.job_service.CancellableProcessExecutor.run',side_effect=CleanupFailed()):
                kw['http_client'].executor.run(['fixture'],b'',1)
        with patch('closed_loop.job_service.execute_discovery_run',side_effect=engine):
            jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,5))
        self.assertEqual(service.status(jid)['status'],'INTERRUPTED')
        with self.assertRaises(RuntimeError):service.submit('example')
    def test_reject_unapproved_or_unknown_company(self):
        with self.assertRaises(PermissionError):ResearchJobService(self.root,{'example':config()},executable='fixture')
        self.assertFalse(self.root.exists());service=self.service()
        with self.assertRaises(ValueError):service.submit('../arbitrary-config')
        service.close()
        with self.assertRaises(RuntimeError):service.submit('example')
    def test_report_export_failure_is_failed_not_success(self):
        service=self.service()
        with patch('closed_loop.job_service.execute_discovery_run',return_value={'status':'DISCOVERY_RUNTIME_EXECUTED'}),patch('closed_loop.job_service.export_saved_report',side_effect=ValueError('unsafe details')):
            jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,5))
        self.assertEqual(service.status(jid)['status'],'FAILED')
        self.assertNotIn('unsafe',json.dumps(service.status(jid)))

    def test_restricted_sources_and_call_cap_export_limited_real_engine_reports(self):
        from closed_loop.native_fixture import NativeFixtureBackend
        from closed_loop.offline_network import OfflineSocketGuard
        from test_discovered_research import DiscoveryHTTP,FakeDiscoveryAgent,discovery_result,GOOD_URL
        for label,code,cap,reason in [('source403',403,24,'ARCHIVE_ACCESS_RESTRICTED'),('source429',429,24,'ARCHIVE_RATE_LIMITED'),('budget',None,1,'CALL_CAP')]:
            with self.subTest(label=label):
                cfg=config();cfg.update(max_model_calls=cap,max_specialists=2)
                service=ResearchJobService(self.root.parent/label,{'example':cfg},executable='fixture-cli',approved=True)
                def sources(req,exe,**options):return lambda task,budget,root:FakeDiscoveryAgent(req,budget,discovery_result([GOOD_URL]))
                with OfflineSocketGuard(),patch('closed_loop.job_service.make_backend_factory',return_value=lambda budget,root:NativeFixtureBackend()),patch('closed_loop.job_service.make_discovery_factory',side_effect=sources),patch('closed_loop.job_service.ArchiveHTTPClient',side_effect=lambda **kw:DiscoveryHTTP(restrict_path='/pricing' if code else None,restrict_status=code or 429)):
                    jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,10))
                self.assertEqual(service.status(jid)['status'],'SUCCEEDED',service._failure_types)
                report=service.report(jid);self.assertEqual(report['decision'],'MORE_DILIGENCE');self.assertEqual(report['execution_status'],'DISCOVERY_RUNTIME_STOPPED');self.assertEqual(report['stop_reason'],reason)
                self.assertEqual(report['admitted_context_count'],1 if code is None else 0);self.assertFalse(report['admissible_as_new_evidence'])
                self.assertTrue(any('incomplete' in t or 'restricted' in t or 'rate-limited' in t for t in report['limitations']))
                self.assertTrue(service.drain(5))
    def test_stopped_investment_proposal_is_not_released(self):
        service=self.service()
        with patch('closed_loop.job_service.execute_discovery_run',return_value={'status':'DISCOVERY_RUNTIME_STOPPED','decision':'INVEST'}),patch('closed_loop.job_service.export_saved_report') as export:
            jid=service.submit('example')['job_id'];self.assertTrue(service.wait(jid,5));export.assert_not_called()
        self.assertEqual(service.status(jid)['status'],'FAILED')

if __name__=='__main__':unittest.main()
