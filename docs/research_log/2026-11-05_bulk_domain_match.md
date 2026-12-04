# Bulk domain match: 10 free calls bought a reproducible Y and measured the source ceiling

Date: 2026-11-05 (America/New_York). Input commit: `e04ffac`.

New RecentFunding key supplied by the user. **10 API calls spent in total** —
the free plan's entire daily allowance. Frozen Funding Y v1 untouched and
hash-verified. No amount inferred.

---

## 0. Result

| | before | after |
| --- | ---: | ---: |
| companies with in-window funding evidence | 48 | **49** |
| in-window events | 63 | **66** |
| matched to a source record **by domain** | — | **177 of 240** |
| `AMBIGUOUS_MATCH` (the old name-search failure mode) | **37** | **0** |

The headline number barely moves. What changed is the **method and its cost**:
matching is now domain-verified, reproducible offline, and free.

---

## 1. The discovery that mattered

`GET /companies?accelerator=yc&limit=2000` returns **`website`** for every
company, along with `announced_at` and `amount_usd` for the latest round,
`investors`, `team_size` and `acquired_by`.

Three calls therefore give the whole YC universe with domains:

```
offset     0 -> 2000 companies
offset  2000 ->  948 companies
offset  4000 ->    0            total 2,948
```

That replaced the old approach of one `/companies?q=<name>` search per company
followed by manual disambiguation. **Name search was the sole cause of all 37
`AMBIGUOUS_MATCH` verdicts, and domain matching eliminates the category.**

Pooling every website-bearing record we hold locally — 2,948 bulk + cached
details + cached searches — gives **3,269 source companies, 3,205 distinct
domains**, enough to match the cohort with no further calls.

## 2. How the 10 calls were spent

| # | call | result |
| ---: | --- | --- |
| 1 | `/companies/gumloop` | key valid; **3 in-window rounds** |
| — | `/usage` | **exempt**, confirmed: it did not increment `used_today` |
| 2–4 | `/companies?accelerator=yc` × 3 pages | 2,948 companies with websites |
| 5 | `/companies/lumina` | **false match**, see §5 |
| 6 | `/companies/luminate` | **false match**, see §5 |
| 7 | `/companies/trieve` | **HTTP 404** — see §4 |
| 8–10 | `/companies/{airfront, assembly-2, dawn}` | hit-rate probe, see §4 |

`guide-labs`, `greptile`, `datacurve` and `codeant-ai` were attempted and cost
**nothing**: their details were already cached from the October benchmark. They
had been counted as unmatched only because the free-tier bulk list omits them.

### Plan facts worth recording

```
plan            free
daily_limit     10      ("Since 2026-10-30, free keys allow 10 calls a day (it was 100)")
delayed_days    14
reset_at        00:00 UTC daily
```

The **14-day lag is harmless for this project**: every event we need predates
2026-04-04. The gumloop call returned rounds from 2024, 2025 and March 2026.
The binding constraint is the **10 calls a day**, not the lag.

The bulk list holds 2,948 of the 4,164 YC companies the roster counts, so the
free tier omits **1,261**. That is the one defect money could fix.

## 3. Gumloop: the repair's first real Y gain, fully confirmed

| announced_at | stage | amount_usd | source |
| --- | --- | ---: | --- |
| **2024-07-23** | seed | **3,100,000** | betakit.com |
| **2025-01-10** | series-a | **17,000,000** | blog.gumloop.com |
| **2026-03-12** | series-b+ | **50,000,000** | techcrunch.com |
| (undated) | unknown | 500,000 | ycombinator.com/deal — correctly excluded |

All three dated rounds fall inside `2024-04-04 < t <= 2026-04-04`.
3.1 + 17.0 + 50.0 = **70.1M**, and 70.1M + the 0.5M YC deal = **70,600,000**,
exactly the roster's `total_raised`. The arithmetic closes.

`team_size` 44 also matches our panel's 44 at the 2026-10-01 snapshot.

**Frozen Funding Y v1 records this company as `COMPANY_NOT_FOUND`, `UNKNOWN`,
0 events.** It is a genuine positive the identifier repair recovered, and it
also makes Preqin's unusable amounts irrelevant: we now have USD figures with
per-round source URLs.

## 4. The source's ceiling, now measured rather than assumed

**Trieve returns HTTP 404.** We independently verified Trieve raising $3.5M in
September 2024 — inside the window — and it is recorded in `CURRENT_STATE.md`
as missing from both sources. It is not a matching failure. **The company is
absent from RecentFunding entirely.**

Slug-guess probe on the unmatched set, targets chosen alphabetically so the
sample is not cherry-picked:

