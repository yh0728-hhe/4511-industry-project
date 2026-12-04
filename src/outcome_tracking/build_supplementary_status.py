"""A 240-company status view; keep directory proxies and reviewed facts separate.

Current website checks cannot be backdated to the historical endpoint. Neither
Inactive nor a website error is recoded as company death or a funding negative.
"""
import argparse,csv,hashlib,json
from collections import Counter
from pathlib import Path


def rows(path):
    with path.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))


def build(repo,out=None):
    repo=Path(repo);out=Path(out) if out else repo/'results/candidates/supplementary_status_v1'
    out.mkdir(parents=True,exist_ok=True)
    names=['data/processed/w24_raw_outcomes_24m.csv',
           'results/candidates/funding_y_multisource_v1/company_labels.csv',
           'results/candidates/survival_no_funding_20261107/company_survival_triage.csv']
    baseline,funding,triage=[rows(repo/name) for name in names]
    fund={r['company_id']:r for r in funding};reviews={r['company_id']:r for r in triage}
    if len(baseline)!=240 or len(fund)!=240 or len({r['entity_id'] for r in baseline})!=240:
        raise ValueError('Expected unique fixed240cohort in both baseline and funding')
    if {r['entity_id'] for r in baseline}!=set(fund):raise ValueError('Cohort identity mismatch')
    records=[]
    for base in baseline:
        cid=base['entity_id'];f=fund[cid];review=reviews.get(cid,{})
        proxy=base['survival_at_cutoff_2026_04_04']
        usable=base['endpoint_status']=='OK' and proxy in {'Active','Inactive','Acquired'}
        records.append(dict(company_id=cid,name_at_decision=base['name_at_decision'],
            outcome_cutoff='2026-04-04',directory_status_proxy=proxy,
            directory_proxy_available=usable,
            directory_observation_date=base['survival_last_pre_cutoff_date'],
            directory_source=base['survival_evidence_source'],
            directory_blind_window=base['survival_blind_window'],
            disclosure_in_window=f['disclosure_in_window'],
            transaction_in_window_confirmed=f['transaction_in_window_confirmed'],
            no_event_subset_review_performed=bool(review),
            reviewed_current_status=review.get('current_survival_status','NOT_REVIEWED_IN_THIS_PASS'),
            reviewed_current_company_website=review.get('reviewed_current_company_website',''),
            historical_company_shutdown_declaration=review.get('shutdown_announcement_by_cutoff','UNKNOWN'),
            historical_shutdown_evidenced_by=review.get('shutdown_declaration_evidenced_by',''),
            historical_shutdown_evidence_kind=review.get('shutdown_evidence_kind',''),
            acquisition_announcement_by_cutoff=review.get('acquisition_announcement_by_cutoff','UNKNOWN'),
            acquisition_announcement_date=review.get('acquisition_announcement_date',''),
            acquisition_evidenced_by=review.get('acquisition_evidenced_by',''),
            reviewed_acquirer=review.get('reviewed_acquirer',''),
            jeff_presumed_dead_at_cutoff=review.get('jeff_presumed_dead_at_cutoff','NOT_ESTABLISHED'),
            reviewed_evidence_urls=review.get('reviewed_evidence_urls','').split('|') if review.get('reviewed_evidence_urls') else [],
            limitation='Directory proxy is not independently verified endpoint operation; current status is not automatically historical. No website failure, Inactive status or shutdown assigns fundingNO.'))
    records.sort(key=lambda r:r['company_id'])
    (out/'company_status.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    manifest=dict(cohort=240,outcome_cutoff='2026-04-04',
        directory_proxy_available=sum(r['directory_proxy_available'] for r in records),
        directory_proxy_coverage_percent=round(100*sum(r['directory_proxy_available'] for r in records)/240,2),
        directory_proxy_status_counts=dict(Counter(r['directory_status_proxy'] for r in records)),
        historical_company_shutdown_declarations=sum(r['historical_company_shutdown_declaration']=='YES' for r in records),
        reviewed_acquisition_announcements_by_cutoff=sum(r['acquisition_announcement_by_cutoff']=='YES' for r in records),
        jeff_presumed_dead_at_cutoff=sum(r['jeff_presumed_dead_at_cutoff']=='YES_PROJECT_HEURISTIC' for r in records),
        current_review_scope=len(reviews),
        strict_status_coverage='NOT_YET_ESTABLISHED_FOR_FULL_COHORT',
        funding_labels_changed=False,
        inputs_sha256={name:hashlib.sha256((repo/name).read_bytes()).hexdigest() for name in names},
        output_sha256=hashlib.sha256((out/'company_status.json').read_bytes()).hexdigest())
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',default='.')
    p.add_argument('--out');a=p.parse_args();print(json.dumps(build(a.repo,a.out)))
