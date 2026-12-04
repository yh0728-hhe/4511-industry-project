# MCP development installation

Status: development candidate, not yet an accepted release. Internal analysis quality and live final-entrypoint research remain open. We select and test a reference client before delivery; Jeff is not responsible for our installation or quality acceptance. This is a local stdio server, not a hosted connector URL.

## Provider and prerequisites

Use Python 3.10 or newer supported by the pinned MCP SDK. The observed development environment is Windows/Python 3.13. Install optional dependencies in a dedicated environment with `python -m pip install -r requirements-mcp.txt`. `requirements-mcp-windows-py313.lock.txt` records exact dependencies of the tested Windows environment; it is not a portable or hash-verified lock for other operating systems.

The existing engine requires an installed and authenticated Claude CLI. Internal research uses that account. Installing this MCP server in another AI application does not automatically use that application's model or subscription. No API-key inference path or host-sampling execution has been validated.

## Inspect the historical identity catalog

From the repository root, set PYTHONPATH to the absolute `src` directory and run:

```text
<venv-python> -m closed_loop.job_mcp --identity-csv <identity-csv> --list-companies
```

This is a separate read-only JSON utility, not a running MCP transport. Only historical identity columns are loaded. It does not authenticate or call models.

## Configure a stdio-capable client

Configure the client's local MCP process fields as follows; replace placeholders with absolute paths:

```json
{
  "command": "<venv-python>",
  "args": [
    "-m", "closed_loop.job_mcp",
    "--identity-csv", "<identity-csv>",
    "--session-parent", "<dedicated-session-parent>",
    "--company-ref", "<allowed-company-ref>",
    "--claude-executable", "<claude-cli>",
    "--approve-cli"
  ],
  "env": {"PYTHONPATH": "<absolute-repository-src>"}
}
```

These are standard process fields. The reference client is Claude Code with local stdio support; use the quickstart below rather than waiting for a sponsor preference. Other clients may use different wrappers or UI steps and are not claimed tested until verified. Web clients that require remote connectors are outside this local-stdio configuration.

The operator must authorize the CLI account and company allowlist before enabling this configuration. Tools cannot choose executables, local paths, model settings or arbitrary source URLs. A new research call additionally requires `confirm_cli_usage=true`; the host should ask its user before setting it. That argument is a confirmation signal, not independent authentication or a billing guarantee.

## Tool sequence and lifecycle

1. `list_companies`: shows the operator-approved catalog; starts nothing.
2. `start_research(company_ref, confirm_cli_usage=true)`: returns a job ID. Preserve it. Never automatically resubmit an ambiguous start.
3. `job_status(job_id)`: poll the same ID until terminal.
4. `job_report(job_id)`: available when the job reaches SUCCEEDED and a report has been verified. This means report availability, not successful or complete analysis. A controlled stop may return a MORE_DILIGENCE report with DISCOVERY_RUNTIME_STOPPED and its recorded stop_reason. Read those fields and limitations before interpreting the result.
5. `cancel_research(job_id)`: requests cancellation; continue polling for the actual terminal state.

The recommended `--session-parent` option creates a fresh UUID session for each server startup under a fixed operator directory. An OS advisory lock permits one live server owner per parent; uncertain worker cleanup retains ownership until the process exits. Normal EOF requests cancellation and drains workers. Restarting the client preserves the old session evidence and starts no research. Old job IDs are not resumed or queried in the new session; an ambiguous prior start must not be automatically resubmitted. The legacy `--session-root` still requires a deliberately new directory and refuses existing roots. Never delete old evidence to force a restart.

## Validation and limitations

Eight targeted SDK tests pass in the isolated SDK environment, including real-client in-memory calls, independent stdio subprocesses, EOF cancellation through the real job service/cancellable executor, and complete report export through the real engine with injected offline I/O. SocketGuard blocks external network in the complete-engine test. These tests use no research model or company-source HTTP.

Independent Windows and Ubuntu CI machines now build/extract a candidate and complete an official-SDK controlled MCP task using only installed package modules and injected model/source I/O. That evidence is version-bound and uses in-memory SDK transport, not a live AI-host research task. Live Claude research through the final packaged MCP entrypoint, final-version first-use acceptance and final analysis quality remain open. Remote transport is not included. Engineering installation tests cannot establish factual accuracy.


## Generate JSON instead of hand-editing paths

Run this with the dedicated environment's Python, from the unpacked package or repository with `PYTHONPATH` set to its absolute `src` directory:

```text
<venv-python> -m closed_loop.mcp_setup --claude-executable <absolute-claude-cli> --identity-csv <absolute-identity-csv> --session-parent <absolute-dedicated-session-parent> --company-ref <allowed-company-ref> --output <absolute-new-config-json>
```

The generator checks local paths and the company allowlist and writes one new UTF-8 file. It does not authenticate, start models, install a server, or edit your client. Review the account authorization before enabling its `--approve-cli` configuration. It outputs a `mcpServers` wrapper; use `--format process` for clients that ask for command/args/env separately. Do not replace an existing client configuration: merge only the named server entry using the client's documented settings.

