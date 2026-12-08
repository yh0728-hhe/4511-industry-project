# 4511 Industry Project — Startup Data Inventory

## Start here / 閱讀指南

**What this project is.** A historical backtest of Y Combinator Winter 2024 (W24): an AI-assisted research workflow is asked, as of Demo Day (cutoff **2024-04-04**), to assess each startup using only evidence available before that date, and its output is later compared with what happened in the following 24 months. The workflow is a **prototype under test**: the analysis-quality gate has **not passed**, and nothing here is an investment-accuracy claim.

**Current status (2026-12-03).** Latest report: [`docs/updates/2026-12-03-bilingual-progress/report.html`](docs/updates/2026-12-03-bilingual-progress/report.html). The dated sections further down this page are an append-only history; the newest summary is always the latest entry in [`docs/updates/`](docs/updates/README.md).

### Where to find things / 檔案在哪裡

| I want to… | Go to | Open first |
|---|---|---|
| Read the latest progress report | [`docs/updates/`](docs/updates/README.md) | `2026-12-03-bilingual-progress/report.html` |
| Get the outcome dataset (Y) | [`data/`](data/README.md) | `team_snapshot_20261118/composite_y.csv` (latest reviewed), [`results/verified/funding_y_v1/`](results/README.md) (frozen verified baseline) |
| Get the input data (W24 cohort, crosswalks) | [`data/processed/`](data/README.md) | `w24_spreadsheet_2024-03-25.csv` |
| Understand the method and decisions | [`docs/research_log/`](docs/README.md) | `2026-10-29_w24_backtest_design.md` |
| Read or run the code | [`src/`](src/README.md), [`scripts/`](scripts/README.md) | `src/README.md` |
| Check how the analysis is evaluated | [`coordination/`](coordination/README.md) | `quality_20261130/README_ZH.md`, `protocol.json` |
| Run the tests | [`tests/`](tests/README.md) | see the command below |

### Folder layout / 資料夾結構

| Folder | Contents | Rule |
|---|---|---|
| `docs/` | Reports, research logs, design notes | Dated files are never overwritten; a new decision gets a new dated file |
| `data/` | Input tables and dated outcome snapshots | Snapshots are frozen by date; check each folder's README for caveats |
| `results/` | Verified outputs (`verified/`) and reviewed candidates (`candidates/`) | Only `verified/` may be cited as checked |
| `src/` | Pipeline and workflow code | No credentials are read anywhere in `src/` |
| `scripts/` | Command-line entry points that run code in `src/` | Dated script names belong to one recorded run |
| `tests/` | Offline unit and integration tests | No network or paid model calls |
| `coordination/` | Evaluation protocols, case splits, hashes and run receipts | Frozen files carry a `*_freeze.json` hash; do not edit them |
| `experiments/` | Offline fixtures and exploratory runs | Not cited as results |

### Naming and reading rules / 命名與閱讀規則

- **Dates.** `YYYY-MM-DD` or `YYYYMMDD` in a file or folder name is the day it was produced. The newest date is the current version; older ones are kept for the record.
- **UNKNOWN is not zero.** Missing outcome evidence is never a negative label. There are no verified financing negatives.
- **Two funding dimensions stay separate:** public disclosure and SEC Form D filings are reported separately, never merged into one coverage number.
- **Cutoff.** Anything the research workflow reads must have been available by 2024-04-04. Outcome data (Y) is never shown to the workflow.
- **Tests prove wiring, not judgment.** Passing tests show mechanics and safeguards work; they say nothing about analysis quality.

### Run the tests / 執行測試

```
python -m unittest discover -s tests -p "test_*.py"
```

Python 3.11+; standard library only for the offline suite. On 2026-12-03 this branch ran 1580 tests with 0 failures and 9 optional skips.

## Latest update — November 19, 2026

The bounded historical research backend now performs metered model-selected link
navigation behind the existing temporal/identity gateway. **142 offline tests
pass**; this verifies wiring and guards, not model quality. The separate Adagy
Robotics smoke plan is saved; the user deferred paid execution this week.

