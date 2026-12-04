# Local HTTP job adapter (development scope)

The selected user-facing direction is a browser link; optional MCP/Skill packaging is secondary. The user's preference is recorded, not claimed as Jeff's direct confirmation. This module is the transport layer toward that delivery, not a finished website or a remotely hosted service.

## Actual interface

`closed_loop.job_http.ResearchHTTPServer(JobCommands(service), port=0)` injects the existing `ResearchJobService`. It binds only127.0.0.1. `port=0` asks the OS for a free local port. `server.origin` and `server.session_token` are owner-side values for an eventual same-origin page/controller; they are not remotely provisioned authentication. No import starts a listener, job, model or HTTP research. The same-origin browser page is now served at `/`; an explicit operator startup CLI is available as `python -m closed_loop.job_web`; independent installation/provider checks and remote hosting remain incomplete.

- `GET /`: company selection, explicit start, task status/cancel and report UI. Script/CSS are fixed same-origin resources under `/assets/`; no CDN or arbitrary file serving.
- `GET /health`: transport liveness only, explicitly no quality-pass claim.
- `POST /api/jobs`: exactly the five existing JobCommands operations: list_companies,start_research,job_status,job_report,cancel_research. Replies contain ok/result or generic errors. Report access returns the existing exported report, not arbitrary local files.
- Requests need exact loopback Host, exact same-origin Origin, an in-memory X-Research-Token, application/json and one bounded Content-Length (maximum16384bytes). No CORS authorization is emitted. A future browser page must be served from this same origin rather than disabling origin checks.
- Client requests cannot change presets, quota, model, historical cutoff, mandate or filesystem roots. Those remain owner-supplied through the existing service. Presets still require the original identity and source gates.
- Duplicate JSON keys, nonfinite JSON, incorrect operation fields, foreign origins/hosts and wrong tokens are rejected before any command dispatch. Body reads have3second socket timeout. Errors do not expose underlying exception details, source files or credentials; access logs omit request bodies/tokens/reports. This is not a hardened public multi-user gateway or a hostile-local-process sandbox.

## Ownership and shutdown

The owner starts serve_forever in a controlled thread/process and retains its handle. To stop, call server.shutdown from another thread while serving, then server.server_close, join the listener thread, and separately call service.drain with the existing bounded timeout. Listener closure is not proof that research workers or subprocesses ended; inspect the actual service drain result. Closing a browser is not a cancellation request. Cancel through the explicit job command; do not silently resume or retry on reconnect.

No persistent server, background schedule, new cloud account or paid API was created by this change. Tests open temporary local ports and close/join them. Development export does not prove clean-machine installation, live-account operation, remote availability, model quality or Jeff readiness.

## Verification

`python -m unittest discover -s tests -p test_job_http.py -v` runs seven tests. Six cover all command paths, rejection before dispatch, bounded invalid input, readonly health, path/method isolation and hidden runtime-configuration denial. The seventh sends real loopback HTTP commands into the real ResearchJobService and discovery runtime with synthetic model/source I/O injected, waits for the actual worker handle, verifies the resulting report and drains all threads. This is an integration test, not a paid/live-company experiment. Existing research campaign counts do not reset or change.

The first test run caught Windows connection reset on a small OPTIONS request body rejected without draining; bounded early-body handling was corrected before the successful run. No research retry occurred.

## Delivery work remaining

Independent candidate installation and live-provider verification, owner account/access decision, remote transport authentication/TLS/hosting if Jeff needs a remote URL, real capped endpoint execution after approval and source preparation, cancellation/timeout verification with a live provider, quality acceptance and Jeff feedback. Do not expose this local server by changing its bind address or bypassing nonce/origin checks.


## Browser verification checkpoint

The local page connects to these job commands. Loading only lists companies; it does not start research. A session-scoped browser record restores status checks for the same live job after reload, not a new research dispatch. Starting a task persists a pending marker before sending it. If the start receipt is lost, starting again stays blocked even after reload; the owner must check the session. Unavailable browser session storage blocks submission. Closing the browser does not cancel an existing task. This is not server-job resume after restart.

A cancelled request remains Stopping until the backend reports a terminal state. Network failure offers Check status for the same ID; it does not resubmit. Delayed responses from an older job cannot overwrite a newer job. Report text is inserted as text, unsafe link schemes are not rendered as links, and the report is downloadable as JSON. The page still labels analysis quality as unaccepted.

Eleven real-browser interaction checks passed using the already installed headless Edge136.0.3240.76 with a synthetic service and loopback-only allowed browser requests. Desktop and390px mobile screenshots were inspected. A mobile long-string overflow was found and fixed; subsequent screenshots fit without horizontal overflow. No live company/model research was performed in browser QA. The earlier HTTP integration test independently connects the adapter to the real engine with injected I/O. Full offline suite1418run,0failures,0errors,2skipped. Current engineering evidence is not a calibrated company-quality result.

Screenshots contain deliberately synthetic report text (including a harmless displayed script-string safety test), not actual research findings:

![Desktop synthetic browser QA](assets/browser_desktop_20261202.png)

![Mobile synthetic browser QA](assets/browser_mobile_20261202.png)


## Explicit operator entrypoint

The local startup module requires --identity-csv, a NEW --session-root, one or more permitted --company-ref values, and --approve-cli. A missing allowlist or approval is rejected before constructing the service. --list-companies needs neither CLI lookup nor service construction. The actual printed URL is loopback only; no token is printed. Startup itself does not call submit or begin research.

Ctrl+C exits the serving loop, closes accepted sockets and drains actual service workers. Accepted body reads now use unbuffered bounded reads with a three-second absolute body deadline and a shutdown signal; the Windows partial-body regression closes without waiting for the sender. Header parsing still uses standard-library HTTP behavior with an idle socket timeout; this is not a public hostile-client server. Cleanup that cannot be confirmed returns exit2and an explicit state, not a false success. A failed startup leaves its retained session directory; use another new root rather than deleting/reopening retained data automatically.

See local_browser_operator.md for the candidate operating procedure. Real research and the pending formal retest require their actual separate task/account/budget approval; a startup flag or new session is not an evaluation-ledger reset.
