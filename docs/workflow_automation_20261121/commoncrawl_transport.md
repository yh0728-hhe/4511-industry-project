# Bounded Common Crawl source transport

The isolated transport is a prerequisite for directly acquiring historical WARC inputs. It is not yet connected to automatic discovery, does not add another research controller, and never admits facts itself. The existing source/date/name verifier and TemporalGateway remain responsible for admission.

Claude returned the index builder and child-worker drafts through bounded no-tool calls based on public code and interface requirements. Both responses had one Markdown fence; raw wrapper SyntaxError records remain unchanged, and a separate review records fence-only normalization. The larger structured task timed out. This is not a controlled causal finding about output mode. Codex implemented pointer revalidation and the parent process boundary, and reproduced/fixed three worker defects before accepting its draft: unknown payload fields before HTTP, duplicate response headers lost through dictionary conversion, and foreign HTTPError URLs. A separate oversized timeout-integer conversion defect in the Codex parent was also fixed.

Pure request builders fix endpoints to index.commoncrawl.org/{collection}-index and the validated data.commoncrawl.org WARC path. They preserve both index filters, generate Range from genuine bounded integer offsets, and revalidate pointer metadata with the existing strict index parser. A pointer remains a non-evidence locator.

The child handles exactly one GET with a strict operation schema, fixed headers, no cookies/authentication, no redirect following, no retries, no TLS changes and bounded body/headers. The parent enforces a whole-process deadline and strict bounded JSON/base64 IPC; it never retries in-process.403/429responses are returned to the policy owner rather than bypassed. HTTP/timeouts do not prove archive absence. This is a trusted application boundary, not an OS sandbox or execution/billing attestation.

APIs: IsolatedCommonCrawlHTTPClient.fetch_index(homepage,collection,timeout=...,check_deadline=...) and fetch_record(pointer,collection,timeout=...,check_deadline=...). Callers must reserve their existing HTTP budget, capture request/response provenance, and subsequently verify/admit sources. Invalid inputs are rejected before a child process is launched. The client returns HTTPResponse only, never a fact or proof record.

27focused offline tests pass (7request,9worker,11parent), including one real child execution with an invalid mode and no target URL. Existing audited real-pointer endpoint/Range matches were verified with0HTTP/models. Full private profile:1,291tests,1,287passed,4skipped,sixstages. A separate finite live verification is frozen at2requests/10seconds per request/30seconds total/0models, using the same previously inspected Danswer homepage. It is not a new company-quality case. Its actual result is recorded below.

## Actual finite transport probe

At source commit e826977, one index attempt reached its10second parent deadline; the outer probe completed in11.334seconds including cleanup. There was one child/request intent, zero completed HTTP responses, no record request, no model calls and no source admission. A partial child stdout contained only the sanitized TimeoutError envelope; it was not accepted as a response or recovered as success after the deadline. No retry, current-site fallback, alternate host, or budget transfer occurred. The existing sealed real source was not changed.

This verifies the timeout stop path, not normal live retrieval or general archive absence. Network timeout cause remains unknown. The source/test commit passed private CI run46298421270. Automatic discovery integration remains a separate unfinished step.

## Opt-in discovery integration (offline validated)

Formal discovery config accepts verify_commoncrawl=true and explicit commoncrawl_collection (e.g. CC-MAIN-2024-10). Both default disabled/absent. The same sole navigation owner consults this verifier only for an exact anchored root homepage after successful Wayback index response with no eligible returned capture. Restrictions, errors, timeouts or stopped budgets never enable route switching. Every index/Range attempt reserves the existing search budget; no additional allowance.

Strict WARC verification and unchanged temporal gateway precede release. Private request intents, response bodies/hashes and receipts are retained; plan/cache identities bind collection and implementation. Full private offline profile:1,309tests/1,305passed/4skipped,sixstages. Checks use invented injected sources; normal live retrieval remains unverified and previous timeout probe is not restarted.

## Observed paths from verified WARC

The strict WARC receipt includes up to16observed same-host links extracted by the existing historical_links module. Verifier releases them only after candidate admission with a real Fact and no rejection. Every hint retains source ID and capture timestamp, with target_content_verified=false; raw links never become facts. Foreign hosts, implicit www aliases and sensitive query strings are omitted. Existing sole navigation owner sends requested observed paths through its archive verifier without another managed search. Invalid WARC, rejected admission and terminal budget withhold hints. This does not add CommonCrawl deep-path support or verify a target without reading it. Sealed bootstrap hint seeding was subsequently added through the same trusted-loader path; see sealed_warc_bootstrap.md. Latest private offline1,313tests/1,309passed/4skipped.

## Failure-stage observability

commoncrawl_holds.json records fixed index/record/gateway failure codes separately from physical HTTP attempts and successful source receipts. Empty eligible-pointer lists, malformed index, invalid WARC, retrieval failure, unexpected status and gateway rejection remain distinct. Every hold says availabilityUNKNOWN and archive_absence_provenfalse; no exception text or negative company label is synthesized. Cache hits do not duplicate diagnostic records. Latest private full offline1,327tests/1,323passed/4skipped.
