"""job_registry.py

Deterministic, single-process, in-memory job bookkeeping backed by a
trusted local filesystem root. This module performs NO process execution,
NO subprocess management, and NO model calls. It is pure state bookkeeping:
it never pretends to know whether a real underlying process is alive,
running, or has actually terminated.

Ownership and trust model:
  * A single JobRegistry instance exclusively owns one freshly created
    session directory ("root"). The constructor fails if the directory
    already exists; this module never resumes or adopts a pre-existing
    job directory tree.
  * The filesystem root is assumed to be a trusted local path supplied by
    the caller (not attacker-controlled network input). This module still
    performs basic symlink rejection and path-validation defenses, but it
    is not a general-purpose sandbox against a hostile local filesystem.
  * All mutable job state lives in an in-memory dict protected by a
    threading.RLock. Persisted status.json files are a durable mirror of
    that state, written atomically via a temp-file-then-replace pattern.

Cancellation semantics (important limitation):
  * cancel() and acknowledge_cancel() only record a *request* for
    cancellation / an *acknowledgement* that a cancellation request was
    received. Neither call proves, nor can prove, that any real OS
    process was actually terminated. Verifying and enforcing actual
    process death is entirely the caller's responsibility; this module
    has no knowledge of any process at all.
  * Similarly, shutdown() marks RUNNING/CANCELLING jobs as INTERRUPTED
    purely as bookkeeping; it does not claim to have stopped any process.

No shell invocation, no networking, no exec/eval, no pickle, and no
subprocess management occurs anywhere in this module.
"""

import json
import os
import re
import tempfile
import threading
import uuid
from pathlib import Path

_JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
_COMPANY_REF_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")

_NONTERMINAL = frozenset({"QUEUED", "RUNNING", "CANCELLING"})
_TERMINAL = frozenset({"SUCCEEDED", "FAILED", "CANCELLED", "INTERRUPTED"})


