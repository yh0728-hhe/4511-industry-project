"""One-command MCP entry point: `closed-loop-mcp` (installed via uvx/pip from GitHub).

Same server as `python -m closed_loop.job_mcp`, with defaults so a user only runs one
command: the bundled W24 identity list (name, website, YC link; no outcome labels),
every company except those reserved for independent evaluation, the local Claude CLI
found on PATH, and a session folder under the user's home (or CLOSED_LOOP_RESEARCH_HOME).
Each research job still needs confirm_cli_usage=true from the client. Analysis quality is
not accepted; this is a compatibility preview.
"""
import argparse, json, os, sys
from importlib import resources
from pathlib import Path

# Reserved for independent evaluation: a preview run would expose these cases.
RESERVED_FOR_EVALUATION = ('resonance', 'attunement', 'quary', 'fluently')
MAX_SESSION_FOLDERS = 20


def bundled_identity_csv():
    return Path(str(resources.files('closed_loop') / 'data' / 'w24_identities.csv'))


def default_home():
    env = os.environ.get('CLOSED_LOOP_RESEARCH_HOME')
    return Path(env) if env else Path.home() / '.closed-loop-research'


def default_allowlist(catalog):
    return [ref for ref in catalog['presets'] if ref not in RESERVED_FOR_EVALUATION]


def acquire_session_parent(home, *, opener=None, limit=MAX_SESSION_FOLDERS):
    """Own `home/sessions`, or the first free `sessions-N` when another client holds it."""
    if opener is None:
        from .session_parent import SessionParent as opener
    for n in range(limit):
        folder = Path(home) / ('sessions' if n == 0 else f'sessions-{n + 1}')
        try:
            return opener(folder)
        except RuntimeError as exc:
            if 'SESSION_PARENT_ALREADY_OWNED' not in str(exc):
                raise
    raise RuntimeError('ALL_SESSION_FOLDERS_IN_USE')


def main(argv=None):
    ap = argparse.ArgumentParser(prog='closed-loop-mcp', description=__doc__.split('\n')[0])
    ap.add_argument('--list-companies', action='store_true', help='Print the company list and exit; starts nothing.')
    ap.add_argument('--company-ref', action='append', default=[], help='Limit to these companies (repeatable).')
    ap.add_argument('--home', help='Folder for sessions and reports (default ~/.closed-loop-research).')
    ap.add_argument('--claude-executable', help='Claude CLI path (default: found automatically).')
    ap.add_argument('--max-model-calls', type=int, default=24)
    ap.add_argument('--max-search-reservations', type=int, default=12)
    ap.add_argument('--max-seconds', type=int, default=1800)
    args = ap.parse_args(argv)

    from .job_presets import load_company_catalog, DEFAULT_MANDATE
    identity = bundled_identity_csv()
    try:
        catalog = load_company_catalog(identity, mandate=DEFAULT_MANDATE, model='claude-sonnet-5', max_seconds=args.max_seconds,
                                       max_model_calls=args.max_model_calls, max_search_reservations=args.max_search_reservations)
    except Exception:
        print(json.dumps(dict(ok=False, error='BUNDLED_IDENTITY_LIST_UNREADABLE')), file=sys.stderr); return 1
    refs = list(dict.fromkeys(args.company_ref)) or default_allowlist(catalog)
    bad = [r for r in refs if r not in catalog['presets'] or r in RESERVED_FOR_EVALUATION]
    if bad:
        print(json.dumps(dict(ok=False, error='UNKNOWN_OR_RESERVED_COMPANY', company_refs=bad)), file=sys.stderr); return 1
    if args.list_companies:
        print(json.dumps(dict(status='COMPATIBILITY_PREVIEW_NOT_QUALITY_ACCEPTED', identity_count=catalog['identity_count'],
            available=len(refs), reserved_for_evaluation=list(RESERVED_FOR_EVALUATION), held=catalog['held'],
            companies=[dict(company_ref=r, name=catalog['presets'][r]['company']['name']) for r in refs]), ensure_ascii=False))
        return 0
    try:
        import mcp.server  # noqa: F401
    except ImportError:
        print('MCP_SDK_MISSING: install with uvx or pip from the project link', file=sys.stderr); return 1
    from .package_workflow import _resolve_executable
    executable = _resolve_executable(args.claude_executable)
    if not executable:
        print(json.dumps(dict(ok=False, error='CLAUDE_CLI_NOT_FOUND', hint='install Claude Code or pass --claude-executable')), file=sys.stderr); return 1
    home = Path(args.home) if args.home else default_home()
    from .job_service import ResearchJobService
    from .job_mcp import serve_mcp
    try:
        lease = acquire_session_parent(home)
    except Exception as exc:
        print(json.dumps(dict(ok=False, error=str(exc) or 'SESSION_FOLDER_REJECTED')), file=sys.stderr); return 1
    clean = False
    try:
        service = ResearchJobService(lease.session_root, {r: catalog['presets'][r] for r in refs}, executable=executable, approved=True)
        code = serve_mcp(service, catalog['held']); clean = (code == 0)
        return code
    except Exception:
        print(json.dumps(dict(ok=False, error='SERVER_START_FAILED')), file=sys.stderr); return 1
    finally:
        lease.close(clean=clean)


if __name__ == '__main__':
    raise SystemExit(main())
