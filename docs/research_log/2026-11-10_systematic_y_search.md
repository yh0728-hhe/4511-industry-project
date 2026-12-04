# Systematic Y search: documented base pass and remaining source work

User requested systematic company-level searches with Claude while conserving
Codex allowance. Input9fc2717, running claim6aa5cea, private branch only.
No paid API, purchase, new key, outreach, team-repository edit or model study.

## Result and interpretation

Public financing disclosure increased100->102/240 (42.5%). Issuer SEC
first-sale remains12; overlap11; either103/240 (42.92%, descriptive only),
neither137,176 event rows. No-public-event subset110->108. Verified financing
negatives0. Six conflict holds and13precision holds remain. FrozenFundingYv1
and results/verified unchanged; no v2 freeze or new endpoint policy.

Two admissions were independently reviewed:

- Aether Energy/Feldy: original company
  [announcement](https://www.aethernrg.com/blog/we-raised-funding-to-accelerate-our-expansion-of-the-aether-platform-and-provide-a-native-solar-design-tool-for-europe)
  reports USD2.5M seed onOctober24,2024, led by noa. Root read HTTP200 original
  body, same-day Tech.eu report, official YC current profile and historical
  Aether launch identifying Zayne Sagar/Shelby Bons. The issuer domain chain
  matters: this is not Aether Fuels/Therapeutics/Holdings. No exact closing or
  incremental post-cutoff capital inferred.
- Dawn/Raindrop: original issuer-provided
  [release](https://www.prnewswire.com/news-releases/raindrop-raises-15-million-to-detect-critical-ai-agent-failures-302628853.html)
  reports USD15M seed onDecember1,2025. Root read date/body, Lightspeed's own
  2025seed portfolio and YC founders/previous Dawn launch. September2026
  SeriesA is outside and not another in-window event. No exact closing inferred.

Rejected: Focal's widely repeated USD5M October2025 story belongs to financial
advisor getfocal.ai, with different founders from focalml.com AIvideo. Polar's
USD10M Accel round belongs to polar.sh, not GoldenBasis/polarfi.com. Their
aggregator presence is not independent identity proof. Hatchet's issuer
USD5.7M seed announcement isNovember9,2026, outside; retain known funding but
unknown closing. Soundry/Stacksync statements about imminent/ongoing seed
fundraising are leads, not completed financings. All decisions are explicit in
`data/metadata/systematic_y_20261110/root_adjudications.json`.

## Search coverage is now auditable

`results/candidates/systematic_y_search_v1/company_search_audit.json` contains
all240 IDs, aliases/domains, cached public founders/news links, existing
outcomes, actual queries, retrieval failures and unreviewed source channels.
The current YC identity anchor is joined with the older monthly identity
chain; otherwise renamed companies could still be searched only by stale names.

All139 initially unresolved-on-both-dimensions companies now have a recorded
first-pass targeted name/domain funding query. This is139/139 query coverage,
not139 financial outcomes or an exhaustive multichannel history. Seventy
company query records were recoverable from Claude tool logs; root completed
the remaining69 public web searches. Exact queries are retained. Repeated
queries count as costs/attempts, not additional companies.

All35 cached YC-news link rows across18companies were attempted without
requiring funding words in their headlines. There were33 distinct URL strings:
22HTTP200,9HTTPfailures,1malformedHackerNewsURLmissingitemID,1video requiring
a transcript. HTTP200 may be a paywall/consent shell, not complete body access.
No paywall bypass was attempted. Source HTML/text remains in the external local
runtime cache; only URL/status/hash/title/limits enter Git. The original WSJ
Raindrop headline was about AI failures, illustrating why title-keyword-only
funding triage misses relevant articles. An independent free issuer wire settled
the financing fact without requiring paid article access.

The importer verifies draft queries against actual completed search tool results
and body-read claims against fetch results. Successful exact-domain queries
can be recovered even when a worker hits a limit before writing its report;
those are DISCOVERY checks, not identity/funding conclusions. Root body reviews
and worker draft claims remain distinct. No importer or audit build assigns Y.

## Execution failure, usage and stop

Three Claude subscription invocations actually launched: two completed; third
hit the explicit session limit at16:53:23UTC. CLI reported reset15:40local
(America/Port-au-Prince). The fourth never launched. Total tool invocations
recorded across these workers:93WebSearch,6WebFetch; Write calls/usage metadata
are retained in execution_summary.json. CLI usage is not the live account
balance or a new invoice. No retries or paid model/API fallback.

The initial prompt's four-call session cap was mistaken for four search tools.
Later root edits raced with an already-started68-company third invocation,
causing avoidable overlap. This was scheduling waste, not additional coverage.
Future controllers must snapshot/hash immutable submitted prompts before launch
and acknowledge assignment changes; editing a live task file does not change
the prompt already consumed by the model. The audit retains the actual attempts.

Root continued free public search/source checks and offline reconciliation.
The Claude queue stopped. User explicitly requested continuation before the
base-pass checkpoint was finalized; root continues cached-source inventory and
targeted review within the17:30UTC bound. No background worker, watcher, timed
restart or guaranteed quota reset is claimed.

## Reproduce and continue

Commands run: build_multisource_y.py; audit_no_funding_survival.py (offline);
build_supplementary_status.py; build_primary_occurrence_review.py;
build_systematic_search_audit.py. Public cached-news collection used
collect_yc_news_search_audit.py --collect with an external cache directory.
import_systematic_search_run.py --run-dir imports only selected query/source
metadata from existing local runtime logs; it starts no model.

Funding181 tests:179passed,2optional-cache skips. Status/access23passed.
Candidate rebuilds verified byte-identical before commit. Frozen verified and
processed inputs untouched; changed/new files scanned for credential patterns.

The systematic base task is DONE only for its documented scope. Remaining
original-source work is NOT DONE: the saved source_followup_queue.json lists
137 still-unresolved companies and channels. First follow Soundry/Stacksync
planned-vs-completed seed, Sonia/Quivr cumulative-vs-new capital, CoCrafter2025
investment scope. Reuse the query ledger and rejected identities. Original
articles, exact-path archives and specific legal-entity filings remain conditional
follow-ups; no-result is not financingNO. No new user payment/approval is needed
for these free sources, but another Claude invocation requires model access.
