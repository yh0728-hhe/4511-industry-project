"""Inventory current issuer pages/links; do not classify historical funding.

Reuse this inventory before further source searches. Raw HTML stays in the
external cache; selected URL/status/hash/link metadata is reproducible input.
"""
import argparse,concurrent.futures,datetime as dt,hashlib,json
from pathlib import Path
from urllib.parse import urlsplit,urljoin
from bs4 import BeautifulSoup
from collect_yc_news_search_audit import fetch

def site_key(url):
    p=urlsplit(url)
    return (p.hostname or '').lower().removeprefix('www.')+(p.path or '/').rstrip('/')

def inventory_one(job,cache,failures):
    cid,url=job;key=site_key(url)
    if key in failures:
        prior=failures[key]
        return dict(company_id=cid,url=url,status='SKIPPED_SAME_SITE_FAILURE_ALREADY_RECORDED_TODAY',
            prior_requested_url=prior['url'],prior_observed_utc=prior['observed_utc'],
            original_body_independently_reviewed=False,funding_link_candidates=[])
    receipt=fetch(url,cache);receipt['company_id']=cid;receipt['funding_link_candidates']=[]
    receipt['identity_not_independently_reconfirmed']=True
    if receipt.get('http_status')==200:
        raw=(cache/(hashlib.sha256(url.encode()).hexdigest()+'.html')).read_bytes()
        soup=BeautifulSoup(raw,'html.parser');links={}
        for a in soup.find_all('a',href=True):
            href=urljoin(receipt.get('final_url',url),a['href']);parts=urlsplit(href)
            if parts.scheme not in {'http','https'}:continue
            text=a.get_text(' ',strip=True);signal=(parts.path+' '+text).lower()
            if not any(word in signal for word in ['funding','fundrais','seed-round','seed round','raised','investor','/blog','/news','/about','/press','/careers','/jobs','/company','/story']):continue
            score=sum(word in signal for word in ['funding','fundrais','seed-round','seed round','raised'])
            links[href]=dict(url=href,anchor_text=text[:100],funding_keyword_score=score,
                target_body_read=False,scope='LINK_LEAD_NOT_FINANCING_OR_IDENTITY_EVIDENCE')
        receipt['funding_link_candidates']=sorted(links.values(),key=lambda x:(-x['funding_keyword_score'],x['url']))[:15]
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--cache-dir',type=Path,required=True);p.add_argument('--collect',action='store_true');a=p.parse_args()
    if not a.collect:raise SystemExit('Explicit collection flag required; existing receipts remain unchanged')
    a.cache_dir.mkdir(parents=True,exist_ok=True)
    queue=json.loads((a.repo/'data/metadata/systematic_y_20261110/source_followup_queue.json').read_text(encoding='utf-8'))['records']
    anchors={r['company_id']:r for r in json.loads((a.repo/'data/metadata/survival_no_funding_20261107/company_identity_anchors.json').read_text(encoding='utf-8'))}
    import csv
    with (a.repo/'data/interim/identifier_repair/company_identifiers_repaired.csv').open(encoding='utf-8-sig') as f:identities={r['company_id']:r for r in csv.DictReader(f)}
    today=dt.datetime.now(dt.timezone.utc).date().isoformat();failures={}
    rechecks=json.loads((a.repo/'data/metadata/website_rechecks_20261110/observations.json').read_text(encoding='utf-8'))
    for r in rechecks:
        if r.get('observed_utc','').startswith(today) and (r.get('error') or str(r.get('http_status','')) not in {'200','201','202'}):failures[site_key(r['url'])]=r
    jobs=[];missing=[]
    for r in queue:
        cid=r['company_id'];url=anchors.get(cid,{}).get('current_website','')
        if not url:
            domain=identities.get(cid,{}).get('current_domain','');url='https://'+domain if domain else ''
        if urlsplit(url).scheme in {'http','https'} and urlsplit(url).hostname:jobs.append((cid,url))
        else:missing.append(dict(company_id=cid,url=url,status='NO_VALID_CURRENT_SOURCE_URL',funding_link_candidates=[]))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:records=list(pool.map(lambda job:inventory_one(job,a.cache_dir,failures),jobs))
    records+=missing;records.sort(key=lambda r:r['company_id'])
    assert len(records)==137 and len({r['company_id'] for r in records})==137
    from collections import Counter
    out=dict(companies=137,observed_day_utc=today,status_counts=dict(Counter(r['status'] for r in records)),
        financing_labels_changed=False,company_shutdown_labels_changed=False,
        limitation='Current homepage content/link inventory is not financing evidence, historical availability, website inactivity or shutdown proof. Prior same-site failures skipped within day; no third distinct-day check fabricated.',records=records)
    (a.repo/'data/metadata/systematic_y_20261110/issuer_source_inventory.json').write_text(json.dumps(out,indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in out.items() if k!='records'}))
