# Local job console and historical company presets

This is the actual local entrypoint for the shared engine service, **not an MCP server and not a remotely hosted website**. Python 3.11+ and an existing authenticated Claude Code CLI are required for research. Listing needs neither Claude nor external Python packages. A command smoke test with Python `-S` passed on the development machine; this is not a clean-machine claim.

From the repository root in PowerShell:

```powershell
$env:PYTHONPATH = 'src'
python -m closed_loop.job_console --identity-csv data/processed/w24_spreadsheet_2024-03-25.csv --list-companies
```

Start an explicitly approved research session at a NEW private directory, then enter one JSON object per line:

```powershell
python -m closed_loop.job_console --identity-csv data/processed/w24_spreadsheet_2024-03-25.csv --session-root results/scratch/my-new-session --approve-cli
```

```json
{"operation":"list_companies"}
{"operation":"start_research","company_ref":"SELECT_A_LISTED_REFERENCE"}
{"operation":"job_status","job_id":"RETURNED_OPAQUE_JOB_ID"}
{"operation":"job_report","job_id":"RETURNED_OPAQUE_JOB_ID"}
{"operation":"cancel_research","job_id":"RETURNED_OPAQUE_JOB_ID"}
```

Do not run the placeholder as a company name. Each response has `ok` plus `result` or a generic error token. EOF/Ctrl+C requests cancellation and waits on actual worker handles. It does not schedule background continuation. A session root cannot be reopened to resume work. Raw logs remain in private job folders and are not returned as reports. Starting research consumes the existing CLI account allowance; listing does not. The caller must have permission to use the local CLI account.

The catalog reads only Company Name, Company Website and YC Link from the March25 historical file. Extra columns, including labels, are ignored. Historical YC slugs become references, avoiding later-brand crosswalk identifiers. Declared domains preserve www; no alias resolution occurs. Tracking queries are irrelevant to the projected hostname and are not passed into the research configuration. These are declared identities, not certified legal/domain ownership.

The file has240rows.239are selectable. BiteSight's declared website is a non-root Flowcode landing URL: it is held for domain confirmation rather than researching the shared Flowcode homepage as the company. Held identities remain visible, without changing Y or deleting the original data.

Presets preserve the fixed April4,2024 cutoff and existing limits: at most24outermodel reservations,12search reservations,480seconds,2research passes,2specialists and2sources per specialist. Actual inner inference/managed HTTP counts remain unknown. No separate acquisition stage resets these caps. Optional sealed/bootstrap paths cannot be supplied through console requests. Operator-defined mandate/model/time are startup-only and still validated by the existing engine configuration parser.

Pending: clean exported checkout verification, controlled live service execution, friendlier progress/error display, and the selected browser/MCP/Skill delivery adapter. This console is a reusable backend entrypoint, not a substitute for Jeff's final preferred interface.
