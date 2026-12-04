# Claude-led core archive-stop repair

User requested Claude do the primary work. One actual local Claude Code invocation was granted Read/Edit/Write only, with explicit file allowlist,540s child deadline and no Bash/network/delegation/Git. It wrote the production archive exception/handling and four new tests, then timed out before its final report. No successful worker completion is claimed. The process was terminated and its absence checked. No retry/additional Claude invocation.

Codex reviewed the actual diff and ran the left-behind tests. Review found the runtime still overwrote a stopped provider cause with NO_NEW_EVIDENCE during a second research pass. Codex added post-admission budget checking, preserving facts before propagating the original stop; also marked the budget stopped immediately on403/429, and added direct-stop/real404/no-further-model tests. Earlier Claude tests remained intact.

Outcome:403 and429 terminate this run with distinct typed causes, no changed-parameter/cross-task HTTP dispatch or later model dispatch. Prior verified homepage evidence remains admissible when a later target replay is blocked.404, empty CDX and malformed JSON are not silently treated as access restriction or company absence. Original cause is retained. Core injected unreadable-capture case now returns ARCHIVE_ACCESS_RESTRICTED rather than NO_NEW_EVIDENCE.

Codex executed full offline pipeline:484tests,481pass/3skip. One subscription Claude coding invocation occurred; acceptance HTTP and model calls were injected, not real research requests. No Y change, training, paid API use or scheduler. This fixes access-block handling, it does not make historical archives accessible or establish a new real-company model result.

Task/result records: coordination/workflow_20261122/claude_archive_stop_task.json and data/metadata/workflow_20261121/claude_archive_stop_validation_20261122.json. Raw stdout/stderr remains private ignored scratch. Next source acquisition must still respect existing archive restrictions and historical evidence rules; no automatic loop.
