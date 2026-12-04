# Research navigation ownership

The runtime accepts one owner of research navigation. This is an existing safety and resource-control contract, not a new restriction. Do not disable a provider flag or remove the runtime guard to fit another agent into the graph.

| Component | Navigation responsibility | Current use |
| --- | --- | --- |
| DiscoveredResearchProvider | Managed URL discovery, source selection/verification, explicitly requested historical paths | Guarded discovery command |
| MeteredResearchProvider | Model-selected FETCH/STOP over verified historical link hints | Historical website research backend |
| SpecialistResearchLoop | SUBMIT_FACT/FOLLOW_LINK/STOP over a provider that does not already own navigation | Optional generic runtime/library path; isolated saved-source probes |

Lead-selected specialist questions in the guarded discovery command are already executed through DiscoveredResearchProvider. The separate specialist action loop is not another layer to attach to that provider. Sharing budgets alone does not make overlapping controllers a supported composition.

## November 28 integration review

Claude proposed a two-file command/runner patch based only on already public code. Codex found a malformed function-signature hunk and an unsupported runtime keyword. A corrected local attempt then reached the existing one-controller guard: DiscoveredResearchProvider and SpecialistResearchLoop cannot both be navigation owners. The attempt was preserved in ignored private scratch and fully withdrawn; no specialist_iterations CLI option was shipped, no guard was bypassed, and no live model/source run was launched for that integration.

The proposed code is not reported as implemented or independently approved. A new offline regression checks this precise provider/loop composition fails before any model, discovery or HTTP dispatch and leaves both call counters at zero. The existing standalone specialist tests and previously saved competition STOP result remain valid for their narrower scope.

Any future alternative research mode must choose a single owner and demonstrate an unmet need first; adding another layer is not a project deliverable by itself. Current priorities are faithful execution, evidence availability, explicit unknowns, reproducible records and a defensible comparison. Training and investment accuracy remain unestablished.
