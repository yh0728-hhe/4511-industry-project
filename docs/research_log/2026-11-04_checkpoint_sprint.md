# Bounded checkpoint sprint — 2026-11-04 (America/Port-au-Prince)

Base commit: 736da8971ad93f896e33490a6015c7f86147d387. Private repo only.

## Result and limits

Funding Y v1 is frozen as an incomplete confirmed-positive observation snapshot,
not validated complete funding ground truth. Trellis repair remains incomplete.
No Historical X pilot was started because the first priority is unresolved.

Trellis evidence inspected at the base commit:
- Historical spreadsheet: Trellis, usetrellis.co, YC /companies/trellis.
- Identifier table: RM-trellis; RecentFunding match remains AMBIGUOUS_MATCH.
- Source W24 roster: trellis-ai, Trellis AI, YC W24, total_raised 500000,
  first_seen 2026-09-28. This is a candidate, not a verified domain match.
- Roster has no website or event dates. first_seen is not a funding date and
  total_raised is not an in-window round. Neither was converted into an event.
- Raw detail cache and .env are not present in this environment; no existing
  RECENTFUNDING_API_KEY is available. Raw API caches are intentionally gitignored
  in the source workspace. No new key was requested and no source search made.

The CLI clone failed (getaddrinfo thread error); repository files were read
through the connected GitHub tool at the fixed base commit instead.

## Commands actually run

```text
python src/funding/analyze_funding_benchmark.py
python src/funding/freeze_funding_y_v1.py
```

Benchmark outputs were regenerated offline. Verified 240 unique IDs and exact
membership across identifiers, matches, and overlap; per-company raw event
counts agree with match statuses; all deduplicated dates are inside the locked
window; all 63 RecentFunding in-window events have dates and source URLs; union
positive IDs agree between overlap and deduplicated events.

Results: RecentFunding resolved 175/240, 48 positives, 63 in-window events
(42 with amounts). Union: 53 positive companies, 187 unknown, 67 deduplicated
events, 60 with URLs. Six companies have both sources; four merged events are
corroborated by both sources. These are different quantities.

No fabricated negative labels: confirmed_positive is blank for unknowns.
observed_event_count=0 means zero observed events, not confirmed no funding.
No composite success score. Form D remains supplementary. Existing heuristic
deduplication was preserved; it is not independent verification of every round.
Form D uses first-filing summaries, not a complete filing-level event ledger.
The existing source boundary excludes the decision date itself:
2024-04-04 < event_date <= 2026-04-04; it was not silently changed.

API calls: 0. LLM experiment calls: 0. Team repository writes: 0.

## Next exact task (not executed in this sprint)

In the original credentialed workspace, inspect the existing cached
raw_recentfunding/rf_c_trellis-ai.json. If absent, use the existing key for
exactly ONE detail GET /api/v1/companies/trellis-ai, without retries or source
search; do not run the whole benchmark fetcher (its default budget is 900).
Require the returned domain to agree with usetrellis.co or already verified
historical alias evidence. If identity cannot be verified, keep unresolved.
If verified, add an evidence-backed alias and a collision regression check,
rebuild only Trellis matches/events from that detail, regenerate benchmark and
freeze as a new version (do not overwrite the v1 snapshot), validate, commit.
Then construct the outcome-blinded 20-company pilot sample and X schema/spec.

STOP here. No full-cohort run, no 65-company manual search, no costly calls.
