# Funding Y: a testable route toward 90% coverage

Status: research/brainstorm checkpoint; no new company labels, negative-label
policy, endpoint, or paid experiment adopted. User requested a discussion with
Claude within a 30-minute budget. Three real, sequential CLI discussions were
independently checked by Codex. Raw drafts contained errors; the dispositions
below supersede them. This is the historical plan. The20-case first pass was subsequently run in69cb046; a continued primary-source pass is documented in docs/research_log/2026-11-09_y_night_followup.md. Planned effort assumptions below are not measured uniform per-case timings.

## 1. What 90% means and what the current data establish

Keep all 240 locked cohort IDs. Target: a defensible financing outcome for at
least 216 companies, not 216 positive companies or 216 complete financial profiles.
Decision date: April 4, 2024. Outcome interval: April 5, 2024–April 4, 2026 inclusive.

Remote funding branch verified unchanged at `f60986338fe9e3a65f5ff1cf735a96b6d94112c6`.
The committed funding manifest reports 93 public-disclosure YES and 12 issuer
first-sale YES, overlapping in 11 companies: 94 have either kind of evidence;
146 have neither. This union is a planning baseline, NOT an adopted main endpoint
or proof of complete histories. The disclosure endpoint alone starts at 93.
The respective gaps to 216 are 122 and 123 companies. Amount, lead investor,
valuation and round name need not all be known to establish a binary event.

Unresolved groups: 13 known-funding/window-uncertain, 6 conflicts, 5 SPV-only,
117 no-event-returned, 3 unresolved identities and 2 empty profiles. The first
three groups contain at most 24 potential resolutions, not 24 guaranteed gains.
Even resolving all 24 leaves 98 further outcomes needed under the 94 baseline.

Joining existing tables by locked ID gives, among the 146 unresolved companies:
119 FRESH archive leads, 13 STALE_OVER_1Y leads, 7 STALE_6_12M, 2 FETCH_FAILED,
3 NO_CHANGE_BEFORE_CUTOFF and 2 NO_CAPTURES. Eleven of the 117 no-event companies
have a STALE_OVER_1Y lead. Therefore the whole-cohort 17 stale leads cannot be
added to the funding numerator. Two pre-endpoint shutdown declarations already
exist, but neither establishes absence of earlier in-window financing.

## 2. What authoritative methods actually support

