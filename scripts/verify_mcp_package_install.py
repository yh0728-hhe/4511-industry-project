"""Validate an extracted MCP candidate with isolated imports and offline I/O.

This is a package installation/controlled task check, not real model quality,
Claude-host usability, or authorization to run paid/live research.
"""
import argparse,hashlib,json,os,stat,subprocess,sys,zipfile
from pathlib import Path,PurePosixPath

DRIVER = r'''import argparse,asyncio,csv,json,os,subprocess,sys,time
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs,urlparse
p=argparse.ArgumentParser();p.add_argument('--package',required=True);p.add_argument('--output',required=True);p.add_argument('--scenario',default='complete');p.add_argument('--server',action='store_true');a=p.parse_args()
package=Path(a.package).resolve();output=Path(a.output).resolve();sys.path.insert(0,str(package/'src'))
from importlib.metadata import version
assert version('mcp')=='2.3.0'
from mcp.client import Client
from mcp.client.stdio import StdioServerParameters
from closed_loop.job_mcp import serve_mcp
from closed_loop.job_service import ResearchJobService
from closed_loop.native_fixture import NativeFixtureBackend
from closed_loop.archive_transport import HTTPResponse
from closed_loop.web_discovery import DiscoveryResult
from closed_loop.offline_network import OfflineSocketGuard
scenario=a.scenario;http_statuses=[]

def origins():
 found={name:str(Path(module.__file__).resolve()) for name,module in list(sys.modules.items()) if (name=='closed_loop' or name.startswith('closed_loop.')) and getattr(module,'__file__',None)}
 assert found and all(Path(path).is_relative_to(package/'src') for path in found.values())
 return len(found)

class Archive:
 def get(self,url,timeout,max_bytes,check_deadline=lambda:None):
  check_deadline()
  if '/cdx/' in url:
   original='https://'+parse_qs(urlparse(url).query)['url'][0]
   body=json.dumps([['timestamp','original','statuscode','mimetype'],['20240320000000',original,'200','text/html']]).encode();http_statuses.append(200)
   return HTTPResponse(200,url,{},body)
  if scenario in ('source403','source429'):
   code=403 if scenario=='source403' else 429;http_statuses.append(code);return HTTPResponse(code,url,{},b'')
  http_statuses.append(200)
  return HTTPResponse(200,url,{'Memento-Datetime':'Wed, 20 Mar 2024 00:00:00 GMT','Content-Type':'text/html'},('Invented package fixture, not real company evidence. '*3).encode())

class Discovery:
 def __init__(self,request,budget):self.request=request;self.call_budget=budget
 def discover(self,task):
  return DiscoveryResult(status='NO_LEADS' if scenario=='no_leads' else 'HELD_FOR_VERIFICATION',source_urls=() if scenario=='no_leads' else ('https://synthetic.example/pricing',),admitted_fact_count=0,historical_availability='UNVERIFIED',verified=False,managed_http='UNKNOWN',observed_websearch_count=1,budget_snapshot={},resource_unit_note='Invented fixture, no external request.')

class ControlledBackend(NativeFixtureBackend):
 def generate(self,schema,messages,temperature):
  if scenario=='cancel' and not (output/'blocking_started').exists():
   (output/'blocking_started').write_text('ready');deadline=time.monotonic()+8
   while not (output/'release').exists():
    if time.monotonic()>deadline:raise RuntimeError('Fixture release deadline')
    time.sleep(.01)
  return super().generate(schema,messages,temperature)

def configs():
 return dict(company=dict(company_id='SYNTHETIC_COMPANY',name='Synthetic Company',domain='synthetic.example'),mandate='Invented package-install test only.',as_of='2024-04-04T23:59:59Z',model='NO_MODEL_FIXTURE',max_model_calls=1 if scenario=='budget_cap' else 24,max_search_reservations=12,max_seconds=120,max_research_passes=2,max_specialists=2,max_sources=3,check_argument_support=False,verify_publishers=False,publisher_max_body_bytes=524288)

def server():
 service=ResearchJobService(output/'session',{'synthetic':configs()},executable='NO_CLI_FIXTURE',approved=True)
 children=[];original_popen=subprocess.Popen
 def track(argv,*args,**kwargs):
  proc=original_popen(argv,*args,**kwargs)
  if isinstance(argv,(list,tuple)) and str(argv[0])==sys.executable and '-c' in argv:children.append(proc)
  return proc
 def blocked_engine(**kw):
  kw['output_dir'].mkdir()
  program='from pathlib import Path; import time; Path('+repr(str(output/'child_started'))+').write_text("ready"); time.sleep(30)'
  kw['http_client'].executor.run([sys.executable,'-c',program],b'',25)
  raise AssertionError('Blocked child should be cancelled on EOF')
 with ExitStack() as stack:
  stack.enter_context(OfflineSocketGuard())
  for name,value in [('_forbidden_env_present',False),('_verify_subscription_auth',True)]:stack.enter_context(patch('closed_loop.job_service.'+name,return_value=value))
  stack.enter_context(patch('closed_loop.job_service.make_backend_factory',return_value=lambda budget,folder:ControlledBackend()))
  stack.enter_context(patch('closed_loop.job_service.make_discovery_factory',side_effect=lambda request,exe,**kw:lambda task,budget,folder:Discovery(request,budget)))
  if scenario=='disconnect':
   stack.enter_context(patch('closed_loop.job_service.execute_discovery_run',side_effect=blocked_engine))
   stack.enter_context(patch('closed_loop.cancellable_executor.subprocess.Popen',side_effect=track))
  else:stack.enter_context(patch('closed_loop.job_service.ArchiveHTTPClient',side_effect=lambda **kw:Archive()))
  code=serve_mcp(service)
 child_rows=[dict(pid=proc.pid,returncode=proc.poll()) for proc in children]
 receipt=dict(server_code=code,workers_drained=all(not t.is_alive() for t in service._threads.values()),statuses=[service.status(jid)['status'] for jid in service._threads],simulated_http_statuses=http_statuses,module_count=origins(),all_runtime_modules_from_extracted_package=True,owned_harmless_children=child_rows,all_owned_children_exited=bool(child_rows) and all(r['returncode'] is not None for r in child_rows))
 (output/'server_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
 raise SystemExit(code)

def unpack(result):
 assert not result.is_error
 return json.loads(result.content[0].text)

async def check():
 keep={'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','COMSPEC','PATHEXT','LANG','LC_ALL'}
 env={key:value for key,value in os.environ.items() if key.upper() in keep};env['PYTHONUTF8']='1'
 params=StdioServerParameters(command=sys.executable,args=['-I',str(Path(__file__).resolve()),'--package',str(package),'--output',str(output),'--scenario',scenario,'--server'],env=env)
 report_saved=False;decision=None;context_count=None;stop_reason=None;state=None
 async with Client(params,read_timeout_seconds=15) as client:
  tools=await client.list_tools();names=sorted(t.name for t in tools.tools);assert names==sorted(['list_companies','start_research','job_status','job_report','cancel_research'])
  denied=unpack(await client.call_tool('start_research',{'company_ref':'synthetic','confirm_cli_usage':False}));assert denied['ok'] is False
  started=unpack(await client.call_tool('start_research',{'company_ref':'synthetic','confirm_cli_usage':True}));assert started['ok'] is True
  jid=started['result']['job_id']
  if scenario in ('cancel','disconnect'):
   marker=output/('blocking_started' if scenario=='cancel' else 'child_started')
   for _ in range(200):
    if marker.exists():break
    await asyncio.sleep(.025)
   assert marker.exists(),'Controlled worker/transport child never started'
   live=unpack(await client.call_tool('job_status',{'job_id':jid}))['result'];assert live['status']=='RUNNING'
   if scenario=='cancel':
    result=unpack(await client.call_tool('cancel_research',{'job_id':jid}));assert result['ok'] is True;(output/'release').write_text('release')
  if scenario!='disconnect':
   for _ in range(400):
    state=unpack(await client.call_tool('job_status',{'job_id':jid}))['result']
    if state['status'] in {'SUCCEEDED','FAILED','CANCELLED','INTERRUPTED'}:break
    await asyncio.sleep(.025)
   if scenario=='cancel':
    assert state['status']=='CANCELLED';assert unpack(await client.call_tool('job_report',{'job_id':jid}))['ok'] is False
   else:
    assert state['status']=='SUCCEEDED',state
    report=unpack(await client.call_tool('job_report',{'job_id':jid}))['result'];assert report['company_name']=='Synthetic Company' and report['admissible_as_new_evidence'] is False
    context_count=report['admitted_context_count'];decision=report['decision'];stop_reason=report['stop_reason']
    assert context_count==(1 if scenario in ('complete','budget_cap') else 0) and decision=='MORE_DILIGENCE'
    if scenario in ('no_leads','source403','source429'):assert any('No source context was admitted' in text for text in report['limitations'])
    if scenario=='budget_cap':assert 'CAP' in stop_reason
    assert (output/'session'/jid/'report/report.html').is_file();report_saved=True
   assert unpack(await client.call_tool('job_status',{'job_id':'0'*32}))['ok'] is False
 for _ in range(200):
  if (output/'server_receipt.json').exists():break
  await asyncio.sleep(.025)
 assert (output/'server_receipt.json').exists(),'No real server cleanup receipt after EOF'
 server_result=json.loads((output/'server_receipt.json').read_text());assert server_result['server_code']==0 and server_result['workers_drained'] is True
 if scenario=='disconnect':
  assert server_result['statuses']==['CANCELLED'] and server_result['all_owned_children_exited'] and len(server_result['owned_harmless_children'])==1
  state=dict(status='CANCELLED');assert not (output/'session'/jid/'report/report.json').exists()
 if scenario=='source403':assert 403 in server_result['simulated_http_statuses']
 if scenario=='source429':assert 429 in server_result['simulated_http_statuses']
 with (package/'data/identities.csv').open(encoding='utf-8',newline='') as stream:
  reader=csv.DictReader(stream);assert reader.fieldnames==['Company Name','Company Website','YC Link'];assert len(list(reader))==240
 result=dict(status='ISOLATED_PACKAGE_CONTROLLED_TASK_PASSED',sdk_version=version('mcp'),transport='Official SDK stdio client and independent packaged-runtime server process',module_count=server_result['module_count'],all_runtime_modules_from_extracted_package=True,identity_rows=240,tool_names=names,explicit_confirmation_rejected=True,scenario=scenario,controlled_task_status=state['status'],report_saved=report_saved,decision=decision,admitted_context_count=context_count,stop_reason=stop_reason,server_cleanup=server_result,workers_drained=True,actual_model_CLI=0,actual_source_HTTP=0,injected_model_and_source_IO=True,analysis_quality_verified=False,actual_Claude_host_task_verified=False,quality_gate_passed=False)
 (output/'child_receipt.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8');print(json.dumps(result))

if a.server:server()
else:asyncio.run(asyncio.wait_for(check(),60))
'''


