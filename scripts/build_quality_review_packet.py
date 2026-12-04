"""Build the E04 reviewer packet from restored local development files.

Offline only: no network, no model calls, no held-out material.

Produces TWO local (git-ignored) files so reviewers answer from sources first:
  1. SOURCES_AND_BLANK_REFERENCE_<tag>.md   source text + blank reference-answer table
  2. MODEL_ARGUMENT_ADJUDICATION_<tag>.md   model arguments to adjudicate AFTER step 1 is done

Safety rules (all enforced, covered by tests):
  * any hash/binding failure -> exit non-zero, no output file written
  * any review field already filled (including answerable=False) -> refuse
  * an existing output file is never overwritten
  * both outputs are written atomically or not at all

Usage: python -I scripts/build_quality_review_packet.py <repo_root> [tag]
"""
import hashlib, json, os, re, sys
from pathlib import Path

PROTOCOL_ID = 'QUALITY-ACCEPTANCE-20261130-001'
PKT = 'results/scratch/workflow_20261130/quality_development_reference_001'
CM = 'coordination/quality_20261130'
Q_EMPTY = dict(answerable=None, reference_answer=None, source_ids=[], exact_support_spans=[],
               attribution=None, review_status='NOT_REVIEWED')


def sha(b):
    return hashlib.sha256(b).hexdigest()


def chunks(text, limit=350):
    out, off = [], 0
    for line in text.split('\n'):
        parts = [line] if len(line) <= limit else re.split(r'(?<=[.!?])\s+', line)
        pos = off
        for p in parts:
            if p.strip():
                at = text.find(p, pos)
                out.append((at, p))
                pos = at + len(p)
        off += len(line) + 1
    return out


def filled_fields(refs):
    """Return every location where a reviewer field differs from the blank state."""
    bad = []
    top = dict(reviewer_id=None, reviewed_at=None, independent_review_complete=False)
    for k, v in top.items():
        if refs.get(k) != v:
            bad.append(k)
    for c in refs.get('cases', []):
        ref = c.get('company_ref')
        if c.get('identity_date_review', 'NOT_REVIEWED') != 'NOT_REVIEWED':
            bad.append(f'{ref}.identity_date_review')
        if c.get('disagreements'):
            bad.append(f'{ref}.disagreements')
        for s in c.get('source_records', []):
            if s.get('independently_reviewed') not in (False, None):
                bad.append(f"{ref}.source.independently_reviewed")
        for q in c.get('questions', []):
            for k, blank in Q_EMPTY.items():
                if q.get(k) != blank or (k == 'answerable' and q.get(k) is not None):
                    bad.append(f"{ref}.{q.get('question_id')}.{k}")
    return bad


def _atomic_pair(files):
    for p in files:
        if p.exists():
            raise FileExistsError(str(p))
    tmps = []
    try:
        for p, text in files.items():
            t = p.with_name(p.name + '.tmp')
            t.write_text(text, 'utf8')
            tmps.append((t, p))
        for t, p in tmps:
            if p.exists():
                raise FileExistsError(str(p))
        for t, p in tmps:
            os.replace(t, p)
    finally:
        for t, _ in tmps:
            if t.exists():
                t.unlink()


