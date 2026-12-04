# Historical X from Crunchbase: prior funding, at zero API cost

Date: 2026-11-05 (America/New_York). **0 API calls** — built entirely from the
responses already cached by the Y collection.

---

## 1. The leakage rule this obeys

Crunchbase returns **today's** record. Most of its fields are therefore
unusable as X, because they incorporate everything that happened after
2024-04-04. Only two kinds survive the cutoff:

- `founded_on` — a fact about the past that later events do not revise;
- a round whose `announced_on` is on or before 2024-04-04 — an event a real
  investor at Demo Day could have known about.

Everything else is dropped, and the exclusion list is written into the
manifest so it is auditable rather than implied:

| excluded | why |
| --- | --- |
| `short_description` | current description; companies pivot |
| `category_groups` | current tags, revised over time |
| `operating_status` | this is the outcome, not an input |
| `num_funding_rounds`, `funding_total` | current totals; include post-cutoff money |
| `last_funding_at`, `last_funding_type` | by definition the most recent round, often post-cutoff |
| `website_url` | current site; used to resolve identity, never as a feature |

## 2. An evidence tier this is NOT

These rows are tagged **`RETROSPECTIVELY_RECORDED`** and must not be merged
into the existing "dated source" count without that distinction.

A Wayback capture of a YC page from March 2024 **is what that page said in
March 2024**. A Crunchbase record of a 2023 round is **what Crunchbase says
today about 2023**. The event is dated pre-cutoff; the record is not. A round's
date and amount are rarely revised, but an investor can be added to an old
round years later.

## 3. Coverage

| | n | share |
| --- | ---: | ---: |
| at least one pre-cutoff round | **201** | 83.8% |
| a founding date | 221 | 92.1% |
| **any prior-funding evidence** | **221** | **92.1%** |
| pre-cutoff rounds | 229 (216 with an amount) | |

## 4. Coverage is not information — the amount feature barely discriminates

This is the part that matters more than the 92.1%.

- **179 of the 216 priced rounds are exactly $500,000** — the YC batch deal.
- Prior total raised: median **$0.50M**, and the **75th percentile is also
  $0.50M**.
- Only **27 of 240** companies raised anything beyond the YC deal.

So "how much had they raised by Demo Day" is nearly constant across the cohort
and carries little signal. Reporting 92.1% coverage without this would
overstate what was gained.

### What does discriminate

| feature | n | share |
| --- | ---: | ---: |
| **had a NON-YC investor before Demo Day** | **121** | **50.4%** |
| raised beyond the YC deal | 27 | 11.2% |
| precise founding date → age at decision | 148 | 61.7% |

Y Combinator backs every company in the cohort, so its presence carries no
information; whether anyone **else** had already backed the team is a near
50/50 split, which is the most discriminating state a binary feature can be in.
165 distinct prior investors appear, led by Pioneer Fund (36), Eight Capital
(31), Liquid 2 Ventures (13) and SBXi (12).

## 5. Two data traps found in the field, not assumed

**Five companies carry a founding date AFTER the decision date** — HeyPurple,
Marblism, phospho, OpenCopilot and Pythagora, all `2025-01-01` or `2026-01-01`
with precision marked `day`. That is impossible for a W24 company. A negative
company age must never reach a model, so these are voided and flagged
`NO_AFTER_CUTOFF` rather than left in the file.

**Sixty-eight companies have `precision: year`**, stored as 1 January. A
day-level age computed from that is spurious to ±365 days, so the day figure is
withheld for them and only a year-level age is given, flagged `YEAR_ONLY`.

Final `founded_usable`: 148 YES, 68 YEAR_ONLY, 5 NO_AFTER_CUTOFF, 8 NO_DATE.
Zero negative ages remain.

## 6. Output

```
data/interim/historical_x/x_prior_funding_company.csv   240 rows
data/interim/historical_x/x_prior_funding_rounds.csv    229 pre-cutoff rounds
data/interim/historical_x/x_prior_funding_manifest.json
```

## 7. Not done

- **No founder or people data.** Crunchbase holds job histories with start
  dates, which would be legitimate X where the role began before the cutoff.
  That needs new API calls and has not been run.
- These features are **not** merged into the existing 240 historical packets.
  They are published beside them so the evidence-tier distinction in section 2
  survives the merge decision rather than being lost in it.

## 8. Founders and prior experience — 23 API calls, modest yield

### The point-in-time rule, applied to people

Crunchbase's `is_current` means current **today**, not current at Demo Day.
Using it would import two years of hindsight — a VP who joined in 2025 would
be counted as part of the team an investor saw in April 2024. So a role counts
only when

```
started_on <= 2024-04-04  AND  (ended_on is empty OR ended_on > 2024-04-04)
```

and a role with no start date is excluded, because it cannot be placed in time.

### Coverage

| | n | share |
| --- | ---: | ---: |
| jobs returned for our companies | 375 | |
| roles demonstrably held at the cutoff | 314 | |
| companies with any person placed at the cutoff | **156** | 65.0% |
| companies with a named founder | **130** | 54.2% |
| **companies with a repeat founder** | **17** | 7.1% |

### What this actually adds — less than the coverage suggests

The 2024-03-25 cohort spreadsheet **already names founders for 238 of 240
companies**, from a genuinely dated snapshot, while Crunchbase places a person
at the cutoff for only 156. **This does not improve founder identity.** Our own
dated file is better.

What it adds is **prior experience**, which the spreadsheet lacks — and that is
thin:

| prior organisations per company | companies |
| ---: | ---: |
| 0 | 125 |
| 1–2 | 16 |
| 3–5 | 11 |
| 9 or 14 | 2 |

So roughly **29 companies gain any prior-organisation information**, of which
**17 have a founder who had founded something before**. Twenty-three calls for
about twenty-nine companies' worth of new signal.

It is worth having anyway, because a repeat founder is one of the few features
a real investment committee weighs heavily, and the specific prior companies
are substantive: Double's founders came from Tesla and Orbiter; Abel's from
Airbnb and Netflix; Marr Labs' from DoorDash and Maluuba; Hatchet's from
Porter and Ursa.

### The precision trap again, and how much it costs

Role start dates are 270 month-precision, 30 year-precision, only 14
day-precision. A month-precision `2024-04` could be any day in April and a
year-precision `2024` any day that year — either may in fact fall after the
cutoff.

**Seven roles of 314 (2.2%) carry that risk** and are flagged
`cutoff_boundary_risk = YES` rather than silently admitted or silently dropped.

### Headcount here is a floor, not a measurement

314 roles across 240 companies is about 1.3 people each, against the two to
three founders these companies actually have. Crunchbase covers founders and
executives far better than junior staff. `people_at_decision` is therefore a
**floor** on team size and must never be used as team size; the YC panel
remains that source.

### Output

```
data/interim/historical_x/x_founders_company.csv   240 rows
data/interim/historical_x/x_founders_people.csv    314 roles held at the cutoff
data/interim/historical_x/x_founders_manifest.json
```
