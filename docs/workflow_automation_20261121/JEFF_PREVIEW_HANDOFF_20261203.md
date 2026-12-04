# Closed-loop research prototype: preview handoff

**Status: engineering prototype; analysis-quality acceptance is not complete.** The MCP installation/transport is usable for compatibility checks. This is not a validated investment-decision product or an unattended production release.

## What the prototype does

It accepts an operator-allowlisted historical company, checks source identity and availability at the fixed 2024-04-04 cutoff, runs bounded research and argument analysis, and exports a source-linked report with unknowns and next checks. The browser is retained for demonstration and debugging; local stdio MCP is the primary integration. Target AI client is not yet confirmed.

The research engine currently calls an authenticated local Claude CLI. An MCP host's subscription does not automatically pay for those internal calls. No paid API or host-sampling path has been deployed. Credentials stay outside the package.

## Evidence available now

- Official MCP SDK client tests exercise discovery, start, status, report, cancellation, EOF worker cleanup and an offline complete-engine report. Windows and Linux CI pass at separately recorded revisions cde4df35 and fdf1d04. Later changes require their own CI evidence.
- A real fresh comparison used identical archived evidence for Marr Labs: baseline 1 call / 11.5 seconds; committee 11 calls / 144.773 seconds. Both requested MORE_DILIGENCE. These times exclude source collection, reference preparation and evaluation. Added analysis cost is established; added quality is not.
- Source-first reference and separate audit used 2 real calls. Only 2 of 5 questions are fully answerable, below the unchanged 3-question sufficiency requirement.
- DryMerge has no admitted source under the current gates; both arms abstained without model calls. This does not prove absence of business activity or funding.
- Complete report-support scoring failed: an unsupported schema before dispatch in one arm and a 60-second timeout in the other. Both failures and their reserved costs are retained. Critical-error scans found no issue in their limited scope; they do not replace missing full support/coverage metrics.
- The schema compatibility defect is repaired. 1475 offline tests run with no failures/errors and 8 SDK-dependent skips; 8 SDK tests separately pass; remaining SDK tests are separately exercised. Workflow accuracy and outcome confusion matrix remain unknown. No model weights were trained.

## Preview sequence

1. Review this status and the installation guide before enabling live research.
2. Use a local-stdio-capable client, a dedicated Python environment and a dedicated fixed session-parent directory. Set the company allowlist explicitly.
3. List tools and companies first; these steps start no research. Installation/configuration feedback can be collected without any model calls.
4. Any live research requires explicit CLI-usage confirmation and an agreed operator/account/source budget. A timeout or ambiguous response must not trigger automatic resubmission.
5. Inspect sources, unknowns and limitations in each report. Treat the preview as workflow/compatibility feedback; do not interpret argument scores as returns, factual accuracy or an INVEST/PASS recommendation.

Installation: [MCP development installation](MCP_INSTALLATION_DEVELOPMENT.md). The source archive is private project code; it contains no raw company reports, Y labels, credentials or bundled dependency wheels. Do not label it an accepted release.

## Feedback to request from Jeff

- Which AI client and operating system should be supported, and who will own the model account?
- Does he prefer historical diligence at a fixed date or current-company research? The present prototype supports the former; changing the date semantics needs explicit design.
- Which question coverage and evidence standards make a report useful, and which sources can be accessed through authorized accounts?
- Is the baseline already useful enough relative to the committee's extra cost? The fresh experiment does not establish committee superiority.

## Remaining acceptance work

Complete bounded semantic scoring on a newly preregistered evaluation after the tooling repair; retain inaccessible and failed cases. Establish at least one sufficiently answerable case. Verify the actual target host/account and real installation. Resolve defects before marking the quality and sponsor-trial gates passed.

Detailed run evidence: coordination/quality_20261130/fresh_retest_v6_result_20261203.json. Cumulative charged usage 52/72 CLI and 13/20 source HTTP; actual recorded CLI 47. Outer calls are not a dollar or inner-token meter.


## Latest low-cost evaluator and installation work

A pinned local open-source HHEM candidate completed 32 CPU-only public-data checks in about 22 seconds, with no Claude/API calls. It scored 15/16 on a new small binary sample and 12/16 on an exposed development sample. These are evaluator diagnostics, not workflow accuracy; one new-sample false acceptance remains, and the candidate is not the default engine. Public corpus exposure during upstream training is unknown.

The MCP entrypoint now supports fixed configuration across client restarts through `--session-parent`. Old records remain intact and no jobs resume automatically. A configuration generator writes a new UTF-8 JSON file without editing client settings. Two actual official-SDK connections using that generated configuration passed tool discovery and allowlist checks with zero research jobs. Jeff's actual host and account still require validation.

Operator-only per-job call, source-reservation and time limits are now configurable below the unchanged maxima (24 / 12 / 480 seconds). These are not daily spending or dollar limits. Default identity matching remains exact; two CDX bare-host index leads are held pending independent alias binding, not treated as admitted sources.


## Source-parser and reference-input follow-up

A named-heading parser repair recovered DryMerge's saved February 22, 2024 YC page in an offline development replay (one source, 4,640 characters). The old failed experiment is preserved. Two source-first development reference calls then produced 1 fully answerable, 3 partial and 1 unanswerable questions, below the unchanged sufficiency threshold. This is development evidence, not a new independent test.

Earlier source-reference prompts omitted verified archival availability dates. A separate dated-input candidate is now prepared and mechanically tested, without changing old answers or rerunning the models. It explicitly distinguishes source availability from business-event dates. Its semantic effect is not yet measured. The evaluator allocation is exhausted at 28/28 calls; remaining total capacity is not a new authorization or a reason to replay failed evaluations.


## Candidate 005 compatibility evidence

Candidate 005 is bound to source commit ebdb8ad1d011d5ee381f55ec2bc7906e40dc417b. Its isolated extraction passed all116 payload hashes, two packaged stdio connections, allowlist checks, unconfirmed-start rejection and the configured6/2/120 trial-cap arguments. No research was started. Windows and Ubuntu MCP CI and the offline readiness job passed at that exact commit (run47109999889).

The installed Claude Code2.1.198 client also reported Connected twice using a fresh isolated configuration directory, without copying credentials or altering the real user's client settings. Each health check created a fresh session and released its owner lock. These four setup/version/health CLI commands invoked no model inference. This verifies a real client's handshake, not an interactive agent tool call or a live research job. Jeff's actual client remains unconfirmed.

The archive is a development candidate, not an accepted research release. Its manifest SHA256 is431067a342a019b31d6fe891e9a579f7df88282ec1ef0df85758f1dbfe8e7d94. Raw company reports, Y labels, model weights and credentials are not bundled.
