# Funding candidate build verification — November 9 evening

During the resumed offline checks, funding test discovery ran 144 tests: one
failed and two skipped because the optional gitignored RecentFunding cache is
absent in this checkout. The failure was the rebuild check comparing Git's
Windows text checkout bytes with a freshly generated output; its subprocess also
rewrote the tracked candidate outputs in place. Table content was unchanged, but
raw input/output hashes and line endings differed. This is not the earlier six
cache-dependent failures observed in another checkout, and those six are not
claimed fixed here.

Added --output-dir to build_multisource_y.py without changing its no-argument
output path or funding logic. The rebuild test now generates two independent
temporary outputs, compares actual bytes between those builds, checks parsed
tables against the committed candidate, verifies output digests, and asserts
that all committed candidate bytes were left untouched. Exact-byte hashes of
inputs remain exact bytes; no claim of cross-platform byte equality or hash
normalization is made.

Restored only the four tracked candidate files changed by this test run; no user
edits or other output paths were reset. Follow-up funding discovery: 144 tests,
142 passed and 2 skipped (missing optional cache). No frozen Funding Y v1,
processed data, funding labels, paid API call or team repository changed.

Reproduce: python -W ignore::ResourceWarning -m unittest discover -s src/funding/tests -q
