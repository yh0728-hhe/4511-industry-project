# `results/` — verified outputs and reviewed candidates

Back to the [reading guide](../README.md#start-here--閱讀指南).

| Folder | Meaning | Can it be cited? |
|---|---|---|
| [`verified/funding_y_v1/`](verified/funding_y_v1/) | Funding Y v1: 240 companies, 53 confirmed positive, 187 UNKNOWN; `manifest.json` lists sources, limits and hashes | Yes, with the limits in its manifest |
| [`candidates/`](candidates/) | Reviewed candidates (source-grace Funding Y, outcome coverage) that have not passed every verification step | Only as candidates |

Limits recorded in the v1 manifest: missing is not zero; confirmed positives only, no verified negatives; Form D is supplementary, not primary ground truth; not suitable for ordinary binary accuracy. For the latest composite coverage see [`../data/team_snapshot_20261118/`](../data/team_snapshot_20261118/README.md).

Note: `results/` is listed in `.gitignore` so that local run traces and spend journals are not shared by accident; files here were added on purpose.
