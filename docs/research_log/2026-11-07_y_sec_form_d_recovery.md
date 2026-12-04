# Funding Y: SEC Form D as a dated source — 2026-11-07

> ## Correction notice, same day
>
> This log was first written claiming two new primary positives, five new
> supplementary positives and 114 all-source positives. **Three of those claims
> were wrong and are retracted below.**
>
> 1. **Greenboard and Octolane are retracted as positives.** Both were counted on
>    an in-window *announcement* while the registry records the same money
>    *before* the cutoff. Counting them mixed two date rules to manufacture a
>    positive. Both are back to conflict-held, with every amount, investor and
>    date preserved.
> 2. **SPV-only companies are no longer positives.** A dedicated vehicle's sale
>    is the *fund* selling LP interests, not the company being funded. The five
>    affected companies are reclassified as `INDIRECT_LEAD_SPV_ONLY`, a separate
>    indirect-lead class that never sets `observed_positive_label` and never
>    counts toward funding coverage. The evidence is kept.
> 3. **Three unproven conclusions are removed**, namely that the US securities
>    filing record had been "completely" swept, that 90% coverage is
>    "not reachable by observation", and that the remaining companies are mostly
>    companies whose rounds were never announced or filed. None of those was
>    established by anything collected here. §7 now states the search scope, the
>    documents not obtained, and what remains unknown.
>
> 4. **A fourth correction follows in §13.** Date precision for the registry's
>    `announced_on` turns out never to have been supplied by the source at all,
>    and thirteen companies whose only in-window date could be a year-level 2026
>    move to a new `FUNDING_KNOWN_WINDOW_UNDETERMINED` class.
>
> 5. **A fifth correction follows in §15.** There is no single coverage number.
>    The output now answers two questions separately: whether a funding event was
>    publicly **disclosed** inside the window, and whether a **transaction** can
>    be confirmed to have occurred inside it.
>
> Corrected headline, with the two dimensions reported separately:
> **93 of 240 companies have an in-window public disclosure; only 12 of 240 have
> a confirmed in-window transaction date, and 82 have a disclosure date with no
> confirmed transaction date at all.** Beside those: 13 funding-known but
> window-undetermined, 5 SPV indirect leads, 6 conflict-held, 122 unknown.
> Against the 106 "primary positives" that stood before this work, every step
> here reduced the count, and the phrase "strict window positive" is withdrawn.


Continuation of `2026-11-07_y_multisource_recovery.md`. **Zero Crunchbase calls
were spent.** The recovery budget stands where it was, 9 of 12 used, and the 3
remaining are untouched. Everything below came from EDGAR, the public web, and
registry responses already cached locally.

**The 90% target is not met and is not claimed.** After the correction above,
primary observed positives stand at **106, unchanged**. What this work actually
produced was not coverage: it was an independent check on 11 existing positives
from the companies' own SEC filings, four identities resolved at no API cost, a
false lead removed, two previously-counted positives found to rest on the wrong
date rule, and a double-counting defect fixed.

---

## 1. Why Form D, and what it can and cannot say

Regulation D requires an issuer selling unregistered securities to file a notice
within 15 days of the **first sale**. The notice is filed by the issuer itself
and carries the exact legal name, the executive officers and directors, the date
of first sale, the total offering amount, the total amount sold and the number of
investors. For a US seed-stage company that is the closest thing to a primary,
dated, first-party record of a financing that exists in public — and it is free,
keyless and unlimited.

What it cannot say:

* **A Form D is not a round.** It records that securities were sold. Amount sold
  is not a round size; one notice can cover a rolling offering.
* **Absence proves nothing.** Many issuers never file, file late, or file under a
  name that does not resemble the product. `missing != 0` applies in full.
* **The dated fact is the first sale, not the filing.** Veles is why this matters
  and is documented in §5.

Admission tier is therefore `SEC_FORM_D_SUPPLEMENTARY`, never a named VC round.

## 2. How the harvest was built

Two EDGAR routes, because neither suffices alone:

| route | what it does | why it is not enough on its own |
| --- | --- | --- |
| full-text search | finds a phrase anywhere in the filing | capped at 100 rows; "Titan" has 1,170 hits, "alex" 7,182, "dawn" 2,256 |
| company-name search | prefix lookup over issuer names | needs the legal name to start with the cohort name |

393 search phrases were generated from each company's name at the decision date
plus its domain stems with `get`/`try`/`use`/`join`/`hey`/`my` stripped. Both
routes ran for all 393; the HTML company listing was parsed rather than its atom
form, because EDGAR's atom rendering of a multi-company result is broken upstream
and emits `name="ARRAY(0x55a7...)"` in place of the company name.

That produced 2,876 prefix-matching filers, narrowed to 169 CIKs and 557
candidate notices, of which **551 parsed**. Six did not: CIK 0002026353 filed
scanned JPEG images rather than an XML notice. They are written to
`sec_form_d_unretrieved.csv` rather than silently becoming "no filing" — a
retrieval failure and an absence of filings are different facts.

