# 2026-11-11 agent v0 adaptation checkpoint (batch-1, Claude primary executor)

Scope: produce an executable five-dimension design doc and reuse manifest for
`src/closed_loop/` against the user's own workflow spec, and implement the
smallest meaningful adaptation that closes a real, documented gap. Window:
~17:13-17:35 UTC, shared deadline 17:38:13 UTC. Private repo
`agent-reuse-review`, branch `feat/closed-loop-offline`, left uncommitted per
instruction (root verifies before any commit).

## Git state observed before touching anything

`git status` at start showed modified `CURRENT_STATE.md` and several untracked
files belonging to prior/parallel work (`coordination/tasks/*.json`,
`docs/demo/`, `results/candidates/meeting_demo_20261111/`,
`src/closed_loop/meeting_demo.py`). None of these were read, moved, staged, or
committed by this checkpoint. Only the files listed under "Changed files"
below were touched.

## Sources actually read (not guessed)

- `D:/哥大学习/4511 industry project/Closed-Loop Due Diligence.html` — full file,
  via Read tool. This is the authoritative workflow spec quoted throughout
  `agent_v0_adaptation.md`.
- `src/closed_loop/README.md`, `contracts.py`, `runtime.py`, `guards.py`,
  `dialectic_adapter.py`, `native_committee.py`, `native_support.py`,
  `model_lead.py`, `vendor/LICENSE-DIALECTIC` — full files.
- `docs/architecture/R001_agent_reuse_decision.md`,
  `R003_prior_test_handoff.md`, `R004_native_committee_review.md` — full files.
- `CURRENT_STATE.md` — first ~977 lines (file truncates at 2013 lines; the
  historical appendix beyond line 977 was not needed for this checkpoint's
  scope and was not read).
- `tests/test_closed_loop_runtime.py` — read to confirm no test asserts an
  exact QA-row key set before adding a new key.
- `vendor/dialectic_committee_nodes.py` — grepped for `qa_pairs`/`answer`
  usage to confirm an added dict key is inert to upstream formatting
  functions before relying on that in the design.

Searched (grep) for "Jeff" across `docs/` and `src/`: 18 hits, all in the
funding/survival workstream ("Jeff's silence rules"), none referencing an
agent-architecture paper. Documented this explicitly in both deliverables
rather than inferring a paper that wasn't found.

## What was found: the real gap

The workflow doc's step 03 ("Specialists find evidence. They do not decide.")
requires specialists to return "what it found, how reliable it is, and what
remains unknown." `Fact.proof_kind` (set by `guards.TemporalGateway.admit`,
e.g. `READABLE_ARCHIVE` vs `VERIFIED_ORIGINAL_PUBLICATION`) is the only
existing, gateway-verified reliability signal in the runtime — but
`runtime.committee_input()` dropped it before building the QA rows handed to
the lead and the committee. The debate and the lead's own follow-up planning
never saw which facts were more/less reliably sourced.

## Commands run and results

```
python -m unittest discover -s tests -p test_closed_loop_runtime.py -v
  -> 38 tests, 37 pass, 1 skipped (Windows symlink-creation denial, pre-existing)

python -m unittest discover -s tests -p "test_*.py"
  -> 102 tests, 101 pass, 1 skipped (same pre-existing skip)

python experiments/closed_loop_offline/run_fixtures.py
  -> {"invest": {...INVEST, EVIDENCE_REVIEW_COMPLETE}, "pass_case": {...PASS, ...},
      "no_new_evidence": {...MORE_DILIGENCE, NO_NEW_EVIDENCE},
      "budget_exhausted": {...MORE_DILIGENCE, CALL_CAP}}
  -> unchanged from before the edit (fixtures don't read the new field; this
     confirms the change didn't alter deterministic fixture behavior).

python -c "import json;json.load(open('docs/architecture/agent_v0_reuse_manifest.json'));print('OK')"
  -> OK (manifest JSON is syntactically valid)
```

No failures occurred this checkpoint; nothing had to be rolled back.

## Changed files

- `src/closed_loop/runtime.py` — `committee_input()` now emits
  `reliability=fact.proof_kind` per QA row, plus a docstring explaining why
  (not a model-asserted confidence score).
