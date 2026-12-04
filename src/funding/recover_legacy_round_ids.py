"""Recover stable round IDs from existing local caches, with no network access."""
import argparse
from collections import defaultdict
import csv
from decimal import Decimal
import hashlib
import json
from pathlib import Path


def recover(repo, cache):
    repo, cache = Path(repo), Path(cache)
    index, hashes = defaultdict(dict), {}
    def key(org, day, kind, money, investors):
        amount = str(Decimal(str(money)).normalize()) if money not in ('', None) else ''
        return org, day, kind, amount, '|'.join(sorted(set(investors)))
    for file in sorted(cache.glob('rounds_*.json')):
        hashes[file.name] = hashlib.sha256(file.read_bytes()).hexdigest()
        for e in json.loads(file.read_text(encoding='utf-8')).get('entities', []):
            p = e['properties']
            k = key(p['funded_organization_identifier']['permalink'], p.get('announced_on'),
                p.get('investment_type') or '', (p.get('money_raised') or {}).get('value_usd'),
                [i.get('permalink') or i.get('value') or '' for i in p.get('investor_identifiers', [])])
            index[k][p['identifier']['uuid']] = dict(round_uuid=p['identifier']['uuid'], round_permalink=p['identifier']['permalink'])
    with (repo/'results/candidates/funding_y_crunchbase_unified/funding_events.csv').open(encoding='utf-8', newline='') as f:
        old = list(csv.DictReader(f))
    output = {}
    for r in old:
        matches = index[key(r['cb_permalink'], r['announced_on'], r['investment_type'],
            r['money_raised_usd'], r['investors'].split('|') if r['investors'] else [])]
        if len(matches) != 1:
            raise ValueError('Legacy event has no unique cache identity: '+r['event_key'])
        output[r['event_key']] = next(iter(matches.values()))
    meta = repo/'data/metadata/y_recovery_20261107'
    (meta/'legacy_round_identifiers.json').write_text(json.dumps(output, indent=2)+'\n', encoding='utf-8')
    (meta/'legacy_round_cache_provenance.json').write_text(json.dumps(dict(
        source='Existing private local rounds cache; no network request', source_sha256=hashes,
        events_resolved=len(output), events_expected=len(old)), indent=2)+'\n', encoding='utf-8')
    return len(output)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', required=True)
    parser.add_argument('--repo', default='.')
    args = parser.parse_args()
    print('Legacy event UUIDs recovered:', recover(args.repo, args.cache))
