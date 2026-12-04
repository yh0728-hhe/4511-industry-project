"""Generate a candidate-version manifest bound to the frozen protocol and case split.

Offline, passive. The result is ALWAYS status PENDING_FREEZE: this tool cannot freeze
a candidate, cannot observe model identifiers, and cannot know whether code was
changed because of held-out exposure (recorded as null = UNKNOWN). A pending
manifest therefore always blocks dispatch in quality_dispatch_gate.check_bindings.
It does not claim debugging is complete.
"""
import json, os, subprocess
from pathlib import Path

from .quality_dispatch_gate import canonical_sha, file_sha

CM = 'coordination/quality_20261130'
PROMPT_FILE = 'src/closed_loop/agent_prompts.py'


class CandidateError(Exception):
    pass


def _git(root, *args):
    try:
        r = subprocess.run(['git', '-C', str(root), *args], capture_output=True, text=True, timeout=20)
        return r.stdout.strip() if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def build(root, out_dir, tag):
    """Write bundle/config/manifest under out_dir (relative to root). Never overwrites; all-or-nothing."""
    root = Path(root)
    prot = json.loads((root / CM / 'protocol.json').read_text('utf8'))
    freeze = json.loads((root / CM / 'protocol_freeze.json').read_text('utf8'))
    manifest = json.loads((root / CM / 'case_manifest.json').read_text('utf8'))
    mfreeze = json.loads((root / CM / 'case_manifest_freeze.json').read_text('utf8'))
    pshaw, mshaw = canonical_sha(prot), canonical_sha(manifest)
    if pshaw != freeze['canonical_sha256'] or mshaw != mfreeze['sha256']:
        raise CandidateError('FROZEN_BINDING_MISMATCH')
    files, drift = {}, []
    for rel, frozen in sorted(prot['starting_code_sha256'].items()):
        p = root / rel
        if not p.exists():
            raise CandidateError('SOURCE_FILE_MISSING_' + rel)
        files[rel] = file_sha(p)
        if files[rel] != frozen:
            drift.append(rel)
    out = root / out_dir
    paths = dict(bundle=out / ('candidate_source_bundle_%s.json' % tag), config=out / ('candidate_config_%s.json' % tag),
                 manifest=out / ('candidate_manifest_%s.json' % tag))
    for p in paths.values():
        if p.exists():
            raise CandidateError('OUTPUT_EXISTS_NO_OVERWRITE_' + p.name)
    bundle = dict(kind='SOURCE_BUNDLE', files=files)
    config = dict(kind='CANDIDATE_CONFIG', protocol_id=prot['protocol_id'], historical_cutoff=prot['historical_cutoff'],
                  resources=prot['resources'], questions=prot['questions'],
                  held_out=[dict(company_ref=c['company_ref'], arm_order=c['arm_order']) for c in manifest['held_out']],
                  retries=False, fallback_models=False)
    out.mkdir(parents=True, exist_ok=True)
    texts = {k: json.dumps(v, sort_keys=True, indent=1, ensure_ascii=False) for k, v in (('bundle', bundle), ('config', config))}
    for k in texts:
        paths[k].write_text(texts[k], 'utf8')
    rel = lambda p: p.relative_to(root).as_posix()
    cand = dict(
        candidate_status='PENDING_FREEZE',
        candidate_version='PENDING-' + canonical_sha(bundle)[:12],
        protocol_sha256=pshaw, case_manifest_sha256=mshaw,
        files={'source': dict(path=rel(paths['bundle']), sha256=file_sha(paths['bundle'])),
               'prompt': dict(path=PROMPT_FILE, sha256=files[PROMPT_FILE]),
               'config': dict(path=rel(paths['config']), sha256=file_sha(paths['config']))},
        observed_model_ids=None,
        code_changed_after_holdout_exposure=None,
        drift_from_protocol_start=drift,
        git_head=_git(root, 'rev-parse', 'HEAD'),
        git_dirty_in_src=bool(_git(root, 'status', '--porcelain', '--', 'src')),
        unknowns=['observed_model_ids: not observed', 'code_changed_after_holdout_exposure: not attested',
                  'freeze: requires explicit human/Codex step with a new manifest'],
        not_claimed=['debugging complete', 'quality pass', 'permission to dispatch'])
    paths['manifest'].write_text(json.dumps(cand, sort_keys=True, indent=1, ensure_ascii=False), 'utf8')
    return cand, {k: rel(v) for k, v in paths.items()}
