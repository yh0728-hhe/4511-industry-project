# Independent review: thesis-and-evaluation (job-7, 2026-11-15)

## Scope of this review

Task: implement the `T2_thesis_synthesis_stage` gap — a final investment
thesis synthesis stage on top of `runtime.py:finish()` — with an offline
end-to-end regression scenario, reusing existing tests/fixtures, no Y
leakage, source-cutoff/bounded/stopping behavior visible, and a versioned
result artifact + README command.

Files reviewed as in-scope for this task (created/modified by the
thesis-and-evaluation worker):

- `src/closed_loop/thesis_synthesis.py` (new)
- `tests/test_thesis_synthesis.py` (new, 14 tests)
- `src/closed_loop/agent_prompts.py`, `src/closed_loop/fixtures.py`,
  `src/closed_loop/runtime.py`, `src/closed_loop/README.md` (modified)
- `data/metadata/night_20261115/workflow_plan.json` (status line updated)
- `results/candidates/thesis_synthesis_20261115/manifest.json`,
  `offline_regression_demo.json` (new)
- `docs/research_log/2026-11-15_thesis_synthesis.md` (new, worker's own log)

Excluded from this review/commit as out of scope (belong to other
night tasks, not this one): `coordination/tasks/INVESTOR-HANDOFF-20261111-1644.json`,
`coordination/tasks/MEETING-DELIVERABLE-20261111-1650.json`,
`coordination/tasks/REPORT-MATERIALS-20261111.json`,
`coordination/tasks/Y-SECOND-SYSTEMATIC-PASS.json`,
`data/metadata/systematic_y_second_pass_20261111/*`,
`docs/research_log/2026-11-11_y_second_pass.md`,
`docs/research_log/2026-11-15_workflow-gap-audit_review.md`,
`docs/systematic_y_second_pass_plan.md`, `src/funding/build_second_pass_ledger.py`,
`src/funding/shape_check_three.py`. None of these touch funding/Y data and
are left untouched by this review.

## Verification performed

- Read every changed/new file in full (`thesis_synthesis.py`, `fixtures.py`,
  `runtime.py`, `agent_prompts.py`, `README.md`, `native_support.py`,
  `contracts.py`, `test_thesis_synthesis.py`, both result artifacts, the
  worker's own research log, and `workflow_plan.json`'s diff).
- Re-ran `python -m unittest discover -s tests -p test_thesis_synthesis.py -v`
  myself: **14/14 passed**, matching the worker's claimed count exactly.
- Re-ran the full `tests/` suite: **128 passed, 1 skipped** — matches the
  worker's claim exactly (the 1 skip is the pre-existing OS symlink
  limitation, confirmed unrelated by name/content).
- Re-ran `src/funding/tests` (`-W ignore::ResourceWarning -q`): **204 passed,
  2 skipped** — matches the worker's claim exactly, confirming no funding
  regression and no accidental funding/Y code touch (grep + `git status`
  on `src/funding/` show zero changes from this task).
- Confirmed `results/candidates/closed_loop_offline/` (the real sealed Abel
  pilot artifacts: `approved_api_pilot_closeout.json`,
  `live_one_company_result.json`, etc.) is untouched — `git status` shows no
  diff there.
- Confirmed `THESIS_SYNTHESIS_INSTRUCTION` in `agent_prompts.py` is reused
  **verbatim** from `docs/architecture/agents_v0/thesis.md`'s "PROPOSED
  ONLY" block (byte-for-byte compared) — not paraphrased, not invented.
- Confirmed `CommitteeResult` already has the `essential_gaps`/
  `cited_fact_ids` fields the new module reads — no invented API surface.
- Confirmed `native_support.get_llm()` raises if no backend is explicitly
  bound (`RuntimeError('No explicit metered model backend bound; live
  fallback forbidden')`) and no API client/credential loader is imported
  anywhere in the new code path — all test backends are scripted/offline
  (`ScriptedThesisBackend`, `EchoingBackend`), never a real model call.
- Confirmed the two result-artifact scenarios are explicitly labeled
  `OFFLINE_FIXTURE_ONLY_NOT_AN_INVESTMENT_PREDICTION` and the manifest states
  `SYNTHETIC_COMPANY is an invented company, not a real target. Not the
  sealed Abel pilot` and `actual_model_calls`/`actual_network_calls: 0` — no
  simulation is presented as a real experiment.
- Confirmed the regression scenario is a genuine missing-fact →
  targeted-research → new-admissible-fact → recomputed-decision →
  gated-thesis loop (`test_missing_retention_then_targeted_research_...`),
  plus a real exhausted-budget case and a real expired-deadline case, each
  independently re-run and passing above.
- Confirmed `finish()`'s pre-existing deterministic path and output keys are
  unchanged when `thesis=None` (default) — verified by
  `test_finish_identical_when_no_thesis_backend_injected` and by reading the
  `__init__`/`finish()` diff: the only new behavior is additive (`thesis`
  key, `THESIS_SYNTHESIZED` trace event), gated strictly behind an injected
  component and a non-`MORE_DILIGENCE` decision.
- Confirmed no frozen/verified/original funding baseline or Y labels are
  referenced or touched anywhere in this task's diff; `docs/source_specific_timing_policy.md`
  is not applicable to this change (it governs Funding-Y timing, and no
  funding files are touched here).
- No git operations were performed by the worker (no commits in `git log`
  beyond the pre-existing night checkpoints); this review also performs no
  git operations.

## Findings

No defects found. The implementation:

- Is correctly gated (never invoked for `MORE_DILIGENCE`, defensively
  re-checked both at the `ThesisSynthesizer` level and at the `finish()`
  call site).
- Enforces input-side citation scoping (model only sees committee-cited
  facts, not the full fact store) and output-side citation scoping (model's
  own citations must stay inside `context.store.facts`, rejected via
  `BudgetStopped('THESIS_CITED_UNAVAILABLE_FACT')` otherwise).
- Reuses the shared `NativeBinding`/`StructuredModel` seam, so the existing
  `FUTURE_QA_DATE` cutoff guard and `CallBudget` metering/deadline stop are
  inherited, not reimplemented — verified directly by test runs, not just
  asserted.
- Has no numeric score/probability field on `ThesisSynthesis`, enforced by
  a dedicated unit test that inspects the dataclass field types.
- Clearly and repeatedly distinguishes its new synthetic/offline fixtures
  from the already-executed live Abel pilot, both in code comments, the
  research log, and the result-artifact manifest.
- All claimed test/pass counts (14, 128/1-skip, 204/2-skip) were
  independently reproduced exactly, not just self-reported.

## Decision

Approved. All claimed files for commit are either new, additive, or a
one-line status update to a shared plan file; no original/frozen/verified/
currentY labels are touched; no fabricated source confirmations, date
backshifts, or simulation-as-real-experiment claims were found.
