# Review: specialist-loop-implementation (night_20261115, job-6)

## Scope checked

Task prompt: `runtime-night-two-windows-20261115/job-6/submitted_prompt.txt`. Task
was to implement the highest-value bounded autonomous specialist action loop gap
(gap #1 from `docs/architecture/agents_v0/night_gap_audit_20261115.md`, already
reviewed in `docs/research_log/2026-11-15_workflow-gap-audit_review.md`), inside
`src/closed_loop`, reusing existing model/transport/research interfaces.

Files created/modified by this task (confirmed by git status and mtime cluster
2026-11-15 01:38-01:42, distinct from the 01:21-01:22 gap-audit files and from the
2026-11-11-dated funding/Y files):

- `src/closed_loop/specialist_loop.py` (new)
- `tests/test_specialist_loop.py` (new)
- `docs/research_log/2026-11-15_specialist_loop.md` (new)
- `src/closed_loop/runtime.py` (modified)
- `src/closed_loop/agent_prompts.py` (modified)
- `src/closed_loop/README.md` (modified)
- `docs/architecture/agents_v0/README.md` (modified)
- `docs/architecture/agents_v0/research.md` (modified)
- `data/metadata/night_20261115/workflow_plan.json` (modified: one status field)

Out of scope and excluded from commit candidates (pre-existing untracked files
from unrelated prior tasks, dated 2026-11-11 or earlier job numbers, not touched
by this task): `coordination/tasks/*`, `data/metadata/systematic_y_second_pass_20261111/`,
`src/funding/*`, `docs/research_log/2026-11-11_y_second_pass.md`,
`docs/systematic_y_second_pass_plan.md`, `docs/research_log/2026-11-15_workflow-gap-audit_review.md`
(a prior job-5 review, not produced by this task).

## Verification performed

- Read `specialist_loop.py` in full: `SpecialistResearchLoop` dispatches the
  task's base `provider.search(task)` unconditionally once, then runs a bounded
  loop (`max_iterations`, validated `1<=n<=8`) where a structured-output model
  call (`get_llm(...).with_structured_output(SpecialistAction)`) chooses
  `SUBMIT_FACT | FOLLOW_LINK(path) | STOP`. `FOLLOW_LINK` is only accepted if
  `path` is present in `provider.link_hints()` for the task's subject and not
  already tried this task; otherwise it is converted to a traced `STOP` with
  `NO_NEW_CONCRETE_LEAD` rather than silently executed or retried. Unknown/
  malformed actions raise `BudgetStopped('INVALID_SPECIALIST_ACTION')` rather
  than being executed. Both model and search dispatches are metered under the
  run's shared `call_budget`, matching `ModelLead`'s existing explicit-backend
  pattern (`ValueError` if `backend is None`).
- Read `runtime.py` diff: `ClosedLoopRuntime.__init__` gained an optional
  `specialist=None` kwarg, validated against the shared budget the same way as
  `lead`/`committee`/`provider`. `research()` branches on `self.specialist`;
  when it is `None` (every existing caller/fixture), the old single-shot/cached
  `provider.search` path is unchanged except for a cosmetic `cache_hit` variable
  extraction (confirmed behaviorally identical by diff reading and by the full
  pre-existing suite passing unmodified).
- Ran the new test file directly:
  `PYTHONPATH=src python -m unittest discover -s tests -p test_specialist_loop.py -v`
  -> **10 tests, all pass** (claim matches actual run). Tests cover: sequential
  follow-link dispatch and dual budget metering; STOP halting without a second
  dispatch; rejection of a `FOLLOW_LINK` path absent from `link_hints()`;
  rejection of repeating an already-tried path; rejection of an invalid/unknown
  model action; explicit-backend-required and bounded-iteration-count
  `ValueError`s; termination via the provider's own `max_search_calls` cap
  (`BudgetStopped`); unchanged `research()` contract when `specialist` is
  omitted (no `SPECIALIST_LOOP_STEP` trace events); and a full-runtime wiring
  test showing two step events plus both root+followed-link facts admitted into
  one `RESEARCH` trace row.
