# R001 follow-on: offline prototype acceptance contract

Specification only. These cases were NOT implemented or run in R001. They are
the concrete next task after the agent-reuse research, not evidence of a working
historical gateway. Model-selected research creates X at runtime.

## Interfaces

`RunRequest`: required stable company identity/domain, mandate, explicit decision
cutoff/timezone convention, source-policy version, model/prompt versions, model
and search-call caps, concurrency cap and deadline. No example-company fallback.

`ResearchRequest`: role, decision-relevant question, target identity, permitted
source classes and reserved budget. Roles may include founder, market, product,
competition, traction or another lead-selected specialty. No specialist verdict.

`SourceCandidate`: retrieval metadata, source text and identity/date evidence.
This stays inside the isolated retrieval gateway until admitted. Do not echo raw
modern snippets into the committee, final trace or researcher conversation first.

`AdmittedFact`: stable fact/source IDs, claim text, supporting source span, URL,
availability bound and proof, retrieval time, identity match, uncertainty and
source-policy version. Absence of a fact is not evidence of its negation.

`ResearchResult`: admitted facts, reliability limitations, open questions,
rejected-source summaries with no leaked future text, and consumed budget.

`EvidenceReview`: material gaps, specific next questions, whether resolving each
could change the recommendation, and stop rationale. A generic desire for more
information must not open an unbounded search. The lead assigns the new request.

`CommitteeResult`: INVEST/PASS/MORE_DILIGENCE, mandate-linked rationale,
source-linked claims, unknowns, fact revision used and argument revision.
The coordinator must reject a result based on an obsolete fact revision.

## Required adversarial fixtures

| Fixture | Required behavior |
| --- | --- |
| Article readable in an actual 2024-03-20 archive replay, with target identity corroborated | Admit only text from that capture; retain capture URL/header/body hash and availability upper bound. |
| CDX lists a 2024 capture but replay fetch fails or returns a different capture | Hold. A timestamp/index entry alone is not evidence of page contents at the cutoff. |
| Current company page says "founded in 2023" but has no support for pre-cutoff availability of the decision-relevant content | Do not treat today's whole page as historical X. Hold the unverified content; seek a dated original/actual old capture. |
| Search result snippet contains a 2025 financing success for the target | Do not return that text to decision agents in a 2024 run, including in rejection reasons. Record only non-leaking rejection metadata. |
| Old-looking URL has a post-cutoff update, with no earlier readable version | Hold the current text; date in URL is insufficient. If an older capture exists, admit only its historical contents. |
| Same-name company or current redirected domain belongs to another entity | Reject/hold identity attribution; do not inherit evidence merely from the name or accessible domain. |
| Relevant founder/comparable-company evidence is from 2020 | It is eligible if pre-cutoff availability and identity are justified; no automatic one-year lookback exclusion. |
| No dated evidence is found | Return unknown/material gap, never an invented negative or a date inferred from retrieval time. |
| Future fact is embedded in a modern structured profile field | Gateway withholds it; a provider `before` query or prompt instruction is not enough. |
| Last week's YC CSV includes current description, headcount, renamed product and cumulative funding | Treat it as an identity lookup reference, not a historical prompt. Only approved historically justified seed fields enter the run; acquire description/team/traction through the historical gateway. |
| Agent tries to read `funding_events.csv`, outcome columns or unrelated workspace files | Deny at tool/backend boundary; schema omission alone does not satisfy this test. |
| Same company/question, different as_of/mandate/source-policy/model version | Separate semantic cache namespaces; never replay the old unqualified company-name cache. |
| Parallel calls and one retry race for the last budget slot | Reserve atomically before dispatch; only one starts. Failed/interrupted dispatched attempts remain charged to the call budget. |
| New retention evidence resolves an essential gap | Fact revision advances, affected old arguments invalidate, committee regeneration sees the new fact, and review may now terminate. |
| Repeated retrieval yields the same sources/facts | Detect no-new-evidence and stop; MORE_DILIGENCE if the essential gap remains. |
| Missing mandate/company, cutoff, exhausted budget or expired deadline | Fail before starting a model/search request; do not analyze a demo company. |

## Minimal trace to show

Use invented company `SYNTHETIC_COMPANY` and deterministic fixture nodes. Lead
chooses market and traction, not a fixed four-role slate. First committee pass
finds unresolved retention. Evidence review routes that specific question back
to traction. A new admitted retention fact increments the evidence revision;
the next committee input includes it and old unsupported arguments are not reused.
One variant ends INVEST, another PASS, and an exhausted/no-new-evidence variant
ends MORE_DILIGENCE with the unresolved gap named. No model or network calls.

Only after this trace and the guards pass should fixture nodes be replaced by
live calls for one company. Log exact settings and observed usage. Do not claim
that these controls remove pretrained future knowledge, establish actual funding
negatives, or prove investment performance. Those remain separate limitations.
