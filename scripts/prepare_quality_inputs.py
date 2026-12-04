"""Offline preparation of E04-E09 inputs that need no human answers.

  candidate   write a PENDING_FREEZE candidate manifest (hashes only)
  heldout     write the held-out request PLAN and a not-collected index (fetches nothing)
  evaluator   write the blank Evaluator labelling worksheet + separate construction key (local, ignored)

No network, no model calls, no reading of held-out material, no overwrite.
Usage: python -I scripts/prepare_quality_inputs.py <repo_root> <candidate|heldout|evaluator> [tag]
"""
import hashlib, json, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / 'src'))
from closed_loop import candidate_manifest, evaluator_pack, heldout_source_pack  # noqa: E402

CM = 'coordination/quality_20261130'
PKT = 'results/scratch/workflow_20261130/quality_development_reference_001'


def write_new(path, text):
    if path.exists():
        sys.exit(json.dumps(dict(status='REFUSED_OUTPUT_EXISTS', path=str(path.relative_to(root)))))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, 'utf8')
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    what = sys.argv[2]
    tag = sys.argv[3] if len(sys.argv) > 3 else '20261201'
    if what == 'candidate':
        cand, paths = candidate_manifest.build(root, CM + '/candidate', tag)
        print(json.dumps(dict(status=cand['candidate_status'], version=cand['candidate_version'], drift=cand['drift_from_protocol_start'],
                              git_dirty_in_src=cand['git_dirty_in_src'], paths=paths), indent=1))
    elif what == 'heldout':
        man = json.loads((root / CM / 'case_manifest.json').read_text('utf8'))
        pl = heldout_source_pack.plan(man)
        idx = dict(status='NOT_COLLECTED', cases=[dict(case_id=c['company_ref'], rows=[], reviewer_fields_blank=True,
                                                       independent_review_complete=False) for c in man['held_out']],
                   held_out_sources_inspected=False, new_source_http=0)
        d = root / CM / 'heldout_source_pack'
        h1 = write_new(d / ('HELDOUT_REQUEST_PLAN_%s.json' % tag), json.dumps(pl, indent=1, ensure_ascii=False))
        h2 = write_new(d / ('HELDOUT_PACK_INDEX_%s.json' % tag), json.dumps(idx, indent=1, ensure_ascii=False))
        print(json.dumps(dict(status='PLAN_WRITTEN_NOTHING_FETCHED', minimum_http_total=pl['minimum_http_total'], consumes_entire_cap=pl['consumes_entire_cap'], sha256=[h1, h2])))
    elif what == 'evaluator':
        refs = json.loads((root / PKT / 'reference_sources.json').read_text('utf8'))['sources']
        srcs, avail = {}, []
        for s in refs:
            raw = (root / PKT / s['local_context_file']).read_bytes().decode('utf8').replace('\r\n', '\n')
            if hashlib.sha256(raw.encode()).hexdigest() != s['context_sha256']:
                sys.exit(json.dumps(dict(status='REFUSED_SOURCE_HASH_MISMATCH', company_ref=s['company_ref'])))
            srcs[s['company_ref']] = raw
            avail.append(s['available_by'])
        items, key = evaluator_pack.build_pool(srcs, 'QUALITY-ACCEPTANCE-20261130-001:evaluator-pool-v1')
        ws = evaluator_pack.worksheet(items, '2024-04-04T23:59:59Z')
        h1 = write_new(root / PKT / ('EVALUATOR_LABELING_WORKSHEET_%s.md' % tag), ws)
        h2 = write_new(root / PKT / ('EVALUATOR_CONSTRUCTION_KEY_NOT_LABELS_%s.json' % tag), json.dumps(key, indent=1))
        rec = dict(status='EVALUATOR_POOL_BUILT_UNLABELLED', items=len(items), per_recipe_counts={}, labels_filled=0,
                   worksheet_sha256=h1, key_sha256=h2, source_company_refs=sorted(srcs), model_calls=0, new_http=0,
                   limitation='Development-case source text (already exposed); recipes are construction notes, not labels; only reviewer labels count.')
        for k in key:
            r = k['construction_recipe']
            rec['per_recipe_counts'][r] = rec['per_recipe_counts'].get(r, 0) + 1
        out = root / CM / ('evaluator_pack_receipt_%s.json' % tag)
        write_new(out, json.dumps(rec, indent=1))
        print(json.dumps(rec, indent=1))
    else:
        sys.exit('unknown command')


main()
