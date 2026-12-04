# Per-agent specification and prompt wiring, November11,2026

User requested individually specified agents based on their existing How-it-runs
workflow, reusing and adapting upstream prompts. Root read the original local HTML
workflow and current code. The Claude invocation started19:17:11UTC, returned
Response stalled mid-stream, and produced no deliverables. Controller records a
heartbeat gap19:18:41-20:08:20 and a deadline-stop attempt after the configured
19:42deadline; do not claim on-time completion, quota exhaustion or API research.
Raw execution logs are outsideGit. Root implemented the checkpoint afterward.

## Deliverables

Single entry: docs/architecture/agents_v0/README.md. Nine actor cards cover lead,
research specialist protocol (7dynamic overlays), pro,contra,critic/refinement,
evaluator,evidence reviewer,thesis/aggregation/partner,and deterministic gateway.
Each specifies task,prompt/input-output,tools,actionloop,handoff,stops,provenance
and actual wiring. A gateway is not a model agent. Research provider dispatch is
wired, but a general autonomous specialist-model/tool loop is NOT implemented;
rich final thesis synthesis is also SPEC_ONLY. These gaps are visible in index.

Project-authored agent_prompts.py centralizes sharedguard,lead,reviewer and
rolebriefs. Lead receives7briefs but selects only neededroles, not7fixedcalls.
UpstreamDIALECTICstage prompts/license remain unchanged. All model messages carry
bundle version+fingerprint. RunRequest research cache keys hash prompt contents
and vendor source bodies even when manualprompt_version is unchanged.

Observed gap fixed: evidence review previously received admitted facts but not
explicit debate/critic records. It now receives structured stage snapshots with
argument/critique/score/citedfactIDs and explicit analysis-not-verified-fact
semantics. Essential gaps still route to lead, requestnewresearch and regenerate
committee against fresh fact revision. This tests informationhandoff, not whether
an LLM correctly identifies gaps or makes good investments.

## Verification actually executed

Compilation passed for changedmodules. Separateboundedofflinetestmodules:
2newprompt tests,5modellead,10nativecommittee,38runtime(1skip),6adapter.
61total,60pass1skip. New regressions verify prompt edit invalidatescache without
manualversionbump, leadreceivesrolebriefs, evidence-review receivesactualcritique,
and all boundcontexts carrythebundlefingerprint.

Then full tests-directory suite:104tests,103passed,1preexistingWindows symlink
skip,0failures. Windowsasyncio needs loopbackIPC; root used a loopback-capable
shell while OfflineSocketGuard blockedexternalnetwork. This resolves the earlier
root-suite stall in the restricted shell for this run. Allmodelresponses are
syntheticfixtures. No liveLLM/APIcalls, no newlygeneratedrealcompanydecision,
no Ylabel or frozenoutput changes. PaidAPIspend0.

## Next exact task

Implement a metered autonomous research specialistbackend against the existing
provider/TemporalGateway contract and structuredmandate, plus versioned separate
realcompanysmoke entrypoint; oldNov9sealedpilot command is not rerun-ready.
OpenAI<USD1newtotalpermission alreadyexists; don'taskagainwithinthatbudget.
Evaluate realmodelbehavior on a small debugging set before freezingevaluation.
No successorworker is running at this checkpoint.
