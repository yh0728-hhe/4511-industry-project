# Local evaluator probe: bounded public-data evidence

Status: candidate diagnostic only. HHEM is not enabled in the default research engine, and the company-analysis quality gate is not passed.

| Version and sample | Correct / total | TP | FP | TN | FN |
|---|---:|---:|---:|---:|---:|
| Claude current causal overlay, fresh public v8 | 12 / 16 | 6 | 2 | 6 | 2 |
| HHEM fixed 0.5 threshold, new public sample | 15 / 16 | 8 | 1 | 7 | 0 |
| HHEM, exposed v8 development comparison | 12 / 16 | 8 | 4 | 4 | 0 |

Positive means the entire response is supported by the supplied context. Each group contains eight human-supported and eight not-supported responses across four source contexts. These are deliberately balanced samples; precision and accuracy do not estimate a real-world startup base rate. Different fresh samples cannot establish model superiority. The v8 comparison is development-only, and no scores are pooled.

The new HHEM error is a false acceptance: case 14098 interprets a passage about lawn condition as evidence that fertilizer application was sufficient. Its raw consistency score is approximately 0.823. This is a diagnostic interpretation, not a change to the human label. The score is not a calibrated probability of truth. The same kind of causal-attribution error can matter in diligence, so the numerical result does not justify replacing the existing quality gate.

## What actually ran

HHEM-2.1-Open, revision `de9a5e6ba9ba49531a022dba17e35ffeb2a6fad8`, Apache-2.0, runs on local CPU using pinned and hash-verified safetensors. Upstream custom loader files were inspected and the foundation tokenizer is rebound to verified local files. Two CPU threads, maximum 3072 input tokens, no silent truncation, maximum 32 pairs and 300 seconds were frozen before inference. All 32 pairs completed in 22.441 seconds. No weights were trained, no Claude or paid API calls were made, and no company-source HTTP was used. Model/dependency downloads occurred earlier and are recorded separately.

The driver never opens gold files. Input, model, adapter and runner hashes were frozen before execution; prediction hashes were sealed before the separate grading step opened the reference labels. Python-level socket guarding recorded no network attempts. This guard is not an OS sandbox against arbitrary native code.

Environment: Python 3.13, torch 2.15.0+cpu, transformers 5.25.1, huggingface-hub 2.5.0, safetensors 0.8.0. Dependencies and model weights are isolated on E:, not installed into the base engine or bundled in the MCP archive.

## Limits and next decision

RAGTruth's human labels provide an external public reference, but upstream model exposure to this corpus is unknown; the vendor model card reports its own RAGTruth evaluation. Four source clusters are a small sample. This probe tests whole-response binary consistency only: it does not validate claim decomposition, four-class evaluator judgments, company identity, historical eligibility, question coverage or investment outcomes. Published vendor scores are not transferred to this project. Do not tune on these now-exposed cases and call a replay a new test.

Retain HHEM as an optional low-cost candidate. Before default integration, test independent startup-style atomic claims, especially causality, entity attribution and plausible statements missing from the source. A fresh protocol and sufficient-source reference cases remain necessary for formal acceptance.

Evidence: `local_hhem_source_review_20261203.json`, `local_hhem_selection_intent_20261203.json`, `local_hhem_selection_20261203.json`, `protocol_local_hhem_20261203.json`, and `local_hhem_result_20261203.json` in this directory. Public corpus text, gold files, model artifacts and raw predictions remain in ignored local storage.

Primary model reference: [Vectara model card](https://huggingface.co/vectara/hallucination_evaluation_model/tree/de9a5e6ba9ba49531a022dba17e35ffeb2a6fad8). Public corpus: [RAGTruth pinned repository](https://github.com/CodingLLMs/RAGTruth/tree/c103204b9ce28d6bbad859304bf30de72b8ed8fe).

Loading note: the upstream config emits a model-type naming warning (HHEMv2Config versus HHEMv2). It was retained, not silently patched. Strict loading reported no missing/unexpected/mismatched keys, and the separate toy smoke matched the upstream example outputs. This establishes a loader observation, not quality acceptance.
