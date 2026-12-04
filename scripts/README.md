# `scripts/` — command-line entry points

Back to the [reading guide](../README.md#start-here--閱讀指南). Scripts call code in [`../src/`](../src/README.md); the logic and its tests live there.

| Group | Examples | Purpose |
|---|---|---|
| Weekly reporting | `build_weekly_visual_report.py`, `build_weekly_charts.py`, `analyze_weekly_report.py` | Rebuild the weekly charts and report |
| Data checks | `audit_funding_dates.py`, `review_shared_snapshot.py`, `verify_shared_workflow.py` | Validate shared snapshots and workflow records |
| Quality evaluation preparation | `build_quality_review_packet.py`, `prepare_quality_inputs.py` | Build reviewer packets and evaluation inputs offline; no model calls |
| Dated evaluation runs | `run_*_2026MMDD.py`, `run_*_v6.py`, `review_*_v6*.py` | Each belongs to one recorded run in `coordination/quality_20261130/`; kept for reproducibility, not for re-running |
| `experiments/` | `ragtruth_*`, `public_nli_*`, `audit_*_usage.py` | Exploratory evaluation and resource-usage audits |

Some run scripts call a model or fetch archived pages. They require explicit settings and budgets and are not run by the test suite. Do not re-run a dated evaluation script: its frozen protocol counts each attempt.