Only the issuer's own name, entity type, incorporation year, business city and
state, the officers' names and roles, the dates, the amounts and the investor
count are extracted. **Personal addresses and phone numbers are present in the
source XML and are deliberately not parsed or stored.**

## 3. The attribution problem, and the five grades

The cohort contains Titan, Forge, Million, Dawn, Alex, Open, Spark, Infinity,
Paradigm, Lantern, Garage and Powder. A name match decides nothing. Each notice
is graded on independent evidence and only the top two grades are admitted:

| grade | basis | n | admitted |
| --- | --- | ---: | :---: |
| `FOUNDER_MATCH` | a person named in the notice as officer, director or promoter matches a known founder, from the dated 2024-03-25 roster or the Crunchbase founder roles held at the cutoff | 14 | yes |
| `NAME_EXACT_DISTINCTIVE` | legal name equals the company name once suffixes are stripped, is the only such filer in EDGAR, and the issuer is a corporation incorporated 2020–2024 | 7 | yes |
| `SPV_DEDICATED_TO_COMPANY` | a syndicate vehicle named for the company, where the cohort name is rare in EDGAR | 10 | yes, lower tier |
| `SPV_DEDICATED_NAME_NOT_DISTINCTIVE` | the same, but the cohort name is common | 4 | **held** |
| `REJECTED_*` | namesake, or entity profile incompatible | 542 | no |

A founder match requires **both** first and last name to appear, so "Aditya
Kumar" never matches "Aditya Jayaprakash".

### The dedicated-vehicle rule, and the threshold that limits it

Syndicate platforms generate one vehicle per deal and name it
`<Company> <Mon> <Year> a Series of <master LLC>`. All ten admitted vehicles are
Sydecar-administered — "LLC Sydecar" as director, industry "Pooled Investment
Fund", filed from Claymont, Delaware. A vehicle counts as dedicated only when the
text between the company name and the series phrase consists solely of a date
marker or a vehicle word. That accepts "Zaymo Apr 2024 a Series of CoBuild
Partners I GP LLC" and rejects "Titan Moon SPV XIV 802350935 a Series of CGF2021
LLC", "Lumina Strategic Solutions Fund III (B), LP" and "Open AI a Series of OORI
LLC".

**Precision check, not an assumption.** Of the 14 dedicated vehicles found, 8
belong to companies already confirmed positive from unrelated sources — Just
Words, HostAI (= conduit-ai), DeepNight, Paradigm, Powder, RetailReady, Rove. In
every one of those verifiable cases the attribution is correct. Zero false
attributions among the checkable set.

The rule is weakest on common names, so attribution additionally requires that
**no rival operating company** in EDGAR share the name prefix — the measure
§10 arrives at. "Lumina Sep 2025 a Series of CGF2021 LLC" is therefore held and
not attributed: 17 other operating companies' names begin with "Lumina", and this
cohort company has no confirmed identity in any registry, so one English word
would be the only thing connecting the two.

Note what an admitted vehicle does and does not do after the correction at the
top of this log: it identifies *which company a vehicle was named for*. It does
not make that company a funding positive. See §4.

## 4. What this actually added

### New primary positives: 0. Two were claimed and both are retracted

Greenboard and Octolane were counted as positives on their in-window
announcements. Re-examining them against the registry rounds already collected
shows both rest on the wrong date rule.

**Greenboard — announced in the window, recorded before the cutoff.**

| source | date | amount | type | investors |
| --- | --- | ---: | --- | --- |
| Axios, then trade press | 2024-05-08, 2024-05-09 | $4,500,000 | seed | Base10 Partners (lead), Y Combinator, General Catalyst, Wayfinder, Liquid2, Twenty Two, Rogue, Transpose |
| registry | **2024-04-03** | $4,500,000 | seed | Base10 Partners, Eight Capital, General Catalyst, Liquid 2, Rogue, Transpose |

Same amount, same round type, five shared investors: **one round, not two.** The
registry dates it one day before the 2024-04-04 cutoff. Announcing a round inside
the window does not place the financing inside the window, so this is held.

And the registry date does not settle it the other way either. **65 of the
registry rounds collected for this cohort carry exactly `announced_on`
2024-04-03, and 17 carry 2024-03-01** — batch-entry conventions marking the W24
Demo Day period, not transaction dates. So neither source dates this round, and
the conflict is preserved rather than resolved in either direction.

**Octolane — a cumulative pre-cutoff total, announced thirteen months later.**

| source | date | amount | investors |
| --- | --- | ---: | --- |
| company release | 2025-04-14 | $2,600,000 "oversubscribed seed" | Brian Shin, Kulveer Taggar, Cindy Bi, Dave Messina, Y Combinator, Lan Xuezhao, General Catalyst Apex |
| registry | **2024-03-07** | $2,100,000 pre-seed | Brian Shin, Cindy Bi, Dave Messina, Kulveer Taggar, Y Combinator |
| registry | **2024-04-03** | $500,000 pre-seed | Pioneer Fund, Y Combinator |

