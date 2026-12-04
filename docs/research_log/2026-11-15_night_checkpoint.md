# Night checkpoint reconciliation (2026-11-15, two-window run)

## Note on this document's provenance (corrected during independent review)

This document was originally written with a mistaken self-identification
claim: it asserted it was an "ad-hoc Claude Code session" distinct from, and
running in parallel with, a separately observed `job-8` (`final-reconciliation`)
worker. That claim was **false and has been corrected by the independent
reviewer**. The session that wrote this file *is* `job-8`'s own worker
process: its process check (`tasklist //FI "PID eq 30900"`) found `claude.exe`
PID 30900 — which was this session's own host process, not a second,
independent instance. The three unrelated `python.exe` PIDs it also observed
belong to the controller/scheduler, not to a duplicate reconciliation worker.
There is only one `final-reconciliation` run (`job-8`); this file, the
`final_manifest.json` below, and the `CURRENT_STATE.md` block it added are
`job-8`'s own output, not a competing or merely-provisional one. The "Next
Exact Task" and "known failure limits" language below that told root to
"check whether job-8 completed and reconcile its output against this
document" was based on the same mistaken premise and should be disregarded —
there is no second job-8 output to reconcile against.

## Actual committed work this run (verified against `git log` and re-run tests)

Branch `auto/2026-11-15-two-window`, commits since the prior checkpoint
(`0b52029`), in chronological order:

| Commit | Job | What it is |
|---|---|---|
| `76581fb` | workflow-gap-audit | Read-only gap audit of `docs/architecture/agents_v0` vs actual `src/closed_loop` code. New: `docs/architecture/agents_v0/night_gap_audit_20261115.md`, `data/metadata/night_20261115/workflow_plan.json`. No code, no Y. |
| `d700b18` | funding-1 | 30-company proposal/hold batch. New: `data/metadata/night_20261115/funding_batch_1/*`. No Y-label change. |
| `42b8aa9` | specialist-loop-implementation | New opt-in `SpecialistResearchLoop` (`src/closed_loop/specialist_loop.py`), wired as an optional `specialist=None` kwarg on `ClosedLoopRuntime`; default behavior unchanged. |
| `447828b` | funding-2 | 30-company proposal/hold batch (7 actually re-searched, 23 reused prior conclusive findings). New: `data/metadata/night_20261115/funding_batch_2/*`. No Y-label change. |
| `bf374aa` | thesis-and-evaluation (recovered) | New `src/closed_loop/thesis_synthesis.py` (`ThesisSynthesizer`, gated to non-`MORE_DILIGENCE` decisions, citation-scoped, no numeric score field), 14 new tests, offline fixture regression artifacts under `results/candidates/thesis_synthesis_20261115/`. Originally produced ~02:00 local but excluded by the publication-path allowlist on the first run; preserved here after the allowlist fix. |
| `3a618ce` | runner fix | Controller publication-allowlist bug fixed; `docs/research_log/2026-11-15_runner_recovery.md` added describing the interrupted first window. |
| `f90f93e` | funding-3 | 30-company batch (second quota window). New: `data/metadata/night_20261115/funding_batch_3/*`. No Y-label change. |
| `6aa218c` | funding-4 | 29-company source-specific follow-up (second quota window). New: `data/metadata/night_20261115/funding_batch_4/*`. No Y-label change. |

This checkpoint document and the accompanying manifest **are** the output of
the ninth and final job, **final-reconciliation (`job-8`)**, the second
quota window's last queued item (see provenance note above).

## Tests actually re-run and confirmed in this session

- `PYTHONPATH=src python -m unittest discover -s tests -v` → **128 passed, 1
  skipped** (pre-existing Windows symlink limitation). Matches the
  thesis-and-evaluation review's independently-reproduced count exactly.
- `PYTHONPATH=src python -m unittest discover -s src/funding/tests -v` →
  **204 passed, 2 skipped**. Matches prior review claims exactly; confirms no
  funding-code regression from tonight's `src/closed_loop` work.
- `git diff --stat data/metadata/y_july_sweep_20261114/systematic_company_ledger.csv`
  → empty. The 133-row frozen ledger (last modified in commit `9acf0b4`,
  2026-11-14) is untouched by any job this run.

## Implemented vs SPEC_ONLY (closed_loop)

