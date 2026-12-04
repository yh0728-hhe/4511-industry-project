# Offline identifier repair: 238/240 resolved, 21 companies gain a query candidate, nothing lost

Date: 2026-11-05 (America/New_York). Input commit: `cd2f1f5`.

**Zero external API calls. No amount recorded anywhere. Frozen Funding Y v1
untouched and hash-verified. No fuzzy name matching.**

Follows `2026-11-05_wrds_funding_source_probe.md`, which showed that the reason
we recorded AgentHub/Gumloop as `COMPANY_NOT_FOUND` with 0 events was ours, not
the sources': we queried the 2024 name while RecentFunding's own cached roster
already held `gumloop` with `total_raised` 70,600,000.

---

## 1. What was repaired

`build_company_identifiers.py` takes `current_name` / `current_domain` from
`w24_raw_outcomes_24m.csv`, which takes them from `w24_crosswalk.csv`. Wherever
the crosswalk failed those fields are blank, so the query set held only the
2024-03-25 identifiers - even where our own panel had published the post-rename
name and domain for two years.

New, additive, read-only-input script: `src/funding/repair_company_identifiers.py`.
It rebuilds each company's query identifiers from the entity chains in our own
committed panel and records, for every link it asserts across a name, slug or
domain change, the evidence that justifies it.

### Resolution tiers, strongest first

| Tier | Evidence | n |
| --- | --- | ---: |
| `T1_SLUG` | the 2024-03-25 YC slug is present in the panel | **215** |
| `T1_DOMAIN` | the 2024-03-25 domain is present in the panel | **5** |
| `T2_CROSSWALK` | `w24_crosswalk.csv` asserts the link and states its method; for 53 cohort rows that method is `former_name`, i.e. the live yc-oss record for the new slug declares the 2024 name in its own `former_names` field | **17** |
| `T3_ONELINER` | exact short-description string match, unique on both sides | **1** |
| `UNRESOLVED` | nothing resolved; reason recorded | **2** |

`T1_NAME` exists in the code and fired for nobody, which is the right outcome:
every company that would have matched on name alone matched on a stronger key
first.

### Nothing is merged on a fuzzy basis

Every link is an exact match on a normalised key. No edit distance, no token
overlap, no substring, no "best" candidate. Two independent guards, both live in
the code and both tested:

- a chain holding two records in one snapshot is two companies, so it is
  refused;
- a panel chain belongs to exactly one cohort company. Where two companies hold
  a candidate for the same chain, it goes to the one whose candidate is at the
  **stronger tier**; an exact tie at the same tier is genuinely undecidable and
  is refused for **both** rather than guessed.

On the real data **0 links were refused** - there is currently no over-merged
chain in the panel and no contested root. The guards are therefore proved on
synthetic panels in the test suite rather than by live firings, which is stated
here so nobody mistakes "nothing was refused" for "nothing was checked".

## 2. A defect found and fixed mid-repair

The first working version resolved on the **first** matching key and stopped.
That was wrong for every company whose rename split its panel history into two
fragments with no shared key. `tuesday-labs` resolved on the decision-date slug
`adagy-robotics`, found only the pre-rename fragment, and reported:

```
current_name = "Adagy Robotics"      <- the 2024 name, labelled as current
```

for a company the crosswalk already knew had become Tuesday Labs. **35 companies
were affected.** The query sets were still safe, because pre-repair values are
appended unconditionally, but `current_name` / `current_domain` were mislabelled.

Fixed by merging **every** candidate chain, subject to the same guards - the
approach `build_raw_outcomes.chain_for` already uses. `tuesday-labs` now merges
two roots via `T1_SLUG|T2_CROSSWALK`:

```
observed_names   Adagy Robotics | Tuesday Labs
observed_domains adagyrobotics.com | tuesdaylabs.com
current          Tuesday Labs / tuesdaylabs.com  @ 2026-10-01
query_names      Tuesday Labs | Adagy Robotics | Tuesday Lab
```

`query_names` keeps `Tuesday Lab` as well: yc-oss's live `name` and the panel's
`name` disagree on the plural, and a lookup should be allowed to try both.
**35 companies now merge more than one root; panel-vs-live `current_name`
disagreements went from 35 to 0.** This is covered by two regression tests.

## 3. Before and after

| | before | after |
| --- | ---: | ---: |
| resolved to a panel chain | — | **238 / 240** |
| `current_domain` blank | **23** | **2** |
| `current_name` blank | **19** | **2** |
| companies reporting a stale name as current | **35** | **0** |
| total query domains across the cohort | 322 | **346** |
| total query names across the cohort | 459 | **463** |
| companies gaining at least one new query domain | — | **20** |
| companies gaining at least one new query name | — | **4** |
| companies gaining either | — | **21** |
| **companies losing any name or domain** | — | **0** |

