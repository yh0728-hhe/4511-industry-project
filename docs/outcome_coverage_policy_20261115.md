# Outcome coverage includes reviewed shutdowns

User clarification: if company shutdown is established,its investment-outcome information iscovered even iffinancing remainsunknown. Activeoruncertaincompanies withunknownfunding remainuncovered. Fundingandstatusareseparatecolumns,notforcedintoonefundingnegative.

## Formula and result

Outcome coverage=uniquecompanieswith(financingobserved OR reviewedcompanyshutdown OR establishedJeff-rulepresumeddeath)/240.

- Financing:122/240=50.83%.
- Alreadyreviewedcompanyshutdownsbeforestatusendpoint:2 (DGIApparel,Engines/formerParasale).
- BothcurrentlyhavefundingUNKNOWN;nooverlapwith122.
- EstablishedJeffone-year/two-yearpresumeddeath cases inreviewedstatusinput:0.
- **Outcome covered124/240=51.67%;116remainingunresolved.**

Thetwoaddedcompanieshadreviewedfirst-partyshutdownstatementsbyMarch2026. DGIstatementwasreconstructedfromarchivedHTMLanditsreferencedarchivedJSwithlatestevidencedinputMarch8,2026;EnginesstatementhasMarch12,2026replay. Theseproveastatedshutdownbyendpoint,notexactlegalcessationday.

## Jeff rule and status endpoint

One-yearno-websiteupdate/two-yearno-publicinformationmayestablishPROJECT_HEURISTIC_PRESUMED_DEADunderprojectpolicyandthencountascovered. Thisdoesnotrequirelegal dissolution,andremainsdistinguishablefromexplicitshutdownnotice. No-updateintervalandsearchedscope mustactuallybeestablished;onefailedrequest,oldcopyright,oroneoldWaybackcaptureisnotayearofobservations. Do notconvertmissingwebsitecoverageintoabsenceofactivity.

StatushistoricalendpointremainsApril4,2026perexistingstatusprotocol. NonSECfinancingdisclosuregraceextendsJuly4,2026peruserdecision;currentNovemberwebsiteobservationsareseparate. Source-specificdatebasisismadevisible. Acquisitionaloneisretainedseparatelyandnotnewlycountedasdeath/coveredunderthisspecificuserchange;acquisitionoutcomepolicycanbeaddedseparately.

## Two companies user highlighted

MAIHEM:maihem.comredirectstoTektonDynamics;currentofficialsitehasSept14/15andOct13,2026announcementsandhiring. Thiscontradictscurrentone-yearwebsite-silenceassumption;doesnotprovehistoricalApriloperationbyitself.
Tatara:currentdomainfetchfailed. Oldfreshnesstablemarked767daysstale,butonlyonesnapshot(2024-02-27)wasavailable. Thatcomputednumberdoesnotproveanunchangedsiteforayear. Remainsastatus-reviewcandidate,noconfirmed/ruledeadlabelyet.

## Validation

6newtestscoverclosedcompanywithunknownfundingcountedwithoutfundingnegative,uniondeduplication,active/inactive/acquireddirectoryproxiesnotautomaticcoverage,postendpointclosureexcluded,approvedJeffrulecountedseparately,andcohortmismatchrejection. Outputrebuildbyte-identical. Fundingtableunchanged. No paidAPIcalls.

Reproduce:python -m src.outcome_tracking.build_outcome_coverage
Output:results/candidates/outcome_coverage_v1/
NextExactTask:prioritizesurvivalverificationon116unresolvedoutcomerowsusingdirectshutdown,pivot/aliasanddatedactivity/archives. Keepstrictfinancingcoverageandresearchoutcomecoveragebothvisible. Do notresubmitalreadycoveredclosuresasfundingmissingcases.

## Default reporting metric (user instruction)

Lead future progress reports with composite outcome coverage (currently124/24051.67%),not funding-onlycoverage. Funding-only122/24050.83% remains separately visible when useful. Refer to116 outcome-unresolved companies,not118funding-unknown,when assigning supplementary outcome work.

## User-supplied provider screenshots

Reviewed exact-entity provider business-cessation records with an explicit pre-endpoint date may count as a supplementary observed outcome. Keep REVIEWED_PROVIDER_OUT_OF_BUSINESS separate from first-party COMPANY_SHUTDOWN_DECLARATION and JEFF_RULE_PRESUMED_DEAD. Do not describe a provider status as a legal certificate. Missing amounts remain unknown; duplicate screenshots/events are not additional companies. Explicit operational-continuity conflicts remain flagged and cannot be silently resolved by a status badge. Airfront is covered through its dated angel financing;its provider closure badge does not independently resolve the CopperHealth continuity question.

## Accelerator/Incubator deal rows (user rule, 2026-11-15)

| Record | Treatment |
|---|---|
| Explicit cash investment, SAFE, convertible note or equity, dated inside the window | Counts as Funding Y; deal type Accelerator/Incubator is kept as the type |
| Only admission to an accelerator, programme participation or mentoring | Not financing |
| Explicit grant, prize or cloud credits | Listed as a separate support type; not investment financing under the current rule |
| Accelerator/Incubator label only, no statement of funds | Pending verification; not counted directly |

Rows dated 2024-01-01 on the PitchBook profiles are the YC batch itself, before the window.
