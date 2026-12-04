> Independent worker proposal from a source snapshot, not an execution certificate. Root corrections/dispositions in the R002 research log take precedence. Tested cases do not prove every boundary correct. Saved Humane history shows retained arguments, not every argument ever generated. The synthetic loop has executed; the real LLM/retrieval committee is not yet connected.

# R003: Reconciling the Prior Humane Smoke Test with the Current Closed-Loop Work

Scope: narrow handoff only. No new security review, no rerun of any model/API-backed
DIALECTIC session. Based solely on `review_inputs/prior_humane_summary.json` and the
current `review_inputs/closed_loop/*` fixtures/runtime as independently inspected in
this worker. This worker cannot see or recall the original desktop conversation; all
statements about what "Claude reported" are quotes of root's recovered record, not
memories.

## 1. What was genuinely tested already (2026-10-15 / 2026-10-29)

- A real-company run of the DIALECTIC skill against **Humane**, using Claude with
  live model + search tool calls (paid API usage), producing a saved artifact
  `run1_humane.json` (sha256 `ad50c264e1...1ed0c3`, 4617 bytes).
- **Verified directly from the artifact** (root confirms this, independent of any
  chat transcript): company name, final decision `not_invest`, 2 iterations
  completed, and the saved argument text/scores per iteration:
  - iter 0: contra 75
  - iter 1: contra 71
  - iter 2 (final): contra 72
- This is a genuine **end-to-end smoke test** of the real DIALECTIC skill pipeline
  (argument generation → committee scoring → iterate) running against one real
  company, with one argument side (contra only) present at every iteration.

## 2. What is only *reported*, not independently verified

The original Claude assistant messages (timestamped 2026-10-29T01:19:49.271Z) report:

- runtime: 37 seconds
- 79 LLM calls
- 50,947 tokens
- ~$0.12 total (~$0.11 search, ~$0.01 model)

These numbers come from the model's own self-reported accounting in that
conversation. The saved artifact (`run1_humane.json`) does not itself contain a
token/cost/call-count ledger, so none of the above figures are corroborated by an
independent log. Treat them as **claimed, not verified**, until root can locate an
independent request log, provider billing export, or instrumentation output that
cross-checks call count/tokens/cost.

Also missing from the saved artifact:
- exact model identifier/config used for the run
- full QA facts and retrieval provenance (what was fetched, when, from where)
- any proof that content used was within a historical cutoff rather than
  post-hoc/leaked future information
- an auditable billing or full token-accounting trail

The instructional notebook referenced elsewhere is a **generated notebook with
`execution_count=None`** — it documents how a run could be driven, but its cells
were never executed and are not themselves evidence that the original agent, or
this agent, actually ran that code.

## 3. What the current synthetic/offline work (R001/R002) adds — and doesn't

The `src/closed_loop/` work is **not** a second proof that the original agent "can
execute" DIALECTIC against a real company. It is a different, narrower thing:

- It exercises **control flow and gating logic** offline: fixture retrieval ledger
  authorization, temporal gateway rejection of future/undated/mismatched replay,
  strict `RunRequest`/`CompanySeed` validation, atomic budget reservation under
  concurrency, deadline-blocked dispatch, sandboxed file tool, stale
  committee/argument-revision rejection (`runtime.py` raises `ValueError('stale
  committee/argument revision')`), and the `OFFLINE_FIXTURE_ONLY_NOT_AN_INVESTMENT_
  PREDICTION` status label on every output.
- It uses a **fixture committee** (`fixtures.py`) with hardcoded synthetic
  decisions (`INVEST`/`PASS`/`MORE_DILIGENCE` keyed off a toy "retention" fact), not
  a live LLM committee, and no real company data.
- It therefore proves the **plumbing** (gates, budgets, revision checks, sandboxing)
  is correct under adversarial inputs — it says nothing new about whether the real
  committee/model path produces sound investment judgments, and it does not
  re-validate the 79-call/$0.12/37s accounting from the prior run.

Put plainly: prior test = "does the real pipeline run end-to-end on a real company
and produce a plausible-looking decision." Current work = "do the offline gates
correctly reject malformed/adversarial inputs before anything reaches a committee."
Both are needed; neither substitutes for the other.

