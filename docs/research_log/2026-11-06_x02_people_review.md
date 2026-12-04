# X-02: offline Historical X personnel role/date review — 2026-11-06

Input commit:85f8b5a241d0d74b10b48bc4529fff62861e199d.
Private branch:data/y01-unified. No API/model calls, credential reads or
team-repo changes. Original exports, Historical X packets, unified Y and
frozen funding releases unchanged. No backtest executed.

## Result
314 input role records retained in role_audit.csv.275conditionally eligible
role records in eligible_people.csv,39excluded/quarantined.240company rows
in company_features.csv;144companies with at least one candidate person,
115with at least one candidate founder title. These are registry-record
counts, not measured headcount or proof of employment at the cutoff.
Reason counts overlap:30non-operating job_type,9external/mixed role titles,
25operating-title/job_type contradictions,7start intervals cross cutoff.
The27board_member records include25operating/founder-title conflicts; they
are quarantined with their original titles, not asserted to be non-founders.

## Time discipline and material limitation
Cutoff2024-04-04inclusive. A month/year date is expanded to the full possible
calendar interval. Only upper_bound<=cutoff passes the start-date gate.
An April2024month placeholder and a2024year placeholder do not pass. Exact
2024-04-04 does pass. Unknown precision, invalid dates and future dates do not.
Prior-year/month dates wholly before cutoff may pass conditionally; do not
pretend they are exact dates. Upstream cutoff flags are not trusted alone.

The existing exporter filtered ended_on from raw responses but DID NOT export
it or its precision. This worktree has no jobs raw cache. Therefore this
review cannot independently recheck whether a role had ended by cutoff.
Every role has tenure_at_cutoff_verified=UNKNOWN_END_DATE_NOT_EXPORTED and
model_ready=NO. Aggregated people_at_cutoff_verified remains BLANK.
The exporter also flattened prior jobs into organisation names without dates
or titles. Repeat-founder/prior-experience model features are withheld, not
set to NO/0. Original claims remain visible in audit only. Raw job dates must
be recovered and validated before those features can be safely admitted.
Candidate counts use unique person IDs, not a count of multiple roles. A
company with0admitted registry records is not a company with0employees.
Current source records stay RETROSPECTIVELY_RECORDED, not historical captures.

## Reproduce and verification
python src/historical_x/review_crunchbase_people.py
python -m unittest discover -s src/historical_x/tests -p test_people_review.py -v
10new meaningful regressions PASS: calendar precision crossing, exact cutoff,
prior month/year intervals, invalid/missing/future dates, external-title
misclassification, board/founder conflict, identity mismatch, distinct people,
missingness, audit retention and byte-identical repeated builds.
python -m unittest discover -s src/historical_x/tests -q
56tests PASS,0skips. git diff --check PASS. Manifest contains reviewed input
commit and input/output hashes; inputs compared to Git content before build.

## Next Exact Task
Locate existing raw Crunchbase jobs cache without new network calls. Re-export
started_on AND ended_on with precision, source/job/person/org IDs and dated
prior roles. Recompute strict employment intervals and repeat-founder evidence.
If cache is unavailable, report that specific gap before planning a bounded
new data request. This task stops at X-02; no collection started.
