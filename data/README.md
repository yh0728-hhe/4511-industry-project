# `data/` — input tables and outcome snapshots

Back to the [reading guide](../README.md#start-here--閱讀指南). Cutoff for anything the research workflow may read: **2024-04-04**. Outcome data (Y) is never given to the workflow.

## Which table to use

| Need | File | Status |
|---|---|---|
| The 240-company W24 cohort (input, dated before Demo Day) | [`processed/w24_spreadsheet_2024-03-25.csv`](processed/w24_spreadsheet_2024-03-25.csv) | Primary cohort |
| Latest outcome coverage (composite Y) | [`team_snapshot_20261118/composite_y.csv`](team_snapshot_20261118/README.md) | Reviewed candidate, 164/240 observed, 76 UNKNOWN |
| Earlier funding snapshot | [`team_snapshot_20261111/`](team_snapshot_20261111/README.md) | Frozen 2026-11-11 snapshot |
| Frozen, verified Funding Y | [`../results/verified/funding_y_v1/`](../results/README.md) | Verified baseline, 53 confirmed positive, 187 UNKNOWN |
| Funding-date review | [`weekly_audit_20261119/`](weekly_audit_20261119/README.md) | Reviewed candidate; contains post-cutoff information, never use as input |

The verified v1 table and the 2026-11-18 composite snapshot measure different things (v1 counts confirmed financing from one benchmarked source set; the composite adds further reviewed financing and status evidence). Read each folder's README before comparing numbers.

## Subfolders

| Folder | Contents |
|---|---|
| `processed/` | Cleaned inputs: cohort spreadsheet, crosswalks, status transitions, raw 24-month outcomes |
| `team_snapshot_YYYYMMDD/` | Dated outcome snapshots shared with the team; each has a README, a manifest with SHA-256 hashes and a validator |
| `weekly_audit_20261119/`, `weekly_smoke_20261119/` | One week's audit and smoke-test plan |
| `metadata/` | Dataset descriptions ([`w24_backtest_datasets.md`](metadata/w24_backtest_datasets.md)), manual evidence and run records |
| `interim/` | Intermediate benchmark tables; raw third-party API caches are not committed |

## Rules

- **UNKNOWN is not zero.** Missing evidence is never a negative or failure label; there are no verified financing negatives.
- **Coverage is not success.** Observed outcomes include shutdowns; the coverage rate is not an investment-success rate.
- Public disclosure and SEC Form D evidence are kept as separate dimensions.
- Snapshots are frozen by date. A change produces a new dated snapshot, not an edit.
