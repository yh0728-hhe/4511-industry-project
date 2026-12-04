# Specialist research action loop implemented (night_20261115, gap #1)

## Scope

Followed `data/metadata/night_20261115/workflow_plan.json` task `T1_specialist_tool_loop`,
sourced from the read-only `docs/architecture/agents_v0/night_gap_audit_20261115.md`
(already-reviewed and approved per `docs/research_log/2026-11-15_workflow-gap-audit_review.md`).
That audit's gap #1 was the highest-value bounded gap: `ClosedLoopRuntime.research`
only ever issued one `provider.search(task)` per task; `RESEARCH_PROTOCOL` existed
as text but was never sent in any real LLM request payload (it only reached
`prompt_fingerprint()`'s hash). This session implemented the fix shape from the
audit/plan rather than rebuilding the audit or a new framework.

## What changed

- `src/closed_loop/specialist_loop.py` (new): `SpecialistResearchLoop` — one
  `ResearchRequest`, bounded model-decided inner loop over
  `SUBMIT_FACT | FOLLOW_LINK(path) | STOP(reason)`. First dispatch always issues
  the task's base `provider.search(task)` (so existing provider behavior for the
  root/ranked-link lookup is preserved); each subsequent `FOLLOW_LINK` reissues
  `provider.search` with that `source_path`, gated to only paths present in
  `provider.link_hints()` for the task's subject and not already tried this task
  (prevents the model from inventing or repeating a lead). Every dispatch is
  metered under the run's shared `call_budget.reserve('search')` (or the
  provider's own metering, mirroring the existing pattern in `runtime.research`);
  every model decision is metered the same way `ModelLead` meters its calls.
  Matches `ModelLead`'s explicit-backend contract: `ValueError` if `backend is None`,
  bounded `max_iterations` (1-8).
- `src/closed_loop/runtime.py`: `ClosedLoopRuntime.__init__` gained an optional
  `specialist=None` parameter, validated against the shared budget the same way
  `lead`/`committee`/`provider` already are. `research()` now branches: if
  `self.specialist` is set, each task runs through
  `specialist.run(task, provider, gateway, trace, request.as_of, fact_revision=...)`
  instead of the single cached `provider.search` call. When `specialist` is
  `None` (the default, and every existing caller/fixture/test), the branch is
  byte-for-byte the old single-shot/cache-backed code path — confirmed by running
  the full existing suite unmodified (see Tests below) plus a new explicit
  regression test asserting no `SPECIALIST_LOOP_STEP` trace events appear when
  `specialist` is omitted.
- `docs/architecture/agents_v0/research.md`, `README.md` status table,
  `src/closed_loop/README.md`, `src/closed_loop/agent_prompts.py` (module
  docstring and `__main__` self-report): updated from "autonomous specialist-model
  backend NOT WIRED" to "WIRED-OPTIONAL, default off, no existing caller injects
  it" — an accurate status, not an overclaim that this is now a default/live
  behavior change.
- `data/metadata/night_20261115/workflow_plan.json`: `T1_specialist_tool_loop`
  status updated from `NOT_STARTED` to done, pointing at this log and the new
  files. `T2`/`T3` left `NOT_STARTED` (not attempted this session; `T3` also still
  requires separate authorization for any new network target per the plan's own
  note).

## Why "optional, default off" and not wired into `fixtures.py`/`model_lead.py`'s callers

The plan's own acceptance criteria require "`existing tests/test_closed_loop_runtime.py`
and `tests/test_agent_role_prompts.py` pass unmodified" and "no implicit default
backend." Making the loop opt-in via an explicit constructor argument satisfies
both without touching any existing fixture, test, or the Abel pilot's sealed
artifacts. Wiring a live specialist backend into a real run was not requested and
is a separate authorization (no new paid model run this session; no API spend).

## Simulation/test labeling

All new tests use clearly-named simulation-only fixtures: `LinkHintProvider`
(docstring: "Simulated/fixture provider for a synthetic company only; not a real
source") and `ScriptedSpecialistBackend` (docstring: "Simulation-only fake model:
labeled fixture, not a real/API-backed decision"), following the existing
`fixtures.py`/`native_fixture.py` convention (`SYNTHETIC_*` text markers,
`synthetic.example` domain). No test implies live model accuracy or a real-company
result. No real network call, model call, or API spend was made.

## Tests run

- `PYTHONPATH=src python -m unittest discover -s tests -p test_specialist_loop.py -v`
  — 10 new tests, all pass. Covers: second action follows first action's
  `link_hints()` output and both dispatches are metered under the same budget;
  `STOP` halts without a second dispatch; `FOLLOW_LINK` to a path not present in
  `link_hints()` is rejected (`NO_NEW_CONCRETE_LEAD`) rather than silently
  executed; repeating an already-tried path is rejected (no infinite loop);
  an invalid/unknown model action raises `BudgetStopped('INVALID_SPECIALIST_ACTION')`
  rather than being executed; explicit-backend-required and bounded-iteration-count
  `ValueError`s mirror `ModelLead`'s existing pattern; termination on the
  provider's own `max_search_calls` cap via `BudgetStopped`, same mechanism as
  the audit-cited `tests/test_closed_loop_runtime.py:168
  test_deadline_or_stop_prevents_dispatch`; `research()`'s contract is unchanged
  (no `SPECIALIST_LOOP_STEP` trace events) when `specialist` is omitted; and a
  full-runtime wiring test showing `ClosedLoopRuntime(..., specialist=...)`
  produces two `SPECIALIST_LOOP_STEP` trace events and admits both the root and
  followed-link facts into one `RESEARCH` trace row.
- `PYTHONPATH=src python -m unittest discover -s tests -v` — full suite,
  **114 tests, 113 pass, 1 skip** (pre-existing OS symlink-creation skip on
  Windows, unrelated to this change). No regressions in
  `test_closed_loop_runtime.py` (38/1-skip, unchanged), `test_model_lead.py`,
  `test_native_committee.py`, `test_openai_backend.py`, `test_review_r005.py`,
  `test_agent_role_prompts.py`.
- `PYTHONPATH=src python experiments/closed_loop_offline/run_fixtures.py` —
  unchanged expected output
  (`invest`/`pass_case`/`no_new_evidence`/`budget_exhausted` decisions all match
  the README's documented fixture trace).

No funding/Y files, `vendor/` prompt bodies, or licenses were touched. No git
operations performed by this session (reviewer/controller handles commit).
No paid API call, no live network call, no outreach.

## Pending gaps (not attempted this session)

- **Gap #2** (`T2_thesis_synthesis_stage`, `finish()` is still fully
  deterministic / `thesis.md`'s richer synthesis is still SPEC_ONLY) — untouched.
- **Gap #3** (`T3_second_provider`, research remains single-source:
  `ArchivedWebsiteProvider` is still the only wired `Provider`) — untouched,
  and per the plan explicitly requires separate authorization before picking a
  live network target.
- `SpecialistResearchLoop` is not wired into any default runtime construction
  path (`fixtures.py`, `model_lead.py` callers, or a live entrypoint); doing so
  for a real company would be a new, separately-authorized decision, not a
  byproduct of this gap fix.
- The loop's own caching behavior is intentionally simpler than the existing
  single-shot path's `self.cache` (it does not persist across runs); this was
  not required by the plan's acceptance criteria and was left out rather than
  guessed at.
