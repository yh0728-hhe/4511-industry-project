# Offline Common Crawl record verification

`verify_commoncrawl_record` prepares a strict-subset body check for a future
independently retrieved Common Crawl record. It performs no HTTP, model calls,
file writes, proof-ledger registration or default workflow configuration change.
At the initial November27 checkpoint, only invented records were available.
The November28 independent cloud acquisitions and local reviews are recorded
below; this is not a general compatibility or business-claim result.

The trusted caller must independently acquire the index and exact archive range
via HTTPS. The verifier revalidates the untrusted capture pointer, checks the
anchored company domain, HTTP206 response URL, byte count and Content-Range, and
bounds gzip decompression. It requires one complete gzip member and one complete
unsegmented WARC response; record type, target URI, record date and content length
must agree. The block SHA1 and payload SHA1 are checked separately and the latter
must match the index. SHA256 identifiers are retained for compressed record,
whole decoded record, HTML and extracted text. SHA1 consistency is not a claim
of collision-resistant authentication.

Only nonchunked, identity-encoded UTF8/ASCII HTML is supported. Redirects,
segmented/truncated/revisit records, unsupported encoding, duplicate critical
headers, extra gzip members and excessive text remain held. The existing static
HTML extraction/headline parser is reused, requiring the declared company name
in a headline. This does not independently establish legal domain ownership or
business claim truth. CSS-computed visibility and JavaScript are not supported.
The WARC date can be subsecond and must agree with the index second while still
falling within the exact project cutoff.

Successful checks return a SourceCandidate, VerifiedRecord and metadata receipt;
they do not register these automatically. The candidate URL is the original
page locator, not newly fetched current text. The archive data URI, exact Range,
record ID and hashes in the receipt must be preserved for source reconstruction.
A source record passing the temporal gateway still cannot release INVEST/PASS
without the separate source-bound claim review. Both decisions were tested and
held as MORE_DILIGENCE / NOT_REVIEWED even after a synthetic archive passed.

This intentionally conservative implementation follows the
[WARC format specification](https://iipc.github.io/warc-specifications/specifications/warc-format/warc-1.1/)
and [Common Crawl index metadata](https://www.commoncrawl.org/cdxj-index).
It is not a general WARC reader, a replacement for warcio, an activated archive
provider, or a compatibility result on real Common Crawl responses. A general
reader should be evaluated separately if unsupported records become available.
No optional dependency was installed or package code executed.

Fourteen focused offline regressions passed. Full private readiness passed all
six stages:1,165tests,1,162passed,3skipped. This is engineering evidence only.
One initial fixture formatting error was corrected without relaxing production
response parsing; all source probes and their failures remain unchanged.
See `data/metadata/workflow_20261121/commoncrawl_record_validation_20261127.json`.

## Saved-body operator entry point (November 27)

`PYTHONPATH=src python scripts/experiments/inspect_archive_bundle.py --manifest PRIVATE/manifest.json --index PRIVATE/index.jsonl --body PRIVATE/record.gz --output-dir results/scratch/NEW`

PowerShell sets `$env:PYTHONPATH='src'` before the Python command. Use a fresh
private output directory; the command refuses to overwrite earlier results.
It performs no HTTP/model calls and does not retry a previous acquisition.
Input files must be privately preserved from an independently audited acquisition.
The manifest has exactly these fields:

```json
{
  "company": {"company_id": "DECLARED_ID", "name": "Declared Name", "domain": "declared-domain.com"},
  "as_of": "2024-04-04T23:59:59Z",
  "collection": "CC-MAIN-2024-10",
  "original_url": "https://declared-domain.com/",
  "capture_timestamp": "YYYYMMDDhhmmss",
  "response_status": 206,
  "response_url": "https://data.commoncrawl.org/EXACT_INDEX_FILENAME",
  "response_headers": {"Content-Length": "EXACT_BYTE_LENGTH", "Content-Range": "bytes START-END/TOTAL"},
  "acquisition_note": "Actual acquisition method, time, attempt count, and limitations."
}
```

These are placeholders, not an executable target or verified receipt. Supply the
unaltered JSONL index and compressed range body. All three inputs are bounded
and hashed. Duplicate/unknown manifest fields, changed bytes, ambiguous capture
selection and existing output directories fail without replacing earlier data.
Output is only `integrity_receipt.json` plus `text_preview.txt`. Even a passing
bundle remains `INTEGRITY_CHECKED_ACQUISITION_REVIEW_PENDING`: transport is not
independently authenticated, ledger registration is forbidden, and model input
is not released. No serialized trusted ledger record is exported. This prevents
self-reported HTTP metadata from automatically becoming trusted evidence.
Raw publisher text stays private/ignored; share only code and metadata approved
for the team repository. Four additional invented-bundle regressions exercise
successful holding, corruption, duplicate/extra fields, oversized input, and
preservation of existing outputs. No real archive body was acquired this phase.


## November28 real records

Two fixed, previously indexed public record ranges were obtained independently
on existing private GitHub runners, one request each. Local original requests
remain sealed as failures. Both artifact ZIPs were downloaded privately and
matched the GitHub API SHA256; selected index fields matched the original saved
local HTTPS index data. Checkout commit/run provenance and original capture
pointers were checked. This finite job neither awakens an AI nor creates a
schedule; artifacts are private and retained for one day, with local E-drive
copies preserved. No secret or model was needed for acquisition.

AgentHub: March2,2024 record bytes/digests/date passed, but only44visible navigation
characters and no company headline were available. The existing identity gate
correctly held it; no rule was relaxed. Danswer: February27,2024 record passed
all unchanged strict-subset checks locally and in the runner, yielding1514chars
and the same source/text hashes. This is source provenance, not independent legal
ownership or verification of the company's marketing claims. No Y label changed.

The first existing preliminary analyst invocation on Danswer made1CLI attempt
and stopped at the60second process cap with no result; it was not retried or
reported as end-to-end success. A separate constant-only structured-output
probe succeeded in4.143seconds. It shows the installed CLI supports the feature,
not the reason the larger analysis timed out or the accuracy of that analysis.
The generic code-generation task also timed out while emitting client-estimated
thinking events; these are not authenticated billing or account remaining quota.

## Single-headline identity hardening

A later offline adversarial review reproduced three false-binding forms: a company name assembled across separate title/h1 elements, a company-name substring embedded in a Unicode/underscore word, and malformed nested headline elements that joined separate names. WARC and publisher paths now require a whole phrase in one nonnested eligible title or h1, using the same Unicode-aware phrase matcher. Normal inline span/em markup inside a single headline remains allowed. The WARC receipt records `whole_phrase_in_single_non_nested_title_or_h1_v1`.

Five new regression methods reproduce these failures and check the positive inline-markup case. Final focused archive/bundle/publisher/index checks:62passed. The unchanged saved real AgentHub record remains held; Danswer revalidates with the same source/fact/text hashes. Original cloud receipts and earlier offline reviews remain preserved; the new receipt field and verifier hashes distinguish the strengthened implementation. No extra source request, model, persisted ledger or Y change was required for this hardening. It does not certify legal ownership or claim truth, and deliberately unsupported malformed HTML stays unknown.
