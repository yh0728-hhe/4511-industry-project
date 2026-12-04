# Closed-loop research MCP: one-line install

**Compatibility preview.** It installs and runs, but its analysis quality has **not** been accepted and no overall accuracy has been demonstrated. Treat reports as research leads, not verified conclusions or investment advice.

## Install

You need [Claude Code](https://claude.com/claude-code) signed in, and [uv](https://docs.astral.sh/uv/). Paste this to your AI assistant, or run it in a terminal:

```
claude mcp add closed-loop-research -s user -- uvx --from git+https://github.com/yh0728-hhe/4511-industry-project@mcp-install closed-loop-mcp
```

The first start downloads dependencies and can take longer than Claude Code's default 30-second MCP startup limit. If `/mcp` shows it failed to connect, run this once to warm up, then restart Claude Code:

```
uvx --from git+https://github.com/yh0728-hhe/4511-industry-project@mcp-install closed-loop-mcp --list-companies
```

To raise the limit instead, set the environment variable `MCP_TIMEOUT=120000` before starting `claude`. In Codex, set `startup_timeout_sec = 120` for this server.

## Use

Ask your assistant:
1. "List the companies I can research with closed-loop-research. Don't start anything."
2. "Start research once for `<company_ref>` with confirm_cli_usage=true, wait for it with job_status, then show job_report."

What happens when a job runs:
- It researches only what was public before **2024-04-04** for one YC W24 company.
- It runs on **your own Claude subscription**; there is no API key and nothing is paid through this tool.
- A job usually takes 10–20 minutes (each step starts a separate Claude Code process, slower when the computer is busy). It stops itself after 30 minutes.
- Reports are saved under `~/.closed-loop-research/` (set `CLOSED_LOOP_RESEARCH_HOME` to change this).

## Reading results

- `MORE_DILIGENCE` or `UNKNOWN` means the evidence was insufficient. It does **not** mean the company failed or had no funding.
- A finished job means a report was produced, not that the analysis is correct.
- Company websites and READMEs are the company's own claims.

## Limits

- Historical sources are often thin, and some companies return zero admitted sources.
- Four companies are reserved for our independent evaluation and are not offered.
- Tested with Claude Code on Windows only.

## Remove

```
claude mcp remove closed-loop-research -s user
```
