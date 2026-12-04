# Ragas decomposition/evidence-judgment separation

The mixed-claim live fixture returned a nominal1.0 score, but root review rejected it: decomposition had rewritten two original propositions into3assessment/meta paragraphs; NLI judged those assessments instead of original claims. Immutable raw outputs/hashes retained in ragas_mixed_claim_result_20261124.json. Not an evaluator success or accuracy result.

Actual Claude implemented local purpose-specific binding and updated tests in139.394seconds,exit0,no retry. Decomposition now sees only question/answer, extraction instruction and original Ragas few-shot example; no evidence/company mandate. Historical source checks still happen before dispatch. NLI retains cited historical evidence. Codex independently AST-verified copied example against pinned source. This restores stage roles,not a guarantee extraction is semantically faithful.

21Ragas tests,full710tests707pass3skip. New-code bounded development regression protocol committed before execution; uses the previous failing fixture, so it is explicitly not an unseen holdout. No label changes or training.

## Executed new-code regression

RAGAS-STAGE-SEPARATION-20261124-001 completed once in14.764s,2CLIprocesses,0HTTP. Raw outputs retained. Decomposition returned two original propositions; NLI assigned1to SDK identification and0to the intentionally unsupported100payingcustomers claim. Root review matched this specific developer fixture. Prior invalid1.0 run is unchanged. No general accuracy,independent gold or investment-quality claim.