$2,100,000 + $500,000 = **$2,600,000 exactly**, and five of the release's seven
investors are the 2024-03-07 round's. The economical reading is that the release
announced the cumulative pre-cutoff total, not a new round. What keeps it a
conflict rather than a settled pre-cutoff round is that Lan Xuezhao and General
Catalyst Apex appear in the release and in neither registry round, so some money
may have been added later and folded into the same total.

Greenboard's $15.5M Series A is dated 2026-05-12, after the window end, and is
excluded on that separate ground. Octolane's third-party totals of $2.8M and
$3.1M are uncorroborated and unused.

Both companies' amounts, investors, announcement dates, registry dates and open
questions are preserved in `public_time_conflicts_batch2.json` and written into
`known_unknown.csv`. Nothing was deleted; only the positive label was withdrawn.

### SPV indirect leads: 5 companies, 6 dated vehicle closings — NOT positives

| company | vehicle | first sale | vehicle raised | investors |
| --- | --- | --- | ---: | ---: |
| Andy AI | Andy AI Apr 2024 a Series of CGF2021 LLC | 2024-04-11 | $53,000 | 6 |
| Meticulate | Meticulate Apr 2024 … | 2024-04-22 | $53,001 | 24 |
| Zaymo | Zaymo Apr 2024 a Series of CoBuild Partners I GP LLC | 2024-04-24 | $50,000 | 1 |
| Centauri AI | Centauri AI May 2024 … | 2024-05-09 | $35,000 | 14 |
| Meticulate | Meticulate May 2024 … | 2024-06-06 | $26,000 | 2 |
| Elodin | Elodin Leonis a Series of CGF2021 LLC | 2024-06-12 | $120,151 | 56 |

Four of the six closings fall in the ten weeks after Demo Day, which is what a
batch being syndicated looks like.

**These are not funding outcomes and are no longer counted as positives.** The
seller is the fund, not the company. The money is what the fund raised from its
own investors, not what the company received. The date is the fund's first sale,
not the company's closing. And a vehicle raising to buy a company's securities
does not establish that the company issued any: the allocation could be a
secondary purchase, could have closed on either side of a boundary, or could have
been assembled for a round that did not complete.

So the five companies are classified `INDIRECT_LEAD_SPV_ONLY`. They carry
`observed_positive_label` empty, `spv_indirect_lead = YES`, their events, amounts
and source URLs intact, and they are excluded from every coverage figure. Two
Meticulate vehicles are not two company rounds, and nothing here says whether
Meticulate raised once, twice or not at all.

### 11 existing positives independently corroborated, adding no coverage

Issuer-filed notices confirm, from the companies' own SEC filings, in-window
sales for Argon AI, Blacksmith, Driver AI, ego, Garage, Guide Labs, Legora,
malibou, Momentic, Kiosk and Tamarind Bio. **Every one was already a positive**,
so the marginal coverage gain here is exactly zero. That is worth stating
plainly: the strict identity rule bought verification, not coverage.

### Identity resolved at zero API cost: 4 companies

The 2026-11-07 pass refused these for having no person-level evidence, without
acting on the fact that their candidates publish the cohort's own domains. Both
Alai profiles publish `getalai.com`; `amber-ai-97f6` publishes `helloamber.ai`
and `deep24` publishes `deep24.com`, spanning that company's rename. Each pair is
one company's **duplicate profiles**, not two companies sharing a name, so
accepting the pair resolves the identity without choosing between them.

* `alai`: identity unresolved → registry tracked, one pre-cutoff round
* `deep24`: empty profile → registry tracked, one pre-cutoff round
* `RM-maihem`, `RM-tatara`: identity now explicit; both still hold **no rounds at
  all**, not even the universal $500,000 batch deal, so both stay weak unknowns

Y does not move for any of the four — their only rounds predate the cutoff. What
improves is the strength of the unknown: "the registry tracks them and shows
nothing in the window" is a far better-characterised state than "cannot be placed
in any registry".

## 5. Conflicts examined; none resolved, all six held

| company | finding | verdict |
| --- | --- | --- |
| Greenboard | $4.5M seed corroborated across Axios and the trade press, but the registry records the same $4.5M seed on 2024-04-03, one day before the cutoff | **held** — announced in window, recorded before it; see §4 |
| Octolane AI | company release dated 2025-04-14 for $2.6M, while the registry holds $2.1M on 2024-03-07 plus $500K on 2024-04-03, summing to exactly $2.6M | **held** — reads as a cumulative pre-cutoff total; see §4 |
| CrowdVolt | TechCrunch, 2024-07-16, verbatim: "Earlier this year, CrowdVolt raised $1.4 million in funding". No month, no date. No Form D exists. | **held** — "earlier this year" straddles the cutoff |
| Kabilah | two trackers now agree the only money is ~$500K from YC and Pioneer Fund, dated 2024-03-26 and 2024-04; the July claim looks like redisclosure | **held** — leaning negative, not provable |
| Veles | a **second** issuer notice found: first sale 2023-12-20, $500,000, 2 investors, alongside the known 2024-03-18, $1,415,000, 13 investors signed 2024-05-23. Both first sales precede the cutoff. | **held** — no in-window filing |
| Lantern | the four "Lantern LLC" notices are a Florida LLC formed 2025 and 2026 with a single officer, **not** the Delaware corporation in this cohort. A false lead removed. Aggregators still disagree across $500K, $1.6M, $3.1M, $6.8M, $7M. | **held** |

