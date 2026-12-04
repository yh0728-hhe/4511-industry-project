# Paired evaluation order and resource accounting

Actual Claude Code completed the scoped implementation in62.971seconds, exit0, no retry: explicit validated arm_order, per-arm remaining budget, and honest fairness metadata. Codex checked the diff, added observable backend chronology checks and confirmed shared first-stop behavior. Full offline readiness passed938tests(935pass,3skip). No company model/archive experiment, training, label or old artifact changes.

The older live baseline and committee pair used1and11CLI attempts, respectively; both completed. The concern is possible order-dependent allowance under a shared ceiling, not a finding that the older run actually starved an arm. The patch neither guarantees equal cost nor establishes multi-agent superiority. See paired_evaluation.md and paired_order_validation_20261126.json.
