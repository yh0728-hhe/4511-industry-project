"""Outcome ascertainment: financing evidence OR reviewed shutdown, deduplicated.

Coverage is not investment success. Never rewrite unknown financing as zero.
Current website observations do not replace historical endpoint evidence.
"""
import csv
import hashlib
import json
from datetime import date
from pathlib import Path

FUNDING = Path('results/candidates/funding_y_source_grace_v1/company_labels.csv')
STATUS = Path('results/candidates/supplementary_status_v1/company_status.json')
PROVIDER_STATUS = Path('data/metadata/user_evidence_20261115/provider_status_reviews.json')
OUT = Path('results/candidates/outcome_coverage_v1')
CUTOFF = '2026-04-04'


def build(funding, status, provider_reviews=()):
    by_id = {r['company_id']: r for r in status}
    ids = {r['company_id'] for r in funding}
    if len(ids) != len(funding) or len(by_id) != len(status) or ids != set(by_id):
        raise ValueError('Unique matching cohort required')
    provider = {}
    for review in provider_reviews:
        cid = review['company_id']
        if cid not in ids or cid in provider:
            raise ValueError('Provider status must map uniquely to cohort')
        if (review.get('review_status') != 'APPROVED_PROVIDER_STATUS'
                or review.get('identity_verified') is not True
                or not review.get('evidence_receipts')):
            raise ValueError('Reviewed provider identity and evidence required')
        provider[cid] = review
    result = []
    for f in funding:
        s = by_id[f['company_id']]
        funded = f['funding_y'] == 'YES'
        witnessed = s.get('historical_shutdown_evidenced_by', '')
        urls = s.get('reviewed_evidence_urls', [])
        closure = (s.get('outcome_cutoff') == CUTOFF
            and s.get('historical_company_shutdown_declaration') == 'YES'
            and bool(witnessed) and witnessed <= CUTOFF
            and bool(s.get('historical_shutdown_evidence_kind')) and bool(urls))
        presumed = (s.get('outcome_cutoff') == CUTOFF
            and s.get('jeff_presumed_dead_at_cutoff') == 'YES' and bool(urls))
        p = provider.get(f['company_id'], {})
        provider_date = p.get('reported_status_date', '')
        provider_closed = (p.get('reported_status') == 'Out of Business'
            and bool(provider_date) and date.fromisoformat(provider_date) <= date.fromisoformat(CUTOFF)
            and p.get('coverage_eligible') is True)
        covered = funded or closure or presumed or provider_closed
        reasons = []
        if funded: reasons.append('FINANCING_OBSERVED')
        if closure: reasons.append('COMPANY_SHUTDOWN_DECLARATION')
        if presumed: reasons.append('JEFF_RULE_PRESUMED_DEAD')
        if provider_closed: reasons.append('REVIEWED_PROVIDER_OUT_OF_BUSINESS')
        result.append(dict(company_id=f['company_id'], name_at_decision=f['name_at_decision'],
            financing_y=f['funding_y'], shutdown_declaration_by_status_cutoff='YES' if closure else 'UNKNOWN',
            jeff_rule_presumed_dead_by_cutoff='YES' if presumed else 'NOT_ESTABLISHED',
            provider_reported_status=p.get('reported_status', ''),
            provider_reported_status_date=provider_date,
            provider_status_source=p.get('source_url', ''),
            provider_status_accepted_for_coverage='YES' if provider_closed else 'NO',
            provider_status_note=p.get('note', ''),
            outcome_covered='YES' if covered else 'NO', coverage_basis='|'.join(reasons) or 'UNRESOLVED',
            status_outcome_cutoff=CUTOFF, shutdown_evidenced_by=witnessed if closure else '',
            status_evidence_urls='|'.join(urls), directory_status_proxy=s.get('directory_status_proxy', ''),
            acquisition_announcement_by_cutoff=s.get('acquisition_announcement_by_cutoff', 'UNKNOWN'),
            financing_negative_inferred='NO'))
    return result


def main():
    with FUNDING.open(encoding='utf-8-sig', newline='') as stream:
        funding = list(csv.DictReader(stream))
    rows = build(funding, json.loads(STATUS.read_text(encoding='utf-8')),
        json.loads(PROVIDER_STATUS.read_text(encoding='utf-8')))
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT/'company_outcome_coverage.csv').open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    positive = {r['company_id'] for r in rows if r['financing_y'] == 'YES'}
    shutdown = {r['company_id'] for r in rows if r['shutdown_declaration_by_status_cutoff'] == 'YES'}
    presumed = {r['company_id'] for r in rows if r['jeff_rule_presumed_dead_by_cutoff'] == 'YES'}
    provider = {r['company_id'] for r in rows if r['provider_status_accepted_for_coverage'] == 'YES'}
    union = positive | shutdown | presumed | provider
    summary = dict(cohort=len(rows), funding_observed=len(positive),
        funding_coverage_pct=100*len(positive)/len(rows), reviewed_shutdowns=len(shutdown),
        reviewed_provider_out_of_business=len(provider),
        established_jeff_rule_presumed_dead=len(presumed), outcome_covered=len(union),
        outcome_coverage_pct=100*len(union)/len(rows), outcome_unresolved=len(rows)-len(union),
        extra_covered_without_financing=sorted((shutdown | presumed | provider)-positive),
        overlap_financing_and_shutdown=len(positive & (shutdown | presumed | provider)),
        formula='|financing observed UNION reviewed shutdown UNION reviewed provider business-cessation UNION established Jeff-rule presumed dead| / cohort',
        status_cutoff=CUTOFF, financing_labels_modified=False,
        active_without_financing_counts_as_covered=False, acquisition_alone_counts_as_covered=False,
        note='Rule-presumed death remains distinct from shutdown declaration. No-access, stale copyright or sparse captures alone do not establish the silence interval.',
        inputs_sha256={str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in (FUNDING, STATUS, PROVIDER_STATUS)})
    (OUT/'manifest.json').write_text(json.dumps(summary, indent=2, sort_keys=True)+'\n', encoding='utf-8')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__':
    main()
