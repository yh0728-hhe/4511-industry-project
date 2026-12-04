# Review: funding-3 (job-3, batch 3 of 4, 2026-11-15)

## Scope
Reviewed task output for `data/metadata/night_20261115/funding_batch_3/` (classification_ledger.json, search_receipts.json, summary.md), produced against `assigned_companies.json` (30 companies) per `submitted_prompt.txt` in job-3.

## Verification method
Cross-checked the task's self-reported claims against the actual tool-call trace (`job-3/stdout.jsonl`), not against the task's own summary.

- **Call counts**: claimed 10 WebSearch / 6 WebFetch (5 success + 1 failure). Trace confirms exactly 10 `WebSearch` tool_use calls and 6 `WebFetch` tool_use calls, matching the queries/URLs listed in `search_receipts.json` verbatim.
- **403 failure**: claimed WebFetch failure on `pitchbook.com/profiles/company/591474-88`. Trace confirms an actual HTTP 403 tool result for that exact URL.
- **Window policy**: dates and window boundaries (non-SEC: 2024-04-05 to 2026-07-04; bare Jan1/Apr1 dates used as reported, not treated as placeholders) match `docs/source_specific_timing_policy.md`.
- **Y labels**: all 30 ledger rows carry `current_y_label_changed: false`; no root ledger or frozen/verified file was touched. Confirmed via git status — only the three new files under `funding_batch_3/` were created; no other repo files were modified by this task.
- **Spot-checked individual claims against raw tool results**:
  - leaping ($4.7M, Nexus Venture Partners, 2025-08-20, startupintros.com citing Business Insider) — matches fetched body exactly.
  - relari ($500K seed led by Y Combinator, 2024-05-03, plus an undisclosed second SID Venture Partners tranche) — matches fetched Tracxn body exactly.
  - meticulate (2024-04-03, Cervin Ventures + 6 others) and nCompass (2024-04-02, Y Combinator/Saturnin Pugnet) — match WebSearch results exactly.
  - marr-labs (vcbacked.co shows only a March 2024 Pre-Seed, no 2026 round; independent search shows PayNearMe acquisition on 2026-09-09, not a new funding round) — matches fetched/searched content exactly.
  - lantern-2 (no corroboration for a $4.2M seed; aggregator funding history doesn't include that figure) — matches search results.

## Defect found and fixed
The task's own `classification_ledger.json` and `summary.md` entries for **opencall** stated the re-fetched primary article "described [the $6M round] as distinct from the earlier Feb 2024 pre-seed/accelerator round." The actual fetched article body (verified directly in the trace) explicitly states: *"The content does not mention or compare this to any earlier pre-seed round, so there is no information suggesting whether this is a new round or a follow-up to previous funding."* The "distinct from Feb 2024" framing originated from the **prior pass's** ledger narrative (`systematic_company_ledger.csv`), not from this task's own primary-source re-fetch, and was misattributed as if newly source-confirmed — a fabricated/overstated source confirmation.

This is bounded and did not touch any Y label (the opencall row was already `current_y_label_changed: false`, and remains a proposal only). Fixed by editing the two task-output files to:
- Remove the false "confirmed distinct from Feb 2024 round" claim.
- State plainly that the article body contains no comparison to any earlier round, and that the "distinct from Feb 2024" characterization is the prior pass's own unconfirmed inference.
- Keep the independently-confirmed facts (amount $6M, date 2024-10-21, no named investor) intact, since those are directly supported by the fetched body.

No other fabrication, backshifted dates, snippet-as-full-source overclaims, or negative labels manufactured from missing data were found in the remaining 29 rows. The "not searched this pass" rows (20 of 30) all had a prior-pass conclusive NO/prewindow/defunct/namesake/acquisition-exclusion finding and were correctly left untouched rather than re-run as generic searches, consistent with the task's instruction to avoid repeated token burn.

## Tests
No code was changed by this task (pure research/metadata output); no test suite applies. No code files in `src/funding/` were touched by this task's own work (the `src/funding/*.py` files visible in git status belong to a different, unrelated task and were left untouched).

## Decision
Approved, conditional on the opencall correction above (applied). Recommended follow-ups for root/controller review (unchanged from the task's own summary, reaffirmed independently):
1. kater-ai: three-way date conflict (2024-03-01 / 2024-04 / 2024-06-01) unresolved — if the 2024-06-01 AHN Ventures date is accurate and the same round, it would be in-window.
2. lantern-2: founder-claimed $4.2M seed has no corroborating date/source; identity ambiguity remains.
3. marr-labs: single-source "Early Stage VC" 2026-04-06 entry remains unverifiable and is contradicted by independently corroborated acquisition coverage.
4. opencall: primary-source-confirmed $6M/2024-10-21 in-window disclosure proposal; root should examine why it was retained as UNKNOWN despite a qualifying prior-pass finding, and should not rely on the now-corrected "distinct from Feb 2024 round" framing without independent verification.
5. relari and leaping: in-window disclosure proposals ($500K/2024-05-03 and $4.7M/2025-08-20 respectively), both now backed by directly-fetched source bodies rather than snippets.
