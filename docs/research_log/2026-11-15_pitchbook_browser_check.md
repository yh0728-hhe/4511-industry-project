# PitchBook browser check, 10 uncovered companies (2026-11-15)

Worker: Claude, built-in browser pane, no login, no paid API, no Crunchbase, no model call.
Inputs: `results/candidates/outcome_coverage_v1/` at 641775e (131/240 covered, 109 uncovered).
Receipts (structured facts only, no page dumps or screenshots):
`data/metadata/outcome_coverage_20261115/pitchbook_browser_receipts_20261115.json`.
Admissions: `data/metadata/user_evidence_20261115/provider_status_reviews.json` (+5 rows).

## Result

Composite outcome coverage **133/240 = 55.42%** (was 131, 54.58%); 107 unresolved.
Funding-only unchanged at 125/240 (52.08%). Union formula unchanged, no double count,
no financing negative inferred. 11 outcome tests pass.

| company | PitchBook record read | decision |
| --- | --- | --- |
| Preloop | Out of Business 2025-02-18, Completed; accelerator row 2024-01-01 | **Counted.** Same domain preloop.com. Live YC page now says Inactive; repo "Active" was the 2026-02-08 snapshot. Wayback: "Coming soon" Oct 2024, 404 Mar 2025. |
| Glimmer | Out of Business 2026-03-22, Completed | **Counted** (before 2026-04-04). Same domain withglimmer.com. |
| Speck | Out of Business 2025-08-16, Completed (website paige.sh) | **Not counted, continuity conflict.** paige.sh and speck.sh captures share content digests, so one company; speck.sh shows an operating product on 2025-09-06 and 2025-11-14 and an "acquired" banner on 2026-04-02. |
| Celest | Out of Business 2024-11-12, Completed | **Not counted, pivot or domain reuse.** celest.dev now shows a different Microsoft-agent business linking a YC profile and the celest-dev GitHub org, no shutdown notice. |
| Lumona | Out of Business 2026-04-24, Completed | **Not counted**: after the 2026-04-04 endpoint, not backdated. |
| Selera Medical | Private; Accelerator/Incubator rows 2024-08-30 and 2024-01-01, no amounts; investors Fogarty Innovation, Y Combinator | Lead only. Whether this deal type is financing is a rule question; not admitted. |
| Wuri | Private, latest deal accelerator $500K, no closure; table dates not visible | Not covered. Earlier shutdown claims unresolved. |
| FileForge | Profile is a paper-digitization business for tribal organizations | Rejected as a different business. |
| Lantern, Abel | No PitchBook profile found | Unresolved. |

## What was actually read versus not

Read this round (page text): PitchBook profiles for Preloop, Speck, Glimmer, Lumona,
Celest, Selera, Wuri, FileForge; YC page for Preloop; Wayback pages for speck.sh (three
captures), preloop.com (two) and CDX lists for speck.sh, paige.sh, preloop.com; celest.dev
live page via fetch.
Not done / restricted: live preloop.com navigation was denied in the browser pane (not
bypassed); PitchBook full funding history is paywalled; Selera, Wuri hidden amounts or
dates stay unknown; Lantern and Abel not found; no old-cache re-reviews this round.

## Handling notes

* Provider status stays separate from first-party shutdown and from Jeff-rule presumed death.
* The acquisition banner for Speck is not counted as coverage under the existing policy.
* The Preloop directory contradiction is a time difference (Feb snapshot vs Nov live page),
  both retained.
* Accelerator/Incubator rows dated 2024-01-01 on every profile are the YC batch itself,
  before the window; they are not funding events in the window.

## Next exact task (not self-approved)

Decide whether a dated Accelerator/Incubator row with a named non-YC investor (Selera,
2024-08-30) counts as non-SEC financing. Then continue the remaining 107 unresolved rows,
starting with directory-Inactive ones (blume-benefits, soundry-ai, toolify, mango-health,
abel, lantern-2 by another source) and the acquired-but-uncovered ones, where outcome rules
for acquisition are still unset.

## Update after the user's Accelerator/Incubator rule

Selera Medical's 2024-08-30 row has only the deal-type label and no statement of funds, so
under the rule it is **pending verification, not counted**. One follow-up web search found no
August 2024 financing; aggregators list a $500K pre-seed in April 2024 with Fogarty Innovation
and Y Combinator, and a Fogarty programme page puts Selera in its accelerator programme from
December 2023. These are third-party search summaries, not primary records, so nothing is
admitted. Coverage stays 133/240 (55.42%). Next: open Fogarty or Selera primary sources, or
a Form D, only if a cash investment must be settled.
