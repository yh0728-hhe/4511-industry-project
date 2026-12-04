# Crunchbase: Y coverage 22.5% → 95.0%, and what the negative is actually made of

Date: 2026-11-05 (America/New_York). Input commit: `56e78fe`.

Crunchbase API key supplied by the sponsor. **290 API calls spent.** Frozen
Funding Y v1 untouched. No key and no raw Crunchbase response is committed.

---

## 0. Result

| | before | after |
| --- | ---: | ---: |
| **Y coverage** | 54/240 = **22.5%** | **228/240 = 95.0%** |
| companies with in-window funding | 54 | **90** |
| in-window events | 66 | **124** |
| events with an amount | 45 | **93** |
| events with investors | — | **118** |
| unknown | 186 | **12** |

Funding now sits alongside the other outcome dimensions instead of far below
them: survival 95.0%, team growth 97.1%, acquisition 98.3%, **funding 95.0%**.

**Why this worked when nothing else did.** Every earlier source could only
confirm positives. Crunchbase additionally supports a defensible **negative**:
once a company resolves and its rounds are enumerated, "no round inside the
window" is a statement about a registry that YC companies and their investors
actively maintain. That is what moved the number, not finding more positives.

## 1. Method

**Resolution is domain-only.** Each company's domains are tried newest first
and the first domain resolving to exactly one organisation wins.

Permalink guessing was tested and **rejected**: on 10 companies it resolved 8
but only 3 were the right company — `airfront` returns airfront.co.jp, `dawn`
returns dawn.com. A guessed permalink silently returns a different company with
a similar name.

A first pass also unioned every domain of a company and refused any company
whose domains produced two permalinks. That was wrong and cost 9 false refusals
in a 30-company sample: a **retired domain can now belong to someone else**, so
the union holds two organisations even when the current domain resolves
cleanly. Fixed to newest-first-wins. Two organisations sharing **one** domain
is real ambiguity and is still refused.

**Rounds batch, resolution does not.** `domain_eq` rejects multiple values
(`CS111 unsupported predicate value count`), so resolution costs one call per
domain tried — 280 calls for 240 companies. But
`funded_organization_identifier` with `includes` accepts a list of permalinks,
so all 228 resolved companies' rounds came back in **10 calls**.

**Every response is cached on disk.** The key is the sponsor's, so a re-run
costs nothing. The cache is gitignored and not redistributed.

## 2. Round sequence and amounts are now recorded

Previously we held date, type and amount but no round ordinal. Each in-window
event now carries both:

```
round_ordinal_in_window   position among this company's IN-WINDOW rounds
round_ordinal_overall     position among ALL rounds the registry holds
rounds_overall            how many rounds the company has in total
announced_on  investment_type  money_raised_usd  investors
```

Why both: a second seed is not a Series B, and a round that is the company's
third overall but its first inside the window means something different from a
first-ever round.

| in-window ordinal | n | | investment_type | n |
| --- | ---: | --- | --- | ---: |
| 1st | 90 | | seed | 87 |
| 2nd | 26 | | series_a | 18 |
| 3rd | 6 | | pre_seed | 6 |
| 4th | 1 | | series_b | 3 |
| 5th | 1 | | other | 10 |

Amounts: 93 of 124 events carry one. Total **$1,566.7M**, median **$4.50M**.

Worked examples:

```
RM-agenthub (Gumloop)
  in-window 1 / overall 1 of 4   2024-07-23  seed      $3,104,711
  in-window 2 / overall 2 of 4   2025-01-10  series_a  $17,000,000
  in-window 3 / overall 3 of 4   2026-03-12  series_b  $50,000,000

RM-delve (recorded COMPANY_NOT_FOUND in every earlier source)
  in-window 1 / overall 2 of 3   2025-01-28  seed      $3,300,000
  in-window 2 / overall 3 of 3   2025-07-22  series_a  $32,000,000
```

Delve's overall-ordinal 2 and 3 are the point: its first round is the YC batch
deal, which Crunchbase dates 2024-02-27 — before our window — and which is
therefore correctly excluded as prior funding.

## 3. The sponsor's warning, tested at n=240

The sponsor cautioned that a dead company often has no Crunchbase record, so
absence of funding data could be confounded with death. We tested it against
our own survival panel.

