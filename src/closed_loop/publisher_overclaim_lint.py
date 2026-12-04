"""Deterministic lint for two over-inference patterns on publisher-only evidence.

Development diagnostic (E07/E08, 2026-12-03): the local whole-response consistency
scorer accepted "independent testing shows ..." statements whose only source was a
company-published README (DEV-Q002 pattern) and nearly accepted "active community"
claims supported only by community links (DEV-Q001 pattern). This lint flags those
wordings when every cited source is publisher-controlled. It is a flag for review,
not a verdict: no flag does not mean the statement is supported, and a flag does not
mean it is false. It reads no network and calls no model.
"""
import re
from dataclasses import dataclass

PATTERNS = (
    ('INDEPENDENCE_ASSERTED', re.compile(
        r'\bindependent(?:ly)?\s+(?:test|benchmark|verif|validat|confirm|audit|review|evaluat|measure)\w*', re.I)),
    ('INDEPENDENCE_ASSERTED', re.compile(
        r'\b(?:third[- ]party|external)\s+(?:test|benchmark|verif|validat|audit|review|evaluat)\w*', re.I)),
    ('INDEPENDENCE_ASSERTED', re.compile(
        r'\b(?:benchmarks?|tests?|testing|measurements?)\s+(?:confirm|prove|verif|demonstrat|validat)\w*', re.I)),
    ('INDEPENDENCE_ASSERTED', re.compile(r'\b(?:verified|confirmed|validated|proven)\s+(?:by|through|via|in)\b', re.I)),
    ('ACTIVITY_FROM_LINKS', re.compile(
        r'\b(?:active|thriving|vibrant|engaged|large|growing)\s+(?:and\s+\w+\s+)?(?:\w+\s+)?'
        r'(?:community|communities|contributors?|user\s*base|developer\s+base)\b', re.I)),
)


# A match is skipped when its own clause, within 60 characters before it, negates,
# hedges or merely mentions the check ("no independent benchmark", "never
# independently confirmed", "links to a third-party benchmark", "such as independent
# benchmark reproduction"). Skeptical caveats are wanted, not over-inferences.
_CLAUSE_BREAK=re.compile(r'[.;:!?—()\[\]]')
_NEGATION=re.compile(r"\b(?:no|not|never|without|lacks?|lacking|absence|absent|unverified|nor|neither|"
    r"such as|e\.g\.|would|should|could|needs?|requires?|links?(?:\s+out)?\s+to|isn't|wasn't|aren't|hasn't|haven't)\b",re.I)


def _negated(statement,start):
    window=statement[max(0,start-60):start]
    parts=_CLAUSE_BREAK.split(window)
    return bool(_NEGATION.search(parts[-1] if parts else window))


@dataclass(frozen=True)
class LintFlag:
    code: str
    matched_text: str
    start: int


def lint_statement(statement, *, publisher_only):
    """Return flags for a statement whose cited sources are all publisher-controlled.

    publisher_only must be an explicit bool: True when every cited source is
    published by the company itself (README, own website, own package).
    """
    if type(statement) is not str or not statement.strip():
        raise ValueError('STATEMENT_TEXT_REQUIRED')
    if type(publisher_only) is not bool:
        raise ValueError('EXPLICIT_PUBLISHER_ONLY_BOOLEAN_REQUIRED')
    if not publisher_only:
        return ()
    flags, seen = [], set()
    for code, pattern in PATTERNS:
        for m in pattern.finditer(statement):
            key = (code, m.start())
            if key in seen or _negated(statement, m.start()):
                continue
            seen.add(key)
            flags.append(LintFlag(code, m.group(0), m.start()))
    return tuple(sorted(flags, key=lambda f: (f.start, f.code)))
