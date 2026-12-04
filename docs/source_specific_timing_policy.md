# Source-specific Funding Y — user-approved November14,2026

Decision date: April4,2024. Inclusive observation start: April5,2024.

- SEC issuer Form D: first sale dated April5,2024 through April4,2026.
- All non-SEC financing disclosures (registry, issuer, investor, media): original disclosed date April5,2024 through July4,2026. The additional three months are accepted directly. No evidence of closing before April4,2026 is required.
- Funding Y is YES if either qualifying source dimension is YES, deduplicated by company. Keep both source dimensions and their original dates visible. This composite replaces the earlier decision to keep them uncombined for this new candidate only.
- Do not subtract three months, shift the lower boundary or assert an actual closing date from announcement date. This operational outcome does not establish that every late-announced transaction closed by April4.
- Identity conflicts, explicitly coarse dates crossing a cutoff, and SPV-only evidence remain held. A bare supplier ISO date is used as reported; January1/April1 shape alone is not proof of a placeholder or year precision and is not an exclusion. Missing precision metadata is recorded without inventing precision. Explicit month-only dates qualify when the entire month is inside the non-SEC window. Missing is UNKNOWN, never automatically zero. A known earlier round does not exclude later financing.
- Original candidate/frozen v1 and verified results remain unchanged. Earlier policies requiring closing proof for late disclosures are superseded for the new source-grace candidate.

November14 precision correction:12 previously held non-SEC registry events restored using original supplier dates; no new round discovery or independent exact-day verification claimed.

## Article publication date as source report date (user decision, 2026-11-15)

When a news or newsletter article reports a financing round but gives no date for the raise, its publication date is
taken as the source report date (`SOURCE_PUBLICATION_DATE`) and is tested against the non-SEC window 2024-04-05..2026-07-04
like any other source-reported date. This does not prove when the round closed. Undated aggregator entries
(for example a month shown by a tracker with no cited source) are not treated as earlier reports. First applied to
CoCrafter (VentureScout, 2025-02-05).

## Secondary round-level evidence (user rule, 2026-11-15)

| Item | Treatment |
|---|---|
| Explicitly reports that a company obtained a financing; company identity can be checked; the round or investment action is stated; carries a date | Secondary round-level evidence (counts, with the displayed date and its semantics kept) |
| Only a cumulative total raised, an investor list, or a profile update time | Not enough to confirm a specific round |
| Only joining an accelerator, a fundraising plan, or a rumour | Not a completed financing |
| A reprint of an old financing | Keeps the original report date; the reprint date cannot create a new event |

First applied to Andon Labs (Nordic9 item dated 24 August 2025). In `approved_additional_disclosures.json` the
`evidence_class` value `PRIMARY_ROUND_LEVEL` means "round-level"; secondary items are marked by `source_role`.

### Date semantics code for undated-meaning source dates (2026-11-15)

`SOURCE_DISPLAYED_DATE_MEANING_UNSTATED` is registered for a source-displayed date whose meaning (publication or
transaction) the source does not state. It is tested against the same non-SEC window as the other registered semantics and
is not upgraded to a confirmed report date. First used for Andon Labs (Nordic9, displayed 2025-08-24). The round amount
stays UNKNOWN; a cumulative total is never used as the round amount.
