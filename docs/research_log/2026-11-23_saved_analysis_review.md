# Offline saved-analysis review application

Codex added saved_analysis_review.py as CLI/integration around the Claude-built acceptance gate. It reads a trusted caller-owned saved plan and original proposal, verifies the plan fingerprint, creates the complete final review packet, and optionally applies supplied annotations. It never loads a model/credential client, makes network calls, edits the source run or overwrites an existing output directory. Review output must be outside the source run. Inputs are bounded JSON with duplicate keys/nonfinite constants rejected. Hashes establish consistency, not authenticity against an attacker recomputing them.

Default input is proposal.json. Legacy result.json requires explicit selection and must not be an already gated result. There is no fallback, replay or automatic annotation. Output labels whether review was merely supplied versus actually validated; a MORE_DILIGENCE proposal remains unknown rather than a negative label. Only final text is in scope; draft traces remain unreviewed.

Ten focused tests passed, including full/partial review, stale plan, original-file immutability, existing output refusal and explicit legacy handling. Applied read-only to the actual Hatchet saved original result: MORE_DILIGENCE / NO_SUBSTANTIVE_PROPOSAL, zero model/network calls. Its SHA256 matches the previously committed real-run receipt, not just a newly asserted unchanged flag. No reviewer annotation was supplied or fabricated. Full readiness saved-review-validation-001 passed620tests (617pass,3skip), snapshot/synthetic/plan-only checks. No Y/training/budget changes or sealed-run rewrite.

Usage from repository root:

```powershell
$env:PYTHONPATH='src'
python -m closed_loop.saved_analysis_review --run-dir <saved-run> --output-dir <new-separate-review-directory>
python -m closed_loop.saved_analysis_review --run-dir <saved-run> --review <review.json> --output-dir <another-new-review-directory>
```

Second command applies the complete source/run-bound review without repeating inference. A complete supplied review remains conditional judgment, not semantic truth or accuracy evidence. Next priority is source coverage and a frozen baseline protocol, not further review plumbing or repeated prompt-only experiments.
