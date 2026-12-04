"""Operator-owned MCP session parent with one live process owner.

A new UUID child is reserved on every startup. No job is resumed or retried.
The advisory OS lock survives uncertain worker cleanup until process exit.
"""
import os
from pathlib import Path
import uuid

_retained_locks=[]

def _reject_links(path):
    for part in (path,*path.parents):
        if part.is_symlink() or (hasattr(part,'is_junction') and part.is_junction()):
            raise ValueError('SESSION_PARENT_LINK_REJECTED')

class SessionParent:
    def __init__(self,parent):
        root=Path(parent).absolute();_reject_links(root)
        root.mkdir(parents=True,exist_ok=True);_reject_links(root)
        lock=root/'.mcp-owner.lock'
        if lock.is_symlink() or (lock.exists() and not lock.is_file()):raise ValueError('SESSION_LOCK_REJECTED')
        handle=lock.open('a+b')
        try:
            if handle.seek(0,os.SEEK_END)==0:handle.write(b'0');handle.flush()
            handle.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            handle.close();raise RuntimeError('SESSION_PARENT_ALREADY_OWNED') from None
        self._handle=handle;self.root=root.resolve()
        self.session_root=self.root/('session-'+uuid.uuid4().hex)
        # The job registry creates this directory exclusively. Never delete it.
        if self.session_root.exists():self.close();raise RuntimeError('SESSION_ID_COLLISION')

    def close(self,*,clean=True):
        handle=self._handle
        if handle is None:return
        self._handle=None
        if not clean:
            _retained_locks.append(handle)
            return
        try:
            handle.seek(0)
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
            else:
                import fcntl
                fcntl.flock(handle.fileno(),fcntl.LOCK_UN)
        finally:handle.close()