| y_class | n | Inactive | share |
| --- | ---: | ---: | ---: |
| FUNDED_IN_WINDOW | 90 | 0 | 0% |
| **RESOLVED_NO_IN_WINDOW_ROUND** | 116 | **15** | **13%** |
| RESOLVED_NO_ROUNDS_RECORDED | 22 | 1 | 5% |
| **UNRESOLVED** | 12 | **0** | **0%** |

Cohort baseline: 16 of 240 Inactive = 6.7%.

**The stated mechanism does not hold.** The 12 companies Crunchbase could not
resolve are 11 Active and 1 Uncertain — **not one is Inactive**. Dead companies
are in Crunchbase.

**But the underlying concern is real, in two other places.**

1. **The negative is enriched for dead companies.** `RESOLVED_NO_IN_WINDOW_ROUND`
   is 13% Inactive against a 6.7% baseline, roughly double, and **15 of the
   cohort's 16 Inactive companies land in that one bucket**. This is not a data
   artefact — failing to raise and dying are genuinely related — but it means
   that using "no funding" as the Y negative is partly measuring survival. The
   two outcome dimensions are not independent and must not be reported as if
   they were.
2. **Crunchbase is unreliable about death.** Its own `operating_status` marks
   only **6** of our companies closed, where our YC panel records **16**
   Inactive. So the sponsor is right that Crunchbase under-reports death — it
   shows up in a stale status field, not in missing records. Our panel remains
   the better survival source, which is why the website-freshness measure below
   was built as an independent third.

## 4. Website freshness — an independent death signal

Also suggested by the sponsor: observe whether a company's website has stopped
being updated. Implemented free, with no API quota, using the Wayback CDX API.

**Why content digests rather than captures.** A site can be archived hundreds
of times without a byte changing, so "last archived" says nothing. CDX returns
a content `digest` per capture, and `collapse=digest` keeps only captures where
the content actually changed. The last such capture is the last real update.

For each company we record the first and last content change, the last change
before the 2026-04-04 cutoff, days stale at cutoff, and the number of content
changes inside the outcome window.

**What it is for, stated plainly.** It is a death/abandonment signal, **not** a
funding signal. Its two uses are a second survival source independent of the YC
directory, and a guard on the funding negative: if companies with no in-window
round are disproportionately stale, "no funding" is partly "died and stopped
being tracked."

**Honest limits.** A static marketing page that never changes is not a dead
company, and a page with a rotating banner changes daily while the company is
dead. This is a weak signal for use in aggregate, never to label one company,
and absence of captures is not absence of a website.

### Results, 240 companies, 240 CDX fetches, zero API quota

| freshness at cutoff | n | Inactive | share |
| --- | ---: | ---: | ---: |
| FRESH | 203 | 10 | 5% |
| STALE_6_12M | 9 | 2 | **22%** |
| STALE_OVER_1Y | 17 | 3 | **18%** |
| NO_CHANGE_BEFORE_CUTOFF | 6 | 0 | 0% |
| NO_CAPTURES | 2 | 1 | 50% |
| FETCH_FAILED | 3 | 0 | 0% |
| *cohort baseline* | *240* | *16* | *6.7%* |

**The signal works.** A company whose site had not changed for six months or
more is roughly three times as likely to be Inactive in our panel. The stale
buckets are small (n = 9 and 17), so this is directional, not precise.

### And it confirms the sponsor's concern, in the form section 3 identified

| y_class | n | stale over 6 months |
| --- | ---: | ---: |
| FUNDED_IN_WINDOW | 90 | 5 (**6%**) |
| **RESOLVED_NO_IN_WINDOW_ROUND** | 116 | 17 (**15%**) |
| RESOLVED_NO_ROUNDS_RECORDED | 22 | 2 (9%) |
| UNRESOLVED | 12 | 2 (17%) |

Companies with no in-window round are **two and a half times** as likely to
have an abandoned website. The continuous form of the measure separates them
too: companies funded in the window made a median of **33** content changes
during it, against **22** for those with no in-window round.

**Conclusion.** Three independent measures — our YC survival panel, Crunchbase's
own operating_status, and website abandonment — all say the same thing: the
funding negative is partly a death signal. That is not a defect in the data; it
is a real relationship. But it means `RESOLVED_NO_IN_WINDOW_ROUND` must not be
presented as a clean "chose not to raise" label, and any model evaluation using
it has to say so.

