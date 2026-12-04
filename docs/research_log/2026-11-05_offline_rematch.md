# Offline re-match: 2 entity matches recovered, 0 new in-window funding events

Date: 2026-11-05 (America/New_York). Input commit: `e4bfde9`.

**Zero new API calls. No amount inferred. Frozen Funding Y v1 untouched and
hash-verified. Funding Y is unchanged - every output here is a CANDIDATE.**

---

## 0. The two headline numbers, kept apart

| | result |
| --- | ---: |
| **(A) entity matches recovered** | **2 of 12** |
| **(B) companies with new in-window funding evidence** | **0 of 12** |

These are not the same kind of claim and are never combined in any output file.
(A) is an identity result: the company now resolves to a source record. (B) is
an outcome result: a dated round exists inside
`2024-04-04 < t <= 2026-04-04`. (A) >= (B) always, and here (A) > (B) for a
concrete, recorded reason: **both recovered companies have no round detail in
the local cache**, so no dated round can be read offline at all.

In-window events found: **0**. Event rows written: **0**.
`manifest.B_companies_with_new_in_window_funding_evidence` is asserted by test
to equal the number of companies that actually have an in-window event row, so
B cannot be inflated without an event to back it.

---

## 1. Step one: official rename evidence for AgentHub to Gumloop

New: `src/funding/build_rename_evidence.py` ->
`data/metadata/rename_evidence/agenthub_gumloop.json`.

Every value is derived from a file, never typed in, so a reviewer can re-run it
and diff. Four evidence items, **all four hold**:

| id | kind | what it says |
| --- | --- | --- |
| **E1** | `EXACT_STRING_1TO1_BRIDGE` | The short description `a no-code platform for automating workflows with ai` identifies **exactly one** company in the 2024-03-25 spreadsheet (`AgentHub`) and **exactly one** slug in our panel (`gumloop`). |
| **E2** | `PANEL_CONTINUITY` | The `gumloop` chain is in batch `winter-2024`, first observed 2024-10-01 at **team size 2**, matching the **2** founder links the spreadsheet gives AgentHub. 23 snapshots, ending at team 44. |
| **E3** | `THIRD_PARTY_COHORT_PLACEMENT` | The cached RecentFunding accelerator roster holds **4,164 companies across 49 cohorts**. `gumloop` appears **exactly once**, cohort **YC W24**, year 2024. `agenthub` appears **zero times in any cohort**. |
| **E4** | `THIRD_PARTY_GEOGRAPHY_AND_DOMAIN` | Preqin via WRDS (query 11874475) records `Gumloop`, id 652382, `www.gumloop.com`, **BC / Canada** - the province the spreadsheet gives AgentHub (`Vancouver, BC, Canada`), and **not** the San Francisco the YC page shows from the 2025-05-01 snapshot. Two deals, 2024-07-23 Seed and 2025-01-10 Series A. |

E4 is the strongest single item precisely because it is **stale in the right
direction**: an independent commercial database agrees on the current domain
while still carrying the **pre-rename geography**. A coincidental same-name
company would not do both.

### What each item does NOT establish - recorded in the file itself

- E1 does not show that YC declares the rename; it shows a 1:1 correspondence.
- E2 is not identifying on its own: team size 2 is not distinctive.
- E3's absence of AgentHub is **also consistent with the source simply not
  covering it** - the same roster holds only **194 of our 240** W24 companies.
- E4 cannot be strengthened by Preqin's own alias field: `firm_othernames` is
  **`Char(1)`** in this WRDS load and holds nothing.

### The gap: there is NO official YC rename declaration in our data

`official_yc_declaration_present: false`. YC's own `former_names` for `gumloop`
does not list AgentHub - which is exactly why `w24_crosswalk.csv` records
AgentHub with `method=UNMATCHED`. No file in this repository carries a
YC-issued alias for this pair.

| gap | status | how to close |
| --- | --- | --- |
| **G1** official YC rename declaration | **OPEN** | one HTTP request: does `ycombinator.com/companies/agenthub` redirect to `/companies/gumloop`? **Not performed** - this step was offline. |
| **G2** round-level detail for Gumloop | **OPEN** | one API call to `/companies/gumloop`. See section 3. |

So the honest standing of the link is: **four independent corroborations, no
first-party declaration.** That is strong enough to query sources under the new
name, and it is recorded as corroboration rather than as proof.

---

## 2. Step two: offline re-match of the 12

