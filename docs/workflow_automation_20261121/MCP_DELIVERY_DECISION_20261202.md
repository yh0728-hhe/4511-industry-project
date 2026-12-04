# MCP delivery decision — 2026-12-02

User direction: MCP is the primary delivery entrypoint. Retain the browser for demonstration and debugging. Jeff's AI host is currently unknown; do not assume a particular desktop or web client.

## Shared engine and provider contract

The MCP adapter must reuse the research job service and its historical identity, evidence, budget and cancellation controls. The existing JSON-lines console explicitly is not MCP. Tool discovery alone is not completion of the research workflow.

The current engine invokes local Claude CLI. Wrapping it in MCP does not make the host pay for internal model calls or remove installation/authentication requirements. A host-guided inference implementation would be a different execution path and must be implemented and evaluated explicitly; optional client features must not be assumed.

## Required delivery evidence

- Pin an official SDK dependency and verify actual supported protocol/client versions.
- Exercise tool discovery and submit, status, report and cancellation through a real MCP client/transport.
- Verify disconnect cleanup, bounded execution, explicit research approval and no automatic model run at startup.
- Keep credentials and raw private transcripts out of tool results and installation packages.
- Provide target-client installation instructions once Jeff's host is known, including provider ownership and cost conditions.
- Independently evaluate analysis quality; do not transfer scores between untested model/provider paths.
- Preserve the existing browser candidate and its bounded development evidence without treating it as MCP acceptance.

Current status: integration pending; target host unknown; no accepted MCP product, no new model experiments, no analysis-quality pass. This decision does not authorize increased evaluation budgets, external report transfers or new paid services.


## December3 user clarification

Deliver the complete internally accepted product before sponsor use. Select and verify a reference client ourselves; do not wait for Jeff to choose one or replace internal testing with his trial. LocalstdioMCP remains the primary route, with Claude Code as the reference-client candidate and standard process JSON for other compatible tools. Internal clean-package Windows/Linux controlled-task evidence is separate from live research and semantic acceptance. Final documentation is prepared before delivery; sponsor feedback and adaptation follow delivery. See COMPLETE_DELIVERY_CONTRACT_20261203.md. Historical statements above remain the December2 record, not the current completion status.
