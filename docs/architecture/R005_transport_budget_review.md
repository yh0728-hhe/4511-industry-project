# R005 — Transport/Budget Static Review (CALL 5)

Scope: `transport_review/src/closed_loop/archive_transport.py`,
`openai_backend.py`, and their tests. Static read-only review; no execution,
no network, no model calls, no re-running the sealed pilot. Findings are
split into **defects** (concrete failing input + fix) and **limitations**
(already acknowledged, not fixable by code review).

## Defects

### D1 — Lease file can leak if write fails after `O_EXCL` create
`APISpendEnvelope.__init__` creates the `.lock` file with `O_CREAT|O_EXCL`,
assigns `self._lease_path`, then writes/fsyncs lease JSON in a separate
`with os.fdopen(...)` block that is **not** covered by the surrounding
`try/except Exception: self.close(); raise`. If `json.dump`/`fsync` raises
(full disk, revoked permission mid-write, a `MemoryError`, etc.), the empty
or partial lock file is never unlinked, and every subsequent
`APISpendEnvelope(..., journal_path=path)` call — even after the process
exits — fails with `API_PILOT_LEASE_ALREADY_HELD` forever.
**Fix:** wrap the `os.fdopen` write in `try/except: lease.unlink(missing_ok=True); raise`.
**Test:** monkeypatch `os.fdopen` to raise after `os.open` succeeds; assert the
`.lock` file does not exist afterward.

### D2 — Silent double reservation on `CallBudget` identity mismatch
`StructuredModel.reservation()` (`native_support.py:151`) only skips its own
`budget.reserve('model')` call when `backend.call_budget is binding.budget`
(exact object identity). If a binder ever constructs `OpenAIModelBackend`
with a `CallBudget` instance that is *equal in config* but not the *same
object* as the one passed to the committee/specialist binding, every model
call is reserved twice against two different counters, silently doubling
the effective cap instead of raising. This is exactly the "competing
simultaneous reservations" failure class, just via mis-wiring rather than
threads.
**Fix:** make the invariant loud, not implicit — at `OpenAIModelBackend`
construction (or wherever `binding` is assembled) assert
`backend.call_budget is call_budget`, raising `ValueError` on mismatch,
instead of branching silently at call time.
**Test:** construct a binding with two distinct-but-equal `CallBudget`s and
assert construction fails rather than the model call double-reserving.

### D3 — `ArchivedWebsiteProvider` request/cache state is unsynchronized
Unlike `CallBudget`, which locks every check/reserve, `ArchivedWebsiteProvider`
mutates `self._request_count`, `self._responses`, `self.attempts`, and
`self.receipts` with no lock. `RunRequest.concurrency` can be >1 and
`CallBudget.reserve()` explicitly supports concurrent in-flight calls. A
single provider instance shared by two concurrent specialist tasks is a
TOCTOU race: two threads can both pass
`self._request_count>=self.max_requests` before either increments (cap
exceeded by N-1), and two threads requesting the same not-yet-cached URL can
both miss the `self._responses` cache, each dispatching and reserving a
*second* physical HTTP call for what should be one cached logical lookup —
contradicting the dedup already proven only for *sequential* calls by
`test_repeated_lookup_does_not_repeat_http_or_invent_new_evidence`.
**Fix:** add a `Lock` around the check-increment in `_get` and around
cache read/insert, mirroring `CallBudget`'s pattern; or document/assert
single-threaded-only use and raise if re-entered concurrently.
**Test:** two threads calling `provider.search()`/`_get(same_url)`
simultaneously via a fake client with an internal barrier; assert exactly
one physical call and no `max_requests` overrun.

### D4 — `decode_as` rejects a spec-conformant integer for a `float` field
`schema_for(float)` emits `{"type":"number"}`, which OpenAI's structured
output can legitimately satisfy with an integer-valued number (e.g. `10`).
`decode_as` does `if type(value) is not kind: raise ValueError`, so
`decode_as(float, 10)` fails even though `10` is a valid `number`. No
dataclass in the current schemas declares a `float` field, so this is
latent, but any future float field will fail-closed on a fully valid
response (`BudgetStopped('API_INVALID_STRUCTURED_OUTPUT')`, not refunded).
**Fix:** `if kind is float and type(value) is int: return float(value)`
before the strict equality check (bool must stay rejected for both `int`
and `float` kinds — verify `type(True) is int` is `False` so this is safe).
**Test:** `decode_as(float, 10) == 10.0`; `decode_as(float, True)` still
raises.

## Verified correct (no bug found)

- **Redirect/domain identity**: at most one alternate is ever followed
  (`allow_reindex=False` on the recursive call); the alternate must target
  the *same* `original` URL (`match[2]!=original` rejected) and a *different*
  timestamp (`match[1]==ts` rejected); the alternate timestamp is
  independently re-verified via a fresh exact-timestamp CDX query before
  replay, not trusted from the `Location` header; the admitted fact is
  labeled with the **alternate's own** `when`/`served_capture`, not the
  originally requested capture's time (confirmed against
  `test_alternate_capture_requires_new_index_check_and_uses_actual_date`).
- **Date validation**: `aware()` enforces tz-aware `as_of`/`deadline` at
  `RunRequest` construction; CDX `timestamp` strings are constrained to
  `\d{14}` and parsed with `strptime` (invalid calendar dates fail closed);
  `Memento-Datetime` is mandatory, strictly parsed, and must equal both the
  CDX-selected `when` and the requested replay URL before admission.
- **Per-request budget ordering**: the provider's own `max_requests` cap is
  checked *before* `CallBudget.reserve('search')`, so a capped request never
  consumes a budget slot it didn't get to use (`test_provider_request_cap_is_enforced`,
  `test_each_http_request_reserved_before_dispatch`).
- **Failure semantics**: transport/CDX/decode failures are recorded as
  distinct attempt statuses and never coerced into a business conclusion
  (`test_failure_not_converted_to_no_funding_or_death`); provider errors from
  the SDK are redacted before re-raising as `BudgetStopped`
  (`test_failed_attempt_keeps_reservation_and_redacts_provider_error`).

## Known limitations (not defects)

- No liveness check on the `.lock` file: a crashed process leaves a stale
  lease that blocks all future runs on that journal until manually removed.
  This is the conservative, correct choice for a single trusted writer
  without OS-level process tracking, but it is an operational limitation.
- Domain-anchor matching ignores port and is caller-supplied cohort
  metadata, not independent ownership proof (already documented in
  `ArchivedWebsiteProvider`'s docstring) — out of scope for this static
  review to fix.
- `APISpendEnvelope`/`ArchiveHTTPClient` are trusted in-process Python; this
  review cannot and does not claim OS-level sandboxing, and the recorded
  dollar figures remain estimates, not the provider's actual invoice.


## Root disposition (independently implemented and tested)

D1 fixed: lease-write/fdopen failures close the descriptor and remove only the
newly owned lease; fixture failures at fdopen and fsync both permit reacquisition.
D2 fixed at NativeBinding construction: a backend owning another CallBudget is
rejected before dispatch. D3 fixed by a provider-owned reentrant lock serializing
search/cache/request ownership; 16 concurrent identical lookups dispatch once.
D4 fixed: JSON-schema number accepts integer values as float, still rejects bool.
Root additionally found that sealing/closing a pilot must reject reservations on
the existing in-memory owner, not just on restart; added and tested that guard.
No sealed real pilot was reopened or rerun. These are code fixes, not permission
to use the remaining API balance. Provider serialization trades parallel fetch
throughput for bounded, deduplicated physical-request accounting.
