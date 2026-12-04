# R001: reuse an investment debate agent, add research at runtime

Research checkpoint, 2026-11-07 local / 2026-11-08 UTC. This is a reviewed design
and offline compatibility check, not a deployed agent or investment experiment.
Private branch: `research/agent-reuse-20261107`, based on `f609863`.

## Decision

Use the installed **DIALECTIC investment committee nodes on LangGraph** as the
v0 starting point. Build a separately versioned graph around them with a lead
investor, dynamically selected research specialists, and a real research return
path. Preserve an upstream reference. Do not install a second harness into the
existing environment now. This is a recommendation for implementation, not a
claim that the requested agent already works.

The user's `Closed-Loop Due Diligence.html` is the workflow specification:
mandate → lead identifies uncertainties → selected specialists research → shared
facts → pro/con → critics/evaluator → evidence review → new research if material
gaps remain → synthesis → INVEST / PASS / MORE_DILIGENCE → human partner.
The model chooses what X to investigate, including comparable companies and
market history. **A manually assembled evidence packet is not an input
requirement.** The shared fact base is created during the run. The original
company CSV can seed identity/context; it is not assumed to contain all X or to
be historically admissible in every column.

## What was compared

Repository status was observed during this sprint; see the source manifest for
timestamps and commits. Five key code files were fetched again at those exact
commits and matched the initially read text after documented newline
normalization. Other contextual reads from `main` are not claimed pinned.