The wrapper follows the official [local MCP/Claude Desktop guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers). Claude Code also documents [local stdio configuration and JSON import](https://code.claude.com/docs/en/mcp). These references establish configuration formats; our own reference-client and clean-package tests establish their separately recorded compatibility scope. This server uses Python; the filesystem-server tutorial's Node.js dependency is not a requirement here.

### First compatibility check

Ask the host: "List the tools and approved companies from closed-loop-research. Do not start research." Confirm five tools are listed. This consumes no internal research calls, though the host itself may use its own model. Then close/reopen the host: it should reconnect with the same configuration and preserve prior session folders. A live research test is a separate explicitly confirmed action using the local Claude account.


## Set a smaller trial budget before enabling the server

The server and configuration generator accept operator-only `--max-model-calls`, `--max-search-reservations`, and `--max-seconds`. Existing defaults remain 24, 12 and 480; validation refuses values above those ceilings or non-positive counts. For example, add `--max-model-calls 12 --max-search-reservations 4 --max-seconds 180` to configuration generation to request a smaller trial. These are ceilings, not a promise that a complete committee run fits. Hitting a limit may leave the analysis incomplete and must not be presented as a negative company finding.

MCP tool callers cannot change these budgets. Each job has its own caps; this is not a cumulative daily spending limit. The external evaluation campaign uses its separate persistent ledger. Outer CLI counts do not measure exact inner model requests, tokens, dollar costs, or the host application's own usage. There is no automatic quota refill, restart of a failed task, or guarantee of unattended operation.


## Client prompts for the compatibility preview

Before research:

> List the tools and approved companies from closed-loop-research. Do not start research. Do not assume the host subscription pays for the local research engine.

After the operator approves the account and configured limits:

> Start exactly one task for the approved company reference [reference], with confirm_cli_usage=true. Preserve its job ID and poll job_status until terminal. Do not repeat start_research after a missing or ambiguous response or a disconnect. Read job_report only after success. Show the historical cutoff, evidence, unknowns and next checks. Do not interpret an argument score as an accuracy estimate or investment recommendation.

These are templates, not authorization for an actual run. If setup fails, check the configured Python and optional SDK, absolute paths, company allowlist and another process owning the session parent. Keep account login in the local CLI. Never delete old evidence, bypass an ownership lock, substitute current pages for historical sources, or automatically retry failed research.


## Reference-client quickstart: Claude Code

This is a concrete installation route for the candidate. A final release must pass the internal release checklist before it is sent for normal use. Python3.13 and SDK2.3.0 are the CI reference runtime; Claude Code2.1.198 is the locally observed reference client. Install and sign into your own Claude CLI normally; do not copy the developer's account or credentials. The CLI's `--mcp-config` and `--strict-mcp-config` options were checked against that local executable's help.

On Windows PowerShell, start in the extracted package folder:

```powershell
$packageRoot = (Resolve-Path '.').Path
py -3.13 -m venv (Join-Path $packageRoot '.venv')
$venvPython = Join-Path $packageRoot '.venv/Scripts/python.exe'
& $venvPython -m pip install -r (Join-Path $packageRoot 'requirements-mcp.txt')
$env:PYTHONPATH = Join-Path $packageRoot 'src'
$claudeExe = (Get-Command claude -ErrorAction Stop).Source
$identityCsv = Join-Path $packageRoot 'data/identities.csv'
& $venvPython -m closed_loop.job_mcp --identity-csv $identityCsv --list-companies
```

Choose an approved company reference from that catalog. The following uses Marr only as an installation example; the final product scope is the original historical roster, not this one company. Repeat `--company-ref` when deliberately allowlisting additional companies.

```powershell
$configFile = Join-Path $packageRoot 'closed-loop-mcp.json'
& $venvPython -m closed_loop.mcp_setup --claude-executable $claudeExe --identity-csv $identityCsv --session-parent (Join-Path $packageRoot 'sessions') --company-ref marr-labs --output $configFile
& $claudeExe --mcp-config $configFile --strict-mcp-config
```

The generator refuses an existing output rather than overwriting configuration. Use a deliberately new config filename for changes, retain existing session evidence, and review the company list and per-job caps before enabling research. `--strict-mcp-config` limits this client launch to the specified MCP configuration; it does not spend-proof the research account.

On Linux, the equivalent dedicated environment is `.venv/bin/python`; set `PYTHONPATH` to the extracted `src`, generate the same JSON with absolute Python/CLI/identity/session paths, and launch Claude Code with the same two flags. The Linux package/runtime has a clean-CI controlled-task test; this does not assert that the interactive Linux Claude Code application or a real model research task has already been tested.

In the client, first request tool and company discovery without research. A successful research job must later expose the fixed cutoff, source records, uncertainty and a saved report. If the client is closed mid-run, inspect terminal/cancellation state before starting anything again. To disable this isolated setup, exit the client and stop launching with this config; preserve sessions until their records are no longer needed. This route does not edit a global client configuration.


## Packaged stdio lifecycle validation

The package verifier now starts a separate SDK stdio server process using only the extracted runtime. It exercises seven controlled scenarios: available source, no leads, archive403, archive429, call cap, explicit cancellation and client disconnect. The disconnect case first observes a real harmless Python transport child starting, then closes the MCP client without sending a cancel tool call. The server must record CANCELLED, drain its worker and retain an observed non-null child return code. These are actual process/lifecycle checks with injected source/model I/O, not a live model, AI-host usability test or quality acceptance. Exact commits and independent CI receipts are recorded in coordination/quality_20261130/package_stdio_validation_20261203.json.


## Bounded progress waiting

`job_status(job_id, wait_seconds=10)` waits at most10seconds for the same job before returning its current state. The default0 preserves immediate polling. Use bounded waiting instead of rapid repeated queries from an AI client. Waiting never submits, restarts or retries research. Cancellation and terminal errors remain distinct from a report being available.