- **Implemented and tested**: `SpecialistResearchLoop` (bounded
  follow-link/submit-fact/stop model loop, budget-metered, opt-in via
  `specialist=` kwarg, default-off — 10/10 new tests in
  `tests/test_specialist_loop.py`); `ThesisSynthesizer` (final investment
  thesis stage on top of `finish()`, gated to non-`MORE_DILIGENCE`
  decisions, input/output citation-scoped to the committee's own cited
  facts, no numeric score field — 14/14 new tests in
  `tests/test_thesis_synthesis.py`).
- **Still SPEC_ONLY / not wired into any default/live path**: neither new
  component is injected by `fixtures.py` or any live entrypoint; both
  require explicit construction. A third workflow gap (new network
  provider, "T3") remains `NOT_STARTED` per `workflow_plan.json`, correctly
  flagged as requiring separate authorization rather than started unbounded.

## Funding Y: accepted vs proposed

- **Current accepted baseline, unchanged this run**: Y = 121/240 (50.4%),
  119 UNKNOWN — per the Nov 14 `Y-FOUR-SOURCE-DECISIONS-20261114.md` /
  `Y-PROVIDER-DATE-CORRECTION-20261114.md` checkpoints. No commit in this run
  touches `data/metadata/y_july_sweep_20261114/systematic_company_ledger.csv`
  or any file carrying a `frozen`/`verified`/`original`/`currentY` label.
- **Proposed, pending independent root review** (none promoted to Y this
  run):
  - `funding_batch_1`: 30 UNKNOWN rows classified with specific reasons
    (mostly pre-window YC W24 SAFE dates); two prior identity gaps resolved
    as byproduct (Bilanc/Fileforge, Breez/MathDash).
  - `funding_batch_2`: 7 companies re-searched (dgi-apparel, draftaid,
    engines, firebender, governgpt, fractal-labs, cocrafter); no primary
    issuer source found for any; `engines`/Parasale resolved to Apr 3, 2024
    (pre-window, start is Apr 5).
  - `funding_batch_3`: in-window disclosure leads proposed for **relari**
    ($500K seed, 2024-05-03, Tracxn-sourced, directly fetched body) and
    **leaping** ($4.7M, 2025-08-20, Business Insider via startupintros.com,
    directly fetched body); **opencall** ($6M, 2024-10-21) re-confirmed
    in-window but a false "distinct from Feb 2024 round" claim was caught
    and corrected by the review — root should examine why opencall was
    retained as UNKNOWN despite this qualifying prior-pass finding.
    `lantern-2`'s founder-claimed $4.2M seed remains uncorroborated
    (currency/date unspecified, consistent with the user's standing note).
  - `funding_batch_4`: two `PROPOSAL_FOR_ROOT` items remain explicitly
    unverified — `sonia` (Yahoo/TechCrunch-mirror only, no canonical
    techcrunch.com URL located) and `tracecat` (secondary-aggregator date
    Dec 6, 2024 conflicts with a PitchBook snippet of Mar 27, 2024 for what
    may be the same $1.5M). Six pre-window HOLD items were downgraded from
    an overclaimed "confirmed by exact date" label to
    "snippet-consistent, not body-verified" during review.

No negative Y labels were assigned from missing data in any batch; no date
was backshifted to manufacture an exclusion; no snippet was presented as a
full-source body read (two bounded overclaim defects — opencall's false
round-comparison claim in batch-3, and the six overclaimed HOLD labels in
batch-4 — were each caught and fixed by the independent reviewer of that
batch, documented in the corresponding `*_review.md` file).

## Known failure limits

- Crunchbase API key auth failure (HTTP 401) from the 2026-11-13 checkpoint
  is unresolved and out of scope for any job this run; no authenticated
  Crunchbase calls were attempted.
- `musically.com` WebFetch returned HTTP 429 in funding-4 (not retried,
  within budget); `pitchbook.com/profiles/company/591474-88` returned HTTP
  403 in funding-3 (not retried).
- `sonia` and `tracecat` (funding-4) remain genuinely unresolved identity/
  date conflicts, not resolvable within this run's budget.
- No paid API calls, no authenticated Crunchbase calls, no git operations by
  any worker this run (confirmed by reading each job's raw tool trace per
  the individual review logs).

## Next Exact Task

Root should: (1) resolve the `relari`/`leaping`/`opencall` in-window
proposals from funding_batch_3 into an explicit Y decision (promote or
hold with a stated reason) — these are the most source-complete proposals
from tonight's run; (2) obtain an original issuer/press source for `sonia`
and `tracecat` before treating either as a disclosure positive; do not
re-run the generic 133-company search, and do not change any current Y
label without the explicit source/date/identity reasoning this run's
proposals provide.
