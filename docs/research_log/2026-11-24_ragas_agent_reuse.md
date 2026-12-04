# Ragas faithfulness adapter

User clarified reuse-by-role, not DIALECTIC-only. Actual Claude CLI completed the two-file adapter task in147.926s,exit0,no retry. Codex reviewed and added JSON input boundaries and complete source/context hashes plus2tests. Two upstream instruction strings AST-compared exactly to pinned Ragas commit8c63f10d500c44efbf24fdb9e2920de2104c321c; Apache2license retained. Other adapter code is project-specific, not a claim to run the unmodified Ragas framework.

Optional RagasFaithfulnessChecker uses the existing injected/metered backend for statement decomposition and evidence-entailment judgment. Only cited historical facts reach either stage. Invalid/missing/duplicate judgments stop; no extra API client/retry. Automatic diagnostic score is not an investment decision, independent truth certificate or human review annotation. Existing final acceptance is unchanged.

19focusedtests pass. Full readiness678tests675pass3skip,all fixed offline pipeline checks pass. No company/evaluator live calls or Y changes; one codingCLI invocation. Tests validate adapter behavior,not evaluator accuracy. No whole-framework installation or training.

Next: connect this optional checker to saved output review before adding it to live research; retain automatic/human review provenance separately. Human annotations are not an engineering prerequisite.
