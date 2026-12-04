# Survival evidence protocol for the W24 backtest

There is no universally authoritative public website that determines the economic
survival of every private startup. We use attributable evidence and explicit date
and identity checks, while keeping unknowns visible.

## External methodological anchor

Eurostat's business-demography framework treats economic enterprise death
separately from mergers, takeovers and restructuring, and allows time to detect
reactivation. Its activity measures concern actual business activity, not whether
a marketing page was updated. These are useful conceptual checks for our labels;
we do not possess its administrative microdata or claim our web audit implements
the official statistical estimator. Its two-year reactivation confirmation is
also not equivalent to Jeff's two-year lack-of-public-information heuristic.

Primary reference: <https://ec.europa.eu/eurostat/cache/metadata/EN/bd_sims.htm>
Supporting 2025 methodology:
<https://ec.europa.eu/eurostat/documents/3859598/21768794/KS-01-25-016-EN-N.pdf/3994d596-7b5a-984c-92d1-bcd94c7b9cd5?version=1.0>

## Evidence hierarchy and distinct outcomes

1. Company/founder shutdown notice, dated and linked to the cohort identity:
   directly supports the declared closure scope. If only a product is closing,
   record PRODUCT_SHUTDOWN, not legal-company dissolution or investment failure.
2. Acquirer/company acquisition announcement: record ACQUIRED separately from
   failure death; a deal price or return requires its own evidence.
3. Official register or court record with exact entity/registration number and
   founder/location corroboration: record its legal status/date separately.
   Registered Active is not proof of current sales; dissolution does not give
   the exact operational-cessation date. Name-only lookup is insufficient.
4. Dated primary product/changelog/customer/hiring/founder or maintained-code
   activity: establishes that particular activity, not indefinite survival.
5. YC/Crunchbase status and news are corroboration and leads. Same-data mirrors
   are not independent evidence. YC Inactive may coexist with acquisition.
6. Jeff's silence rules produce PROJECT_HEURISTIC_PRESUMED_DEAD, not confirmed
   shutdown. No archive capture, HTTP error, expired domain, or single old post
   alone establishes a one-/two-year inactivity interval.

## Time, scope and identity gates

Historical endpoint is April 4, 2026, with current November 7 observations kept
separate. Retrospective company statements can describe past events; mark them
as retrospective rather than archived. An archived-content claim requires a
readable replay and capture timestamp, not just CDX metadata. A launch's
created_at remains a creation timestamp, never automatically a public-release
date, last business activity or funding close date.

Before inferring death, inspect verified aliases, pivot, merger/acquisition and
domain reuse. Record all contradictory evidence and leave unresolved cases
UNKNOWN. Never use a company's current page to create pre-April-4-2024 X facts.

For a silence heuristic record sources actually searched, date coverage,
failures, last verified information, website identity and actual meaningful
content comparisons. One-year website and two-year information thresholds are
calendar-year rules. Report their denominators/coverage separately from explicit
closure and financing observations; do not seek 90% by turning failures into labels.


## Outcome ascertainment coverage (user clarification November15,2026)

A reviewed company shutdown or established PROJECT_HEURISTIC_PRESUMED_DEAD counts as an ascertained supplementary outcome even if financing is UNKNOWN. Use union with qualifying funding evidence,not sum,doublecounting,or rewriting funding asNO. Active status alone plusunknownfinancing doesnotcountascovered. Preserve source/endpoint/proxy distinctions. Reproduciblecurrentjoin:src/outcome_tracking/build_outcome_coverage.py; policy:docs/outcome_coverage_policy_20261115.md.
