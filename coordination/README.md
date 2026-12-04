# `coordination/` — evaluation protocols and run records

Back to the [reading guide](../README.md#start-here--閱讀指南).

This folder is the audit trail for evaluating the research workflow. It holds rules that were frozen **before** results were seen, the case splits, hashes, and receipts of what actually ran. It holds no raw source text and no credentials.

| Folder | Contents | Start with |
|---|---|---|
| [`quality_20261130/`](quality_20261130/README_ZH.md) | Analysis-quality acceptance: frozen protocols, development and held-out case split, reference preparation, run results and budget receipts | `README_ZH.md` (in Chinese), then `protocol.json`; current status in `HANDOVER_20261203_CURRENT.md` |
| `workflow_2026MMDD/` | Day-by-day workflow coordination notes | Newest date |

## How to read the files

- `protocol*.json` with a matching `*_freeze.json`: rules fixed before execution. The freeze file holds a hash; editing the protocol breaks the match, so changes get a new protocol ID.
- `case_manifest.json`: which companies are development cases and which are held-out. Held-out cases are never used to tune the workflow.
- `*_result_*.json`, `*_validation_*.json`: what a run or check actually produced, including failures. Failures are kept, not deleted.
- `shared_budget_progress_*.json`: model-call and source-request counts against the frozen caps.
- `HANDOVER_*.md`, `REVIEW_ASSIGNMENTS_*.md`: plain-language status and what is waiting for an independent reviewer.

Current state (2026-12-03): tooling is verified, independent review is pending, and the analysis-quality gate has **not passed**.
