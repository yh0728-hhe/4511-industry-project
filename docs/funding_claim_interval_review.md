# Reviewing financing dates without fabricated precision

Status: offline review helper; NOT wired into production Y labels or approved
negative policies. src/funding/evidence_intervals.py supports continued source
review and keeps substantive finance facts separate from date attribution.

A qualifying primary closing statement need not identify an exact day. An
explicitly evidenced May2025 interval lies wholly inside this project's window;
an April2024 or April2026 month straddles a boundary and remains undetermined.
A supplied year2025 is inside; supplied year2026 is not wholly inside. A bare
provider string with precision NOT_SUPPLIED remains unbounded in this helper;
we do not silently infer day precision or decide that January1 is a placeholder.

Disclosed, executed, decided, conditionally awarded and cumulatively raised are
different statements. An investor's decision or competition win does not become
executed capital merely because the article has a date. A vehicle raising from
its ownLPs is not company capital. Current exact event outside the window never
means the whole company had no financing inside it. A past-tense execution claim
whose earliest transaction day lies after the latest publication day is flagged
for inconsistent timing rather than silently admitted.

Review outputs include reviewable occurrence, disclosure only, unresolved
execution/timing, outside-event and indirect-lead dispositions. These are NOT
positive/negative Y assignments. Source authenticity, company identity, factual
claim, financial instrument scope and duplicate-round review still require
reviewer evidence. No network calls or provider keys are used by this module.
Other capital types (government grants, revenue, service partnerships) remain
separate source records; this helper does not adopt their inclusion in main Y.

The current implemented transaction dimension uses issuer FormD first-sale dates;
that is a limitation of the present collected inputs, not a universal requirement
that only SEC can prove a transaction. A well-supported company/investor closing
statement or date interval may be reviewable without changing the outcome window.
No existing transaction count is expanded merely by adding this helper.

Checks cover exclusive start/inclusive end, leap/month/year expansion, boundary
straddling, unknown/one-sided intervals, malformed date/precision, source identity,
SPV/award/decision/aggregate false promotions and future-execution contradiction.
Run: python -m unittest discover -s src/funding/tests -p test_evidence_intervals.py -q
