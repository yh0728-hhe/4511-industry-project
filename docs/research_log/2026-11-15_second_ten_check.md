# Second ten-company check (2026-11-15)

Worker: Claude, built-in browser (no login), web search and page fetches. No Crunchbase, no paid API,
no model call, no purchase. Input: private repo at 4e16c73 (composite 133/240). The task prompt quoted
131/240; the repo already had Preloop admitted, so the starting point here is 133.
Receipts (structured facts only): `data/metadata/outcome_coverage_20261115/second_ten_receipts_20261115.json`.

## Result

Composite outcome coverage **134/240 = 55.83%** (+1, OddsView); 106 unresolved. Funding-only
unchanged 125/240 (52.08%). No financing negative inferred, no financing label changed.
11 outcome tests pass.

| # | company | finding | decision |
| --- | --- | --- | --- |
| 1 | Preloop | already admitted last round (2025-02-18) | not recounted |
| 2 | Speck | provider 2025-08-16 retained; speck.sh operated after it and shows an acquisition banner 2026-04-02 | not counted (continuity conflict); no financing evidence |
| 3 | Skygaze | PitchBook Private; only YC row 2024-04-01 $500K (before window start). Wayback shows the same static page through 2026-09-05. No closure source found | not covered |
| 4 | **OddsView** | **First-party notice recovered from Wayback**: "Shutting Down", prorated refunds (capture 2025-12-10, 12-16); "difficult decision to shut OddsView down" (2026-01-19, 02-09). PitchBook Out of Business 2026-03-03, Completed, website oddsview.com | **counted** via reviewed provider route; BetSmart article not relied on |
| 5 | NowHouse | PitchBook shows only the YC row 2024-01-01 $500K; Dealroom 403 (not bypassed); nothing supports 2024-08 $125K. $125K looks like the standard YC amount (Centauri's YC row is $125K) but that is an inference | not admitted |
| 6 | Selera Medical | PitchBook table has 2024-08-30 and 2024-01-01 rows only; no April 2024 row there. April 2024 appears in aggregators (pre-seed Apr 2024; seed 2024-04-03, before window start). Private, no closure | pending |
| 7 | Tatara | PitchBook "Tatara" is a razor maker (rejected). Wayback tatara.ai has two captures, both 2024-02-27. No alias found | unresolved |
| 8 | Lumina | lumina.sh redirects to chunkr.ai; GitHub org suggests rename to Chunkr, but the YC page for slug lumina-2 returned a different company (floatingpoint, Acquired), so identity is unsettled. No company-level financing record. Report that Chunkr is joining Extend with hosted API shutdown 2026-11-15 (after the endpoint) | unresolved |
| 9 | Centauri AI | PitchBook: Early Stage VC 2024-03-01 (before window start, no amount); Accelerator rows 2024-01-01 $125K and one undated. SPV $35K not adopted | not covered |
| 10 | Zep AI | No PitchBook profile found; web results are aggregators with conflicting totals. $124K Zep I vehicle not adopted | not covered |

## How OddsView entered

Through `provider_status_reviews.json` (provider date 2026-03-03, before 2026-04-04), with the
recovered first-party notice as supporting evidence. It was not entered into the survival triage
(`company_survival_triage.csv`), which is tied to accepted worker reviews; that is a separate
step if the project wants OddsView labelled a first-party declaration.

## Read versus not read

Read this round: PitchBook profiles for Skygaze, OddsView, NowHouse, Centauri AI, Selera; PitchBook
search previews for Tatara, Lumina, Zep; Wayback CDX lists and page text for oddsview.com (four captures),
skygaze.io (2026-09-05), tatara.ai; chunkr.ai and lumina.sh fetches; YC page for lumina-2.
Restricted or not done: Dealroom (403); PitchBook full histories are paywalled; the 2026-08-24 oddsview.com
capture is status 402 and was not read; no old-cache re-review.

## Next exact task (not self-approved)

Settle Lumina identity (is the sample company Chunkr or floatingpoint) from founders and the 2024
launch posts; then continue the 106 unresolved rows. If wanted, record the OddsView first-party
notice in the survival triage as a company shutdown declaration.

## Lumina follow-up (identity settled, coverage unchanged)

Lumina, Chunkr and floatingpoint are one company. The YC launch post on the floatingpoint page says
"We were initially building Lumina, the AI search engine for scientific literature" and "that's how
Chunkr was born", signed by Mehul Chadda, Ishaan Kapoor and Akhilesh Sharma; the repo's own YC
snapshot has lumina-2 (lumina.sh) and chunkr (chunkr.ai) as separate W24 rows with 3 people each,
and the live YC site now redirects both to floatingpoint with status ACQUIRED. So the earlier
"different company" reading of the lumina-2 fetch is withdrawn: it was the same company after two pivots.
No acquirer or date was found for the YC "Acquired" status. Chunkr docs point users to migrate to Extend
and a third-party listing says Chunkr is joining Extend with the hosted API shut down on 2026-11-15, but
the only 2026 Wayback capture of the docs is 2026-06-12 (after the endpoint), so the notice is not shown to
predate 2026-04-04. No company-level financing record was found (only the standard $500K YC note on an
aggregator; the held "Lumina Sep 2025" Form D vehicle stays unattributed). Acquisition alone is not counted.
Coverage stays 134/240; Lumina remains unresolved. Open item: acquirer and acquisition date from a primary
source; and, if row identity should follow the company, note that RM-lumina-2 is the pre-pivot name.
