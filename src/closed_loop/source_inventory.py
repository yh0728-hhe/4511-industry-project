"""Bounded local Python-source inventory; no imports/execution or model inputs.

This is a read-time normalized-source snapshot, not execution attestation,
external-dependency pinning, or an OS security boundary.
"""
import hashlib
import os
from pathlib import Path

PACKAGE_ROOT=Path(__file__).resolve().parent
MAX_ENTRIES=4096
MAX_FILES=256
MAX_FILE_BYTES=1048576
MAX_TOTAL_BYTES=8388608


def local_source_inventory():
    root=PACKAGE_ROOT.resolve()
    files=[];entries=0
    def scan_failed(error):raise ValueError('SOURCE_INVENTORY_SCAN_FAILED') from None
    for directory,dirs,names in os.walk(root,followlinks=False,onerror=scan_failed):
        entries+=len(dirs)+len(names)
        if entries>MAX_ENTRIES:raise ValueError('SOURCE_INVENTORY_ENTRY_COUNT')
        for name in dirs:
            if (Path(directory)/name).is_symlink():raise ValueError('SOURCE_INVENTORY_PATH')
        dirs[:]=sorted(name for name in dirs if name!='__pycache__')
        for name in names:
            if name.endswith('.py'):files.append(Path(directory)/name)
        if len(files)>MAX_FILES:raise ValueError('SOURCE_INVENTORY_FILE_COUNT')
    files.sort(key=lambda p:p.relative_to(root).as_posix())
    if not files:raise ValueError('SOURCE_INVENTORY_FILE_COUNT')
    result={};total=0
    for path in files:
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError('SOURCE_INVENTORY_PATH')
        with path.open('rb') as stream:raw=stream.read(MAX_FILE_BYTES+1)
        if len(raw)>MAX_FILE_BYTES:raise ValueError('SOURCE_INVENTORY_FILE_BYTES')
        total+=len(raw)
        if total>MAX_TOTAL_BYTES:raise ValueError('SOURCE_INVENTORY_TOTAL_BYTES')
        # Python source loading normalizes CRLF; this manifest is not raw-byte evidence.
        result[path.relative_to(root).as_posix()]=hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
    return result