| Candidate | Verified use and fit | v0 decision |
| --- | --- | --- |
| [DIALECTIC](https://github.com/pantageepapa/DIALECTIC) | MIT license file; installed investment-specific pro/con, critique, scoring and refinement nodes. Existing application, but historical safety and renewed research are missing from the wired path. | Reuse committee nodes and existing LangGraph dependency; modify a separate graph. |
| [Deep Agents](https://github.com/langchain-ai/deepagents) | MIT; general configurable harness with subagents, planning and tool middleware. Not intrinsically restricted to coding. Current fetched package requires langchain ≥1.4.9 / core ≥1.7.6; installed DIALECTIC has 1.2.3 / 1.2.7. | Useful future alternative in a separate, pinned environment; not a drop-in dependency today. |
| [Open Deep Research](https://github.com/langchain-ai/open_deep_research) | MIT; supervisor/researcher and bounded research patterns. Repository API reports archived=true. Prompts use today's date unless adapted. | Reference implementation, not an actively maintained foundation to install blindly. |
| [The Virtual Biotech](https://github.com/harrisongzhang/TheVirtualBiotech) | Official site links this repository; MIT LICENSE read. `build_specialist_agents` and coordinator/reviewer prompts offer reusable orchestration ideas. Full biomedical setup includes domain data/tools (~40GB core data in README). | Borrow selected orchestration patterns with attribution; no full biomedical installation. |
| [Dexter](https://github.com/virattt/dexter) | TS/Bun financial-research application oriented to public-company data. README claims MIT, but repository metadata gives license=null and LICENSE fetch did not resolve. | Research reference only pending license verification; not selected or vendored. |

The installed source and environment were inspected read-only, without reading
`.env`, importing its agent modules, or executing candidate agent code.
Public repository browsing is not a paid funding-data API call.

## Concrete blockers in the installed DIALECTIC

Paths below are relative to the installed DIALECTIC source snapshot, whose
17 inspected source/document files have hashes in the manifest.

1. **Live date wins by default.** `src/agent/pipeline/stages/parallel_answering.py`
   passes `is_backtesting=False, search_end_date=None`; `state/answer.py` fills
   that with `datetime.now()`. The CLI has no historical cutoff flag. Both
   provider filters derive a one-year lookback, omitting useful older history.
   The result formatter reads a result date without emitting it downstream.
2. **Semantic answer caches mix contexts.** `stages/cache.py` keys questions by
   question + company name and answers by aspect + company name. They do not
   distinguish the decision date, mandate or source policy. LangGraph checkpoint
   thread identifiers do not repair this separate cache problem.
3. **The debate loop does not revisit research.** `stages/decision.py`
   `check_continue` returns `apply_devils_advocate` or `prepare_final_arguments`.
   Repeating critique/refinement is not a fresh company/market investigation.
   An iteration count is not a global model/search-call budget.
4. **Input compatibility needs an adapter.** `state/investment_story.py`
   `InputState` exposes company/config; passing extra `all_qa_pairs` to the
   unmodified narrow-input graph cannot be assumed to work. Our installed
   LangGraph probe shows extra runtime facts are filtered out under such a
   narrow schema and preserved under a compatible schema. This is a schema
   demonstration, not a run of DIALECTIC.
5. **Research and outputs differ from the requested workflow.** Existing
   decomposition uses four fixed aspects; the tool prompt emphasizes industry
   rather than company searches. Final decision is binary `invest/not_invest`.
   Dynamic specialist selection and `MORE_DILIGENCE` need explicit changes.

A further manual check found that `InputState` and the full state both default
to the example `BRANDBACK_COMPANY`. The new request must require a resolved
company seed and mandate; missing input must fail rather than analyze an example
startup silently. The lead allocates work; specialists return facts/reliability/
unknowns without investment votes, as the user's HTML explicitly requires.

The static audit records eight flags (two are separate cache functions).
It is a deliberately narrow source-inspection aid, not a security or correctness
certificate: adding a parameter to a signature does not prove it is enforced.

## Root corrections to Claude's proposal

Claude completed two bounded review calls and corrected its initial path and
date assertions. Its revised proposal is preserved in
`R001_claude_agent_reuse_review.md`; the following qualifications govern design:

- A widened input schema alone is insufficient. Translate structured specialist
  facts into the committee's actual QA types, preserve source IDs and versions,
  and deliberately invoke a committee-only entry. Prove updated facts reach
  generation rather than merely surviving in an unused state field.
- Insert evidence review before choosing another debate pass or finalization.
  When new facts arrive, invalidate affected argument/QA references and regenerate
  arguments. The current continuation router goes to critique, so adding an
  edge without changing that route would leave stale arguments in use.
- Deep Agents' `CompiledSubAgent` is not an automatic arbitrary-state adapter.
  The inspected `subagents.py` passes messages and normally extracts messages or
  a structured response. DIALECTIC accepts company/config and returns its own
  investment state; a message/request/result adapter is still required.
- Tool-boundary temporal admissibility is essential; merely setting `as_of` in
  a prompt/provider date filter is insufficient. Modern search snippets can
  themselves leak future facts before a downstream validator rejects a page.
- Hiding Y requires restricted tool/backend access and an isolated run workspace,
  not just omission of a field from a Pydantic schema. A general Read/shell tool
  pointing at this data repository would defeat that separation.
- A GitHub API license label corroborates the actual LICENSE read; metadata
  alone is not the license grant. TheVirtualBiotech can supply reusable code
  patterns; its large full setup is not evidence every selected module is heavy.
- Dexter's README marks Exa web search optional; the worker's shorthand "three
  paid API keys" overstates mandatory requirements. It is not the basis for our
  choice. A pinned root-directory listing also contains no LICENSE file, while
  README claims MIT; copying remains deferred pending that discrepancy.

## Runtime contract to implement next

Input: `company_seed`, `mandate`, explicit `as_of=2024-04-04`, source-policy
version and budget. No mandatory packet or precomputed exhaustive features.
Output: decision, uncertainty and unresolved material gaps, a source-linked
investment rationale, and execution/cost trace. Funding Y is joined only after
predictions are finalized. Survival is auxiliary, never a substitute funding Y.

Do not put last week's entire CSV row into the prompt: current description,
headcount, product names and totals may contain post-decision facts. Whitelist
minimal historically justified seed identity fields; acquire analytical facts
through the historical gateway. Identity lookup metadata is not permission to
expose the rest of a modern profile to a decision agent.

Internal state: selected specialist roles; open questions; dynamically acquired
facts with stable claim/source IDs; retrieval attempts; admitted/rejected source
records; evidence revision number; argument revision number; remaining budget.
Every fact needs URL, availability date/bound, text span, date semantics,
verification tier, identity match, and retrieval timestamp. This is runtime
provenance, not a requirement for the user to prepare an evidence packet.

The temporal tool gateway must withhold post-cutoff or unverified source text
from decision agents. A present page describing 2023 is not automatically proof
that its contents were available in 2023. Prefer readable pre-cutoff archive
content or independently verifiable dated original sources; unknown availability
is held, not backdated. Search queries/results and comparable-company research
use the same policy. Do not impose a rolling one-year floor on older relevant
founder/product/competitor history. Record the exact cutoff/timezone convention.
Retrieval controls do not erase future facts learned in model pretraining; that
residual limitation must remain explicit in evaluation.

Cache namespace: stable company identity + as_of + mandate hash + source-policy
version + query/question + prompt/model version. Isolate/disable legacy caches.
Only admitted source content enters downstream state. New evidence invalidates
affected derived claims, not just the response cache.

Reserve model/search calls before dispatch, including retries and parallel child
calls. Enforce run-wide caps, a hard deadline, and no-new-evidence termination.
Graph recursion_limit is only a secondary guard. Essential unresolved gaps,
unverifiable dates or exhausted research budget can yield MORE_DILIGENCE.
Do not force PASS merely because research failed. A later live run must record
actual token/call usage; no exact subscription percentage or dollar estimate
was available to this sprint.

Specialists receive whitelisted historical tools and an empty bounded workspace;
no access to raw Y files, post-cutoff profile totals, API secrets or unrestricted
project reads. Lead and committee may select queries and interpret admitted
evidence; a deterministic gateway owns admission and budget enforcement.

The old private-repo `agent_pipeline_interface.py` COLLECTED-packet prerequisite
is a legacy contract. The new runtime contract supersedes that prerequisite for
this proposed implementation; leave old experiment artifacts intact and label
which interface each run uses.

## Implementation sequence and acceptance checks

1. Create isolated runtime request/state schemas and temporal/cache/budget
   gateway. Fixture tests must reject future, undated and misleadingly updated
   pages, separate two decision dates, deny Y-file access, and count retries.
2. Add a committee adapter using existing DIALECTIC nodes. A synthetic new fact
   must change the actual QA/argument input, not just a log. Preserve the original
   committee's reasoning stages; do not call the current graph live by accident.
3. Build lead → selected specialists → shared facts → committee → evidence review
   → renewed research → regenerated committee graph. A mock trace must show an
   essential gap causing a second research pass and must exercise all three
   outputs. Termination must work with no new evidence and insufficient budget.
4. Only after offline gates pass, run one real-company historical smoke test
   under an explicit small model/search budget. Then increase to five; not 240.
   Do not wait for complete Y or a manual X dataset to implement the runtime.

For a fair later baseline comparison apply the same temporal gateway, isolated
cache, model configuration and budget ceilings to both baseline and improved
system. Label this a historical-safe baseline, distinct from untouched upstream.
Let each system choose its research; identical prepacked X is not required.
A shared-facts comparison can be an optional ablation. Freeze predictions before
joining Y; UNKNOWN financing is not a negative. Outcome accuracy cannot be
claimed from a positive-only or unresolved evaluation set.

The [DIALECTIC paper](https://aclanthology.org/2026.eacl-industry.53/) reports
an experimental configuration that is not identical to the installed CLI defaults.
Before claiming replication, reconcile model/version, sampling, generated versus
retained arguments and number of iterations. A newer related
[claim-verification paper](https://aclanthology.org/2026.emnlp-industry.243/)
reports that misassigned verification labels can shift decisions too. Add a
claim/source-shuffle control later; more verification messages alone do not
establish better grounding. No claim to reproduce either paper is made here.

## What this sprint actually verified

- Source-only audit: eight concrete flags, stable across repeated runs.
- Three regression tests: known-risk fixture, changed fixture and source-hash
  drift; fixtures contain an import-time exception to ensure they are not run.
- Two installed-LangGraph synthetic schema cases: narrow input drops an extra
  fact; compatible input preserves it. Network connections blocked and tracing
  disabled. No candidate agent modules or company-prediction models executed.
- Five key public sources matched observed commits; environment and 17 installed
  reference-file hashes recorded. No package installation, funding API call,
  data-label change, team-repo write or large-cohort experiment.

Six additional installed DIALECTIC code files were compared against the observed
upstream commit and matched after the same newline normalization; see
`installed_upstream_comparison.json`. This supports code provenance for the
specific inspected paths, not a claim that the whole installation is pristine.

These checks establish selection and integration work required. They do not
establish historical-retrieval accuracy, live agent quality or investment alpha.

Next Exact Task: implement steps 1–3 above as an isolated offline prototype,
with fixture-based temporal/Y/cache/budget gates and genuine evidence-driven
re-entry; then set a small live-test budget. This sprint stops at the research
checkpoint and does not start those implementation/model runs automatically.
Concrete request/result contracts and adversarial fixtures are in
`R001_offline_prototype_acceptance.md`; they are specified, not yet executed.