class JobRegistry:
    """Single-process job state bookkeeping over an exclusively owned root.

    Not a process runner: this class only tracks declared job status
    transitions and persists them as JSON. It never spawns, inspects, or
    kills any operating-system process.
    """

    def __init__(self, root):
        """Create a brand-new, exclusively owned session directory at root.

        root must be a pathlib.Path-like value naming a directory that
        does not yet exist. This constructor never resumes a prior
        session: if the path already exists (file, directory, or
        symlink), creation fails closed with FileExistsError.
        """
        root = Path(root).absolute()
        if root.is_symlink():
            raise FileExistsError("root must not be a symlink")
        if root.exists():
            raise FileExistsError("root already exists; refusing to resume")
        root.mkdir(parents=False, exist_ok=False)
        if root.is_symlink():
            # Fail closed if something replaced the path with a symlink
            # during creation (race / replacement attack).
            raise FileExistsError("root became a symlink during creation")
        self._root = root
        self._root_identity = (root.stat().st_dev, root.stat().st_ino)
        self._job_identities = {}
        self._lock = threading.RLock()
        self._jobs = {}
        self._shutdown = False

    # -- internal helpers -------------------------------------------------

    def _check_directory(self, path, expected):
        if path.is_symlink() or not path.is_dir():
            raise RuntimeError("owned directory replaced")
        stat = path.stat()
        if (stat.st_dev, stat.st_ino) != expected:
            raise RuntimeError("owned directory replaced")

    def _check_root(self):
        self._check_directory(self._root, self._root_identity)

    def _write_status(self, job_id, record):
        """Atomically persist record to root/job_id/status.json.

        Writes to a temp file in the job directory then atomically
        replaces the target file. The temp file is removed in a finally
        block regardless of success or failure.
        """
        self._check_root()
        job_dir = self._root / job_id
        self._check_directory(job_dir, self._job_identities[job_id])
        tmp_fd = None
        tmp_path = None
        try:
            tmp_fd, tmp_path = tempfile.mkstemp(
                dir=str(job_dir), prefix=".status-", suffix=".tmp"
            )
            with os.fdopen(tmp_fd, "w", encoding="utf-8") as fh:
                tmp_fd = None
                json.dump(record, fh)
                fh.flush()
                os.fsync(fh.fileno())
            self._check_root()
            self._check_directory(job_dir, self._job_identities[job_id])
            os.replace(tmp_path, str(job_dir / "status.json"))
            tmp_path = None
        finally:
            if tmp_fd is not None:
                try:
                    os.close(tmp_fd)
                except OSError:
                    pass
            if tmp_path is not None and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass

    def _require_known_job(self, job_id):
        """Validate job_id shape before any filesystem use; raise KeyError
        for unknown or malformed identifiers without touching the disk."""
        if not isinstance(job_id, str) or not _JOB_ID_RE.fullmatch(job_id):
            raise KeyError("unknown job id")
        if job_id not in self._jobs:
            raise KeyError("unknown job id")
        self._check_root()
        self._check_directory(self._root / job_id, self._job_identities[job_id])

    # -- public API ---------------------------------------------------

    def create(self, company_ref):
        """Create a new QUEUED job for company_ref and return a detached
        snapshot dict with keys job_id, company_ref, status.

        company_ref must be ASCII and match [a-z0-9][a-z0-9-]{0,79}.
        At most one nonterminal job (QUEUED/RUNNING/CANCELLING) may exist
        at a time; a second concurrent nonterminal job raises RuntimeError.
        """
        if not isinstance(company_ref, str) or not _COMPANY_REF_RE.fullmatch(company_ref):
            raise ValueError("invalid company_ref")
        with self._lock:
            if self._shutdown:
                raise RuntimeError("registry has been shut down")
            if any(rec["status"] in _NONTERMINAL for rec in self._jobs.values()):
                raise RuntimeError("a nonterminal job already exists")

            self._check_root()
            job_id = uuid.uuid4().hex
            if not _JOB_ID_RE.fullmatch(job_id):
                # Defensive; uuid4().hex always matches, but never trust
                # an unvalidated identifier for filesystem use.
                raise RuntimeError("generated job id failed validation")

            job_dir = self._root / job_id
            if job_dir.exists() or job_dir.is_symlink():
                raise RuntimeError("job id collision")

            created_dir = False
            try:
                job_dir.mkdir(parents=False, exist_ok=False)
                if job_dir.is_symlink():
                    raise RuntimeError("symlink job directory disallowed")
                created_dir = True
                stat = job_dir.stat()
                self._job_identities[job_id] = (stat.st_dev, stat.st_ino)
                record = {
                    "job_id": job_id,
                    "company_ref": company_ref,
                    "status": "QUEUED",
                }
                self._write_status(job_id, record)
            except Exception:
                if created_dir:
                    try:
                        self._check_root()
                        self._check_directory(job_dir, self._job_identities[job_id])
                        job_dir.rmdir()  # Only an empty directory created by this call.
                    except OSError:
                        pass
                self._job_identities.pop(job_id, None)
                raise

            self._jobs[job_id] = dict(record)
            return dict(record)

    def claim(self, job_id):
        """Transition QUEUED -> RUNNING. Returns detached snapshot dict.

        Raises KeyError for unknown job_id, RuntimeError if the job is not
        currently QUEUED or the registry has been shut down.
        """
        with self._lock:
            self._require_known_job(job_id)
            if self._shutdown:
                raise RuntimeError("registry has been shut down")
            rec = self._jobs[job_id]
            if rec["status"] != "QUEUED":
                raise RuntimeError("job is not in QUEUED state")
            new_rec = dict(rec)
            new_rec["status"] = "RUNNING"
            self._write_status(job_id, new_rec)
            self._jobs[job_id] = new_rec
            return dict(new_rec)

    def finish(self, job_id, success):
        """Transition RUNNING -> SUCCEEDED (success=True) or FAILED
        (success=False). success must be a strict bool."""
        if not isinstance(success, bool):
            raise TypeError("success must be a strict bool")
        with self._lock:
            self._require_known_job(job_id)
            rec = self._jobs[job_id]
            if rec["status"] != "RUNNING":
                raise RuntimeError("job is not in RUNNING state")
            new_rec = dict(rec)
            new_rec["status"] = "SUCCEEDED" if success else "FAILED"
            self._write_status(job_id, new_rec)
            self._jobs[job_id] = new_rec
            return dict(new_rec)

    def cancel(self, job_id):
        """Request cancellation. QUEUED -> CANCELLED; RUNNING -> CANCELLING.

        CANCELLING is idempotent (repeated calls are no-ops returning the
        current snapshot); terminal states are idempotent no-ops as well.
        This call only records a request; it is not proof that any
        process has stopped or will stop.
        """
        with self._lock:
            self._require_known_job(job_id)
            rec = self._jobs[job_id]
            status = rec["status"]
            if status in _TERMINAL or status == "CANCELLING":
                return dict(rec)
            if status == "QUEUED":
                new_status = "CANCELLED"
            elif status == "RUNNING":
                new_status = "CANCELLING"
            else:
                raise RuntimeError("job in unrecognized state")
            new_rec = dict(rec)
            new_rec["status"] = new_status
            self._write_status(job_id, new_rec)
            self._jobs[job_id] = new_rec
            return dict(new_rec)

    def acknowledge_cancel(self, job_id):
        """Transition CANCELLING -> CANCELLED.

        The caller is solely responsible for having verified actual
        process termination before calling this; this module has no
        ability to confirm that independently.
        """
        with self._lock:
            self._require_known_job(job_id)
            rec = self._jobs[job_id]
            if rec["status"] != "CANCELLING":
                raise RuntimeError("job is not in CANCELLING state")
            new_rec = dict(rec)
            new_rec["status"] = "CANCELLED"
            self._write_status(job_id, new_rec)
            self._jobs[job_id] = new_rec
            return dict(new_rec)

    def shutdown(self):
        """Mark the registry as shut down and resolve all nonterminal jobs.

        QUEUED jobs become CANCELLED; RUNNING and CANCELLING jobs become
        INTERRUPTED. This is bookkeeping only: it does not claim or verify
        that any underlying process actually stopped. After shutdown,
        create() and claim() raise RuntimeError. Terminal job states are
        left untouched (terminal states are immutable)."""
        with self._lock:
            self._shutdown = True
            for job_id, rec in list(self._jobs.items()):
                status = rec["status"]
                if status == "QUEUED":
                    new_status = "CANCELLED"
                elif status in ("RUNNING", "CANCELLING"):
                    new_status = "INTERRUPTED"
                else:
                    continue
                new_rec = dict(rec)
                new_rec["status"] = new_status
                self._write_status(job_id, new_rec)
                self._jobs[job_id] = new_rec

    def get(self, job_id):
        """Return a detached snapshot dict for job_id.

        Raises KeyError for unknown or malformed job_id. The returned
        dict contains only job_id, company_ref, and status; no secrets
        or raw internal error details are ever included.
        """
        with self._lock:
            self._require_known_job(job_id)
            return dict(self._jobs[job_id])
