# T2_thesis_synthesis_stage implementation (2026-11-15)

## Scope

Implements the previously `NOT_STARTED` task from
`data/metadata/night_20261115/workflow_plan.json`: the audited gap that
`runtime.py:finish()` is fully deterministic and never produces the richer
pro/con/contradiction/next-checks synthesis described in
`docs/architecture/agents_v0/thesis.md`'s "PROPOSED ONLY" block
(`docs/architecture/agents_v0/night_gap_audit_20261115.md` gap #2).

No funding/Y files or `src/funding/` touched. No `vendor/` prompt bodies or
licenses edited. No git operations performed by this worker. No paid API
calls; all new tests use scripted/offline fixture backends over the existing
synthetic `SYNTHETIC_COMPANY` fixture, never the real target universe and
never the sealed Abel pilot (`results/candidates/closed_loop_offline/
approved_api_pilot_closeout.json` / `live_one_company_result.json`), which is
unchanged and not re-run.

## What was built

- `src/closed_loop/agent_prompts.py`: added `THESIS_SYNTHESIS_INSTRUCTION`,
  the `thesis.md` "PROPOSED ONLY" text reused **verbatim**, and included it in
  `prompt_fingerprint()`'s hash payload (so cache keys invalidate on edit,
  matching the existing pattern for other project prompts).