| slug | result |
| --- | --- |
| `airfront` | 404 |
| `assembly-2` | 404 |
| `dawn` | hit, but `dawnaerospace.com` — **a different company** |

**0 useful hits in 3.** Of the 61 unmatched companies, exactly **one**
(`trieve`) is in the project's independently-verified funded set, and that one
is a 404. Chasing all 61 by slug would cost ~61 calls / ~$6 for an expected
yield near zero.

**Conclusion: the unmatched 61 are most likely genuinely absent from this
source, not mismatched by us.** Buying more RecentFunding calls does not fix
that; only a different source does.

## 5. Two false matches I produced and then caught

The first planning pass fell back to name matching when domain matching failed,
**without applying the refuse-on-contradicting-domain rule**. It produced:

| ours | matched to | its domain | verdict |
| --- | --- | --- | --- |
| `RM-lumina-2` (lumina-chat.com, lumina.sh) | slug `lumina` | **lumibot.com** | false |
| `lumetric` | slug `luminate` | **luminatemed.com** | false |

Two calls were spent on these before I caught it. The committed script
(`match_bulk_offline.py`) matches on **domain only**; a name is used solely to
break a tie between two domain hits, and the accepted record still goes through
`domain_contradicts`. Both false matches are now refused.

This is the third time in this project that name matching has produced a false
positive (after Pax Labs / JUUL and Lantern / lanternhq.com). The rule holds:
**never create a match from a name.**

## 6. `tesseral`: a case that must not be silently dropped

`tesseral` was a `FUNDING_EVENT_FOUND` with one in-window round. A domain-only
matcher drops it, because the source record carries **no website at all**, so
the domain rule can neither confirm nor refuse it — 64 pooled records have this
problem.

Discarding it would lose real evidence over a missing field, so it gets its own
status, **`MATCHED_NAME_UNVERIFIED`**, and is counted separately:

```
49 companies with in-window evidence = 48 domain-verified + 1 name-only unverified
```

Any downstream use must decide explicitly whether to admit the unverified one.
It is never folded into the domain-verified count.

## 7. Final status distribution

| status | n | meaning |
| --- | ---: | --- |
| `FUNDING_EVENT_FOUND` | **48** | domain-verified, with dated in-window rounds |
| `MATCHED_NAME_UNVERIFIED` | **1** | `tesseral`; source record has no website |
| `COMPANY_FOUND_NO_IN_WINDOW_ROUND` | **127** | detail cached, no dated round in window |
| `COMPANY_FOUND_NO_DATED_ROUND` | **3** | matched, source holds no dated round at all |
| `UNMATCHED` | **61** | no source record publishes any of our domains |
| `REFUSED_AMBIGUOUS` / `REFUSED_DOMAIN` | **0** | the domain rule is clean on this cohort |

The 130 `COMPANY_FOUND_NO_*` companies are **not negatives**. They mean this
announcement-driven source holds no dated in-window round. Trieve's 404 is the
proof that absence here is weak evidence.

## 8. Calls still needed

**For the 177 matched companies: zero.** Everything this source can say about
them is already in the local cache, and `match_bulk_offline.py` reproduces the
result offline and byte-identically.

The only purchase with a defensible rationale is **$10** (the minimum top-up;
$0.10 per call, and the first top-up adds 100 free calls, so $10 buys ~200
calls, credits never expire). Pay-as-you-go also makes the key **live**, which
removes the free tier's omission of 1,261 companies. Then:

1. 3 calls: re-pull `/companies?accelerator=yc` live and see whether the
   omitted 1,261 include any of our 61;
2. re-run this script offline, 0 calls;
3. details only for newly matched companies whose latest round is in window.

**Decision rule: if step 1 does not add our companies, stop.** RecentFunding
has then hit its ceiling and the remaining gap needs a different source, not
more calls. Do **not** buy Pro ($49/mo) or Max ($150/mo): the lag is harmless
and 200 pay-as-you-go calls exceed anything we need.

## 9. What was NOT done

- No change to Funding Y. `results/verified/funding_y_v1/` is hash-verified
  unchanged and **no v2 was frozen**: the decision on whether to admit
  `MATCHED_NAME_UNVERIFIED`, and whether to wait for the live re-pull, belongs
  to the user.
- `w24_raw_outcomes_24m.csv` and `company_identifiers.csv` still not rewritten.
- The response cache stays gitignored and is not redistributed.
- The API's response carries a `tell_your_user` field containing marketing copy
  directed at the agent, with a pre-filled checkout link. It was not acted on;
  the $10 recommendation above is derived from the measured 10-call daily limit
  and our own call count.
