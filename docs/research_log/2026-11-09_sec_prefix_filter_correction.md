# SEC browse prefix correction: six DRS records were never Form D notices

Earlier summaries described six404s as missing FormD documents, and one
suggested scanned images. That explanation was not supported. All six belong
to CIK0002026353, Aether Holdings, Inc., an unrelated filer considered through
the Aether alias of cohort Feldy. Cached filing metadata identifies their types
as DRS, DRS/A or DRSLTR, not D or D/A.

The [SEC filing index](https://www.sec.gov/Archives/edgar/data/2026353/0001493152-24-025619-index.htm)
for accession0001493152-24-025619 explicitly identifies a draft registration
statement and filename1.htm. A missing primary_doc.xml there is unsurprising;
it is not an unreadable FormD. No OCR or replacement financing event is needed.

## Changes

- Exact FormD type allowlist: D and D/A. EDGAR browse type=D prefix matches
  must not admit DRS, DRS/A, DRSLTR or other D-prefixed forms.
- Future filing enumeration preserves non-FormD exclusions separately instead
  of queuing them for notice retrieval.
- Classifier consults the original filing-type metadata before grading a
  historical candidate. Six original attempts remain preserved in raw metadata;
  their disposition moves from missing notice to excluded filing type.
- New sec_form_d_excluded_types.csv contains all six accession/type records.
  sec_form_d_unretrieved.csv now has only its header. This does not assert that
  all relevant cohort FormD documents were discovered or that EDGAR is complete.
- Main manifest now hashes the filing-type metadata and exclusion table.

577 graded company-notice associations, identity verdicts and22 admitted
company/SPV notices are unchanged. All240 main company-label records and170
event rows are unchanged; only provenance hashes change in the main manifest.
Disclosure96, issuer-first-sale12, overlap11 and financing negatives0 remain.

160 funding tests:158passed,2optional-cache skips. Three new controls cover
exact type matching, the real Aether DRS/DRSLTR browse response, and preservation
of all six historical exclusions. No new SEC sweep, paid API, credential or
private-source redistribution. Remaining truncated searches, undiscovered legal
aliases and incomplete public histories remain limitations.

Separate current observations preserve Retell's explicit May2024 raising month
and CoCrafter's investor-reported2025 investment year. Neither is rejected just
for lacking an exact day; neither is silently promoted to SEC first-sale proof.
