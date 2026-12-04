# Single-process task status registry

`closed_loop.job_registry.JobRegistry` is the shared bookkeeping foundation for the planned research job service. It does not launch research, stop processes, serve HTTP or expose MCP tools yet.

An operator creates a fresh session root. A registry permits only one QUEUED/RUNNING/CANCELLING job. Opaque UUID job IDs select internal paths; company references accept lowercase ASCII identifiers only. Snapshots are detached and status writes are atomic. Failed status writes do not advance job state. Shutdown fails closed against new submission even if persistence fails.

Transitions: QUEUED -> RUNNING -> SUCCEEDED/FAILED; QUEUED -> CANCELLED; RUNNING -> CANCELLING -> CANCELLED only after the caller verifies worker termination. Shutdown marks active jobs INTERRUPTED without claiming the worker stopped. A later process cannot adopt the old session. Status files alone are never a live worker handle.

The root is a trusted local filesystem, not a sandbox against hostile local concurrent filesystem changes. Directory identity and symlink checks reject ordinary replacement; they are not an OS-level capability system. No recursive deletion is performed.

Next: connect a single owned process worker, bounded execution and report export, then expose the same operations through delivery adapters. No automatic restart, scheduler, new model budget, Y mutation or remote deployment is introduced here.
