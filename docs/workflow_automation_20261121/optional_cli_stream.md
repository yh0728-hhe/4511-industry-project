# Optional CLI event capture and requested effort

ClaudeCliBackend now accepts explicit library-only stream_output(bool,default
false) and effort(low/medium/high or None,default None). Existing command entries
and legacy JSON defaults remain unchanged. These options do not increase call,
time or dollar ceilings, retry a stopped task, or change source/outcome rules.
Requested effort is recorded, not proof of actual thinking tokens or model
weights. A caller should freeze it in the experiment protocol and request
prompt_version when used, so cache/analysis contexts remain distinguishable.

Stream mode requests stream-json/verbose. Only one valid top-level final result
can produce a schema-decoded value. Assistant/source/tool text and estimated
thinking events are diagnostic, never accepted as the result. A top-level
primary usage rejection is terminal even if a later allowed event appears;
secondary rejected overage with an allowed primary remains nonterminal. Captured
partial quota frames may classify a timeout, but partial content cannot release
an analysis or refund a dispatched call. Raw events stay private in the existing
wire recorder. Capture is saved at completion/timeout, not a live incremental UI.

The new pure decoder bounds bytes, frames, nesting and integer digits, rejects
duplicate keys/nonfinite values and handles only genuinely incomplete trailing
UTF8/JSON fragments in optional diagnostic mode. Complete malformed frames are
held. The normal result decoder uses strict mode. Known public test data is used
for regressions; no new company-quality gold was manufactured.

The equal-allowance pair also checks both backends request matching effort and
output format, retaining mismatches before the second arm can infer. Both
unspecified settings still mean unspecified, not verified equal actual effort.
Equal actual tokens, cost and predictive quality remain unproven. No live paired
comparison is justified by this engineering change.

The attempted Claude generic parser implementation returned no code before its
60second cap. Codex implemented this module and tests; do not attribute it to
Claude or claim an independent Claude approval. The structured constant probe's
saved real stream is separately replayable without a new model call.