## 5. What is still open

- **12 companies unresolved, and the reason is a defect in our own method.**
  A name search for these 12 (12 calls) found that several DO have Crunchbase
  records at **exactly the domain we queried**: `alai` at `getalai.com`,
  `upsolve-ai` at `upsolve.ai`, `toma` at `toma.com`, `pointone` at
  `pointone.com`. So `domain_eq` has false negatives, and **95.0% is a floor,
  not a ceiling.** The cause is not established.

  None of the 19 candidates was accepted automatically. `pointone` is the
  reason to be careful: two different organisations both publish
  `pointone.com`, one in New York and one in Austin, which is exactly the
  collision this project has refused since the Pax Labs / JUUL incident. The
  candidates are written to
  `data/interim/crunchbase/crunchbase_unresolved_name_candidates.csv` with the
  corroborating fields — founded year, location, description, status — that a
  person needs to judge them.
- **22 companies resolved with no rounds recorded at all.** 20 of them are
  Active and Crunchbase marks them active. Whether this means "never raised" or
  "not tracked" is not established.
- **No Y version has been frozen.** Funding Y v1 is unchanged and
  hash-verified. Whether `RESOLVED_NO_IN_WINDOW_ROUND` may be used as a
  negative label — given section 3 — is a decision for the team, not something
  this run should make silently.

## 6. Licensing and quota

Crunchbase data may not be redistributed. The raw API responses are written
only to a gitignored cache and are **not** committed; the key lives in a `.env`
outside this repository and is never printed or logged. Derived per-company
fields and the in-window event table are committed to this private development
repository for the research use the project requires.

290 calls were spent against the sponsor's quota: 280 for resolution and 10 for
all round enumeration. A re-run costs nothing because every response is cached.

## 7. Recovery pass: the false negatives, chased without lowering the bar

41 further calls, name-searching the 34 companies that were either unresolved
(12) or resolved to a record holding no rounds at all (22).

**The acceptance rule was not relaxed.** A name-search candidate is accepted
only when its website domain is one of ours - the same domain evidence as
before, reached through a different query. A candidate whose domain differs is
refused however well the name matches, and two organisations publishing one of
our domains is refused outright.

| outcome | n | meaning |
| --- | ---: | --- |
| SAME_RECORD | 12 | the name search returned the record we already had, so the empty funding history is real and not a duplicate-record artefact |
| NO_DOMAIN_MATCH | 9 | no candidate publishes any of our domains |
| **RECOVERED** | **7** | a better record found, verified on domain |
| REFUSED_AMBIGUOUS | 6 | two organisations publish one of our domains |

The six refusals are the justification for the rule: `toma.com` is published by
two different Crunchbase organisations, and `pointone.com` by one in New York
and one in Austin. A name-only matcher would have mis-assigned several of these.

### Cohort after recovery

| | before | after |
| --- | ---: | ---: |
| FUNDED_IN_WINDOW | 90 | **92** |
| RESOLVED_NO_IN_WINDOW_ROUND | 116 | **121** |
| RESOLVED_NO_ROUNDS_RECORDED (weak) | 22 | **16** |
| UNRESOLVED | 12 | **11** |
| **strong labels** | 206 (85.8%) | **213 (88.8%)** |
| **coverage including weak** | 95.0% | **95.4%** |

### The two numbers, and which to use

**Y coverage = 229/240 = 95.4%** is the figure comparable to the other outcome
dimensions: for 229 companies we can state a value.

**213/240 = 88.8% is the figure to evaluate a model on.** It excludes the 16
companies whose Crunchbase record holds no funding rounds at all - not even the
YC batch deal that every W24 company received. For those, "no funding shown" is
a tracking gap, not a zero, and using it as a negative would repeat the
`missing != 0` error this project has avoided throughout.

Positive rate on the strong set: 92/213 = **43.2%**, which sits inside the
plausible range for a YC batch two years on and is itself a weak check that the
strong set is the cleaner one.

**Note on the sponsor's warning, revisited.** Under a funding-only Y his
concern is much reduced: a company that died and raised nothing is a correct
negative, not a contaminated one. The reason to keep the website-freshness
measure is narrower - it tells us how much of the negative class is abandonment
rather than active companies that chose not to raise, which matters for
interpreting a model's errors, not for the label itself.
