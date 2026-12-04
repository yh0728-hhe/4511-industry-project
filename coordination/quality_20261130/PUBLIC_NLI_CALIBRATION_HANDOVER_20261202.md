# Public human-labelled NLI calibration preparation

Status: PREPARED_NOT_EXECUTED. E07 and analysis quality gate remain open.

The frozen selection intent was written before running the new selector. The selector verified both cached RAGTruth corpus blobs against the original pinned commit and excluded the source IDs of all 18 prior reference examples. Four new QA contexts, with four distinct full responses each, were selected deterministically: two human-supported and two human-not-supported responses per context. Gold labels are in a separate ignored local file; model inputs contain no labels, annotation spans, or source-model names. No dataset passages are committed.

Artifacts: results/scratch/workflow_20261130/public_nli_calibration_20261202_001/{inputs.json,gold.json,manifest.json}. Public metadata and hashes: public_nli_selection_result_20261202.json. Four focused offline tests passed: deterministic balance/isolation/no label leakage, insufficient groups, byte limits, and repeated-context rejection. New model calls: 0. New source HTTP: 0. No Y changes.

## Next executable stage

Before any call, freeze the current NLI prompt/schema/backend hashes and these input/gold hashes, establish a bounded four-call execution protocol under the same aggregate 48-call/8-source-HTTP campaign, and test the runner with fixtures. Do not reset the existing charged 20 calls or 7 HTTP. Reserve one call per source context, with all four responses using only that exact context; no retries or cross-context batching. Validate copied statements, count/order, strict binary verdicts, and preserve failures. Grade only after all predictions are sealed. Keep the existing pending private-report consent requirement: public benchmark execution is not permission to transfer private saved reports.

## Interpretation limits

This is a balanced binary whole-response NLI calibration, not atomic decomposition accuracy, not the frozen four-class evaluator requirement, and not independent startup due-diligence accuracy. Implicit-true annotation spans count as not-supported under the prior corpus interpretation. Context separation does not establish absence from model pretraining. No benchmark result exists yet, so no accuracy or pass rate may be reported. Existing held-out startup cases remain development-exposed; this preparation does not replace a fresh end-to-end company evaluation.

## Offline grading verification

Added public_nli_grade_20261202.py. It binds every prediction to case ID, exact response text, and source ID; rejects duplicate/unknown cases, malformed gold, boolean/float/string verdicts; reports missing predictions explicitly. Incomplete runs have accuracy=null, with correct/all-expected reported separately. Confusion counts and per-source totals are retained. Four grading tests plus four selection tests passed (8 total). No live predictions have been generated.

## Executed current-version public calibration

Frozen execution commit: e5dba71. All four public-source calls completed; sixteen predictions were sealed before the offline grader opened labels. Agreement:14/16 (87.5%), with one false-supported and one false-not-supported relative to public human labels. Four source clusters, four responses each; per-source correct counts 3,4,4,3. Actual new outer CLI:4; elapsed56.451s; new sourceHTTP:0. Campaign charged24/48, sourceHTTP7/8, no unfinished units or reservation violations. Requested model alias and message.model were claude-sonnet-5; modelUsage also listed Haiku, retained as distinct envelope observations without inferring authorship or fallback.

### Disagreement investigation (Codex reading, not new independent adjudication)

- Case17104, source12342: human annotation marks the final generic provider/location and comparison advice as unsupported new information. Model accepted the whole response, describing the caveat as reasonable restatement. This exposes recommendation-versus-evidential-support ambiguity in whole-response NLI; keep the human-label disagreement rather than remove the example or rewrite gold.
- Case15675, source15533: corpus has no annotated hallucination spans. Model rejected the response because it read a source's hygiene possibility as weaker than the response's contributory-cause wording. This is a stricter causal-strength reading than the public binary label. Preserve both readings and do not declare the corpus or model infallible.

No prompt was tuned to these outcomes and no sealed example was rerun. These examples are now development-exposed. This binary diagnostic does not fulfill the four-class evaluator or company-level quality gate. Next test must address date/identity scope and proposition decomposition separately, with cases fixed before predictions and no claim of human gold for synthetic labels.

### Accounting and regressions

Latest ledger prefix is preserved in shared_budget_progress_20261202_public_nli.json. Pending private-report runner now binds revisionV5 and binding005, preserving original V3 method/data and the consent requirement;12 evaluator calls remain reserved in allocation. No private report was read or sent by this calibration. The report transfer approval file remains absent; that action remains unexecuted following automatic approval rejection.

Full offline suite:1394 tests run,0 failures,0 errors,2 skipped. Includes11 public-calibration tests and10 campaign tests, with a new24-call checkpoint rollback and remaining12-call allowance check. No team repository or main changes, no Y changes, no training.
