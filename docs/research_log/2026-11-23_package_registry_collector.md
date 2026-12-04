# Automated bounded registry acquisition and shared budget

Claude's180-second task timed out after writing a collector draft but before tests. No retry. Codex reviewed and completed code, hardened host/path and exception handling, closed journals, enforced single-use serialization and wrote16offline tests. Preserve the timeout as worker failure, not a successful Claude task.

PackageRegistryCollector uses an explicit HTTP client and exact request-bound CallBudget. Each GET reserves search budget and writes/fsyncs metadata intent before transport. At most metadata plus artifact retrieval occur; no redirects/retries/alternate registries or older-version fallback after a rejected selected URL. 403/429 and proof/transport failures stop the shared budget. Only pre-cutoff aware publication timestamps are eligible; current/latest descriptions never become evidence. Existing wheel/npm verifiers validate content/identity after download. Source absence remains unknown.

RegistryHTTPClient allowlists registry hosts and endpoint paths, requests identity Content-Encoding, streams bounded bytes with deadline checks and never auto-decompresses artifact bytes. Disabling redirects prevents hidden unmetered GETs. Artifact verification is separate from HTTP reachability.

Package runner now accepts the SAME optional precollection CallBudget, limits registry requests to2 and carries consumed attempts and the original deadline into lead/committee. No budget reset. Transport reservations are labeled separately; fixture dispatches do not imply real network calls. Thirteen runner tests pass, including a full invented metadata/artifact-to-runtime path sharing exactly the same budget.

After full offline checks, one live source-acquisition smoke test targeted previously undownloaded Lantern/lantern-client. Two HTTP attempts, zero model calls; existing verifier rejected artifact (REGISTRY_ARTIFACT_INVALID). No alternate version/retry or admission. Exact internal rejection reason is not established; do not guess a company failure or relax the verifier.

Success path was checked by replaying previously captured actual Million registry metadata/tarball responses without network: selected pre-cutoff version3.0.6 and verified419690bytes. This is captured-real-data replay, NOT a fresh live acquisition success. Full readiness registry-collector-validation-001 passed638tests (635pass,3skip), snapshot/synthetic/plan-only checks. No company inference, Y change, training or new paid API.

Next: frozen baseline comparison protocol using admitted source sets and explicitly preserving unavailable inputs, with no replay of sealed or rejected experiments. The collector is a bounded registry route for explicitly mapped packages, not unrestricted company discovery.