def checked_payloads(path):
    if path.stat().st_size>16000000:raise ValueError('ARCHIVE_BOUND')
    with zipfile.ZipFile(path) as archive:
        infos=archive.infolist();names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or len(names)>500 or sum(i.file_size for i in infos)>16000000:raise ValueError('ARCHIVE_LAYOUT_BOUND')
        for info in infos:
            parts=PurePosixPath(info.filename)
            if parts.is_absolute() or '..' in parts.parts or chr(92) in info.filename or ':' in info.filename or info.is_dir() or stat.S_ISLNK(info.external_attr>>16):raise ValueError('UNSAFE_ARCHIVE_MEMBER')
        payloads={info.filename:archive.read(info) for info in infos}
    manifest=json.loads(payloads['BUNDLE_MANIFEST.json'])
    if manifest.get('entrypoint')!='stdio_MCP' or manifest.get('private_reports_or_Y_bundled') is not False:raise ValueError('MCP_PACKAGE_SCOPE')
    expected=manifest['files_sha256']
    if set(payloads)!=set(expected)|{'BUNDLE_MANIFEST.json'}:raise ValueError('PACKAGE_FILE_SET')
    if any(hashlib.sha256(payloads[name]).hexdigest()!=digest for name,digest in expected.items()):raise ValueError('PACKAGE_PAYLOAD_HASH')
    return payloads,manifest


