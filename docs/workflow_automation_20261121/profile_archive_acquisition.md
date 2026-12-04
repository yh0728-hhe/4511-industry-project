# Acquire a reusable historical company profile

This source-only command replaces ad hoc acquisition scripts. It uses the existing isolated archive client and strict profile verifier, writes a self-contained sealed bundle, and independently replays it before exporting workflow options. It makes zero model/auth calls. Original identity, fixed2024-04-04cutoff,<=2sourcegetintents,<=45sdeadline(default30),10sperrequest,512KiBbody,no retries/aliases/current-page fallback. Unknown or restricted is not company/source absence.

From the repository root with PYTHONPATH=src:

```powershell
python -X utf8 -m closed_loop.profile_archive_acquisition --config '<absolute identity config path>' --output-dir '<new private output directory>' --approve-source-http
```

The explicit flag acknowledges source HTTP use; it does not permit model calls or transfer an old paid API approval. Existing output directories are rejected. All arguments are validated before output/client construction. No model credential or subscription is needed for this command.

Identity config (replace the example using original project declarations):

```json
{"company":{"company_id":"example-co","name":"Example Co","domain":"example.com"},"original_url":"https://www.ycombinator.com/companies/example-co","max_seconds":30}
```

Only PROFILE_CONTEXT_ADMITTED_AND_REPRODUCED exports workflow_options.json. Merge its verify_publishers/enable_yc_profiles/sealed_profile_bundle fields into an otherwise valid, same-company bounded workflow config; preserve the existing model/time/resource limits. The new options file is published after source verification, local replay, receipt and pending configuration writes complete. File contents include private local paths and must be reviewed before sharing.

Outputs: acquisition_protocol.json, acquisition_result.json, source_diagnostics.json, private responses/ binary+header+attempt files, and lazy archive_wire/ childstdin/stdout/stderr on actual process dispatch. Successful output additionally has responses/manifest.json, profile_receipt.json, workflow_options.json. Failed self-reproduction leaves only a pending manifest, never ready configuration. Do not publish raw headers, source bodies or process wires to the team repository. Source/candidate/hash consistency does not independently authenticate network history, legal ownership or claim truth.

Claude supplied the response-recorder class and then refined its own get method after Codex review identified incomplete exception journaling and mutable-header risks. Codex integrated and hardened exact dict type, stopped-vs-unknown classification, and pending-output publication.27new regressions cover these invariants and command integration. Existing real Amber archive bytes passed the new command and self-reproduced the same fact/contexthash with0newHTTP/models/auth. New actual live acquisition remains a separate check, not claimed by this saved-byte test. See profile_acquisition_* receipts.