New: `src/funding/rematch_offline.py` -> `data/interim/rematch_offline/`.

The target set is **derived, not hand-listed**: companies the repair gave a new
query candidate **and** that the original benchmark left `AMBIGUOUS_MATCH` or
`COMPANY_NOT_FOUND`. That is 12 companies.

Cache read: **4,164 roster companies, 49 cohorts, 99 cached searches, 176 cached
details**, all local and gitignored. **No network module is imported and a test
asserts it on the parsed import graph.**

### Two exact resolution methods

- **`ROSTER_W24_NAME`** - exact normalised-name match against the cached roster
  **restricted to cohort `YC W24`**. The roster carries **no website field**, so
  a domain check is impossible here. The cohort restriction is what stands in
  for it, and it is strong: a same-name company in another cohort cannot
  collide. This is recorded as such and `matched_website` is left **empty**
  rather than implying a domain check happened - asserted by test.
- **`CACHED_SEARCH_DOMAIN`** - candidates from the cached `/companies?q=`
  responses, keeping only those whose website is one of **our** domains.
  Requires exactly one distinct slug.

Refusals, all live: two methods disagreeing, more than one surviving candidate,
or a slug already matched to a different cohort company. No fuzzy matching, no
"best candidate", no reassignment of another company's slug.

### Per-company result

| company | old | new | why |
| --- | --- | --- | --- |
| **RM-agenthub** | `COMPANY_NOT_FOUND` | **`ENTITY_MATCHED_NO_DETAIL_CACHED`** | `ROSTER_W24_NAME` -> `gumloop` |
| **arcane** | `AMBIGUOUS_MATCH` | **`ENTITY_MATCHED_NO_DETAIL_CACHED`** | `CACHED_SEARCH_DOMAIN` -> `arcane` @ `rohanmehta.com` |
| RM-delve | `COMPANY_NOT_FOUND` | unchanged | no roster hit; cached search for `Delve` returns 0 candidates |
| RM-just-words | `COMPANY_NOT_FOUND` | unchanged | no roster hit, no domain-agreeing candidate |
| RM-lumina-2 | `AMBIGUOUS_MATCH` | unchanged | 10 candidates, none at `lumina-chat.com` or `lumina.sh` |
| RM-maihem | `COMPANY_NOT_FOUND` | unchanged | searches return 0 candidates |
| RM-quantic | `AMBIGUOUS_MATCH` | unchanged | 2 candidates, neither at `quantichq.com` or `quanticresearch.com` |
| aedilic | `COMPANY_NOT_FOUND` | unchanged | 0 candidates despite 4 query domains |
| breez-labs | `AMBIGUOUS_MATCH` | unchanged | 10 candidates, none ours |
| conduit-ai | `AMBIGUOUS_MATCH` | unchanged | 6 candidates, none at `conduit.ai`/`conduit.app`/`hostai.app` |
| speck | `AMBIGUOUS_MATCH` | unchanged | 1 candidate, `speckle.systems`, correctly still refused |
| wuri | `COMPANY_NOT_FOUND` | unchanged | 0 candidates |

### The `arcane` recovery is the wart I flagged, now cutting the other way

The previous log recorded `rohanmehta.com` - a founder's personal site that YC's
directory carried as `arcane`'s website - as a **weak identifier** that a
matcher might wrongly accept. The original benchmark had refused RecentFunding's
sole `Arcane` candidate for exactly that reason:

> single candidate for 'Arcane' rejected: its domain rohanmehta.com is not arcanelabs.ai

The repair added `rohanmehta.com` to our domain set from the panel, so the
candidate now agrees. This is **corroboration, not a loosened rule**: two
independent sources - YC's own directory and RecentFunding - publish the **same
unusual domain** for the **same-named** company. A personal site appearing in
both is not a coincidence a generic domain would produce. Recorded, with the
caveat kept: it rests on a single personal-looking domain and no second
identifier.

---

## 3. The Gumloop gap, stated explicitly

**Gumloop has a roster entry but no round detail.**

| | |
| --- | --- |
| roster entry | present: `gumloop`, `Gumloop`, `YC W24`, 2024, `first_seen` 2026-09-28, `total_raised` **70,600,000** |
| `rf_c_gumloop.json` (round detail) | **ABSENT from the cache** |
| `rf_q_gumloop.json` (search) | **ABSENT from the cache** |

