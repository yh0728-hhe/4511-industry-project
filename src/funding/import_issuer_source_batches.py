"""Import bounded worker drafts and actual execution receipts, never Y labels."""
import argparse,collections,json
from pathlib import Path

def import_run(repo,run):
    repo,run=Path(repo),Path(run)
    task=json.loads((repo/'coordination/tasks/ISSUER-SOURCES-20261110.json').read_text(encoding='utf-8'))
    state=json.loads((run/'state.json').read_text(encoding='utf-8'))
    calls=[];records=[];errors=[]
    for call in state['calls']:
        batch=call['batch'];folder=run/f'batch-{batch}';uses={};results={};last={}
        for line in (folder/'stdout.jsonl').read_text(encoding='utf-8').splitlines():
            try:event=json.loads(line)
            except json.JSONDecodeError:continue
            if event.get('type')=='result':last=event
            blocks=event.get('message',{}).get('content',[])
            if not isinstance(blocks,list):continue
            for block in blocks:
                if block.get('type')=='tool_use':uses[block['id']]=block
                if block.get('type')=='tool_result':results[block['tool_use_id']]=block
        fetches={t['input'].get('url'):dict(tool_result_present=tid in results,
            result_is_error=results.get(tid,{}).get('is_error',False))
            for tid,t in uses.items() if t['name']=='WebFetch'}
        reads=sorted({t['input'].get('file_path','') for t in uses.values() if t['name']=='Read'})
        calls.append(dict(batch=batch,status=call['status'],started_utc=call['started_utc'],
            finished_utc=call.get('finished_utc'),submitted_prompt_sha256=call.get('submitted_prompt_sha256'),
            actual_tool_use_counts=dict(collections.Counter(t['name'] for t in uses.values())),
            local_read_paths=reads,
            usage={k:last.get(k) for k in ['subtype','is_error','num_turns','duration_ms','usage']}))
        path=folder/'findings.json'
        if not path.exists():continue
        try:draft=json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            errors.append(dict(batch=batch,reason='INCOMPLETE_JSON_NOT_IMPORTED'));continue
        assigned=next(b['company_ids'] for b in task['assignments'] if b['batch']==batch)
        submitted=(folder/'submitted_task.txt').read_text(encoding='utf-8')
        intake={r['company_id']:r for r in json.loads(submitted.split('\nBATCH '+str(batch)+'\n',1)[1])}
        seen=set()
        for row in draft.get('records',[]):
            cid=row.get('company_id')
            if cid not in assigned or cid in seen:
                errors.append(dict(batch=batch,company_id=cid,reason='DUPLICATE_OR_UNASSIGNED_ID_NOT_IMPORTED'));continue
            seen.add(cid);row['batch']=batch;row['root_admission']='NOT_AUTOMATICALLY_ADMITTED'
            for source in row.get('sources_read',[]):
                source['current_webfetch_receipt']=fetches.get(source.get('url'),dict(tool_result_present=False,result_is_error=False))
                source['reported_read_status']=source.get('read_status')
                if source.get('read_status')=='BODY_READ' and not source['current_webfetch_receipt']['tool_result_present']:
                    item=intake[cid]
                    if item.get('full_visible_text_cache_path') in reads:
                        source['read_scope_verdict']='LOCAL_READ_CALL_PRESENT_NOT_COMPLETE_HTML_OR_HISTORICAL_PROOF'
                    elif item.get('excerpt_is_complete_visible_text'):
                        source['read_scope_verdict']='COMPLETE_VISIBLE_TEXT_INCLUDED_IN_PROMPT_NOT_A_NEW_FETCH'
                    else:
                        source['read_status']='EXCERPT_ONLY'
                        source['read_scope_verdict']='UNSUPPORTED_FULL_BODY_CLAIM_DOWNGRADED_TO_PROVIDED_EXCERPT'
                source['provenance_limit']='Reported source read/excerpt is not independent root verification. A webfetch result can be an access shell; local cached text is not historical availability proof.'
            records.append(row)
    if len({r['company_id'] for r in records})!=len(records):raise ValueError('Company assigned twice across batches')
    data=dict(task_id=task['task_id'],run_status=state['status'],started_utc=state['started_utc'],
        finished_utc=state.get('finished_utc'),deadline_utc=state['deadline_utc'],calls=calls,
        imported_company_records=len(records),schema_errors=errors,
        financing_labels_changed=False,company_shutdown_labels_changed=False,
        root_review_required=True,paid_api_calls=0,records=records)
    out=repo/'data/metadata/systematic_y_20261110/issuer_batch_reviews.json'
    out.write_text(json.dumps(data,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
    return {k:v for k,v in data.items() if k not in ['records','calls']}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--run-dir',type=Path,required=True);a=p.parse_args()
    print(json.dumps(import_run(a.repo,a.run_dir)))
