# Noon outcome-coverage checkpoint (final reconciliation, 2026-11-15, job-5)

Scope: reconcile the four completed/reviewed 29-row outcome-gap batches (job-1..4 of
`runtime-noon-coverage-20261115`) against the controller's own runtime state and the
run's accepted baseline, with no new web research performed in this job itself.

## Baseline (unchanged by this run)

Composite outcome coverage **124/240 = 51.67%**, 116 unresolved. Funding-only coverage
**122/240 = 50.83%**, kept separate per user instruction. Formula: union(financing
observed, reviewed company shutdown, established Jeff-rule presumed dead), deduplicated.
This figure is the run's own starting baseline (`coordination/tasks/OUTCOME-UNTIL-NOON-20261115.json`)
and is **not changed** by this checkpoint — no proposal below has been admitted.

## What actually ran

All four 29-row batches (116 of the 116 assigned unresolved rows) completed and were
independently reviewed; every review returned `approved: true` with bounded, in-place
corrections (wrong transcription year on a Companies House date, an overclaimed
"multi-aggregator" corroboration, an omitted amount-attribution conflict, and minor
tool-count miscounts in prose — see each batch's own review file). No tracked
Y/outcome/frozen/verified label was changed by any batch or by this reconciliation.

Reviewed sources, in commit order: `docs/research_log/2026-11-15_noon_outcome-gap-1_review.md`
through `..._gap-4_review.md`, and the underlying `review/decision.json` files for
batches 1-3. Batches 1-4 and their reviews were already committed (`9bf1708`) before
this job ran; `git status` confirms no tracked file changed in this reconciliation pass.

## Actual reviewed-company count vs. reused vs. untouched

Aggregated from each batch's own self-reported breakdown (not re-derived from raw tool
traces in this pass):

| Batch | Freshly searched/fetched | Reused, no new call | Not touched at all | Assigned |
|---|---:|---:|---:|---:|
| batch_1 | 9 | 20 | 0 | 29 |
| batch_2 | 8 | 21 | 0 | 29 |
| batch_3 | 4 | 25* | 0 | 29 |
| batch_4 | 7 | 5 | 17 | 29 |
| **Total** | **28** | **71** | **17** | **116** |

\* batch_3's own concise.md narrative sums to 30 rows (3 "freshly verified" + 1 opencall
correction + "26 other reused"), one over its 29 assigned rows. Not reconciled
line-by-line here; flagged in `final_manifest.json` for root.

Of 116 assigned unresolved rows this run, **28 (24%) got a genuinely fresh search or
fetch**, **71 (61%) were explicitly reused** from already-recorded prior-pass findings
(each with a cited source), and **17 (15%)** — all in batch_4, the lowest-prior-signal
rows — were not touched at all, left exactly as recorded.

## Proposals pending root admission (not yet covered)

Nine company proposals were produced across the four batches; none are admitted by this
checkpoint. Full detail with source/date/basis/recommended tier is in
`data/metadata/noon_coverage_20261115/final_manifest.json`. Summary:

- **Strong accept candidate**: `stitch-technologies` — UK Companies House legal
  dissolution record, dissolved 2025-03-04 (~13 months pre-cutoff). Highest source
  precedence of anything proposed this run.
- **Aggregator-tier SHUTDOWN holds** (no first-party/legal statement): `patchwork`,
  `RM-airfront`, `radmate-ai`, `aedilic`.
- **Third-party-review SHUTDOWN hold**: `oddsview` (betsmart.co review + repeated
  HTTP 402s on the live domain).
- **Tentative, incomplete**: `thorntale` — YC status is Inactive and a shutdown blog
  post is referenced in search snippets, but the post itself could not be fetched
  (network errors, twice); no SHUTDOWN/JEFF_RULE decision is possible without a body
  read.
- **FUNDING holds, re-confirmed not newly discovered**: `sonia` ($3.35M, 2024-06-26)
  and `tracecat` ($1.5M, 2024-12-06), both aggregator-mirror-only, both already logged
  in the prior night pass; still need an original issuer/investor source.

If root admitted every SHUTDOWN/JEFF_RULE proposal except the incomplete `thorntale`
lead (i.e. `stitch-technologies`, `patchwork`, `RM-airfront`, `radmate-ai`, `aedilic`,
`oddsview`), composite coverage would move to a hypothetical 130/240 = 54.17%. This is
explicitly **not** performed here — four of those six are aggregator-tier-only and
recommended HOLD pending root's own tier-acceptance decision, not accept.

## Corrections made, not coverage changes

Several batches also used fresh evidence to **reject or downgrade** carried-forward
claims rather than add coverage: `RM-skygaze` and `lumona`'s aggregator "closed" dates
were rejected against contrary FRESH-site evidence already on file; `opencall` was
downgraded from a near-accept FUNDING proposal to a HOLD over an unresolved
Feb-2024-vs-Oct-2024 amount-attribution conflict; `junction-bioscience`'s unsourced
"out of business" note was contradicted by a fresh "Alive" status fetch; `preloop` has
an unresolved YC-Active-vs-aggregator-defunct contradiction. Acquisitions (`consul`,
`browser-buddy`, `resonance`, `speck`) were correctly held separate from
SHUTDOWN/FUNDING coverage per `docs/outcome_coverage_policy_20261115.md`. None of these
changed any existing label.

## Validation

`python -m unittest discover -s src/outcome_tracking -p "test_*.py" -v` — 29 passed, in
this reconciliation pass. No code was modified. `git status` confirms no tracked/frozen
file changed by this job; batches 1-4 and their review logs were already committed
(`9bf1708`) before this job started. No paid API calls, no git operations performed by
this job.

## Pending gaps / Next Exact Task

Root must adjudicate the 9 pending proposals above (tier-accept `stitch-technologies`
first; decide aggregator-tier policy for the other four SHUTDOWN holds; obtain an
original source for `sonia`/`tracecat` before any FUNDING admission; get a working
fetch of the thorntale shutdown post before any SHUTDOWN/JEFF_RULE decision there) and
resolve `opencall`'s attribution conflict and `preloop`'s status contradiction. The 17
untouched batch_4 rows and batch_3's one-row count mismatch remain for a future pass.
No coverage label changes until root admission; composite stays **124/240 (51.67%)**.
