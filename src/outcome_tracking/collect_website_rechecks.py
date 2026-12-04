"""One new same-URL check per local day for the previously failed websites.

Existing observation times come from the website receipt itself, not its YC
profile. No future check, successful delivery, historical status or death is
invented. Run explicitly with --collect; reruns use the dated cache.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone, timedelta
import hashlib,json
from pathlib import Path
import audit_no_funding_survival as audit
from website_check_history import check_day, summarize, website_host


def build(repo,collect=False):
    repo=Path(repo)
    source=repo/'data/metadata/survival_no_funding_20261107/public_observations.json'
    old=json.loads(source.read_text(encoding='utf-8'))
    funding=audit.rows(repo/'results/candidates/funding_y_multisource_v1/company_labels.csv')
    ids={r['company_id'] for r in funding if r['funding_evidence_status']=='UNKNOWN_NO_PUBLIC_EVENT_RETURNED'}
    selected=[]
    for cid,obs in old.items():
        site=obs.get('website',{})
        if cid in ids and site.get('error') and site.get('url') and site.get('observed_utc'):
            selected.append(dict(company_id=cid,**site))
    if len(selected)>30:raise ValueError('More than the bounded 30 website rechecks; review scope first')
    day=check_day(datetime.now(timezone.utc).isoformat())
    meta=repo/'data/metadata/website_rechecks_20261110';meta.mkdir(parents=True,exist_ok=True)
    out=repo/'results/candidates/website_rechecks_20261110';out.mkdir(parents=True,exist_ok=True)
    cache=repo/'data/interim/survival_no_funding/raw_daily_checks'/day
    cache.mkdir(parents=True,exist_ok=True)
    p=meta/'observations.json'
    history=json.loads(p.read_text(encoding='utf-8')) if p.exists() else []
    known={(r['company_id'],r['url'],r['observed_utc']) for r in history}
    for row in selected:
        row={k:v for k,v in row.items() if k!='body'}
        row['record_origin']='EXISTING_WEBSITE_RECEIPT'
        key=(row['company_id'],row['url'],row['observed_utc'])
        if key not in known:history.append(row);known.add(key)
    def save():
        p.write_text(json.dumps(sorted(history,key=lambda r:(r['company_id'],r['observed_utc'])),indent=2)+'\n',encoding='utf-8')
    save()
    attempted=0
    if collect:
        targets=[r for r in selected if not any(
            x['company_id']==r['company_id'] and x['url']==r['url'] and
            check_day(x['observed_utc'])==day for x in history)]
        def one(row):
            # Cache path is new for each actual day, preventing old timestamps
            # from being relabeled as today's observation.
            value=audit.fetch(row['url'],cache)
            return dict(company_id=row['company_id'],record_origin='DAILY_SAME_URL_RECHECK',
                        **{k:v for k,v in value.items() if k!='body'},
                        **audit.site_fields(value.get('body','')))
        with ThreadPoolExecutor(max_workers=2) as pool:
            for future in as_completed([pool.submit(one,r) for r in targets]):
                value=future.result();history.append(value);attempted+=1;save()
                print(json.dumps({k:value.get(k) for k in ['company_id','http_status','error','final_url']}),flush=True)
    summaries=[summarize(history,r['company_id'],website_host(r['url'])) for r in sorted(selected,key=lambda x:x['company_id'])]
    (out/'company_access_history.json').write_text(json.dumps(summaries,indent=2)+'\n',encoding='utf-8')
    manifest=dict(selection='Prior failed current websites among current no-event subset; same requested URL only',
        companies=len(selected),new_checks_this_execution=attempted,local_calendar_day=day,
        day_timezone='America/Port-au-Prince UTC-05; dates in this November2026 run',
        three_different_days_checked=sum(r['three_different_days_checked'] for r in summaries),
        repeated_failure_three_days=sum(r['sustained_access_failure_observed'] for r in summaries),
        financing_labels_changed=0,company_shutdown_labels_changed=0,paid_api_calls=0,
        historical_cutoff='Current checks cannot establish April4,2026 status',
        next_check='At most one check on a later local day, after explicit execution; no scheduler installed',
        input_sha256={str(source.relative_to(repo)):hashlib.sha256(source.read_bytes()).hexdigest()},
        observations_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--repo',default='.')
    parser.add_argument('--collect',action='store_true');args=parser.parse_args()
    print(json.dumps(build(args.repo,args.collect)))
