"""Summarize real website checks on different calendar days, never company death.

A bot challenge, access denial, missing path, or transport failure is not an
issuer shutdown statement. Checks of different domain names remain separate.
"""
from datetime import datetime, timezone, timedelta
from urllib.parse import urlsplit

LOCAL_TIME = timezone(timedelta(hours=-5), 'America/Port-au-Prince UTC-05')


def website_host(url):
    host = (urlsplit(url).hostname or '').lower().rstrip('.')
    return host[4:] if host.startswith('www.') else host


def check_day(observed_utc):
    stamp = datetime.fromisoformat(observed_utc.replace('Z', '+00:00'))
    if stamp.tzinfo is None:
        raise ValueError('Website observation requires a timezone')
    return stamp.astimezone(LOCAL_TIME).date().isoformat()


def access_result(row):
    if row.get('status') == 'RESERVED_NOT_COMPLETED':
        return 'ATTEMPT_NOT_COMPLETED'
    code = row.get('http_status')
    try:
        code = int(code)
    except (ValueError, TypeError):
        return 'TRANSPORT_FAILURE_UNSPECIFIED' if row.get('error') else 'UNKNOWN'
    if 200 <= code < 300:
        return 'HTTP_RESPONSE_READ_CONTENT_REVIEW_NEEDED'
    if code in (401, 403, 429):
        return 'ACCESS_RESTRICTED_NOT_OUTAGE'
    if code in (404, 410):
        return 'REQUESTED_PAGE_NOT_FOUND'
    if 500 <= code < 600:
        return 'SERVER_ERROR'
    if 300 <= code < 400:
        return 'REDIRECT_UNRESOLVED'
    return 'OTHER_HTTP_ERROR'


def summarize(checks, company_id, host):
    selected = [r for r in checks if r.get('company_id') == company_id
                and website_host(r.get('url', '')) == website_host('https://' + host)
                and r.get('status') != 'RESERVED_NOT_COMPLETED']
    by_day = {}
    for row in sorted(selected, key=lambda r: r['observed_utc']):
        by_day.setdefault(check_day(row['observed_utc']), []).append(row)
    latest = sorted(by_day)[-3:]
    states = {day: sorted({access_result(r) for r in by_day[day]}) for day in latest}
    # A success anywhere in the last-three-day sample defeats sustained failure.
    failures = {'TRANSPORT_FAILURE_UNSPECIFIED', 'REQUESTED_PAGE_NOT_FOUND',
                'SERVER_ERROR', 'OTHER_HTTP_ERROR'}
    three_failed = (len(latest) == 3 and
                    all(set(states[day]) <= failures for day in latest))
    return dict(company_id=company_id, host=host, distinct_check_days=len(by_day),
                latest_three_days=latest, access_states_by_day=states,
                three_different_days_checked=len(latest) == 3,
                sustained_access_failure_observed=three_failed,
                website_identity_independently_verified=False,
                presumed_dead='NOT_ESTABLISHED',
                confirmed_shutdown='NOT_ESTABLISHED',
                historical_cutoff_inference='NONE_CURRENT_CHECKS_ONLY',
                limitation='HTTP success needs identity/content review; failures do not prove company closure or historical inactivity.')
