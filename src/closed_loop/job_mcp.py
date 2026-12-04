"""Official-SDK MCP adapter for the existing CLI-backed research service.

No provider change, automatic research, remote transport or quality claim.
The caller owns service startup and must drain it after transport shutdown.
"""
from .job_console import JobCommands


def job_status_with_wait(service, commands, job_id, wait_seconds=0):
    """Bounded join on the same existing job; never submits or retries work."""
    if type(wait_seconds) is not int or not 0<=wait_seconds<=10:
        return {"ok":False,"error":"WAIT_SECONDS_MUST_BE_INTEGER_0_TO_10"}
    result=commands.handle({"operation":"job_status","job_id":job_id})
    if not result.get('ok') or result['result'].get('status') not in ('QUEUED','RUNNING','CANCELLING') or wait_seconds==0:
        return result
    try:service.wait(job_id,timeout=wait_seconds)
    except Exception:return {"ok":False,"error":"LOCAL_STATUS_WAIT_FAILED"}
    return commands.handle({"operation":"job_status","job_id":job_id})


def create_mcp_server(service, held=()):
    # Optional dependency: ordinary offline engine imports do not require MCP.
    from mcp.server import MCPServer
    from pydantic import StrictBool, StrictInt
    commands = JobCommands(service, held)
    server = MCPServer(
        "closed-loop-research", version="0.1.0",
        instructions=("Bounded historical company research. Starting a job consumes "
                      "the configured local Claude CLI account, not necessarily the host quota. "
                      "Analysis quality is not yet accepted. Never retry an ambiguous start automatically."))

    @server.tool()
    def list_companies() -> dict:
        """List the operator-approved companies. Does not start research."""
        return commands.handle({"operation": "list_companies"})

    @server.tool()
    def start_research(company_ref: str, confirm_cli_usage: StrictBool = False) -> dict:
        """Start one allowlisted job only with explicit CLI-usage confirmation."""
        if confirm_cli_usage is not True:
            return {"ok": False, "error": "EXPLICIT_CLI_USAGE_CONFIRMATION_REQUIRED"}
        return commands.handle({"operation": "start_research", "company_ref": company_ref})

    @server.tool()
    def job_status(job_id: str, wait_seconds: StrictInt = 0) -> dict:
        """Query an existing job; optionally wait up to10seconds without restarting."""
        return job_status_with_wait(service, commands, job_id, wait_seconds)

    @server.tool()
    def job_report(job_id: str) -> dict:
        """Return the shared service report after successful completion."""
        return commands.handle({"operation": "job_report", "job_id": job_id})

    @server.tool()
    def cancel_research(job_id: str) -> dict:
        """Request cancellation; poll status until the worker actually terminates."""
        return commands.handle({"operation": "cancel_research", "job_id": job_id})

    return server


def serve_mcp(service, held=()):
    """Own stdio lifetime and drain workers on EOF, interruption or failure."""
    failed = False
    try:
        create_mcp_server(service, held).run(transport="stdio")
    except KeyboardInterrupt:
        pass
    except Exception:
        failed = True
    finally:
        try:
            drained = service.drain(45) is True
        except Exception:
            drained = False
    return 0 if drained and not failed else 2


import argparse, json, sys
from .job_presets import load_company_catalog, DEFAULT_MANDATE
from .job_service import ResearchJobService
from .package_workflow import _resolve_executable

def main(argv=None):
    parser=argparse.ArgumentParser(description='Stdio MCP for approved, bounded CLI-backed research; no automatic task.')
    parser.add_argument('--identity-csv',required=True)
    sessions=parser.add_mutually_exclusive_group()
    sessions.add_argument('--session-root');sessions.add_argument('--session-parent')
    parser.add_argument('--company-ref',action='append',default=[])
    parser.add_argument('--list-companies',action='store_true');parser.add_argument('--approve-cli',action='store_true')
    parser.add_argument('--claude-executable')
    parser.add_argument('--mandate',default=DEFAULT_MANDATE);parser.add_argument('--model',default='claude-sonnet-5')
    parser.add_argument('--max-seconds',type=int,default=480)
    parser.add_argument('--max-model-calls',type=int,default=24)
    parser.add_argument('--max-search-reservations',type=int,default=12)
    args=parser.parse_args(argv)
    if not args.list_companies and (not args.approve_cli or not (args.session_root or args.session_parent) or not args.company_ref):
        print(json.dumps(dict(ok=False,error='EXPLICIT_CLI_APPROVAL_NEW_SESSION_AND_COMPANY_ALLOWLIST_REQUIRED')),file=sys.stderr);return 1
    try:
        catalog=load_company_catalog(args.identity_csv,mandate=args.mandate,model=args.model,max_seconds=args.max_seconds,max_model_calls=args.max_model_calls,max_search_reservations=args.max_search_reservations)
        if len(set(args.company_ref))!=len(args.company_ref) or any(ref not in catalog['presets'] for ref in args.company_ref):raise ValueError('invalid allowlist')
    except Exception:
        print(json.dumps(dict(ok=False,error='IDENTITY_CATALOG_OR_ALLOWLIST_REJECTED')),file=sys.stderr);return 1
    if args.list_companies:
        print(json.dumps(dict(identity_count=catalog['identity_count'],companies=[dict(company_ref=ref,name=cfg['company']['name']) for ref,cfg in catalog['presets'].items()],held=catalog['held'])));return 0
    try:
        from mcp.server import MCPServer
    except ImportError:
        print('OPTIONAL_MCP_SDK_REQUIRED',file=sys.stderr);return 1
    executable=_resolve_executable(args.claude_executable)
    if executable is None:
        print(json.dumps(dict(ok=False,error='LOCAL_CLAUDE_EXECUTABLE_REQUIRED')),file=sys.stderr);return 1
    lease=None
    try:
        if args.session_parent:
            from .session_parent import SessionParent
            lease=SessionParent(args.session_parent)
        presets={ref:catalog['presets'][ref] for ref in args.company_ref}
        session_root=lease.session_root if lease else args.session_root
        service=ResearchJobService(session_root,presets,executable=executable,approved=True)
    except Exception:
        if lease:lease.close()
        print(json.dumps(dict(ok=False,error='NEW_OPERATOR_SESSION_REJECTED')),file=sys.stderr);return 1
    clean=False
    try:
        code=serve_mcp(service,catalog['held']);clean=(code==0)
        return code
    finally:
        if lease:lease.close(clean=clean)

if __name__=='__main__':raise SystemExit(main())
