# MCP adapter progress — 2026-12-02

Implemented `src/closed_loop/job_mcp.py` using official Python MCP SDK 2.3.0, verified against installed package signatures. Optional dependency is pinned in `requirements-mcp.txt`; installed only in the E-drive project virtual environment, not global Python.

Five tools reuse JobCommands and the existing service: list, start, status, report, cancel. Start additionally requires explicit CLI-usage confirmation. No research starts during server construction or discovery. The stdio serving wrapper always attempts service drain on exit; cleanup failure is nonzero.

Validation: two targeted tests passed in the isolated SDK environment. One uses the real SDK Client against the server through in-memory transport, discovers five tools, checks no startup dispatch, denied unconfirmed start, confirmed synthetic start and subsequent query/report/cancel calls. The other verifies transport failure triggers drain. Synthetic service only: zero research model calls and zero company-source HTTP.

Not yet verified: actual stdio subprocess integration, EOF cleanup of a running worker, real shared-service execution over MCP, operator CLI/package, client-specific installation, Jeff host, provider/account usability or analysis quality. A callable stdio wrapper is not evidence those paths have passed. Current full-suite evidence remains the previous 1435-test run; this change has only the two targeted tests above.

No changed Y labels, evaluation limits, research dispatch or private-report transfer. SDK network installation is development dependency activity, not company-source retrieval.

## Subsequent stdio and operator validation

Added an operator module entrypoint: explicit CLI approval, fresh session root and company allowlist required before service construction. Diagnostics go to stderr; `--list-companies` is an explicitly separate JSON utility and does not start a protocol server or research. The optional SDK is checked before creating a service.

Real official SDK Client now also launches an independent synthetic stdio subprocess. Five-tool discovery and confirmed synthetic start pass; closing the client reaches EOF, service drain runs once, the child writes its receipt and exits zero. Transport-failure drain and stdout-isolation tests also pass. This is a synthetic-service cleanup result, not proof of cancelling a live research worker or provider process.

Outstanding: real-service/engine transport integration with injected I/O, in-flight worker disconnection, locked transitive dependencies, accepted installation package, target-host compatibility, live account usability and quality acceptance. No new research/model execution.

Latest validation: five targeted tests passed in the SDK environment. Base Python full suite: 1440 run, zero failures/errors, five skips (three optional SDK tests separately passed above, plus two pre-existing skips), 25.023 seconds. No remote CI result claimed.

## Real service disconnect validation

Six MCP targeted tests now pass in the isolated SDK environment. The new stdio subprocess uses the real ResearchJobService and its real cancellable transport executor. Authentication and the engine body are patched; the transport runs a harmless Python child which writes a ready marker and sleeps. The client closes only after that marker exists. EOF then drains the real service: receipt reports all worker threads dead, the single task CANCELLED and server exit code zero. This verifies that specific in-flight cancellation path; it does not exercise the Claude executable or prove arbitrary provider process cleanup.

No product code changed in this increment, only regression coverage and evidence. Previous base full-suite result remains scoped to its source version; no repeated full-suite run is claimed. Four optional SDK tests now exist and are exercised in the SDK environment. No model/source requests.

## Complete engine integration and install contract

Seven targeted SDK tests pass. The added test uses the real research engine and report exporter through SDK tool calls, with NativeFixtureBackend, fake discovery/source transport and authentication stubs. OfflineSocketGuard is active. The retrieved report identifies Synthetic Company, contains one admitted context and retains admissible_as_new_evidence=false. The saved HTML exists and service drain succeeds. This is complete offline engineering integration, not factual quality evidence or a live provider trial.

Added a development installation guide and exact observed Windows/Python3.13 dependency versions. Host-specific client wrapper, independent clean installation and cross-platform lock remain unverified. The guide explicitly documents one-session ownership, no old-session recovery and the consequence of client automatic restarts. No product runtime changed in this increment.

## Repeatable transport CI

Added a separate optional-SDK CI matrix for Ubuntu and Windows/Python3.13. It installs requirements-mcp.txt, asserts SDK 2.3.0 imports and then runs the seven targeted MCP tests. This avoids treating optional-dependency skips in the base suite as protocol evidence. No API/model credentials are supplied. Dependency installation uses the package index; research network and model calls are not part of the job. Configuration only: remote CI results have not been observed, so no CI pass or cross-platform pass is claimed.

Budget review: the existing saved checkpoint still records 24 CLI / 7 source HTTP charged, against frozen 48/8 caps. The proposed 72/20 phase remains unapproved and inactive. MCP development does not authorize that phase or private saved-report transfer.

## Protocol-output isolation and strict confirmation

Inspected SDK 2.3.0 stdio implementation: it diverts ordinary fd1 writes to stderr while keeping the protocol stream private. Injected a worker print into the independent stdio/real-service cancellation test; the client still communicates successfully and the child exits zero. No custom stdout redirection added.

Changed the start tool confirmation to Pydantic StrictBool, imported only when the optional MCP factory is used. Real SDK client tests reject string true, string yes and integer1 before service submission. Only actual boolean true permits synthetic submission. Unknown real-service job IDs return the sanitized UNKNOWN_OR_INVALID_REFERENCE result. All seven targeted SDK tests pass (3.716 seconds); no full-suite rerun or live quality claim for this increment.

## MCP candidate package

Builder now accepts explicit --entrypoint mcp while preserving browser default selection. Six packaging tests pass, including identity-field projection, whitelist, byte determinism and entrypoint payload selection.

Built from clean commit599d5f17f1ca7dbe5276f8c4d1819b1a761d42ab. Archive SHA25698171bcdff0ffdb71d5dc15bfbd8c3d20e0511c542f1f787c86ab222158aaf96,279301 bytes.111 payload files are manifested; the manifest itself is additional. Rebuilt archive actually matches byte-for-byte. The E-drive deliverable contains private runtime code and historical identity projection; no private reports, Y, credentials or dependency wheels. It is not an accepted release.

Independent extraction on the same machine verifies every member hash and exact member set. python-S with extracted src and a minimal Windows environment lists240 identities/239selectable/1held without installed SDK access; unapproved startup exits1 with stderr-only diagnostics. This does not prove dependency installation, SDK transport from the extracted package, second-machine readiness or quality acceptance. Existing SDK transport tests were run against the worktree, not falsely attributed to this extraction.

## Fresh virtual environment installation and packaged transport

Installed the extracted Windows/Python3.13 dependency lock successfully into a newly created E-drive virtual environment. Ran the official MCP client from that environment against a wrapper calling the extracted package's actual main entrypoint. Verified module origin resolves inside the extraction, five tools discovered, only the one operator-allowlisted company is listed, unconfirmed research start refused, no job status files created, EOF cleanup and exit zero.

The configured executable was Python as an explicit placeholder, never invoked: no confirmed start and no provider authentication call. This test therefore does not validate Claude login, real company inference, a second machine or Jeff's actual host. It proves the same-machine fresh-venv dependency/install/stdio path. Archive bytes and source commit remain unchanged.
