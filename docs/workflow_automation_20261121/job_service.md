# Shared research job service (local, not remotely deployed)

`ResearchJobService` now connects job submission, status, cancellation and report retrieval to the existing discovery engine. Operator-owned company presets contain the existing strict configuration; tool callers select a known reference, never supply executable names, source paths, budgets or raw configuration. Presets must be built from historical identity records, without outcome labels.

Construction and company listing make no model/network/auth calls. Submission starts one owned non-daemon worker thread. Authentication is checked before research. The unchanged engine enforces its historical cutoff, evidence gates and model/search/deadline caps. Source acquisition is not automatically added as a separate budget stage. Operator-pinned sealed inputs are supported through existing validated configuration.

The same cancellation event reaches backend CLI, managed search and archive/registry/Common Crawl subprocess executors. Cancellation between calls prevents the next dispatch; a running child is terminated and reaped. Windows uses taskkill on the owned PID tree; POSIX uses the owned process group. This is not a sandbox for deliberately escaping children. The bounded authentication preflight is not cancellable mid-call (up to 20 seconds). Shutdown/close requests cancellation; callers must inspect/join actual thread handles rather than infer completion from files.

Cleanup failure closes the service and records INTERRUPTED instead of falsely reporting cancellation. A new task is not allowed in that session. Never auto-resume a prior session or restart a failed run after quota recovery.

A successful job requires both DISCOVERY_RUNTIME_EXECUTED and a verified exported report. MORE_DILIGENCE can be a successful execution; it is not a negative outcome or an investment recommendation. Report consumers receive the sanitized shared report DTO, not raw prompts, response bodies, internal paths or credentials. Failed/interrupted jobs do not expose partial reports as completed results.

Validation includes actual harmless Python-child cancellation and deadline tests, and submission through the real research engine and real report exporter with synthetic model/source I/O and sockets blocked. No new real-company model run or remote web/MCP deployment is claimed. The existing standalone command remains unchanged unless the internal recorder injection option is explicitly used.

Historical preset loading and a local JSON-lines startup command are now available: see job_console.md. Remaining: progress/error presentation, clean-install verification, thin MCP/Skill or browser entrypoint and a bounded live run through this service.
