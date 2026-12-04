# Agent v0.1 night gap audit (2026-11-15)

Read-only audit of `docs/architecture/agents_v0/README.md`, `src/closed_loop/README.md`,
the runtime/lead/committee/prompt source, and the recovered prior artifacts. No new
model/API run performed. No funding/Y files touched.

## Recovered prior artifacts (not rerun, not treated as new)

- Humane prior summary: `data/metadata/runtime_r002_20261108/prior_humane_summary.json`
  (recovered checksum/result, kept separate from the original conversation's cost/time
  claims).
- Abel pilot (real model-backed smoke test, sealed, no further paid calls):
  `results/candidates/closed_loop_offline/approved_api_pilot_closeout.json` and
  `results/candidates/closed_loop_offline/live_one_company_result.json`. Decision
  `MORE_DILIGENCE`, stop reason `NO_NEW_EVIDENCE`, 13 metered model calls / 4 archive
  HTTP requests, estimated spend $0.0047 against a $0.20 cap. One limited-source
  smoke test; not an accuracy result.
- DIALECTIC provenance: `data/metadata/runtime_r002_20261108/dialectic_node_provenance.json`.
- Vendor committee prompts/decision logic reused unmodified under
  `src/closed_loop/vendor/` (`dialectic_committee_nodes.py`, `dialectic_decision.py`),
  fingerprinted by `agent_prompts.prompt_fingerprint()`.

## Implemented vs SPEC_ONLY, by role (README table cross-check)

| Role | README status | Confirmed from code |
|---|---|---|
| Lead | WIRED: model call | `model_lead.py:ModelLead.select_with_context` calls a real structured-output LLM invocation (`LeadPlanOutput`) through `native_support.get_llm`, metered via `call_budget`. Bounded to `max_specialists` (1-8), role regex validated, question length validated. |
| Research specialist | PARTIAL | `runtime.py:102-133 ClosedLoopRuntime.research` only dispatches `provider.search(task)` **once per planned task** and routes results through `guards.TemporalGateway.admit`. The only real provider, `archive_transport.py:ArchivedWebsiteProvider`, is a bounded CDX/Memento HTTP lookup (`max_requests=8`), not a model-driven, multi-step "search -> read -> decide next lead" loop. `agent_prompts.RESEARCH_PROTOCOL` text exists but is **never passed to any LLM call** — no code path invokes a model with that string. |
| Pro/Contra | WIRED | Reused vendor DIALECTIC generation stage via `native_committee.py`, invoked from `runtime.py:evaluate`. |
| Critics/refinement | WIRED | Same adapter, critique + refinement stages present in trace (`NATIVE_COMMITTEE_STAGE` events in the Abel run: generation, critique, score_and_select, refinement). |
| Evaluator | WIRED | Vendor mean-score comparison (`vendor/dialectic_decision.py`) plus deterministic override in `runtime.py:evaluate` (unsupported substantive decision / essential-gap override). |
| Evidence reviewer | WIRED | Native committee `evidence_review` stage receives the actual debate/critic trace (per README "新增" note), not just raw facts. |
| Final aggregation / thesis | PARTIAL | `runtime.py:169-181 finish()` is **fully deterministic**: it echoes the committee's decision/rationale verbatim or substitutes `MORE_DILIGENCE` with a fixed rationale string when gaps/stop conditions apply. There is no LLM call that performs the `thesis.md` "PROPOSED ONLY" synthesis (supported pro/con summary, contradictions, specific next checks). The prompt text in `thesis.md` has no corresponding code reference — confirmed `SPEC_ONLY`. |
| Temporal/identity gateway | DETERMINISTIC | `guards.py:TemporalGateway.admit` — not a model agent, confirmed by design. |

## The three highest-value gaps (with concrete acceptance criteria)

### 1. No autonomous specialist research loop (model-guided tool use)

**Gap.** `ClosedLoopRuntime.research` treats each `ResearchRequest` as exactly one
`provider.search()` call (`runtime.py:111-121`). There is no specialist-level decision
point where a model reads returned text, decides it is insufficient, and issues a
*new* concrete lead (e.g. a different path/timestamp on the same domain, or a link
surfaced by `ArchivedWebsiteProvider.link_hints()`) within the same research task.
Multi-step behavior today only happens across whole runtime passes (`context.review`
-> new `plan()` -> new tasks), driven by the lead, not by the specialist itself. This
is exactly the README's "autonomous specialist-model backend NOT WIRED" line and
`research.md`'s "Within-specialist autonomous iterative search is proposed, not
implemented."

