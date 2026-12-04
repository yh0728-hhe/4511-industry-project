"""Extract source-query provenance, not raw model transcripts or credentials."""
import argparse,collections,csv,datetime as dt,json,re
from pathlib import Path
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--repo',type=Path,default=Path('.'))
parser.add_argument('--run-dir',type=Path,required=True)
args=parser.parse_args();repo=args.repo.resolve();run=args.run_dir.resolve()
dest=repo/'data/metadata/systematic_y_20261110';dest.mkdir(exist_ok=True)
state=json.loads((run/'state.json').read_text(encoding='utf-8'))
task=json.loads((repo/'coordination/tasks/SYSTEMATIC-Y-20261110.json').read_text(encoding='utf-8'))
with (repo/'data/interim/identifier_repair/company_identifiers_repaired.csv').open(encoding='utf-8-sig') as stream:
 identities={r['company_id']:r for r in csv.DictReader(stream)}
summary=dict(task_id='SYSTEMATIC-Y-20261110',controller_status=state['status'],
 started_utc=state['started_utc'],deadline_utc=state['deadline_utc'],calls=[],paid_api_calls=0)
for batch in state.get('calls',[]):
 n=batch['batch'];folder=run/f'batch-{n}';tools={};results={};result={}
 for line in (folder/'stdout.jsonl').read_text(encoding='utf-8').splitlines():
  try:event=json.loads(line)
  except json.JSONDecodeError:continue
  if event.get('type')=='result':result=event
  content=event.get('message',{}).get('content',[])
  if not isinstance(content,list):continue
  for block in content:
   if block.get('type')=='tool_use':tools[block['id']]=block
   if block.get('type')=='tool_result':results[block['tool_use_id']]=block
 query_attempts=[dict(query=t['input']['query'],result_present=tid in results,is_error=results.get(tid,{}).get('is_error',False)) for tid,t in tools.items() if t['name']=='WebSearch' and 'query' in t['input']]
 queries=sorted({q['query'] for q in query_attempts if q['result_present'] and not q['is_error']})
 fetches=[]
 for tid,t in tools.items():
  if t['name']=='WebFetch':fetches.append(dict(url=t['input']['url'],result_present=tid in results,is_error=results.get(tid,{}).get('is_error',False)))
 execution=dict(queries=queries,query_attempts=query_attempts,fetches=fetches,actual_tool_use_counts=dict(collections.Counter(t['name'] for t in tools.values())))
 call={k:batch.get(k) for k in ['batch','status','started_utc','finished_utc','returncode']}
 call.update(actual_tool_use_counts=execution['actual_tool_use_counts'],
   usage={k:result.get(k) for k in ['subtype','is_error','num_turns','duration_ms','usage']})
 records=[];path=folder/'search_log.json'
 if path.exists():
  try:report=json.loads(path.read_text(encoding='utf-8'))
  except json.JSONDecodeError:call['search_log_status']='INCOMPLETE_JSON_NOT_IMPORTED'
  else:
   records=report.get('records',[]) if isinstance(report,dict) else report
   assigned=next(b['company_ids'] for b in task['assignments'] if b['batch']==n)
   reassigned=[r for r in records if r['company_id'] not in assigned]
   if any(any(c.get('queries') for c in r.get('checks',[])) for r in reassigned):
    raise ValueError('Cannot silently discard a searched company during reassignment')
   records=[r for r in records if r['company_id'] in assigned]
   call['reported_company_records']=len(records)
 assigned=next(b['company_ids'] for b in task['assignments'] if b['batch']==n)
 indexed={r['company_id']:r for r in records}
 # Preserve completed exact-domain queries even if the worker times out while
 # writing its prose report. No funding conclusion or identity claim is inferred.
 for cid in assigned:
  existing=indexed.get(cid,{})
  if any(c.get('queries') for c in existing.get('checks',[])):continue
  domains=set()
  for key in ['domain_at_decision','current_domain','observed_domains','query_domains']:
   domains.update(d.lower().removeprefix('https://').removeprefix('http://').removeprefix('www.').rstrip('/') for d in identities.get(cid,{}).get(key,'').split('|') if d)
  matches=[q for q in queries if any(re.search(r'(?<![a-z0-9.-])'+re.escape(d)+r'(?![a-z0-9.-])',q.lower()) for d in domains if '.' in d)]
  if matches:
   derived=dict(channel='DISCOVERY',status='LEAD_ONLY',queries=matches,sources=[],
    provenance='EXACT_DOMAIN_IN_SUCCESSFUL_TOOL_QUERY_NOT_WORKER_CONCLUSION')
   if existing:existing.setdefault('checks',[]).append(derived)
   else:
    existing=dict(company_id=cid,checks=[derived],funding_leads=[],remaining_channels=list(task['channels']))
    records.append(existing);indexed[cid]=existing
 if records:
  data=dict(batch=n,execution=execution,records=records,worker_call_status=batch['status'],
   note='Actual tool requests/results extracted. Exact-domain query mapping preserves work before report writes; it does not verify result identity or funding. Draft conclusions remain unadjudicated. No labels changed by import.')
  (dest/f'batch-{n}-reviewed.json').write_text(json.dumps(data,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
  call['imported_records_with_provenance']=len(records)
 summary['calls'].append(call)
(dest/'execution_summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
print(json.dumps({k:summary[k] for k in ['controller_status','calls']},ensure_ascii=True)[:2000])
