# Terminal capture audit hardening — 2026-11-28

The offline equal-allowance auditor now rejects unrecognized terminal dispatch statuses and invalid output formats even when a call failed. Previously both could be accepted; two regression tests reproduced these gaps before the fix. All 15 focused audit tests pass. Existing captured real-case counters were checked again offline without launching models or fetching sources, retaining the failed analyst arm and unknown usage.

A separate Claude call reused the pinned Ragas NLI instruction on two correlated engineering-history statements after an observed report wording error. It distinguished an existing guard plus a new regression from a newly introduced guard, agreeing with public Git history. This targeted development diagnostic is not a held-out benchmark, independent company reference, or evaluator accuracy estimate. No production evaluator prompt changed.

Private full profile: 1,244 tests, 1,241 passed, 3 skipped, six stages. Shared profile is checked separately; the initial use of the private readiness command in the shared checkout failed because private funding suites are absent. That failed run is retained rather than counted as success.

No Y edits, training, paid API runs, or main-branch merges. Local subscription CLI billing and remaining quota remain unknown.

Final shared profile: 1,014 tests, 1,013 passed, 1 skipped; all five shared stages passed using scripts/verify_shared_workflow.py (shared-terminal-audit-20261128-014).
