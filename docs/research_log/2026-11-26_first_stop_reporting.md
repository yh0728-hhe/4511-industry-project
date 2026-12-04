# Preserve the recorded first cause in runtime output

Codex reproduced a specific mismatch with deterministic fixtures: a provider recorded FIRST_STOP_CAUSE in CallBudget, then raised SECONDARY_EXCEPTION, and the runtime reported the secondary exception. A secondary normal reason such as NO_NEW_EVIDENCE could also obscure a restriction. Runtime.step now prefers the recorded first cause; final thesis failure reporting does the same. An unrecorded BudgetStopped still retains its specific reason.

Four new regressions cover provider secondary errors, a normal-code mask of a restriction, an unrecorded specific stop, and thesis failure. Full offline readiness passed954tests(951pass,3skip). No model, network, research rerun, labels or training. This demonstrates a control/reporting defect with fixtures, not a proven prior misreported real run. Old raw outcomes were not rewritten.

The separate read-only Claude support/binding review timed out after90.568seconds without a completed verdict. No retry or approval claim is made; this patch is Codex's independent reproduction and fix. See first_stop_reporting_validation_20261126.json.
