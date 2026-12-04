"""Read the cached YC news links without filtering by funding words in titles.

HTML remains in an external local cache. Public source receipts alone enter
metadata; no funding, identity or survival classification is automated.
"""
import argparse,concurrent.futures,datetime as dt,hashlib,json
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
import requests
from bs4 import BeautifulSoup

def fetch(url,cache):
    receipt=dict(url=url,observed_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
                 original_body_independently_reviewed=False)
    parts=urlsplit(url)
    if parts.hostname in {'www.youtube.com','youtube.com','youtu.be'}:
        return dict(receipt,status='MEDIA_TRANSCRIPT_NOT_CHECKED')
    if parts.hostname=='news.ycombinator.com' and not parse_qs(parts.query).get('id'):
        return dict(receipt,status='MALFORMED_NEWS_URL_MISSING_ITEM_ID')
    try:
        response=requests.get(url,timeout=18)
        receipt.update(http_status=response.status_code,final_url=response.url,
            body_sha256=hashlib.sha256(response.content).hexdigest())
        receipt['status']='FETCHED_NOT_YET_INDEPENDENTLY_REVIEWED' if response.status_code==200 else 'HTTP_ACCESS_OR_CONTENT_FAILURE'
        if response.status_code==200:
            key=hashlib.sha256(url.encode()).hexdigest();(cache/(key+'.html')).write_bytes(response.content)
            soup=BeautifulSoup(response.content,'html.parser')
            receipt['page_title']=soup.title.get_text(' ',strip=True) if soup.title else ''
            for node in soup(['script','style','nav','footer','header']):node.decompose()
            text=soup.get_text(' ',strip=True);(cache/(key+'.txt')).write_text(text,encoding='utf-8')
            receipt['visible_text_characters']=len(text)
            # These flags select passages for manual reading; they never prove financing.
            lower=text.lower();receipt['funding_word_present']=any(w in lower for w in ['funding','raised','seed round','venture capital'])
    except requests.RequestException as error:
        receipt.update(status='TRANSPORT_FAILURE',error_type=type(error).__name__)
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',type=Path,default=Path('.'));p.add_argument('--cache-dir',type=Path,required=True);p.add_argument('--collect',action='store_true');a=p.parse_args()
    if not a.collect:raise SystemExit('No collection requested; existing receipts remain untouched')
    a.cache_dir.mkdir(parents=True,exist_ok=True)
    task=json.loads((a.repo/'coordination/tasks/SYSTEMATIC-Y-20261110.json').read_text(encoding='utf-8'))
    ids={cid for batch in task['assignments'] for cid in batch['company_ids']}
    links=json.loads((a.repo/'data/metadata/survival_no_funding_20261107/dated_activity_leads.json').read_text(encoding='utf-8'))
    selected=[r for r in links if r['company_id'] in ids and 'NEWS' in r.get('source_tier','')]
    urls=sorted({r['source_url'] for r in selected})
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        receipts=list(pool.map(lambda url:fetch(url,a.cache_dir),urls))
    by_url={r['url']:r for r in receipts}
    records=[dict(company_id=r['company_id'],yc_listed_date=r['activity_date'],
        yc_listed_date_is_only_a_lead=True,**by_url[r['source_url']]) for r in selected]
    target=a.repo/'data/metadata/systematic_y_20261110/yc_news_link_receipts.json'
    target.write_text(json.dumps(dict(records=records,unique_urls=len(urls),financing_labels_changed=False,
        limitation='HTTP200 may be a paywall/consent shell. Fetch receipts are not independent body review or funding conclusions. Out-of-window links retained; malformed links/media explicitly unresolved.'),indent=2,ensure_ascii=True)+'\n',encoding='utf-8')
    from collections import Counter
    print(json.dumps(dict(link_rows=len(records),unique_urls=len(urls),statuses=dict(Counter(r['status'] for r in receipts)))))
