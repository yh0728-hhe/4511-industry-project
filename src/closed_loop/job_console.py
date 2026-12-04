"""Local JSON-lines entrypoint for the shared job service. This is NOT MCP."""
import argparse,json,sys
from .job_presets import load_company_catalog,DEFAULT_MANDATE
from .job_service import ResearchJobService
from .package_workflow import _resolve_executable

class JobCommands:
    def __init__(self,service,held=()):self.service=service;self.held=list(held)
    def handle(self,request):
        if type(request) is not dict:return dict(ok=False,error='INVALID_REQUEST')
        operation=request.get('operation')
        fields={'list_companies':{'operation'},'start_research':{'operation','company_ref'},
            'job_status':{'operation','job_id'},'job_report':{'operation','job_id'},'cancel_research':{'operation','job_id'}}
        if type(operation) is not str or operation not in fields or set(request)!=fields[operation]:
            return dict(ok=False,error='INVALID_REQUEST')
        try:
            if operation=='list_companies':result=dict(companies=self.service.companies(),held=self.held)
            elif operation=='start_research':result=self.service.submit(request['company_ref'])
            elif operation=='job_status':result=self.service.status(request['job_id'])
            elif operation=='job_report':result=self.service.report(request['job_id'])
            else:result=self.service.cancel(request['job_id'])
        except (ValueError,TypeError,KeyError):return dict(ok=False,error='UNKNOWN_OR_INVALID_REFERENCE')
        except RuntimeError:return dict(ok=False,error='OPERATION_NOT_READY_OR_SESSION_CLOSED')
        except Exception:return dict(ok=False,error='LOCAL_OPERATION_FAILED')
        return dict(ok=True,result=result)

def _pairs(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('duplicate key')
        result[key]=value
    return result

def serve_console(commands,input_stream,output_stream):
    """No polling loop or automatic research: exactly one response per input."""
    while True:
        line=input_stream.readline(16385)
        if not line:return
        if len(line)>16384:
            output_stream.write(json.dumps(dict(ok=False,error='REQUEST_TOO_LARGE'))+'\n');output_stream.flush();return
        try:request=json.loads(line,object_pairs_hook=_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError()))
        except (ValueError,RecursionError):result=dict(ok=False,error='INVALID_JSON')
        else:result=commands.handle(request)
        output_stream.write(json.dumps(result,ensure_ascii=True,allow_nan=False)+'\n');output_stream.flush()

def main(argv=None):
    parser=argparse.ArgumentParser(description='Local bounded research job console; JSON lines, not an MCP server.')
    parser.add_argument('--identity-csv',required=True);parser.add_argument('--session-root')
    parser.add_argument('--mandate',default=DEFAULT_MANDATE);parser.add_argument('--model',default='claude-sonnet-5')
    parser.add_argument('--max-seconds',type=int,default=480);parser.add_argument('--claude-executable')
    parser.add_argument('--list-companies',action='store_true');parser.add_argument('--approve-cli',action='store_true')
    args=parser.parse_args(argv)
    if not args.list_companies and (not args.approve_cli or not args.session_root):
        print(json.dumps(dict(ok=False,error='EXPLICIT_APPROVAL_AND_NEW_SESSION_ROOT_REQUIRED')));return 1
    try:catalog=load_company_catalog(args.identity_csv,mandate=args.mandate,model=args.model,max_seconds=args.max_seconds)
    except Exception:print(json.dumps(dict(ok=False,error='IDENTITY_CATALOG_REJECTED')));return 1
    if args.list_companies:
        print(json.dumps(dict(identity_count=catalog['identity_count'],companies=[dict(company_ref=ref,name=cfg['company']['name']) for ref,cfg in catalog['presets'].items()],held=catalog['held'])));return 0
    executable=_resolve_executable(args.claude_executable)
    if executable is None:print(json.dumps(dict(ok=False,error='LOCAL_CLAUDE_EXECUTABLE_REQUIRED')));return 1
    try:service=ResearchJobService(args.session_root,catalog['presets'],executable=executable,approved=True)
    except Exception:print(json.dumps(dict(ok=False,error='NEW_SESSION_REJECTED')));return 1
    try:serve_console(JobCommands(service,catalog['held']),sys.stdin,sys.stdout)
    except (KeyboardInterrupt,BrokenPipeError):pass
    finally:drained=service.drain(45)
    return 0 if drained else 2

if __name__=='__main__':raise SystemExit(main())
