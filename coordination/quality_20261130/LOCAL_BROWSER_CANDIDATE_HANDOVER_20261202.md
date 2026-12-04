# Local browser candidate checkpoint

Candidate source commit796115f. The explicit job_web entrypoint is now available. It requires an operator allowlist, a new session root and existing-CLI approval; listing does not construct a service, look up/authenticate Claude, or submit research. Ctrl+C closes local transport and checks actual service drain. Unconfirmed cleanup is exit2, not a stopped claim.

## Actual checks

-9HTTP tests,6operator entrypoint tests,3bundle projection/determinism tests passed.
- Full offline suite1428run,0failures,0errors,2skipped.
- Existing installed headless Edge repeated all11synthetic interaction checks after transport shutdown changes; no page errors, browser/listener closed. No new real model or external source HTTP.
- A partial-body shutdown test initially failed at3.012seconds; buffered reads were still waiting after socket close. The body reader now uses an absolute deadline, bounded unbuffered receive and owner stop signal; the unchanged strict assertion passes. This is local transport testing, not hostile public-server certification.

## Candidate artifact and verification

E:/Chatgpt,codex/4511-project/deliverables/20261202-local-browser-candidate-001/local-browser-candidate.zip

SHA25682898660ecbeaafb8f431dd08d134733cf42f2ce0ae6f20fd425b79a33ff5ce8;273846bytes.105runtime/attribution files plus a projected three-column identity CSV and README. All107manifested files were rehashed. No scratch, private report, credential or company-levelYcolumn included. Runtime is private source, not a publicly publishable artifact by default.

A real second build from the same clean commit produced the identical archive SHA256. Canonical Git blob bytes are used rather than platform checkout line endings. The archive was extracted to a newE-drive process directory and imported from that directory with python-S, a minimal corrected Windows environment and the package's Python-socket guard.240identity rows,239selectable,1held; startup without approval rejected before creating the requested session. Both checks attempted no external network. Two preliminary verification attempts failed because the harness dropped Windows SYSTEMROOT; correcting the harness fixed them without changing any archive bytes.

Detailed receipt: local_browser_bundle_validation_20261202.json. The independent directory check is on the existing Windows/Python3.13development machine, not a clean second machine or live-account install. No browser service remains running. The package has not been sent to Jeff or the team and has not been deployed.

## Remaining gates

Quality remains NOT_PASSED. The current campaign stays charged24/48calls,7/8sourceHTTP, with no unfinished unit or violation. The72/20fresh-retest proposal is pending; these artifacts do not authorize new source gathering, new model calls, review of private reports or budget reset through another session. Old calibration and sealed runs remain immutable. Fresh Marr Labs/DryMerge sources and references, a newly frozen candidate, semantic audits and real endpoint execution are not done.

C01local source implementation is further along but actual approved provider execution is missing. C03account/remote-access arrangement is open. C04has a reproducible development candidate and local independent-directory check, not an accepted final install/release. D01-D06and Jeff trial/feedback are not passed. Operator guide is docs/workflow_automation_20261121/local_browser_operator.md. No slides or new paid API.
