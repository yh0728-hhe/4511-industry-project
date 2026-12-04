# WRDS funding-source probe: PitchBook refused, Preqin accessible, two-company test

Date: 2026-11-05 (America/New_York). Input commit: `adb14ab`.
Operator: the user was already signed in to WRDS. **No credential, password or
verification code was read, typed, stored or logged by this probe.**

Scope honoured: **no bulk download** (largest result 5 rows / 2 KiB), **no
subscription purchased or requested**, **frozen Funding Y v1 not modified**.
Nothing in `results/verified/funding_y_v1/` was touched.

---

## 1. PitchBook Companies & Deals — NOT ACCESSIBLE

Checked first, as instructed. `/pages/get-data/pitchbook/` returns, for this
institution:

> Sorry, you do not have access to this content.
> At present, your institution does not have access to this content.

All ten PitchBook products are listed as required-but-unsubscribed:

```
pitchbk_companies_deals   pitchbk_fund_returns      pitchbk_investors_funds_lps
pitchbk_other_na          pitchbk_other_row         pitchbk_pe_na
pitchbk_pe_row            pitchbk_people            pitchbk_vc_na
pitchbk_vc_row
```

PitchBook is present in the WRDS catalogue as a vendor (153 indexed items), so
search results are misleading: catalogue presence is not entitlement.
**`pitchbk_companies_deals` is exactly the product we wanted and it is the one
we do not have.** Getting it requires an institutional licence decision, not a
configuration change, so this route is closed under the stated constraints.

## 2. What the institution does have

From the platform's own subscription sidebar. Relevant to startup funding:

