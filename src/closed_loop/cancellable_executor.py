"""Deterministic single-shot cancellable child-process executor.

This module owns exactly one direct child process (or, on POSIX, the
process group rooted at that child) created by a single call to
``CancellableProcessExecutor.run``. It is not a sandbox: it cannot
prevent a deliberately hostile child from detaching, forking outside
the owned process group, or otherwise escaping the group it was
started in. It makes no claim about internal behavior of the child,
including any counts of inference calls, threads, or other internal
activity the child may perform. It only observes the child's exit
status and the bytes written to its own stdout/stderr pipes, and it
only ever attempts to terminate the single process/group it itself
started.
"""

import os
import subprocess
import sys
import threading
import time
import signal

_IS_WINDOWS = os.name == "nt"


class ExecutionCancelled(Exception):
    """Raised when the caller's cancel_event preempted or won a race
    against normal completion or the configured timeout."""


class CleanupFailed(Exception):
    """Raised when an attempt to terminate the owned child process (or
    process group) could not be confirmed to have succeeded. This
    exception never asserts that termination occurred."""


class CancellableProcessExecutor:
    """Runs a single child process to completion, a timeout, or
    cancellation, owning only the one process (or process group on
    POSIX) it spawns.

    No subprocess is constructed until ``run`` is called. Each
    instance permits only one in-flight ``run`` call at a time; a
    concurrent call fails immediately rather than blocking or queuing.
    This class is not a sandbox and cannot stop a child that
    deliberately escapes the group it was started in; it makes no
    claim regarding any internal inference counts or other internal
    child behavior.
    """

    def __init__(self, cancel_event: threading.Event):
        if not isinstance(cancel_event, threading.Event):
            raise TypeError("cancel_event must be a threading.Event")
        self._cancel_event = cancel_event
        self._flight_lock = threading.Lock()

    def run(self, argv, stdin_bytes, timeout_seconds):
        self._validate_argv(argv)
        self._validate_stdin(stdin_bytes)
        self._validate_timeout(timeout_seconds)

        acquired = self._flight_lock.acquire(blocking=False)
        if not acquired:
            raise RuntimeError(
                "CancellableProcessExecutor.run already in flight for this executor"
            )
        try:
            return self._run_locked(argv, stdin_bytes, timeout_seconds)
        finally:
            self._flight_lock.release()

    @staticmethod
    def _validate_argv(argv):
        if not isinstance(argv, list) or len(argv) == 0:
            raise ValueError("argv must be a nonempty list of strings")
        for item in argv:
            if not isinstance(item, str):
                raise ValueError("argv must contain only strings")

    @staticmethod
    def _validate_stdin(stdin_bytes):
        if not isinstance(stdin_bytes, bytes):
            raise TypeError("stdin_bytes must be bytes")

    @staticmethod
    def _validate_timeout(timeout_seconds):
        if isinstance(timeout_seconds, bool):
            raise TypeError("timeout_seconds must not be bool")
        if not isinstance(timeout_seconds, (int, float)):
            raise TypeError("timeout_seconds must be int or float")
        if not _is_finite(timeout_seconds):
            raise ValueError("timeout_seconds must be finite")
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        if timeout_seconds > threading.TIMEOUT_MAX:
            raise ValueError("timeout_seconds exceeds threading.TIMEOUT_MAX")

    def _run_locked(self, argv, stdin_bytes, timeout_seconds):
        if self._cancel_event.is_set():
            raise ExecutionCancelled()

        popen_kwargs = dict(
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
        )
        if _IS_WINDOWS:
            popen_kwargs["creationflags"] = (
                subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
            )
        else:
            popen_kwargs["start_new_session"] = True

        proc = subprocess.Popen(argv, **popen_kwargs)

        deadline = time.monotonic() + timeout_seconds
        first_call = True
        try:
            while True:
                if self._cancel_event.is_set():
                    self._cleanup(proc)
                    raise ExecutionCancelled()

                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    out, err = self._cleanup_drain(proc)
                    raise subprocess.TimeoutExpired(
                        argv, timeout_seconds, output=out, stderr=err
                    )

                slice_timeout = min(0.2, remaining)
                try:
                    if first_call:
                        first_call = False
                        out, err = proc.communicate(
                            input=stdin_bytes, timeout=slice_timeout
                        )
                    else:
                        out, err = proc.communicate(timeout=slice_timeout)
                    break
                except subprocess.TimeoutExpired:
                    continue

            if self._cancel_event.is_set():
                self._cleanup(proc)
                raise ExecutionCancelled()

            return proc.returncode, out, err
        except (ExecutionCancelled, subprocess.TimeoutExpired, CleanupFailed):
            raise
        except BaseException:
            self._cleanup(proc)
            raise

    def _cleanup_drain(self, proc):
        """Attempt termination, then drain whatever stdout/stderr bytes
        are available; returns (stdout_bytes, stderr_bytes) best-effort."""
        try:
            self._terminate(proc)
        except CleanupFailed:
            try:
                out, err = proc.communicate(timeout=5)
            except Exception:
                out, err = b"", b""
            raise
        try:
            out, err = proc.communicate(timeout=5)
        except Exception:
            raise CleanupFailed("owned child could not be reaped") from None
        return out, err

    def _cleanup(self, proc):
        self._terminate(proc)
        try:
            proc.communicate(timeout=5)
        except Exception:
            raise CleanupFailed(
                "owned child process could not be confirmed reaped after termination"
            )

    @staticmethod
    def _terminate(proc):
        pid = proc.pid
        try:
            if _IS_WINDOWS:
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = 0
                result = subprocess.run(
                    ["taskkill", "/PID", str(pid), "/T", "/F"],
                    timeout=15,
                    startupinfo=startupinfo,
                    creationflags=subprocess.CREATE_NO_WINDOW,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if result.returncode != 0 and proc.poll() is None:
                    raise CleanupFailed(
                        "taskkill did not confirm termination of owned PID"
                    )
            else:
                try:
                    os.killpg(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                except PermissionError:
                    raise CleanupFailed(
                        "unable to signal owned process group"
                    )
        except CleanupFailed:
            raise
        except subprocess.TimeoutExpired:
            raise CleanupFailed("taskkill timed out before confirming termination")
        except Exception:
            raise CleanupFailed("unable to terminate owned child process")


def _is_finite(value):
    return value == value and value not in (float("inf"), float("-inf"))
