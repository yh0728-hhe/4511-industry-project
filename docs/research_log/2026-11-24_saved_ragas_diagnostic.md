# Saved rationale Ragas diagnostic: failed live check retained

Protocol SAVED-RAGAS-20261124-001 was committed in a7ad702 before execution. The two-call real check completed in48.434seconds,zeroHTTP,then stopped on FAITHFULNESS_VERDICT_STATEMENT_MISMATCH. No score was accepted, no retry, old plan/result hashes unchanged. CLI transport reported both calls succeeded, which is distinct from semantic adapter acceptance. No evaluator accuracy measured.

Original decoded stage outputs were not saved by the checker, only transport/input hashes and failure reason. The precise reason for differing statement strings cannot be recovered from those journals. Do not claim paraphrase was established. We now retain both typed outputs before validation and export them on future saved-check failures; no fabricated reconstruction of the old outputs.

The adapter now explicitly instructs NLI to copy every original statement word-for-word. This instruction is separately hashed; the original upstream Ragas instructions remain unchanged. Regression verifies that mismatched output is retained and rejected with no repair or retry. This is an offline fix, not a new live success.

20focused Ragas tests plus11saved-interface tests pass; full690tests687pass3skip. Original real experiment remains sealed. No Y/training/newAPI changes. Actual Claude partial implementation/timed-out task attribution is in saved_ragas_adapter_20261124.json; Codex completed this correction.

Next engineering work remains Ragas saved-output diagnostics into workflow and research-agent adaptation. Independent human annotations are not an engineering prerequisite. Goal UI retains earlier blocked status; user explicitly instructed work to continue and implementation has continued.