So the identity is recovered and the funding is **not**. `total_raised` is a
**cumulative total, not a dated event**, and converting it into one would
fabricate a round with no date, no stage and no source URL - the exact error the
project already refused for Trellis's undated YC batch deal. A test asserts that
**no event row exists for `RM-agenthub`** and that every event row carries a
date.

What we do independently know about Gumloop's rounds comes from Preqin: Seed
2024-07-23 and Series A 2025-01-10, both in-window. **Those are not counted in
(B)** because (B) measures what this offline re-match produced from the
RecentFunding cache, and because Preqin's amounts are unusable (section 1, E4).
They remain recorded in the WRDS probe log and in the evidence file.

### All 7 gaps

| kind | n | companies |
| --- | ---: | --- |
| `SEARCH_NOT_CACHED` | 5 | `RM-agenthub` (`Gumloop`), `arcane` (`Summoner AI`, `Arcane AI`), `conduit-ai` (`HostAI`), `speck` (`Glance`) |
| `DETAIL_NOT_CACHED` | 2 | `RM-agenthub` (`rf_c_gumloop.json`), `arcane` (`rf_c_arcane.json`) |

Each gap row states how to close it. **Total cost to close all 7: 7 API calls.**
Five of them are searches for names the repair only just made available, so the
original benchmark could not have cached them - this is the repair working, not
a cache defect.

---

## 4. Candidate delta

```
entity resolution   RM-agenthub  COMPANY_NOT_FOUND -> ENTITY_MATCHED_NO_DETAIL_CACHED (gumloop)
                    arcane       AMBIGUOUS_MATCH   -> ENTITY_MATCHED_NO_DETAIL_CACHED (arcane)
funding events      none
Funding Y v1        UNCHANGED, hash-verified
Funding Y v2        NOT created - there is nothing to freeze
```

`ENTITY_MATCHED_NO_DETAIL_CACHED` is a new status introduced here on purpose. It
is **not** one of the five taxonomy values the project already uses, because it
describes a state of **our cache**, not a finding about the source. It must not
be written into any Y dataset; it belongs to this re-match report only.

## 5. Verification

| check | result |
| --- | --- |
| `test_rematch_offline.py` | **31 tests, OK** |
| `test_identifier_repair.py` | **35 tests, OK** |
| existing `test_pilot_skeleton` / `test_pilot_guards` / `test_local_seed_packets` / `test_state_io` | OK |
| window semantics identical to `run_recentfunding_benchmark.in_window` | asserted on all four boundaries (2024-04-04 excluded, 2024-04-05 in, 2026-04-04 in, 2026-04-05 out) |
| cache key identical to the original fetcher | asserted (`q_` + `norm_name` with `_` for space) |
| A >= B, and B backed by real event rows | asserted |
| an entity match alone never counts as funding evidence | asserted |
| no slug stolen from another company; no two companies share a slug | asserted |
| `total_raised` never became an event | asserted |
| no network import; no write outside the output directory | asserted on the parsed AST |
| frozen Funding Y v1, LF-normalised SHA-256 | **unchanged** |
| both scripts rerun byte-identical | asserted |

## 6. What was NOT done

- **No API call, no network request of any kind.** G1 and G2 are left open.
- **No amount recorded or inferred.** Preqin amount semantics remain unconfirmed
  and RecentFunding amounts are only read, never derived.
- Funding Y v1 not modified; **no v2 created**, because no in-window event was
  added.
- `w24_raw_outcomes_24m.csv` and `company_identifiers.csv` still not rewritten.
- The 10 companies that did not resolve were **not** resolved by any weaker
  method. `speck`'s `speckle.systems` candidate is still refused, which is
  correct.

## 7. Decisions needed

1. **Spend 7 API calls to close the 7 gaps?** Two of them (`/companies/gumloop`
   and `/companies/arcane`) would turn the two recovered identities into either
   real dated rounds or a defensible
   `COMPANY_FOUND_NO_EVENT_RETURNED`. `gumloop` is the highest-value single call
   in the project right now: the roster already says 70.6M and Preqin
   independently shows two in-window rounds, so the expected result is a genuine
   Y positive we currently score as unknown.
2. **Is the `arcane` match acceptable** on a single personal-looking domain
   corroborated by two independent sources, or should it require a second
   identifier before it is used?
3. The 52 companies whose identifiers were already correct remain unexplained by
   any identifier defect. Worth a separate look, or accept as genuine source
   absence?
