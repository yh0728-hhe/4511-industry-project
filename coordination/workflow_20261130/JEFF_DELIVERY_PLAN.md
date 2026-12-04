# Jeff handoff and December 11 presentation delivery plan

Updated2026-11-30 after user clarified the deadline and delivery options. The dates are user-specified planning targets, not a request to stop development, prematurely freeze scope, or declare the system ready. Continue necessary core development, debugging and meaningful real testing while prioritizing sponsor usability.

## Dates and priorities

- November30–December1: close the reusable acquisition command, freeze the engine interface, package installation/environment checks, and produce one readable English company report. Preserve historical evidence, unknown and cost controls.
- December2 (Wednesday): target an initial sponsor trial package and share concrete supported delivery choices for Jeff to select. This is a target, not a claim of a completed deployment. Obtain feedback before Friday where possible; do not send messages without explicit user instruction.
- December3: fix trial blockers and verify a clean installation/checkout on another environment. Exercise real successful, unavailable-source, and interrupted-job behavior within existing approved limits. Prepare stable screenshots/results for presentation work.
- December4 (Friday): freeze the usable handoff version and target the first complete slide deck one week before December11. Freeze only a genuinely usable release when its acceptance criteria pass; until then continue necessary engine features and fixes. Slide creation awaits the presentation requirements/user direction; do not substitute a demo website for slides.
- December5–10: incorporate sponsor feedback, refine slides and rehearse the script, without silently changing datasets or evidence rules.

## One engine, thin delivery adapters

The validated Python/Claude workflow remains the single execution engine. CLI/local package is the reproducibility baseline. MCP exposes bounded job submission/status/result functions; a Skill documents and invokes that same interface rather than duplicating research logic. A browser link is a supported delivery candidate only after a real queue/runner connection is verified. Hosted web runtimes cannot directly execute the existing local Claude CLI. Runtime availability, authentication, per-job cost ownership and access control must be tested before claiming Jeff can run jobs remotely.

The user allows web, Skill, MCP or another form and will ask Jeff which fits; no need to build three independent implementations. Keep entrypoint choices flexible pending sponsor fit. Continue the working engine, meaningful source/runtime improvements and readable reports; prototype thin adapters when useful. Do not silently replace the existing backend with a paid cloud API or create new credentials/budgets to make a demo appear functional.

## Sponsor-usable acceptance criteria

1. Jeff can select a project company/input and obtain a job/result without editing source code through the chosen supported entrypoint. Document project scope and fixed historical cutoff; no universal-company coverage promise.
2. Output is a readable English report with source URLs, dates, claims versus corroboration, explicit unknowns, next questions and actual run/usage limits. Raw transcripts/private source material are not automatically shared.
3. Startup/auth checks, timeouts, source restrictions, cancellation and error states are understandable. Secrets remain outside artifacts. State which computer/account must be available.
4. Installation/use instructions and a versioned reproducible package work outside the developer scratch directory. A real run and failure case are verified; offline test counts alone do not prove handoff readiness or model quality.
5. Jeff receives a feedback checklist covering usefulness, missing evidence, report clarity, preferred interface and operational constraints. User approves any outbound message.

## Current evidence, not completion claims

The actual Amber full workflow completed21outerCLI/231.973s with MORE_DILIGENCE,12gaps,3freshsourceHTTP. The shared source-bound English report is generated and reviewed; source495a5e9 passed CI46509533006. The reusable acquisition command passed offline and saved-byte verification; new live acquisition remains unverified. A local single-process job service now connects submission, shared cancellation, the existing engine and verified report export. Harmless real-child cancellation and actual engine/report integration with synthetic I/O passed; readiness047 passed all six stages. This is not yet a sponsor-facing deployed service. Historical identity-only presets and a local JSON-lines startup command now pass readiness048 and actual command smoke with Python site-packages disabled (239selectable,1held redirector identity,0model/network/auth calls). Remaining: exported-checkout/clean-install verification, a bounded live run through the new service, and a thin MCP/Skill/browser adapter. No independent accuracy or investment-superiority claim.

Ycomposite164/240,financing153/240,UNKNOWN76 remain unchanged. No training, paidAPIbudget expansion, raw-source publication, main merge, or quota-wakeup promise.

## User clarification

The user explicitly clarified that the schedule is a target for continued work, not an instruction to wrap up now. Do not reinterpret delivery planning as a request to stop authorized development or substitute packaging for missing workflow capability. No present-time freeze or completion is authorized by the deadline alone.


## Canonical acceptance checklist

Maintain docs/workflow_automation_20261121/PROJECT_COMPLETION_CHECKLIST_ZH.md as the single user-facing checkbox list. Update the matching task with date and evidence after verified completion, and revoke checks when regressions invalidate evidence. Do not equate implementation, protocol smoke, sponsor usability or independent quality evaluation.


## Quality-first correction 2026-11-30

The user requires an auditable checklist for judging completion. The v2 canonical checklist and PROJECT_ACCEPTANCE_STATE.json override the earlier implementation-first order. Next priorities are E01 protocol, E03 development/held-out split, and E04 independently checked reference evidence; delivery adapter implementation can proceed in parallel but never proves analysis readiness. A runnable core is a development milestone only. GATE2 analysis quality and GATE3 sponsor trial readiness are NOT_PASSED. Freeze criteria before evaluation; document defects, fixes, held-out results and actual resource use. Reopen affected acceptance when prompts/model/core behavior change. Do not lower gates or turn required checks optional to meet a date.


## Quality preparation checkpoint

E01 rules and E03 case split frozen under coordination/quality_20261130, with canonical hashes. Development identities million-js and hatchet-2 reuse existing records read-only. Held-out identities resonance and attunement were selected from original identity only after record-based exposure audit, not from Y or source availability. New company model calls and source HTTP remain0. E04 independent references are not completed; template is explicitly not reference truth. Next work is reference preparation and a shared evaluation/source ledger, not premature gate2 or sponsor readiness. Readiness049 passed; review-metric tests only validate counting.