## 4. Smoke test vs. historical backtest vs. new evidence-driven loop — not the same thing

- **Smoke test** (what exists): one real company, live tools, no claim of being
  representative, no historical-cutoff proof, no repeated trials.
  (Humane, 2026-10-15/10-29 run.)
- **Historical backtest** (does not exist yet): would require a dated, verifiable
  historical cutoff per company, a frozen snapshot of retrievable sources as of that
  date, and a ground-truth outcome label collected independently of the agent, run
  across a meaningful sample — not one company, one run.
- **New evidence-driven loop** (what R001/R002 is building toward): the
  fact-store/QA-adapter/essential-gap/targeted-research/regenerated-argument cycle
  now being hardened offline with fixtures. This has not yet been connected to the
  real committee, real retrieval, or any company (synthetic or real).

The Humane result does not verify or test the new evidence-driven loop at all: that
run predates the fact-store/QA-adapter machinery being described in R001/R002 and
used a different control path.

## 5. On the "critique is harmful" / T≥3 paper-matching claims

The Humane trajectory (75 → 71 → 72, contra-only, 2 iterations, final decision
`not_invest`) is **one case at T=2 with only one argument side ever populated**.
This is not sufficient to support either of the following claims, and both should
be retracted or explicitly marked as unsupported if they were previously asserted:

1. "This shows critique/argumentation is harmful (scores dropped then partially
   recovered)." — A single trajectory with no pro-side counterargument present
   cannot distinguish "critique helped," "critique hurt," or "noise," and N=1 has no
   statistical standing either way.
2. "This matches a T≥3 result from [paper]." — The run only reached T=2
   (iterations 0,1,2 — i.e., one more argument round than T=1, not three or more
   rounds). It cannot match or fail to match a T≥3 finding because the condition
   (T≥3) was never reached.

Any such claims in prior notes/summaries should be read as unsupported hypotheses,
not findings.

## 6. What must be reused rather than redone

- The saved `run1_humane.json` artifact itself — do not regenerate a "replacement"
  Humane run; the original is the only ground truth for that company/date and
  rerunning would use paid API calls unnecessarily and wouldn't improve on it.
- The company/decision/iteration/score fields already verified directly from the
  artifact — treat as fixed facts, not to be re-derived.
- The real DIALECTIC skill/committee code path itself (wherever root maintains it)
  — the offline `closed_loop` fixtures are a harness around gating logic, not a
  reimplementation of the committee, and should not diverge from the real
  committee's contracts (decision enum, argument/fact revision semantics) it is
  meant to eventually feed.
- Correction carried over from root: the real `decision.py` aggregates scores per
  side using **MEAN**, not always SUM. The Humane case happens to have exactly one
  argument per side per iteration, so mean and sum coincide there — this is a
  coincidence of that case, not evidence that aggregation is sum-based in general.
  Any future synthetic fixture or test exercising multi-argument-per-side scoring
  must use mean-per-side to match the real implementation.

## 7. Shortest concrete path to reconnecting the real committee with historical runtime research

1. Pick one already-known-outcome company (e.g., Humane, since the artifact already
   exists) and treat `run1_humane.json` as the fixed reference point — no re-run.
2. Define a dated historical cutoff explicitly (not inferred from the model), and
   snapshot/record whatever sources would need to be retrievable as-of that date,
   using the same trusted fixture retrieval ledger mechanism now being built in
   `src/closed_loop/`, so retrieval provenance is auditable going forward.
3. Swap the fixture committee in `fixtures.py` for an adapter that calls the real
   committee contract (`Committee.evaluate(CommitteeInput) -> CommitteeResult`)
   against that snapshot — keeping all current gates (temporal, budget, revision,
   sandbox) in front of it unchanged.
4. Run once, offline-gated, against the snapshot; compare the new trajectory to the
   original 75/71/72 only as a sanity check of plumbing continuity, not as
   validation of either run's investment judgment.
5. Only after that single reconnection succeeds mechanically should a second real
   company or a larger backtest sample be considered — and any such expansion
   requires explicit user authorization for the associated paid API usage.

No step above requires, and none was taken with, live model calls, installs,
credentials, or external data APIs from this review worker.