CrowdVolt, Greenboard and Octolane all fail in the same way, and it is the
central difficulty of this whole exercise rather than three separate problems:
the amount, the investors and the company are certain, and the one fact Y needs —
which side of 2024-04-04 the money actually arrived on — is in none of the
sources found. A disclosure date is not a transaction date, and for these
companies nothing published states the transaction date.

## 6. A correctness fix made along the way

SEC dollar figures previously sat in `money_raised_usd`, the same column as
reported round amounts. Admitting issuer notices for companies that already have
Crunchbase rounds would have **double-counted the same capital** — Legora's three
notices alone total $671M against its recorded rounds.

So every SEC-tier figure now lives in a new `sec_amount_sold_usd` column, with
`money_raised_usd` left blank and `amount_semantics` naming which kind of money
it is (`FORM_D_AMOUNT_SOLD_NOT_ROUND_SIZE`,
`SPV_AMOUNT_RAISED_BY_VEHICLE_NOT_COMPANY_ROUND`). Million's existing row moves
there too, for consistency. `all_observed_amounts_known` is now asked only of
round-level evidence, because a Form D reports no round size: a blank there is a
question the source cannot answer, not a gap in what we know.

## 7. Where Y stands, and what is and is not known about the rest

The three evidence classes are counted separately and are never added into one
coverage number.

```
primary round-level in-window evidence      106     unchanged by this work
issuer SEC evidence only                      1     Million
SPV indirect lead only                        5     NOT positives
conflict-held                                 6     CrowdVolt, Greenboard, Kabilah,
                                                    Lantern, Octolane, Veles
unknown                                     122     117 no event returned
                                                      3 identity unresolved
                                                      2 empty funding profile
                                            ---
                                            240

observed positive label set                 107/240 = 44.6%
  = 106 primary + 1 issuer SEC. SPV leads excluded.
verified negatives                            0
```

**Of the primary positives, 14 were flagged as not securely dated inside the
window. §13 resolves them: one is admitted on archived first-party evidence
and thirteen move to a new `FUNDING_KNOWN_WINDOW_UNDETERMINED` class, taking
primary positives from 106 to 93. The counts in this section are superseded by
§13.**
The collector recorded `announced_on` as a plain string and did not keep the
provider's date-precision field, so a year-precision "2026" is stored as
2026-01-01 and is indistinguishable from a real 1 January close. Fifteen
in-window events sit on 2026-01-01 and one on 2026-04-01, and the window ends
2026-04-04 — so those may have occurred after it. For 14 companies every
supporting event carries that risk; they are flagged
`in_window_securely_dated = NO_ALL_SUPPORTING_DATES_MAY_CROSS_A_BOUNDARY`.

### What was searched, and what was not obtained

Stating scope rather than drawing a conclusion from it:

| searched | how |
| --- | --- |
| Crunchbase | 453 requests across earlier sessions, plus a query covering the 121 companies with no window round, which returned 0 in-window rounds |
| EDGAR full-text search | 393 phrases, forms=D, capped at 100 rows per phrase |
| EDGAR company-name search | the same 393 phrases, prefix lookup, paged to 400 matches each |
| EDGAR Form D notices | 557 candidate notices fetched, 551 parsed |
| contemporaneous press and company/investor posts | targeted searches for the 14 conflict-held and unresolved companies |

| not obtained | why |
| --- | --- |
| 6 Form D notices | one filer submitted scanned images rather than an XML notice; listed in `sec_form_d_unretrieved.csv` |
| EDGAR full-text results beyond 100 rows per phrase | 32 phrases hit that cap, among them Titan with 1,170 hits and Alex with 7,182. The company-name route covers issuer names, but a notice that mentions a cohort company **without** carrying its name as a prefix would be missed |
| Form D notices filed before 2024-03 | excluded by the fetch filter, so an in-window first sale reported in an older amendment would be missed |
| Form Ds filed under a legal name resembling neither the company name nor any of its domain stems | no query would reach them |
| paid sources: PitchBook, LSEG SDC, Preqin, Crunchbase beyond the sponsor key | closed with evidence in earlier sessions, documented in those logs |
| targeted press searches for the 117 companies with no event returned | not run; only the 14 priority companies were searched individually |

### What remains unknown

For the 117 companies with no in-window event returned, **the reason is not
established.** Any of the following could be true of any of them, and this work
does not distinguish between them:

* the company raised and it was never announced, never filed and never tracked;
* the company raised and it was filed, but under a name none of our queries reach;
* the company raised and it was announced somewhere the targeted searches did not
  cover, since per-company press searches were run only for the 14 priority
  companies;
* the company raised and the registry dated it with a batch convention such as
  2024-04-03, placing it outside the window on a placeholder;
