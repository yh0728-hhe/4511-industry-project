# November 28 Workflow Checkpoint

## What actually ran
One frozen-protocol two-arm process experiment (protocol `fb8ec20`, core source `1084898`) compared two arms — `single_analyst` (baseline) then `committee` — under identical caps: 12 CLI calls/arm, 180s/arm, 45s/call, 380s global. Arm order was fixed in advance; this is a single development case, not a heldout or random sample. No source HTTP requests were made during the run; no retries; no unused allowance transfer occurred.

All 12 model-visible contexts across both arms received identical evidence, cutoff, and mandate text, with the selected outcome-label fields checked by the audit absent from input. No claim is made that this data was excluded from pretraining.

## Arm outcomes

| Arm | CLI attempts | Status | Decision/Gate | Observed seconds |
|---|---|---|---|---|
| single_analyst (baseline) | 1 | CLI_PROCESS_TIMEOUT | — | 45.635 |
| committee | 11 | EXECUTED_REVIEW_PENDING | MORE_DILIGENCE / MORE_DILIGENCE | 126.841 |

Total CLI attempts: 12. Parent wall time: 173.384s. Baseline token usage is unknown (never zero, just unrecorded here). Committee provider counters reconciled 11 of 11 calls: 18 uncached input, 8,693 output, 48,748 cache-creation input, 7,579 cache-read input. These are counter categories, not invoice totals or remaining allowance, and do not establish equal token/cost between arms.

The baseline timed out on its only attempt; the committee completed its bounded analysis and requested more diligence. Source-support and judgment quality remain unreviewed. **One failed arm and one completed analysis do not establish a committee quality win.**

## Code validation vs. model quality (kept separate)
- **Code/test validation:** Private suite 1,239/1,242 passed (3 skipped, 6 stages); shared suite 1,011/1,012 passed (1 skipped, 5 stages); 13 partial-usage regressions noted. Private CI at `136cc47` source passed. Team `de81a25` update CI was unchecked when the draft facts were frozen; Codex subsequently verified both team CI jobs passed, alongside private `136cc47` CI. These statements apply to the named commits.
- **Model/judgment quality:** No independent company-quality gold standard exists. No statistical superiority claim can be made for either arm from this single run. The committee's output is a pending diligence gate, not a validated accurate conclusion.

## Identity, provenance, architecture notes
- Company-name matching rule: the full phrase must appear in a single, non-nested title/h1; company-name substrings inside Unicode/underscore words, cross-headline splicing, and malformed nested headings are rejected; valid inline markup is allowed. One previously inspected Danswer capture (2024-02-27, 1,514 characters) reproduced identical source/fact/text hashes on offline replay. Of two real WARC records checked, Danswer passed and AgentHub was held — not a representative sample.
- A bounded local Python source inventory now distinguishes local source hashes from execution/model-weight attestation; an earlier two-repo audit matched 63 core Python files, but current whole-repository or external-environment identity is not claimed.
- A Claude proposal to attach a second specialist loop to the existing discovery-navigation architecture was reviewed and **rejected**, by the existing runtime integration guard; a regression was added, but the guard was not new; no extra `specialist_iterations` CLI option or guard bypass shipped.
- Coverage metrics are unchanged: composite 164/240, financing 153/240, 76 unknown, 0 verified financing negatives. These coverage counts do not measure accuracy, and UNKNOWN is not a financing-negative label; no training or label (Y) updates occurred.

## Limits
One development case, one failed arm, no independent quality gold standard, no statistical quality/efficiency superiority shown, no guarantee of equal actual token/cost between arms. No new autonomous wake-on-reset service or slide deck was created in this phase.

## Next steps
Preserve failed-run artifacts as-is, complete an independent source-support review, and predeclare any broader experiment design before executing it. Do not begin training based on these process results.

## Reference
Workflow progress branch: https://github.com/yh0728-hhe/4511-industry-project/tree/rose/workflow-progress-20261126
Experiment doc: https://github.com/yh0728-hhe/4511-industry-project/blob/rose/workflow-progress-20261126/docs/workflow_automation_20261121/equal_allowance_comparison.md


---
Drafted by Claude from a curated factual packet; Codex checked the numeric records, corrected implementation-status wording and the scope of the label-input claim, and updated the named CI status after the packet was frozen. This project-status check is not independent company-quality adjudication. Raw source passages and model transcripts remain private.
