# Meeting demo — 2026-11-11

## Exact command

```powershell
# from repository root
$env:PYTHONPATH="src"
python -m closed_loop.meeting_demo
```

Regenerates, deterministically, from already-committed inputs (no model/network calls):

- `results/candidates/meeting_demo_20261111/results.csv`
- `results/candidates/meeting_demo_20261111/manifest.json`

Verified twice today: both runs produced byte-identical `results.csv`
(`sha256=7a20aefc661abf67840854c4508746b9b9e5f34db6c48092d6451608b942573f`).

## What this actually is

A read-only aggregator over five already-existing JSON artifacts in
`results/candidates/closed_loop_offline/` and `experiments/pilot_20/`. It hashes each source
file, extracts the decision/status fields, and writes one row per run into `results.csv`,
clearly tagging each row `real_*`, `offline_fixture*`, or
`offline_spreadsheet_observation_no_evidence_collected` in the `mode` column. No row mingles a
fixture result with a real-company result.

## What is cached vs. what ran today

- **Cached (historical, not rerun today):** the Abel guarded API pilot
  (`live_one_company_result.json`, run 2026-11-09, 13 real OpenAI API requests,
  ~USD 0.0047 estimated usage) and its budget closeout record; the native-graph/fixture
  comparison; the pilot_20 local-seed observation pass.
- **Run today:** only `python -m closed_loop.meeting_demo` itself (pure local file read/hash/CSV
  write) and `python -m unittest` (see Tests, below). No API, no archive/network fetch.

## 5-minute walkthrough for the meeting

1. Open `docs/demo/meeting_demo_20261111.html` in any browser (no server needed).
2. Section 1 — show the actual module responsibilities (`contracts.py`, `guards.py`,
   `runtime.py`, `native_committee.py`, `archive_transport.py`) are real, not aspirational.
3. Section 2 — walk through the one real Abel run: cutoff date guard, archive Memento timestamp
   before cutoff, 13 real API requests, and the honest result: **MORE_DILIGENCE**, with the
   specific evidence gaps still open. Emphasize this is a smoke test of plumbing, not an
   investment call.
4. Section 3 — show the fixture/native-graph comparison proves the adapted committee module
   produces identical traces to the stdlib driver with zero real calls — i.e. it was verified
   safe before the one real dollar was spent.
5. Section 5/6 — state limitations plainly and name the one concrete next experiment (a second
   budget-capped real smoke test, not yet authorized/run).

## Implemented capabilities verified today (by reading code + committed artifacts, not rerunning)

- Strict typed contracts and semantic cache keying (`contracts.py`).
- Date/identity guard binding and atomic budget reservation (`guards.py`).
- Dynamic lead→research→committee→review→research loop with versioned facts and an
  essential-gap override (`runtime.py`).
- Adapted upstream dialectic committee wired through an injected backend, confirmed
  trace-equivalent to the stdlib fixture driver (`native_graph_comparison.json`,
  `all_outputs_equal: true`, `actual_model_calls: 0`).
- Archive transport with CDX query, Memento-timestamp matching, and body hashing
  (`archive_transport.py`, exercised in the real Abel run).
- Budget sealing: the Abel pilot is `COMPLETED_SEALED_NO_MORE_PAID_CALLS`; the live-run CLI
  (`experiments/closed_loop_offline/live_one_company.py`) only prints a plan and makes no call
  without a fresh `--approve-api-usd` flag.

## What was NOT done today

- No new API call, no new archive/network fetch, no new Crunchbase/OpenAI usage of any kind.
- No rerun of the Abel pilot (it is sealed against reuse by design).
- No change to the Y funding-disclosure dataset or its 102/240 status; this demo is about the
  closed-loop diligence runtime, a separate subsystem.
- No fabricated accuracy/precision statistics — only the one real decision (MORE_DILIGENCE) and
  clearly-labeled synthetic fixture decisions are reported.

## Tests (optional, offline, no new dependency)

```powershell
python -m unittest discover -s tests -p test_closed_loop_runtime.py -v
```

Exercises the same runtime/guard logic as the real pilot, with fixture data, so leakage/real-vs-
fixture separation stays checked without re-spending budget.

## Limitations

See HTML section 5 for the full list. Headline items: one real company and one smoke test is not
an accuracy claim; archive identity proof is caller-supplied, not independently verified; broad
news/peer-discovery research routing is not yet built; parallel specialist execution is not
implemented.