- `src/closed_loop/thesis_synthesis.py` (new): `ThesisSynthesis` (a dataclass
  with no numeric score/probability field — `summary`, `pro_case`, `con_case`,
  `cited_fact_ids`, `uncertainty_notes`, `decision_changing_questions`,
  `next_checks`, all strings/lists of strings) and `ThesisSynthesizer`
  (`backend`, `budget` explicit injection, no implicit default, matching
  `ModelLead`/`SpecialistResearchLoop`'s existing pattern). `synthesize()`:
  - Raises `ValueError` immediately if the committee decision is
    `MORE_DILIGENCE` — thesis synthesis is never invoked for an admittedly
    incomplete picture.
  - Builds the model's evidence view from **only** the committee's own
    `cited_fact_ids`, resolved against `context.store.facts` (never the full
    store, never raw model memory) — this is what actually enforces "receives
    only `context.result.cited_fact_ids` ... plus the committee's rationale".
  - Routes the call through the existing `NativeBinding`/`StructuredModel`
    seam, so the shared `HISTORICAL_GUARD`, future-QA-date cutoff guard
    (`BudgetStopped('FUTURE_QA_DATE')`), and `call_budget` metering/deadline
    enforcement are reused unchanged, not reimplemented.
  - After the call, rejects (`BudgetStopped('THESIS_CITED_UNAVAILABLE_FACT')`)
    if the model's own `cited_fact_ids` are not a subset of
    `context.store.facts` — mirrors `runtime.py:evaluate`'s existing citation
    check at (pre-edit) line 148.
- `src/closed_loop/runtime.py`: `ClosedLoopRuntime.__init__` gained an optional
  `thesis=None` parameter, checked by the existing shared-budget invariant
  loop alongside `specialist`. `finish()` calls
  `self.thesis.synthesize(...)` only when `thesis is not None` **and** the
  final decision is not `MORE_DILIGENCE` (checked again inside `finish()`,
  not only inside the synthesizer, since the `else` branch can in principle
  still carry a `MORE_DILIGENCE` committee result with no essential gaps).
  Output is attached as an **additive** `'thesis'` dict key (`None` when
  skipped); `decision`/`essential_gaps`/`rationale` are untouched. A
  `THESIS_SYNTHESIZED` trace event is appended only when synthesis actually
  ran.
- `src/closed_loop/fixtures.py`: `run_case()` gained optional `budget=` and
  `thesis_factory=` parameters (a `budget -> thesis component` callable) so
  tests can reuse the existing fixture harness instead of hand-rolling a new
  runtime wiring path. Purely additive; all existing call sites keep working
  because both parameters default to `None`.
- `tests/test_thesis_synthesis.py` (new, 14 tests): schema test (no numeric
  field), explicit-backend-required test, gating tests (never invoked for
  `MORE_DILIGENCE`; input view limited to committee-cited facts only; output
  citations must stay inside the store; a future-dated fact is blocked by the
  shared cutoff guard; an exhausted model budget stops the call with no
  retry), runtime-wiring regression tests (finish() identical with no backend
  injected; thesis skipped for `MORE_DILIGENCE` even with a backend injected;
  thesis attached and citation-scoped on a substantive decision), and an
  end-to-end offline regression scenario (below).

## Offline end-to-end regression scenario (new, distinct from the live Abel pilot)

`EndToEndRegressionScenarioTests` in `tests/test_thesis_synthesis.py`, reusing
`fixtures.run_case`/`FixtureLead`/`FixtureCommittee`/`FixtureProvider`
unchanged:

1. `test_missing_retention_then_targeted_research_recomputes_decision_and_synthesizes`:
   first committee pass only has the market fact admitted (missing retention)
   -> `MORE_DILIGENCE` with `essential_gaps=('retention',)` -> `review()`
   triggers a second, gap-targeted research pass -> the retention fact
   becomes admissible -> the committee is regenerated with strictly more
   cited facts -> final decision recomputes to `INVEST` -> the (now
   non-`MORE_DILIGENCE`) thesis stage runs and its `cited_fact_ids` exactly
   match the final `admitted_fact_ids`.
2. `test_exhausted_research_budget_stays_more_diligence_without_thesis`: a
   `max_search_calls=1` cap stops research before the gap is resolved ->
   `MORE_DILIGENCE` -> the thesis backend's scripted response is asserted
   never consumed (`calls[0].scripted` still holds the unconsumed item).
3. `test_already_expired_deadline_stops_before_any_synthesis_attempt`: a
   deadline already in the past -> `STOP_OR_DEADLINE` before any dispatch ->
   `MORE_DILIGENCE`, thesis backend never called.

These three cases make the required properties directly visible in test
output: source cutoff guards (`FUTURE_QA_DATE`, separately in
`SynthesizerGatingTests`), bounded/no-retry stopping (budget and deadline
cases above and in `SynthesizerGatingTests.test_budget_stop_is_visible_before_any_call`),
and the missing-evidence -> targeted follow-up -> recomputed-decision loop
that the user's regression requirement describes.

## Verification actually run

- `PYTHONPATH=src python -m unittest discover -s tests -p test_thesis_synthesis.py -v` — 14 passed.
- `PYTHONPATH=src python -m unittest discover -s tests -v` (full `tests/` suite, unmodified
  pre-existing files included) — 128 passed, 1 skipped (pre-existing OS
  symlink limitation, unrelated to this change; was also skipped before).
- `PYTHONPATH=src python -W ignore::ResourceWarning -m unittest discover -s src/funding/tests -q`
  — 204 passed, 2 skipped (pre-existing optional-cache skips; unchanged count,
  confirming no funding regression from this change).

## Versioned result artifact

`results/candidates/thesis_synthesis_20261115/offline_regression_demo.json`
(+ `manifest.json`): a captured run of the INVEST-with-thesis and
MORE_DILIGENCE-without-thesis scenarios from `fixtures.run_case`, generated by
this session and committed as evidence, not regenerated claims. Reproduce
with the command in `manifest.json`.

## Limitations / explicitly not done

- `thesis_factory`/`thesis=` is not wired into any default caller
  (`graph_driver.py`, `meeting_demo.py`, `live_one_company.py`); like
  `specialist=`, it stays an explicit opt-in component. No existing default
  pipeline behavior changed.
- The synthesis model, like the rest of this prototype, only ever sees
  fixture/scripted backends in tests; no live LLM call was made and no new
  API spend occurred.
- `T3_second_provider` (broader research provider) remains `NOT_STARTED` and
  out of scope for this task, per the existing audit's explicit flag that it
  needs separate authorization for any live network target.
- This does not change or re-validate the real, sealed Abel pilot result; that
  artifact is unmodified.
