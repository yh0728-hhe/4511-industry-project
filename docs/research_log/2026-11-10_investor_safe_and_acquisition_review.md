# Follow-up: investor SAFE, deduplicated disclosure and dated acquisitions

November10,2026 daytime continuation, private branch only. Six bounded Claude
subscription calls completed; last queue finished16:16UTC. The17:00UTC shared
deadline was not extended. Root selected and independently verified source
claims instead of accepting draft labels. No paid API, credentials changes,
outreach, team-repository writes, v2 freeze or model evaluation.

## Financing evidence

Aftercare/Kontractify: root read the May10,2024
[original report](https://www.techinside.com/kontractify-startershubdan-150-bin-dolar-yatirim-aldi)
and visually checked original investor KAP reports
[2024H1](https://kap.org.tr/en/api/file/download/4028328c919f164b01921011258b0f53)
page27 and [2025Q1](https://kap.org.tr/en/api/file/download/4028328d96289e8b0196873feab864bb)
page28. The founders/product match; Aftercare's own terms explicitly identify
KontractifyInc. USD150000 is Hub GSYO/StartersHub's SAFE investment inApril2024,
not a total round. USD15M is a valuation cap and1% hypothetical on conversion,
not current priced valuation/ownership. April spans the decision boundary;
May10 is disclosure, not closing. Total-round money field stays blank.

The KAP HTTP body wraps a primitive PDF byte array. Length and PDF header were
verified before extracting the bytes; no Java object was deserialized/executed.
Both relevant PDF pages were rendered and visually read. PDF creation metadata
was not treated as a publication timestamp. Selected facts/hashes are saved in
aftercare_safe_review.json; original documents remain local outside Git.

Infinity: root read [EconomicTimes December10,2024](https://economictimes.indiatimes.com/tech/funding/business-banking-platform-infinity-secures-maiden-funding-from-y-combinator-and-others/articleshow/116166893.cms)
and [YourStory February6,2025](https://yourstory.com/2025/02/exclusive-y-combinator-cross-border-payments-fintech-startup-infinity-bags-pre-seed-funding).
The original reports and YC identify the same Choraria founders and cross-border
banking product. USD1.9M with matching institutional syndicate is conservatively
ONE reported round. YC's February5 card differs from YourStory's February6 body;
use the original publication, not a news-card date. No first-disclosure-ever or
exact closing claim. Earlier provider last-funding April3,2024 remains
unreconciled because the underlying amount/investors are unavailable here;
it is neither dismissed as a placeholder nor asserted to be a separate round.
This addition answers public disclosure only; transaction remains UNKNOWN.

Together with the already committed Yondu archive, daytime disclosure evidence
increases97->100/240 (41.67%). SEC first-sale12, overlap11, either101/240
(42.08%, descriptive only), neither139,174 event rows, no-event subset110.
No verified financing negatives. These percentages do not describe complete
financing histories or prove actual post-cutoff incremental capital.

## Supplementary outcome improvements

BrowserBuddy: original Exa founder post's matching JSON-LD SocialMediaPosting
has publication March27,2026 and names the acquired company/founders. No social
ID-derived timestamp or relative-date inference. Acquirer Exa, deal terms and
exact closing unknown. Publication metadata is not an archived availability proof.

Speck: raw original-domain homepage replay April2,2026 carries the acquisition
declaration, matching Memento-Datetime. This is an available-by upper bound;
actual first announcement date and buyer remain blank. An earlier contact-page
capture's silence is not a homepage lower bound. Quary's existing Tobiko
acquisition is corroborated in a December14,2025 raw replay of the acquirer's
January15,2025 article. Three reviewed acquisitions by cutoff, not three deaths.

Quantic/crmCopilot: same YC numeric company ID and founders establish the current
rename; new domain404 does not establish death. Aedilic's own YC launch names
GPUDeploy; product now redirects to Tesseracted, but this does not establish
corporate ownership/continuity. UK Tyrus dissolution is only a founder-linked
Miden entity lead: mismatching business classification and operating entity
link remain unresolved, so no issuer-death label was admitted.

Directory status still228/240=95% proxy coverage, not independently verified
historical operation. Two pre-cutoff company shutdown declarations retained.
21 website URLs have only two actual local check dates; third-day checks need
a later date. No silence-based death or financing negative was fabricated.

## Correctness, failures and reproducibility

Removed the unsupported claim that65 April3 provider dates prove batch-entry
conventions. Date concentration raises a review question; it does not prove
placeholders or any individual date false. Greenboard/Octolane remain held.
Rejected Claude's calendar error that April3 follows April5, its missed known
BrowserBuddy buyer, and identity claims based only on similar German backgrounds.
Worker searches are leads; only reviewed facts affect outputs.

New occurrence review exports four explicit interval claims, keeping source
month/year precision. Retell and Yondu have wholly in-window issuer-reported
occurrence months; CoCrafter's investment year is in-window but issuance scope
held; Aftercare's April month crosses the boundary. This is a review view,
not a silent rewrite of the SEC-confirmed dimension or a new approved endpoint.

Commands: build_multisource_y.py; audit_no_funding_survival.py (offline, no
--collect); build_supplementary_status.py; build_primary_occurrence_review.py;
unittest discovery in src/funding/tests and src/outcome_tracking.
Funding177 tests:175 passed,2 optional private-cache skips. Status/access23
passed. Byte reproducibility checked for candidate JSON/CSV files. No frozen
Funding Y v1 or results/verified changes. All raw HTML/PDF/model transcripts
remain excluded; selected source facts, URLs and hashes make review reproducible.

Next: targeted original-source work for110 no-event companies, cumulative/new
round reconciliation for Sonia/Quivr/CoCrafter, and a genuine third-day website
check. Neither no result nor website failure establishes fundingNO. No active
background worker is claimed after this finite queue and review handoff.