SCENARIOS=('complete','no_leads','source403','source429','budget_cap','cancel','disconnect')

def verify(archive_path,output,python=sys.executable,scenario='complete'):
    if scenario not in SCENARIOS:raise ValueError('UNKNOWN_CONTROLLED_SCENARIO')
    archive_path=Path(archive_path).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('NEW_OUTPUT_REQUIRED')
    payloads,manifest=checked_payloads(archive_path)
    output.mkdir(parents=True);package=output/'package';package.mkdir()
    for name,raw in payloads.items():
        target=package/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
    isolated=output/'isolated';isolated.mkdir();driver=isolated/'driver.py';driver.write_text(DRIVER,encoding='utf-8')
    keep={'SYSTEMROOT','WINDIR','PATH','TEMP','TMP','COMSPEC','PATHEXT','LANG','LC_ALL'}
    env={key:value for key,value in os.environ.items() if key.upper() in keep};env['PYTHONUTF8']='1'
    process=subprocess.run([str(python),'-I',str(driver),'--package',str(package),'--output',str(isolated),'--scenario',scenario],cwd=isolated,env=env,capture_output=True,timeout=120)
    (isolated/'stdout.log').write_bytes(process.stdout);(isolated/'stderr.log').write_bytes(process.stderr)
    result=dict(status='PACKAGE_CONTROLLED_TASK_FAILED',scenario=scenario,archive_sha256=hashlib.sha256(archive_path.read_bytes()).hexdigest(),source_commit=manifest['source_commit'],all_payload_hashes_verified=True,isolated_python=True,credential_environment_not_forwarded=True,child_exit_code=process.returncode,actual_model_CLI=0,actual_source_HTTP=0,quality_gate_passed=False)
    if process.returncode==0:
        child=json.loads((isolated/'child_receipt.json').read_text(encoding='utf-8'))
        if child.get('status')!='ISOLATED_PACKAGE_CONTROLLED_TASK_PASSED' or child.get('quality_gate_passed') is not False:raise ValueError('CHILD_RECEIPT_SCOPE')
        result.update(status='PACKAGE_INSTALLATION_AND_CONTROLLED_TASK_PASSED',child=child)
    (output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    return result


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--archive',required=True,type=Path);parser.add_argument('--output',required=True,type=Path);parser.add_argument('--python',default=sys.executable);parser.add_argument('--scenario',choices=SCENARIOS,default='complete');parser.add_argument('--all-scenarios',action='store_true')
    args=parser.parse_args(argv)
    if args.all_scenarios:
        if args.output.exists():raise ValueError('NEW_OUTPUT_REQUIRED')
        results=[verify(args.archive,args.output/name,args.python,name) for name in SCENARIOS]
        passed=all(r['status']=='PACKAGE_INSTALLATION_AND_CONTROLLED_TASK_PASSED' for r in results)
        result=dict(status='PACKAGE_FAULT_MATRIX_PASSED' if passed else 'PACKAGE_FAULT_MATRIX_FAILED',scenarios=results,actual_model_CLI=0,actual_source_HTTP=0,quality_gate_passed=False)
        (args.output/'result.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    else:result=verify(args.archive,args.output,args.python,args.scenario)
    print(json.dumps(result))
    return 0 if result['status'] in ('PACKAGE_INSTALLATION_AND_CONTROLLED_TASK_PASSED','PACKAGE_FAULT_MATRIX_PASSED') else 1

if __name__=='__main__':raise SystemExit(main())
