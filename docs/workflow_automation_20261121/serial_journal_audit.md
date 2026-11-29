# Serial capture journal audit — November 29, 2026

The equal-allowance usage auditor previously matched event IDs without validating causal ordering. Three malformed fixtures demonstrated that it accepted a terminal before its dispatch, overlapping starts despite a serialized backend, or a terminal paired to a different current attempt. The corrected auditor requires alternating dispatch/terminal rows and matching current attempt identities. These checks follow ClaudeCliBackend's existing lock contract; they do not authenticate execution or billing independently.

Four new regression tests cover these defects and a positive control: two distinct recorded attempts may have identical prompts and output bytes. Identical content alone does not establish duplicate execution and must not silently remove a call from counter totals. All19focused audit tests pass. The previously saved12-call real-case capture was checked offline again; counters, failed-arm retention and unknown baseline usage are unchanged. No company analysis was rerun.

Claude performed one bounded no-tool review of the two already-public audit files in27.255seconds. Neither returned finding was adopted: the first explicitly withdrew itself as unsupported; the second suggested deduplicating byte-identical captures, which is not justified by content equality. The causal-order defects were separately found and reproduced by Codex. Reviewer output is advisory, not proof of correctness.

Final private profile:1,248tests/1,245passed/3skipped/sixstages. Shared profile:1,018tests/1,017passed/1skipped/fivestages. Test validation does not establish evaluator or investment accuracy. Composite Y remains164/240, financing153/240, UNKNOWN76; no labels changed and no training ran. Original reports and failed-run artifacts remain intact.

## Saved review file robustness

A separate no-tool Claude review of the already-public final decision-gate files timed out after46.341seconds; no verdict or approval was received and it was not retried. Local inspection independently found an error-handling defect in saved review import: decoderRecursionError could escape instead of returning the standard invalid-input response.10,000-level proposal/review fixtures reproduced the crash. The saved-review boundary now normalizes it to INVALID_SAVED_REVIEW_INPUT and CLIexit2 before writing a review artifact, retaining original source files. This is decoder-error handling, not a universal depth-limit assertion or a new investment acceptance rule. Two regression tests pass, with12focused saved-review tests in total.

Final validation after this source change: private1,250tests/1,247passed/3skipped/sixstages; shared1,020/1,019passed/1skipped/fivestages. On November29 there were2new Claude CLI attempts (one advisory review returned, one timed out) and1new source-index request (HTTP502,unknown availability retained). No new company-analysis comparison, company outcome, training, or main-branch merge.

### Retained CI portability failure

The first team audit run after the decoder fix (commit da892eb, run46263983046, job141349701070) failed: its decoder accepted the deeply nested review JSON, contrary to the test's assumed nesting threshold. The separate shared verification passed. This was a nonportable regression test, not evidence that every parser has the same limit. The corrected test now simulates RecursionError only while decoding the supplied review, leaving plan/proposal decoding intact, and verifies the exact public error-response/no-output contract. Production validation is unchanged by this test correction; the original failed CI run is retained.

### Final named code/test CI receipts

After the portable test correction, private commit713b1c7 passed run46264242357. Team commitc793069 passed both shared verification46264250914 and runtime/funding audit46264250873. The earlier failure46263983046 remains in the record. These receipts refer to named code/test commits; this later documentation addition does not assert that future commits or environments have been checked.
