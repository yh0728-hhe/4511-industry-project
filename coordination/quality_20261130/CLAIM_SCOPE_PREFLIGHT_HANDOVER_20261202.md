# Per-claim evidence subject and date scope

The real RagasFaithfulnessChecker.assess interface now accepts optional claimed_subject_id. Before decomposition/provider dispatch it checks the cited rows' aware available_by dates against the bound request cutoff. When a caller supplies a per-claim subject, each cited row must carry the identical subject_id; missing or conflicting IDs stop with explicit BudgetStopped reasons. No subject is inferred from names or output text. Legacy callers without a subject remain possible, but the result explicitly states NOT_CHECKED_NO_DECLARED_SUBJECT. That is not a verified identity result.

This is per-claim scope, not a rule that all source subjects must equal the target company: a related-company claim can explicitly declare its own matching subject. It cannot silently borrow a different company's citation as support for a declared target-company claim. Only cited rows are checked/used; an uncited future row does not contaminate the local context. At-cutoff dates are eligible. The result binds the declared subject and exposes scope_checks alongside existing support judgments.

These checks operate on trusted intake/view metadata. They do not authenticate a forged metadata file, resolve names/domains from natural language, prove the claimed subject was classified correctly, turn a source publication date into a transaction date, or certify a source statement true. Contradiction/unsupported/unknown semantic labels and atomization recall are still unvalidated. No automatic date shifting or Y change.

## Verification

Seven new controlled scope regressions: mismatch blocks with zero calls; missing subject blocks without inference; invalid subject types block; matching versus absent scope is distinguished; future/missing/naive dates block before model; cutoff equality and uncited future-source isolation; declared subject is bound in results. All28 faithfulness tests passed. Full offline suite1410 tests run,0 failures,0 errors,2 skipped. Fake backends in unit tests are synthetic, not real-model calibration.

New model0,sourceHTTP0. Shared campaign stays charged24/48 and sourceHTTP7/8. No private reports sent. The old public14/16 result stays attached to frozen e5dba71; the checker source hash has now changed. Do not call it current-version validated or replay old sealed examples. Existing frozen private diagnostic bindings will reject changed source code; rebind a future authorized method explicitly, with the real latest ledger, rather than weakening that check. Earlier automatic rejection of private-report transfer remains unresolved.

## Next

For a future semantic audit, obtain an explicit per-claim subject from a separately audited structured classification, then bind this argument when assessing the atomic claim. Multi-subject comparisons need separate appropriately scoped claims or an explicitly designed relation review, not a blanket scope override. Freeze new code/data/prompt bindings before any new inference. E06/E07 and analysis acceptance remain open; the new preflight does not satisfy the16-item four-class requirement or startup end-to-end quality.
