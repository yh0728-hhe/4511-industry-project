# Review: funding-1 (job-1, batch 1/4, 30 companies) — 2026-11-15

## Scope
Independent review of `runtime-night-two-windows-20261115/job-1` against its
`submitted_prompt.txt`, `docs/source_specific_timing_policy.md`, and the actual
tool trace in `job-1/stdout.jsonl`. Reviewed outputs are the three new files
under `data/metadata/night_20261115/funding_batch_1/`: `classification_ledger.json`,
`search_attempt_receipts.json`, `concise.md`.

## Verification performed
- Parsed `job-1/stdout.jsonl` and counted actual `WebSearch`/`WebFetch`
  `tool_use` blocks: **26 WebSearch, 1 WebFetch**.
- Confirmed every string in `search_attempt_receipts.json`'s `websearch_queries`
  list matches an actual `WebSearch` call in the trace (26/26), and the single
  `WebFetch` (NowHouse aggregator page, HTTP 429) matches the trace.
- Confirmed the Browser Buddy acquisition claim (Exa co-founder Will Bryk's X
  post) is a real snippet returned by the trace's `"Browser Buddy browserbuddy
  YC acquired acquisition date"` WebSearch call, not an invented citation.
- Confirmed all 6 "reused, not re-searched" companies (RM-lumina-2, RM-maihem,
  RM-tatara, RM-trellis, alai, andy-ai) have matching prior facts in
  `CURRENT_STATE.md` (cohort SPV domain group, Lumina 83-filer EDGAR ambiguity,
  Trellis T001/T002 index-date adjudication, Andy AI $53,000 SPV-only record).
  No fabricated reuse found.
- Confirmed no git operations were run by the worker (checked all `Bash`
  tool_use inputs in the trace for `git`; none found) and no writes occurred
  outside `data/metadata/night_20261115/funding_batch_1/` (checked all
  `Write`/`Edit` tool_use inputs).
- Confirmed `git status`/`git diff` show no changes to the frozen ledger
  (`data/metadata/y_july_sweep_20261114/systematic_company_ledger.csv`) or
  `CURRENT_STATE.md` — no current/frozen/verified Y labels were touched.
- Confirmed window-boundary arithmetic (non-SEC start 2024-04-05) was applied
  correctly across all 30 rows, including correct treatment of month-only
  dates that straddle the boundary (RM-tile: "2024-04" held, not resolved)
  versus month-only dates entirely before it (e.g. RM-sevnai "2024-01",
  basepilot "2024-01": correctly pre-window).
- Confirmed no SPV/revenue/cumulative-total record was promoted to a new round
  (Andy AI SPV correctly held as SPV_ONLY) and no acquisition was promoted as
  financing (Browser Buddy correctly held as ACQUISITION_NOT_FUNDING).
- Confirmed bare/coarse dates (RM-skygaze "2024-01-01") were used as reported
  per policy, not treated as a placeholder, and the pre-window conclusion
  follows regardless of date-shape.
- Confirmed no current Y labels in the official ledger were changed; this
  batch's ledger is a standalone proposal/holds file, consistent with the
  task's "leave current Y labels unchanged" instruction.

## Defect found and fixed
- `search_attempt_receipts.json` and `concise.md` self-reported **28** actual
  WebSearch calls; the tool trace shows **26**. This is a bounded,
  verifiable counting error (not a disputed judgment call) — fixed in both
  files to read 26, and the "remaining budget" figure in
  `search_attempt_receipts.json`'s `stop_reason` was corrected from 17 to 19
  searches remaining (45 − 26) to stay internally consistent. No other
  numeric or sourcing claims in either file were found to be inaccurate
  against the trace.

## Findings
- 30/30 assigned companies received a specific, differentiated classification
  (no repeat of the generic prior-query pattern); all rows are accounted for,
  no duplicates, no missing company_ids.
- The batch's substantive finding — that most of this cohort's only disclosed
  round is the standard YC W24 $500K SAFE dated Jan–early-Apr 2024, days to
  months before the 2024-04-05 window start — is well supported by the
  aggregator sources cited and is a legitimate, specific explanation for
  these UNKNOWN labels (not a generic non-finding).
- Two prior open identity tasks were resolved as a byproduct with adequate
  sourcing: Bilanc/Fileforge chronology (pre-window) and Breez/MathDash's
  GoogleVentures date (2024-04-03, pre-window).
- All new sourcing is aggregator-snippet based (Crunchbase/Tracxn/Pitchbook/
  dealroom/cbinsights/seedtable), not independently fetched original
  issuer/press bodies — the worker discloses this limitation accurately in
  both `concise.md` and `search_attempt_receipts.json`, and does not claim a
  verified primary-source read it didn't perform. This is an honest
  limitation, not a fabricated confirmation.
- No negative labels were assigned from missing data; all holds are framed as
  UNKNOWN/HOLD pending better sourcing, consistent with policy.
- No date backshift, no simulated search dressed up as real, no full-source
  completion claimed from snippets.

## Tests
- No automated test suite applies to this task (metadata/classification
  artifacts, not code). "Tests" performed were the verification checks above:
  re-parsing the real tool trace and cross-checking every quantitative claim
  and reused-fact claim in the three output files against it. All checks
  passed except the WebSearch count, which was corrected.

## Decision
Approved. The one defect found (inflated WebSearch count: 28 claimed vs 26
actual) was bounded, verifiable from the tool trace, and has been corrected
in place. No frozen/verified/current Y labels were altered. No git operations
were performed by this review beyond the two in-place text edits described
above.
