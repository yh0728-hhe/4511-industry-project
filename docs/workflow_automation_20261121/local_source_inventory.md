# Local Python-source inventory in run records

Discovery plans, fixed-evidence pair plans, equal-allowance pair plans and package config snapshots now record `local_package_source_sha256`. The map covers regular `.py` files under the installed closed_loop package, including vendor code and the inventory helper itself. Existing selected component fingerprints remain in place for continuity. Package prompt/cache identity also includes this local inventory, so a change to a nonselected local file such as the final acceptance gate invalidates that identity.

The inventory is collected locally at record creation; source code is not executed or sent as model input. Entries use relative POSIX paths and SHA256 of bytes with CRLF normalized to LF. These normalized source hashes are intentionally distinct from byte-pinned forensic captures and do not replace their raw hashes. Adding even an unused local module can conservatively invalidate the inventory/cache.

The scan rejects source/directory symlinks, path escape, empty inventories and explicit ceilings: 4,096 directory entries, 256 Python files, 1MiB per file, 8MiB total. Directory scan failures stop collection rather than silently omit inaccessible source. Non-Python file contents and __pycache__ files are not read.

This is a read-time local source snapshot, not proof of which bytecode actually executed, a frozen executable image, an OS sandbox, a transitive external-package lock, a verified CLI installation/model weight, or prediction quality. Filesystem races or changes after inventory collection are not independently excluded. Existing environment/source-commit/run receipts remain necessary.

Offline regressions mutate a nonselected acceptance module and verify both discovery inventory and package cache identity change; they also test path normalization, size/count limits, symlink rejection and hashing without execution. No live model/source call is required for inventory verification.
