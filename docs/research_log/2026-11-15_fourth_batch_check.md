# Fourth batch check, 10 companies (2026-11-15)

Worker: Claude, built-in browser (no login), web search and page fetches. No Crunchbase, no paid API, no model
call, no purchase. Input: private repo at 1fc6650 (composite 135/240, funding 125/240).
Table: `data/metadata/pitchbook_browser_review_20261115/batch4_company_reviews.csv`.

## Result

Funding **127/240 = 52.92%** (+2); composite outcome coverage **137/240 = 57.08%** (+2); 103 unresolved.
Two non-SEC financings admitted through `approved_additional_disclosures.json` (provider-reported round dates,
inside 2024-04-05..2026-07-04). Nothing relabelled negative; 11 outcome tests and 8 source-grace tests pass.

| company | finding | decision |
| --- | --- | --- |
| Bilanc | PitchBook Seed Round 2024-05-20 Completed (amount hidden). Nordic9 independently dates a seed deal 14 May 2024 (Ada Ventures, Backfuture VC, Outbound Capital). The Ada page lists Bilanc as a pre-seed investment but gives no date or amount, so the portfolio listing alone proves nothing | **admitted** |
| CoCrafter | PitchBook Seed Round 2025-02-01 $1.76M. Aggregators conflict: a ~1.7-1.8M pre-seed in March or April 2024 (before the window) and one dated 2026-03-02 (inside); no primary announcement | **admitted, conflict flagged**; reverse if a primary source puts closing before 2024-04-05 |
| Aqua Voice | latest rounds 2024-03-12 (PitchBook) and 2024-03-26 (Caplight), both before the window; $3.25M is a cumulative total, not a round | not admitted |
| atopile | PitchBook 2024-03-26; CB Insights note 2024-04-04; both before the window | not admitted |
| Basepilot | only the YC row; site live through 2026-07; focus narrowed to insurance operations, same domain | not admitted |
| BetterBasket | PitchBook Early Stage VC 2024-04-01; precision unknown, at or before the window start | not admitted |
| Brainbase | PitchBook "Brainbase" is a different, older company (rejected); same-name figures not adopted | not admitted |
| camelAI | rename from camelQA confirmed by the old domain's redirect; Seed 2024-04-01 in PitchBook and CB Insights, precision unknown | not admitted |
| Clarum | Seed 2024-01-01 and aggregator dates up to 2024-04-01; no in-window round | not admitted |
| Andy AI | no PitchBook profile; the $6.5M seed belongs to &AI (tryandai.com); SPV not used | not admitted |

## Read versus not read

Read: PitchBook profiles for Bilanc, Aqua Voice, atopile, Basepilot, BetterBasket, camelAI, Clarum, CoCrafter,
Brainbase (rejected); the Ada Ventures page and the Nordic9 page for Bilanc; Wayback CDX lists for six domains.
Restricted or not read: Seedtable page (403), CB Insights, Caplight and Crunchbase pages (not opened), PitchBook
full histories (paywalled; amounts hidden), no primary company or investor announcements found for either admitted
round.

## Next exact task (not self-approved)

A primary announcement for CoCrafter's round; then the 103 remaining unresolved rows.

## Update: CoCrafter moved to "date conflict pending" (user decision)

CoCrafter is held out of the main coverage. Its PitchBook record (Seed Round 2025-02-01, $1.76M, Completed) is kept
unchanged in `data/metadata/pitchbook_browser_review_20261115/date_conflict_pending.json`, with the conflicting
dates and the rule for release: admit only if a primary source places closing from 2024-04-05 to 2026-07-04; drop it
if a primary source places closing before 2024-04-05. Counts after the move: funding **126/240 (52.50%)**, composite
**136/240 (56.67%)**, 104 unresolved. Bilanc stays admitted (127 to 126 comes only from CoCrafter).

CORRECTION (2026-11-15, fifth batch): the funding.tech.eu EUR 1.7M record dated 2026-03-02 that appeared in the
CoCrafter notes belongs to Minit Games (Hamburg, gaming) and is not CoCrafter's; it is excluded everywhere.
