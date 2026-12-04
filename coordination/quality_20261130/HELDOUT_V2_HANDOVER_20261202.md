# Held-out V2 execution handover

The candidate and original result are frozen separately. See `heldout_v2_result_20261202.json` and `shared_budget_progress_20261202_heldout.json`.

Both selected cases remain in the roster. Resonance: reference2 calls, workflow11 calls/148.364s, baseline1 call/14.159s, identical admitted evidence. Attunement: both actual empty-evidence paths0 calls and MORE_DILIGENCE. No retrieval or Y edits.

NOT_PASSED: zero sufficiently answerable heldout cases (minimum3; Resonance2, Attunement unavailable), no completed atomic support review or recall denominator. No superiority or accuracy asserted.

A real format defect escaped: committee rationale ends in a literal closing rationale tag. Preserve frozen candidate and result. Fix only in a later development commit, with a synthetic regression. Once used to change code, this case is exposed and must not be rerun as fresh holdout.

Actual campaign evaluation calls16; charged18; source HTTP7. Failed Million reservation remains. No unfinished units or reservation violations. Original protocol, cases, frozen candidate and raw outputs not overwritten.

Public calibration provenance checked: ragas_faithfulness/native_support same bytes as old public experiment; agent_prompts/cli_backend differ. Treat calibration transfer as unverified, not a current accuracy estimate.


## Post-run fix

Original frozen candidate is reproducible at commit c353239. Later guard repair rejects trailing unquoted generic closing tags in plain analysis fields. Synthetic native EvidenceReview route and final packet regressions pass; read-only inspection of the original text is rejected by the new guard. No model replay, source HTTP or output overwrite. Full offline suite1339 tests,0 failures/errors,2 skips,47.102s. Old candidate now correctly refuses dispatch against changed code.

Both selected cases have now been reviewed; Resonance directly informed a code change. Do not use them as fresh independent holdout for a subsequent candidate. E08 debugging and E09 retest remain OPEN; source sufficiency and semantic quality were not established.


## CI correction

Linux GitHub run46821983149 failed two old synthetic candidate tests because they assumed Windows-frozen source byte hashes matched Linux checkout bytes. Fix only the test fixture's synthetic protocol baseline to bind its own actual copied files; production freeze/hash behavior remains strict. New LF-checkout and deliberate-drift regression included;14 targeted tests pass. Remote CI for the corrected commit must still be checked. Model/source usage unchanged.
