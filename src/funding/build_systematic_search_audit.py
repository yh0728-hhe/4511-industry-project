"""Export documented search work separately from financing outcomes.

Only explicit recorded tool requests/results support a new search check.
An existing event or cached identity is not proof every channel was searched.
This module never changes a financing/status label or assigns a negative.
"""
import argparse,csv,hashlib,json
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

CHANNELS=('IDENTITY','YC_NEWS','DISCOVERY','ISSUER','INVESTOR','PRESS','ARCHIVE','REGULATOR')
STATUSES={'CHECKED_NO_RELEVANT_RESULT','LEAD_ONLY','BODY_READ','ACCESS_FAILED','NOT_CHECKED'}
META='data/metadata/systematic_y_20261110'

def url_key(value):
    return (value or '').split('#',1)[0].rstrip('/')

def supported_check(check,execution):
    """A draft's assertion alone cannot certify that a query/fetch occurred."""
    queries=[q for q in check.get('queries',[]) if q in execution.get('queries',[])]
    fetched={url_key(s['url']):s for s in execution.get('fetches',[])}
    sources=[]
    for source in check.get('sources',[]):
        item=dict(source);proof=fetched.get(url_key(source.get('url')))
        if item.get('read_status')=='BODY_READ':
            if not proof or not proof.get('result_present') or proof.get('is_error'):
                item['read_status']='UNVERIFIED_WORKER_READ_CLAIM'
            else:
                item['read_status']='WORKER_FETCH_RESULT_PRESENT_NOT_ROOT_REVIEW'
        sources.append(item)
    status=check.get('status','NOT_CHECKED')
    if status not in STATUSES:raise ValueError('Unknown search-check status')
    has_fetch=any(url_key(s.get('url')) in fetched for s in sources)
    if status!='NOT_CHECKED' and not queries and not has_fetch:
        status='NOT_CHECKED_UNSUPPORTED_DRAFT_CLAIM'
    elif status=='BODY_READ' and not any(s['read_status']=='WORKER_FETCH_RESULT_PRESENT_NOT_ROOT_REVIEW' for s in sources):
        status='LEAD_ONLY_NO_CONFIRMED_FETCH_BODY'
    return dict(channel=check['channel'],status=status,executed_queries=queries,
                sources=sources,root_verified=False)

