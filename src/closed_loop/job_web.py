"""Explicit operator entrypoint for the local browser; never starts research itself."""
import argparse,json,sys
from .job_presets import load_company_catalog,DEFAULT_MANDATE
from .job_service import ResearchJobService
from .job_console import JobCommands
from .job_http import ResearchHTTPServer
from .package_workflow import _resolve_executable

def serve_web(service,held=(),*,port=0,output=None,server_factory=ResearchHTTPServer):
    output=output or sys.stdout
    server=None;failed=False;drained=False
    try:
        server=server_factory(JobCommands(service,held),port=port)
        output.write(json.dumps(dict(status='LOCAL_BROWSER_READY',url=server.origin,
            research_started=False,quality_gate_passed=False))+'\n');output.flush()
        server.serve_forever(poll_interval=.1)
    except KeyboardInterrupt:pass
    except Exception:failed=True
    finally:
        if server is not None:
            try:server.server_close()
            except Exception:failed=True
        try:drained=service.drain(45) is True
        except Exception:drained=False
        output.write(json.dumps(dict(status='LOCAL_BROWSER_STOPPED' if drained and not failed else 'LOCAL_BROWSER_CLEANUP_NOT_CONFIRMED',
            worker_cleanup_confirmed=drained,transport_error=failed))+'\n');output.flush()
    return 0 if drained and not failed else 2

def main(argv=None):
    parser=argparse.ArgumentParser(description='Local browser for approved, bounded research; no hosted website or automatic task.')
    parser.add_argument('--identity-csv',required=True);parser.add_argument('--session-root')
    parser.add_argument('--company-ref',action='append',default=[])
    parser.add_argument('--list-companies',action='store_true');parser.add_argument('--approve-cli',action='store_true')
    parser.add_argument('--port',type=int,default=0);parser.add_argument('--claude-executable')
    parser.add_argument('--mandate',default=DEFAULT_MANDATE);parser.add_argument('--model',default='claude-sonnet-5')
    parser.add_argument('--max-seconds',type=int,default=480)
    args=parser.parse_args(argv)
    if not args.list_companies and (not args.approve_cli or not args.session_root or not args.company_ref):
        print(json.dumps(dict(ok=False,error='EXPLICIT_CLI_APPROVAL_NEW_SESSION_AND_COMPANY_ALLOWLIST_REQUIRED')));return 1
    if not 0<=args.port<=65535:
        print(json.dumps(dict(ok=False,error='LOCAL_PORT_REJECTED')));return 1
    try:
        catalog=load_company_catalog(args.identity_csv,mandate=args.mandate,model=args.model,max_seconds=args.max_seconds)
        if len(set(args.company_ref))!=len(args.company_ref) or any(ref not in catalog['presets'] for ref in args.company_ref):raise ValueError('invalid allowlist')
    except Exception:
        print(json.dumps(dict(ok=False,error='IDENTITY_CATALOG_OR_ALLOWLIST_REJECTED')));return 1
    if args.list_companies:
        print(json.dumps(dict(identity_count=catalog['identity_count'],companies=[dict(company_ref=ref,name=cfg['company']['name']) for ref,cfg in catalog['presets'].items()],held=catalog['held'])));return 0
    executable=_resolve_executable(args.claude_executable)
    if executable is None:
        print(json.dumps(dict(ok=False,error='LOCAL_CLAUDE_EXECUTABLE_REQUIRED')));return 1
    try:
        presets={ref:catalog['presets'][ref] for ref in args.company_ref}
        service=ResearchJobService(args.session_root,presets,executable=executable,approved=True)
    except Exception:
        print(json.dumps(dict(ok=False,error='NEW_OPERATOR_SESSION_REJECTED')));return 1
    return serve_web(service,catalog['held'],port=args.port)

if __name__=='__main__':raise SystemExit(main())
