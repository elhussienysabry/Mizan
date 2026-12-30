"""Pure domain contracts for exception management."""

from mizan.domain.exception_management.contracts import (
    EXCEPTION_HISTORY_EVENT_KINDS,
    ExceptionContractError,
    ExceptionHistoryEvent,
    ExceptionHistoryEventKind,
    ExceptionManagementDomainError,
    ExceptionRecord,
)

__all__ = [
    "EXCEPTION_HISTORY_EVENT_KINDS",
    "ExceptionContractError",
    "ExceptionHistoryEvent",
    "ExceptionHistoryEventKind",
    "ExceptionManagementDomainError",
    "ExceptionRecord",
]