The repair is strictly additive by construction and by test: every pre-repair
query name and domain is asserted to still be present afterwards, and the
decision-date name and domain are asserted to be present for every company.

### The honest headline number

Of the **64** companies RecentFunding left as `AMBIGUOUS_MATCH` (37) or
`COMPANY_NOT_FOUND` (27):

- **12** now have at least one query candidate they did not have before
  (6 previously `COMPANY_NOT_FOUND`, 6 previously `AMBIGUOUS_MATCH`);
- **52** had correct identifiers all along, so their failure is **not** an
  identifier problem and this repair will not change their outcome.

The earlier probe log said "65 companies are candidates for the same defect".
**That overstated it.** The identifier defect explains **12 of 64**, not all of
them. The remaining 52 need a different explanation - most plausibly genuine
absence from the source, or same-name ambiguity that no identifier of ours can
resolve.

### Examples of newly added query domains

| company | added |
| --- | --- |
| `RM-agenthub` | `gumloop.com` |
| `RM-delve` | `delve.co` |
| `feldy` | `tryaether.co`, `aethergtm.com`, `aethernrg.com` |
| `aedilic` | `saysoapp.com`, `gpudeploy.com` |
| `brainbase-labs` | `usebrainbase.com` |
| `aidy` | `aidygov.com`, `tryaidy.com` |

## 4. The two instructed positive controls

### AgentHub to Gumloop - name, slug and domain all changed at once

```
name_at_decision     AgentHub          domain_at_decision   agenthub.dev
slug_at_decision     agenthub
current_name         Gumloop           current_domain       gumloop.com
current_slug         gumloop           current_obs_snapshot 2026-10-01
resolution_tier      T3_ONELINER
evidence_key         oneliner:a no-code platform for automating workflows with ai
evidence_snapshot    2024-10-01
query_names          Gumloop | AgentHub
query_domains        gumloop.com | agenthub.dev
```

Nothing in `agenthub` / `agenthub.dev` / `AgentHub` appears anywhere in the
panel, and the crosswalk is `UNMATCHED`, so no stronger tier could resolve it.
The bridge is the exact short description, which is **checkable by hand** and is
tested as such: the string occurs for exactly one company in the 2024-03-25
spreadsheet (`AgentHub`) and for exactly one slug in the panel (`gumloop`).

### Delve - domain changed, slug did not

```
resolution_tier      T1_SLUG           evidence_key   slug:delve
observed_domains     getdelve.com | delve.co      (oldest first)
query_domains        delve.co | getdelve.com      (newest queried first)
current_obs_snapshot 2026-02-08
```

`delve.co` has been in the panel since the 2025-01-01 snapshot and had never
been offered to any source. The old `getdelve.com` is preserved.

## 5. Rejection tests - the same-name companies must stay refused

The refuse-on-contradicting-domain rule was already applied inline at
`run_recentfunding_benchmark.py:201`. It is now a named, doctested function,
`domain_contradicts(query_domains, candidate_domain)`, so the Preqin matcher can
reuse the identical test instead of reimplementing it.

Every same-name candidate Preqin returned for the query "Delve" is asserted to
be **refused** against `RM-delve`'s repaired domains:

| candidate | website | result |
| --- | --- | --- |
| Delve Bio Inc. | www.delve.bio | **REFUSED** |
| Delve Labs Inc. | www.delvesecurity.com | **REFUSED** |
| Delve LLC | www.delve.com | **REFUSED** |
| Delve Networks | www.delvenetworks.com | **REFUSED** |

Also asserted:

- our own `delve.co` and `getdelve.com` are **not** refused;
- `lantern.dev` vs `lanternhq.com` is still refused (the original false-match
  regression, kept live);
- holding no domain is **not** treated as a contradiction - it means the name is
  all we have and the caller must mark the match unverified, not accept it;
- `norm_name("Delve Bio Inc.")` is `delve bio`, **not** `delve`: legal suffixes
  are stripped, descriptive words are not;
- `AgentHub` does not equal `Agentuity`, `AgentLabs`, `AgentHome` or `Agentbox`
  - the 20 fuzzy near-misses the Preqin lookup returned;
- a truncated panel one-liner is never usable as evidence.

## 6. Still unresolved - 2 companies

| company_id | name | domain | slug | reason |
| --- | --- | --- | --- | --- |
| `RM-skygaze` | Skygaze | skygaze.io | skygaze | `NO_PANEL_MATCH` |
| `RM-tatara` | Tatara | tatara.ai | tatara | `NO_PANEL_MATCH` |

Neither appears in the panel under any identifier, the crosswalk has no link,
and no unclaimed chain ever published their exact short description. Their
decision-date name and domain remain queryable; they are simply not
cross-linkable from committed data. **No guess was recorded for either.**

