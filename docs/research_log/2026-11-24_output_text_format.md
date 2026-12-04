# Offline structured-analysis format debugging

Observed real-run defects were preserved: two final committee argument strings contain an encoded refined_argument object, while single-analyst rationale ends with stray parameter-like markup. Code inspection confirms vendor refinement prompts ask for refined_argument while the actual typed output schema is content/qa_indices. This inconsistency is a plausible contributor, not proof of the sole cause or the unrelated baseline suffix.

Codex added a project-owned refinement instruction overlay matching the actual schema; vendor files are unchanged. The overlay remains in stdin and preserves the original message object. Shared VERSION is agent-roles-v0.5-structured-text and the overlay enters prompt_fingerprint, invalidating the old frozen spec for reuse. No old experiment is rerun.

output_text.py rejects whole JSON objects/arrays in narrative analysis fields and trailing tool-control markup. It does not parse an inner claim into accepted text or silently strip an unwanted suffix. Ordinary prose, inline JSON and quoted markup remain unchanged. Native argument/critique/review validation and final-output acceptance use the check. A malformed result still consumes its original attempt and terminal opted-in backends cannot retry; citation validation remains separate.

Five focused tests exercise actual refinement message wiring, terminal single-attempt failure, input/output object preservation, final-packet rejection and old-spec drift. Full readiness output-format-validation-001 passed659tests (656pass,3skip), snapshot/synthetic/plan-only checks. Offline rechecks of the three actual bad fields all reject. Every raw file SHA matches the previous committed paired-run receipt before and after recheck. Raw trace remains private/ignored.

No model/network calls, Y change or training occurred in this phase. New live behavior and semantic support improvement remain unproven. These changes address syntax and integration only; they do not cure unsupported founder-execution/community inferences or create independent business evidence.