- `src/closed_loop/model_lead.py` — one added sentence in the lead's
  structured-output instruction referencing the new `reliability` field.
- `tests/test_closed_loop_runtime.py` — one new regression test,
  `test_qa_row_carries_gateway_verified_reliability_tier_not_a_fabricated_score`.
- `docs/architecture/agent_v0_adaptation.md` — new, the five-dimension design
  table required by this task.
- `docs/architecture/agent_v0_reuse_manifest.json` — new, the reuse manifest
  required by this task.
- `docs/research_log/2026-11-11_agent_v0_adaptation.md` — this file.

## What was NOT executed, and why

- **No live LLM run.** `openai_backend.py` stays disabled; this checkpoint
  read no API key and made 0 network/model calls, consistent with "No paid
  APIs in this worker." The $1 OpenAI cap mentioned in the task brief is an
  authorization ceiling, not a spend target, and was not touched.
- **No structured `Mandate` dataclass.** The workflow doc's step 01 calls for
  mandate fields (stage, check size, horizon, sector/geography, priorities)
  to be explicit and structured, but `RunRequest.mandate` is still a free
  string. Implementing this safely means touching `RunRequest`'s frozen
  dataclass, every `cache_key()` test, and all fixture/live callers — assessed
  as too large to implement *and* fully test inside the remaining window
  without risking an untested partial change. Recorded as the next concrete,
  traceable gap in `agent_v0_adaptation.md` §1, not silently deferred.
- **No re-fetch of upstream DIALECTIC/Virtual Biotech/paper URLs.** Zero of
  the allowed four upstream checks were spent; R001 (2026-11-07/08) already
  did this work and is cited rather than redone, per instruction to avoid a
  new framework-research loop.
- **Did not read `CURRENT_STATE.md` lines 978-2013** (older historical
  appendix) — not needed for this checkpoint's scope; noted so nobody assumes
  it was reviewed.

## Limitations of this checkpoint

- The `reliability` wiring is proven structurally (unit test + confirmed that
  `NativeBinding.messages()` serializes the full `qa_pairs` dict into every
  model call's JSON context) and by reading the vendored node functions to
  confirm they only touch `question`/`answer` keys. It is **not** proven by
  observing a real model actually change a real decision because of the new
  field — that would require a live run, which is out of scope/budget here.
- This is one small, additive change to one existing, already-tested runtime.
  It does not constitute, and is not claimed to constitute, evidence that the
  overall closed-loop design improves investment-decision quality. The
  initial five-dimension design in `agent_v0_adaptation.md` is explicitly
  marked as a testable hypothesis with named tunables, not a validated result.

## Next exact task

1. Design (not yet implement, given size) the structured `Mandate` dataclass
   and decide, with the sponsor, the mandate fields Golden Gate actually wants
   encoded (stage/check size/horizon/sector/geography/priorities) rather than
   inventing a generic shape.
2. Decide, with the sponsor, the `max_research_passes` / `max_specialists`
   stop-rule values — currently unvalidated tunables, and the workflow doc
   itself asks the sponsor this question directly.
3. When a live-model budget is explicitly authorized, run
   `experiments/closed_loop_offline/live_one_company.py` (currently prints a
   plan and loads no key without an approval flag) as the first real smoke
   test of the `reliability`-aware lead prompt, on a single already-known
   company before any larger cohort.
4. Decide whether to align `NativeConfig` (1 argument/side) to the DIALECTIC
   paper's reported best setting (4/side) before treating any run as a
   baseline — already flagged by the user's own workflow doc, not newly found
   here, and not done this checkpoint.

No successor worker or watcher is started by this checkpoint. Root verifies
before any commit; nothing here has been committed, staged, reset, or pushed.


## Root review clarification

Current user authorization already permits OpenAI API total new spend strictly
below USD1; the worker did not use it. The old one-company entrypoint carries
a November9 deadline/sealed outputs and is not ready to rerun as-is. Prepare
a separately versioned request, prompt_version and output directory first.
This upload does not claim a new live experiment or reopen the sealed pilot.

Root upload validation: 38 runtime tests ran,37passed,1Windows skip. Offline
meeting-demo generator regenerated11cached/fixture-separatedrows. Broader
tests-directory discovery stalled and was interrupted; root does not certify
a full-suite pass. No live model/API smoke was rerun.