def build(root, tag='20261201'):
    """Return (problems, summary). Writes outputs only if problems is empty."""
    root = Path(root)
    pkt, cm = root / PKT, root / CM
    problems = []

    def need(path):
        if not path.exists():
            problems.append(('MISSING_FILE', str(path.relative_to(root))))
            return False
        return True

    for p in (pkt / 'local_restore_receipt_20261201.json', pkt / 'reference_questions.json',
              cm / 'protocol.json', cm / 'protocol_freeze.json', cm / 'development_defect_register.json'):
        need(p)
    if problems:
        return problems, {}
    out_a = pkt / f'SOURCES_AND_BLANK_REFERENCE_{tag}.md'
    out_b = pkt / f'MODEL_ARGUMENT_ADJUDICATION_{tag}.md'
    for o in (out_a, out_b):
        if o.exists():
            problems.append(('OUTPUT_EXISTS_NO_OVERWRITE', o.name))

    receipt = json.loads((pkt / 'local_restore_receipt_20261201.json').read_text('utf8'))
    for f in receipt['files']:
        fp = root / f['relative_path']
        if not fp.exists() or sha(fp.read_bytes()) != f['sha256']:
            problems.append(('RECEIPT_HASH_MISMATCH', f['relative_path']))
    prot = json.loads((cm / 'protocol.json').read_text('utf8'))
    ph = sha(json.dumps(prot, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode())
    if ph != json.loads((cm / 'protocol_freeze.json').read_text('utf8')).get('canonical_sha256'):
        problems.append(('PROTOCOL_HASH_MISMATCH', ph))
    refs = json.loads((pkt / 'reference_questions.json').read_text('utf8'))
    if refs.get('protocol_id') != PROTOCOL_ID:
        problems.append(('PROTOCOL_ID_MISMATCH', refs.get('protocol_id')))
    for loc in filled_fields(refs):
        problems.append(('REVIEWER_FIELD_ALREADY_FILLED', loc))
    reg = json.loads((cm / 'development_defect_register.json').read_text('utf8'))

    a = ['# 步骤1：来源与空白参考答案表（先独立完成，再看步骤2）', '',
         f'协议 {PROTOCOL_ID}，历史截止 2024-04-04T23:59:59Z。只用下列来源；不得用后续融资、关闭、模型输出或记忆。',
         '公司/发布者自述不是独立佐证。区分“来源里没有”和“问题答不了”。', '']
    summary = dict(protocol_sha256=ph, sources=[])
    for c in refs.get('cases', []):
        for s in c.get('source_records', []):
            fp = root / s['local_packet_file'].replace(chr(92), '/')
            if not fp.exists():
                problems.append(('SOURCE_FILE_MISSING', s['company_ref']))
                continue
            raw = fp.read_bytes()
            ctx = raw.decode('utf8').replace('\r\n', '\n')
            h = sha(ctx.encode())
            if h != s['context_sha256']:
                problems.append(('CONTEXT_HASH_MISMATCH_AFTER_LF_NORMALISATION', s['company_ref']))
            summary['sources'].append(dict(company_ref=s['company_ref'], context_sha256_lf=h, raw_file_sha256=sha(raw)))
            a += [f"## {c['original_name']} 来源 {s['source_id'][:24]}…", f"URL: {s['source_url']}",
                  f"可得时间: {s['available_by']}", f"性质: {s['interpretation']}", '',
                  '| 片段 | 字符偏移(LF归一后) | 原文 |', '|---|---|---|']
            for i, (o, p) in enumerate(chunks(ctx), 1):
                a.append(f"| S{i:03d} | {o} | {p.replace('|', chr(92) + '|')} |")
            a.append('')
        a += [f"### {c['original_name']} 问题表（复核者填写）",
              '| 问题 | answerable(Y/N/部分) | 参考答案 | 支持片段ID | 归属(公司自述/独立) | 备注 |', '|---|---|---|---|---|---|']
        a += [f"| {q['question_id']} {q['question']} | | | | | |" for q in c.get('questions', [])]
        a.append('')

    b = ['# 步骤2：模型论点裁决表（旧版本观察，非当前版本失败，非独立真值）', '',
         '须在步骤1参考答案完成并保存后再看。每条摘录同时绑定登记中的阶段与论点哈希。', '']
    traces = {}
    for i in reg.get('issues', []):
        tp = root / i['source_trace']
        if not tp.exists():
            problems.append(('TRACE_MISSING', i['id']))
            continue
        raw = tp.read_bytes()
        if sha(raw) != i['trace_sha256']:
            problems.append(('TRACE_HASH_MISMATCH', i['id']))
            continue
        events = traces.setdefault(i['source_trace'], json.loads(raw.decode('utf8')))
        staged = [e for e in events if e.get('stage') == i['stage']]
        b += [f"## {i['id']} [{i['company_ref']}] 阶段 {i['stage']}", f"观察: {i['observation']}",
              f"检查要求: {i['required_check']}", '']
        if not staged:
            problems.append(('STAGE_NOT_IN_TRACE', i['id'], i['stage']))
            continue
        by_hash = {sha(x['text'].encode()): x for e in staged for x in e.get('arguments', [])}
        for h in i['argument_text_hashes']:
            x = by_hash.get(h)
            if x is None:
                problems.append(('ARGUMENT_HASH_NOT_IN_REGISTERED_STAGE', i['id'], h[:12]))
                continue
            b += [f"- 论点 {x['tracking_id']} ({x['role']}) 阶段 {i['stage']} 哈希 {h[:12]}… 引用 {x['cited_fact_ids']}",
                  '  > ' + x['text'].replace('\n', ' ')]
        b += ['裁决（复核者填写）：', '']
    if problems:
        return problems, summary
    _atomic_pair({out_a: '\n'.join(a), out_b: '\n'.join(b)})
    summary['outputs'] = {o.name: sha(o.read_bytes()) for o in (out_a, out_b)}
    return [], summary


def main(argv):
    problems, summary = build(argv[1], argv[2] if len(argv) > 2 else '20261201')
    if problems:
        print(json.dumps(dict(status='REFUSED_NO_OUTPUT_WRITTEN', problems=problems), ensure_ascii=False, indent=1))
        return 1
    print(json.dumps(dict(status='PACKET_BUILT_UNFILLED', **summary), ensure_ascii=False, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