| Reference | Applicable lesson | Limit for this project |
|---|---|---|
| [Yimfor & Garfinkel, Predicting Success in Entrepreneurial Finance Research](https://www.biz.uiowa.edu/faculty/jgarfinkel/pubs/Entr_res_predictg_succ_forthcoming.pdf), sections 4.2/6 | Follow-on funding within two years is a studied early-stage performance proxy. | Does not certify our labels, supply our missing observations or establish a universal 90% rule. |
| [PitchBook's research process](https://pitchbook.com/help/pitchbooks-research-process) | Combine secondary research with direct calls/emails to knowledgeable participants. | A database match or missing row is not a complete financing-history attestation. |
| [SEC Form D instructions, item 7](https://www.sec.gov/info/edgar/forms/formd.pdf) | First-sale date refers to the first investor's irrevocable contractual commitment. | Not a verified bank-transfer date. Offering totals/amendments are not automatically separate VC rounds; filing absence is not financing absence. |
| [Crunchbase data dictionary](https://data.crunchbase.com/docs/data-dictionary) | `announced_on` concerns public announcement. | Preserve date semantics; do not assert it proves a closing date or that an unavailable precision field can be recovered by recalling it. |
| [Eurostat business-demography methodology](https://ec.europa.eu/eurostat/cache/metadata/EN/bd_sims.htm) | Economic cessation and non-reactivation underpin enterprise death; mergers/reorganizations are distinguished. | Not equivalent to website silence. Jeff's rule remains a separately named project proxy. |
| [AAPOR Standard Definitions](https://aapor.org/standards-and-ethics/standard-definitions/) | Record every disposition and examine nonresponse bias. | A high response rate alone does not establish absence of bias. |
| [OECD Start-ups Database methodology](https://www.oecd.org/content/dam/oecd/en/publications/reports/2026/03/the-oecd-start-ups-database_6b7828eb/be8e5317-en.pdf) | Link identities and harmonize/deduplicate multiple financing sources. | Its June-2025 data snapshot does not complete our April-2026 window; accessible company-level microdata have not been established here. |
| [Bekker & Davis, positive-unlabeled learning](https://proceedings.mlr.press/v94/bekker18a.html) | Learning with unknown negatives requires assumptions about selection. | Does not generate verified company labels or repair outcome coverage by imputation. |

These support a triangulation and validation workflow, not a claim that one
provider is universally complete. Announcement-based proxies can be legitimate
if prespecified; 82 disclosure-only companies are not automatically 82 errors.
Changing from actual follow-on occurrence to observed public disclosure would
still require an explicit project decision. No such change is made here.

## 3. Ranked acquisition methods and realistic gates

1. **Target existing evidence defects, then use a systematic company/investor
   announcement and news protocol.** Search legal names, product names, old/new
   domains and founder-linked aliases. Retrieve full sources, distinguish a new
   financing from initial YC capital, conversions, secondary sales, cumulative
   totals and repeated publicity. The specific defects cover 29 companies if
   identity/empty-profile cases are included; resolving identity alone earns no
   outcome credit. No forecast of the number of new outcomes is supported yet.
2. **Search for affirmative public statements of financing history.** Founder
   interviews, company letters and financial disclosures might explicitly state
   no further external capital through a date covering the endpoint. This can
   provide company-reported negative evidence without new outreach. A loose word
   such as “bootstrapped,” a net cash-flow zero, or no announcement is insufficient.
   This method is PROPOSED/UNMEASURED; no qualifying cohort statement was established
   in this discussion.
3. **Use independent institutional exports only where genuinely accessible.**
   An authorized PitchBook/Dealroom or other fresh export might add deal evidence;
   absence of a deal remains non-confirmation. Existing WRDS PitchBook access was
   denied; accessible Preqin stopped at March 29, 2025. Do not repeat those as new
   full-window solutions. [Columbia's official PitchBook page](https://business.columbia.edu/research-resources/database-resources/pitchbook-access)
   limits its stated access to CBS affiliates; user eligibility is unverified.
   This plan calls for no purchase, new credentials or assumed entitlement.
4. **Prepare narrowly scoped company confirmation for remaining cases.** A
   founder/CEO/CFO or another respondent with company-wide financing knowledge can
   report YES/NO/UNSURE for the exact interval and instruments. Amounts are optional.
   An investor can confirm its own participation; “we did not reinvest” is not
   company-wide NO. Responses remain attributed self-reports with limitations.
   Existing public statements may suffice; private outreach is DRAFT ONLY here.
5. **Continue survival assessment in parallel as an auxiliary dimension.**
   Inspect historically relevant business content, dated activity, legal/brand
   continuity, pivots and acquisitions. Preserve archive gaps and fetch failures.
   Apply Jeff's authorized heuristic as `PRESUMED_DEAD_JEFF_RULE`, distinct from
   a verified closure declaration. Neither status fills funding UNKNOWN with 0.

An SH01 share allotment can reflect conversions/options/reorganization; an
SPV raising from LPs need not mean the target received new money. These are
leads until the actual financing relationship is corroborated. No-hit searches
and registry absence, even after a bounded complete protocol, remain
`SEARCHED_NO_PUBLIC_EVENT_RETURNED`, not `COMPANY_REPORTED_NO_FUNDING`.

## 4. Reproducible feasibility pilot, before scaling

See `data/metadata/y90_brainstorm_20261109/feasibility_sample.json`. Selection is
deterministic within disjoint strata using a recorded hash seed and input hashes:

| Unresolved stratum | Planned companies |
|---|---:|
| Window/date uncertain | 3 |
| Conflicting evidence | 2 |
| SPV-only leads | 2 |
| Identity unresolved | 2 |
| Empty profile | 1 |
| No-event: directory-active plus fresh lead | 4 |
| No-event: stale lead | 2 |
| No-event: directory-inactive | 2 |
| No-event: website-fetch failure | 1 |
| No-event: directory-acquired | 1 |
| Total | 20 |

Two existing funded cases and two closure cases are OPTIONAL separate controls,
never new coverage. Closure controls must not automatically yield funding NO.
The sample deliberately tests different failure modes; it is not a probability
sample and its raw yield cannot be projected onto the remaining population.

Proposed effort cap: six focused query families and twelve researcher-minutes per
case, excluding later independent review. These are planning limits, not measured
throughput; a full 20-case exercise is up to four sequential researcher-hours,
not a completed 30-minute experiment. No new paid API/decision-model calls are
part of this plan. Reuse caches and genuinely independent leads before requerying.

Per-case audit: identity chain, source URL/access time, relevant excerpt, claimed
event/date interval, source-publication date, date semantics, financing instrument,
new-capital versus conversion/cumulative interpretation, scope of any NO statement,
searches/failures, survival evidence kept separately, reviewer disposition and
elapsed effort. Freshness/availability of a website alone establishes neither
funding nor operating survival.

Decision gates, fixed before a run:

- Review every proposed new YES/NO against its source and existing conflicts;
  retain unresolved cases rather than hide them or change the denominator.
- If at least 17/20 genuinely resolve, the route merits expansion; this is an
  effort-allocation gate, NOT a 90% population guarantee or confidence interval.
- If 8–16 resolve, scale only the productive methods/strata and prepare direct
  confirmation for the rest. If fewer than 8 resolve, do not repeat the same
  public-search loop indefinitely; reassess sources and confirmation needs.
- Count outcomes, confirmed/reporting tiers and query completion separately.
  Reassess reaching 216 only against the agreed endpoint and actual incremental
  results. A scoped confirmation campaign has unknown response/recall error;
  no response remains UNKNOWN.

## 5. Company-confirmation template — NOT SENT

Subject: Academic research — financing-status confirmation (no amounts required)

We are conducting an academic study of YC W24 companies. Could a person with
company-wide financing knowledge confirm the following for [company/legal entity]?

1. From April 5, 2024 through April 4, 2026, did the company receive any new
   external equity/SAFE/convertible-note financing? YES / NO / UNSURE / PREFER
   NOT TO DISCLOSE. Please distinguish new capital from conversion of earlier
   instruments and from the original YC investment. Grants/revenue/debt outside
   this scope would be recorded separately unless the project includes them.
2. If YES, what was the date or date range and instrument? Amount and investor
   names are optional. If NO, does that answer cover the whole company rather
   than only one investor's participation? A public reference is welcome.
3. Separately, was the business operating, acquired or closed on April 4, 2026?
   If changed, an approximate date and any public reference would help.

No messages were sent, contact list exported or credentials requested. Public
historical statements can be checked first; outreach requires an actual later
instruction to contact the intended recipients.

## 6. Discussion dispositions and scope

Rejected from Claude drafts: invented method-specific gains; stale/closed =
funding NO; registry absence = tiered actual NO; YC status = operating truth;
commits = event dates; SH01 = new cash; 9/12 prior task cap = account monthly
quota; completed institutional probes presented as fresh solutions; mixed
whole-cohort and unresolved stratum counts; “94 resolved main Y”; and a pilot
breakdown that omitted the two conflict cases. Root's tables above are definitive.

The third draft also expanded scope to grants and presented confirmation as
the only possible evidence channel. Neither is adopted: instrument scope must
be fixed explicitly, and adequate comprehensive records or scoped existing
public statements can support reported NO without new contact. All evidence
remains fallible; no source receives an automatic factual-certainty guarantee.

The three discussions used Claude subscription access. New paid data/API calls:
0. New decision-model API calls:0. Financing labels changed:0. The sealed Abel
pilot was not reopened. Root did a few exploratory searches for three sampled
companies to inspect source types, not a completed per-company protocol; no new
funding evidence was admitted. This checkpoint delivers a plan and evidence
standards, not a claim that the 90% target has already been attained.