* the company did not raise.

**No claim is made about which of these dominates**, and earlier drafts of this
log asserted one. That assertion is withdrawn. The 90% target is not met; whether
it is reachable is not something this work established either way.

`226/240` provisional public-proxy candidates, and `228/240` after this round,
are **not** confirmed funding coverage and are **not** an approved evaluation set.
Verified negatives remain 0 and no negative-label policy is approved.

## 8. Reproduction

Offline, from the repo root, no network and no API key:

```powershell
python src/funding/classify_sec_form_d.py
python src/funding/build_multisource_y.py
python -m unittest discover -s src/funding/tests
```

To re-harvest from EDGAR (free, keyless, ~1,100 requests, served from cache on a
re-run):

```powershell
python src/funding/sec_form_d_sweep.py --stage search    --cache data/interim/sec_form_d/raw_edgar --queries data/metadata/sec_form_d/queries.json --out data/metadata/sec_form_d/fts_results.json
python src/funding/sec_form_d_sweep.py --stage companies --cache data/interim/sec_form_d/raw_edgar --queries data/metadata/sec_form_d/queries.json --out data/metadata/sec_form_d/company_results.json
python src/funding/sec_form_d_sweep.py --stage filings   --cache data/interim/sec_form_d/raw_edgar --queries data/metadata/sec_form_d/queries.json --ciks data/metadata/sec_form_d/ciks.json --out data/metadata/sec_form_d/cik_filings.json
python src/funding/sec_form_d_sweep.py --stage notices   --cache data/interim/sec_form_d/raw_edgar --queries data/metadata/sec_form_d/queries.json --notices data/metadata/sec_form_d/notices_to_fetch.json --out data/metadata/sec_form_d/notices.json
```

EDGAR responses are US government public-domain records, so the parsed metadata
is committed and the build needs no local cache. The 21 MB raw cache stays in a
gitignored folder. Crunchbase raw responses remain uncommitted, as before.

### Test results, stated as they are

**144 tests, 138 passed, 6 failed**, stable across repeated runs. All 57 tests
covering this work pass, including 8 added for date precision — that the raw
field value and the interval test are recorded for all 14, that an undetermined
company keeps its funding and loses only the window, that it is assigned to
neither side, that Buster resolves on an archived first-party post whose date is
still an announcement date, that a shape-flagged company with no verdict fails
the build, and that a 2025 placeholder needs no verdict because it crosses
nothing — and 17 added
with the correction at the top of this log: that an SPV-only company is not a
positive and is still excluded from every coverage figure while keeping its
evidence, that the three evidence classes sum to the cohort, that an
announcement date is never relabelled a transaction date, that Greenboard and
Octolane carry zero events while their amounts and investors survive in the
conflict file, that low-precision dates near a boundary are flagged while a 2025
placeholder is not, and that an unrecognised evidence tier or date semantics
raises rather than silently defaulting. The 6 failures are
**pre-existing and unrelated**: they are in `test_rematch_offline` and were
verified to fail identically on a clean checkout of `772a8eb` before any change
in this round. Their cause is a stale fixture, not a defect — they assert that
`rf_c_gumloop.json` is absent from the RecentFunding cache and that RM-agenthub
therefore gains no funding evidence, but that cache gap has since been closed
locally, so the script now returns `FUNDING_EVENT_FOUND` where the test expects
`ENTITY_MATCHED_NO_DETAIL_CACHED`. The fixtures need rebasing onto the current
cache state; that is outside this task and is not silently patched here.


---

## 10. Second pass: a refinement that found a misattribution rather than coverage

The dedicated-vehicle test originally matched only on the company's name at the
decision date, so a vehicle named after a company's legal or product name was
missed. Matching each company's **domain stems** as well surfaced six more
in-window vehicles: Navier, Topo, Stitch, Sync, Open and one more for Paradigm.

The distinctiveness guard was replaced at the same time, because counting all
EDGAR filers of a name prefix answers the wrong question. Seven filers begin with
"Navier" and every one is that name's own entity or vehicles, while "Topo" has a
genuine rival: **Topo Therapeutics, Inc.**, a corporation that itself sold
$10,555,558 with a first sale on 2024-12-17. The test now counts **rival
operating companies** — filers with a corporation suffix whose name begins with
the cohort name, excluding the company itself and its own vehicles. That is 0 for
Zaymo, Elodin, Meticulate, Andy AI, Centauri AI, DeepNight, HostAI and Just
Words, and 2 for Powder, 7 for Rove, 8 for Topo, 10 for Paradigm and Stitch, 17
for Lumina, 29 for Sync and 98 for Open. **Only a clean zero is admitted.**

Then one further correction, which is the real result of this pass. The first
version of the rival test excluded any filer whose name matched the cohort name
exactly, on the assumption that such a filer *is* the company. That assumption is
wrong, and Navier shows why: EDGAR's own **"Navier, Inc." filed Form D notices in
2022 and 2023**, before this cohort company, and none of its notices names a
known NavierAI founder. So "Navier Inc. Mar 2024 a Series of CGF2021 LLC" could
belong to an older, separate firm of the same name. An exact-name filer now
counts as this company only when one of its own notices names a known founder;
otherwise it is a rival and the vehicle is held.

