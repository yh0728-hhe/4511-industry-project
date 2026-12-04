"""Audit all cohort IDs against actual cached query batches and late disclosures.

Raw caches remain outside Git. Optional refresh uses one authorized round query;
no key, request headers or response body is printed or written to metadata.
"""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import urllib.error
import urllib.request
from urllib.parse import urlsplit

from round_batch_validation import require_usable_round_batch

META = Path('data/metadata/source_aware_y_20261113')


def read_rows(path):
    with Path(path).open(encoding='utf-8-sig') as stream:
        return list(csv.DictReader(stream))


def save(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True)+'\n', encoding='utf-8')


def domain(value):
    return (urlsplit(value if '://' in value else 'https://'+value).hostname or '').lower().removeprefix('www.')


def collect(cache_root, refresh=False, env_path=None, raw_out=None):
    META.mkdir(parents=True, exist_ok=True)
    companies = read_rows('data/interim/crunchbase/crunchbase_companies.csv')
    labels = read_rows('results/candidates/funding_y_multisource_v1/company_labels.csv')
    by_id = {r['company_id']: r for r in companies}
    by_owner = {r['cb_permalink']: r for r in companies if r['cb_permalink']}
    if len(by_owner) != sum(bool(r['cb_permalink']) for r in companies):
        raise ValueError('Duplicate baseline owner; cannot assign one company twice')
    owners = sorted(by_owner)
    records = {}
    queried = set()
    batch_receipts = []
    for start in range(0, len(owners), 25):
        chunk = owners[start:start+25]
        tag = hashlib.sha1('|'.join(chunk).encode()).hexdigest()[:16]
        path = Path(cache_root)/('rounds_'+tag+'.json')
        if not path.exists():
            batch_receipts.append(dict(batch_hash=tag, requested_owner_count=len(chunk), status='CACHE_NOT_AVAILABLE'))
            continue
        raw = path.read_bytes()
        data = json.loads(raw)
        batch = require_usable_round_batch(data, None, chunk)
        queried.update(chunk)
        for props in batch:
            owner = (props.get('funded_organization_identifier') or {}).get('permalink')
            identifier = props.get('identifier') or {}
            eid = identifier.get('uuid') or identifier.get('permalink')
            if not eid:
                raise ValueError('Round identifier required for deduplication')
            records[eid] = props
        batch_receipts.append(dict(batch_hash=tag, requested_owner_count=len(chunk),
            status='COMPLETE_DEFINED_QUERY', returned_entities=len(batch), response_count=data.get('count'),
            response_sha256=hashlib.sha256(raw).hexdigest()))

    requests = []
    if refresh:
        # Only these two concrete late-window candidates are refreshed. No blind
        # name search or unrelated same-name issuer can enter this response.
        target_ids = ['greenboard', 'nanocorp']
        chunk = [by_id[cid]['cb_permalink'] for cid in target_ids]
        raw_out = Path(raw_out)
        raw_out.mkdir(parents=True, exist_ok=True)
        cached = raw_out/'late_round_refresh.json'
        if cached.exists():
            fresh = json.loads(cached.read_text(encoding='utf-8'))
        else:
            from crunchbase_recover import read_key
            key = read_key(str(env_path))
            payload = dict(field_ids=['identifier', 'announced_on', 'investment_type', 'money_raised',
                'funded_organization_identifier', 'investor_identifiers'], limit=1000,
                order=[dict(field_id='announced_on', sort='asc')],
                query=[dict(type='predicate', field_id='funded_organization_identifier',
                    operator_id='includes', values=chunk)])
            intent = dict(sequence=1, started_utc=datetime.now(timezone.utc).isoformat(),
                endpoint='/searches/funding_rounds', companies=target_ids, status='RESERVED')
            requests.append(intent)
            save(META/'api_requests.json', dict(actual_attempts_reserved=1, requests=requests))
            req = urllib.request.Request('https://api.crunchbase.com/api/v4/searches/funding_rounds',
                data=json.dumps(payload).encode(), method='POST',
                headers={'X-cb-user-key': key, 'Content-Type': 'application/json',
                    'User-Agent': 'columbia-ieor4511-academic-research'})
            try:
                with urllib.request.urlopen(req, timeout=40) as response:
                    body = response.read()
                    fresh = json.loads(body)
                    intent.update(status='HTTP_200', returned_entities=len(fresh.get('entities', [])),
                        response_count=fresh.get('count'), response_sha256=hashlib.sha256(body).hexdigest())
                    cached.write_bytes(body)
            except Exception as error:
                intent.update(status='REQUEST_FAILED', error_type=type(error).__name__,
                    http_status=error.code if isinstance(error, urllib.error.HTTPError) else None)
                save(META/'api_requests.json', dict(actual_attempts_reserved=1, requests=requests))
                raise RuntimeError('Authorized refresh failed; no retry or response-body disclosure') from None
            save(META/'api_requests.json', dict(actual_attempts_reserved=1, requests=requests))
        fresh_rows = require_usable_round_batch(fresh, None, chunk)
        # A complete refresh replaces, rather than appends to, these owners' old rows.
        records = {k: v for k, v in records.items()
            if (v.get('funded_organization_identifier') or {}).get('permalink') not in chunk}
        for props in fresh_rows:
            identifier = props.get('identifier') or {}
            records[identifier.get('uuid') or identifier['permalink']] = props
        queried.update(chunk)

    round_counts = {}
    late = []
    for eid, props in sorted(records.items()):
        owner = (props.get('funded_organization_identifier') or {}).get('permalink')
        company = by_owner[owner]
        cid = company['company_id']
        round_counts[cid] = round_counts.get(cid, 0)+1
        announced = props.get('announced_on') or ''
        if not '2026-04-04' < announced <= '2026-07-04':
            continue
        allowed_domains = {domain(x) for x in company['our_domains'].split('|') if x}
        matched = domain(company['cb_website']) in allowed_domains and company['resolution'] == 'MATCHED_DOMAIN'
        identifier = props.get('identifier') or {}
        # Keep all candidate events, including unresolved identity, in the ledger.
        late.append(dict(company_id=cid, event_id=eid, event_date=announced,
            date_semantics='PROVIDER_ANNOUNCED_ON',
            source_url='https://www.crunchbase.com/funding_round/'+identifier['permalink'],
            evidence_class='PRIMARY_ROUND_LEVEL', evidence_tier='CRUNCHBASE_EVENT',
            date_boundary_risk='YES' if announced == '2026-07-01' else 'NO',
            identity_review='MATCHED_CACHED_DOMAIN' if matched else 'HELD'))

    rows = []
    for label in labels:
        cid = label['company_id']
        company = by_id.get(cid, {})
        owner = company.get('cb_permalink', '')
        checked = owner in queried
        rows.append(dict(company_id=cid, baseline_identity_resolution=company.get('resolution', 'MISSING'),
            rounds_query_scope='COMPLETE_DEFINED_QUERY' if checked else 'IDENTITY_OR_QUERY_UNRESOLVED',
            returned_round_count=round_counts.get(cid, 0) if checked else '',
            late_disclosure_events=sum(e['company_id'] == cid for e in late),
            full_public_history_exhausted=False))
    with (META/'company_source_check.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    save(META/'late_disclosure_events.json', dict(events=late, scope='Mapped cached/refreshed Crunchbase rounds only; not exhaustive news histories.'))
    summary = dict(cohort=len(rows), defined_round_query_checked=sum(r['rounds_query_scope'] == 'COMPLETE_DEFINED_QUERY' for r in rows),
        companies_with_returned_rounds=sum(bool(r['returned_round_count']) for r in rows),
        identity_or_query_unresolved=sum(r['rounds_query_scope'] != 'COMPLETE_DEFINED_QUERY' for r in rows),
        late_disclosure_events=len(late), complete_batch_receipts=batch_receipts,
        openai_calls=0, exhaustive_histories_certified=0)
    save(META/'cache_scope_audit.json', summary)
    print(json.dumps({k: v for k, v in summary.items() if k != 'complete_batch_receipts'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache-root', required=True)
    parser.add_argument('--refresh-late', action='store_true')
    parser.add_argument('--env')
    parser.add_argument('--raw-out')
    args = parser.parse_args()
    collect(args.cache_root, args.refresh_late, args.env, args.raw_out)
