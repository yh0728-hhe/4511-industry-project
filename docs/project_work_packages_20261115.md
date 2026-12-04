# Project work packages and verified status — November15,2026

User decision: use LangGraph to orchestrate the project workflow going forward. Preserve/adapt current project prompts,guards andmodules;reuse existing graph_driver.py instead of rebuilding a separateframework. LangChain model/tool integrations may be used wherehelpful;notmandatory forLangGraph. This is8projectworkpackages,not8simultaneousagents. Counts below are observableartifacts,notinventedeffortcompletionpercentages.

| ID | Work package | Verified work completed | Remaining | Status |
|---|---|---|---|---|
| P1 | Funding Y dataset | 240-rowcandidate;financing124/24051.67%;combinedoutcome128/24053.33%(4status-only),112outcomeunresolved;source/datefieldsanddeterministicbuilders | 90%outcome-coverage targetnotreached;verifyfundingORsupplementaryshutdown/presumeddeadforunresolvedcompanies;preservefundingUNKNOWN | PARTIAL |
| P2 | Open-ended agent research tools and time verification | Existing archive access, identity/date checks and source citations are reusable tools | Enable agents to choose questions and discover sources dynamically; no fixed X feature list, curated packet prerequisite, source whitelist or precollection milestone | PARTIAL |
| P3 | Agent roles and prompts | 9role/modulecards(includingdeterministicgatewayandhumanpartner),7specialistresearchbriefs,versionedpromptfingerprints;lead/debate/critic/reviewerwiring | Iterativerealcasetuning;not9independentmodelagentsorallrolesvalidated | SPECIFICATIONS_WRITTEN_IMPLEMENTATION_PARTIAL |
| P4 | LangGraph orchestration | Existing5-stageStateGraphdriver(plan,research,evaluate,review,finish),conditionalgapreturn/stops;offlinecomparisonharnessexists | Composeupdatedspecialist/thesismodulesinoneconcreterealentrypoint;durablecheckpoints/resumevalidation | PROTOTYPE_EXISTS_LIVE_INTEGRATION_PENDING |
| P5 | Specialist action loop and thesis | 2newoptionalimplementedmodules;10specialist+14thesistestspassed;simulationregressionartifact | Default/liveinjection,realtool/modelend-to-endvalidation;currentlyopt-in | CODE_AND_FOCUSED_TESTS_COMPLETE_INTEGRATION_PENDING |
| P6 | Real-company pilot | PriorsealedAbelsingle-companylivemodelsmoketestexists(MORE_DILIGENCE);20-companysample/skeleton/localrow-observationchecks exist | Newworkflowrealcompanyrun,then5/20companypilot;20-companyskeletonisnot20realinvestmentjudgments | SINGLE_OLD_SMOKE_TEST_ONLY_NEW_PILOT_PENDING |
| P7 | Model/workflow evaluation | Evaluationquestions/metricplans documented | src/evaluation remainsplaceholder;implementcomparisonbaseline,rankingmetrics,holdout/prompt-tuningsplit,noYleakage;nogenuineaccuracyestimateyet | PLANNED_NOT_IMPLEMENTED |
| P8 | Reproducibility and handoff | PrivateGitversioning,code/tests,source/hashreceipts,researchlogs,nightcloseoutandcurrentYtable | Latestnightbranchchangesintegration/curatedteamsyncandfinalreport;notclaiminglatestnightteamrepoalreadyupdated | CONTINUOUS_PARTIALLY_COMPLETE |

## Next dependency chain

P4realentrypointcomposition + P2open-endedresearchtools/timeverification -> P6onecompanyrealrun ->5/20companypilot -> P7baselineandheld-outassessment. ContinueP1specificsourcegaps inparallel;do notrequire everypossibleXto beprecollectedorwaitindefinitelyfor90%Ybeforeengineeringprogress.

## Verified references

- FundingY:results/candidates/funding_y_source_grace_v1/manifest.json
- Roles:docs/architecture/agents_v0/README.md
- LangGraph:src/closed_loop/graph_driver.py;experiments/closed_loop_offline/compare_graph.py
- Modules:src/closed_loop/specialist_loop.py;src/closed_loop/thesis_synthesis.py
- Actualnightcloseout:docs/research_log/2026-11-15_root_night_closeout.md
- Old20-companyskeletonlimits:experiments/pilot_20/pilot_20_run_report.json;pilot_20_local_seed_run_report.json
- Evaluation:src/evaluation/README.md(currentblockerwordingisolderthanlatestYdefinition;codeabsenceisverified)

Earlier statementthatLangGraphwasnotyetusedwasimprecise:astage-leveloptionaldriveralreadyexists. Mainremainingworkisreliablelivecompositionandvalidation,notstartingfromzero.

## User clarification: no predefined Historical X collection stage

The agent determines what information is relevant: team,product,customers,competitors,market,regulation or other material. It may formulate new questions and discover new public sources during execution. Existing CSVs/caches are optional leads,not the permitted universe of facts. Do not require completing a dataset or evidence packet before agents can run. Do not limit research to a predefined list of X fields,companies,peers,topics or archives.

Temporal verification applies to evidence admitted into the2024decision,not to a fixed search-source whitelist. Preserve original source and the basis for claiming information existed byApril4,2024. Current pages may help locate historical evidence,but do not automatically establish pre-cutoff availability. Separate search access from evidence admission. Retrieval budgets and safety controls bound resource use,not the conceptual scope of diligence. Tools should be extensible; the existing exact-URL archive provider is a limited prototype,not the required final research boundary.

Research prompts must let the lead/specialists decide nextquestions/tools/sources from missing information and disagreements. Repository knowledge and Y outcomes must not leak into the investment judgment. This replaces any reading of P2 as an upfrontHistoricalXdataset-building task.
