# Equal allowance comparison and independent source review

## Actual real-WARC process integration — November 28

Protocol DANSWER-REAL-WARC-EQUAL-ALLOWANCE-20261128-001 was committed at fb8ec20 before execution; core source1084898. Both arms used the same previously inspected Danswer February27,2024 historical webpage context, reverified under the strengthened identity gate. Each received its own12-call/process and180-second allowance; per-call ceiling45seconds, global380seconds, no transfer, retry or source HTTP. Requested model alias, low effort and stream output matched. This was one purposive development case, not heldout or independent quality evaluation.

The single analyst dispatched once and stopped at CLI_PROCESS_TIMEOUT (45.635seconds observed, including cleanup). The committee dispatched11times and completed in126.841seconds with MORE_DILIGENCE; the final gate retained that decision. Parent elapsed173.384seconds,12total CLI attempts,0sourceHTTP. The baseline failure is retained, not rerun or filled in. Completion differences in one case do not establish superiority, quality, efficiency or matched actual token/cost usage.

A separate offline audit checked all12actual model-visible contexts: identical source evidence, cutoff and mandate, with no selected outcome-label fields. The local closed_loop source inventory still matched the recorded runtime inventory after execution. This does not exclude public-data pretraining or independently attest executing model weights.

The new audit_equal_allowance_usage.py supports equal-allowance arms that stopped or never ran, unlike the earlier complete shared-budget-pair audit. It verifies a local sealed capture snapshot, plan fingerprint, arm allocations, dispatch identities, prompt hashes, result envelopes and reported usage. Unknown or partial usage remains null; known subtotals have explicit coverage and do not become full totals.13new offline regression tests cover partial/absent counters, failed/omitted arms, tampering, duplicates and type errors. The local seal is not independent billing authentication; no dollars or remaining subscription balance are inferred.

Committee reported counters reconcile across11of11calls:18uncached input tokens,8,693output tokens,48,748cache-creation input tokens and7,579cache-read input tokens. The timed-out baseline has no final reported counters, so its usage is unknown rather than zero. No quality agreement metric is calculated. Original earlier preliminary-screen timeout and prior comparison records remain untouched. Raw prompts, model outputs and capture seals remain private ignored scratch; public code/tests and curated receipts alone cannot recreate private raw inputs on a fresh checkout.

## Original design and pre-run notes — recorded before this experiment

The opt-in `execute_equal_allowance_pair` API allocates independent, identical
logical-call and CLI-process ceilings and requested durations to the single
analyst and committee. It reuses the existing evidence gate, analysis functions
and final acceptance gate. The original shared-budget API remains available and
its sealed runs are unchanged.

Each arm receives a new exact budget and backend. Unused calls cannot transfer;
a local call cap or timeout does not refund or reset calls and does not consume
the other arm's reserved allowance. An explicit account-quota rejection stops the
whole pair without starting the other arm. Unknown setup/programming failure also
stops the pair. Factory setup counts against the arm deadline. If the global
remaining time cannot cover a full second allocation, that arm is recorded as
not run rather than receiving a silently shortened allowance. Every arm failure
and partial committee trace is retained.

Call the API with trusted `(SourceCandidate, VerifiedRecord)` pairs, explicit
execution approval, per-arm calls in 1..12, per-arm seconds in 1..180, zero search
calls, concurrency one, a total call cap of exactly twice the per-arm cap and a
global deadline covering both arm durations plus at least five setup seconds
and at most 480 seconds. The supplied backend factory must own the exact arm
budget and explicitly expose the frozen model ID and identical CLI-process cap.
The production Claude CLI transport already enforces its own remaining-time
limit. An arbitrary backend factory is trusted code, not an OS isolation boundary.

This is **equal allowance**, not equal actual computation: the single analyst
normally uses fewer calls. Input/output tokens and dollar costs are not made
equal by this API, and exact model weights are not independently verified.
Therefore the stronger matched-token comparison in the draft protocol remains
unfulfilled. The new API has only been exercised with offline injected backends;
it has not produced a new live model-quality result.

## Independent company review packet

`scripts/experiments/prepare_company_review.py` exports a sealed completed
publisher pair for passage-support review. It checks the five saved result
artifacts against the earlier receipt, verifies saved first/last model inputs
against dispatch hashes and requires identical model-visible contexts. Original
inputs are not modified. The export never reads outcome labels, browses, calls a
model, creates gold labels or calculates a score.

A reviewer first reads `source_context.json` and completes the blank
`reference_first.json`, then opens the four passages in `outputs_second.json`.
The reviewer folder omits arm/role metadata. The coordinator-only operator folder
contains the mapping. Writing style can still reveal the method, and the mask
seed is reproducibility machinery, not a cryptographic blinding guarantee.

The prepared packet is in ignored local scratch at
`results/scratch/workflow_20261127/company_review_packet_001/`. It contains one
previously inspected company and four correlated, differently sized passages.
It is not a holdout or four independent cases. Reviewers should separate source
attribution, independently established facts, inference and normative judgments;
whole-passage verdict counts must not be treated as per-arm accuracy. Two human
reviews and adjudication remain outstanding. No investment recommendation is
certified. Raw publisher/model text remains private and untracked; a fresh
checkout needs the local sealed source artifacts to regenerate this export.

## Validation on November 27 2026

Fourteen new equal-allowance regressions and eight export regressions passed.
The existing 22 paired tests and 18 readiness tests passed. Full offline readiness
passed all six stages: 1,130 tests total, 1,127 passed and three skipped.
One separately bounded read-only Claude design-review call timed out after
120.738 seconds without a returned verdict. It was not retried or treated as
independent approval. No new live comparison, source retrieval, training or Y
change occurred. Current composite evidence coverage remains 164/240.

The readiness training blocker now correctly states that independent company
quality reference evidence and a matched-budget quality result are missing; it
no longer incorrectly says there has been no end-to-end engineering run.

Evidence: `data/metadata/workflow_20261121/equal_allowance_review_validation_20261127.json`.

## Saved resource counters

A separate offline audit verifies each saved CLI prompt hash and attempt identity
against the dispatch journal, then checks reported usage against the saved CLI
envelope. For the previously inspected publisher case, the committee made 11
CLI launches and reported 21,266 output tokens, 71,350 cache-creation input tokens
and 4,670 cache-read input tokens. The single analyst made one launch and reported
1,274 output tokens, 4,289 cache-creation input tokens and zero cache-read input
tokens. Uncached input counters were 16 and 2 respectively. Cache fields remain
separate; missing fields are unknown, never filled with zero. Both arms returned
MORE_DILIGENCE. No independent quality preference follows from these figures.

These are provider-reported envelope counters, not independently authenticated
billing, subscription quota debit, visible text length, or inner inference count.
No price conversion or general efficiency claim is made. The audit starts no
models and reads no outcome labels. Seven audit regressions and the final full
offline profile passed: 1,137 tests, 1,134 passed, three skipped, six stages. The
initial failed fixture validation is retained separately rather than overwritten.
