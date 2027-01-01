"""Operator-facing lifecycle helpers for stored processing runs.

These helpers describe stored status. They do not detect a crash, resume a
run, or invent a new lifecycle state.
"""

from __future__ import annotations

MATCHING_TERMINAL_STATUSES = frozenset({"COMPLETED", "PARTIALLY_COMPLETED", "FAILED"})
CANONICALIZATION_TERMINAL_STATUSES = MATCHING_TERMINAL_STATUSES
INGESTION_TERMINAL_STATUSES = frozenset({"finalized"})

OPEN_RUN_NOTICE = (
    "This run has no terminal status. It is not a completed result and is not a "
    "valid comparison input. MIZAN does not automatically retry or resume an open "
    "run. Inspect stored records. If more work is needed, start a new declared run. "
    "Interrupted-run recovery semantics remain unresolved."
)


def matching_run_is_terminal(run_status: str, finalized_at: object | None) -> bool:
    """Return whether a matching run has a stored terminal status."""
    return finalized_at is not None and run_status in MATCHING_TERMINAL_STATUSES


def canonicalization_run_is_terminal(run_status: str, finalized_at: object | None) -> bool:
    """Return whether a canonicalization run has a stored terminal status."""
    return finalized_at is not None and run_status in CANONICALIZATION_TERMINAL_STATUSES


def ingestion_run_is_terminal(run_status: str, finalized_at: object | None) -> bool:
    """Return whether an ingestion run is stored as finalized."""
    return finalized_at is not None and run_status in INGESTION_TERMINAL_STATUSES


def open_run_notice(*, terminal: bool) -> str | None:
    """Return the inspection notice for a non-terminal run."""
    if terminal:
        return None
    return OPEN_RUN_NOTICE
