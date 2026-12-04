# Workflow screen correction and external-reference expansion — 2026-11-26

Actual local Claude identified a reachable optional-screen inconsistency: MORE_DILIGENCE with no essential gaps skipped deliberation but ended EVIDENCE_REVIEW_COMPLETE. Codex reproduced it before changing code. Claude implemented an explicit PROGRESSIVE_SCREEN_MISSING_GAPS stop; Codex added runner persistence checks. Evidence and raw private assessment survive, no new factual question or fallback is manufactured. Default remains full committee. Full local readiness: 1,014 tests, 1,011 passed, 3 skipped; all six stages passed. Both GitHub readiness checks for3baaeb4 passed.

The earlier posthoc source-support check stopped on its sixth CLI attempt; it is retained as incomplete, not retried or scored in aggregate. A read-only Claude review found no demonstrated checker defect. A separate regression confirms a later-batch backend stop keeps earlier trace without returning a complete argument score.

## External evaluator reference task

The original three SNLI cases shared one premise. A fresh selection rule was written before downloading one bounded100-row test response: exclude that premise; scan rows in order, take the first two eligible labels0/1/2 with globally unique premises. This selected rows3,6,9,12,15,19. Data and label definitions come from [Stanford NLP's SNLI dataset](https://huggingface.co/datasets/stanfordnlp/snli), CC-BY-SA4.0, described by [Bowman et al.,2015](https://aclanthology.org/D15-1075/). The rows endpoint was not revision-pinned; exact capture/case hashes are retained. Raw source data and prompts remain private scratch artifacts.

Claude prepared the test harness; Codex added full per-row receipts, clarified external-human-reference versus company gold, and tested both success and stop paths entirely with fakes. Protocol9e15bc7 fixed code/case/harness hashes, six cases,18CLI attempts,360analysis seconds and no source HTTP during evaluation. No reference label is passed to the model. The separate reference-task timestamp denotes dataset capture, not a change to the company's historical cutoff.

All six completed in64.620seconds with12CLI attempts. Five matched the supplied binary reference; confusion counts:1true positive,4true negatives,0false positives,1false negative. Constant not-entailed would match4of6; no statistical-superiority claim follows. The mismatch was row12: human annotation accepts a vehicle splashing while crossing a river, whereas the checker required explicit textual support for splashing. The result is preserved, not relabelled, removed, resampled or rerun. This illustrates inference-scope sensitivity; it does not prove the reference wrong, the checker reliable, or a prompt defect requiring a fix.

SNLI is a known public image-caption dataset. These six selected cases are not an unseen holdout, representative benchmark, startup fact review or investment-quality evaluation. Agreement is recorded for this sample only. No training, Y change, new credentials, pricing-route change, public/team-repository edit or background scheduler occurred.

Receipts: data/metadata/workflow_20261121/progressive_missing_gaps_validation_20261126.json, posthoc_argument_support_result_20261126.json, external_nli_expansion_protocol_20261126.json and external_nli_expansion_result_20261126.json.
