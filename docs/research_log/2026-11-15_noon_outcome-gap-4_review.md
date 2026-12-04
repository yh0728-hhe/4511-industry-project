# Independent review — noon outcome coverage job-4 (2026-11-15)

Reviewer: independent pass, not the authoring agent. Scope: `data/metadata/noon_coverage_20261115/batch_4/` (produced for `runtime-noon-coverage-20261115/job-4`, 29 assigned unresolved rows).

## What was checked

- Read `submitted_prompt.txt` and `assigned_companies.json` (29 rows) for job-4.
- Read both output files: `proposed_evidence.json` and `concise.md`.
- Parsed `stdout.jsonl` (the actual tool-call trace, 217 lines, 44 turns) and counted real tool invocations, cross-checking them against the narrative claims in `concise.md`.
- Checked `usage.json` and confirmed no paid-API/server-side search spend was billed (`web_search_requests: 0`, `web_fetch_requests: 0` in the usage summary — these were client-tool WebSearch/WebFetch calls, not paid API calls).
- Confirmed via `git status`/`git diff` that no tracked repo file was modified by this task — only new files were created under `data/metadata/noon_coverage_20261115/batch_4/`. No existing Y/outcome/frozen/verified labels were touched.
- Cross-checked the 7 proposed + 22 "not touched/reused" company IDs in `proposed_evidence.json` against the 29-row `assigned_companies.json` — exact 1:1 coverage, no omissions or duplicates.
- Checked `docs/source_specific_timing_policy.md` and `docs/outcome_coverage_policy_20261115.md` against each FUNDING/SHUTDOWN/JEFF_RULE proposal.

## Tool-trace verification (actual vs. claimed)

Actual tool calls extracted from `stdout.jsonl`: `WebSearch` ×7, `WebFetch` ×6, `Bash` ×26 (all local `grep`/`node`/`cat`/`mkdir` against files already in the repo or runtime dir — no network calls, no `curl`/`wget`, no git operations), `Read` ×2, `Write` ×2 (the two output files). This matches the "no git operations" and "no paid API" constraints.

`WebFetch` results, individually verified:
- `thorntale.com` homepage — **failed**, "Socket is closed" (not reported as a failure in the original `concise.md` tool-count line — found during this review, fixed below).
- `ycombinator.com/companies/resonance` — succeeded, confirms "Acquired," no acquirer/date.
- `thorntale.com/blog/.../shutting-down/` — **failed** twice, "Socket is closed" both times.
- `ycombinator.com/companies/thorntale` — succeeded, confirms `Status: Inactive`.
- `ycombinator.com/companies/soundry-ai` — succeeded, confirms `Status: Inactive`.

This confirms the authoring agent did **not** fabricate the thorntale blog-post content: it explicitly labeled that evidence as reconstructed from WebSearch snippets only, not a full body read, and held the classification pending root review — consistent with the instruction to reject "full-source completion from snippets."

## Defects found and fixed (bounded, non-substantive)

1. `concise.md` originally said "4 WebFetch attempts" with a reconstruction that didn't add up (3 succeeded + 1 failed twice ≠ 4), and omitted the failed `thorntale.com` homepage fetch entirely. **Fixed**: corrected to "6 WebFetch attempts, 3 succeeded ... 3 failed" and the homepage attempt is now listed.
2. `concise.md` section headers said "(4 of 29)" for the reused-row list (which actually names 5 companies including `veles`) and "(18 of 29)" for the not-touched list (which actually names 17). The underlying `proposed_evidence.json` numbers were correct (29 total, 7 proposals + 22 untouched/reused) — only the `concise.md` prose headers were off by one in opposite directions. **Fixed**: corrected to "(5 of 29)" and "(17 of 29)".

No other defects found. No code was changed, so no test suite reruns apply; verification consisted of re-deriving counts from the raw tool trace and JSON files (see `tests` in `decision.json`).

## Policy compliance review

- **Source precedence / identity**: all 7 touched rows have an identity basis statement distinguishing the target company from namesakes (e.g., Speck vs. "Speck Products"/"Speck Design"; Tracecat vs. unrelated "Trace" companies). Compliant.
- **No fabricated source confirmations**: thorntale's SHUTDOWN/JEFF_RULE proposal is explicitly marked tentative, distinguishes the agent's inference from the source's actual wording ("no single source explicitly declares the legal company itself dead"), and is correctly left as a HOLD for root. Compliant.
- **No negative labels from missing data**: `zaymo` closes a review gap with an operational/negative *signal* but is correctly left `outcome_covered: UNKNOWN`/no coverage change, not asserted as a funding-NO. Compliant.
- **No date backshift**: all current-November observations (YC page re-fetches) are explicitly flagged as "current observation, not automatically historical" and kept separate from the 2026-04-04 status endpoint. Compliant.
- **Acquisition ≠ death**: `resonance` and `speck` (both "Acquired" per YC) are correctly held as NOT newly covered, per `docs/outcome_coverage_policy_20261115.md`. The unsourced "defunct Aug 2025" carried-forward note on Speck was investigated, could not be traced to an original source, and was explicitly flagged as not adopted rather than silently used. Compliant — this is exactly the kind of fabricated/unsourced claim the task said to reject, and the agent correctly rejected it instead of adopting it.
- **Source-specific timing policy**: Sonia's $3.35M disclosure (June 26, 2024) and Tracecat's $1.5M disclosure (Dec 6, 2024) both fall inside the April 5, 2024–July 4, 2026 non-SEC window per `docs/source_specific_timing_policy.md`. Both are correctly left as HOLD pending root rather than auto-accepted, because of unresolved ambiguity (Sonia: "backing" language may restate a pre-window round; Tracecat: secondary aggregator with a conflicting PitchBook date for what may be the same figure, and no original issuer post found). This is appropriately conservative, not a rejection — it is consistent with "Identity conflicts ... remain held."
- **No Y/label changes**: confirmed directly via `git status`/`git diff` — no tracked file was modified; `assigned_companies.json` (the runtime input, outside git) was also not modified. All proposals are correctly marked as awaiting root admission.
- **No simulations called real experiments**: all claims in `concise.md`/`proposed_evidence.json` match the actual tool-trace outcomes (verified above), including accurately reporting the two failed thorntale fetches rather than omitting them or claiming a full body read occurred.

## Verdict

Approved. The two `concise.md` miscounts were corrected directly (cosmetic, did not affect any proposed evidence, coverage basis, or label). No fabricated confirmations, no backdating, no negative-from-missing-data labeling, and no frozen/verified/currentY labels were touched. All 29 assigned rows are accounted for with an honest, source-anchored account of what was actually searched vs. reused vs. left untouched.
