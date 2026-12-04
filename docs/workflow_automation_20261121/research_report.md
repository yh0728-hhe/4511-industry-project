# Shared readable research report

The research-report-v1 DTO is the common output for CLI, future MCP/Skill and browser adapters; it does not duplicate research logic. It is a read-only analysis artifact, explicitly not admissible as new evidence. Report generation uses no LLM, source HTTP, account authentication or output relabelling.

```powershell
$env:PYTHONPATH='src'
python -X utf8 -m closed_loop.report_saved_run --run-dir '<completed run directory>' --output-dir '<new directory outside original run>'
```

Optional `--execution-receipt '<explicit operator receipt file>'` supplies elapsed/physical HTTP measurements only after decision, stop reason, fact IDs and observed backend/search counts match the saved result. This is metadata consistency, not independent execution attestation. Current runners record their own elapsed seconds; old runs without measurements remain Unknown. Retrieval intents can include cached reads and must not be called new physical HTTP or billed inference. Monetary invoice and hidden provider usage remain unknown.

Outputs: report.json, report.md, report.html and report_provenance.json. Existing output and original run directories cannot be overwritten. Files are bounded, duplicate/nonfinite JSON and symlinks rejected, plan fingerprint checked, acceptance/run binding checked, only admitted source metadata shown. New runtime finish output includes a metadata-only source_index (no context text, headers or internal company IDs). Legacy profile/WARC and supported archive receipts can be bound by fact/content hashes; missing information is explicit PARTIAL_SOURCE_METADATA, not guessed from prompts. No backend-wire reading or raw source/prompt/header exposure is performed.

Reports distinguish final recorded status, provisional model-generated arguments, source availability and unresolved questions. Only source HTTP(S) fields become links. Unsafe/local paths become unavailable; HTML and Markdown payload text is escaped. Dates describe evidence availability, not financing events. Draft arguments with unmatched source citations are omitted with a limitation note; automated checking does not establish independent business truth or model accuracy. More diligence remains unknown, not a negative financing label.

Claude completed a public-interface-only renderer draft, but its10590character output exceeded the automatic receiver bound. That original HELD result is retained. Codex separately reviewed the completed code offline, revised date/numeric/status/link/display behavior and tested it; no failed/partial model run was recovered as success. Claude received no private source or company material for this task.

[Example Markdown](report_examples/amber_ai_brief.md) and [example HTML](report_examples/amber_ai_brief.html) use the already completed historical Amber run:1admitted profile,2provisional considerations,12unresolved questions,21outerCLI/231.973s/3freshsourceHTTP. Export itself used0models/network. Desktop screenshot was inspected in an isolated installed browser; bottom content extends past the viewport. This is an output report, not a deployed application, completed sponsor handoff or new independent quality reference.