## 7. Preqin amount fields - semantics UNCONFIRMED, so amounts left blank

Checked, as instructed, before deciding:

| source | what it says about `deal_financing_size_usd` / `currency` |
| --- | --- |
| WRDS table dictionary (`preqin_deals.preqindealsvc`) | every variable's **Description is `None`** |
| Preqin Searchable Data Glossary | page body **empty** |
| Preqin Data Dictionary | page body **empty** |
| WRDS Overview of Preqin | 4,088 characters, **no mention** of financing size, currency or units |

The table dictionary did however settle something else. Field lengths expose
four columns as structurally degenerate in this WRDS load, not merely empty for
our test rows:

```
total_known_funding_usd   Char, length 1
total_known_funding_eur   Char, length 1
year_established          Char, length 1
firm_othernames           Char, length 1
industry_subverticals     Char, length 1
```

`firm_othernames` being `Char(1)` means **Preqin cannot help with renames at
all** in this load - a one-character column cannot hold an alias. That closes
the option the probe log had flagged as worth checking.

Combined with the observed contradiction (`currency` = `CAD` inside a column
named `_usd`, values plainly in millions), amount semantics are **not
confirmed**. Per instruction, **no amount is recorded anywhere by this repair**:
there is no amount column in any output file, the manifest records
`amounts_written: 0`, and a test asserts both.

Secondary discrepancy noted, not resolved: the product page gives the deal date
range as `1937-06-01 - 2025-03-29`, the table page as `1956-06-01 - 2025-03-29`.

## 8. Outputs

All new files. Nothing existing was modified.

```
src/funding/repair_company_identifiers.py          the repair, offline
src/funding/tests/test_identifier_repair.py        35 tests
data/interim/identifier_repair/
    company_identifiers_repaired.csv       240 rows, 25 columns
    identifier_repair_before_after.csv     240 rows, the comparison
    identifier_repair_unresolved.csv         2 rows, with reasons
    identifier_repair_evidence.csv         273 rows, one per asserted link
    identifier_repair_manifest.json        input hashes, counts, policies
```

`company_identifiers_repaired.csv` keeps the old identity in its own columns
(`name_at_decision`, `domain_at_decision`, `slug_at_decision`), the full
observed history oldest-first (`observed_names`, `observed_domains`,
`observed_slugs`), and the provenance of every link (`resolution_tier`,
`merged_tiers`, `evidence_key`, `evidence_snapshot`, `evidence_source`,
`chain_root`, `chain_roots_merged`, `refused_links`).

## 9. Verification run

| check | result |
| --- | --- |
| `test_identifier_repair.py` | **35 tests, OK** |
| module doctests | **OK** (4 assertions) |
| `normalize.py` doctests | **OK** |
| existing `test_pilot_skeleton.py` | OK |
| existing `test_pilot_guards.py` | OK |
| existing `test_local_seed_packets.py` | OK |
| existing `test_state_io.py` | OK |
| rerun produces byte-identical outputs | **asserted and passing** |
| frozen Funding Y v1, LF-normalised SHA-256 | **unchanged** (`company_labels.csv` `889aa20d...`, `manifest.json` `a016ec22...`) |
| `git diff HEAD` on all four input files | **empty** |
| no network import in the repair module | asserted on the parsed import graph |
| no write target outside the output directory | asserted on the parsed AST |
| no amount column in any output | asserted |

## 10. What was NOT done

- **No source was re-queried.** The 12 newly-expanded companies are
  **candidates**, not recovered positives. Nothing about Funding Y has changed.
- `w24_raw_outcomes_24m.csv`, `company_identifiers.csv` and the frozen v1 are
  **not** updated to use the repaired identifiers. The repair is published
  beside them for review first.
- No Preqin data was fetched in this step, and no amount was recorded.
- The two unresolved companies were not resolved by any weaker method.

## 11. Known wart, recorded rather than silently fixed

`arcane`'s panel-published website is `rohanmehta.com` - a founder's personal
site that YC's directory carried as the company URL between the 2024-12-01 and
later snapshots. It is faithful to the source, so it is kept, but it is a weak
identifier: a funding record at that domain would be accepted by
`domain_contradicts`. Any matcher using these domains should require name **and**
domain agreement for a personal-looking domain rather than accepting on domain
alone. Not changed here, because suppressing it would mean overriding committed
source data on a judgement call.

## 12. Proposed next step - for review, not started

Re-run the matcher **offline against the existing RecentFunding cache only, zero
new API calls**, using the repaired query sets, and report how many of the 12
change status. `gumloop` is a positive control with a known expected answer: its
roster entry is already in `recentfunding_yc_roster.csv`. If and only if any
in-window event is added, freeze **Funding Y v2** beside v1, never overwriting.