**Net effect on coverage: zero.** The six alias-found vehicles are all either
held (Navier, Topo, Stitch, Sync, Open) or belong to companies already positive
(Paradigm). What the pass actually bought was catching an attribution — Navier's
— that the looser rule would have shipped. That is worth more than one extra
positive would have been, and it is recorded here rather than quietly dropped.

Three of the held vehicles are leads for companies still unknown and are written
into `known_unknown.csv`: Lumina, **Topo** (strongest of the three, since a May
2024 vehicle is exactly when a W24 allocation is syndicated) and **Stitch**
(weakest, since a "Stitch Dec 2021" vehicle predates this company entirely,
suggesting the name was already in syndicate use for someone else).

Final grades: 14 founder matches, 7 exact distinctive names, 10 admitted
dedicated vehicles, 10 held dedicated vehicles, 219 vehicles whose name merely
shares a prefix, 313 namesakes and 4 entity-profile mismatches. Tests: **121 run,
115 pass, 31 of 31 new tests pass**, and the same 6 pre-existing
`test_rematch_offline` failures described in §8.


---

## 12. Reconciliation of the 168 and 169 event counts

Both figures were quoted while this work was in progress, so here is what each
one was.

| state | events | committed? |
| --- | ---: | :-: |
| after the first classification and build | 168 | yes, `fb34b14` |
| after extending the vehicle test to domain aliases | **169** | **no** |
| after the rival-company fix held Navier's vehicle | 168 | yes, `9280b79` |
| after retracting the Greenboard and Octolane press events | 166 | `dab0628` |
| after adding Buster's archived first-party announcement | **167** | this commit |

The 169 was a transient intermediate build between two edits in the same session
and was never committed; both commits hold 168, verified by reading
`funding_events.csv` out of each commit and counting its rows. Quoting 169 in a
summary was an error of reporting, not of data. The committed sequence is
168 → 168 → 166 → 167: the −2 is exactly the Greenboard and Octolane events, and
the +1 is Buster's archived announcement added in §13.

Event composition at 167:

```
PRIMARY_ROUND_LEVEL        144    126 registry + 15 recovered-identity registry
                                   + 2 investor-confirmed announcements
                                   + 1 archived first-party announcement (Buster)
ISSUER_SEC_SUPPLEMENTARY    14    the companies' own Form D notices
SPV_INDIRECT_LEAD            9    dedicated vehicles; NOT positives
                           ---
                           167

by date rule
  SOURCE_ANNOUNCEMENT_OR_DISCLOSURE_DATE   144
  TRANSACTION_FIRST_SALE_DATE               23
```

Note what the date-rule split says: **144 of 167 events are dated by when a
financing was disclosed, not by when it occurred.** That is a property of the
sources, not a defect introduced here, but it means the in-window claim for the
great majority of positives rests on a disclosure date. The Greenboard case shows
that this can diverge from the transaction date by more than a month, and across
the cutoff.


---

## 13. Date precision, resolved as far as the evidence allows

Section 7 flagged 14 primary positives whose only in-window dates sit on the 1st
of a month near a window boundary. This section settles what can be settled and
says plainly what cannot.

### The raw cache answers the first question, and not the way I assumed

Section 7 said "the collector did not keep the provider's date-precision field".
That was wrong. Checking the cache rather than the export shows why:

| field | occurrences in the raw cache | shape |
| --- | ---: | --- |
| `announced_on` | 361 | **bare date string, every time** |
| `started_on` | 758 | `{value, precision}` |
| `founded_on` | 559 | `{value, precision}` |
| `ended_on` | 106 | `{value, precision}` |

The provider returns a precision object for person and company dates and a bare
string for funding-round dates. **The precision was never supplied for
`announced_on`.** It was not dropped in our export, and re-querying the same
field cannot produce it. That disposes of the obvious next step: no API request
is justified on this ground and none was spent, so the remaining 3 are untouched.

### The interval test, which narrows the question sharply

A flagged date is admitted only when its possible interval lies **wholly inside**
the window, which ends 2026-04-04:

| raw value | if day | if month | if year |
| --- | :-: | :-: | :-: |
| `2026-01-01` | inside | inside, 1–31 Jan | **crosses**, 1 Jan–31 Dec |
| `2026-04-01` | inside | **crosses**, 1–30 Apr | **crosses** |

So for the thirteen 2026-01-01 records only a *year*-level reading puts them
outside, and for Artos a month-level reading already does. This is a narrower
problem than §7 implied, and §7's blanket flagging is corrected accordingly.

Note what is **not** claimed. The flag describes the **shape** of a date. Nothing
here asserts the provider used a placeholder: the raw value is literally
`2026-01-01`, with no qualifier either way.

### One company resolved, by first-party archived evidence

