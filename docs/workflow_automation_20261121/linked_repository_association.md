# Exact historical repository association (opt-in)

This capability admits archived published repository context when an earlier independently processed official WARC visibly links the exact repository URL. It is not a company-domain alias, legal ownership proof, independent adoption measure, full license-file verification or certification of claims.

The default publisher verifier remains unchanged. Enable `verify_linked_repositories: true` explicitly alongside a `sealed_warc_bundle`. Arbitrary association lists are not accepted in command configuration: the strict WARC verifier computes at most four exact canonical `https://github.com/OWNER/REPO` links from the same hash-checked HTML bytes. No query, fragment, implicit www, `.git` alias or subpath is allowed. The trusted application passes these computed associations after the official source is admitted. Schema/Fact checks do not authenticate an arbitrary external API caller or make an operator-created source genuine.

Association requires an admitted official WARC source, matching company/capture and a repository replay with `bridge capture <= repository capture <= historical cutoff`. Exact CDX/replay/Memento, UTF8 headline and static article/main checks remain in force. Context is separately typed `ARCHIVED_LINKED_REPOSITORY_CONTEXT_V1`, has a new source ID bound to bridge Fact ID, and explicitly labels ownership/adoption unknown. Redirected repositories, forks, deeper paths and earlier captures do not inherit this association. Existing source restrictions, timeouts, source caps and the one research controller still apply. There is no retry/fallback to default publisher verification after failure.

The production CLI/runner retains bodies and response headers privately through existing recording HTTP, includes the option/targets/component hashes in plan identity, and saves `linked_repository_receipts.json` / `linked_repository_attempts.json`. Target text is a bounded archived excerpt, not current source content. Large repository HTML may require the existing explicit `publisher_max_body_bytes` setting; no automatic body-limit increase occurs.

Claude authored the subclass draft (one no-tool call,26.032s, public interface requirements only). Codex reproduced and fixed invalid HTTPS rejection, nonexistent parser API, unserializable receipt date and unhashable URL handling, then integrated computed links and default-off dispatch. Raw draft and failures are unchanged in private scratch.

15new offline tests; full private1,342tests/1,338passed/4skipped,sixstages. Invented formal runner retains one bootstrap fact with default disabled, admits a separately typed repository context when explicitly enabled, and retains MORE_DILIGENCE. Real saved-body compatibility remains pending at this checkpoint. No Y/training changes, quality/accuracy claim, new account, service or budget increase.

## Real saved-byte result and observed navigation

At source63d0a47, the saved real March27repository response/header/body and Feb27official WARC reached the formal runtime: two facts, zero new downloads/search/models, MORE_DILIGENCE using injected inference. Two local replay gets and twelve fixture invocations are logical I/O only. Old publisher results remain held. SourceCI46303241662passed. This proves byte/format/control compatibility, not model quality or independently verified adoption.

The same research owner now exposes exact associated repository links as historical hints. A selected observed path is resolved to that exact repository without a managed search. If the same path identifies distinct observed URLs, it is held before I/O. No root/fork/subpath inference is introduced. Four additional navigation tests pass; latest fullprivate1,346tests/1,342passed/4skipped.

## Actual limited model checks

At source da49c29 (CI46303828495success), one fresh ModelLead call selected the exact observed /danswer-ai/danswer path; sealed replay and unchanged gateway added the repository context.1outerCLI,2localreplaygets,0newHTTP/search,5.620s including setup. Input audit verified the original official source text and one unread repository hint. Newly retrieved body was not yet in the lead input.

A separately frozen1call single-analyst component then received both exact historical contexts and returnedMORE_DILIGENCE with8gaps and no thesis (14.014s including setup). This does not replace the default committee or measure model/answer/investment accuracy. The one-off probe initially passed metadata fields to the exact-five-field analysis gate and was rejected; raw artifacts are retained. Offline canonical projection producesNO_SUBSTANTIVE_PROPOSAL/MORE_DILIGENCE without another model call. Existing production callers already project correctly. Company-quality references and independent adoption evidence remain unavailable.
