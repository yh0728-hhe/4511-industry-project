# Local browser candidate: operator guide

This is a development candidate for the local workflow, not an accepted release or a remotely hosted Jeff link. Analysis quality remains unaccepted. No trained weights or independently verified company-accuracy claim is included. This package contains runtime source code, upstream licenses and a three-column projection of the original identity list; it contains no saved reports, raw captures, credentials, Y labels or developer scratch. Do not publish the private code archive without authorization.

## Requirements and safe first check

Python3.11+ and, only for research, an existing authenticated Claude Code CLI. No pip install or new API key is needed for the listing check. Extract the archive into a NEW directory. From that directory in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
$env:PYTHONUTF8 = '1'
python -S -m closed_loop.job_web --identity-csv data/identities.csv --list-companies
```

This lists identities without a service, Claude authentication, model dispatch or source HTTP. The projection retains240original rows;239are selectable and the non-root Flowcode identity remains held for confirmation. Listing a company is not verification of historical legal ownership, source availability or analysis quality.

## Explicit research startup (only after separate task/account/budget approval)

The following is a command template, not authorization to execute a pending experiment. Replace the listed reference and use a NEW private session directory. Starting the listener does not start research; the page requires an explicit click. The approved company allowlist is supplied only at startup and cannot be changed by a web request.

```powershell
python -m closed_loop.job_web --identity-csv data/identities.csv --session-root results/my-new-approved-session --company-ref APPROVED_LISTED_REFERENCE --approve-cli
```

Use --company-ref repeatedly only for explicitly permitted targets. The command prints an actual127.0.0.1URL; open it on the same machine. No token is printed or stored as a credential file. The same-origin page receives an in-memory request nonce. This is local transport isolation, not remote authentication. Do not expose the listener, create a tunnel or change the bind host to make a remote link.

The existing owner account pays any subscription allowance used by explicit research actions. Per-job presets retain their existing model/search/time limits; this launcher is not a global evaluation-ledger bypass. The72/20fresh-retest proposal is still pending and is not authorized by this guide, a new session root or --approve-cli. The old48/8protocol and all prior charges remain authoritative until a real approved new phase is frozen. No legacy sealed report is rerun or sent for review by this package.

## Stop, failures and recovery

Ctrl+C ends the listener, closes accepted local connections, requests research cancellation and waits up to45seconds for actual service handles. The final worker_cleanup_confirmed field must be true before calling cleanup verified. Exit2or CLEANUP_NOT_CONFIRMED requires checking the actual process/worker state; a closed browser is not proof a job stopped. Cancellation in the page stays Stopping until the service reports terminal status.

Refreshing the page queries the same live job. It does not restart research. If a start receipt is lost, the page blocks a new start and asks the session owner to inspect the registry. Missing browser session storage blocks dispatch. A server session cannot be reopened to resume jobs; there is no automatic quota-reset recovery or wakeup.

If the port is occupied, startup fails and drains the newly created service; use the default automatically chosen local port. Invalid company references, missing CLI permission or existing session roots are rejected. No exception details or report paths are sent through the web API. Source403/429and missing historical evidence remain unknown, not negative outcomes.

## What has and has not been verified

The source UI has real-browser synthetic checks for explicit starts, refresh, cancellation, network loss, stale reports and unsafe text. The actual engine is tested separately behind the HTTP adapter with model/source I/O injected. A package listing check on the development machine is not a clean-machine/live-account/provider test. No real company run or remote deployment is performed by extracting or listing this candidate. Quality acceptance, controlled real endpoint execution, final installation testing, remote access and Jeff feedback remain outstanding.
