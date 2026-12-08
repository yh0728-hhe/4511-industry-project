# Closed-loop research MCP — agent install guide (0.1.18)

**Paste this one sentence into Claude (desktop Code tab / Claude Code):**
> Read https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.18/INSTALL_FOR_AGENT.md and complete the installation.

**Human summary (3 lines):** Paste the sentence above into Claude. Approve install prompts and sign in if asked. Then ask it to research a company; usage bills to your own Claude subscription.

---

## For the AI coding agent (execute on Windows or macOS)

You are installing the **closed-loop research MCP** (`closed-loop-research`, version `0.1.18.dev20261208`) for the user. Goal: Jeff pastes one sentence; you do the rest. Prefer non-interactive commands. Ask the user only to approve prompts / log in. Do **not** ask them to download a ZIP or create a venv by hand.

**Honest limits (state these after install):** research preview; validated only for **YC follow-on (y2) ranking**; **not investment advice**; Series A is not validated; live runs can vary.

### Asset URLs

Branch `mcp-install-0.1.18` on public repo `yh0728-hhe/4511-industry-project`, folder `mcp_release/0.1.18/`.

| Asset | URL |
|---|---|
| Wheel | `https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.18/closed_loop_research_mcp-0.1.18.dev20261208-py3-none-any.whl` |
| This guide | `https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.18/INSTALL_FOR_AGENT.md` |

The wheel URL is the one in the table above; it is used in the commands below.

### Exact product command (matches working desktop config)

Working Claude Code / desktop user-scope registration that already succeeds on the owner machine uses server name `closed-loop-research`, stdio, and only `--engine live-v1` (empty `env`). Entry point: console script `closed-loop-mcp` → `closed_loop.mcp_entry:main`. With `--engine live-v1`, scoring defaults to validated `phaseb_989a0c4` (do **not** pass `--scoring` unless the user asks). No extra env vars are required for live-v1; the engine strips `ANTHROPIC_*` from research child processes and uses the user’s logged-in Claude subscription CLI.

Target registration (user scope, every folder):

```bash
claude mcp add --scope user closed-loop-research -- uvx --from https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.18/closed_loop_research_mcp-0.1.18.dev20261208-py3-none-any.whl closed-loop-mcp --engine live-v1
```

Equivalent short flag: `-s user` instead of `--scope user`.

### Step 1 — Prerequisites

1. **Claude Code CLI** available as `claude` on PATH (Claude desktop app Code tab uses the same CLI). If missing, install Claude Code per Anthropic’s current docs, then continue.
2. **Logged-in subscription:** research jobs run through the user’s own Claude CLI login (`claude auth login` if needed). The MCP never asks for a password. Usage is **not** free; do not enable paid overage for this preview.
3. **Network** to download `uv` (if needed) and the wheel / its dependency `mcp==2.3.0`.

### Step 2 — Install `uv` / `uvx` if missing

Check: `uv --version` and `uvx --version`.

If missing, use the **official Astral installer** only (user-local; do not require admin):

**Windows (PowerShell):**
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

**macOS / Linux:**
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

Then ensure `~/.local/bin` (Windows: `%USERPROFILE%\.local\bin`) is on PATH for the current shell (open a new terminal if needed). Re-check `uvx --version`.

Do **not** use system-wide package managers unless the official installer fails and the user agrees.

### Step 3 — Warm-up (recommended; avoids slow first MCP handshake)

First `uvx --from <URL>` may download Python + deps and can exceed Claude’s ~30s MCP startup window. Warm once in a terminal (starts the server briefly with list-only, or just resolves the tool):

```bash
uvx --from https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.18/closed_loop_research_mcp-0.1.18.dev20261208-py3-none-any.whl closed-loop-mcp --engine live-v1 --list-companies
```

`--list-companies` prints JSON and exits; it does **not** start the MCP stdio server and starts no research. The JSON `engine` field should be `live-v1` (without `--engine live-v1` the server default is still `committee`). Optional: set `MCP_TIMEOUT=120000` in the environment that launches Claude if first connect still times out.

### Step 4 — Register MCP (user scope)

If an older `closed-loop-research` entry exists, remove it first (same scope), then add:

```bash
claude mcp remove --scope user closed-loop-research
claude mcp add --scope user closed-loop-research -- uvx --from https://raw.githubusercontent.com/yh0728-hhe/4511-industry-project/mcp-install-0.1.18/mcp_release/0.1.18/closed_loop_research_mcp-0.1.18.dev20261208-py3-none-any.whl closed-loop-mcp --engine live-v1
```

On Windows PowerShell, quoting is usually fine as above. Do **not** wrap the whole uvx chain in an extra shell unless required.

**Fully quit and restart** the Claude desktop app (or Claude Code) so it reloads MCP. Partial reload of child processes is not enough.

### Step 5 — Verify (no paid research)

1. `claude mcp list` — `closed-loop-research` should appear (user scope).
2. In chat / Code tab, ask only:
   > Use closed-loop-research to list companies only. Do not start research. Tell me which engine the runtime reports.
3. Expect engine **`live-v1`**, scoring path **`phaseb_989a0c4`** / screening analyst, hundreds of companies offered, reserved eval cases not listed. `list_companies` starts nothing and uses no research CLI quota.

### Step 6 — First real prompt (uses subscription quota)

When the user is willing to spend quota (live job: at most **6** outer research CLI calls; host chat uses additional quota):

> Use closed-loop-research to research \<company\> (\<domain\>) and show the report.

Equivalent explicit tool flow: `start_research` with `company_name`, `website`, and `confirm_cli_usage=true`; poll `job_status` with `wait_seconds=60` until terminal; then `job_report`. **Do not retry** failed or ambiguous starts automatically. Only one job runs at a time.

Reports are also saved under `~/.closed-loop-research/` unless `CLOSED_LOOP_RESEARCH_HOME` is set before launching Claude.

### Common failures

| Symptom | What to do |
|---|---|
| `uv` / `uvx` not found | Re-run official installer; fix PATH; new terminal |
| MCP connect timeout on first start | Warm with `--list-companies`; set `MCP_TIMEOUT=120000`; restart Claude |
| `CLAUDE_CLI_NOT_FOUND` | Install Claude Code CLI; ensure `claude` is on PATH for processes Claude launches |
| `CLAUDE_LOGIN_EXPIRED` / auth errors | User runs `claude auth login`; then start a **new** job deliberately |
| Wrong engine / committee behavior | Confirm args include `--engine live-v1`; remove and re-add the MCP |
| Wheel / HTTP 404 | Release not published yet or wrong tag/filename; stop and tell the user |
| `API_ROUTING_ENV_PRESENT` on old engines | This preview must use **live-v1** (strips `ANTHROPIC_*` from research children). Do not register without `--engine live-v1` |
| Second start refused | A job is still active; wait or `cancel_research`, then check `job_status` |

### Uninstall

```bash
claude mcp remove --scope user closed-loop-research
```

Optional cleanup: delete `~/.closed-loop-research/` (sessions/reports) if the user wants; uv caches can be left alone or cleared with `uv cache clean` only if the user asks.

### After install — tell the user

1. Install finished; server name is **closed-loop-research** with **live-v1**.
2. Research uses **their** logged-in Claude subscription CLI (not a shared API key from this project).
3. Limitations: **VALIDATED_PREVIEW** for **follow-on / y2 ranking only**; not investment advice; live outputs can vary; open source links yourself for anything that matters.
