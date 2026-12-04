# S001 reviewed automated survival checkpoint — November 7, 2026

User authorized Codex/Claude automation to investigate death among the 117
companies without observed window financing, using the most authoritative
available evidence. Shared run began 00:56:01 UTC November 8 (19:56 November 7
UTC-5), deadline 01:26:01 UTC, maximum 2 Claude calls, zero paid data API calls.
This is not a claim that any source is infallible or public coverage complete.

## Actual execution, including the interruption

Claude call 1 ran 454 seconds, returned 20 company research records and a log
in isolated worktree auto/survival-20261107. One case (Abel) explicitly reused
root's prior finding, so 20 records does not mean 20 newly completed source
audits. Root rejected unsupported ACTIVE/historical ACTIVE classifications for
Blume and Celest, snapshot/listicle dates as closure dates, and presumptive
deaths based only on mirrors/access failures. The raw proposal file is preserved
as proposals, not used directly for labels.

Claude call 2 ran 33 seconds and returned code 0/subtype success but its final
answer requested tool approval instead of completing the work. No new evidence
was produced. It is recorded as INTERRUPTED_TOOL_APPROVAL_NO_NEW_EVIDENCE,
not a successful correction or quota failure. Root completed the corrections
directly. No third Claude call or retry. The requested max-turns flag was 35;
provider reported 57 turns on call 1, so this flag's accounting/enforcement is
not certified. The actual time limit and call reservations were separately
enforced. No permanent watcher, scheduled restart, or shutdown/hibernate action.

Provider usage (includes cache, NOT an account quota balance):

| call | input | cache creation | cache read | output |
|---|---:|---:|---:|---:|
| 1 | 51 | 101059 | 1353401 | 37045 |
| 2 | 9 | 73648 | 274780 | 2856 |

Provider server_tool_use counters were zero despite visible WebSearch/WebFetch
tool records in the stream, so they are not used to claim zero public searches.
These figures do not establish remaining five-hour/weekly quota or imply API
cash billing. Subscription login was used; no separate paid-data key was read.

## Root independently verified upgrades

1. **Engines / Parasale**: own page declares shutdown. A readable historical
   replay with Memento-Datetime March 12, 2026 already contains that declaration.
   Supports a company-declared shutdown before the endpoint, not the exact day
   operations stopped or legal dissolution.
   <https://www.engines.dev/>
   <https://web.archive.org/web/20260312231513id_/https://www.engines.dev/>
2. **DGI Apparel**: current headless browser directly rendered the wind-down
   notice, replacing reliance on an indexed snippet. Historical HTML is a JS
   shell; root read its referenced archived asset, correctly decompressed gzip,
   and reconstructed the page using only those archived inputs, blocking every
   live asset request. HTML Memento February 14, 2026; referenced JS actually
   resolves to March 8, 2026. Visible shutdown notice is evidenced by the latest
   archived input (March 8), not falsely dated to February or treated as one
   original full replay. Exact closure day remains unknown.
   <https://www.dgiapparel.com/>
   Full verification dates/hashes/method in dgi_archived_render_verification.json.
3. **Stitch Technologies**: official Companies House entity 15054976 dissolved
   March 4, 2025. Two director identities corroborate original founder links,
   YC founder history and Raj Dosanjh's own cofounding post. Record the matched
   legal entity and dissolution date, not an unproven group-wide failure or
   exact operational death. A US successor/flip remains an explicit caveat.
   <https://find-and-update.company-information.service.gov.uk/company/15054976>
   <https://find-and-update.company-information.service.gov.uk/company/15054976/officers>
4. **Acquisitions**: 5 companies now have first-party acquisition declarations:
   Quary, Lumetric, Lucite, Browser Buddy and Speck. Lumetric's May 15, 2026 and
   Lucite's November 6, 2026 announcements are after cutoff. Browser Buddy and
   Speck have no verified exact date here. The other 3 current YC acquisitions
   remain directory-level. None is coded failure death or assigned a return.
   <https://app.lumetric.ai/resources/blog/lumetric-is-joining-factory>
   <https://finance.yahoo.com/technology/ai/articles/sterling-brokers-acquires-lucite-bringing-140000890.html>
   <https://speck.sh/contact>
   <https://www.linkedin.com/posts/william-bryk_excited-to-announce-exas-first-acquisition-activity-7443361202027610112-AJqp>
5. **Skygaze**: rendered successfully in a temporary logged-out browser. It is a
   short Bluesky-feed landing page with a February 25 hackathon notice lacking
   a year, not a verified shutdown. The JS-shell obstacle is resolved; survival
   and two-year silence remain unresolved.
6. **Infinity**: actual founder interview dated February 6, 2025 supplies public
   information within two years before the endpoint. YC's news index lists the
   article February 5; prefer the page's actual date. No survival-through-endpoint
   or new financing label is inferred.

## Automated source processing and exact denominator

All 117 first-pass records retained. Root extracted 167 dated leads from existing
YC page caches, associated with 96 companies. 29 companies have in-window launch
creation metadata. Numeric company-ID matching guards launch identity. created_at
is creation, not publication or survival; news items require actual article
review. Current public founder/name/domain anchors are saved for disambiguation,
not retrospectively added to Historical X. Curated parsed inputs make extraction
reproducible offline without distributing full HTML/long descriptions.

Final triage includes 31 companies with a detailed reviewed record (overlap across
worker/prior/root reviews resolved), not 117 complete time-coverage investigations.
2 have shutdown declarations supported before cutoff; 1 has matched legal-entity
dissolution. These scopes are distinct, not one combined death rate. Zero Jeff
silence heuristics are newly established; that is missing temporal evidence,
not proof of zero deaths. 87 current directory-active companies still need dated
activity corroboration. A live marketing page is not such corroboration.

Archive probe: 3 CDX requests, 3 readable replay requests, 1 referenced JS request
= 7 free public archive requests, no retries. One preliminary sandboxed Playwright
driver probe hung and was interrupted; an authorized isolated headless Edge run
then succeeded. No browser installation or personal browser profile/login used.
Offline archived reconstruction made zero live website requests and blocked 10
asset requests. Raw HTML/JS/transcripts remain ignored/local; metadata retains
hashes, dates and short factual findings only.

## Verification and handoff

13 survival tests pass: no missingness-to-death conversion; identity, date and
content gates for historical declarations; legal status separate from operational
death; no backdating; no creation-to-publication substitution; offline lead
rebuild without raw caches. Repeated triage/lead builds have identical hashes.
Funding and frozen outputs remain unchanged. Existing unrelated funding fixture
failures were not modified or re-run for this survival-only change.

Reproduce offline from repo root:

```powershell
python src/outcome_tracking/extract_survival_activity_leads.py
python src/outcome_tracking/audit_no_funding_survival.py
python -m unittest discover -s src/outcome_tracking -p test_no_funding_survival.py
```

Public browser/archive verification scripts are optional and require the local
ignored archive bytes and installed Playwright/Edge. They are not part of the
offline test/build dependency. No Funding Y v2 freeze or model experiment.

Next exact task: verify remaining shutdown leads using dated founder/company
statements or matched legal records; check successor entities for Stitch; review
the 29 in-window launch-creation leads and remaining companies' dated primary
activity; then apply Jeff heuristics only where interval/search coverage is
substantiated. Before another Claude invocation fix the read/approval path by
putting curated inputs inside its worktree and requiring ordinary Read tools;
do not repeat the blocked heredoc/shared-path command. Full 117-company temporal
audit remains incomplete. STOP at this reviewed checkpoint, no automatic restart.
