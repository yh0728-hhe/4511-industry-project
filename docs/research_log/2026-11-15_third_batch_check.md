# Third batch check, 8 companies (2026-11-15)

Worker: Claude, built-in browser (no login), web search and page fetches. No Crunchbase, no paid API,
no model call, no purchase. Input: private repo at ddb4cbb (composite 134/240).
Table: `data/metadata/pitchbook_browser_review_20261115/batch3_company_reviews.csv`
(source, identity basis, dates, decision and limits per company).

## Result

Composite outcome coverage **135/240 = 56.25%** (+1, Toolify); 105 unresolved. Funding-only unchanged
125/240 (52.08%). No financing label changed, no financing negative inferred. 11 outcome tests pass.

| company | finding | decision |
| --- | --- | --- |
| Toolify (Creo) | PitchBook Out of Business 2025-06-04, Completed, website toolify.sh. toolify.sh later resolves to an unrelated site; trycreo.com has no captures after 2024-08-25. Creo rename is aggregator-only | **counted** (reviewed provider closure); the old brand disappearing was not used as the reason |
| Blume Benefits | PitchBook Private (YC rows only). Site still live 2026-08-10 ("Join Beta"), static page | not covered |
| Mango Health | The PitchBook profile is a different, older company (rejected). YC company Inactive, no closure note; site capture 2025-11-28 returned status 530 | not covered |
| Lantern | PitchBook result is Lantern (Canada), rejected. lantern.dev live through 2026-10-26; aggregators conflict | not covered |
| SevnAI | PitchBook Private, YC row only; sevn.ai captured through 2026-08 | not covered |
| Stitch Technologies | Companies House: Dissolved 2025-03-04; stitch.tech captures after March 2025 are redirects or empty; no successor found | not covered (legal-entity fact only) |
| Browser Buddy | YC Acquired, no acquirer or date; site live to 2026-03-17; no report of Exa found | not covered (acquisition alone) |
| Resonance | YC Acquired, no acquirer; site live to 2026-03-05; the $5.1M lead not supported by anything read | not covered |

## Read versus not read

Read this round: PitchBook profiles for Blume, Toolify, SevnAI, Mango Health (rejected); PitchBook search
previews for Lantern, Stitch, Browser Buddy, Resonance (no match); YC pages for six companies; Companies House
for 15054976; Wayback CDX lists for ten domains and page text for toolify.sh, browserbuddy.com, useresonance.com,
lantern.dev, blumebenefits.com, themangohealth.com, sevn.ai. Not done: CB Insights financials for Lantern
(not opened); PitchBook full histories (paywalled); Wayback text for script-rendered pages came back empty;
Companies House filing-history tab.

## Next exact task (not self-approved)

Primary announcements for the two acquisitions (Browser Buddy, Resonance), then the 105 remaining unresolved
rows. Stitch: whether the founders started a successor needs a founder-level source.

## Acquisition follow-up (Browser Buddy, Resonance): coverage unchanged

Neither acquirer nor announcement was found (four web searches, YC pages, the companies' own sites). What
the repo's monthly YC snapshots and one Wayback capture of the YC page do give is a bound on *when YC marked
them Acquired*:

* Browser Buddy: Active in every snapshot through 2026-02-08; the Wayback capture of its YC page on
  2026-05-08 already reads ACQUIRED. So the change falls between 2026-02-08 and 2026-05-08.
* Resonance: Active through 2026-02-08; Acquired in the 2026-06-01 snapshot; no 2026 Wayback capture of its YC
  page. So the change falls between 2026-02-08 and 2026-06-01.

Both windows straddle the 2026-04-04 endpoint, so the status change cannot be placed before or after it, and
YC's marking date is not the deal date. Under the current rule acquisition alone does not add coverage in any
case. The earlier "Exa" lead for Browser Buddy stays unverified; the Resonance $5.1M lead stays unsupported.
Coverage stays 135/240. A primary source (acquirer blog, founder post, press) is needed to go further.
