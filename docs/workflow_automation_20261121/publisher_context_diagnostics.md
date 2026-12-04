# Static publisher context hold diagnostics

The existing verifier still requires a company headline and official-domain link, then a matching static article/main region. It never substitutes whole-body text, scripts, a current page, or a new domain alias when that region is unavailable.

The existing PUBLISHER_ARTICLE_CONTEXT_NOT_ESTABLISHED status now includes one fixed diagnostic_code: NO_STATIC_ARTICLE_OR_MAIN, STATIC_CONTEXT_TOO_SHORT, or STATIC_CONTEXT_COMPANY_NOT_MATCHED. These are engineering layout diagnostics, not evidence that company facts or archives do not exist. Accepted source IDs, context text, temporal policy, budgets, and default settings are unchanged.

A saved Alai YC page captured on 2024-02-23 has a matching title and official link but zero static article/main blocks. Offline inspection retains its hold without another HTTP request, model invocation, or Y update. The original probe result is retained separately.

Claude received only a standalone public-interface specification, without repository source or company material. The single 60-second no-tool CLI call timed out; no Claude implementation or review verdict is claimed. Codex completed the narrow diagnostics change and regression verification.