def build(repo,out=None):
    repo=Path(repo);out=Path(out) if out else repo/'results/candidates/systematic_y_search_v1'
    out.mkdir(parents=True,exist_ok=True)
    def load(name):return json.loads((repo/name).read_text(encoding='utf-8'))
    label_name='results/candidates/funding_y_multisource_v1/company_labels.csv'
    with (repo/label_name).open(encoding='utf-8-sig') as stream:
        labels=list(csv.DictReader(stream))
    with (repo/'data/interim/identifier_repair/company_identifiers_repaired.csv').open(encoding='utf-8-sig') as stream:
        identities={r['company_id']:r for r in csv.DictReader(stream)}
    anchors={r['company_id']:r for r in load('data/metadata/survival_no_funding_20261107/company_identity_anchors.json')}
    leads=load('data/metadata/survival_no_funding_20261107/dated_activity_leads.json')
    task=load('coordination/tasks/SYSTEMATIC-Y-20261110.json')
    targets={cid for b in task['assignments'] for cid in b['company_ids']}
    if len(labels)!=240 or len({r['company_id'] for r in labels})!=240:raise ValueError('Fixed cohort violated')
    if not targets.issubset({r['company_id'] for r in labels}):raise ValueError('Unknown assigned company')
    root_reviews={}
    for path in sorted((repo/META).glob('*_root_review.json')):
        review=json.loads(path.read_text(encoding='utf-8'))
        if review.get('root_body_read') and review.get('identity_verified'):
            root_reviews[review['company_id']]=review
    reviewed={};inputs=[label_name,'data/interim/identifier_repair/company_identifiers_repaired.csv',
        'data/metadata/survival_no_funding_20261107/company_identity_anchors.json',
        'data/metadata/survival_no_funding_20261107/dated_activity_leads.json',
        'coordination/tasks/SYSTEMATIC-Y-20261110.json']
    inputs.extend(str(p.relative_to(repo)).replace('\\','/') for p in sorted((repo/META).glob('*_root_review.json')))
    for path in sorted((repo/META).glob('batch-*-reviewed.json')):
        data=json.loads(path.read_text(encoding='utf-8'));inputs.append(str(path.relative_to(repo)).replace('\\','/'))
        assigned=next(b['company_ids'] for b in task['assignments'] if b['batch']==data['batch'])
        execution=data['execution']
        for row in data['records']:
            cid=row['company_id']
            if cid not in assigned:raise ValueError('Unassigned company')
            for check in row.get('checks',[]):
                if check['channel'] not in CHANNELS:raise ValueError('Unknown channel')
            previous=reviewed.get(cid,{})
            reviewed[cid]=dict(checks=previous.get('checks',[])+[supported_check(c,execution) for c in row.get('checks',[])],
                funding_leads=previous.get('funding_leads',[])+row.get('funding_leads',[]),
                batches=previous.get('batches',[])+[data['batch']],
                remaining_channels=row.get('remaining_channels',list(CHANNELS)))
    root_pass=repo/META/'root_search_pass.json'
    if root_pass.exists():
        inputs.append(str(root_pass.relative_to(repo)).replace('\\','/'))
        for row in json.loads(root_pass.read_text(encoding='utf-8'))['records']:
            cid=row['company_id']
            if cid not in targets:raise ValueError('Root search outside assigned universe')
            if not row.get('response_received') or row.get('source')!='ROOT_WEB_SEARCH_TOOL':continue
            previous=reviewed.setdefault(cid,dict(checks=[],funding_leads=[],batches=[]))
            previous['checks'].append(dict(channel='DISCOVERY',status='ROOT_QUERY_RESPONSE_RECEIVED',
                executed_queries=[row['query']],sources=[],root_verified=False,
                limitation='Search result read; original-source identity/funding is not established by this check.'))
    news_receipt_path=repo/META/'yc_news_link_receipts.json'
    news_receipts={}
    if news_receipt_path.exists():
        inputs.append(str(news_receipt_path.relative_to(repo)).replace('\\','/'))
        for row in json.loads(news_receipt_path.read_text(encoding='utf-8'))['records']:
            news_receipts.setdefault(row['company_id'],[]).append(row)
    dispositions={}
    disposition_path=repo/META/'root_adjudications.json'
    if disposition_path.exists():
        inputs.append(str(disposition_path.relative_to(repo)).replace('\\','/'))
        for row in json.loads(disposition_path.read_text(encoding='utf-8')):
            dispositions.setdefault(row['company_id'],[]).append(row)
    issuer_inventory={}
    inventory_path=repo/META/'issuer_source_inventory.json'
    if inventory_path.exists():
        inputs.append(str(inventory_path.relative_to(repo)).replace('\\','/'))
        issuer_inventory={r['company_id']:r for r in json.loads(inventory_path.read_text(encoding='utf-8'))['records']}
    source_worker_reviews={}
    source_worker_path=repo/META/'issuer_batch_reviews.json'
    if source_worker_path.exists():
        inputs.append(str(source_worker_path.relative_to(repo)).replace('\\','/'))
        for row in json.loads(source_worker_path.read_text(encoding='utf-8'))['records']:
            source_worker_reviews.setdefault(row['company_id'],[]).append(row)
    records=[]
    followup_reviews={}
    for name in ['worker_review.json','root_source_reviews.json']:
        path=repo/'data/metadata/systematic_y_20261111'/name
        if path.exists():
            inputs.append(str(path.relative_to(repo)).replace('\\','/'))
            for row in json.loads(path.read_text(encoding='utf-8'))['records']:
                followup_reviews.setdefault(row['company_id'],[]).append(dict(review_file=name,**row))
    for label in labels:
        cid=label['company_id'];identity=identities.get(cid,{});anchor=anchors.get(cid,{})
        review=reviewed.get(cid,{})
        checks=list(review.get('checks',[]))
        root_review=root_reviews.get(cid,{})
        if root_review:
            receipts=[dict(url=r['url'],read_status='ROOT_BODY_READ',status=r['status'],
                body_sha256=r['sha256']) for r in root_review.get('selected_receipts',[]) if r.get('status')==200]
            if not receipts and root_review.get('root_read_method'):
                receipts=[dict(url=root_review['source_urls'][0],read_status='ROOT_BODY_READ',
                    read_method=root_review['root_read_method'])]
            checks.append(dict(channel='ISSUER',status='ROOT_BODY_READ',executed_queries=[],
                sources=receipts,root_verified=True))
            for source in root_review.get('additional_root_source_reads',[]):
                if source['channel'] not in CHANNELS:raise ValueError('Unknown root-review channel')
                checks.append(dict(channel=source['channel'],status='ROOT_BODY_READ',
                    executed_queries=[],sources=[source],root_verified=True))
        if news_receipts.get(cid):
            checks.append(dict(channel='YC_NEWS',status='LINK_RETRIEVAL_RECORDED_READABILITY_NOT_CERTIFIED',
                executed_queries=[],root_verified=False,sources=news_receipts[cid]))
        if cid in issuer_inventory:
            checks.append(dict(channel='ISSUER',status='AUTOMATED_SOURCE_INVENTORY_NOT_FINANCING_REVIEW',
                executed_queries=[],root_verified=False,sources=[issuer_inventory[cid]]))
        searched=any(c['executed_queries'] for c in checks)
        channel_states={channel:([c for c in checks if c['channel']==channel] or
            [dict(channel=channel,status='NOT_CHECKED_IN_DOCUMENTED_NEW_PASS',executed_queries=[],sources=[],root_verified=False)]) for channel in CHANNELS}
        names=sorted({n for n in identity.get('observed_names','').split('|')+[anchor.get('name',''),label['name_at_decision']] if n})
        domains=set(d for d in identity.get('observed_domains','').split('|') if d)
        current_host=urlsplit(anchor.get('current_website','')).hostname
        if current_host:domains.add(current_host.removeprefix('www.'))
        records.append(dict(company_id=cid,name_at_decision=label['name_at_decision'],
            observed_names='|'.join(names),observed_domains='|'.join(sorted(domains)),
            public_founder_names=[f['full_name'] for f in anchor.get('public_founders',[])],
            cached_yc_profile=anchor.get('observed_profile_url',''),
            cached_yc_identity_anchor_available=bool(anchor),
            cached_yc_links=[dict(url=l['source_url'],title=l.get('title',''),date_lead=l.get('activity_date',''),
                original_body_read_in_this_pass=False) for l in leads if l['company_id']==cid],
            current_disclosure_answer=label['disclosure_in_window'],
            current_transaction_answer=label['transaction_in_window_confirmed'],
            existing_candidate_sources=label['source_urls'].split('|') if label['source_urls'] else [],
            assigned_new_pass=cid in targets,documented_search_record_present=bool(review),
            targeted_query_execution_recorded=searched,channel_checks=channel_states,
            worker_reported_funding_leads=review.get('funding_leads',[]),
            original_source_worker_drafts=source_worker_reviews.get(cid,[]),
            subsequent_source_reviews=followup_reviews.get(cid,[]),
            root_adjudications=dispositions.get(cid,[]),
            root_reviewed_financing_source_present=bool(root_review),
            fully_exhaustive_search_certified=False,
            search_status='TARGETED_QUERY_RECORDED_NOT_EXHAUSTIVE' if searched else
                ('PENDING_DOCUMENTED_TARGETED_QUERY' if cid in targets else 'EXISTING_OUTCOME_EVIDENCE_NOT_FULL_SOURCE_AUDIT'),
            financing_label_changed_by_this_audit=False,negative_label_assigned=False))
    (out/'company_search_audit.json').write_text(json.dumps(records,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
    counts=Counter(r['search_status'] for r in records)
    manifest=dict(cohort=240,assigned_new_pass=len(targets),documented_company_records=len(reviewed),
        issuer_sites_inventoried=len(issuer_inventory),
        issuer_sites_http200=sum(r.get('http_status')==200 for r in issuer_inventory.values()),
        original_source_worker_company_records=len(source_worker_reviews),
        target_companies_with_executed_query=sum(r['assigned_new_pass'] and r['targeted_query_execution_recorded'] for r in records),
        target_companies_still_missing_documented_query=sum(r['assigned_new_pass'] and not r['targeted_query_execution_recorded'] for r in records),
        search_status_counts=dict(counts),exhaustive_histories_certified=0,
        financing_labels_changed=False,verified_financing_negatives_created=0,
        limitation='Search execution coverage is not financing-outcome coverage. Worker source reads require independent adjudication before outcome changes. Missing logs are pending, not no-result. Cached YC links are leads, not proof the linked original was read.',
        input_sha256={name:hashlib.sha256((repo/name).read_bytes()).hexdigest() for name in inputs},
        output_sha256=hashlib.sha256((out/'company_search_audit.json').read_bytes()).hexdigest())
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',default='.');p.add_argument('--out');a=p.parse_args()
    print(json.dumps(build(a.repo,a.out)))
