# Survival check for 117 companies with no observed window financing

User requested checking whether the no-funding companies are dead, including
Jeff's project rules: one year without website updates or two years without
information. Funding absence is not itself death evidence. This is an independent
survival audit; no financing labels or frozen datasets are changed.

## Scope and actual work

Funding input: private branch data/y01-unified, commit 384eac9. Select exactly
117 rows with UNKNOWN_NO_PUBLIC_EVENT_RETURNED. The 13 boundary-date cases,
6 conflict-held cases and other financing groups are not silently added.
Historical evaluation endpoint remains April 4, 2026. The current observations
were collected November 7, 2026 local time (November 8 UTC); today-only status
must not be backdated into the historical outcome.

Performed one public YC page check and one public company website check per
target: 234 observations, 4 concurrent workers, 12-second request timeout,
no automatic retry, no paid API or model call. Existing results are cached so
offline output builds make no network requests. Raw HTML stays ignored; selected
status/URL/hash/access metadata is committed. 21 website requests failed; these
are access failures, not deaths. HTTP 200 is also not proof of ongoing business.

Existing historical outcome table reports 94 Active, 15 Inactive, 6 UNCERTAIN
and 2 UNKNOWN. These are inherited directory/snapshot classifications, not
117 independently verified operations and not ground-truth shutdown dates.
The old website freshness export is carried as archive leads only: last capture
is not last business activity or proof that a site never changed between captures.

The fresh YC company objects report 87 Active, 22 Inactive, 7 Acquired, and
1 page yielded no usable status. Extraction is restricted to the page's own
company object, not related companies. These are CURRENT directory observations.
Active requires dated activity corroboration before an inactivity rule can be
rejected historically. Inactive requires closure/acquisition/pivot review.

## Reviewed findings

* Quary: YC Inactive is misleading if read as failure death. Tobiko's own
  January 15, 2025 announcement confirms acquiring Quary and names Ben King.
  Classify separately as acquisition; financial return and exact close date
  unknown. <https://www.tobikodata.com/blog/tobiko-acquires-quary>
* DGI Apparel: indexed rendering of its own site explicitly announces winding
  down operations. Raw HTML is a JavaScript shell. No dated closure notice
  was established; do not claim a shutdown date before April 4 from that alone.
  <https://www.dgiapparel.com/>
* Thorntale: own homepage and CTO-authored article announce the presentation
  product shutting down. The article URL is dated December 11, 2025. This is
  product closure, not proof of legal company dissolution. Retrospective current
  page, not an authenticated historical archived capture.
  <https://www.thorntale.com/blog/2025-12-11-thorntale-presentations-shutting-down/>
* Abel: old legal-workflow startup domain now describes UK finance-app reviews.
  Website accessibility or fresh dates cannot establish identity or continued
  operation of the original startup. Domain reuse versus pivot remains unverified.
  <https://www.tryabel.com/about/>

After these reviews, the triage has 87 directory-active, 18 directory-inactive
without shutdown confirmation, 1 inactive with domain mismatch, 7 directory-
acquired plus 1 directly corroborated acquisition, 1 wind-down notice with date
unknown, 1 product-shutdown announcement and 1 undetermined = 117.
Do not add the acquisition group to death or infer acquisition returns.

## Jeff-rule implementation and limitations

Output separates Jeff's presumed-dead heuristic from explicit closure and
directory status. The one-year website rule needs identity-verified content
comparisons spanning at least a calendar year through the evaluation endpoint.
The two-year information rule needs a dated last observation and an explicit
review of search coverage. No-hit searches, missing archive captures, page
copyright, Last-Modified headers or a single old blog entry do not alone satisfy
either condition. Acquisition/pivot and newer contrary activity must be checked.
The thresholds are authorized project heuristics, not legal dissolution claims.

**Neither Jeff rule has yet been established for a company by this first pass.**
This does not mean zero deaths; it means the silence intervals are not yet
substantiated. Do not describe this as a completed 117-company news/Wayback
audit. The seven current YC acquisitions lack independently verified dates here.

## Reproduction and checks

```powershell
python src/outcome_tracking/audit_no_funding_survival.py
python -m unittest discover -s src/outcome_tracking -p test_no_funding_survival.py
```

The first command uses committed parsed observations and reviews offline;
`--collect` is optional for collection and skips already recorded observations.
Seven tests cover missingness, no backdating, explicit acquisition override,
reviewed absence coverage, identity/endpoint comparison, company-only parsing,
and phrase detection as a lead rather than automatic shutdown classification.
Repeated builds produce identical output hashes. Financing outputs unchanged.

## Next exact task

Work the 19 remaining YC-inactive/domain-mismatch leads and the undetermined
Skygaze first; establish dated first-party closures or acquisitions. For the
87 directory-active companies verify dated product/blog/changelog/founder/news
activity rather than treating YC status as enough. Inspect archived content
comparisons before applying a one-year no-update rule. Establish historical
versus current rule outcomes separately. Preserve search failures and uncertainty,
and retain all funding labels unchanged. This checkpoint starts, rather than
finishes, the full temporal survival investigation.
