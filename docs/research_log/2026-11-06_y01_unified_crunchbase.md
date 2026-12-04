# Y-01: unified Crunchbase Funding Y candidate — 2026-11-06

Input commit: 6fb5b180af6282446abe41b77d2a0ef616074c77.
Scope: private repo only; offline; zero API/model calls; no credentials read.
Existing worktrees and their uncommitted changes were preserved. Work is on
branch data/y01-unified, isolated from the earlier reporting worktree.

## Result
240 unique locked cohort IDs; 92 FUNDED_IN_WINDOW; 121
RESOLVED_NO_IN_WINDOW_ROUND; 16 RESOLVED_NO_ROUNDS_RECORDED; 11 UNRESOLVED.
124 base events +2 recovery events =126 final events,0duplicates removed,
0superseded base events. Earlier handoff count124 omitted the recovery slice.
All126dates are valid and in (2024-04-04,2026-04-04]. Event ownership agrees
with the final selected Crunchbase permalink. No new source records collected.

229/240=95.4167% have an associated registry profile under inherited classes;
226/240=94.1667% have one without a subsequent ambiguous recovery flag.
Three existing empty profiles (aidy,conduit-ai,rove) were challenged by recovery
ambiguity. Their inherited classes remain visible but identity_review_required
is YES; all are outside the candidate evaluation set. The other three ambiguous
cases were already UNRESOLVED. No ambiguity was silently resolved.
92/240=38.3333% have a dated in-window positive.213/240=88.75% are in the
PROVISIONAL source-proxy evaluation set, not a verified-negative dataset.
121registry-absence cases are not proven no-funding; no negative label assigned.
The16empty-profile and11unresolved cases stay unknown, never binary0.
No frozen v2 produced; all tracked results/verified files match input-commit
Git content after LF normalization. Their actual checkout hashes are recorded.

## Outputs and reproducibility
python src/funding/build_unified_crunchbase_y.py
Produces results/candidates/funding_y_crunchbase_unified/{company_labels.csv,
funding_events.csv,manifest.json}. Manifest records input/output SHA256,
source commit, counts, cohort, window, dedup audit and frozen file hashes.
CSV and manifest repeated builds are byte-identical in this checkout.
python -m unittest discover -s src/funding/tests -p test_unified_crunchbase_y.py -v
11new regression tests pass: wrong identity, dates/boundaries, event count
mismatch, duplicates/conflicting ordinals, changed entity metadata, unknown
labels, missing amounts, unverified domain, cohort membership, reproducibility.
python -m unittest discover -s src/funding/tests -v
77tests run,75pass,2existing skips (local caches absent); existing tests emit
ResourceWarnings for unclosed handles, no test failures. The final metadata-only
ambiguity addition was rechecked with all11new tests. git diff --check passes.

## Constraints and failure handling
Initial sandboxed git fetch failed DNS/process-thread startup; approved network
execution fetched successfully. No data API retry or model call was made.
Raw provider responses are absent in this worktree; cannot independently audit
pagination, original failed batches or completeness of provider coverage.
Exported events have no UUID, date precision, or source URL. Fallback dedup uses
company ID,permalink,overall ordinal,date,type,amount,sorted investor set;
conflicting same-ordinal observations fail. Two genuine same-day rounds with
different overall ordinals are retained. Revised ordinals require raw UUIDs.
Recovery exports omit new entity metadata: old name/legal/status/total fields
are cleared when identity changes, not carried from a different organisation.
Known amount sums are partial unless amounts_complete=YES; missing stays blank.
No team repo change, raw cache redistribution, freeze, baseline or X task.

Next Exact Task: review Historical X personnel role eligibility and date
boundaries; this task did not execute that work.
