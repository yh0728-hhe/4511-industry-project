"""Read-only report DTO from completed artifacts; never admits evidence or calls a model."""
import hashlib,json,math,re
from datetime import datetime,timezone
from pathlib import Path
from urllib.parse import urlsplit
from .contracts import CompanySeed,digest
from .archived_publisher import PUBLISHER_CONTEXT_TOPIC,YC_PROFILE_TOPIC
from .archived_repository import TOPIC as REPOSITORY_TOPIC

SCHEMA_VERSION='research-report-v1'
SOURCE_KEYS={'fact_id','source_id','topic','url','available_by','content_sha256','proof_kind'}

def _pairs(items):
    out={}
    for k,v in items:
        if k in out:raise ValueError('REPORT_DUPLICATE_KEY')
        out[k]=v
    return out

def _constant(_):raise ValueError('REPORT_NONFINITE_INPUT')
def _sha(raw):return hashlib.sha256(raw).hexdigest()
def _hex(v):return isinstance(v,str) and re.fullmatch(r'[a-f0-9]{64}',v) is not None

def _read(path,hashes,key,optional=False):
    if path.is_symlink():raise ValueError('REPORT_SYMLINK_INPUT')
    if not path.exists() and optional:return None
    if not path.is_file():raise ValueError('REPORT_MISSING_INPUT')
    with path.open('rb') as stream:raw=stream.read(4_000_001)
    if len(raw)>4_000_000:raise ValueError('REPORT_INPUT_BOUND')
    hashes[key]=_sha(raw)
    return json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_pairs,parse_constant=_constant)

def _text(v,limit=20000):
    if not isinstance(v,str) or len(v)>limit:raise ValueError('REPORT_TEXT_INVALID')
    return v

def _strings(v,limit=64):
    if type(v) is not list or len(v)>limit:raise ValueError('REPORT_LIST_INVALID')
    return [_text(x) for x in v]

def _date(v):
    d=datetime.fromisoformat(_text(v,64))
    if d.tzinfo is None:raise ValueError('REPORT_DATE_UNVERIFIED')
    return d.astimezone(timezone.utc)

def _number(v,integer=False):
    if type(v) not in ((int,) if integer else (int,float)):return None
    return v if math.isfinite(v) and v>=0 else None

def _url(v):
    if not isinstance(v,str) or len(v)>4096 or any(c.isspace() or ord(c)<32 or ord(c) in (34,60,62,92,96,127) for c in v):return None
    try:
        u=urlsplit(v);port=u.port
        if u.scheme not in ('http','https') or not u.hostname or u.username is not None or u.password is not None or port==0:return None
    except ValueError:return None
    return v

def _source(row,cutoff):
    if type(row) is not dict or set(row)!=SOURCE_KEYS:raise ValueError('REPORT_SOURCE_INDEX_INVALID')
    if not _hex(row['fact_id']) or not _hex(row['content_sha256']):raise ValueError('REPORT_SOURCE_HASH_INVALID')
    _text(row['source_id'],512);_text(row['topic'],256)
    if row['proof_kind'] not in ('READABLE_ARCHIVE','VERIFIED_ORIGINAL_PUBLICATION'):raise ValueError('REPORT_SOURCE_PROOF_INVALID')
    if _date(row['available_by'])>cutoff:raise ValueError('REPORT_SOURCE_AFTER_CUTOFF')
    return dict(row,url=_url(row['url']))

def _legacy_sources(root,plan,admitted,hashes):
    rows={};company=plan['company']['company_id']
    for field,filename,topic in [('sealed_profile_bootstrap','sealed_profile_receipt.json',YC_PROFILE_TOPIC),('sealed_warc_bootstrap','sealed_warc_receipt.json','archived-company-website')]:
        marker=plan.get(field)
        if not isinstance(marker,dict) or marker.get('fact_id') not in admitted:continue
        receipt=_read(root/filename,hashes,filename,optional=True)
        if not isinstance(receipt,dict):continue
        sid=marker.get('source_id');fid=marker['fact_id'];sha=receipt.get('context_sha256') if field=='sealed_profile_bootstrap' else receipt.get('extracted_text_sha256')
        if not isinstance(sid,str) or not _hex(sha) or digest('|'.join((company,topic,sid,sha)))!=fid:raise ValueError('REPORT_BOOTSTRAP_BINDING_MISMATCH')
        url=receipt.get('original_url')
        if field=='sealed_profile_bootstrap':
            if receipt.get('fact_id')!=fid or receipt.get('source_id')!=sid:raise ValueError('REPORT_BOOTSTRAP_BINDING_MISMATCH')
            matches=[r for r in receipt.get('source_receipts',[]) if r.get('context_source_id')==sid]
            url=matches[0].get('replay_url') if len(matches)==1 else None
        rows[fid]=dict(fact_id=fid,source_id=sid,topic=topic,url=url,available_by=marker.get('availability_upper_bound'),content_sha256=sha,proof_kind='READABLE_ARCHIVE')
    for filename,default_topic in [('publisher_receipts.json',PUBLISHER_CONTEXT_TOPIC),('linked_repository_receipts.json',REPOSITORY_TOPIC),('archive_receipts.json','ARCHIVED_WEBSITE_CONTENT')]:
        receipts=_read(root/filename,hashes,filename,optional=True)
        if receipts is None:continue
        if type(receipts) is not list or len(receipts)>128:raise ValueError('REPORT_RECEIPT_BOUND')
        for r in receipts:
            if not isinstance(r,dict):raise ValueError('REPORT_RECEIPT_INVALID')
            sid=r.get('context_source_id',r.get('source_id'));sha=r.get('context_text_sha256',r.get('visible_text_sha256'));topic=r.get('context_topic',default_topic)
            if not isinstance(sid,str) or not isinstance(topic,str) or not _hex(sha):continue
            fid=digest('|'.join((company,topic,sid,sha)))
            if fid in admitted:rows[fid]=dict(fact_id=fid,source_id=sid,topic=topic,url=r.get('replay_url'),available_by=r.get('memento_datetime'),content_sha256=sha,proof_kind='READABLE_ARCHIVE')
    return rows

