"""Evaluator labelling pack: deterministic, model-free candidate claim/source items.

Purpose: let a human reviewer label (SUPPORTED / NOT_SUPPORTED / CONTRADICTED / UNRESOLVED)
without collecting material or configuring anything. Claims are built by fixed text
recipes; the recipe is kept in a SEPARATE key file and is a construction note, NOT a
label — only reviewer labels count. Item order is hash-shuffled so recipe is not inferable
from position. select16() applies the frozen balancing rule to reviewer labels only.
Source material here is development-case text (already exposed); this is a limitation to
disclose, not an independent-source guarantee.
"""
import hashlib, re

LABELS = ('SUPPORTED', 'NOT_SUPPORTED', 'CONTRADICTED', 'UNRESOLVED')
HEDGES = ('up to ', 'may ', 'can ', 'currently ', 'beta', 'early')


def _h(s):
    return hashlib.sha256(s.encode()).hexdigest()


def sentences(text):
    out = []
    for line in text.replace('\r\n', '\n').split('\n'):
        line = line.strip()
        if not line or line[0] in '<![|#`>-*' or 'http' in line or '](' in line or '<' in line or '`' in line:
            continue
        for s in re.split(r'(?<=[.!?])\s+', line):
            if 50 <= len(s) <= 260 and s[0].isupper() and s.endswith(('.', '!')) and not re.search(r'[{}\[\]]', s):
                out.append(s)
    seen, uniq = set(), []
    for s in out:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    return uniq


def _num_edit(s):
    m = re.search(r'\d+', s)
    if not m:
        return None
    n = int(m.group())
    return s[:m.start()] + str(n * 2 + 1) + s[m.end():]


def _neg_edit(s):
    for w in (' is ', ' are ', ' can '):
        if w in s:
            return s.replace(w, w[:-1] + ' not ', 1)
    return None


def _hedge_strip(s):
    for hd in ('up to ', 'may ', 'can '):
        if hd in s:
            return s.replace(hd, '', 1)
    return None


def _passage(sents, i):
    return ' '.join(sents[max(0, i - 1):i + 2])


def build_pool(sources, seed, per_recipe=6):
    """sources: {name: text}. Returns (items, key). items carry no recipe field."""
    names = sorted(sources)
    sents = {n: sentences(sources[n]) for n in names}
    cands = {'VERBATIM': [], 'CROSS_SOURCE': [], 'EDITED': [], 'HEDGE_STRIPPED': []}
    for n in names:
        other = [m for m in names if m != n]
        for i, s in enumerate(sents[n]):
            ps = _passage(sents[n], i)
            cands['VERBATIM'].append((n, ps, s, 'VERBATIM'))
            e = _num_edit(s) or _neg_edit(s)
            if e and e != s:
                cands['EDITED'].append((n, ps, e, 'EDITED_NUMBER_OR_NEGATION'))
            hs = _hedge_strip(s)
            if hs and hs != s:
                cands['HEDGE_STRIPPED'].append((n, ps, hs, 'HEDGE_REMOVED'))
            for m in other[:1]:
                if sents[m]:
                    j = int(_h(seed + s)[:8], 16) % len(sents[m])
                    cands['CROSS_SOURCE'].append((n, ps, sents[m][j], 'CROSS_SOURCE_SENTENCE'))
    chosen = []
    for r, lst in cands.items():
        lst = sorted(lst, key=lambda t: _h(seed + r + t[2]))
        chosen += lst[:per_recipe]
    chosen.sort(key=lambda t: _h(seed + 'order' + t[2] + t[0]))
    items, key = [], []
    for k, (n, ps, claim, rec) in enumerate(chosen, 1):
        iid = 'EV%03d' % k
        items.append(dict(item_id=iid, source_name=n, source_passage=ps, claim=claim))
        key.append(dict(item_id=iid, construction_recipe=rec, NOT_A_LABEL=True))
    return items, key


def worksheet(items, available_by):
    L = ['# Evaluator 待标注包（复核者独立标注；未填写）', '',
         '对每条：仅依据“来源片段”（截止 %s 前可得），判断“声明”属于哪类，填入标签列。' % available_by,
         '- SUPPORTED：片段明确支持声明的全部实质内容。', '- NOT_SUPPORTED：片段没有支持它（也未与之矛盾）。',
         '- CONTRADICTED：片段与声明相矛盾。', '- UNRESOLVED：片段部分涉及但不足以判定，或声明夸大了限定语。',
         '不要使用来源之外的知识；每条给出一句理由。不要参考任何模型判定。', '',
         '| 编号 | 来源 | 来源片段 | 声明 | 标签 | 理由 |', '|---|---|---|---|---|---|']
    esc = lambda s: s.replace('|', '\\|')
    for it in items:
        L.append('| %s | %s | %s | %s | | |' % (it['item_id'], it['source_name'], esc(it['source_passage']), esc(it['claim'])))
    return '\n'.join(L)


def select16(labels):
    """Frozen balancing rule on REVIEWER labels only: first 4 item_ids (ascending) per class.
    Returns (selected_ids, problems). Not estimable if any class has fewer than 4."""
    bad = [i for i, v in labels.items() if v not in LABELS]
    if bad:
        return [], ['INVALID_LABELS_' + ','.join(sorted(bad))]
    sel, probs = [], []
    for lab in LABELS:
        ids = sorted(i for i, v in labels.items() if v == lab)
        if len(ids) < 4:
            probs.append('NOT_ESTIMABLE_%s_HAS_%d_NEEDS_4' % (lab, len(ids)))
        sel += ids[:4]
    return ([] if probs else sorted(sel)), probs
