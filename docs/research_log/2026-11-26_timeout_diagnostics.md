# Preserve timeout diagnostics without retrying research

Actual Claude Code completed a bounded implementation in67.637seconds, exit0: retain drained stdout/stderr on the original TimeoutExpired after owned-process termination, distinguish native-backend CLI_PROCESS_TIMEOUT from generic CLI_PROCESS_FAILED, save available partial bytes privately, and add four tests. Codex completed cleanup/capture-failure edge cases and two additional regressions. Full offline readiness:944tests,941passed,3skipped. The real subprocess tests use a sleeping local Python child, not a model.

A secondary cleanup or disk-capture error must not mask the original failure. Absent streams are not invented. Raw partial bytes remain private, are never included in public journal text, and are not valid evidence. A cleanup failure does not guarantee child termination. No process counter is reset, refunded or retried. Prior sealed failures are unchanged, including uncertain causes that cannot be recovered after the fact.

No new company experiment, archive request, training or labels. See timeout_diagnostics_validation_20261126.json.
