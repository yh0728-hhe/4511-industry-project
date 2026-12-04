# Government capital: verified supplementary facts, separate scope

These facts do not silently redefine the main follow-on-financing outcome.
Whether grants belong in Jeff's endpoint remains a scope decision. They are not
equity rounds, and an agency award/obligation is not proof of cash disbursement.

## SynsoryBio

NSF [award 2404668](https://api.nsf.gov/services/v1/awards/2404668.json)
records USD275,000 obligated to SYNSORYBIO, INC. Award date July11,2024;
project start July15,2024. These dates must remain distinct. SBA's
[award page](https://www.sbir.gov/awards/208245) independently identifies the
same project. Its older scheduled end differs from the current NSF end date;
neither end date is treated as a financing event.

## Velorum Therapeutics

NIH RePORTER application [11066672](https://reporter.nih.gov/project-details/11066672)
records USD772,293, award notice June3,2025, project1R44CA291444-01A1.
Identity was reviewed through the exact legal company name, the project
investigator Richard Edward Showalter and the heme-sequestering oncology
technology. The company's [team](https://www.velorumtx.com/about) names
Richard Showalter, and its [pipeline](https://www.velorumtx.com/pipeline)
describes the matching technology. Address differences alone did not settle
identity; the personnel and technology cross-check did.

Continuation [11345350](https://reporter.nih.gov/project-details/11345350),
5R44CA291444-02, has USD1,258,345 and notice August6,2026, OUTSIDE the window.
Both records carry the original June3,2025 project start. Using that shared
start date would incorrectly move the continuation award inside the window.
Do not sum both awards as in-window capital.

## Reproduction and scope

Run from the repository root:

```powershell
python src/funding/build_government_capital_ledger.py --output results/candidates/government_capital_review_v1/award_ledger.csv
python -m unittest discover -s src/funding/tests -p test_government_capital_ledger.py -v
```

The separate ledger has three award records, two with in-window notices.
It writes no main-Y output and assigns no financing negative. Regression checks
reject duplicate NIH application IDs, unknown organization identities, and
substitution of project-start dates when award notices are missing.

The NIH query searched eight named organizations for fiscal2023–2026 and
returned two records without pagination truncation. This is a bounded agency
search, not complete financing-history coverage. Seven founder/legal-name SEC
FormD searches returned no hits; that result also assigns no negative.

No paid API calls, keys, purchases or external messages were used. Only selected
public agency fields and professional identity facts are retained; no PI contact
details or full source-page copies are committed.
