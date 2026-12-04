# Sixth batch check, 10 companies plus an Andon Labs source review (2026-11-15)

Worker: Claude, built-in browser (no login), web search and page fetches. No Crunchbase, no paid API, no model
call, no purchase. Input: private repo at 295ea24 (funding 127/240, composite 137/240).
Table: `data/metadata/pitchbook_browser_review_20261115/batch6_company_reviews.csv`.
Andon review: `data/metadata/pitchbook_browser_review_20261115/andon_labs_nordic9_source_judgement.json`.

## Result

**No new coverage.** Funding stays **127/240 (52.92%)**, composite **137/240 (57.08%)**, 103 unresolved. Outputs rebuilt
(only the policy-doc hash in the source-grace manifest changed); 19 outcome and source-grace tests pass.

PitchBook limit: after the many profile reads of this and earlier batches, PitchBook began answering profile pages with
HTTP 429 and a Cloudflare challenge. Not bypassed. Five profiles were found by search preview but their funding rows are
unread (Corefin 593024-86, MathDash 591272-65, PurplePill AI 588975-58, Decipher AI 593067-61, DraftAid 534443-23).

| company | finding | decision |
| --- | --- | --- |
| Adapted | Corefin at decision, now Adapted (AI physical therapy); only the 2024-02-01 YC note | not admitted |
| Alai | YC note 2024-01-19; a Webrazzi article (2025-12-17) mentions only YC backing; the 2025 'presentations ai seed' entry is another company | not admitted |
| Breez Labs / MathDash | same founders and slug; only an April 2024 tracker pre-seed, month-level and unsourced | not admitted |
| Consul (earlier Swift) | YC Acquired between 2026-01-01 and 2026-10-01; no acquirer; no funding | not covered |
| Cora | PurplePill to HeyPurple to Cora chain confirmed from the YC launch post; no dated round | not admitted |
| Scout (CPGScout / Intercept) | the VCBacked 'Intercept' entry is not confirmed as this company | not admitted |
| Decipher AI | both "$500K seed" reprints (American Bazaar 2024-12-23 citing Crunchbase; Trysignalbase 2026-02-03, no source) restate the cumulative YC-batch $500K, not a new round | not admitted |
| Deep24 | Ultra, Amber AI, Deep24 chain; the EUR 7M Series A belongs to the Aachen company amber, excluded | not admitted |
| Draftaid | only the early 2024 YC money; no closure found | not admitted |
| Dragoneye | only records up to March 2024 | not admitted |

Decipher AI note: the user's rule (an article's publication date counts as the report date) covers an article that
reports a round. These two pages restate a cumulative amount the trackers tie to the YC batch, one citing Crunchbase and
the other citing nothing, so their dates do not refresh an older investment.

## Andon Labs: source judgement (nothing admitted)

The Nordic9 item is a structured record: headline "equity financing round", displayed date 24 August 2025, four named
investors, round value N/A, total investments received 500k, no body text and no outside link. The Nordic9 company page
names the company "Andon Labs (fka Vectorview)", andonlabs.com, so identity matches. It does explicitly report a financing
round. Nothing shows a contradiction with PitchBook's Seed Round dated 2026-07-09 (after the endpoint): different dates
do not prove one round or two. No investor portfolio page, announcement or press confirming it was found. If the displayed
date is the item's publication date, the approved report-date rule would put it inside the window; the page does not say
which date it is. It is held as a source judgement for the user's decision, not counted.

## Read versus not read

Read: YC pages for Adapted, Cora, Consul, Deep24, Breez Labs, Scout; Trysignalbase, American Bazaar and Webrazzi articles;
Nordic9 item and company page; 12 web searches. Restricted: PitchBook profiles (429), CB Insights, Crunchbase and
Seedtable not opened.

## Next exact task (not self-approved)

Decide whether structured Nordic9 news items count as round-level evidence (Andon Labs); retry the five PitchBook
profiles later; then the 103 remaining unresolved rows.

## Update: Andon Labs admitted on the secondary round-level rule (user decision)

The user's rule treats an item that explicitly reports a financing, with checkable identity, a stated round or investment
action and a date, as secondary round-level evidence. The Nordic9 item (24 August 2025, equity financing round, four named
investors, round value N/A) meets it: identity verified through the Nordic9 company page (Andon Labs fka Vectorview,
andonlabs.com), no contradiction with PitchBook's 2026-07-09 seed is established, and it is not a reprint of an older
financing as far as anything read shows. Admitted with date semantics `SOURCE_PUBLICATION_DATE` and a note that the
evidence is secondary and uncorroborated. Counts: funding **128/240 (53.33%)**, composite **138/240 (57.50%)**, 102 unresolved.
The Decipher AI reprints stay excluded under the same rule (cumulative total, reprints of an old financing).

## Correction after the user's confirmation (Andon Labs recorded as displayed date, meaning unstated)

The user confirmed the admission and specified how to record it: financing event YES from Nordic9 (equity round, four
investors); date semantics "source-displayed date, publication or transaction meaning not stated", not forced into a
confirmed report date; round amount UNKNOWN (the cumulative 500k is not the round amount); relationship to PitchBook's
2026-07-09 record undetermined, with the question kept and no claim of two rounds. The entry was re-recorded that way
using a new registered semantic code, `SOURCE_DISPLAYED_DATE_MEANING_UNSTATED` (builder change plus one test; same
window test as the other codes). Earlier text in this log that calls the date `SOURCE_PUBLICATION_DATE` is superseded.
Rebuilt counts match the expectation: funding **128/240 (53.33%)**, composite **138/240 (57.50%)**, 102 unresolved; 20 tests pass.
Decipher AI stays excluded (existing material cannot separate a specific round from a restated cumulative total). The five
PitchBook-limited companies (Adapted/Corefin, Breez Labs/MathDash, Cora/PurplePill, Decipher AI, Draftaid) are recorded as
"PitchBook funding table not read", not as a completed no-funding verification.
