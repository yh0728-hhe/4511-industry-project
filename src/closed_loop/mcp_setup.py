"""Print a local MCP configuration; never install, authenticate or start jobs."""
import argparse
import json
from pathlib import Path
import sys
from .job_presets import load_company_catalog
from .session_parent import _reject_links

def configuration(*,python,claude,identity_csv,session_parent,company_refs,repository=None,max_model_calls=24,max_search_reservations=12,max_seconds=480):
    if type(max_seconds) is not int or not 1<=max_seconds<=480:raise ValueError('MAX_SECONDS_1_TO_480_FOR_LEGACY_SETUP')
    repo=Path(repository or Path(__file__).resolve().parents[2]).resolve()
    paths={name:Path(value) for name,value in dict(python=python,claude=claude,identity_csv=identity_csv,session_parent=session_parent).items()}
    if any(not p.is_absolute() for p in paths.values()):raise ValueError('ABSOLUTE_PATHS_REQUIRED')
    for key in ('python','claude','identity_csv'):
        if not paths[key].is_file():raise ValueError('LOCAL_PREREQUISITE_MISSING:'+key)
    _reject_links(paths['session_parent'])
    if paths['session_parent'].exists() and not paths['session_parent'].is_dir():raise ValueError('SESSION_PARENT_NOT_DIRECTORY')
    catalog=load_company_catalog(paths['identity_csv'],max_model_calls=max_model_calls,max_search_reservations=max_search_reservations,max_seconds=max_seconds)
    refs=list(company_refs)
    if not refs or len(set(refs))!=len(refs) or any(r not in catalog['presets'] for r in refs):raise ValueError('VALID_EXPLICIT_COMPANY_ALLOWLIST_REQUIRED')
    args=['-m','closed_loop.job_mcp','--identity-csv',str(paths['identity_csv']),'--session-parent',str(paths['session_parent']),'--claude-executable',str(paths['claude']),'--approve-cli','--max-model-calls',str(max_model_calls),'--max-search-reservations',str(max_search_reservations),'--max-seconds',str(max_seconds)]
    for ref in refs:args+=['--company-ref',ref]
    return dict(command=str(paths['python']),args=args,env={'PYTHONPATH':str(repo/'src'),'PYTHONUTF8':'1'})

def main(argv=None):
    ap=argparse.ArgumentParser(description='Print configuration only. No research, client edits, account check, or API calls. Review account approval before installing it.')
    ap.add_argument('--python',default=sys.executable);ap.add_argument('--claude-executable',required=True)
    ap.add_argument('--identity-csv',required=True);ap.add_argument('--session-parent',required=True)
    ap.add_argument('--company-ref',action='append',required=True)
    ap.add_argument('--max-model-calls',type=int,default=24);ap.add_argument('--max-search-reservations',type=int,default=12);ap.add_argument('--max-seconds',type=int,default=480)
    ap.add_argument('--format',choices=['process','mcp-servers'],default='mcp-servers')
    ap.add_argument('--output',type=Path,help='Optional NEW UTF-8 JSON file; never overwrites or edits a client configuration.')
    args=ap.parse_args(argv)
    try:result=configuration(python=args.python,claude=args.claude_executable,identity_csv=args.identity_csv,session_parent=args.session_parent,company_refs=args.company_ref,max_model_calls=args.max_model_calls,max_search_reservations=args.max_search_reservations,max_seconds=args.max_seconds)
    except (ValueError,OSError):
        print('CONFIGURATION_REJECTED: check absolute prerequisite paths, company allowlist and session parent.',file=sys.stderr);return 1
    if args.format=='mcp-servers':result={'mcpServers':{'closed-loop-research':result}}
    raw=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        try:
            if not args.output.is_absolute():raise ValueError('absolute output required')
            with args.output.open('x',encoding='utf-8') as f:f.write(raw)
        except (OSError,ValueError):
            print('NEW_ABSOLUTE_OUTPUT_FILE_REQUIRED',file=sys.stderr);return 1
    else:print(raw,end='')
    return 0
if __name__=='__main__':raise SystemExit(main())
