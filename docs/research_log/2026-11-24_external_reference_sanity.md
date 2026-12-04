# External reference-data sanity check

User asked to reuse existing agent research/tests instead of requiring new group annotation. We inspected original Ragas paper/WikiEval. Paper reports human pairwise preferences, but public WikiEval table exposes answer/context/generation-condition fields,not per-row human preference labels. We did not silently convert generation condition to human ground truth.

SNLI source card provides manual entailment/neutral/contradiction labels and CC-BY-SA4.0 licensing. Captured first6test rows, selected first3nonambiguous rows before any model output, then froze protocol3614c02. Three hypotheses share one premise. Only premise/hypothesis enter model inputs; reference fields remain in coordinator. Reference manifest contains row IDs/text hashes/labels with source attribution; raw text stays in ignored scratch. Unversioned server response hashed; correspondence to repository revision is not asserted.

EXTERNAL-NLI-SANITY-20261124-001 ran once,6CLIprocesses,36.225s,0newHTTPduringexecution. Scores0,1,0 match external human references after frozen mapping entailment->supported,neutral/contradiction->notentailed. No retry,allplanned casescompleted. Root inspected decompositions and verdicts, reference-labelkeys absent from captured modelinputs. No claim to exclude model pretraining familiarity.

This is a tiny general-language adapter sanity check,NOT investment accuracy,financial target labels,domain calibration,statistical generalization or unseen holdout. Context date is observed reference capture time in a separate non-company task;240company historicalcutoff unchanged. No training/Ychanges. It is not a replacement for future domain evaluation, but engineering need not wait for new manual annotations.

Sources:
- https://aclanthology.org/2024.eacl-demo.16/
- https://huggingface.co/datasets/vibrantlabsai/WikiEval
- https://huggingface.co/datasets/stanfordnlp/snli
- https://aclanthology.org/D15-1075/
