# Core workflow integration and debugging

User corrected priority: stop building presentation/demo/slides; run and debug the research workflow. Existing demo files preserved, no further presentation work in this change.

Fixed final thesis citations: require nonempty citations, subset of committee basis, not merely any fact in store. Fixed final synthesis BudgetStopped: return MORE_DILIGENCE, retain admitted evidence and debate, record THESIS_STOPPED and final_thesis_unverified rather than raising and losing the runtime result. The budget object and output now retain the same original reason. Expected typed provider/accounting/schema failures propagate their original reason through research/native/API wrappers; unclassified exceptions retain a generic sanitized error code. Queued siblings still cannot dispatch after terminal failure. Explicit component request binding prevents mismatched contexts.

Ran actual ModelLead, ArchivedWebsiteProvider CDX/replay parser, TemporalGateway, MeteredResearchProvider, reused DIALECTIC generation/critique/score/refine/review nodes, and ThesisSynthesizer together. Model and HTTP responses are injected, not live; facts are invented. No output can establish real model reasoning quality or real-company investment performance. Executable: `PYTHONPATH=src python -m closed_loop.integration_debug --output NEW_FILE.json`.

Seven paths: complete; future capture; unreadable/403 body; unseen navigation; invalid final citation; tiny model cap; full stack capped at24. Complete path performs26 injected model calls and4 injected HTTP calls over2evidence revisions, ending with a cited thesis. The24cap stops correctly; this is a particular path observation, not a universal minimum, and no old paid budget was raised. No retry or new provider credential.

Claude performed a real read-only static audit. Its generic thesis-stop finding was already fixed during review and is now asserted on the budget object. It suggested component context validation, implemented. Its restricted-file inference that specialist path lacked tests was not adopted: tests/test_specialist_loop.py already wires that branch. Original raw response remains ignored private scratch; only hash/disposition published.

Full offline verification run005:477total,474pass/3skip. Earlier runs001/002 exposed old generic-stop test expectations and were corrected without weakening no-dispatch assertions. Run004 was interrupted by tool connection failure, not claimed successful; verified no running parent/child, preserved stale lock, reran under new ID005 successfully. No paid/real model or archive request was retried.

Next unresolved actual run: historical company source remains unavailable under admitted-proof rules. Do not use a modern edited page as historical features. No new live historical company experiment, training, Y modification, scheduler or model-quality comparison occurred. Engineering integration and live empirical validation remain distinct.