| Product | Verdict for our Y |
| --- | --- |
| **Preqin** | **Usable.** Dated VC deals with company website. See section 3. |
| Venture Capital by WRDS | **Adds little.** It is 6 SEC filing datasets (Form D, Form C, Form 1-A/1-K/1-Z, Form D Relationships), not commercial deal data. We already use Form D directly. Form C, Form 1-A and Form D Relationships are genuinely new, but they are filings, not rounds. |
| Bureau van Dijk (Moody's) | Not probed. Orbis-style private-company data; dated VC rounds not expected. |
| Revelio Labs | Not probed. Workforce data — relevant to a team-growth dimension, not to funding. |
| LSEG | Not probed. Former Thomson/Refinitiv; legacy VentureXpert content may sit here. Worth one check. |

Not subscribed: PitchBook. Rejected earlier on evidence and unchanged:
Crunchbase (HTTP 401), Midu, Fliar.

## 3. Preqin Venture Capital Deals — access, freshness, fields

Query form reachable with no entitlement banner:
`/pages/get-data/preqin/deals/venture-capital-deals/`

| Property | Value |
| --- | --- |
| Table | `preqin_deals.preqindealsvc` |
| Schema / library | `preqin_deals` / `preqin` |
| **Last Updated** | **2025-04-18** |
| Stated update frequency | Quarterly |
| **Date Range** | **1937-06-01 to 2025-03-29** |
| Total size | 420.3 MiB |
| Result retention | 2 days |

### 3.1 The decisive limitation: the data stops inside our outcome window

Our outcome window is 2024-04-04 (exclusive) to 2026-04-04 (inclusive). Preqin
deal coverage ends **2025-03-29**.

```
2024-04-04            2025-03-29                      2026-04-04
|---- covered --------->|------- NOT covered ---------->|
      ~359 days                 ~371 days
```

**Preqin can only speak to roughly the first half of the window.** It is usable
as a *positive-evidence* source and is **not** usable to establish absence of
funding anywhere after 2025-03-29. `missing != 0` applies with extra force.

The stated frequency is quarterly but the last update is 2025-04-18, about 19
months before today. Whether this is a paused feed or a licence-tier artefact
is **unknown and should be asked of WRDS Support rather than guessed.**

### 3.2 Available fields (25)

```
portfolio_company_id      deal_date                 ventureid
stage                     currency                  deal_financing_size
deal_financing_size_usd   deal_financing_size_eur   deal_status
investment_status         portfolio_company_name    portfolio_company_website
portfolio_company_state   portfolio_company_country portfolio_company_region
total_known_funding_usd   total_known_funding_eur   firm_about
year_established          firm_othernames           industry_classification
primary_industry          sub_industries            industry_verticals
industry_subverticals
```

Maximum 25 variables per query. `portfolio_company_website` is the field that
makes this source worth using: it allows the same domain-verification
discipline we already apply to RecentFunding.

## 4. The two-company test

One query, 6 company codes, 14 variables, 2015-01-01 to 2025-03-29.
WRDS query **11874475** — Success, **5 rows, 2 KiB**, 33 seconds.
Codes deliberately included every same-name decoy for Delve, so the test also
measures the false-positive hazard.

| portfolio_company_id | deal_date | stage | currency | size | name | website |
| ---: | --- | --- | --- | ---: | --- | --- |
| 652382 | **2024-07-23** | **Seed** | CAD | 3.15 | Gumloop | **www.gumloop.com** |
| 652382 | **2025-01-10** | **Series A** | CAD | 17.85 | Gumloop | **www.gumloop.com** |
| 219404 | 2016-12-15 | Seed | USD | 1.5 | Delve Labs Inc. | www.delvesecurity.com |
| 219404 | 2019-06-26 | Unspecified Round | | | Delve Labs Inc. | www.delvesecurity.com |
| 551846 | 2023-01-03 | Series A | USD | 35.85 | Delve Bio Inc. | www.delve.bio |

Codes 333899 (Delve LLC), 63648 (Delve Networks) and 87888 (Delver Ltd.)
returned **no rows** in the range.

### 4.1 AgentHub / Gumloop — IDENTITY CONFIRMED, two in-window rounds

Preqin's `www.gumloop.com` agrees with our own panel, which records YC slug
`gumloop`, name `Gumloop`, website `https://www.gumloop.com/` in all 23
snapshots from 2024-10-01. Preqin's `BC / Canada` also agrees with the
2024-03-25 spreadsheet's `Vancouver, BC, Canada`. This is a domain match with
two independent corroborations, **not** a name-only match.

Both rounds fall strictly inside 2024-04-04 to 2026-04-04.

**Our frozen Funding Y v1 records this company as `COMPANY_NOT_FOUND`,
`observation_status UNKNOWN`, `observed_event_count 0`,** and the outcome
dataset records `followon_funding_evidence NO_EVIDENCE_FOUND`.

### 4.2 Delve — NOT FOUND in Preqin, and five decoys that must be refused

Our Delve is `getdelve.com` (2024-03-25 spreadsheet), San Francisco, which the
panel shows moving to `delve.co` from the 2025-01-01 snapshot. None of the six
Preqin candidates publishes either domain:

| Candidate | Website | Verdict |
| --- | --- | --- |
| Delve Bio Inc. | www.delve.bio | different company |
| Delve Labs Inc. | www.delvesecurity.com | different company |
| Delve LLC | www.delve.com | no rows |
| Delve Networks | www.delvenetworks.com | no rows |
| Delver Ltd. | — | no rows |
| Bresslergroup / Delve | — | not a VC-funded startup |

Correct status: **`COMPANY_NOT_FOUND`** in Preqin. A name-only matcher would
have produced a false positive here: Delve Bio's 2023 Series A at 35.85 would
have been a pre-decision event attributed to the wrong company. The existing
refuse-on-contradicting-domain rule is what prevents this and should be carried
over to Preqin unchanged.

Delve's absence is **not** strong evidence of no funding: its domain changed in
January 2025 and Preqin's coverage ends 2025-03-29.

### 4.3 Field-semantics caveats found in the returned data — UNRESOLVED

Three issues must be settled before any amount from this source enters an
analysis.

1. **Units are millions, not units.** Values are `3.15`, `17.85`, `35.85`,
   `1.5`. Reading them as dollars understates by a factor of 10^6.
2. **`currency` contradicts the column name.** The column is
   `deal_financing_size_usd`, yet `currency` reads `CAD` for both Gumloop rows.
   Either the value is not USD, or the currency field describes something else.
   **This is unresolved and not safe to guess** — it needs the Preqin data
   dictionary or WRDS Support.
3. **Three hoped-for fields came back entirely empty** on all 5 rows:
   `total_known_funding_usd`, `year_established`, and — most costly —
   **`firm_othernames`**. I expected `firm_othernames` to supply the `AgentHub`
   alias and solve renames. It does not. Preqin indexes the **current** name
   only: a lookup for `AgentHub` returns 20 fuzzy misses (Agentuity, AgentLabs,
   AgentHome, Agentbox) and **no exact match**.

### 4.4 Code Lookup is name-only

Tested directly: `gumloop.com` returns No Results, and `www.delve.bio` returns
No Results even though that exact string is displayed in the result rows. The
lookup index **cannot be searched by domain**. Domain is a *verification* field
available only after retrieval, never a search key in this UI.

Two further defects in that index, recorded so nobody treats it as clean: every
company appears **twice**, and in the duplicate row the fields are **shifted**
— for example `INCORPORATION_STATE: WWW.DELVE.BIO`, `INCORPORATION_COUNTRY: CA`.
**Do not parse that index positionally.**

## 5. Cross-check against our own data — the real finding

The Gumloop result is not mainly a story about Preqin. Checking *why we missed
it* exposes a defect with cohort-wide reach.

```
data/processed/w24_crosswalk.csv
  AgentHub,agenthub.dev,agenthub,,,UNMATCHED,
  Delve,getdelve.com,delve,,,UNMATCHED,

data/interim/funding_source_benchmark/company_identifiers.csv
  RM-agenthub,AgentHub,,,agenthub.dev,,NO,NO,agenthub.dev,AgentHub,left_directory
  RM-delve,Delve,,,getdelve.com,,NO,NO,getdelve.com,Delve,left_directory

data/interim/funding_source_benchmark/recentfunding_yc_roster.csv
  gumloop,Gumloop,YC W24,2024,2026-09-28,70600000
```

**RecentFunding's own roster, already cached in this repository, contains
`gumloop` with `total_raised` 70,600,000.** We queried `AgentHub` and got
`COMPANY_NOT_FOUND`. The source held the company the whole time; the query name
was wrong.

`sample_group left_directory` and `in_yc_directory_at_cutoff FALSE` are also
**wrong for both companies**: the panel holds `gumloop` for 23 snapshots and
`delve` for 18. Neither left the directory. Both renamed.

This is the root cause reported in `coordination/results/T001.md` section 4 and
deliberately left unfixed there, now shown to cost real positives. It is two
separable defects.

**Defect A — identifier propagation (fixable offline, zero API calls).**
`current_name` and `current_domain` are taken from `w24_crosswalk.csv`, which is
blank wherever the crosswalk failed, even though the panel already holds the
post-rename name and domain. Delve is the clean case: slug `delve` never
changed, and survival and team size resolved correctly through the entity chain
(`Active`, team 33), yet its query set still contains only `getdelve.com` and
never the `delve.co` the panel has held since 2025-01-01. **Every source we
query is being asked the wrong question for these companies.** 65 companies are
candidates: 38 `AMBIGUOUS_MATCH` plus 27 `COMPANY_NOT_FOUND`.

**Defect B — unlinkable rename (structural, not a bug).** AgentHub to Gumloop
changed **name, YC slug and domain simultaneously**: `AgentHub` to `Gumloop`,
`agenthub` to `gumloop`, `agenthub.dev` to `gumloop.com`. The union-find chain
has no shared key to join on. Our panel's earliest snapshot is **2024-10-01**,
190 days after the 2024-03-25 cohort file, and the rename happened inside that
gap. No amount of care in the chain code recovers this from the panel alone; it
needs an external bridge, and `firm_othernames` has just been shown not to be
one. `RM-agenthub` is consequently still `survival UNKNOWN` with no team-size
observation, despite the company being plainly alive at team 44 in the
2026-10-01 snapshot under its new slug.

Whether the yc-oss daily snapshot history reaches back before 2024-10-01 is
**not established** and is the thing to check. If it does, a daily series closes
the 190-day gap and makes Defect B tractable. If it does not, Defect B needs a
different bridge.

## 6. Proposed matching path for the 240 — for review, NOT executed

Preqin cannot be matched by domain through the web UI (section 4.4), so the
shape is the same as RecentFunding's, with one addition.

1. **Fix Defect A first.** Rebuild `query_names` and `query_domains` from the
   latest panel record of each entity chain instead of from the crosswalk. This
   is offline and costs no API calls. Re-running the *existing* RecentFunding
   cache against corrected names is the cheapest possible test of the thesis,
   and `gumloop` is a ready-made positive control with a known expected answer.
2. **Then resolve Preqin ids by name** via Code Lookup, accepting a candidate
   only when `portfolio_company_website` agrees with a panel domain for that
   chain. Keep the refuse-on-contradicting-domain rule; `Delve Bio` becomes a
   regression test exactly as `lantern.dev` versus `lanternhq.com` already is.
3. **Query deals in id batches**, 14 variables, window 2024-04-04 to
   2025-03-29 — the true intersection of our window and Preqin's coverage,
   reported as such and never presented as a 24-month answer.
4. **Scale through WRDS Cloud SQL, not the web form.**
   `preqin_deals.preqindealsvc` is a 420 MiB Postgres table and the account has
   a Jupyter instance provisioned. SQL can filter on
   `portfolio_company_website` directly, which the web UI cannot.
   **Untested in this probe** — a recommendation, not a verified capability.
5. **Union, never overwrite.** Preqin becomes a third source beside
   RecentFunding and Form D, deduplicated by the existing 75-day and 120-day
   rules. If totals change, freeze **Funding Y v2** beside v1.

## 7. Permission and usage limits recorded

- PitchBook: no entitlement, all 10 products. Needs an institutional licence.
- Preqin: queryable; results retained 2 days; 25 variables per query.
- WRDS Terms of Use apply to every extract, and per-database restrictions may
  also apply. Required citation: *Wharton Research Data Services. "WRDS"
  wrds.wharton.upenn.edu, accessed 2026-11-05.*
- Whole-database scans are offered by the form but warned as slow; not used.
- The browser pane blocked the results tab the form tried to open; results were
  read through the Query Manager instead. Harmless, but it means this flow
  cannot be driven headlessly without handling that.

## 8. What was NOT done

- **No file was downloaded.** The `.htm` output was read in the browser.
- `results/verified/funding_y_v1/` is unmodified. No Y label was created or
  changed.
- **No Preqin event has been added to any dataset.** Gumloop's two rounds are
  recorded **in this log only** and are not in `w24_raw_outcomes_24m.csv`.
- Defects A and B are reported, not fixed.
- LSEG, Bureau van Dijk and Revelio Labs were not probed.
- The currency/unit contradiction in section 4.3 is unresolved.

## 9. Decisions needed

1. Do we fix Defect A across all 65 affected companies now? It is offline,
   zero-cost, and currently the highest-value unblocked step in the project.
2. Do we accept a source whose coverage ends 2025-03-29 as a *positive-only*
   contributor, with the half-window limitation stated in the write-up?
3. Should the institution be asked about PitchBook access, and about why Preqin
   last updated 2025-04-18 against a quarterly schedule?
