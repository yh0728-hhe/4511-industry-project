> Independent worker proposal from a source snapshot, not an execution certificate. Root corrections/dispositions in the R002 research log take precedence. Tested cases do not prove every boundary correct. Saved Humane history shows retained arguments, not every argument ever generated. The synthetic loop has executed; the real LLM/retrieval committee is not yet connected.

# R002: adversarial review of `review_inputs/closed_loop/`

Independent review, worktree-isolated. No code executed by this reviewer; findings
are from reading `contracts.py`, `guards.py`, `runtime.py`, `fixtures.py` and
`test_closed_loop_runtime.py` against the 16-fixture table in
`R001_offline_prototype_acceptance.md`. Root reports 25 passed / 1 OS-skipped test.
That result is consistent with everything below: none of these findings are
caught by the current suite, so a green run does not contradict them.

## Requirements (concrete bugs / gaps to fix before trusting this module)

1. **`ClosedLoopRuntime.run()` leaks an unstructured exception on an
   already-expired deadline.** `runtime.py:67` calls `self.budget.check()`
   *before* the `try:` block that catches `BudgetStopped` (`runtime.py:70-125`).
   Every other budget exhaustion path inside the loop is converted into the
   structured `OFFLINE_FIXTURE_ONLY_NOT_AN_INVESTMENT_PREDICTION` /
   `MORE_DILIGENCE` result. A pre-expired deadline or a pre-`stop()`ped budget
   instead raises `BudgetStopped` straight out of `run()`. Fixture 16 ("expired
   deadline... fail before starting") is satisfied in spirit but inconsistently
   in shape — callers must special-case the first call differently from every
   later one, and no test exercises this path through `run()` (only through
   `CallBudget.reserve`/`check()` directly).
   - **Fix:** move the initial `self.budget.check()` inside the `try:`, or wrap
     it in its own `try/except BudgetStopped` that returns the same structured
     dict with `stop_reason='STOP_OR_DEADLINE'`.
   - **Test to add:** `run_case` variant with `deadline` in the past (or a
     `CallBudget` pre-`stop()`ped) asserting `run()` returns the structured
     dict, not a raised exception.

2. **`FactStore.merge` key `(source_id, topic)` omits `company_id`.**
   (`runtime.py:35`) Safe today only because `ClosedLoopRuntime.run()`
   constructs one `FactStore()` per `run()` call and the gateway already
   rejects any candidate whose `company_id` disagrees with the request. But
   nothing in the type system stops a future caller from reusing one
   `FactStore` across two companies (e.g. a long-lived worker pool). Add
   `company_id` to the merge key now, while it is free, rather than relying on
   an external invariant that isn't enforced at this layer.
   - **Test to add:** construct one `FactStore`, `merge()` facts for company A
     and company B that share `source_id`/`topic`, assert both remain present
     under distinct keys.

3. **Silent content replacement is unobservable.** When a `VerifiedRecord` for
   an existing `source_id` is updated to a new `content_sha256` (simulating "the
   source changed"), `FactStore.merge` overwrites the old `Fact` for that
   `(source_id, topic)` key with the new one and bumps `revision`, but emits no
   trace event distinguishing "new fact" from "replaced fact for an existing
   source" (`runtime.py:32-40`). A later audit of `trace`/`admitted_fact_ids`
   cannot tell these apart. This is the concrete form of "identical sources,
   changed content" called out for this review.
   - **Fix:** have `merge` return which keys were replaced vs newly added, and
     have `run()` append a `SOURCE_CONTENT_REVISED` trace event (old `fact_id`,
     new `fact_id`, topic, source_id) when a key's `content_sha256` changes.
   - **Test to add:** admit a fact for `source-1`/`topic`, then admit a second,
     differently-hashed `VerifiedRecord` for the same `source_id`/`topic`;
     assert the trace contains the revision event and that the old `fact_id` is
     no longer in `admitted_fact_ids` but is still visible in `trace` history.

4. **`TemporalGateway` ledger is keyed only by `source_id`, globally.**
   (`guards.py:85`) If two companies' legitimate sources happen to reuse the
   same `source_id` string in a shared ledger/process, the gateway fails safe
   (`IDENTITY_OR_METADATA_MISMATCH`/`IDENTITY_MISMATCH` — never wrongly admits),
   but it silently *holds legitimate evidence* for whichever company's record
   isn't currently stored under that key. That is an availability bug, not a
   confidentiality one, and it is easy to miss in review because every
   observable symptom looks like "working as intended" (a HELD source).
   - **Fix:** require `source_id` to be namespaced by `company_id` at ledger
     construction (assert or compose the key as `(company_id, source_id)`), or
     document the uniqueness requirement and assert it eagerly.
   - **Test to add:** two companies' `VerifiedRecord`s sharing one raw
     `source_id` string in one ledger dict; assert the correct company's
     candidate is admitted and the other is held — current code never asserts
     this combination at all.

5. **No end-to-end test for cache/ledger isolation across two full `run()`
   calls sharing one mutable `cache` dict.** `test_cache_separates_context_and_company`
   only checks that `cache_key()` strings differ; it never drives
   `ClosedLoopRuntime.run()` twice with different companies against a shared
   `cache={}` instance to prove no fact leaks across the boundary at runtime,
   not just at the hashing layer.
   - **Test to add:** run `SYNTHETIC_COMPANY` and a second `OTHER_COMPANY`
     fixture through the same `cache` dict (as `test_cached_source_is_revalidated_not_blindly_trusted`
     does for revalidation) and assert each result's `admitted_fact_ids` only
     contains that company's facts.

6. **`MISSING_CAPTURE_PROOF` is unreached by any test.** `guards.py:103`
   handles "CDX lists a capture but replay fetch failed / returned nothing"
   (fixture row 2's first half); only the "returned a *different* capture"
   half (`SUBSTITUTED_CAPTURE`) is tested
   (`test_archive_substitution_rejected`). These are different failure
   classes with different real-world causes (replay outage vs. index/capture
   divergence) and should both be exercised.
   - **Test to add:** `VerifiedRecord` with `served_capture=None` (replay
     fetch failed) → assert `reason=='MISSING_CAPTURE_PROOF'`.

7. **Rejection-metadata leak check is not exercised for the cached-replay
   path.** `test_future_outcome_and_url_never_appear_in_rejection` only covers
   the first-seen `SOURCE_HELD` event. The structurally identical
   `CACHED_SOURCE_HELD` branch (`runtime.py:94-99`, revalidating a previously
   admitted fact against a now-revoked/changed ledger) uses the same
   `rejection` dict shape but is never asserted not to leak text/URL.
   - **Test to add:** admit a future-dated fact into the cache via a permissive
     first ledger, then re-run with a ledger that now rejects it, and assert
     the `CACHED_SOURCE_HELD` trace entries contain no leaked text/URL (mirror
     `test_cached_source_is_revalidated_not_blindly_trusted` plus the leak
     assertion from `test_future_outcome_and_url_never_appear_in_rejection`).

8. **Concurrency-cap rejections vs. call-cap rejections have different, unverified
   charging semantics.** In `CallBudget.reserve` (`guards.py:36-47`),
   `used[kind]` is incremented *after* the concurrency check, so a
   `CONCURRENCY_CAP` rejection never consumes budget and can be retried for
   free, while a dispatched-then-failed attempt (`CALL_CAP`-eligible) always
   stays charged. This is the correct and intended behavior but is not stated
   as an invariant anywhere and is not directly tested — existing tests check
   each cap in isolation, not the "reject-then-retry" sequence.
   - **Test to add:** hold one `search` reservation open with `concurrency=1`;
     attempt a second reservation, assert `BudgetStopped('CONCURRENCY_CAP')`
     and `used['search']` unchanged; release the first, retry the second,
     assert it now succeeds and `used['search']` increments exactly once.

9. **A Committee returning `INVEST`/`PASS` with non-empty `essential_gaps` is
   silently downgraded, not rejected.** `runtime.py:127` folds "gaps present"
   and "budget/pass exhausted" into the same `MORE_DILIGENCE` fallback with no
   distinguishing trace event. `FixtureCommittee` never produces this
   combination, so the real-committee-adapter case (a buggy or malicious
   committee claiming INVEST while still naming a material gap) is wholly
   untested and, today, unobservable in the trace.
   - **Fix:** explicitly raise (or emit a dedicated trace event +
     force-MORE_DILIGENCE with a named reason) when
     `decision in (INVEST, PASS)` and `essential_gaps` is non-empty, rather
     than relying on the generic `if result is None or gaps or stop!=...`
     branch to catch it by accident.
   - **Test to add:** a `Committee` double returning `INVEST` with a non-empty
     `essential_gaps` tuple; assert the runtime treats this as an invariant
     violation, not a quiet pass-through.

## Limitations (real, but out of scope for this offline module)

- `WorkspaceReader.read` has a TOCTOU window between `resolve(strict=True)` and
  `read_text()` (`guards.py:124-131`). Acceptable for a single-process offline
  fixture; a live worker needs OS-level sandboxing (container/user isolation),
  not just the path-allowlist check this class provides. The one skipped test
  (`test_symlink_escape_is_denied_when_os_allows_creation`) reflects that this
  worktree's OS permissions didn't allow creating the symlink — the guard logic
  itself (reject if the resolved path escapes `root`) is correct and already
  covered on platforms that allow the symlink to be created.
- The `self.cache` dict passed into `ClosedLoopRuntime` is mutated without a
  lock (`runtime.py:81,91`). Fine today because `run()` dispatches research
  tasks sequentially even though `RunRequest.concurrency` is validated as a
  field; true parallel specialist dispatch is not implemented yet, so
  `concurrency>1` is only exercised by direct `CallBudget` tests
  (`test_parallel_reservations_cannot_overspend_last_call`), not through
  `ClosedLoopRuntime.run()` itself. Needed before any real concurrent dispatch
  is added, not before that.
- Field-level temporal admission inside one structured source (e.g. a profile
  page with mixed historical and freshly-added fields) is not directly
  modeled; the current design's whole-text `content_sha256` binding means any
  edit to the page (including adding a new field) changes the hash and fails
  `CONTENT_MISMATCH` against the originally verified ledger entry, which is a
  safe default but depends entirely on the live adapter hashing text that was
  actually confirmed pre-cutoff at the granularity it later claims. This is a
  live-retrieval-adapter design question, not a fixable bug in the offline
  code reviewed here.
- `CallBudget`'s injected `clock` is assumed to always return a timezone-aware
  `datetime`; if it doesn't, `aware()` raises `ValueError` (not
  `BudgetStopped`) inside `check()`/`reserve()`, which is not caught by
  `ClosedLoopRuntime.run()`'s `except BudgetStopped` and would propagate as an
  unrelated exception type. Low risk (the only clock used today is the
  well-formed default), but worth a constructor-time assertion if `CallBudget`
  is ever wired to an external/injected clock.

## Unknowns (cannot be resolved offline)

- Nothing here establishes that a *live* committee adapter will actually
  reject stale `fact_revision`/`argument_revision` pairs correctly once real
  LangGraph state threading is involved — `test_stale_revision_refused` only
  proves the `ClosedLoopRuntime` coordinator-side check works against a
  deliberately-stale fixture double, not that a real adapter can't bypass it
  via its own internal checkpointing.
- Residual pretrained-future-knowledge leakage into `CommitteeResult.rationale`
  or `essential_gaps` text cannot be tested offline at all (no model is
  running); this remains an explicit, acknowledged limitation per
  `R001_agent_reuse_decision.md`, not something this review can close.

## Minor / low severity

- `CompanySeed`'s domain regex (`contracts.py:35`,
  `[a-z0-9.-]+\.[a-z]{2,}`) accepts malformed domains such as `a..com`
  (the greedy `[a-z0-9.-]+` can absorb the double dot). Not security-relevant
  today since `domain` only feeds `cache_key` hashing and fixture URL
  construction, not any real retrieval/trust decision — tighten before
  `domain` is used to drive live retrieval policy.

## Explicitly not proposed (per review scope)

- Not proposing to hide raw source text from the committee after an LLM has
  already seen it — the design already keeps rejected/unadmitted text inside
  the gateway and never echoes it (`guards.py:107`, `runtime.py:90,99`); that
  boundary is correct and this review only adds tests for edge cases of it.
- Not claiming schema omission (e.g. a `CompanySeed` that lacks a
  `funding_total` field) by itself prevents file access — file access is
  correctly gated by `WorkspaceReader`'s explicit allowlist/root-containment
  check (`guards.py:124-130`), a separate and necessary control.
