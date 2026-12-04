# Review: noon outcome-gap-3 (runtime-noon-coverage-20261115, job-3)

## Scope checked

Task prompt: `runtime-noon-coverage-20261115/job-3/submitted_prompt.txt`. Task was
a bounded Y-outcome research pass over 29 assigned unresolved companies
(`runtime-noon-coverage-20261115/job-3/assigned_companies.json`), producing a proposed
evidence ledger (no existing Y/outcome labels to be changed) at:

- `data/metadata/noon_coverage_20261115/batch_3/proposed_evidence_ledger.json`
- `data/metadata/noon_coverage_20261115/batch_3/concise.md`

These are the only files created by this task (confirmed by `git status` — both paths
are new/untracked and dated 2026-11-15). All other untracked repo paths
(`coordination/tasks/*`, `data/metadata/systematic_y_second_pass_20261111/`,
`src/funding/*`, `docs/research_log/2026-11-11_y_second_pass.md`,
`docs/systematic_y_second_pass_plan.md`, `data/metadata/noon_coverage_20261115/batch_3`
is itself in scope but the sibling `docs/research_log/2026-11-15_workflow-gap-audit_review.md`
is a different, already-reviewed task) belong to other tasks and are excluded from
commit candidates here.

## Verification performed

- Confirmed `proposed_evidence_ledger.json` is valid JSON with exactly 29 entries, one
  per assigned `company_id`, and that `scope_note` correctly states no existing Y/outcome
  labels are changed.
- Replayed the actual tool trace (`runtime-noon-coverage-20261115/job-3/stdout.jsonl`)
  rather than trusting the worker's self-reported tool counts: actual calls were
  2 `WebSearch` + 6 `WebFetch` (cbinsights.com success, tracxn.com 429, b2bhint.com 403,
  web.archive.org tool-blocked, betsmart.co success, oddsview.com 402) — well inside the
  30/20 budget. `concise.md` originally undercounted this as "5 WebFetch"; corrected to 6
  (the budget was still respected either way, so this was a bookkeeping slip, not an
  attempt to understate research activity).
- Checked each of the two "freshly verified" claims against the raw tool-result text in
  the trace:
  - **junction-bioscience**: trace confirms a real `cbinsights.com/company/junction-bioscience`
    fetch returning the literal quote `"Stage: Convertible Note | Alive"`, correctly used
    to contradict an unsourced prior-pass "out of business 2024-03-02" claim rather than
    propagate it. Correctly left `UNKNOWN`.
  - **oddsview**: trace confirms a real `betsmart.co/tool-reviews/oddsview` fetch
    returning the quote "OddsView shut down in December 2025" with refund language, and
    a real `oddsview.com` fetch returning HTTP 402. Cross-checked the claimed prior-pass
    402 observation against `data/metadata/survival_no_funding_20261107/public_observations.json`:
    confirmed real (`http_status: 402`, `observed_utc: 2026-11-08T00:49:53Z`), but the
    worker's ledger said "2026-11-07" and "roughly 8 days apart" — off by one day from the
    actual 2026-11-08 timestamp. Fixed in the ledger (now cites the exact `observed_utc`).
    This is a non-material date-precision slip, not a fabrication; the shutdown is
    correctly proposed as SHUTDOWN with explicit "not first-party" and "dates disagree
    (Dec 2025 vs Mar 2026)" caveats already in place.
  - **glimmer**: WebSearch call confirmed in trace; correctly reports no shutdown/pivot
    statement found and correctly applies the Jeff-rule 1-year-silence math against the
    existing freshness record (2025-12-16 last change, 109 days before cutoff) to hold it
    `UNKNOWN` rather than presume death.
- Checked the 26 "reused, not re-researched" rows against the source ledgers they cite
  (`data/metadata/night_20261115/funding_batch_2`, `funding_batch_3`): spot-checked
  `firebender`, `governgpt`, `kater-ai`, `eris-biotech`, `miden` — all accurately restate
  the underlying prior-pass findings (month-boundary ambiguity, conflicting aggregator
  dates, namesake exclusion) without inventing new certainty.
