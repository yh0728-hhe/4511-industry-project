# Offline collector hardening and partial independent review

No data API was called. Existing company labels, financing events, raw inputs,
frozen outputs and the sealed Abel pilot remain unchanged.

## Corrected failure paths

Both legacy Crunchbase collectors previously continued after a failed round
batch and then classified affected companies from an empty history. They now
abort before writing classifications on an error, malformed response, count
disagreement, invalid/duplicate round UUID, or unexpected organization owner.
Count agreement checks response consistency; it does not certify complete
traversal or a company's complete financing history.

The transports previously retried up to three times while returning one spent
boolean. They now make at most one HTTP attempt per reservation. Cache hits
make no HTTP attempt. A cache-write failure after a valid response emits a
warning and retains that response in memory, without an automatic refetch.
This preserves data/call accounting but does not assert that the raw cache was
successfully persisted. Full shared-budget/crash-recovery architecture remains
outside this legacy patch.

Two cohort IDs resolving to the same registry organization now cause an error,
rather than duplicate cohort outcomes. An offline inspection found zero such
collisions in each existing exported base/recovery table; this was a prospective
guard, not evidence that existing company rows were duplicated.

Known amount zero stays zero, all-unknown stays blank, and cents are preserved
with Decimal. No-amount and no-event remain different questions. The old module
claim that registry absence proves a financing negative was removed.

## Independent review and root dispositions

The first Claude review invocation requested exact filenames and performed no
review; it is recorded as incomplete, not successful work. Root supplied exact
paths on redispatch. Claude read the four code/test files and wrote audit.json,
then hit an explicit session limit before writing its summary. Root reviewed
the saved audit; this is a partial static review, not an execution certificate.
Claude did not run tests. Its references to test assertions are not independent
test executions. Later root changes, including UUID guards, postdate its snapshot.

| Finding | Root disposition |
|---|---|
| Cache-write error discards an already valid response | Fixed; regression retains response with one mocked HTTP attempt |
| Reverse organization-to-two-company ambiguity | Fixed; regression rejects the second owner |
| Zero amount collapsed with unknown amount | Fixed using Decimal and explicit null handling |
| Duplicate rounds can share an ordinal | Duplicate/missing/invalid UUID now rejected before classification |
| UNRESOLVED groups several resolution failure types | Existing resolution/note columns retain distinctions; no new financing-negative claim |
| Per-run budget closure not exercised by supplied tests | Static integration review only; no live API or shared quota certification claimed |
| Event schemas differ between base/recovery exports | Existing interface difference retained; downstream unified builder handles them |

173 funding tests:171passed,2optional-cache skips. New controls cover request
errors, timeouts, malformed/count-disagreeing responses, wrong ownership,
duplicate UUIDs, reverse identity collisions, monetary zero/cents, cache hits
and cache-write failure. Python compilation passed. All network operations in
these tests were mocked. No new financing label or coverage gain is claimed.

API-pagination reference:
[Crunchbase's official guide](https://data.crunchbase.com/docs/paginate-search-results).
It requires stable query/cursors, UUID reconciliation and explicit end/error
handling. These legacy scripts still do not implement a general traversal;
known partial pages now fail instead of being silently accepted.

## Actual stop state

At approximately04:56UTC, both active Claude invocations explicitly reported
the session limit, with a03:50local reset. Further Claude launches are disabled
for this session; no paid fallback or retry loop. Root Codex work continues
until08:45UTC/03:45local, user interruption or Codex's actual limit. No promise
is made about platform-managed quota recovery.
