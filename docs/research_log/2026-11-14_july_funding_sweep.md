# July-ending Funding Y systematic search — final reviewed checkpoint

## Result

User-approved composite Funding Y **108/240=45.0%**, **132 UNKNOWN**, **0 verified negatives**. Before this sweep107/240=44.5833%. New accepted company: **Arini**. Non-SEC disclosure-positive107;SEC-first-sale-positive12;overlap11;union108.

Non-SEC sources are eligible April5,2024–July4,2026. SEC issuer first sale remains April5,2024–April4,2026. No proof of an April4 closing required for non-SEC late disclosure. No date subtraction. Candidate is not a frozen v2; original baseline and verified data remain intact.

## What actually ran

Three sequential Claude subscription CLI workers completed normally November14 05:37:49–06:00:21UTC (00:37:49–01:00:21 America/Port-au-Prince). Assigned45+45+43=133 distinct entry-UNKNOWN companies. Actual unique tool traces: **152 WebSearch**, **38 WebFetch attempts**; requests are not successful-body counts. Root supplemented3 search queries and8 public HTTP GETs,all8 HTTP200. Hatchet's missing dedicated worker query was completed by root;Nuanced's punctuation mismatch manually reconciled. All133 now have an actual targeted query on record.

Root audited and rebuilt the133-row ledger. Worker CSVs had6/8/16 malformed rows; raw field narratives are retained as unadjudicated structured JSON inside valid CSV rather than silently interpreting shifted columns. Worker self-reported call totals and assertions of primary/independent sources are superseded by actual invocation audits and root decisions. Raw HTML/full CLI traces stay outsideGit.

## Evidence decisions

- **Arini accepted:** Caplight public fundraising-round table lists Early Funding May11,2026, separate from secondary-pricing section. arini.ai domain,dental-AI product and founderAbdulJamjoom match officialYC. Amount is hidden; not required for event-existence Y. Provider's reported financing date retained; no exact closing or original first-publication assertion. Receipt hashes and approval versioned.
- **Focal rejected wrong entity:** $5M advisor-software news names Connell/JerryBai/ClayStupi. Our focalml.com YC/video company founders are RobertCunningham/FelixWang.
- **Agentic Labs held:** Signalbase's linked underlying TechNode source does not mention AgenticLabs,$125K orGlide. Root read both. Hold is source mismatch,not lack of closing-date proof.
- **Octolane held:** existing cumulative/round reconciliation conflict remains; extending upper cutoff does not resolve it.
- **Opencall held:** dated aggregator$6M story and earlier provider attribution conflict; retained for source/event reconciliation,not silently equated to a new round. No additional closing-date requirement introduced.
- **DGI Apparel held:** conflicting provider dates2025-02-26 versus cached sole-round2024-04-03. Closure status is not a financing-negative label.
- Other third-batch leads include namesakesPolar/RELAI,unresolvedResonance identity,SPV-onlyZep record. None added. Acquired status itself is not grounds to exclude a financing event.

## Validation and limits

201 funding tests:199pass,2optional-cache skips. Rebuild byte-identical. All133 searched in this bounded pass; selected original pages reviewed,not all133 source histories exhaustively read. Search completion is not funding-outcome coverage. No unknown-to-negative conversion. No OpenAI API/authenticated data API calls or purchases. Research stopped after checkpoint; no auto-restart scheduled.

## Next Exact Task

Resolve the explicit source/event conflicts in root_evidence_decisions.json and per-company pending gaps in systematic_company_ledger.csv; prioritize genuine original issuer/investor disclosures and missing sources. Do not repeat133 generic searches or claim90% achievable without evidence. For reporting,use108/24045.0%,and distinguish133/133 search-step completion from funding coverage.

Reproduce:python -m src.funding.build_source_grace_y
Output:results/candidates/funding_y_source_grace_v1/
Audit:data/metadata/y_july_sweep_20261114/systematic_sweep_manifest.json
