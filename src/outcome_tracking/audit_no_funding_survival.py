"""Public survival triage for the 117 no-window-funding companies.

Today-only observations never establish a historical death date. Archive gaps,
an HTTP error, an old Last-Modified header, and YC Inactive are not themselves
company shutdown announcements. Funding labels are never modified.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import date, datetime, timezone
import hashlib
import html
import json
from pathlib import Path
import re
import urllib.error
import urllib.request
from urllib.parse import urlsplit

META = 'data/metadata/survival_no_funding_20261107'
OUT = 'results/candidates/survival_no_funding_20261107'
CACHE = 'data/interim/survival_no_funding/raw_public'
CUTOFF = '2026-04-04'


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def fetch(url, cache):
    key = hashlib.sha256(url.encode()).hexdigest()
    path = cache/(key+'.json')
    if path.exists():
        return json.loads(path.read_text(encoding='utf-8'))
    result = dict(url=url, observed_utc=datetime.now(timezone.utc).isoformat())
    try:
        request = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (compatible; academic company status research)'})
        with urllib.request.urlopen(request, timeout=12) as r:
            raw = r.read(1500000)
            result.update(http_status=r.status, final_url=r.url,
                last_modified=r.headers.get('Last-Modified', ''),
                content_sha256=hashlib.sha256(raw).hexdigest(),
                body=raw.decode('utf-8', 'replace'))
    except urllib.error.HTTPError as e:
        result.update(http_status=e.code, error='HTTP_ERROR')
    except Exception as e:
        result.update(http_status='', error=type(e).__name__)
    path.write_text(json.dumps(result)+'\n', encoding='utf-8')
    return result


def yc_fields(body):
    match = re.search(r'data-page="([^"]+)"', body)
    if not match:
        return {}
    try:
        data = json.loads(html.unescape(match.group(1)))
    except (ValueError, TypeError):
        return {}
    # Restrict extraction to the company's own object, not related companies.
    company = data.get('props', {}).get('company', {})
    if not isinstance(company, dict):
        return {}
    return {k: company.get(k, '') for k in ('name', 'slug', 'ycdc_status', 'website', 'one_liner')}


def site_fields(body):
    title = re.search(r'<title[^>]*>(.*?)</title>', body, re.I | re.S)
    body = re.sub(r'<(script|style)\b[^>]*>.*?</\1>', ' ', body, flags=re.I | re.S)
    text = html.unescape(re.sub('<[^>]+>', ' ', body))
    text = re.sub(r'\s+', ' ', text).strip()
    markers = []
    for phrase in ('wind down operations', 'shutting down', 'shut down', 'ceased operations',
                   'ceasing operations', 'no longer operating', 'domain is for sale'):
        match = re.search(re.escape(phrase), text, re.I)
        if match:
            markers.append(dict(phrase=phrase, excerpt=text[max(0, match.start()-75):match.end()+125]))
    return dict(title=html.unescape(title.group(1)).strip() if title else '',
                review_markers=markers)


def classify(historical, current, review):
    if review.get('current_status'):
        return review['current_status']
    if current == 'Inactive':
        return 'YC_REPORTED_INACTIVE_NOT_SHUTDOWN_CONFIRMED'
    if current == 'Acquired':
        return 'YC_REPORTED_ACQUIRED_NOT_DEAD'
    if current == 'Active':
        return 'YC_REPORTED_ACTIVE_ACTIVITY_DATE_UNVERIFIED'
    return 'UNDETERMINED'


def jeff_rules(review, as_of=CUTOFF):
    """Require reviewed observation coverage, not mere lack of search hits.

    Thresholds use calendar years. A recent observation disproves the no-info
    rule; absence can satisfy it only after the reviewer establishes coverage.
    Website no-update requires actual content comparisons through the endpoint.
    """
    endpoint = date.fromisoformat(as_of)
    one_year = endpoint.replace(year=endpoint.year-1)
    two_year = endpoint.replace(year=endpoint.year-2)
    last = review.get('last_verified_information_date')
    two = 'NOT_ESTABLISHED'
    if last:
        last = date.fromisoformat(last)
        if last <= endpoint and last > two_year:
            two = 'NO_RECENT_INFORMATION_EXISTS'
        elif last <= two_year and review.get('information_search_review_complete') is True:
            two = 'YES'
    one = 'NOT_ESTABLISHED'
    since = review.get('verified_website_unchanged_since')
    through = review.get('website_content_compared_through')
    if since and through and review.get('website_identity_verified') is True:
        if date.fromisoformat(since) <= one_year and date.fromisoformat(through) >= endpoint:
            one = 'YES'
    return one, two


def validate_historical_declaration(review, as_of=CUTOFF):
    """Do not turn an observation date or secondary profile date into closure."""
    if review.get('shutdown_announcement_by_cutoff') != 'YES':
        return
    allowed = {'ARCHIVED_FIRST_PARTY_STATEMENT',
        'OFFLINE_RECONSTRUCTED_ARCHIVED_FIRST_PARTY_STATEMENT'}
    if (review.get('closure_evidence_kind') not in allowed or
            review.get('identity_verified') is not True or review.get('proof_verified') is not True):
        raise ValueError('Historical shutdown declaration lacks reviewed identity/content proof')
    if date.fromisoformat(review['closure_evidenced_by']) > date.fromisoformat(as_of):
        raise ValueError('Shutdown evidence is after historical cutoff')
    if not review.get('urls'):
        raise ValueError('Historical declaration has no traceable source')


def validate_historical_acquisition(review, as_of=CUTOFF):
    if review.get('acquisition_announcement_by_cutoff') != 'YES':
        return
    if (review.get('acquisition_identity_verified') is not True or
            review.get('acquisition_source_proof_verified') is not True or
            not review.get('urls')):
        raise ValueError('Historical acquisition lacks reviewed identity/source proof')
    kind=review.get('acquisition_announcement_date_semantics')
    if kind=='ACQUIRER_POST_PLATFORM_JSONLD_DATE_PUBLISHED':
        bound=review.get('acquisition_announcement_date')
    elif kind in {'ARCHIVED_FIRST_PARTY_DECLARATION_AVAILABLE_BY',
                   'ARCHIVED_ACQUIRER_ARTICLE_WITH_PUBLISHER_DATE'}:
        bound=review.get('acquisition_evidenced_by')
    else:
        raise ValueError('Directory flags and inferred social IDs are not acquisition date proof')
    if not bound or date.fromisoformat(bound)>date.fromisoformat(as_of):
        raise ValueError('Acquisition evidence cannot establish the historical cutoff')


def build(repo, collect=False):
    repo = Path(repo)
    meta, out, cache = (repo/META, repo/OUT, repo/CACHE)
    for directory in (meta, out, cache):
        directory.mkdir(parents=True, exist_ok=True)
    funding_file = repo/'results/candidates/funding_y_multisource_v1/company_labels.csv'
    targets = [r for r in rows(funding_file) if r['funding_evidence_status'] == 'UNKNOWN_NO_PUBLIC_EVENT_RETURNED']
    identifiers = {r['company_id']: r for r in rows(repo/'data/interim/identifier_repair/company_identifiers_repaired.csv')}
    historical = {r['entity_id']: r for r in rows(repo/'data/processed/w24_raw_outcomes_24m.csv')}
    freshness = {r['company_id']: r for r in rows(repo/'data/interim/website_freshness/website_freshness.csv')}
    review_path = meta/'reviewed_evidence.json'
    reviews = {r['company_id']: r for r in json.loads(review_path.read_text(encoding='utf-8'))} if review_path.exists() else {}
    extra_review_files = []
    for name in ('accepted_worker_reviews.json', 'root_acquisition_reviews.json',
                 'root_legal_register_reviews.json', 'root_domain_chronology_reviews.json'):
        path = meta/name
        if path.exists():
            extra_review_files.append(META+'/'+name)
            for review in json.loads(path.read_text(encoding='utf-8')):
                cid = review['company_id']
                reviews[cid] = reviews.get(cid, {}) | review
    obs_path = meta/'public_observations.json'
    observations = json.loads(obs_path.read_text(encoding='utf-8')) if obs_path.exists() else {}
    daily_path = repo/'data/metadata/website_rechecks_20261110/observations.json'
    daily_checks = json.loads(daily_path.read_text(encoding='utf-8')) if daily_path.exists() else []
    if daily_path.exists():
        extra_review_files.append(str(daily_path.relative_to(repo)).replace('\\', '/'))
    if collect:
        jobs = {}
        def inspect(cid, kind, url):
            response = fetch(url, cache)
            fields = yc_fields(response.get('body', '')) if kind == 'yc' else site_fields(response.get('body', ''))
            return {k: v for k, v in response.items() if k != 'body'} | fields
        with ThreadPoolExecutor(max_workers=4) as pool:
            for r in targets:
                cid = r['company_id']
                ident = identifiers[cid]
                slug = ident['current_slug'] or ident['slug_at_decision']
                domain = ident['current_domain'] or ident['domain_at_decision']
                for kind, url in (('yc', 'https://www.ycombinator.com/companies/'+slug),
                                  ('website', 'https://'+domain if domain else '')):
                    if url and not observations.get(cid, {}).get(kind):
                        jobs[pool.submit(inspect, cid, kind, url)] = (cid, kind)
            for i, future in enumerate(as_completed(jobs), 1):
                cid, kind = jobs[future]
                observations.setdefault(cid, {})[kind] = future.result()
                obs_path.write_text(json.dumps(observations, indent=2)+'\n', encoding='utf-8')
                if i % 25 == 0:
                    print('Public page checks completed:', i, '/', len(jobs), flush=True)
    output = []
    for r in targets:
        cid = r['company_id']
        old, fresh = historical.get(cid, {}), freshness.get(cid, {})
        yc, site = observations.get(cid, {}).get('yc', {}), observations.get(cid, {}).get('website', {})
        # Supersede stale fetch failures only with completed checks of the same
        # requested URL; a new response does not alter operating-status labels.
        candidates = [site] + [x for x in daily_checks if x.get('company_id') == cid
            and x.get('url') == site.get('url') and x.get('observed_utc')
            and x.get('status') != 'RESERVED_NOT_COMPLETED']
        site = max(candidates, key=lambda x: x.get('observed_utc', ''))
        review = reviews.get(cid, {})
        validate_historical_declaration(review)
        validate_historical_acquisition(review)
        one_year, two_year = jeff_rules(review)
        output.append(dict(company_id=cid, name_at_decision=r['name_at_decision'],
            funding_status=r['funding_evidence_status'],
            historical_outcome_cutoff=CUTOFF,
            inherited_historical_survival=old.get('survival_at_cutoff_2026_04_04', ''),
            last_pre_cutoff_directory_status=old.get('survival_last_pre_cutoff_status', ''),
            last_pre_cutoff_directory_date=old.get('survival_last_pre_cutoff_date', ''),
            historical_directory_source=old.get('survival_evidence_source', ''),
            historical_shutdown_confirmed=review.get('shutdown_by_cutoff', 'UNKNOWN'),
            shutdown_announcement_by_cutoff=review.get('shutdown_announcement_by_cutoff', 'UNKNOWN'),
            shutdown_declaration_evidenced_by=review.get('closure_evidenced_by', ''),
            shutdown_evidence_kind=review.get('closure_evidence_kind', ''),
            reviewed_historical_event=review.get('historical_event', ''),
            acquisition_announcement_by_cutoff=review.get('acquisition_announcement_by_cutoff', 'UNKNOWN'),
            acquisition_announcement_date=review.get('acquisition_announcement_date', ''),
            acquisition_evidenced_by=review.get('acquisition_evidenced_by', ''),
            acquisition_announcement_date_semantics=review.get('acquisition_announcement_date_semantics', ''),
            reviewed_acquirer=review.get('acquirer', ''),
            legal_register=review.get('legal_register', ''),
            legal_entity_id=review.get('legal_entity_id', ''),
            legal_entity_status=review.get('legal_status', ''),
            legal_status_date=review.get('legal_status_date', ''),
            current_survival_status=classify(old, yc.get('ycdc_status', ''), review),
            current_yc_status=yc.get('ycdc_status', ''), current_yc_url=yc.get('url', ''),
            current_observed_utc=yc.get('observed_utc', site.get('observed_utc', '')),
            reviewed_current_company_website=review.get('reviewed_current_company_website', ''),
            current_website_url=site.get('final_url', site.get('url', '')),
            website_http_status=site.get('http_status', ''), website_title=site.get('title', ''),
            website_fetch_error=site.get('error', ''),
            website_observed_utc=site.get('observed_utc', ''),
            shutdown_or_parking_phrase_requires_review='|'.join(x['phrase'] for x in site.get('review_markers', [])),
            inherited_last_archive_capture_before_cutoff=fresh.get('last_change_before_cutoff', ''),
            jeff_one_year_no_website_update=one_year,
            jeff_two_year_no_information=two_year,
            jeff_presumed_dead_at_cutoff='YES_PROJECT_HEURISTIC' if 'YES' in (one_year, two_year) else 'NOT_ESTABLISHED',
            reviewed_evidence_urls='|'.join(review.get('urls', [])),
            reviewed_finding=review.get('finding', ''),
            detailed_search_coverage=review.get('worker_review_scope', ''),
            next_check='Dated company/investor/founder activity and historical archive content; redirects/pivots/acquisitions before death inference',
            limitation='Current access/status is not historical survival; no funding is not death; no archive capture is not no update; copyright/Last-Modified is not last activity.'))
    with (out/'company_survival_triage.csv').open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(output[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(output)
    manifest = dict(cohort=len(output), selection='UNKNOWN_NO_PUBLIC_EVENT_RETURNED only',
        source_funding_sha256=hashlib.sha256(funding_file.read_bytes()).hexdigest(),
        historical_inherited_status_counts=dict(Counter(r['inherited_historical_survival'] for r in output)),
        current_status_counts=dict(Counter(r['current_survival_status'] for r in output)),
        public_page_observations=sum(len(x) for x in observations.values()),
        website_fetch_failures=sum(bool(r['website_fetch_error']) for r in output),
        reviewed_company_records=len(reviews),
        company_shutdown_declarations_before_cutoff=sum(r['shutdown_announcement_by_cutoff']=='YES' for r in output),
        acquisition_announcements_before_cutoff=sum(r['acquisition_announcement_by_cutoff']=='YES' for r in output),
        matched_legal_entity_dissolutions=sum(r['legal_entity_status']=='DISSOLVED' for r in output),
        jeff_one_year_rule_established=sum(r['jeff_one_year_no_website_update']=='YES' for r in output),
        jeff_two_year_rule_established=sum(r['jeff_two_year_no_information']=='YES' for r in output),
        stage='REVIEWED_PRIMARY_SOURCE_CHECKPOINT_FULL_TEMPORAL_AUDIT_INCOMPLETE',
        funding_labels_modified=False, paid_API_calls=0)
    inputs = ['results/candidates/funding_y_multisource_v1/company_labels.csv',
        'data/interim/identifier_repair/company_identifiers_repaired.csv',
        'data/processed/w24_raw_outcomes_24m.csv',
        'data/interim/website_freshness/website_freshness.csv',
        META+'/public_observations.json', META+'/reviewed_evidence.json',
        'src/outcome_tracking/audit_no_funding_survival.py',
        META+'/archive_probe_observations.json', META+'/dgi_archived_bundle.json',
        META+'/dgi_archived_render_verification.json', META+'/rendered_public_observations.json'] + extra_review_files
    manifest['input_sha256'] = {name: hashlib.sha256((repo/name).read_bytes()).hexdigest()
        for name in inputs if (repo/name).exists()}
    manifest['output_sha256'] = hashlib.sha256((out/'company_survival_triage.csv').read_bytes()).hexdigest()
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    return manifest


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', default='.')
    p.add_argument('--collect', action='store_true')
    a = p.parse_args()
    print(json.dumps(build(a.repo, a.collect)))
