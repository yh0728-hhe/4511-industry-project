# Funding Y: preserve known facts and recover missing evidence, 2026-11-07

The user requested 90% confirmed financing-outcome coverage and explicitly
asked to supplement Crunchbase with contemporaneous news and company sites.
This checkpoint improves the evidence; **the 90% target is not achieved**.
Funding measures a validation proxy for investment-worthiness, not investment
return, intrinsic quality, or the full investment decision.

## Result

New candidate: `results/candidates/funding_y_multisource_v1/`.
All 240 companies are retained. There are 144 admitted window events:
126 prior Crunchbase records, 15 newly recovered Crunchbase records,
2 investor-confirmed public announcements, 1 supplementary SEC filing.
Stable round UUIDs recover all 126 old events from 11 existing local caches.

106 companies have primary observed window financing (44.17%, previously
92/240 or 38.33%). One additional company, Million, has supplementary SEC
evidence only. All-source observed positives: 107/240 = 44.58%, up 15 companies.
Remaining: 119 no window event returned, 5 unresolved identities,
3 empty financing profiles, 6 unresolved cross-source conflicts. All 133
nonpositive rows remain unknown, never actual financing negatives.
70 companies have reported amounts for all their observed window events;
102 have at least one named investor. Neither metric asserts complete histories
or that every column is populated. Announcement dates are not bank-transfer dates.

`known_unknown.csv` explicitly preserves domains, accepted registry profiles,
known round counts, window event counts, reported amounts, investors and URLs,
plus unresolved questions and additional public-source leads. An empty amount
does not erase a confirmed event. Amount sums cover observed records, not total
lifetime financing; no undisclosed amount or investor is imputed.

## Collection and identity recovery

9 new Crunchbase requests, all HTTP 200, within this recovery's hard cap 12:
three organization/round/job query groups for the original 27 missing/empty
companies, 121 no-window companies, and 2 newly discovered website aliases.
No automatic retry; no new key; no LLM/model/full-cohort experiment.
The earlier single Octolane card request belongs to the separately logged
one-request follow-up, not this 9-request recovery ledger.

Original missing-target query: 40 unique exact-host candidate organizations,
34 rounds, 52 identity job records. No-window query: 129 candidate organizations,
146 rounds, 178 job records, **zero newly returned window rounds**. These are
candidate counts, not 129 verified cohort identities. Alias query: 2 organizations,
5 rounds, 3 jobs. All accepted identity families retain explicit review evidence;
same-domain or largest-funding selection alone is not enough.

Legal-name and historical founder-link corroboration recover changed company
names/products and duplicate profiles. Examples: Pazi/Pythagora, Integuru/Taiki,
GloGlo/Markprompt, Tuesday/Adagy, New Money Company/Numo, Penciled/SomnApp.
Penciled and SomnApp share a founder person UUID. BiteSight's old Flowcode URL
belongs to a shortlink provider, not the startup. PointOne's 1998 telecom
namesake is rejected in favor of the founder-matched startup profile.

Raw HTTP responses remain in ignored local cache folders. Private metadata
contains selected review fields, query intent/status and response hashes,
not credentials or full raw response envelopes. No team-repo modification.

## Public-source findings

* JustWords / JustAI: company seed announcement and blog index support $1.7M.
  Page metadata June 1 versus index/provider August 27, 2024 disagree, both
  inside window; expose variants, do not infer an exact close date.
  <https://www.getjust.ai/blog/we-closed-our-seed-round>
  The company's April 1 founder announcement establishes the identity link:
  <https://www.getjust.ai/blog/welcoming-jeff-to-the-founding-team>
* DianaHR: company's September 15, 2025 announcement confirms $3.7M seed,
  lead Kevin Mahaffey/SNR; the new getdianahr.com domain was missing from
  the old aliases. <https://www.getdianahr.com/blog/dianahr-raises-3-7m-seed-round-to-redefine-hr-for-startups-with-ai-agents>
* Vibrant Labs / Ragas: Heavybit's December 2, 2025 investment announcement
  confirms backing and founders, amount undisclosed. Search-index December 3
  variant retained. <https://www.heavybit.com/press/heavybit-welcomes-new-member-vibrant-labs>
* Forge: investor and founder posts confirm $2.1M seed led by Gradient;
  YC dates the linked announcement June 4, 2024. Do not retain the unsupported
  old May 2025 claim as an additional round.
  <https://www.linkedin.com/posts/andrewbrackin_engineer-brothers-found-forge-to-modernize-activity-7203764035605913600-T3zi>
  <https://www.ycombinator.com/companies/forge>
* Million: matching legal issuer and CEO Aiden Bai; SEC first sale June 13,
  2025, amount sold $13,647,944, 28 investors unnamed. Supplementary only,
  not inferred Series A. <https://www.sec.gov/Archives/edgar/data/2074369/000207436925000002/xslFormDX01/primary_doc.xml>
* Veles: SEC issuer and CEO Simon Ooley match, but first sale March 18, 2024
  predates cutoff despite May 23 filing signature. $1,415,000 sold does not
  prove a new window round. <https://www.sec.gov/Archives/edgar/data/2007836/000200783624000003/xslFormDX01/primary_doc.xml>

JustAI's June 2026 Series A and Topo's October 2026 round are outside the
April 4, 2026 end date and excluded. Million.studio's older marketing-company
rounds are a namesake trap and excluded. Maihem's conflicting amount/date
claims remain leads, not confirmed window financing. CrowdVolt, Greenboard,
Kabilah, Lantern-2, Octolane and Veles remain conflict-held rather than
silently inheriting older positive claims.

## Verification and reproduction

Run from repo root, no network needed:

```powershell
python src/funding/review_recovery_identities.py
python src/funding/build_multisource_y.py
python -m unittest discover -s src/funding/tests
```

Legacy ID regeneration is optional; requires the existing private raw cache:
`python src/funding/recover_legacy_round_ids.py --cache <local-cache-directory>`.
Its source hashes are recorded; shared output builds do not require raw caches.
Collector commands in call intent metadata are not required for offline rebuild.
Collector now fails closed on malformed/partial/failed queries, handles explicit
after_id pagination, and rejects contradictory UUIDs/counts. Missing pages/errors
cannot silently become empty profiles or negative labels. Current prior cache
audit did not demonstrate that pagination truncation caused the original gaps.

Funding suite: 90 tests run, 88 passed, 2 existing cache-dependent skips.
13 new safety regressions cover pagination/failures, budget stop before secret
access, duplicate conflicts, amount missingness, window boundaries, SEC tier,
wrong identities, and byte-reproducible rebuilds. Tests use no network calls.
Previous frozen Funding Y v1, old unified outputs and Historical X are unchanged.

226/240 provisional public-proxy candidates is **not** confirmed financing
coverage and is not an approved evaluation set. Verified negatives remain 0.
No v2 freeze or model evaluation is authorized by this number.

## Next exact task

Continue dated primary-source recovery for 6 conflict-held and 8 unresolved/
empty-profile companies, then prioritize unknown rows by available company/
investor/news leads. Record announcement/closing/first-sale separately and
avoid counting redisclosure of the original YC investment as new financing.
Do not invent actual negatives to reach 90%. Once evidence stabilizes,
separately define the financing proxy and evaluation inclusion policy.