- Ran the full suite: `PYTHONPATH=src python -m unittest discover -s tests -v`
  -> **114 tests, 1 skip (pre-existing Windows symlink skip), all others pass**
  — matches the log's claimed count exactly, no regressions.
- Ran `PYTHONPATH=src python experiments/closed_loop_offline/run_fixtures.py`
  -> `invest`/`pass_case`/`no_new_evidence`/`budget_exhausted` fixture decisions
  unchanged (`INVEST`/`PASS`/`MORE_DILIGENCE`+`NO_NEW_EVIDENCE`/`MORE_DILIGENCE`+
  `CALL_CAP`), consistent with the "default off, no behavior change for existing
  callers" claim.
- All new test fixtures are clearly labeled simulation-only (`LinkHintProvider`
  docstring: "Simulated/fixture provider for a synthetic company only; not a
  real source"; `ScriptedSpecialistBackend` docstring: "Simulation-only fake
  model, not a real/API-backed decision"; `SYNTHETIC_*`/`synthetic.example`
  markers follow the existing `fixtures.py` convention). No test or log claims
  live model accuracy or a real-company result. No API spend, no network call,
  no git operation performed by the worker.
- Doc edits (`research.md`, `README.md` status table, `src/closed_loop/README.md`,
  `agent_prompts.py` docstring/`__main__` self-report) accurately describe the
  new component as "WIRED-OPTIONAL, default off, no existing caller injects it,"
  not an overclaim of a default/live behavior change. Cross-checked against the
  actual constructor signature (`specialist=None`) and the unchanged-contract
  test — accurate.
- `workflow_plan.json` edit is a single status-field update on `T1_specialist_tool_loop`
  pointing at the real new files/log; `T2`/`T3` correctly left `NOT_STARTED`.
- No Y-label, funding baseline, `frozen`/`verified`/`original`/`currentY` field,
  or `docs/source_specific_timing_policy.md`-governed data was touched by this
  task's diff — confirmed by `git diff` covering only `closed_loop`/architecture-doc/
  workflow-plan-status files.
- No fabricated source confirmations, no negative label from missing data, no
  date backshift, no simulation mislabeled as a real experiment, and no claim of
  full-source completion from a snippet — all absent from this diff; the task
  did not touch any sourced funding evidence at all.

## Findings

None blocking. Minor observations, not defects requiring a fix:

- The loop's own per-call cache is simpler than the existing single-shot path's
  `self.cache` (no cross-run persistence); the log explicitly flags this as an
  intentional, non-required omission rather than an unexamined gap.
- `SpecialistResearchLoop` is not wired into any default runtime construction
  path (`fixtures.py`, `model_lead.py` callers, a live entrypoint); correctly
  left as a separate, not-yet-authorized decision per the task's own scope
  limits (no new network target, no paid model run this session).
- Only one agent card (`research.md`) needed a status update for this gap; the
  task prompt's plural "agent cards" is satisfied since no other role's wiring
  status changed.

## Tests

- `PYTHONPATH=src python -m unittest discover -s tests -p test_specialist_loop.py -v`
  — 10/10 pass (re-run and confirmed by this review).
- `PYTHONPATH=src python -m unittest discover -s tests -v` — 114 tests, 113 pass,
  1 pre-existing skip (re-run and confirmed by this review; no regressions).
- `PYTHONPATH=src python experiments/closed_loop_offline/run_fixtures.py` —
  fixture decisions unchanged (re-run and confirmed by this review).

## Decision

Approved. All claimed test results were independently re-run and matched
exactly. The implementation is bounded, explicitly opt-in, budget-metered,
correctly rejects invalid/repeated/unavailable model actions, and does not
touch any Y-label, funding-source, or frozen-baseline data. Simulation-only
test fixtures are clearly labeled as such. Commit candidates are limited to the
files this task actually created/modified under `src/closed_loop`, `tests/`,
`docs/architecture/agents_v0`, and the single `workflow_plan.json` status field;
unrelated untracked files from other jobs are excluded.