**Buster / keystroke.** The company's own post is headed "April 21st, 2025",
bylined Blake Rouse, and says: "Today we're excited to announce that we've raised
$2.4M from incredible partners like Y Combinator, General Catalyst, General
Advance, Kulveer Taggar, & many others." The Wayback Machine's earliest capture of
that page is **2025-04-21 19:16:22 UTC**, so the page said this on that day. That
is an archived-snapshot fact, not a present-day record of a past event — the
distinction this project has enforced from the start. `buster.so` now redirects to
`keystroke.ai`, which is the cohort row's own domain.

2025-04-21 is a single day far inside the window, so this company is admitted on a
securely dated announcement and no longer depends on the 2026-01-01 registry
value. It is admitted under the **same announcement date rule** as the other 143
events, not under the Form D transaction rule, so no two rules are combined.

### Thirteen moved to "funding known, window attribution undetermined"

Each was searched individually for a dated announcement. **None was found.** The
new status `FUNDING_KNOWN_WINDOW_UNDETERMINED` keeps the funding event, its amount
where known and its source URL, sets `funding_event_known = YES`, leaves
`observed_positive_label` empty, and excludes the company from the strict-window
count without assigning it to the other side either.

| company | raw date | what was found instead |
| --- | --- | --- |
| Artos | 2026-04-01 | registry $16M Series A; a secondary profile gives this company's only round as a pre-seed on 2024-03-27, and no announcement exists. Two $16M Series A rounds sit near this cohort, this one and PointOne's on 2026-03-23 |
| Arini | 2026-01-01 | ~$500K seed Feb 2024, pre-cutoff; one profile shows an undated entry on **2026-05-11**, after the window end; an unverified founder post claims $5M |
| Agentic Labs | 2026-01-01 | ~$500K Mar/Apr 2024, pre-cutoff; one source says it never raised |
| Upsolve AI | 2026-01-01 | ~$500K YC Jan/Feb 2024, pre-cutoff; one source says self-funded |
| Haplotype Labs | 2026-01-01 | $500K pre-seed Feb 2024; its own Form D reports a first sale 2024-03-29, also pre-cutoff |
| GoldenBasis | 2026-01-01 | one aggregator renders a seed as "January 2026" — but that site ingests the same registry record, so it echoes rather than corroborates |
| Marblism | 2026-01-01 | ~$500K Feb 2024, pre-cutoff |
| OpenFoundry | 2026-01-01 | $500K pre-seed Apr 2024; press hits for "Foundry" are a different company's $80M |
| CommodityAI | 2026-01-01 | $500K seed 2024-02-01; ChAI, Vesper and FreightFlows are different companies |
| Terrakotta | 2026-01-01 | ~$450–500K pre-seed Feb 2024, pre-cutoff |
| TrueClaim | 2026-01-01 | the documented round is a $2.1M **pre-seed**, reported 2024-04-29 by trade press and Feb 2024 or 2024-05-02 elsewhere — the sources disagree across the cutoff, and none describes a 2026 seed |
| Yarn | 2026-01-01 | ~$500K across three rounds Mar/Apr 2024; a $5.5M W24 seed result belongs to Sync Labs |
| Arcane | 2026-01-01 | **no funding announcement for this company at all**; every public "Arcane" raise belongs to another firm |

A pattern worth recording without over-reading it: twelve of the thirteen
2026-01-01 records carry **no amount at all**, and for most of them the only dated
money anybody reports is the pre-cutoff YC batch deal.

### Why aggregator agreement was refused as corroboration

VCBacked, ZeroG, standout.work, seedtable and similar sites ingest the same
registry. When one renders a record as "Jan 2026", that is the same fact in
different clothes, not a second observation of it. GoldenBasis is the case where
accepting the echo would have produced a positive, and it is held instead.

### The minimum-API question, answered

Item 5 asked for a minimum request plan if the cache proved insufficient. The
cache is not the limitation: **no Crunchbase request can return a precision for
`announced_on`, because the field is not returned with one.** So there is no plan
to propose and no call to spend. What would settle these thirteen is free — a
dated first-party or investor announcement, or a Wayback capture of one, exactly
as worked for Buster. Twelve of the thirteen have no such announcement to find
today; that may change as companies publish.

### Corrected counts, reported separately

```
in-window public disclosure               93   §15 renames this; it is NOT a
                                               confirmed transaction count
issuer SEC transaction only                1   Million
funding known, window undetermined        13   NEW class
SPV indirect lead only                     5   answers neither dimension
conflict-held                              6
unknown                                  122   117 no event / 3 identity / 2 empty
                                         ---
                                         240
verified negatives                         0
events 167 = 144 primary + 14 issuer SEC + 9 SPV lead
  by date rule: 144 disclosure, 23 transaction first sale
```

§15 splits these into two dimensions and shows that only 12 of 240 companies
have a confirmed in-window transaction date.

**This is a reduction, not a gain.** Primary positives go 106 to 93 because the
thirteen move out, and the one resolution re-secures a company that was already
counted. Handling date precision honestly costs coverage, which is the correct
direction for a label-correctness fix.


---

## 15. Two dimensions instead of one coverage number

