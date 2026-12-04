# Sealed historical profile initialization

`sealed_profile_bundle` is an optional guarded-command config object containing exactly `manifest_path`, `trusted_manifest_sha256`, and `original_url`. It requires explicit `verify_publishers:true` and `enable_yc_profiles:true`. Default is None. A run can initialize from either a WARC bundle or a profile bundle; it never silently overrides one with the other. Existing WARC defaults are unchanged.

Claude implemented the standalone pure config validator from public-interface requirements,1actualstructuredCLI/11.510s/no private source or company data. Codex found and fixed whitespace-only paths and Python dollar-anchor trailing-newline acceptance before adoption. Invalid config is rejected before auth. Loading then verifies a bounded64KiB trusted manifest with exactly2retained responses, checks body hashes via the existing strict replay client, and reuses the full exact-URL/CDX/Memento/cutoff/profile/gateway chain. A caller-pinned hash binds bytes; it does not independently authenticate past network transport, company ownership or claim truth.

The2local replay gets use a separate zero-model bounded verifier with the original deadline; they are disk reads, not a reset or expansion of live HTTP/model budget. The normal runtime keeps its own existing external-call caps. Receipts and result explicitly separate bootstrap_local_replay_gets from direct_source_http_attempts. No live HTTP, model construction or source-link forwarding occurs inside the loader. Invalid content fails before backend construction/output creation; valid immutable candidate/record enter normal initial_candidates and the first lead. Prompt identity, plan fingerprints, code inventories, receipt hashes and initial fact IDs bind the opt-in input.

18new regressions cover validator boundaries, changed data, identity/date, network-fallback prohibition, before-model validation, first-lead facts, command flags and WARC compatibility. A real archived Amber profile was replayed through actual command main with explicitly injected auth/model/discovery/HTTP doubles:12fixture generations,0actualmodels/HTTP/search, preserved source fact/hash, MORE_DILIGENCE. This proves command composition only, not a real Claude full workflow or empirical accuracy. Separate actual Amber source→lead→WebSearch→archive-hold components remain separately recorded.

Example shape (operator supplies an independently reviewed digest):

```json
{"verify_publishers":true,"enable_yc_profiles":true,"sealed_profile_bundle":{"manifest_path":"trusted-local/manifest.json","trusted_manifest_sha256":"<64 lowercase hex>","original_url":"https://www.ycombinator.com/companies/original-slug"}}
```

No Y, training, API dollar budget, scheduler, default committee, or source-claim acceptance rule was changed.
