"""Pure contracts for exceptions raised from eligible financial conditions.

An exception is a reviewable record derived from one persisted financial
discrepancy condition. It keeps the same run, boundary outcome, evidence packet,
condition category, and unresolved marker. It never changes the originating
condition, boundary disposition, evidence, or source data.

The exception record is deliberately status-agnostic. It carries no
investigation state, workflow transition, assignment, note, finding, approval,
or closure. Its append-only history records only the factual system event that
the exception was created.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    UNRESOLVED_MISSING_COUNTERPART,
    FinancialConditionCategory,
)


class ExceptionManagementDomainError(RuntimeError):
    """Base error for exception management contracts."""


class ExceptionContractError(ExceptionManagementDomainError):
    """Raised when an exception record or history event is structurally invalid."""


class ExceptionHistoryEventKind(StrEnum):
    """Factual system event kinds supported by append-only exception history."""

    CREATED = "created"


EXCEPTION_HISTORY_EVENT_KINDS: tuple[str, ...] = tuple(
    kind.value for kind in ExceptionHistoryEventKind
)


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ExceptionContractError(message)


def _require_uuid(value: uuid.UUID, field_name: str) -> None:
    _require(isinstance(value, uuid.UUID), f"{field_name} must be a UUID")


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(
        isinstance(value, datetime) and value.tzinfo is not None,
        f"{field_name} must carry a time zone",
    )


def _validate_condition_marker(
    category: FinancialConditionCategory,
    unresolved_marker: str | None,
) -> None:
    if category is FinancialConditionCategory.AMOUNT_DIFFERENCE:
        _require(
            unresolved_marker is None,
            "an amount-difference exception carries no unresolved classification marker",
        )
    elif category is FinancialConditionCategory.MISSING_COUNTERPART:
        _require(
            unresolved_marker == UNRESOLVED_MISSING_COUNTERPART,
            "a missing-counterpart exception requires the approved unresolved marker",
        )
    else:
        _require(
            unresolved_marker == UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
            "an ambiguous-relationship exception requires the approved unresolved marker",
        )


@dataclass(frozen=True)
class ExceptionRecord:
    """One raised exception linked to its originating condition and evidence."""

    exception_id: uuid.UUID
    matching_run_id: uuid.UUID
    condition_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    evidence_packet_id: uuid.UUID
    condition_category: FinancialConditionCategory
    unresolved_marker: str | None
    created_at: datetime

    def __post_init__(self) -> None:
        _require_uuid(self.exception_id, "exception_id")
        _require_uuid(self.matching_run_id, "matching_run_id")
        _require_uuid(self.condition_id, "condition_id")
        _require_uuid(self.boundary_outcome_id, "boundary_outcome_id")
        _require_uuid(self.evidence_packet_id, "evidence_packet_id")
        _require(
            isinstance(self.condition_category, FinancialConditionCategory),
            f"unsupported condition category: {self.condition_category!r}",
        )
        _validate_condition_marker(self.condition_category, self.unresolved_marker)
        _require_timezone(self.created_at, "created_at")


@dataclass(frozen=True)
class ExceptionHistoryEvent:
    """One immutable factual system event for a raised exception."""

    history_event_id: uuid.UUID
    matching_run_id: uuid.UUID
    exception_id: uuid.UUID
    event_kind: ExceptionHistoryEventKind
    recorded_at: datetime

    def __post_init__(self) -> None:
        _require_uuid(self.history_event_id, "history_event_id")
        _require_uuid(self.matching_run_id, "matching_run_id")
        _require_uuid(self.exception_id, "exception_id")
        _require(
            isinstance(self.event_kind, ExceptionHistoryEventKind),
            f"unsupported exception history event kind: {self.event_kind!r}",
        )
        _require_timezone(self.recorded_at, "recorded_at")


__all__ = [
    "EXCEPTION_HISTORY_EVENT_KINDS",
    "ExceptionContractError",
    "ExceptionHistoryEvent",
    "ExceptionHistoryEventKind",
    "ExceptionManagementDomainError",
    "ExceptionRecord",
]