- **Bounded defect found and fixed — opencall amount-attribution conflict omitted.** The
  worker's **opencall** entry proposed `ACCEPT_PROPOSED`/`FUNDING` on the basis that two
  prior passes (`y_july_sweep_20261114`, `night_20261115/funding_batch_3`) independently
  body-read the trysignalbase.com article ($6M, dated 2024-10-21, in-window) — that part
  is accurate (confirmed against `data/metadata/y_july_sweep_20261114/opencall-news_receipt.json`,
  a real 200-status fetch receipt). However, the same `y_july_sweep_20261114` pass also
  fetched `https://www.extruct.ai/hub/opencall-ai-funding` (confirmed in
  `batch_2_actual_audit.json`'s tool-invocation list) and recorded in
  `systematic_company_ledger.csv` row 88 that extruct.ai attributes the *same* $6M figure
  to an earlier **Feb 2024** round, not the Oct 2024 one — an explicit, already-documented
  source conflict on which round the $6M belongs to. Feb 2024 is **before** the non-SEC
  window start (2024-04-05) under `docs/source_specific_timing_policy.md`, so if
  extruct.ai's attribution is correct, this event would not qualify at all. The job-3
  ledger and `concise.md` omitted this conflict entirely and characterized the root's
  prior hold as a pure "root-admission gap, not a missing-evidence gap," which overstates
  evidence completeness and risks the root admitting FUNDING for an event that may
  actually be pre-window. This is exactly the kind of "full-source completion" overclaim
  the review brief asks to reject, even though no single statement here was invented —
  the omission of a known, on-file conflicting source made the proposal read as more
  settled than it is.
  - **Fix applied**: restored the conflict into the `opencall` ledger entry (`accept_or_hold`
    changed from `ACCEPT_PROPOSED` to `HOLD_AMOUNT_ATTRIBUTION_CONFLICT`,
    `proposed_covered_basis` changed from `FUNDING` to `UNKNOWN`,
    `verification_mode` annotated `..._CONFLICT_RESTORED_BY_REVIEW`) and updated
    `concise.md`'s summary/"Net proposals"/"Exact next task" sections to match. No fresh
    network calls were made for this fix; it reuses the already-recorded extruct.ai
    finding from `y_july_sweep_20261114`.
- No existing Y/outcome labels were touched by the original task or by this review (only
  the new `batch_3/*` proposal files were edited). No git operations performed. No paid
  API/credential use found in the trace.

## Findings

- One bounded defect found and fixed: the **opencall** proposal omitted a known,
  on-file amount/round attribution conflict (extruct.ai: Feb 2024 vs trysignalbase.com:
  Oct 2024) that is material to window qualification; corrected from
  `ACCEPT_PROPOSED`/FUNDING to `HOLD_AMOUNT_ATTRIBUTION_CONFLICT`/UNKNOWN pending root
  resolution of which round the $6M belongs to.
- One minor, non-material date-precision slip fixed: the oddsview prior-pass 402
  observation date was off by one day (worker said 2026-11-07, actual `observed_utc` is
  2026-11-08); corrected to the exact timestamp.
- One minor bookkeeping slip fixed: `concise.md` undercounted WebFetch calls as 5 instead
  of the actual 6 (the 6th was the tool-blocked web.archive.org attempt, which was already
  disclosed elsewhere in the same file under "Limits/failures"). Budget was respected
  either way.
- No fabricated source confirmations, no negative labels manufactured from missing data,
  no date backshift, no simulated-as-real experiments, and (aside from the fixed opencall
  case) no full-source completion claimed from snippets. The oddsview SHUTDOWN proposal
  correctly flags itself as third-party/non-first-party and notes the disagreeing
  secondary dates rather than hiding them.
- No Y/outcome labels were changed by the task or this review; proposals remain pending
  root admission as required.

## Tests run in this review

- `python -m unittest discover -s src/outcome_tracking -p "test_*.py" -v` — 29 passed,
  `OK`. (No code was changed by this task; run to confirm the outcome-coverage policy
  logic this ledger feeds into is still intact and unaffected.)

## Decision

Approved, with bounded defects fixed in place (see `review/decision.json`). The opencall
amount-attribution conflict is now correctly surfaced as unresolved rather than proposed
for admission; root review should resolve which round the $6M belongs to before any
FUNDING coverage decision on opencall.
