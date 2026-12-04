# `tests/` — offline tests

Back to the [reading guide](../README.md#start-here--閱讀指南).

```
python -m unittest discover -s tests -p "test_*.py"
```

Run from the repository root with Python 3.11 or later. The suite makes no network requests and no paid model calls. Tests that need optional packages (for example the MCP SDK in `requirements-mcp.txt`) are skipped when those packages are absent.

Last run on this branch (2026-12-03): 1580 tests, 0 failures, 9 optional skips. GitHub Actions runs the same suite (see `.github/workflows/`).

What passing tests mean: the components, guards and failure paths behave as specified on synthetic or recorded fixtures. They do **not** show that the research workflow's analysis is correct; that is assessed separately under `coordination/quality_20261130/`.

Test files are named after the module they cover: `test_<module>.py` tests `src/.../<module>.py`.
