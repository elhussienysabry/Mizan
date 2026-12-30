"""Application use cases for retrieving and filtering financial exceptions."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.exception_management.contracts import (
    ExceptionHistoryEvent,
    ExceptionRecord,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.exception_management import (
    FinancialExceptionIntegrityError,
    FinancialExceptionPersistenceError,
    FinancialExceptionRepository,
)


class FinancialExceptionQueryError(RuntimeError):
    """Raised when an exception query cannot complete safely."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


@dataclass(frozen=True)
class GetFinancialExceptionRequest:
    """Request to retrieve one exception and its audit history by ID."""

    exception_id: uuid.UUID


@dataclass(frozen=True)
class FinancialExceptionDetailResult:
    """One exception together with its ordered append-only audit history."""

    exception: ExceptionRecord
    history: tuple[ExceptionHistoryEvent, ...]


class GetFinancialExceptionUseCase:
    """Retrieve one exception by ID and its audit history."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetFinancialExceptionRequest) -> FinancialExceptionDetailResult:
        if not isinstance(request, GetFinancialExceptionRequest):
            raise FinancialExceptionQueryError(
                "request must be a GetFinancialExceptionRequest",
                stage="request_validation",
            )
        if not isinstance(request.exception_id, uuid.UUID):
            raise FinancialExceptionQueryError(
                "exception_id must be a UUID",
                stage="request_validation",
            )
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise FinancialExceptionQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc

        repository = FinancialExceptionRepository(session_factory)
        try:
            exception = repository.get_exception(request.exception_id)
            if exception is None:
                raise FinancialExceptionQueryError(
                    f"financial exception not found: {request.exception_id}",
                    stage="not_found",
                )
            history = repository.list_history(request.exception_id)
        except FinancialExceptionQueryError:
            raise
        except FinancialExceptionPersistenceError as exc:
            raise FinancialExceptionQueryError(
                f"could not read financial exception: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise FinancialExceptionQueryError(
                f"could not read financial exception: {exc}",
                stage="query",
            ) from exc
        return FinancialExceptionDetailResult(exception=exception, history=history)


@dataclass(frozen=True)
class ListFinancialExceptionsRequest:
    """Exact-equality origin filters for listing exceptions."""

    matching_run_id: uuid.UUID | None = None
    condition_id: uuid.UUID | None = None
    boundary_outcome_id: uuid.UUID | None = None


@dataclass(frozen=True)
class ListFinancialExceptionsResult:
    """Filtered exceptions plus a deterministic summary."""

    exceptions: tuple[ExceptionRecord, ...]
    matching_run_id: uuid.UUID | None = None
    condition_id: uuid.UUID | None = None
    boundary_outcome_id: uuid.UUID | None = None

    @property
    def summary(self) -> dict[str, object]:
        return {"exceptions_total": len(self.exceptions)}


class ListFinancialExceptionsUseCase:
    """List and filter persisted exceptions without modifying them."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListFinancialExceptionsRequest) -> ListFinancialExceptionsResult:
        if not isinstance(request, ListFinancialExceptionsRequest):
            raise FinancialExceptionQueryError(
                "request must be a ListFinancialExceptionsRequest",
                stage="request_validation",
            )
        for field_name in ("matching_run_id", "condition_id", "boundary_outcome_id"):
            value = getattr(request, field_name)
            if value is not None and not isinstance(value, uuid.UUID):
                raise FinancialExceptionQueryError(
                    f"{field_name} must be a UUID or None",
                    stage="request_validation",
                )

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise FinancialExceptionQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc

        repository = FinancialExceptionRepository(session_factory)
        try:
            exceptions = repository.list_exceptions(
                matching_run_id=request.matching_run_id,
                condition_id=request.condition_id,
                boundary_outcome_id=request.boundary_outcome_id,
            )
        except FinancialExceptionIntegrityError as exc:
            raise FinancialExceptionQueryError(
                f"invalid exception filter: {exc}",
                stage="request_validation",
            ) from exc
        except FinancialExceptionPersistenceError as exc:
            raise FinancialExceptionQueryError(
                f"could not list financial exceptions: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise FinancialExceptionQueryError(
                f"could not list financial exceptions: {exc}",
                stage="query",
            ) from exc

        return ListFinancialExceptionsResult(
            exceptions=exceptions,
            matching_run_id=request.matching_run_id,
            condition_id=request.condition_id,
            boundary_outcome_id=request.boundary_outcome_id,
        )


def get_financial_exception(
    request: GetFinancialExceptionRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> FinancialExceptionDetailResult:
    """Retrieve one financial exception with default application wiring."""
    return GetFinancialExceptionUseCase(session_factory=session_factory).execute(request)


def list_financial_exceptions(
    request: ListFinancialExceptionsRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> ListFinancialExceptionsResult:
    """List financial exceptions with default application wiring."""
    return ListFinancialExceptionsUseCase(session_factory=session_factory).execute(request)


__all__ = [
    "FinancialExceptionDetailResult",
    "FinancialExceptionQueryError",
    "GetFinancialExceptionRequest",
    "GetFinancialExceptionUseCase",
    "ListFinancialExceptionsRequest",
    "ListFinancialExceptionsResult",
    "ListFinancialExceptionsUseCase",
    "get_financial_exception",
    "list_financial_exceptions",
]
