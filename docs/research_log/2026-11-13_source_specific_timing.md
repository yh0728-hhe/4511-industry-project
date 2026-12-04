# Correction: late-disclosure buffer only (November 13)

The user clarified that the three-month allowance applies ONLY to discovering
April 5–July 4, 2026 disclosures of potentially earlier financing. No subtraction
from 2024–2026 in-window announcements is authorized. The previous 72/240 (30%)
result is WITHDRAWN as an interpretation error, not a reduction in evidence.

Current baseline disclosure coverage: 102/240 (42.5%). All 240 baseline labels
are retained exactly in their disclosure/transaction dimensions. Five late
candidates exist in audited caches; three already have disclosure positives.
Greenboard and Nanocorp are the two potential additional companies, but neither
has supplied original-source occurrence evidence in this ledger. Confirmed
coverage addition is zero. A numerical three-month backshift is not proof.
SEC transaction coverage remains separately 12/240; not added to disclosure Y.

Current outputs: results/candidates/funding_y_late_disclosure_followup_v1/.
Next Exact Task: obtain source-established occurrence dates/intervals for
Greenboard and Nanocorp and resolve the 12 cached identity/query gaps. Do not
mechanically shift dates or claim public histories exhausted. No worker running.
Verification: 186 funding tests, 184 pass, two optional-cache skips; two builds
byte-identical; baseline multisource and verified outputs unchanged; no API calls.

---

# Source-specific funding timing audit — November 13, 2026

Completed the 240-company row-level source-policy pass. Outcome window: April 5,
2024 through April 4, 2026. Under the user-approved Jeff policy, media/Crunchbase
announcement dates are shifted by three calendar months, clamped at month-end.
SEC issuer first-sale dates are unchanged. Original dates and semantics survive.
These are candidate estimates, not newly verified closing dates or frozen v2.

## Results

- 72/240 (30.0%) candidate positives: 14 source-reported in-window occurrences
  (including bounded month intervals), plus 58 supported only by policy estimates.
- 168 remain UNKNOWN; verified financing negatives: zero.
- Original public-disclosure result remains 102/240 (42.5%), a different target.
- 33 prior disclosure-positive companies lose candidate-positive status; three
  gain it: Greenboard, Nanocorp, Million. Million already had SEC evidence; the
  other two enter through cached late disclosures, not newly observed closings.
- 181 events: 176 original plus five cached April 5–July 4, 2026 disclosures.

## Scope and limitations

Reconstructed ten baseline Crunchbase query batches from their original owner
lists and verified response counts, ownership and hashes. 228/240 have complete
receipts for that defined query: 206 returned rounds, 22 returned no rounds.
12 remain identity/query unresolved. This is not exhaustive company/news history
coverage. All 240 have an explicit source-check row, including unresolved cases.
Cached matched domains support Greenboard and Nanocorp ownership; Nanocorp maps
to phospho/nanocorp.so, not similarly named NanoCo companies. Their late dates
remain project-rule estimates. One live refresh request for those two owners
failed HTTP 404, was not retried, and yielded no fresh records. Exact request
receipt: data/metadata/source_aware_y_20261113/api_requests.json. OpenAI spend $0.

The worker's preliminary 66-company build was not accepted: it promoted Artos,
misclassified first-party archived sources, inferred year precision from January
1, and omitted the late-cache audit. Root corrected these before publication.
Explicit reviewed date/identity holds persist, including Artos. Unknown hosts
are not assumed media. First-party statements with no occurrence time and no
approved source lag stay held. Retell/Yondu month intervals are retained without
inventing days; Aftercare's April interval crosses the cutoff and stays held.
Hona/Fluently original-source pre-Demo-Day evidence overrides arithmetic shifts.

## Reproduction and verification

From repository root:

    python src/funding/audit_source_timing_cache.py --cache-root <existing-private-raw-cache>
    python src/funding/build_source_adjusted_y_jeff_v1.py

Selected late-event metadata and cache receipts are versioned; raw licensed cache
is excluded. The candidate builder can rerun offline from versioned inputs.
22 source-policy regression tests passed via direct function discovery (pytest
not installed). Existing funding unittest suite: 182 run, 180 passed, two optional
cache tests skipped. Two builds byte-identical; 240 unique company IDs; nonpositive
labels UNKNOWN; original multisource and results/verified have no tracked diff.

## Next Exact Task

Resolve the 12 identity/query gaps, diagnose the fresh API endpoint's 404 before
retrying, and prioritize original occurrence-time evidence for the 58 estimate-only
companies. Separately search the unobserved/held companies; do not claim this pass
exhausted public histories. No worker remains running for this completed task.
