# Review: funding-2 (job-2, funding_batch_2) — 2026-11-15

## Scope reviewed
`data/metadata/night_20261115/funding_batch_2/` — 30 companies assigned in
`runtime-night-two-windows-20261115/job-2/assigned_companies.json`, against
prior gaps in `data/metadata/y_july_sweep_20261114/systematic_company_ledger.csv`.

## Checks performed

1. **Company coverage** — cross-checked `assigned_companies.json` (30 ids)
   against `classification_ledger.csv` (30 rows): exact 1:1 match, no missing
   or extra company ids.
2. **Tool-call counts vs claims** — `search_receipts.json` lists 15
   `web_search_calls` and 6 `web_fetch_calls`, matching the stated
   `actual_used` (15/6) and the summary's "15 WebSearch, 6 WebFetch" claim.
   Both are within the authorized 45/25 budget. The 7 companies claimed as
   "actually searched" (dgi-apparel, draftaid, engines, firebender,
   governgpt, fractal-labs, cocrafter) match the receipts' per-company query
   lists; the 23 "not searched" companies have no corresponding queries in
   the receipts.
3. **Reuse-vs-generic-search instruction** — confirmed the 23 unsearched
   rows were rows whose prior-pass `pending_gap` was `NO` or already
   settled (namesake/SPV/pre-window-unambiguous), consistent with the
   instruction not to repeat generic search absent a specific flagged gap.
4. **Spot-checked specific claims against existing repo evidence**:
   - `engines`/Parasale: prior ledger row (`systematic_company_ledger.csv`
     line 53) already recorded the Apr-2024 ambiguity with no day; this
     batch's Crunchbase re-check resolving to Apr 3, 2024 (pre-window, start
     is Apr 5) is consistent and correctly left as a non-promoting HOLD.
   - `focal`: the "wrong entity" reasoning (pulse2.com $5M round belongs to
     a different Focal, founders Connell/JerryBai/ClayStupi, vs. our
     focalml.com founders Robert Cunningham/Felix Wang) matches
     `docs/research_log/2026-11-14_july_funding_sweep.md` line 18 verbatim
     in substance — not a fabricated citation.
5. **Policy compliance** (`docs/source_specific_timing_policy.md`):
   window is Apr 5, 2024–Jul 4, 2026 (non-SEC) / Apr 5, 2024–Apr 4, 2026
   (SEC). Month-only "April 2024" dates (firebender, governgpt) straddle the
   window start and are correctly held as unresolved rather than assumed
   in- or out-of-window. No month-only date was wrongly treated as fully
   inside the window.
6. **No fabrication / no forbidden actions**:
   - No source is claimed as a confirmed original/primary announcement; the
     batch explicitly states no primary-issuer press release was found for
     any of the 7 re-searched companies and labels all aggregator pages as
     snippet-level, not full-body.
   - No negative ("NO") label was assigned from missing data; all
     unresolved rows are `HOLD_UNKNOWN`.
   - No date was shifted backward to manufacture a pre-window result;
     `engines`'s Apr 3, 2024 resolution came from re-reading an existing
     aggregator date, not from altering a date.
   - No simulation is described as a real experiment; all search/fetch
     actions are itemized with queries/URLs in `search_receipts.json`.
   - No full-source completion was claimed from a snippet — the opposite:
     the summary explicitly downgrades claims (e.g. governgpt's "Apr 3"
     synthesis explicitly rejected as unverifiable after direct fetch).
   - No `currentY`/frozen/verified/original labels were touched. Confirmed
     via `git status`: no tracked file (ledger, CURRENT_STATE, frozen Y
     files) was modified — only new files under
     `data/metadata/night_20261115/funding_batch_2/` were added.
   - No git operations, no paid/authenticated API calls, no raw HTML or
     full worker traces committed (receipts store only short result
     summaries per URL).
7. **Output format validity** — `classification_ledger.csv` parses as valid
   CSV (31 lines: header + 30 rows, 10 columns); `prior_ledger_extract.json`
   and `search_receipts.json` parse as valid JSON.
8. **Tests** — this is a research/evidence task with no `src/` code
   changes; no automated test suite applies. Verification here was done by
   direct cross-checks of counts and claims against the tool-trace file and
   existing repo documents (listed above), not by re-running the worker's
   self-reported assertions as given.

## Findings
- No defects found that require a fix. All counts, claims, and holds are
  internally consistent and traceable to the receipts file.
- Minor observation (non-blocking): `draftaid`'s `selected_source_date` is
  recorded as `2024-02-xx` (placeholder day) in the CSV for an admittedly
  unclosed/undated round; this is clearly flagged as unclosed in the same
  row's `reason` field and is not used to assert a date, so it is not a
  fabricated-precision issue, just worth noting for any downstream parser
  expecting strict ISO dates.

## Decision
Approved. No Y-label changes, no code changes, no policy violations, no
unverifiable claims. Recommended for commit: the four new files under
`data/metadata/night_20261115/funding_batch_2/`.
