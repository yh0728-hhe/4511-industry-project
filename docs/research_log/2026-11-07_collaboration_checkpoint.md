# 30-minute collaboration checkpoint — 2026-11-07

Authorized interval18:53:04..19:23:04UTC (13:53:04..14:23:04client).
Input commit19f7bbf29207cb27fc697afb22de1a64c9d3a869; private branch data/y01-unified.
Claude CLI logged in; two actual invocations exited0 (265.524s and307.109s).
First implementation20tests passed but root reproduced four failing independent
cases; second implementation29tests and all8independent root cases passed.
Root added5integration regressions:34new recovery tests,90Historical X tests
allPASS. No nested model runs or model experiment. CLI USD estimates total
2.168396, NOT a billed charge or subscription quota percentage; account balances
unknown. Actual per-worker usage recorded in x03_collaboration_audit_20261107.json.

## What was recovered
Found existing job caches in the user's other local private checkout on D drive.
Copied23files to already-gitignored raw_cache in isolated worktrees, unchanged.
10company batches=375observations;13people batches=516observations;891total,
575unique jobUUIDs,316duplicate observations,0conflicting jobs. Each cached
response count equals entities returned, but this is not proof of full provider
coverage. No Crunchbase or other data API calls and no key reads.
Recovered original job/person/orgIDs, date values+precision, per-job cache/hash
lineage. Raw JSON not committed. Derived jobs, conflicts table, company features,
repeat-founder evidence and reproducible manifest in
results/candidates/historical_x_jobs_dated/.

As-of2024-04-04role gates yield275records across144companies,115with candidate
founder titles.11roles explicitly end after cutoff (10companies);264have no
recorded end (143companies,overlap). Missing end remains conditional, never
independently verified ongoing. Month/year start intervals crossing cutoff,
board/advisor/investor roles and conflicting metadata quarantined. Unique people
not roles used in company counts. All-dates audit counts are not model features.
28dated prior founding relationships for18people in13companies;17completed
before current start,3concurrent at current start,8end-unknown/interval-overlap.
Current-role evidence is source-conditional for27pairs, explicit-after-end for1.
No-history is UNKNOWN, not false repeat-founder. Retrospective evidence is not
an archived snapshot. No completed model/backtest or fullX completion claimed.

## Funding source discrepancy audit
Offline comparison of frozenv1 claims against unifiedCrunchbase finds12companies
not positive inCrunchbase:8registry-absence candidates+4alreadyunresolved.
CSV preserves old eventdates,sources,URLs and FormD identity caveats; no source
is automatically assumed right and no labels/frozen files changed.213candidate
evaluation membership is NOT approval:the8disagreements require hold/review.
Lantern's old FormD match already warns of a likely same-name wrong issuer.
Public triage used4searchqueries+3pageopens, not fundingAPI calls. Octolane's
own April14,2025press release announces$2.6Mseed;cached pre-cutoff amounts2.1M+
0.5M also total2.6M. Announcement supports a public in-window statement but not
automatically a distinct new round or in-window closing date; hold timing/dedup.
Greenboard/CrowdVolt company posts corroborate raises but expose relative dates
only, so no exact new event dates admitted. Evidence URLs and retrieval timestamp
in data/metadata/funding_y_source_triage_20261107.json. No automatic93rdpositive.

## User clarification: existing spreadsheet is primary X
User correctly recalled the team's existing source. GitHub team main and local
CSV blob hash both797c4ad256f298618bd96916f7862acdd4e66de7.240rows;240names,
websites,YC links,descriptions,LaunchYC postingdates;234tags,216locations,
238companies with first founderlink. Source remains unchanged. Date Launched
means LaunchYC posting date,NOT foundingdate. URLs are historical identifiers,
not permission to use today's LinkedIn CV as2024information. Repository documents
snapshot2024-03-25. Version equality is verified; snapshot timestamp follows that
existing provenance assumption, not a newly independently authenticated archive.
The basicX exists:previous0model-ready wording applied only to enriched jobs
packets. Stop using completion of supplementary Crunchbase features as a gate
for a first baseline on the primary historical CSV.

## Commands and validation
python src/historical_x/recover_job_dates.py
python -m unittest discover -s src/historical_x/tests -q :90PASS
python src/funding/audit_cross_source_y.py :12findings,8provisional-setholds
Root independent8adversarial probes PASS; output/cache SHA256 and275role aggregate
cross-checked against separately calculated raw reference. Rebuild byte-identical
covered by tests. Protected source/frozen/unifiedY files unchanged (git diff).
git diff --checkPASS. No raw caches,secrets,team-repo edits or power changes.

## Next Exact Task
Build first baseline X input from existing240-row historical spreadsheet with
stable cohortIDs,original text/tags/location/links and explicitLaunchYC date
semantics. Preserve its documented source-date assumption; don't wait for full
Crunchbase experience. Keep retrospective supplements separate. Reconcile the
8Ysource-disagreement holds at event/identity level before negative admission.
No full-cohort expensive LLM run or automatic restart authorized by this log.


## Cache-free test portability
Two real-cache integration tests now explicitly skip when the ignored23-file
jobs cache is absent; they never fetch data. A fresh temporary code-only tree
ran34recovery tests:32PASS,2cache-dependent skips. Full local90Historical X
tests still pass with the existing caches. No raw cache distributed to make
CI pass. This changes test portability only, not any generated evidence.