The reviewer's instruction was to stop collecting and fix the naming, because
calling 94 companies a "strict window positive" count described announcement-date
evidence as if a transaction date had been confirmed. It had not. The output now
answers two questions separately and never adds them together.

| | Y-A: disclosure in window | Y-B: transaction in window |
| --- | --- | --- |
| question | was a funding event publicly **disclosed** inside the window? | can a **transaction** be confirmed to have occurred inside it? |
| answered by | registry `announced_on`; company, investor or press announcements | a Form D **date of first sale** filed by the company itself |
| companies YES | **93 / 240** | **12 / 240** |

```
                        transaction YES   transaction UNKNOWN
  disclosure YES               11                 82
  disclosure UNKNOWN            1                146
```

**82 is the number that the old naming hid.** Eighty-two companies have a date
saying when a round was announced and no evidence of when the money moved. Any Y
built on announcement dates rests on those 82.

Outside both dimensions, unchanged: 13 funding-known-window-undetermined, 5 SPV
indirect leads, 6 conflict-held, 122 unknown.

Every company row now carries, per dimension, the YES/UNKNOWN answer, the dates,
the **date semantics** behind them, and the source URLs — so a reader can see
which kind of date a company's answer rests on without inferring it.
`UNKNOWN` means not established. It is never zero and never a negative.

### Status names changed to say what they mean

| was | is |
| --- | --- |
| `OBSERVED_PRIMARY_POSITIVE` | `IN_WINDOW_PUBLIC_DISCLOSURE` |
| `OBSERVED_SUPPLEMENTARY_POSITIVE_ONLY` | `IN_WINDOW_ISSUER_SEC_TRANSACTION_ONLY` |
| `in_window_securely_dated` | `window_attribution`, whose ESTABLISHED value reads `ESTABLISHED_ONLY_FOR_THE_DIMENSIONS_MARKED_YES` |
| `observed_positive_label` | removed; it merged two different claims into one flag |
| `strict_window_positive_companies` | `companies_with_any_in_window_evidence_either_dimension` |

### The 13 stay undetermined, and the month rule is not adopted

A month-level reading of 2026-01-01 would move 12 of the 13 into the window, and
that rule is **not** adopted. Two reasons, both of which cut against it:

* a date's **shape does not establish its precision** — the raw value is
  `2026-01-01` with no qualifier, and nothing observed says which reading is right;
* **not finding an announcement does not prove the registry date wrong** either.
  The thirteen stay UNKNOWN on both dimensions, not reassigned to the other side.

### Buster's verification level, recorded exactly

The reviewer asked whether the 2025-04-21 claim rested only on a CDX timestamp.
It does not, and the evidence is now written into the review file:

* the CDX listing returned 9 captures, the earliest `20250421191622`, status 200;
* the **raw replay was fetched and its body read** — 180,949 bytes, 1,572
  characters of extracted text — at
  `web.archive.org/web/20250421191622id_/https://www.buster.so/blog/buster-fundraise`;
* the response header **`Memento-Datetime: Mon, 21 Apr 2025 19:16:22 GMT`**
  confirms the served capture is that one, and `X-Archive-Src` names the WARC;
* that capture's text contains "April 21st, 2025", the byline "Blake Rouse", and
  "Today we're excited to announce that we've raised $2.4M from incredible
  partners like Y Combinator, General Catalyst, General Advance, Kulveer Taggar,
  & many others."

What it establishes: the page carried that sentence by 2025-04-21 19:16 UTC, so
the **disclosure** is dated no later than that day and inside the window. What it
does not establish: when the money moved. So Buster answers **YES on disclosure
and UNKNOWN on transaction**, like the other 82.

### A definition recommendation, not a decision

`docs/y_definition_recommendation.md` sets out what each dimension measures and
cannot measure, including the look-ahead risk specific to Y-A: a disclosure date
is set by the company's PR calendar, which correlates with how well it is doing,
so Y-A partly measures willingness and ability to publicise. The recommendation
is to define Y as Y-A and **name it accordingly** — "a funding round publicly
disclosed between 2024-04-05 and 2026-04-04", not "raised in the window" — to
keep Y-B as a separate validity check rather than merging it, and to leave the
13, the 6 and the 5 out of both. Nothing is frozen and no model has been run.

## 16. Next exact task

Decide the **financing-proxy definition and the evaluation inclusion policy**,
which is now the binding constraint rather than data collection. Specifically:

1. Does an admitted dedicated-vehicle closing count as a funding outcome for the
   company, or only as corroboration? Five companies turn on this.
2. Are the 4 conflict-held companies excluded from evaluation, or assigned?
   CrowdVolt cannot be assigned from any evidence found.
3. Are the 126 companies with no observed in-window event admitted as negatives?
   **Recommendation: no**, and if the answer is no, state what the evaluation set
   actually is before any model is run.

Do not spend the 3 remaining Crunchbase calls on further sweeping. Collection has
reached the end of what free and public sources hold; the next gain is
definitional, and it is the sponsor's and the course staff's call, not an
agent's.
