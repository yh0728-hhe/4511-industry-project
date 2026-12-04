# Systematic financing-source search and audit

This protocol addresses missed original news links, historical names and
issuer timelines. It is a search-work audit, separate from funding labels.
Fixed outcome window: April5,2024 through April4,2026 inclusive.

## Fixed universe and reuse

Every output contains all240 company IDs. Existing accepted events, identity
aliases/domains, public founders and cached YC links are joined by ID. An
existing positive does not imply a complete history; a cached news card does
not imply its original article was read. The current new pass targets139
companies for which neither funding dimension is established at input9fc2717.
Prior known facts and unresolved questions accompany subsequent assignments.

## Per-company steps

1. Resolve current and historical name/domain using the existing identity
   chain; inspect YC news links for actual financing leads. Same-name matches
   need people/product/domain evidence. A rename alone is not legal continuity.
2. Execute a recorded name/domain funding query. Include historical aliases
   when the company changed names. Save exact queries and failed attempts.
3. Follow promising original company, founder, investor or press sources.
   Record the original date, what that date means, financing instrument,
   amount semantics, named investors, issuer identity and unresolved facts.
   Different publications of one amount/syndicate are not automatically rounds.
4. Use archived versions for concrete missing/changed article paths. Use
   regulator searches for concrete legal-entity leads. Mark these conditional
   channels NOT_CHECKED unless actually attempted; no exhaustive claims from
   a single name query or homepage silence.
5. An independent root review is required before a finding changes Y.
   Disclosure dates never become closing dates by default. Original investor
   check sizes are not total round sizes. SPV fundraising is not issuer capital.

The channels are IDENTITY, YC_NEWS, DISCOVERY, ISSUER, INVESTOR, PRESS, ARCHIVE and
REGULATOR. Exact executed queries/URLs are retained per company. No result,
access failure, snippet-only lead and body read are different states. Unknown
channels remain visibly pending, rather than being credited to earlier vague
claims that all companies were searched.

## Provenance controls

The importer extracts actual WebSearch requests and WebFetch request/result
pairs from local worker logs, dropping raw model transcripts. A draft query
without a matching executed tool request cannot count. A claimed body read
without a successful tool result is downgraded. A successful worker WebFetch
is still not an independent root review or proof that every sentence is true.
Retried companies can have multiple attempts; the company is counted once.
Successful exact-domain queries can be recovered directly from tool logs before
a worker finishes writing its report. These are DISCOVERY checks, not presumed
press-body reads or inferred financing findings. Failed/incomplete tool requests
do not count as completed searches; their attempts remain in execution metadata.

No lookup importer assigns financing negatives or changes outcomes. Existing
FundingYv1/results/verified remain untouched. Current survival observations
are separate from historical outcome status and historical-X eligibility.

## Measured progress and remaining work

`results/candidates/systematic_y_search_v1/company_search_audit.json` exposes
each company's completed and missing documented checks. Its manifest counts
executed-query coverage separately from financial-outcome coverage. It never
certifies an exhaustive public financing history. A complete base-query pass
still leaves conditional archive/regulator work and unresolved dates/amounts.

Task SYSTEMATIC-Y-20261110 runs at most four Claude subscription invocations,
twelve minutes each, with a shared17:30UTC deadline and no paid API fallback.
An initial prompt ambiguity made the first worker confuse four model sessions
with four search tools. The second correctly executed37 searches for35 companies.
Remaining assignments distinguish session/tool budgets. An attempted reduction
raced with the already-started third worker; its actual68-company input included
some repeated companies. The audit retains these attempts and counts each company
once. The third invocation then hit an explicit subscription session limit;
the fourth was never started. Root completed the69 companies still missing a
documented query. All139 have a base query; full source review remains pending.
This failure/waste is recorded, not reported as full search coverage. Future
workers must snapshot/hash immutable submitted assignments before launch; never
mutate queued prompts without a controller acknowledgement. A fresh account
limit or user stop ends the queue without paid fallback.

## Additional original-news pass

All35 cached news-link rows for18 target companies were attempted, with no
funding-title keyword filter. These correspond to33 distinct URL strings;
22 returnedHTTP200,9failed with HTTP status,one HackerNewsURL lacked its itemID,
and one video requires a transcript. HTTP200 may be a paywall or consent shell;
it is not recorded as an independently read complete article. Full original
pages stay in the external runtime cache. Malformed links are not guessed.
