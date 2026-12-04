# Fifth batch check, CoCrafter follow-up plus 9 companies (2026-11-15)

Worker: Claude, built-in browser (no login), web search and page fetches. No Crunchbase, no paid API, no model
call, no purchase. Input: private repo at 05c358b (funding 126/240, composite 136/240).
Table: `data/metadata/pitchbook_browser_review_20261115/batch5_company_reviews.csv`.

## Result

**No new coverage.** Funding stays **126/240 (52.50%)**, composite **136/240 (56.67%)**, 104 unresolved. Nothing was
admitted this batch; three companies hold a candidate record in `date_conflict_pending.json` (CoCrafter, Andon Labs,
Attunement). Outputs rebuilt and unchanged; 19 outcome and source-grace tests pass.

| company | finding | decision |
| --- | --- | --- |
| CoCrafter | The EUR 1.7M record dated 2026-03-02 is Minit Games and is excluded. VentureScout reports EUR 1.7M pre-seed from Y Combinator and 10x Founders, published 2025-02-05 with no date for the raise; PitchBook dates its Seed 2025-02-01, four days earlier, so it may be a reporting date (inference); VCBacked and Seedtable say March or April 2024. No primary announcement | stays pending; amount similarity not used to merge or split rounds |
| Andon Labs | Vectorview renamed. PitchBook Seed 2026-07-09 is after the 2026-07-04 endpoint; Seed 2024-02-01 is before the window; Nordic9 alone reports an equity round on 2025-08-24 with four named investors, amount N/A | pending (single aggregator, no primary) |
| Attunement | PitchBook Early Stage VC 2026-07-01, but the profile's website is attunementclinical.com, a psychologist-testing product, not attunement.ai | not admitted (identity and date precision) |
| Assembly | renamed Wavelength (YC slug assembly-2); only a $500K pre-seed aggregator entry | not admitted |
| Quantic | crmCopilot rename; only the YC note 2024-01-01; Inactive, no closure found | not admitted |
| Tensorfuse | PitchBook rows 2024-01-01 and 2024-02-19 only | not admitted |
| Tile | no PitchBook profile (the result was a tile retailer, rejected); no funding found | not admitted |
| Titan | YC slug now shows Downlink (probable rename on slug and team size); no funding found | not admitted |
| Trellis | repo chain respected; only a January 2024 seed-stage record; no PitchBook profile (Trellis Air rejected) | not admitted |
| Aidy | PitchBook AIDY Health is a Munich company (rejected); the YC note is dated 2024-04-04, one day before the window | not admitted |

## Read versus not read

Read: PitchBook profiles for CoCrafter, Tensorfuse, Andon Labs, Attunement, AIDY Health (rejected); VentureScout,
funding.tech.eu and Nordic9 pages; YC pages for Assembly, Titan and Attunement; Wayback for attunementclinical.com and
attunement.ai. Restricted or not read: Seedtable (403), CB Insights and Crunchbase (not opened), PitchBook full
histories (paywalled), no primary announcements found for any candidate round.

## Next exact task (not self-approved)

A primary announcement for CoCrafter or Andon Labs, then the 104 remaining unresolved rows. Note for the user: if the
VentureScout publication date (2025-02-05) is accepted as the source-reported date, the rule on which date governs a
re-reported round needs a decision.

## Update: CoCrafter admitted on the report-date rule (user decision)

The user decided that an article's publication date counts as the source report date. CoCrafter is therefore admitted
from the VentureScout article (published 2025-02-05, EUR 1.7M pre-seed from Y Combinator and 10x Founders, no date for
the raise), with PitchBook's Seed Round 2025-02-01 kept as supporting evidence. Aggregator dates of March or April 2024
carry no cited source and are not treated as earlier reports. Counts: funding **127/240 (52.92%)**, composite
**137/240 (57.08%)**, 103 unresolved. Andon Labs stays pending: its blocker is a single aggregator (Nordic9) with no
primary source and a conflicting PitchBook 2026-07-09 seed, not the date rule.
