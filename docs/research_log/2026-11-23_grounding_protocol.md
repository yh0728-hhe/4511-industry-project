# Evidence-scope protocol mitigation

The Claude coding task CLAUDE-GROUNDING-PATCH-20261123 hit its 240-second bound without producing files. The process was terminated and not retried. Codex completed the compact patch; do not attribute this implementation to Claude.

Shared historical instructions now explicitly reject maturity/traction/team-execution inferences from SDK publication or README brevity, treat outbound links as unverified targets, prevent business-category or competitor presuppositions from model memory, require hypotheses to remain hypotheses, and distinguish valid citation IDs from semantic support. Debate role requests cannot manufacture evidence. Review instructions preserve unresolved essential gaps.

ClaudeCliBackend now supplies an explicit static evidence-bound research --system-prompt instead of inheriting the coding-assistant role. Dynamic context, prompts and evidence still travel only on stdin. Tools remain disabled, safe-mode remains enabled, and no auth/budget/retry behavior changed. Static role content is included in prompt_fingerprint; protocol VERSION is agent-roles-v0.4-evidence-scope. Earlier experiment fingerprints and results remain unchanged, and no sealed experiment is replayed.

Four new offline tests verify propagation through actual lead/critique/review/thesis routes, static-vs-dynamic CLI separation, unchanged disabled-tools behavior, and prompt/cache fingerprint invalidation. Full readiness passed 548 tests (545 pass, 3 skip). These tests validate wiring, not semantic entailment or improved model quality. The revised static system prompt has not been exercised in a new real-company model call. No Y changes or training. Prior real-run unsupported inferences remain documented.

Next: small frozen claim-level review protocol and better bounded coding-worker observability before additional calls. The main workflow goal remains active and incomplete; no background daemon or worker is running at this checkpoint.
