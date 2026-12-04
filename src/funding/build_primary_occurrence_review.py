"""Export company-reported occurrence intervals without silently changing Y.

Issuer timelines can state an actual fundraising month even when no Form D is
available. Preserve that information alongside, not as a fabricated SEC day.
"""
import argparse,hashlib,json
from datetime import date
from pathlib import Path
from evidence_intervals import (DateInterval,FinancingClaim,explicit_interval,
                                relation,review_disposition)


def build(repo,out=None):
    repo=Path(repo);out=Path(out) if out else repo/'results/candidates/primary_occurrence_review_v1'
    out.mkdir(parents=True,exist_ok=True)
    name='data/metadata/y_continuous_20261109/primary_occurrence_interval_reviews.json'
    event_name='data/metadata/y_recovery_20261107/public_primary_events_batch3.json'
    source=json.loads((repo/name).read_text(encoding='utf-8'))
    events={r['company_id']:r for r in json.loads((repo/event_name).read_text(encoding='utf-8'))}
    records=[]
    for r in source:
        interval=explicit_interval(r['occurrence_value'],r['occurrence_precision'])
        if (interval.lower.isoformat()!=r['occurrence_interval_lower'] or
                interval.upper.isoformat()!=r['occurrence_interval_upper']):
            raise ValueError('Recorded interval disagrees with explicit source precision')
        identity=r.get('identity_basis') or events.get(r['company_id'],{}).get('identity_evidence')
        disposition='ISSUANCE_SCOPE_NOT_ESTABLISHED'
        if r['claim_kind']=='EXECUTED_FINANCING':
            if r.get('disclosure_value'):
                disclosure=explicit_interval(r['disclosure_value'],r['disclosure_precision'])
            else:
                upper=date.fromisoformat(r['source_verified_available_by'][:10])
                disclosure=DateInterval(None,upper)
            disposition=review_disposition(FinancingClaim(r['company_id'],r['source_url'],identity,
                r['claim_kind'],r['capital_recipient'],interval,disclosure))
        records.append(dict(company_id=r['company_id'],source_url=r['source_url'],
            source_owner=r['source_owner'],identity_basis=identity,
            occurrence_value=r['occurrence_value'],occurrence_precision=r['occurrence_precision'],
            occurrence_interval_lower=interval.lower.isoformat(),occurrence_interval_upper=interval.upper.isoformat(),
            interval_relation=relation(interval).value,claim_kind=r['claim_kind'],
            review_disposition=disposition,raw_replay_url=r.get('raw_replay_url',''),
            source_verified_available_by=r.get('source_verified_available_by',''),
            main_transaction_label_changed=False,limits=r['limits']))
    (out/'company_occurrence_claims.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
    manifest=dict(reviewed_claims=len(records),
        issuer_reported_in_window_occurrence=sum(r['review_disposition']=='REVIEWABLE_IN_WINDOW_OCCURRENCE' for r in records),
        issuance_scope_held=sum(r['review_disposition']=='ISSUANCE_SCOPE_NOT_ESTABLISHED' for r in records),
        status='REVIEW_VIEW_NOT_A_NEW_APPROVED_ENDPOINT_OR_SEC_FIRST_SALE_LABEL',
        production_labels_changed=False,
        inputs_sha256={n:hashlib.sha256((repo/n).read_bytes()).hexdigest() for n in [name,event_name]})
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    return manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--repo',default='.')
    p.add_argument('--out');a=p.parse_args();print(json.dumps(build(a.repo,a.out)))
