# Continued Y research and validation — November 9 evening

## Scope, constraints and interruption

User authorized continued Codex/Claude collaboration while preserving the next
morning's09:00 local Codex availability. Hard stop was set to November10 03:45
America/Port-au-Prince (08:45UTC), over five hours before the requested time.
Platform rate-limit recovery is not under agent control; no full-quota guarantee
is made. No quota reset, credits purchase or API-budget reopening occurred.

Four Claude subscription processes were launched: initial restricted-network
attempt returned no model research; a network retry produced4 searches/2 fetches
then interrupted during travel/connectivity/sleep conditions, with a long
heartbeat gap; two resumed bounded calls completed. Those completed calls used
12 searches/7 fetches and2 searches/7 fetches respectively. Process timestamps,
not Claude's elapsed-time guesses, are authoritative. No exit-code-only quota
claim is made. No actual live account-usage percentage was available here.

No paid data/API, decision-model API, email, external contact, team-repo write,
new key or sealed Abel pilot reopening. Raw worker outputs/source HTML stay
local. Committed source notes distinguish read bodies, indexed leads, paywall
failures and worker-only claims. Prior20-company pilot remains its own historical
checkpoint, not silently rewritten as having found this result.

## New admitted disclosure: Magic Hour

[DG Daiwa Ventures' investor-issued June5,2024 release](https://prtimes.jp/main/html/rd/p/000000060.000076641.html)
states executed investments in three named startups, including MagicHour, and
identifies CEO RunboLi, magichour.ai and YCW24. The matching
[own-site June5 announcement](https://dg-daiwa-v.com/en/news/invested-in-3-y-combinator-startups-2/)
links that release. The [June17 single-company post](https://dg-daiwa-v.com/news/invested-in-magic-hour-ai-inc/)
links the SAME release, so it is not another round. The YCprofile independently
corroborates company identity, not investment timing.

Admitted under the EXISTING investor public-announcement rule, not a new Y
endpoint: one public disclosure on2024-06-05; investorDGDaiwaVentures; amount,
instrument, valuation and lead role undisclosed. No USD2M inferred from AI
aggregators, no average fund ticket substituted, no transaction/first-sale date
invented. Existing pre-cutoff YC/EightCapital observation does not establish that
this investor's transaction is identical to that earlier entry. Its exact close
date remains unknown. Claude independently read the primary release and agreed
on disclosureYES/transactionUNKNOWN; Codex independently read the same bodies.

Candidate build delta from69cb046:

| Measure | Before | After |
|---|---:|---:|
| Companies with window public disclosure |93|94|
| Companies with issuer first-sale confirmation |12|12|
| Both dimensions |11|11|
| Either type of in-window evidence |94|95|
| Neither dimensionYES |146|145|
| Verified financing negatives |0|0|
| Event records |167|168|

Only MagicHour's company row changed.95/240=39.6% is an evidence-union statistic,
not approval of a single combined outcome or complete financing histories.
The adopted financing endpoint/negative policy remains unsettled;90% not claimed.

## Other new evidence and rejected promotions

- [Leonis' April29,2024 Yarn memo](https://www.leoniscap.com/research/our-investment-in-yarn)
  is a newly reviewed investor-primary source. It describes deciding to invest,
  supplies no execution date/amount, and may describe the old pre-cutoff seed
  relationship; do not promote a new transaction. Current company-authored YC
  hiring text states USD7M+ aggregate backing but has no dated round. Yarn's old
  window-undetermined row is unchanged. Do not use the April29 memo to certify a
  different 2026 registry entry's precision or date.
- Upsolve: official HubSpot portfolio reading and newly discovered Nordic9 and
  Dealroom leads did not establish execution/date of the investment award.
  Nordic9 direct fetch403; Dealroom search and opened renderings contradict each
  other. A partial/missing portfolio listing is not financingNO. Prior official
  competition conditions still prevent treating winning as guaranteed capital.
- Arini: corrected researcher prompt founder names to AbdulJamjoom/RamiRustom,
  corroborated on YC/company site. The mistaken deTrogoff names were in a prompt,
  not a dataset; no identity/funding row changed.
- [Hatchet's own November9,2026 announcement](https://hatchet.run/announcement/hatchet-v2)
  reports USD5.7M seed. That public-disclosure day is AFTER the endpoint. Its
  execution date is not stated, so do not assume either pre- or post-endpoint
  execution. [January13 founder activity](https://hatchet.run/blog/two-years-open-source)
  is an operating claim, not financing and not an authenticated archive.
- Relari's new SID announcement lead is accompanied by secondary reporting of
  deals made in late2023/early2024. It needs primary timing review. No average
  USD300K ticket substituted for its amount; no new financing row here.
- Six fixed public investment-bank digest URLs: five200 bodies and one404.
  All four substring hits were rejected: Abel inside Labels, Dime inside
  dimensionally, and Lantern as the investor TwoLanterns. This route did not
  add financing coverage and was not scaled into a general crawl.
- New legal-name search phrases ViennaHypertext(AquaVoice) and Bloit(Sonia)
  were queried via two free/keyless SEC full-text requests. Both200 with0 hits.
  No-hit is not no-financing. The legal names were government-indexed/developer
  or provider leads, not automatically accepted source-profile mappings.
- Other bounded exploratory query families (Stacksync,AquaVoice,Firebender,
  Tracecat,Sonia,kater.ai,PromptArmor,nCompass,Quivr,Superagent,Clarum,Aidy)
  did not yield an adopted new in-window event this pass. Several searches were
  inconclusive/name-colliding; none was called an exhaustive company history.

## Engineering, verification and next exact task

Separate commit8a203ac fixed reproducibility checks that overwrote tracked
candidate outputs and compared Git checkout line endings to generated bytes.
The builder now accepts --output-dir; tests compare two real temporary builds
byte-for-byte, parsed tables with the committed snapshot, actual output hashes,
and unchanged committed bytes. Exact input hashes retain raw-byte semantics;
no cross-platform byte-equivalence claim is made.

The new reviewed event is in public_primary_events_batch3.json and read by the
builder. Existing frozen FundingYv1/results/verified/data/processed are unchanged.
145 funding tests ran:143passed,2skipped for missing optional RecentFunding
cache,0failed. Added real-source regression: only one MagicHour event, June5,
no invented amount/instrument, disclosureYES and transactionUNKNOWN. Independent
offline checkpoint validation confirms exactly one changed company and the
94/12/11/95 cross-tab. The old six cache-sensitive failures in another checkout
are NOT claimed repaired. Research claim verification is source review; tests
check implementation/accounting, not the real-world truth of a webpage.

Reproduce:

    python -W ignore::ResourceWarning -m unittest discover -s src/funding/tests -q
    python experiments/y90_feasibility/validate_night.py

Next Exact Task: targeted execution/date confirmation for Upsolve and Yarn;
review genuinely new company/investor histories or an authorized independent
export for unresolved cases. For actual occurrence, primary closing statements
or bounded date intervals can in principle be evidence; FormD is the current
implemented transaction source, not the only possible authoritative source in
research. Do not silently infer close dates from announcements, assign UNKNOWN
as0, treat website death as a financing negative, or repeatedly scale low-yield
query loops. Contact drafts remain UNSENT; no outbound messages were authorized
by this continued-search instruction. No new model evaluation or Y-policy freeze.
