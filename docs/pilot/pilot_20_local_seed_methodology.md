# 20-company local historical seed packets — methodology (short)

**This is a local spreadsheet observation pass, not Historical X evidence
collection.** No network request was made. Every packet stays `PENDING`.

## What was built

For each of the 20 companies already selected and reviewed in
`pilot_20_v2` (`data/metadata/pilot_20/pilot_20_selection.json`), one
`historical_x_evidence_packet_v2` packet records the literal cells for
that company's row in the locked `data/processed/w24_spreadsheet_2024-03-25.csv`:
`Company Name`, `Company Website`, `YC Link`, `Short Description`, `Tags`,
`Location`, `Date Launched`, `Founder Link 1/2/3`. Nothing else is read.

Output: `data/metadata/pilot_20/pilot_20_local_seed_packets.json` — a
**separate** file. The prior empty-evidence manifest
(`pilot_20_manifest.json`) is never written by this builder and stays
unchanged.

## What is explicitly NOT done

- No founder identity is inferred from a `Founder Link` cell; a blank cell
  is not evidence of "no founder."
- No traction, funding, current status, or market size is inferred from
  any cell or its absence.
- `publication_date`, `capture_date`, `availability_date` are always
  `null`. The spreadsheet's `2024-03-25` snapshot label is not proof any
  cell was externally published, captured, or available on or before that
  date — it is just this repository's own file timestamp.
- `packet_status` is always `PENDING`. Nothing here is marked `COLLECTED`.
- No citation is fetched; the one `evidence_item` per packet has
  `source_type = OTHER` and a `source_url` that is a **present-day GitHub
  mirror** of the original spreadsheet file at the controller's input
  commit — explicitly labelled in `content_summary`, `notes`, and
  `provenance.mirror_source_url_label` as NOT a 2024 capture and NOT the
  original YC company page.

## Local provenance recorded per packet

`provenance` carries, in addition to the existing v2 fields
(`source_spreadsheet`, `source_spreadsheet_sha256_lf`,
`generated_from_commit`, `selection_file`): `input_commit` (same git SHA,
explicit name), `source_data_row_ordinal` (the 1-based CSV *data-row*
index as parsed by `csv.DictReader`, not an invented text-line number),
`original_yc_url`, `columns_read`, `mirror_source_url`, and
`mirror_source_url_label`.

Each packet's `local_observation` field is the literal row dict, keyed
exactly by the 10 source column names, so the raw cell values are
preserved separately from the evidence item's prose summary.

## Why no packet is admitted to a model

Every packet's `unknowns` list states explicitly: this is a local
observation only, not independently verified point-in-time evidence; the
dates are unknown/null; founder identity, traction, funding, status and
market size are out of scope; the mirror URL was never available at the
2024-04-04 cutoff. `agent_pipeline_interface.BaseICAgent.decide()` rejects
any non-`COLLECTED` packet with `PendingEvidenceError`, so both
`DialecticBaselineAgent` and `ImprovedMultiAgentIC` refuse every one of
these 20 packets by construction.

## Reproducing

```
python src/historical_x/build_local_seed_packets.py --only-company heypurple   # step 1: one company
python src/historical_x/build_local_seed_packets.py                            # step 2: all 20
python src/historical_x/validate_local_seed_packets.py
python -m unittest discover -s src/historical_x/tests -v
python experiments/pilot_20/run_local_seed_pilot.py   # runs step 1 then step 2, writes a run report
```

## Validator checks (11)

schema, exact original row equality, uniqueness, cohort+selection
membership, source hash + input-commit provenance, all-null evidence
dates, all-PENDING status, rejection at both agent entry points, no
invented local-observation keys, determinism of substantive data for a
fixed commit, and preservation of the prior empty-evidence manifest.
A negative-mutation unit test (`TestNegativeAlteration`) confirms an
altered fact, date, status, or provenance hash is each caught by one of
these checks.

## Explicitly not done

- No Historical X evidence (web page, article, archive capture) was
  fetched for any company.
- No model or agent call was made.
- No investment decision or ranking exists for any company.
- Funding Y v1 and the funding benchmark files were not read or modified.
- The remaining 220 companies were not touched.
