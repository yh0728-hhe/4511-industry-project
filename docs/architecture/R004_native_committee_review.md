> Static review of a source snapshot, not an execution certificate. Root subsequently fixed overlapping committee evaluation, process-wide socket-guard ownership, and evidence-review trace coverage, and added cancellation regressions. This review predates the final live API budget journal and archive transport; those require separate review.

# R004: Native Committee Round — Adversarial Review

Scope: `native_review/src/closed_loop/{native_committee,native_support,graph_driver,
offline_network}.py` and their tests only. Not re-litigating R002 findings. No code
executed; all conclusions are from static reading of the committed source.

## 1. Defect — shared mutable trace/call state on a reused committee instance

`NativeDialecticCommittee.evaluate_async` resets `self.last_trace=[]` and
`self.last_calls=[]` **on the instance**, not per-call, then appends to them during
execution (`native_committee.py:62-109`). The per-call model binding
(`NativeBinding`) is correctly call-scoped and isolated via a fresh `ContextVar`
set per invocation, so sibling tasks spawned by `asyncio.gather` inside one
`evaluate_async` call are correctly isolated from each other. But if the **same**
`NativeDialecticCommittee` object is ever used for two concurrent
`evaluate_async` calls (e.g. two companies running concurrently and sharing one
committee for efficiency — not done by `runtime.py` today, which builds a fresh
committee per `build()`, but not prevented by any type/contract), the second
call's reset wipes the first call's in-flight trace, and both calls' appends
interleave into the same lists. This corrupts `last_trace`/`last_calls` — the
audit trail used for citation-binding verification and call accounting —
silently, with no exception raised.

**Requirement to add:** document/enforce "one committee instance per concurrent
`evaluate_async` invocation" (e.g. assert-on-reentry guard, or make `last_trace`/
`last_calls` returned values rather than instance state).

**Test:** construct one `NativeDialecticCommittee`, call `evaluate_async` twice
concurrently via `asyncio.gather` with two distinct `CommitteeInput` views
(different `company_id`/`fact_ids`), assert each result's `cited_fact_ids` and
the committee's `last_trace`/`last_calls` partition cleanly by company and
neither is empty/truncated. Expect this to fail today, confirming the bug before
any fix.

## 2. Defect — `OfflineSocketGuard` original-state capture is not reentrant-safe

`install()` guards against double-install **on the same instance**
(`if self._original: raise RuntimeError`) but `_original` is per-instance, not a
module-level lock. Installing a second, independent `OfflineSocketGuard` while a
first is still installed succeeds silently and captures the *first guard's
already-patched* `bind`/`connect`/`getaddrinfo` as its own "original." Restoring
the two guards in the same order they were installed is fine; restoring out of
order (or failing to restore one, e.g. a test error skipping `tearDownClass`)
leaves `socket.socket` patched with a stale wrapper after the caller believes
teardown is complete, or re-arms a guard layer that nothing is tracking.

**Limitation vs defect:** the current test suite never nests two instances, so
this isn't hit today — but it is a real latent bug for any future test helper
that layers a module-level guard with a per-test guard, or for a crashed test
that skips teardown and leaves the module patched for the next test file.

**Test:** `g1 = OfflineSocketGuard().install(); g2 = OfflineSocketGuard().install();
g1.restore()` then assert `socket.socket.connect is g2's wrapper` and that
external connections are *still* blocked (not silently reverted to the
unpatched original) — then `g2.restore()` and assert full restoration. Also add
a test that a guard left uninstalled by a failed test does not leak into a
subsequent test file (can be approximated by explicit `restore()` in a `finally`
at the suite level, not solved by the class itself).

## 3. Limitation (not a bug) — loopback check rejects hostnames, not just non-loopback IPs

`_loopback()` calls `ipaddress.ip_address(address[0])` and treats a `ValueError`
(i.e. any non-literal-IP string, including `'localhost'`) as "not loopback" →
denied. This is safe-by-default (fails closed) but means any future test or
driver code that binds/connects using the hostname `'localhost'` instead of
`'127.0.0.1'`/`'::1'` will be incorrectly blocked, not silently allowed. Confirmed
not a security hole; document as a constraint for test authors. No fix required.

## 4. Confirmed correct, worth locking in with an explicit test

- **Per-retry metering**: `score_single_argument`'s internal 5x retry-on-wrong-
  count loop goes through `StructuredModel.ainvoke` each time, so every retry
  consumes a budget slot (already covered by
  `test_original_internal_score_count_retry_is_metered`). No gap found.
- **Cancellation/budget accounting under `asyncio.gather` failure**: when one
  gathered task raises `BudgetStopped` (e.g. deadline/cap hit mid-critique or
  mid-score), `CallBudget.reserve`'s `finally: active-=1` still runs for sibling
  tasks cancelled by `gather`, because cancellation is delivered as an exception
  at the sibling's current await point, inside the `with` block. Reasoned
  correct from code inspection, but **not exercised by any current test** — add
  one that forces a mid-`gather` `BudgetStopped` (e.g. a fixture backend that
  raises on the 2nd of 5 parallel score calls) and asserts `budget.active==0`
  and `budget.used['model']` reflects only completed reservations afterward.
- **Context isolation across sibling tasks within one call**: `ContextVar`-bound
  `NativeBinding` is correctly snapshotted per `asyncio.gather` child task since
  `ensure_future` copies context synchronously before any other coroutine runs.
  No bug found; this is the mechanism that makes finding #1 narrowly about
  instance attributes, not the binding itself.

## 5. Minor observability gap (not correctness)

The final `EvidenceReviewOutput` call in `evaluate_async` is metered in
`last_calls` (via `StructuredModel.ainvoke`) but has no matching `event(stage)`
trace entry — every other stage (`generation`, `critique`, `score_and_select`,
`refinement`, `final_aggregation`) emits a `NATIVE_COMMITTEE_STAGE` trace row,
but the evidence-review call that actually decides `MORE_DILIGENCE` vs. final
verdict does not. Suggest adding an `event('evidence_review')` call for audit
parity; not required for correctness since the call is still counted toward the
budget and still raises `BudgetStopped` on invalid output.

## 6. Python/LangGraph stop equivalence — margin confirmed, add boundary test

Worst-case node executions needed = `4*max_research_passes + 1` (each full
plan→research→evaluate→review cycle until `RESEARCH_PASS_CAP` fires, plus one
`finish` node). Configured `recursion_limit = 4*max_research_passes+4` has a
3-step margin, not a deficit — the earlier concern that it under-provisions
was wrong on recount. Still worth a **regression-locking test**: run both
`ClosedLoopRuntime.run()` and `graph_driver.run_graph()` on a fixture forced to
exhaust every research pass (always-gaps backend) and assert identical
`stop_reason`/`decision`/`argument_revision` and no `GraphRecursionError`, so a
future added stage doesn't silently blow the margin.

## Out of scope / not re-asserted

Not claiming OS-level sandboxing from `OfflineSocketGuard` — the module's own
docstring already states it is not a boundary against arbitrary native code
(e.g. a subprocess doing raw syscalls bypasses Python-level monkeypatching
entirely); this review found no gap beyond what's already disclosed. No live
model/API behavior assessed — backend is deterministic by design this round.
