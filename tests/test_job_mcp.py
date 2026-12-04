"""Real SDK transport and engine integration with offline injected I/O."""
import importlib.util
import unittest
from closed_loop.job_mcp import create_mcp_server, serve_mcp
from unittest.mock import patch


class FakeService:
    def __init__(self): self.starts = 0; self.drains = 0
    def companies(self): return [{"company_ref": "synthetic", "name": "Synthetic"}]
    def submit(self, ref):
        if ref != "synthetic": raise ValueError("private detail")
        self.starts += 1
        return {"job_id": "opaque-1", "status": "RUNNING"}
    def status(self, job): return {"job_id": job, "status": "RUNNING"}
    def report(self, job): raise RuntimeError("private path")
    def cancel(self, job): return {"job_id": job, "status": "CANCELLING"}
    def drain(self, timeout): self.drains += 1; return True


@unittest.skipUnless(importlib.util.find_spec("mcp"), "optional MCP SDK not installed")
class MCPTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_client_roundtrip(self):
        from mcp.client import Client
        service = FakeService()
        async with Client(create_mcp_server(service)) as client:
            tools = await client.list_tools()
            self.assertEqual({t.name for t in tools.tools},
                {"list_companies", "start_research", "job_status", "job_report", "cancel_research"})
            self.assertEqual(service.starts, 0)
            denied = await client.call_tool("start_research", {"company_ref": "synthetic"})
            self.assertIn("EXPLICIT_CLI_USAGE_CONFIRMATION_REQUIRED", str(denied))
            self.assertEqual(service.starts, 0)
            for invalid in ("true", "yes", 1):
                rejected = await client.call_tool("start_research", {"company_ref":"synthetic", "confirm_cli_usage":invalid})
                self.assertTrue(rejected.is_error)
                self.assertEqual(service.starts, 0)
            started = await client.call_tool("start_research", {"company_ref": "synthetic", "confirm_cli_usage": True})
            self.assertIn("opaque-1", str(started)); self.assertEqual(service.starts, 1)
            for name in ("job_status", "job_report", "cancel_research"):
                result = await client.call_tool(name, {"job_id": "opaque-1"})
                self.assertNotIn("private path", str(result))
            self.assertEqual(service.starts, 1)

    async def test_main_stdio_restart_with_fixed_session_parent(self):
        import asyncio, csv, json, os, sys, tempfile
        from pathlib import Path
        from mcp.client import Client
        from mcp.client.stdio import StdioServerParameters
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);identity=root/'identities.csv';parent=root/'sessions'
            with identity.open('w',newline='',encoding='utf-8') as f:
                writer=csv.writer(f);writer.writerow(['Company Name','Company Website','YC Link'])
                writer.writerow(['Synthetic','https://synthetic.example','https://www.ycombinator.com/companies/synthetic'])
            repo=Path(__file__).resolve().parents[1]
            params=StdioServerParameters(command=sys.executable,args=['-m','closed_loop.job_mcp','--identity-csv',str(identity),'--session-parent',str(parent),'--company-ref','synthetic','--claude-executable',sys.executable,'--approve-cli'],env={'PYTHONPATH':str(repo/'src')})
            previous=set()
            for _ in range(2):
                async with Client(params,read_timeout_seconds=10) as client:
                    self.assertEqual(len((await client.list_tools()).tools),5)
                    result=await client.call_tool('list_companies',{})
                    self.assertIn('Synthetic',str(result))
                    denied=await client.call_tool('start_research',{'company_ref':'synthetic'})
                    self.assertIn('EXPLICIT_CLI_USAGE_CONFIRMATION_REQUIRED',str(denied))
                current={p.name for p in parent.glob('session-*')}
                self.assertEqual(len(current-previous),1)
                self.assertTrue(previous.issubset(current));previous=current
            self.assertEqual(len(previous),2)
            # No confirmation, no job directory, no model or auth subprocess.
            for session in parent.glob('session-*'):
                self.assertFalse(any(p.is_dir() for p in session.iterdir()))

    async def test_transport_failure_drains(self):
        service = FakeService()
        with patch("closed_loop.job_mcp.create_mcp_server") as factory:
            factory.return_value.run.side_effect = RuntimeError("transport failed")
            self.assertEqual(serve_mcp(service), 2)
        self.assertEqual(service.drains, 1)

    async def test_stdio_subprocess_eof_drains(self):
        import asyncio, json, os, sys, tempfile
        from pathlib import Path
        from mcp.client import Client
        from mcp.client.stdio import StdioServerParameters
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            receipt = root / "cleanup.json"
            child = root / "synthetic_server.py"
            child.write_text("from pathlib import Path\nimport json, sys\n"
                "from test_job_mcp import FakeService\n"
                "from closed_loop.job_mcp import serve_mcp\n"
                "s=FakeService()\ncode=serve_mcp(s)\n"
                "Path(sys.argv[1]).write_text(json.dumps({'code':code,'drains':s.drains,'starts':s.starts}))\n"
                "raise SystemExit(code)\n", encoding="utf-8")
            repo = Path(__file__).resolve().parents[1]
            params = StdioServerParameters(command=sys.executable,
                args=[str(child), str(receipt)],
                env={"PYTHONPATH": os.pathsep.join([str(repo/'src'), str(repo/'tests')])})
            async with Client(params, read_timeout_seconds=10) as client:
                tools = await client.list_tools()
                self.assertEqual(len(tools.tools), 5)
                result = await client.call_tool("start_research", {"company_ref":"synthetic", "confirm_cli_usage":True})
                self.assertIn("opaque-1", str(result))
            for _ in range(50):
                if receipt.exists(): break
                await asyncio.sleep(.1)
            self.assertTrue(receipt.exists(), "server EOF cleanup receipt missing")
            self.assertEqual(json.loads(receipt.read_text()), {"code":0,"drains":1,"starts":1})


    async def test_stdio_disconnect_cancels_real_service_transport_child(self):
        import asyncio, json, os, sys, tempfile
        from pathlib import Path
        from mcp.client import Client
        from mcp.client.stdio import StdioServerParameters
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            child = root / "real_service_server.py"
            marker = root / "child_started"
            receipt = root / "cleanup.json"
            child.write_text("""import json, sys
from pathlib import Path
from unittest.mock import patch
from test_discovery_workflow import config
from closed_loop.job_service import ResearchJobService
from closed_loop.job_mcp import serve_mcp
root=Path(sys.argv[1])
service=ResearchJobService(root/'session',{'example':config()},executable='fixture-cli',approved=True)
def engine(**kw):
    print('synthetic worker stdout noise',flush=True)
    kw['output_dir'].mkdir()
    program="from pathlib import Path; import time; Path("+repr(str(root/'child_started'))+").write_text('ready'); time.sleep(30)"
    kw['http_client'].executor.run([sys.executable,'-c',program],b'',25)
    return {'status':'DISCOVERY_RUNTIME_EXECUTED'}
with patch('closed_loop.job_service._forbidden_env_present',return_value=False), patch('closed_loop.job_service._verify_subscription_auth',return_value=True), patch('closed_loop.job_service.execute_discovery_run',side_effect=engine):
    code=serve_mcp(service)
job_ids=list(service._threads)
receipt={'code':code,'workers_dead':all(not t.is_alive() for t in service._threads.values()),'statuses':[service.status(j)['status'] for j in job_ids]}
(root/'cleanup.json').write_text(json.dumps(receipt))
raise SystemExit(code)
""", encoding="utf-8")
            repo=Path(__file__).resolve().parents[1]
            params=StdioServerParameters(command=sys.executable,args=[str(child),str(root)],
                env={"PYTHONPATH":os.pathsep.join([str(repo/'src'),str(repo/'tests')])})
            async with Client(params,read_timeout_seconds=10) as client:
                started=await client.call_tool("start_research",{"company_ref":"example","confirm_cli_usage":True})
                self.assertFalse(started.is_error, str(started))
                for _ in range(80):
                    if marker.exists(): break
                    await asyncio.sleep(.05)
                self.assertTrue(marker.exists(), "harmless transport child did not actually start")
            for _ in range(100):
                if receipt.exists(): break
                await asyncio.sleep(.05)
            self.assertTrue(receipt.exists(), "real service EOF cleanup receipt missing")
            result=json.loads(receipt.read_text())
            self.assertEqual(result,{"code":0,"workers_dead":True,"statuses":["CANCELLED"]})



    async def test_mcp_real_engine_report_with_offline_io(self):
        import asyncio, json, tempfile
        from pathlib import Path
        from mcp.client import Client
        from closed_loop.job_service import ResearchJobService
        from closed_loop.native_fixture import NativeFixtureBackend
        from closed_loop.offline_network import OfflineSocketGuard
        from test_discovery_workflow import config
        from test_discovered_research import DiscoveryHTTP, FakeDiscoveryAgent, discovery_result, GOOD_URL
        cfg=config(); cfg["max_specialists"]=2
        def sources(req, exe, **options):
            return lambda task,budget,root: FakeDiscoveryAgent(req,budget,discovery_result([GOOD_URL]))
        def payload(result):
            self.assertFalse(result.is_error, str(result))
            return json.loads(result.content[0].text)
        with tempfile.TemporaryDirectory() as folder:
            service=ResearchJobService(Path(folder)/"session",{"example":cfg},executable="fixture-cli",approved=True)
            try:
                with OfflineSocketGuard(), patch("closed_loop.job_service._forbidden_env_present",return_value=False), patch("closed_loop.job_service._verify_subscription_auth",return_value=True), patch("closed_loop.job_service.make_backend_factory",return_value=lambda budget,root:NativeFixtureBackend()), patch("closed_loop.job_service.make_discovery_factory",side_effect=sources), patch("closed_loop.job_service.ArchiveHTTPClient",side_effect=lambda **kw:DiscoveryHTTP()):
                    async with Client(create_mcp_server(service)) as client:
                        started=payload(await client.call_tool("start_research",{"company_ref":"example","confirm_cli_usage":True}))
                        self.assertTrue(started["ok"])
                        jid=started["result"]["job_id"]
                        for _ in range(200):
                            state=payload(await client.call_tool("job_status",{"job_id":jid}))["result"]
                            if state["status"] in {"SUCCEEDED","FAILED","CANCELLED","INTERRUPTED"}: break
                            await asyncio.sleep(.025)
                        self.assertEqual(state["status"],"SUCCEEDED",service._failure_types)
                        unknown=payload(await client.call_tool("job_status",{"job_id":"0"*32}))
                        self.assertEqual(unknown,{"ok":False,"error":"UNKNOWN_OR_INVALID_REFERENCE"})
                        report=payload(await client.call_tool("job_report",{"job_id":jid}))["result"]
                        self.assertEqual(report["company_name"],"Synthetic Company")
                        self.assertEqual(report["admitted_context_count"],1)
                        self.assertFalse(report["admissible_as_new_evidence"])
                        self.assertTrue((Path(folder)/"session"/jid/"report"/"report.html").is_file())
            finally:
                self.assertTrue(service.drain(10))


