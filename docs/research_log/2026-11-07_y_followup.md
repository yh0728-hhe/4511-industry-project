# Funding Y follow-up: completeness before more collection — 2026-11-07

User asked why Crunchbase collection stopped before its coverage ceiling was
established, and correctly challenged evaluation against unknown outcomes.
This is a new bounded follow-up after the30-minute sprint, not an extension
of its time/call ledger. Exactly ONE fundingAPI request was reserved and made.

## Findings
Reconstructed all expected round-query cache names from base matchedpermalinks
and accepted recoverypermalinks, batchsize25as in collectors.11expectedbatches,
11present,allcount==returned (largest45,well below1000),no base declared-round-
count disagreements. This does NOT establish all real financing events are
known, nor prove the provider has reached a hard coverage ceiling. No missing
page/batch was demonstrated for the existing snapshots.
Static review:both collectors skip failed roundbatches then classify absent
roundlists as no rounds. A generic paginationloop is also absent. These are
future-collection safety defects; current cache audit did not show they caused
the present gaps. Fix request-error states and explicit completeness checks
before a larger recollection. No original label or frozen snapshot changed.

One fresh entity-card request to Octolane returnedHTTP200,verifiedoctolane.com,
num_funding_rounds2,and exactly the same two pre-window rounds as the search:
2024-03-07preseed$2.1M;2024-04-03preseed$0.5M.0newwindowevents,0newpositive
companies. Rawresponse saved locally in ignoredraw_followup;only selectedfacts,
requestintent and audit metadata committed. Existingkey read locally,never
printed or put inURL. No retries,newkey,subscription change or model experiment.
This one case supports consistency of search/card endpoints for Octolane,
NOT completeness for the entire cohort. Its2025publicannouncement remains a
funding-date/duplicate-capital review,not an automatic93rdpositive.

## Reproduce
python src/funding/audit_round_cache_coverage.py --cache-dir <existing ignored Crunchbase cache>
=>11expected,0missing/mismatched,no base declared-round-count disagreements.
Single-use probe:src/funding/probe_octolane_card_followup.py; existingintent
prevents automatic replay. API request cap1spent. Saved metadata at
 data/metadata/y_followup_octolane_20261107/. Probe compiles; diffcheck passes.

## Evaluation meaning
Y is the outcome label,not a predictor. Primary follow-on funding detection
requires reliable event/date evidence; undisclosed amount/investors need not
invalidate a positive event. Amount/round-count endpoints require their own
completeness masks. Unknownoutcomes must not be imputed as observed truth or0,
and confirmed-positive-only data cannot certify ordinary binaryaccuracy/AUC.
Dataset field-fill percentages are not provider-coverage ceilings.

Next Exact Task: make collector batcherror/completeness states explicit,then
prioritize identity-unresolved/empty-profile cases and cross-source event
conflicts. Keep public announcement timing distinct from actual close timing.
Do not just repeat the same fullcohort request or declare unknownsnegative.
