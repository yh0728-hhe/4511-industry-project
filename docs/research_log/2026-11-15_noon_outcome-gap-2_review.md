# Review: noon outcome-gap-2 (job-2, batch_2) — 2026-11-15

Reviewed independently against `runtime-noon-coverage-20261115/job-2/submitted_prompt.txt`,
`assigned_companies.json`, and the full tool-call trace in `stdout.jsonl`/`usage.json`.

## Scope checked
- Row coverage: all 29 assigned company_ids in `assigned_companies.json` have a matching row in
  `data/metadata/noon_coverage_20261115/batch_2/proposed_evidence_ledger.json` (set-equality verified).
- Tool-call accounting: trace shows exactly 6 WebSearch + 2 WebFetch calls (matches the concise.md
  claim of "6 WebSearch + 2 WebFetch... 8 total"), well under the 30/20 budget. No paid API or
  authenticated-request tool calls present in the trace.
- No existing Y/outcome-label files were modified — `git status` shows only new, untracked files
  under `batch_2/`; `assigned_companies.json` and all prior ledgers are untouched.
- Reused rows (21 of 29) were spot-checked against `y_july_sweep_20261114/systematic_company_ledger.csv`
  and match the cited `NO_NEW_ADMITTED_EVENT_UNKNOWN_RETAINED` entries (browser-buddy, cocrafter,
  centauri-ai verified directly).
- Fresh rows (8 of 29: aedilic, consul, RM-tile, adapted, bilanc, ecliptor) were checked against the
  actual WebSearch/WebFetch tool outputs in the trace, not just the agent's narrative summary.

## Defect found and fixed
**aedilic (SHUTDOWN proposal) — overclaimed source corroboration.** The original ledger entry and
concise.md claimed "three independent aggregators (PitchBook, Dealroom, Tracxn) ... agreeing on the
same status" / "multi-aggregator agreement." The actual WebSearch tool result (trace index 75) only
returned link *titles* for Dealroom and Tracxn (e.g., "Aedilic company information, funding &
investors") with no visible status text, plus one generic synthesized paragraph that does not
attribute the "Out of Business 2025-11-05" claim to any specific source. The only concretely
attributable evidence is: (a) PitchBook's "Out of Business 2025-11-05" date, which was *already on
file* from the prior pass (`y_july_sweep_20261114/systematic_company_ledger.csv`), and (b) this
pass's direct WebFetch of `ycombinator.com/companies/aedilic`, which genuinely and freshly confirms
status "Inactive" (trace index 85). Treating generic aggregator link titles as independent
confirmations is exactly the kind of "full-source completion from snippets" the review brief says to
reject.

**Fix applied:** Rewrote the aedilic entry in `proposed_evidence_ledger.json` and the corresponding
passage in `concise.md` to state the evidence accurately — single-aggregator PitchBook date (reused,
not re-verified) + a freshly and directly confirmed YC "Inactive" status — and to explicitly flag that
Dealroom/Tracxn were not independently confirmed this pass. The proposal remains HOLD/pending root
admission as SHUTDOWN; its substance (two real signals, no primary founder/news statement) is
unchanged, only the overstated evidentiary strength was corrected. This is a documentation-only fix;
no new tool calls were needed and none were made.

## Other checks (no defects found)
- **consul/Swift**: "Acquired" status is directly confirmed via WebFetch of the YC page (trace index
  84), a genuine primary/issuer-adjacent source — correctly not promoted to SHUTDOWN/FUNDING coverage,
  per policy that acquisition alone doesn't qualify. Funding correctly left UNKNOWN, not flipped to NO.
- **RM-tile, adapted (Corefin), bilanc, ecliptor**: fresh WebSearch results in the trace match the
  ledger's negative/no-signal summaries; no fabricated findings, no funding-UNKNOWN-to-NO conversions,
  no invented dates/amounts.
- **ecliptor**: 289-day staleness correctly NOT treated as an established Jeff-rule case (interval and
  channel-check requirements not met) — complies with the one/two-year interval policy.
- **centauri-ai**: internal data inconsistency (freshness_class=FRESH vs. days_stale_at_cutoff=123) is
  honestly flagged for root rather than silently resolved either way.
- No simulated results were called real experiments; the concise.md "Limit failures" section
  correctly describes the pre-existing local `FETCH_FAILED` (WinError 10061) as a non-evidentiary local
  artifact rather than shutdown proof.
- Timing/precision discipline (`docs/source_specific_timing_policy.md`) was not implicated by new
  funding claims in this batch (no new funding events were proposed); existing reused funding dates
  (browser-buddy 2026-03-27, cocrafter 2025-02) were reused verbatim, not re-derived or shifted.

## Tests run
1. `python -c "json.load(...)"` — validated `proposed_evidence_ledger.json` is well-formed JSON,
   `row_count == len(rows) == 29`, and all `company_id`s are unique. **Pass** (post-fix).
2. Cross-check: set of `company_id`s in the ledger equals the set of `company_id`s in
   `assigned_companies.json`. **Pass.**
3. Manual trace audit: counted WebSearch/WebFetch tool_use entries in `stdout.jsonl` and compared to
   concise.md's stated call count. **Pass (6+2=8, matches claim).**
4. Manual cross-check of aedilic, consul, RM-tile, adapted, bilanc, ecliptor claims against their
   actual tool_result payloads in the trace. **Found and fixed 1 defect (aedilic overclaim); all
   others pass.**

## Decision
Approved, with the aedilic overclaim defect fixed in-place (documentation correction only, no label
changes, no new tool calls). No Y/outcome labels were changed; all proposals remain HOLD pending root
admission, as required.