def build_research_report(run_dir,*,execution_receipt=None):
    root=Path(run_dir).resolve(strict=True);hashes={}
    plan=_read(root/'plan.json',hashes,'plan.json');result=_read(root/'result.json',hashes,'result.json')
    if type(plan) is not dict or type(result) is not dict:raise ValueError('REPORT_OBJECT_REQUIRED')
    fingerprint=plan.get('fingerprint')
    if not _hex(fingerprint) or digest(json.dumps({k:v for k,v in plan.items() if k!='fingerprint'},sort_keys=True))!=fingerprint:raise ValueError('REPORT_PLAN_FINGERPRINT_MISMATCH')
    company=CompanySeed.from_dict(plan['company']);cutoff=_date(plan['as_of'])
    decision=result.get('decision');status=_text(result.get('status'),128)
    if decision not in ('MORE_DILIGENCE','INVEST','PASS'):raise ValueError('REPORT_DECISION_INVALID')
    acceptance=result.get('acceptance')
    if isinstance(acceptance,dict) and acceptance.get('decision')!=decision:raise ValueError('REPORT_ACCEPTANCE_MISMATCH')
    if isinstance(acceptance,dict):
        packet=acceptance.get('packet',{})
        if packet.get('source_run_fingerprint') not in (None,fingerprint):raise ValueError('REPORT_RUN_BINDING_MISMATCH')
    admitted=_strings(result.get('admitted_fact_ids',[]),128)
    if len(set(admitted))!=len(admitted) or not all(_hex(x) for x in admitted):raise ValueError('REPORT_FACT_IDS_INVALID')
    if 'source_index' in result:
        index=result['source_index']
        if type(index) is not list or len(index)>128:raise ValueError('REPORT_SOURCE_INDEX_BOUND')
        checked=[_source(r,cutoff) for r in index];catalog={r['fact_id']:r for r in checked}
        if len(catalog)!=len(index) or set(catalog)!=set(admitted):raise ValueError('REPORT_SOURCE_INDEX_MISMATCH')
    else:
        catalog=_legacy_sources(root,plan,admitted,hashes)
        catalog={fid:_source(row,cutoff) for fid,row in catalog.items()}
    sources=[];labels={}
    for fid in admitted:
        if fid not in catalog:continue
        r=catalog[fid];label='S'+str(len(sources)+1);labels[fid]=label
        scope=('Archived company profile; publisher statements are not independently corroborated.' if r['topic']==YC_PROFILE_TOPIC else 'Recorded source content passed mechanical availability checks; business claims and legal ownership are not independently verified.')
        sources.append(dict(label=label,url=r['url'],available_by=r['available_by'],scope=scope,fact_id=fid,content_sha256=r['content_sha256']))
    missing=[fid for fid in admitted if fid not in catalog]
    unlinked=sum(row['url'] is None for row in sources)
    limitations=['Company statements and model-generated considerations require independent corroboration.','No independently reviewed company-quality accuracy or investment-performance estimate is established.','Unknown evidence is not a negative financing or business-outcome label.','Source URLs can change; recorded availability describes the retained evidence, not present-day content.']
    if status=='DISCOVERY_RUNTIME_STOPPED':
        messages={
            'ARCHIVE_ACCESS_RESTRICTED':'Archive access was restricted. This report retains available evidence; restricted access is not a negative company finding.',
            'ARCHIVE_RATE_LIMITED':'The archive rate-limited this run. No automatic retry is performed; missing evidence remains unknown.',
            'CALL_CAP':'The configured call limit was reached. This is an incomplete analysis, not a negative company finding.',
            'STOP_OR_DEADLINE':'The run stopped or reached its deadline. Retained evidence is partial and no automatic retry is performed.',
            'CLI_QUOTA_EXHAUSTED':'The configured model account reported a quota limit. This is an incomplete analysis, not a negative company finding.'}
        limitations.append(messages.get(result.get('stop_reason'),'The run stopped before normal completion. Retained evidence and conclusions are incomplete.'))
    if missing:limitations.append('Some admitted contexts lack reportable source metadata in this saved package; the source catalogue is incomplete.')
    if unlinked:limitations.append('Some recorded source URLs are unavailable or not safe to display; source metadata is partial.')
    if not admitted:limitations.append('No source context was admitted in this run; this does not prove the company or evidence is absent.')
    if decision!='MORE_DILIGENCE' and not isinstance(acceptance,dict):limitations.append('No final acceptance artifact is recorded for this model-generated proposal.')
    trace=_read(root/'committee_trace.json',hashes,'committee_trace.json',optional=True);considerations=[]
    if trace is not None:
        if type(trace) is not list or len(trace)>256:raise ValueError('REPORT_TRACE_BOUND')
        finals=[r for r in trace if isinstance(r,dict) and r.get('stage')=='final_aggregation']
        if finals:
            args=finals[-1].get('arguments',[])
            if type(args) is not list or len(args)>32:raise ValueError('REPORT_ARGUMENT_BOUND')
            for a in args:
                if not isinstance(a,dict):raise ValueError('REPORT_ARGUMENT_INVALID')
                citations=_strings(a.get('cited_fact_ids',[]),128)
                if not citations or not set(citations)<=set(admitted):
                    limitations.append('A draft consideration was omitted because its citations do not match admitted contexts.');continue
                considerations.append(dict(side={'pro':'Opportunity','contra':'Risk'}.get(a.get('role'),'Draft'),text=_text(a.get('text')),citations=[labels.get(fid,'Source metadata unavailable') for fid in citations],review_note='Automatically generated and checked where recorded; not independently adjudicated or certified as business fact.'))
    backend=_number(result.get('backend_process_attempts'),True);managed=_number(result.get('managed_discovery_process_attempts'),True)
    calls=backend+managed if backend is not None and managed is not None else None
    usage=dict(model_cli_calls=calls,source_get_intents=_number(result.get('direct_source_http_attempts'),True),new_source_http=None,elapsed_seconds=_number(result.get('elapsed_seconds')),measurement_note='Retrieval intents may include cached reads. Internal inferences and invoice amounts remain unknown.')
    if execution_receipt is not None:
        measured=_read(Path(execution_receipt),hashes,'operator_execution_receipt')
        if type(measured) is not dict:raise ValueError('REPORT_OPERATOR_RECEIPT_INVALID')
        checks={'decision':decision,'run_status':status,'stop_reason':result.get('stop_reason'),'admitted_fact_ids':admitted,'backend_process_attempts':backend,'managed_discovery_process_attempts':managed}
        if any(measured.get(k)!=v for k,v in checks.items()):raise ValueError('REPORT_OPERATOR_RECEIPT_MISMATCH')
        elapsed=_number(measured.get('elapsed_seconds'));physical=_number(measured.get('new_source_http'),True)
        if elapsed is None or physical is None:raise ValueError('REPORT_OPERATOR_MEASUREMENT_INVALID')
        if usage['source_get_intents'] is not None and physical>usage['source_get_intents']:raise ValueError('REPORT_OPERATOR_MEASUREMENT_CONTRADICTION')
        if usage['elapsed_seconds'] is None:usage['elapsed_seconds']=elapsed
        usage['new_source_http']=physical;usage['measurement_note']+=' Elapsed/physical HTTP may be operator measurements matched to the recorded outcome and counts, not independent execution attestation.'
    budget=result.get('logical_call_budget',{});caps=budget.get('caps',{}) if isinstance(budget,dict) else {}
    if type(caps.get('model')) is int and type(caps.get('search')) is int:limitations.append(f'Recorded dispatch limits: {caps["model"]} model reservations and {caps["search"]} search/retrieval reservations; these are not a monetary invoice.')
    report=dict(schema_version=SCHEMA_VERSION,company_name=' '.join(company.name.split()),company_domain=company.domain,historical_cutoff=plan['as_of'],decision=decision,execution_status=status,stop_reason=_text(result.get('stop_reason','Not recorded'),256),summary=_text(result.get('rationale','No final research rationale was recorded.')),questions=_strings(result.get('essential_gaps',[])),considerations=considerations,sources=sources,usage=usage,limitations=list(dict.fromkeys(limitations)),admitted_context_count=len(admitted),unmapped_context_count=len(missing),unlinked_source_count=unlinked,integrity_note='Saved artifact consistency was checked; this is not source authenticity, independent claim verification or calibrated model quality.',report_state='COMPLETE_SOURCE_METADATA' if not missing and not unlinked else 'PARTIAL_SOURCE_METADATA',admissible_as_new_evidence=False)
    provenance=dict(schema_version=SCHEMA_VERSION,input_sha256=hashes,recorded_run_fingerprint=fingerprint,original_run_modified=False,model_calls=0,source_http=0,Y_changed=False,training=False,operator_receipt_used=execution_receipt is not None)
    return report,provenance
