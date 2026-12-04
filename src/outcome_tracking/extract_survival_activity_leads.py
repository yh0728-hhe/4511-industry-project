"""Extract dated company-associated activity leads from existing public YC HTML.

created_at is retained as creation, never silently renamed publication/closing.
Current profile association and dated metadata are retrospective leads, not
archived visibility or proof of continued operations through an endpoint.
"""
import argparse
import csv
from datetime import datetime
import hashlib
import html
import json
from pathlib import Path
import re
from urllib.parse import urlsplit, urlunsplit

META = 'data/metadata/survival_no_funding_20261107'
OUT = 'results/candidates/survival_no_funding_20261107'


def canonical_url(url):
    parts = urlsplit(url or '')
    query = parts.query if parts.hostname in ('www.youtube.com', 'youtube.com') else ''
    return urlunsplit((parts.scheme, parts.netloc, parts.path, query, ''))


def extract(props, cid, source):
    events = []
    company_id = props.get('company', {}).get('id')
    for launch in props.get('launches', []):
        nested_id = launch.get('company', {}).get('id')
        if not company_id or company_id != nested_id or launch.get('state') != 'public':
            continue
        day = (launch.get('created_at') or '')[:10]
        if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', day):
            continue
        try:
            datetime.strptime(day, '%Y-%m-%d')
        except ValueError:
            continue
        events.append(dict(company_id=cid, activity_date=day,
            date_semantics='YC_LAUNCH_CREATED_AT_NOT_PUBLICATION',
            title=' '.join((launch.get('title') or '').split()[:14]),
            source_url=canonical_url(launch.get('url') or launch.get('ycdc_launch_url')),
            observed_profile_url=source, source_tier='COMPANY_POST_HOSTED_ON_YC',
            identity_basis='Embedded company numeric ID equals the page company ID',
            source_company_id=company_id, archived_replay_verified='NO',
            assessment='DATED_ACTIVITY_LEAD_NOT_ENDPOINT_SURVIVAL_PROOF'))
    for news in props.get('newsItems', []):
        try:
            day = datetime.strptime(news.get('date', ''), '%b %d, %Y').date().isoformat()
        except ValueError:
            continue
        events.append(dict(company_id=cid, activity_date=day,
            date_semantics='NEWS_DATE_LISTED_BY_CURRENT_YC_PROFILE',
            title=' '.join((news.get('title') or '').split()[:14]),
            source_url=canonical_url(news.get('url')), observed_profile_url=source,
            source_tier='PROFILE_ASSOCIATED_NEWS_REQUIRES_ARTICLE_REVIEW',
            identity_basis='Current YC company profile association; article content not verified by extractor',
            source_company_id=company_id, archived_replay_verified='NO',
            assessment='LEAD_ONLY_ARTICLE_IDENTITY_DATE_AND_CONTENT_REVIEW_REQUIRED'))
    return events


def run(repo):
    repo = Path(repo)
    observations = json.loads((repo/META/'public_observations.json').read_text(encoding='utf-8'))
    parsed_path = repo/META/'yc_activity_parsed_inputs.json'
    parsed = json.loads(parsed_path.read_text(encoding='utf-8')) if parsed_path.exists() else {}
    events, source_hashes, unavailable, identities = [], {}, [], []
    for cid, obs in sorted(observations.items()):
        url = obs.get('yc', {}).get('url', '')
        cache = repo/'data/interim/survival_no_funding/raw_public'/(hashlib.sha256(url.encode()).hexdigest()+'.json')
        if cache.exists():
            response = json.loads(cache.read_text(encoding='utf-8'))
            match = re.search(r'data-page="([^"]+)"', response.get('body', ''))
            if not match:
                continue
            raw_props = json.loads(html.unescape(match.group(1))).get('props', {})
            raw_company = raw_props.get('company', {})
            curated = {k: raw_company.get(k) for k in ('id','name','website','ycdc_status')}
            curated['founders'] = [{k:f.get(k) for k in ('full_name','linkedin_url','twitter_url')}
                for f in raw_company.get('founders', [])]
            launches = []
            for launch in raw_props.get('launches', []):
                item = {k:launch.get(k) for k in ('created_at','title','url','ycdc_launch_url','state')}
                item['company'] = {k:launch.get('company',{}).get(k) for k in ('id','name')}
                launches.append(item)
            news_items = [{k:n.get(k) for k in ('title','url','date')} for n in raw_props.get('newsItems', [])]
            for item in news_items:
                item['url'] = canonical_url(item.get('url'))
            props = dict(company=curated, launches=launches, newsItems=news_items)
            parsed[cid] = dict(props=props, observed_utc=response.get('observed_utc',''),
                content_sha256=response.get('content_sha256',''))
        elif cid in parsed:
            response = parsed[cid]
            props = response['props']
        else:
            unavailable.append(cid)
            continue
        source_hashes[cid] = response.get('content_sha256', '')
        company = props.get('company', {})
        identities.append(dict(company_id=cid, observed_profile_url=url,
            observed_utc=response.get('observed_utc', ''),
            source_company_id=company.get('id'), name=company.get('name'),
            current_website=company.get('website'), status=company.get('ycdc_status'),
            public_founders=[{k:f.get(k) for k in ('full_name','linkedin_url','twitter_url')}
                for f in company.get('founders', [])],
            same_id_launch_company_names=sorted({l.get('company',{}).get('name','')
                for l in props.get('launches',[]) if l.get('company',{}).get('id')==company.get('id')}),
            caveat='Current public identity anchors; nested launch name can expose rename lead, not a verified historical pivot or X fact.'))
        events.extend(extract(props, cid, url))
    events.sort(key=lambda r: (r['company_id'], r['activity_date'], r['source_url']))
    meta = repo/META
    parsed_path.write_text(json.dumps(parsed, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    (meta/'dated_activity_leads.json').write_text(json.dumps(events, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    (meta/'company_identity_anchors.json').write_text(json.dumps(identities, indent=2, ensure_ascii=True)+'\n', encoding='utf-8')
    manifest = dict(events=len(events), companies_with_any_dated_lead=len({e['company_id'] for e in events}),
        companies_with_in_window_launch_creation_lead=len({e['company_id'] for e in events
            if e['date_semantics']=='YC_LAUNCH_CREATED_AT_NOT_PUBLICATION' and '2024-04-04'<e['activity_date']<='2026-04-04'}),
        input_html_hashes=source_hashes, missing_local_caches=unavailable,
        limitation='Leads only. No survival/death label assigned; created_at is not publication; no archived replay verified.',
        network_requests=0)
    (meta/'dated_activity_leads_manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    with (repo/OUT/'dated_activity_leads.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(events[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(events)
    return {k:v for k,v in manifest.items() if k!='input_html_hashes'}


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', default='.')
    args = p.parse_args()
    print(json.dumps(run(args.repo)))
