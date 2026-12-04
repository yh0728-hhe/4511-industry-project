"""Held-out historical source pack: request plan, offline intake validation, blank reviewer worksheet.

NO NETWORK. This module never fetches. It (a) computes the minimum request plan so the
budget owner can decide, and (b) validates captures that someone else obtained,
recording every outcome (captured, post-cutoff, wrong identity, rate-limited, unreadable,
missing) — nothing is silently dropped, and rate-limited sources are not retried here.
All reviewer judgement fields stay blank. Held-out text is for reference building only
and must never be used to tune prompts or code.
"""
import hashlib, json, re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

CUTOFF = datetime(2024, 4, 4, 23, 59, 59, tzinfo=timezone.utc)
OUTCOMES = ('CAPTURED', 'RATE_LIMITED', 'UNREADABLE', 'MISSING')
REVIEW_BLANK = dict(independently_reviewed=False, answerable_questions=None, publisher_claim_vs_independent=None)


def _host(url):
    h = (urlparse(url).hostname or '').lower()
    return h[4:] if h.startswith('www.') else h


def plan(manifest):
    """Minimum request plan per held-out case. Counts are a floor: each source needs one index lookup
    and one replay fetch under the existing archive rules; no retries are ever planned."""
    cases, total = [], 0
    for c in manifest['held_out']:
        slug = c['yc_url'].rstrip('/').rsplit('/', 1)[-1]
        reqs = [dict(source_kind='YC_PROFILE', original_url=c['yc_url'], steps=['archive index lookup', 'replay fetch']),
                dict(source_kind='OFFICIAL_SITE', original_url='https://' + c['domain'] + '/', steps=['archive index lookup', 'replay fetch'])]
        n = sum(len(r['steps']) for r in reqs)
        total += n
        cases.append(dict(company_ref=c['company_ref'], yc_slug=slug, planned_sources=reqs, minimum_http=n))
    return dict(status='PLAN_ONLY_NOTHING_FETCHED', cases=cases, minimum_http_total=total, protocol_http_cap=8,
                consumes_entire_cap=total >= 8,
                note='Executing the full plan would use the whole shared source-HTTP cap, leaving none for evaluation-time retrieval. '
                     'Budget owner must decide; rate-limited sources must not be retried.')


def validate_entry(case, entry, pack_dir):
    """Return a recorded outcome row for one capture; never raises for data problems."""
    row = dict(case_id=case['company_ref'], source_kind=entry.get('source_kind'), url=entry.get('url'),
               captured_at=entry.get('captured_at'), declared_outcome=entry.get('outcome'), local_file=entry.get('local_file'),
               sha256=None, bytes=None, **REVIEW_BLANK)
    slug = case['yc_url'].rstrip('/').rsplit('/', 1)[-1]
    if entry.get('outcome') not in OUTCOMES:
        return dict(row, status='INVALID_OUTCOME')
    if entry['outcome'] != 'CAPTURED':
        return dict(row, status=entry['outcome'], retried=False)
    url = entry.get('url') or ''
    u = urlparse(url)
    ok_id = (_host(url) == _host('https://' + case['domain']) and u.scheme == 'https') or (
        _host(url) == 'ycombinator.com' and u.path.rstrip('/') == '/companies/' + slug)
    if not ok_id:
        return dict(row, status='IDENTITY_MISMATCH_REJECTED')
    try:
        t = datetime.fromisoformat(str(entry['captured_at']).replace('Z', '+00:00'))
        if t.tzinfo is None:
            raise ValueError
    except (ValueError, KeyError):
        return dict(row, status='TIMESTAMP_INVALID_OR_NAIVE')
    if t > CUTOFF:
        return dict(row, status='POST_CUTOFF_REJECTED')
    try:
        p = (Path(pack_dir) / entry['local_file']).resolve()
        if Path(pack_dir).resolve() not in p.parents:
            return dict(row, status='FILE_OUTSIDE_PACK')
        raw = p.read_bytes()
    except (OSError, KeyError, TypeError):
        return dict(row, status='FILE_MISSING')
    if not raw.strip():
        return dict(row, status='UNREADABLE_EMPTY')
    return dict(row, status='ACCEPTED_FOR_REVIEW', sha256=hashlib.sha256(raw).hexdigest(), bytes=len(raw))


def intake(manifest, case_id, entries, pack_dir):
    case = next((c for c in manifest['held_out'] if c['company_ref'] == case_id), None)
    if case is None:
        raise ValueError('CASE_NOT_HELD_OUT')
    rows = [validate_entry(case, e, pack_dir) for e in entries]
    seen = {}
    for r in rows:
        if r['sha256']:
            if r['sha256'] in seen:
                r['status'] = 'DUPLICATE_CONTENT_OF_' + seen[r['sha256']]
            else:
                seen[r['sha256']] = r['local_file']
    return dict(case_id=case_id, rows=rows, accepted=sum(r['status'] == 'ACCEPTED_FOR_REVIEW' for r in rows),
                reported_not_dropped=len(rows), reviewer_fields_blank=True, independent_review_complete=False)


def _chunks(text, limit=350):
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


def worksheet(manifest, indexes, pack_dir, questions):
    """Blank reviewer worksheet: accepted source text with chunk IDs + empty question tables. No model text."""
    L = ['# 保留案例来源与空白参考答案表（复核者填写；未填写）', '',
         '只用下列来源（截止 2024-04-04T23:59:59Z）。不得用后续融资/关闭结果、模型输出或记忆。公司自述不是独立佐证。',
         '先判断每个固定问题 answerable（来源里没有 ≠ 问题答不了），不得因模型找不到而事后删除问题。', '']
    for ix in indexes:
        L += ['## ' + ix['case_id'], '', '| 来源 | 状态 | 时间 | URL |', '|---|---|---|---|']
        for r in ix['rows']:
            L.append('| %s | %s | %s | %s |' % (r['source_kind'], r['status'], r['captured_at'], r['url']))
        L.append('')
        for r in ix['rows']:
            if r['status'] != 'ACCEPTED_FOR_REVIEW':
                continue
            text = (Path(pack_dir) / r['local_file']).read_bytes().decode('utf8', 'replace').replace('\r\n', '\n')
            L += ['### 来源 %s sha256 %s' % (r['source_kind'], r['sha256'][:16]), '', '| 片段 | 偏移 | 原文 |', '|---|---|---|']
            for i, (o, p) in enumerate(_chunks(text), 1):
                L.append('| S%03d | %d | %s |' % (i, o, p.replace('|', '\\|')))
            L.append('')
        L += ['### 问题表（复核者填写）', '| 问题 | answerable | 参考答案 | 支持片段 | 归属 | 备注 |', '|---|---|---|---|---|---|']
        L += ['| Q%d %s | | | | | |' % (i, q) for i, q in enumerate(questions, 1)]
        L.append('')
    return '\n'.join(L)
