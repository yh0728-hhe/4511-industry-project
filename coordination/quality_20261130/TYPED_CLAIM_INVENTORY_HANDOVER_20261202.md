# Exhaustive typed report inventory integration

## Problem and implemented behavior

Existing report review inventories whole textual fields, including essential-gap questions and next-check recommendations. Such an inventory is exhaustive but is not a set of atomic factual assertions; counting all fields in a factual-support denominator would misstate the frozen protocol's metric.

New typed_claim_inventory.py builds a hash-bound packet from the existing exhaustive final-field inventory. Supplied annotations must partition every field in order, without omitted, overlapping or rewritten characters. Offsets use Python Unicode code points, not bytes or UTF-16 offsets. Whitespace must remain attached to a nonblank span. Kinds: FACTUAL_ASSERTION, INFERENCE, QUESTION, RECOMMENDATION, QUALIFIED_UNKNOWN. A factual span requires SUPPORTED/NOT_SUPPORTED/CONTRADICTED/UNRESOLVED; unresolved facts remain in the denominator. Other kinds must have verdict=null and are counted separately. Supported facts require a citation drawn from that field's allowed admitted facts. This checks citation membership, not whether the source entails the text.

The saved_analysis_review command now exports typed_review_packet for syntactically valid original reports, and accepts --typed-review for separate diagnostic annotations. It writes typed_review_summary but does not use that summary to release a decision. Existing conditional legacy review behavior is preserved; this does not establish independent semantic truth or quality acceptance. Reviewer identity is a supplied string, not authentication. Exhaustive character coverage does not establish correct classification or atomicity; the output explicitly reports both as unverified. A malicious or mistaken classifier could label a factual assertion as a question; that requires separate semantic auditing, not a hash check.

## Verification and actual local export

Seven typed-inventory tests and fourteen saved-report review tests pass, covering nonfacts outside the factual denominator, unresolved factual units, missing/overlapping/rewritten spans, illegal citation scope, Unicode offsets, missing typed fields, no output on failure, and no decision release from typed annotations. Full offline suite:1403 run,0 failures,0 errors,2 skipped.

A read-only export of the original saved Resonance comparison was performed locally after verifying its original report SHA256. Committee output remains rejected for the previously preserved invalid original format; no repair or replay. The baseline exports nine fields (rationale and eight essential-gap fields) with classification still blank and support rate null. Export receipt: typed_report_inventory_validation_20261202.json; ignored local packets: results/scratch/workflow_20261130/typed_report_export_20261202_001/. No private report text was sent to a provider or committed. Model0,sourceHTTP0,Y unchanged.

The prior public binary NLI result remains a result for its frozen version. Its NLI/native-binding/prompt/CLI component hashes are unchanged by this integration; this is not a new calibration or extension to typed classification. Changes to saved_analysis_review intentionally invalidate a matching full-code frozen binding that included that file; rebind an authorized future method before dispatch, never weaken a hash check. Private-report transfer remains pending following the earlier automatic approval rejection.

## Remaining work

No automatic span classifier or independent audit has run. No atomic recall, four-class evaluator reliability, date/identity critical-error result, report support rate, or startup quality pass is established. A future bounded annotation/audit method must bind original text, sources, source-time/entity scope and the new schema before inference, preserve conflicting classifications, and keep recommendation/inference counts out of factual support. Use fresh cases for independent retesting; do not rerun sealed reports or expand paid budget.