class MCPEntrypointTests(unittest.TestCase):
    def test_unapproved_start_is_stderr_only(self):
        import io
        from closed_loop.job_mcp import main
        with patch("sys.stdout", new_callable=io.StringIO) as out, patch("sys.stderr", new_callable=io.StringIO) as err:
            self.assertEqual(main(["--identity-csv","unused"]),1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("EXPLICIT_CLI_APPROVAL", err.getvalue())

    def test_list_without_sdk_service_or_cli(self):
        import csv, io, json, tempfile
        from pathlib import Path
        from closed_loop.job_mcp import main
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"identities.csv"
            with path.open("w",newline="",encoding="utf-8") as stream:
                writer=csv.writer(stream)
                writer.writerow(["Company Name","Company Website","YC Link"])
                writer.writerow(["Synthetic","https://synthetic.example","https://www.ycombinator.com/companies/synthetic"])
            with patch("closed_loop.job_mcp.ResearchJobService") as service, patch("closed_loop.job_mcp._resolve_executable") as executable, patch("sys.stdout",new_callable=io.StringIO) as out:
                self.assertEqual(main(["--identity-csv",str(path),"--list-companies"]),0)
            self.assertEqual(len(json.loads(out.getvalue())["companies"]),1)
            service.assert_not_called(); executable.assert_not_called()

@unittest.skipUnless(importlib.util.find_spec('mcp'),'optional MCP SDK not installed')
class StatusWaitSDKTests(unittest.IsolatedAsyncioTestCase):
    async def test_wait_argument_roundtrip_and_strict_validation(self):
        from mcp.client import Client
        service=FakeService();waits=[]
        service.wait=lambda job,timeout:waits.append((job,timeout))
        async with Client(create_mcp_server(service)) as client:
            result=await client.call_tool('job_status',{'job_id':'opaque-1','wait_seconds':10})
            self.assertFalse(result.is_error);self.assertEqual(waits,[('opaque-1',10)])
            for invalid in (True,'10',1.5):
                rejected=await client.call_tool('job_status',{'job_id':'opaque-1','wait_seconds':invalid})
                self.assertTrue(rejected.is_error)
            self.assertEqual(service.starts,0)
