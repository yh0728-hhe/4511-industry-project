"""Build a deterministic private local-browser candidate from a clean Git commit.
Never copies scratch, credentials, report text, Y columns or untracked code.
"""
import argparse,csv,hashlib,io,json,re,subprocess,zipfile
from pathlib import Path,PurePosixPath
from closed_loop.historical_identity_parser import parse_historical_identities

def git(root,*args,input=None):
    result=subprocess.run(['git',*args],cwd=root,input=input,capture_output=True,check=True)
    return result.stdout

def runtime_path_allowed(path):
    parts=PurePosixPath(path).parts
    if len(parts)<3 or parts[:2]!=("src","closed_loop") or any(p in ('.','..') for p in parts):return False
    if not re.fullmatch(r'[A-Za-z0-9_./-]+',path):return False
    return path.endswith('.py') or (len(parts)==4 and parts[2]=='vendor' and parts[3].startswith('LICENSE-'))

def projected_identities(raw):
    rows=parse_historical_identities(raw)
    stream=io.StringIO(newline='');writer=csv.writer(stream,lineterminator='\n')
    writer.writerow(['Company Name','Company Website','YC Link'])
    for row in rows:writer.writerow([row['name'],row['website_url'],row['yc_url']])
    return stream.getvalue().encode('utf-8'),len(rows)

def zip_bytes(payloads):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for path,raw in sorted(payloads.items()):
            info=zipfile.ZipInfo(path,(1980,1,1,0,0,0));info.create_system=3;info.compress_type=zipfile.ZIP_DEFLATED
            info.external_attr=0o100644<<16;archive.writestr(info,raw)
    return buf.getvalue()

def entrypoint_payloads(root,commit,entrypoint):
    if entrypoint not in ('browser','mcp'):raise ValueError('UNKNOWN_ENTRYPOINT')
    doc='local_browser_operator.md' if entrypoint=='browser' else 'MCP_INSTALLATION_DEVELOPMENT.md'
    result={'README.md':git(root,'show',commit+':docs/workflow_automation_20261121/'+doc)}
    if entrypoint=='mcp':
        for name in ('requirements-mcp.txt','requirements-mcp-windows-py313.lock.txt'):
            result[name]=git(root,'show',commit+':'+name)
    return result


def build(root,output,*,entrypoint='browser'):
    if entrypoint not in ('browser','mcp'):raise ValueError('UNKNOWN_ENTRYPOINT')
    root=Path(root).resolve();output=Path(output).resolve()
    if output.exists():raise ValueError('NO_OVERWRITE')
    if git(root,'status','--porcelain','--untracked-files=all').strip():raise ValueError('CLEAN_COMMIT_REQUIRED')
    commit=git(root,'rev-parse','HEAD').decode().strip()
    tree=git(root,'ls-tree','-r','-l','-z',commit,'src/closed_loop')
    records=[]
    for entry in tree.split(b'\0'):
        if not entry:continue
        meta,path=entry.split(b'\t',1);path=path.decode('utf-8');mode,kind,oid,size=meta.split()
        if not runtime_path_allowed(path):continue
        if mode not in (b'100644',b'100755') or kind!=b'blob':raise ValueError('RUNTIME_LINK_OR_NONBLOB')
        size=int(size)
        if size>2000000:raise ValueError('RUNTIME_FILE_TOO_LARGE')
        records.append((path,oid.decode(),size))
    if not records or sum(r[2] for r in records)>8000000:raise ValueError('BOUNDED_RUNTIME_REQUIRED')
    records.sort();batch=git(root,'cat-file','--batch',input=('\n'.join(r[1] for r in records)+'\n').encode())
    payloads={};cursor=0
    for path,oid,size in records:
        end=batch.index(b'\n',cursor);header=batch[cursor:end].split()
        if header!=[oid.encode(),b'blob',str(size).encode()]:raise ValueError('GIT_BLOB_BINDING')
        cursor=end+1;payloads[path]=batch[cursor:cursor+size];cursor+=size
        if batch[cursor:cursor+1]!=b'\n':raise ValueError('BLOB_TERMINATOR')
        cursor+=1
    if cursor!=len(batch):raise ValueError('UNEXPECTED_BLOB_OUTPUT')
    raw_id=git(root,'show',commit+':data/processed/w24_spreadsheet_2024-03-25.csv')
    projected,count=projected_identities(raw_id)
    if count!=240:raise ValueError('COHORT_SIZE_CHANGED')
    payloads['data/identities.csv']=projected
    payloads.update(entrypoint_payloads(root,commit,entrypoint))
    manifest=dict(status=('DEVELOPMENT_LOCAL_BROWSER_CANDIDATE_NOT_ACCEPTED_RELEASE' if entrypoint=='browser' else 'DEVELOPMENT_LOCAL_MCP_CANDIDATE_NOT_ACCEPTED_RELEASE'),source_commit=commit,
        identity_rows=count,identity_source_sha256=hashlib.sha256(raw_id).hexdigest(),
        identity_projection_columns=['Company Name','Company Website','YC Link'],
        files_sha256={p:hashlib.sha256(raw).hexdigest() for p,raw in payloads.items()},
        source_bytes='Canonical Git blobs; not platform checkout newline bytes',
        private_runtime_code=True,private_reports_or_Y_bundled=False,remote_hosting=False,quality_gate_passed=False)
    if entrypoint=='mcp':
        manifest.update(entrypoint='stdio_MCP',inference_provider='LOCAL_CLAUDE_CLI',host_quota_usage_verified=False,dependency_wheels_bundled=False)
    payloads['BUNDLE_MANIFEST.json']=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
    raw_zip=zip_bytes(payloads);output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('xb') as stream:stream.write(raw_zip)
    return dict(status=manifest['status'],source_commit=commit,archive_sha256=hashlib.sha256(raw_zip).hexdigest(),
        archive_bytes=len(raw_zip),runtime_files=len(records),identity_rows=count,quality_gate_passed=False)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);parser.add_argument('--entrypoint',choices=['browser','mcp'],default='browser');args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    print(json.dumps(build(root,args.output,entrypoint=args.entrypoint)))
if __name__=='__main__':main()