The strict public-disclosure **candidate is 103/240 (42.92%)**, including one new
dated investor disclosure. All **13 original provider-round dates remain
undetermined**. Issuer SEC evidence remains separate; verified financing negatives
remain zero. PR #3's 164/240 composite observations use a different definition and
are not substituted into strict funding coverage.

- [This week's report / 本週進度](docs/updates/2026-11-19-weekly-progress.md)
- [中文圖表週報：7張圖、完整分析與PDF下載](docs/updates/2026-11-19-visual-report/README.md)
- [Funding date audit and candidate](data/weekly_audit_20261119/README.md)
- [Metered research backend](docs/architecture/metered_research_backend.md)
- [Separate smoke-test plan and limits](docs/experiments/2026-11-19_smoke_plan.md)

## Previous update — November 11, 2026

Agent v0.1 now includes **nine actor/module specifications and seven research-role briefs**. The critic-to-evidence-review handoff and prompt-aware cache versioning are implemented.

**Validation:** 104 offline tests; 103 passed and one skipped. The autonomous specialist research loop remains under development. No new live investment backtest is claimed.

- [Agent design and implementation status](docs/architecture/agents_v0/README.md)
- [English / Traditional Chinese meeting report](docs/updates/2026-11-11-meeting/report.html)
- [Shared financing-outcome snapshot](data/team_snapshot_20261111/README.md)

The original data inventory and earlier project updates are retained below for reference.

---

**Recommendation: use the historical Crunchbase data to prepare an initial baseline, and use YC company profiles to test research agents.**

The files below were downloaded in the local research workspace on **October 21, 2026**. Their row counts, columns, and file hashes were checked again on **October 22, 2026**. They are candidate research data; no model has been trained or evaluated using them.

## Data found and available to download

| Dataset | Verified count | Contents and potential use | Direct download |
| --- | ---: | --- | --- |
| Crunchbase company profiles | **66,368 companies** | Names, websites, industries, countries, founding dates, total funding, and `operating` / `acquired` / `closed` / `ipo` status. Useful for exploring coverage and defining a historical company cohort. | [companies.csv](https://raw.githubusercontent.com/notpeter/crunchbase-data/master/companies.csv) |
| Crunchbase funding rounds | **114,949 records** | Funding dates, types, round codes, and amounts. Useful for constructing recorded funding sequences and potential labels such as whether a company subsequently raises Series A. | [rounds.csv](https://raw.githubusercontent.com/notpeter/crunchbase-data/master/rounds.csv) |
| Crunchbase acquisitions | **18,968 records** | Acquired companies, buyers, acquisition dates, and some transaction prices. Useful for identifying recorded acquisition events. | [acquisitions.csv](https://raw.githubusercontent.com/notpeter/crunchbase-data/master/acquisitions.csv) |
| YC company directory | **6,320 companies** | Company descriptions, websites, industries, YC batches, team sizes, and current status. Useful for testing company research, evidence collection, and evidence organization. | [companies.json](https://yc-oss.github.io/api/companies/all.json) |

Counts refer to the downloaded snapshots, not guaranteed live counts. The YC endpoint changes over time. Company and event counts overlap and **must not be added together as a total number of startups**.

The raw datasets remain in the local research workspace under `data_sources/2026-10-21/`. This repository contains the inventory and audit metadata, with links to the original downloads. See the [data manifest](docs/data_manifest.json) for all six files' source URLs, exact columns, row counts, byte sizes, SHA-256 hashes, and missing-value counts.

## Three limits that matter before modeling

1. **Crunchbase ends at December 4, 2015.** These files are an unofficial CSV conversion of a historical export, suitable for initial historical exploration rather than a description of today's startup market. The [source repository](https://github.com/notpeter/crunchbase-data) states **CC BY-NC 4.0**. Permission for the intended Golden Gate project use still needs confirmation; public download availability does not establish that permission.

2. **YC is a current community mirror, not a historical funding database.** The [YC community API](https://github.com/yc-oss/api) is not an official YC API and does not provide a complete sequence of historical funding events in this file. Today's company descriptions, team sizes, and status cannot automatically be used as inputs for past investment decisions. Reuse terms have not been established in this inspection.

3. **Company status is not investment return.** `operating` does not mean failure, and `acquired` does not establish a profitable investment. Before backtesting, define the decision date and follow-up period. Exclude information that became available after the decision date, including later funding totals or status. Missing follow-up should remain unknown rather than automatically becoming a failure label.

## How the data can be connected

- Use `companies.permalink` to match `rounds.company_permalink` and `acquisitions.company_permalink`; company names are not reliable unique identifiers.
- Funding and acquisition tables contain event rows, so a company may appear more than once. Check matching coverage and repeated identifiers. Aggregate events for the chosen decision date before combining the tables into a company-level analysis.
- YC uses separate company IDs. Any matching between YC and Crunchbase needs a verified company or domain mapping.
- Event dates help separate earlier records from later outcomes, but do not by themselves prove that every field was known at the decision date.

The audit also found **19,990 funding records with no raised amount** and **13,956 acquisition records with no price amount**. Blank amounts mean unknown, not zero. The company table contains **12,785 `-` values in `funding_total_usd`**, which also need explicit missing-value handling.

## Optional supplementary data

| Source | What is available | Appropriate use and limitation |
| --- | --- | --- |
| [SEC Form D datasets](https://www.sec.gov/data-research/sec-markets-data/form-d-data-sets) | Located, **not yet downloaded or matched**. Dated US exempt-offering filings. | Potential supplementary fundraising evidence. These filings do not cover all venture funding and are not direct Series A or investment-success labels. |
| [YC Bench](https://github.com/benstaf/ycbench) | Two downloaded CSVs: **198 company rows** and **184 score rows**. | Optional short-term traction or visibility comparison. Match domains and inspect unmatched records before use. These proxy scores are not suitable as the main investment-success label; reuse terms remain unverified. |

YC Bench direct downloads:

- [Company list — yc_w26_startups.csv](https://raw.githubusercontent.com/benstaf/ycbench/main/yc_w26_startups.csv)
- [Score table — yc_w26_pre_demo_scores.csv](https://raw.githubusercontent.com/benstaf/ycbench/main/yc_w26_pre_demo_scores.csv)

The six inspected files are the four main files above plus these two YC Bench files. The YC Bench README reports 196 companies; the counts shown here come from the downloaded files.

## File downloads versus API access

| Source | Access method |
| --- | --- |
| Crunchbase 2015 export | Static CSV downloads; no API key used. |
| YC company directory | Public JSON API; retrieved successfully without an API key. |
| YC Bench | Static GitHub CSV downloads; no API key used. |
| Official Crunchbase API | Separate licensed access requiring provisioned credentials. The offered access has **not yet been tested or used** for these downloads. |

Before relying on the offered [official Crunchbase API](https://data.crunchbase.com/docs/using-the-api), confirm available fields, request quotas, access expiry, permitted use, and whether historical snapshots are included. Having an API key does not establish that the data available at a past investment decision can be reconstructed.

## Decisions needed before building the model

Agree on the company cohort, outcome definition, decision date, and observation period. Define how research quality will be assessed, including support for claims, source citations, and identification of missing evidence. Then prepare a small joined sample, review its coverage and missingness, and validate the offered API access.

The inspected files do not provide verified revenue, retention, churn, customer acquisition cost, customer concentration, or pitch-deck information. Those would require additional dated company evidence or authorized project materials.

## Project updates

### 2026-10-29 — W24 Demo Day Backtest Design

The project has moved from the initial data inventory above toward a **historical investment-decision backtest**: simulating an external VC deciding, at YC Winter 2024 Demo Day (**2024-04-03 / 04**), whether to invest in each W24 startup, and comparing those decisions against outcomes 24 months later.

The data inventory in this README remains the record of the 2026-10-21/22 stage and is unchanged.

Full design: [`docs/research_log/2026-10-29_w24_backtest_design.md`](docs/research_log/2026-10-29_w24_backtest_design.md)

In brief:

- **Decision point** is Demo Day, not founding date, YC entry, or the first available `yc-oss` snapshot.
- **Primary cohort** is the 240 companies in the dated 2024-03-25 W24 spreadsheet, chosen because it is clearly dated *before* Demo Day. 240 is not a claim about official attendance — four sources report four different W24 universe sizes.
- **Eligibility and evidence coverage are kept separate.** Failing to recover a historical page does not show that a company was absent from W24.
- **`Y` is not yet collapsed to success/failure.** Survival, follow-on financing, acquisition, team growth, and evidence quality are preserved separately.
- The system may output **`INVEST` / `PASS` / `MORE DD`**, where `MORE DD` means the evidence is insufficient rather than forcing a binary call.
- The **stopping rule is still unresolved** and is not presented as settled.

Pipeline code is under [`src/`](src/README.md); derived tables and their cautions are under [`data/`](data/metadata/w24_backtest_datasets.md).

Future major methodological changes should get their own dated research-log file rather than overwriting this one.

### 2026-10-29 — Raw 24-month outcome dataset and Y methodology decisions

Y has been recorded for the 240-company cohort as **raw, separate dimensions**, with no success/failure label and no weighted score. Survival (95.0% resolved at the endpoint) and team growth (97.1%) are usable; acquisition is kept as an event only, since no acquirer or transaction amount is public for any company in the cohort; follow-on funding is held at `PENDING_BETTER_DATA_SOURCE` because SEC Form D recall on this cohort is only 4.6%.

The 24-month horizon stays 2024-04-04 → 2026-04-04. It is not observable directly: yc-oss stopped updating for 86 days across the cutoff, so 8 companies are carried as an explicit `ENDPOINT_UNCERTAIN` set rather than resolved by assumption.

Coverage and quality: [`docs/research_log/2026-10-29_raw_outcome_coverage.md`](docs/research_log/2026-10-29_raw_outcome_coverage.md)
Sponsor update (open the file locally to view it rendered): [`docs/updates/W24_Historical_Backtest_Update.html`](docs/updates/W24_Historical_Backtest_Update.html)
Decisions, corrections and uncertainty sets: [`docs/research_log/2026-10-29_y_methodology_decisions.md`](docs/research_log/2026-10-29_y_methodology_decisions.md)

### 2026-12-03 — Code, verified Funding Y and December 3 report synced from the private development repo

- **Report:** [`docs/updates/2026-12-03-bilingual-progress/report.html`](docs/updates/2026-12-03-bilingual-progress/report.html) (English with Traditional Chinese). The quality gate and the product-acceptance gate are both **not passed**; this is a prototype under test.
- **Dataset:** [`results/verified/funding_y_v1/`](results/verified/funding_y_v1/) — 240 companies, 53 confirmed positive, 187 UNKNOWN. UNKNOWN is not zero, and there are no verified negatives. The 2026-11-18 composite-Y snapshot in `data/team_snapshot_20261118/` is unchanged.
- **Code:** `src/`, `tests/` and `scripts/` updated to the private development branch, including the quality-acceptance tools (shared budget ledger, binding checks, reviewer packets). Offline suite on this branch: 1580 run, 0 failures, 9 optional skips. The tests check mechanics and safeguards; they are not evidence of analysis quality.
- **Evaluation records:** `coordination/quality_20261130/` holds frozen protocols, case splits, hashes and receipts. Raw source text, billing records and personal speaking notes are not included.

### 2026-12-08 — MCP 0.1.18 install link

Live research MCP 0.1.18 (screening-analyst output: INVEST/PASS lean with confidence, cited reasons, founder questions) is in [`mcp_release/0.1.18/`](mcp_release/0.1.18/README.md) on branch `mcp-install-0.1.18`. Install by pasting one sentence into Claude; see that folder's README. Accuracy: validated only for follow-on funding (y2) ranking, see `ACCURACY_RESULT_20261207.md`; Series A not validated; not investment advice.

### 2026-12-08 — MCP 0.1.19 (replaces 0.1.18)

Install link: `https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.19/INSTALL_FOR_AGENT.md`. Fixes company-rename detection (always reads the company's own YC profile first) and number-check false alarms. See [`mcp_release/0.1.19/`](mcp_release/0.1.19/README.md).