**Fix shape.** Add a bounded inner loop inside research dispatch: specialist model
receives `RESEARCH_PROTOCOL` + current admitted facts + available `link_hints()`,
emits a structured action (`SUBMIT_FACT | FOLLOW_LINK(path) | STOP(reason)`), each
action consumes one `search` budget reservation, loop stops on protocol's own stop
rules (answered scope, no new concrete lead, budget/deadline, explicit blocker).

**Acceptance criteria.**
- A new specialist-loop unit test shows at least 2 sequential tool actions for one
  `ResearchRequest` (first action insufficient, second action driven by a
  `link_hints()` candidate from the first), with both actions metered under the same
  run's `call_budget`.
- The loop must terminate on `BudgetStopped` (`HTTP_REQUEST_CAP`/`STOP_OR_DEADLINE`)
  exactly like the existing provider cap test
  (`tests/test_closed_loop_runtime.py:168 test_deadline_or_stop_prevents_dispatch`).
- `RESEARCH_PROTOCOL` must appear in at least one real LLM request payload captured
  by `NativeBinding.calls` (today it appears in zero).
- Must not silently rename or drop `provider.search`'s existing call — existing
  callers/tests using the single-shot provider contract keep passing unmodified.

### 2. Final thesis synthesis is SPEC_ONLY

**Gap.** `finish()` (`runtime.py:169-181`) never calls a model. The richer
pro/con/contradiction/next-checks synthesis described in `thesis.md`'s "PROPOSED
ONLY" block has no implementation, and no test exercises it because it does not
exist.

**Fix shape.** Add an optional synthesis stage, gated the same way `ModelLead` is
gated (explicit backend injection, no implicit default), that runs only after
`context.stop == 'EVIDENCE_REVIEW_COMPLETE'` and a non-`MORE_DILIGENCE` committee
result exists. It must receive only `context.result.cited_fact_ids` resolved against
`context.store.facts` plus the committee's rationale — never raw model memory — and
must not alter `decision`/`essential_gaps` (those stay deterministic/overridable as
today). Reject counterfactual numeric scores at the schema level (no `float` score
fields in the structured output type).

**Acceptance criteria.**
- New structured output type (e.g. `ThesisSynthesis`) has no numeric score/probability
  field — enforced by a unit test that the dataclass/schema rejects extra fields.
- Synthesis stage is skippable (no backend injected => `finish()` behaves exactly as
  today, verified by re-running existing `tests/test_closed_loop_runtime.py` finish-
  related cases unchanged).
- A new test shows synthesis output only cites fact IDs present in
  `context.store.facts` (mirrors the existing committee check at `runtime.py:148`).
- A new test shows synthesis is never invoked when `decision == MORE_DILIGENCE` due
  to essential gaps (no synthesis of an admittedly incomplete picture).

### 3. Research provider is single-source and narrow (impacts gap #1's usefulness)

**Gap.** `README.md`'s "实际工作流" and `closed_loop/README.md`'s "Important
implementation limits" both flag that only `ArchivedWebsiteProvider` is wired, search
covers "a narrow set of exact historical website URLs," and there is no peer-discovery
or general news/search provider. Domain identity anchors are caller-supplied, not
independently verified past-ownership proof (explicitly called out, not a new finding).
Without broader source coverage, gap #1's richer action loop still has few real
actions available to it.

**Fix shape.** This is explicitly flagged as "next, not completed here" in the
existing README — do not silently expand scope. The concrete next step is a second
`Provider` implementation (e.g. a bounded site-restricted search transport) that
plugs into the same `provider.search(task)` contract so `research()` and the new
specialist loop from gap #1 do not need to change.

**Acceptance criteria.**
- New provider satisfies the existing `Provider` protocol used by
  `ClosedLoopRuntime.research` (same `search(task) -> Iterable[SourceCandidate]`
  shape) so no runtime changes are required to add it.
- New provider is metered under the same `call_budget.reserve('search')` pattern and
  has an explicit, tested request cap (mirrors `ArchivedWebsiteProvider.max_requests`).
- A fixture test proves it rejects or labels sources that fail the existing
  `TemporalGateway.admit` identity/date checks — it must not bypass the gateway.

## Explicitly out of scope / not attempted tonight

- No new paid model run (Abel pilot stays sealed; `COMPLETED_SEALED_NO_MORE_PAID_CALLS`).
- No change to `vendor/` prompt bodies or licenses.
- No git operations.
- No change to funding Y labels/baseline or any file under `data/metadata/*y*` or
  `src/funding/`.
