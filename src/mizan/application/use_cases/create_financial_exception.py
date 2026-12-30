"""Application use case for raising a financial exception from a persisted condition.

The use case accepts one condition identity, validates the request and clock,
and delegates atomic creation, origin validation, idempotent reuse, and audit
history creation to the repository. It never modifies matching decisions,
originating conditions, evidence, source data, or financial amounts.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.exception_management.contracts import (
    ExceptionHistoryEvent,
    ExceptionRecord,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.exception_management import (
    FinancialExceptionIntegrityError,
    FinancialExceptionPersistenceError,
    FinancialExceptionRepository,
    FinancialExceptionStateError,
)


class CreateFinancialExceptionError(RuntimeError):
    """Raised when a financial exception cannot be created safely."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        condition_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.condition_id = condition_id


@dataclass(frozen=True)
class CreateFinancialExceptionRequest:
    """Request to raise an exception from one persisted financial condition."""

    condition_id: uuid.UUID
    matching_run_id: uuid.UUID | None = None


@dataclass(frozen=True)
class CreateFinancialExceptionResult:
    """Created or reused exception plus its immutable creation audit event."""

    exception: ExceptionRecord
    creation_event: ExceptionHistoryEvent
    reused_existing: bool


def _validate_request(
    request: object,
) -> CreateFinancialExceptionRequest:
    if not isinstance(request, CreateFinancialExceptionRequest):
        raise CreateFinancialExceptionError(
            "request must be a CreateFinancialExceptionRequest",
            stage="request_validation",
        )
    if not isinstance(request.condition_id, uuid.UUID):
        raise CreateFinancialExceptionError(
            "condition_id must be a UUID",
            stage="request_validation",
        )
    if request.matching_run_id is not None and not isinstance(request.matching_run_id, uuid.UUID):
        raise CreateFinancialExceptionError(
            "matching_run_id must be a UUID or None",
            stage="request_validation",
            condition_id=request.condition_id,
        )
    return request


class CreateFinancialExceptionUseCase:
    """Create or idempotently reuse one exception from an eligible condition."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
        id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._id_factory = id_factory

    def execute(self, request: CreateFinancialExceptionRequest) -> CreateFinancialExceptionResult:
        validated = _validate_request(request)
        condition_id = validated.condition_id

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise CreateFinancialExceptionError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                condition_id=condition_id,
            ) from exc

        try:
            created_at = self._clock()
        except Exception as exc:
            raise CreateFinancialExceptionError(
                f"could not read creation time: {exc}",
                stage="request_validation",
                condition_id=condition_id,
            ) from exc
        if not isinstance(created_at, datetime) or created_at.tzinfo is None:
            raise CreateFinancialExceptionError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                condition_id=condition_id,
            )

        try:
            exception_id = self._id_factory()
        except Exception as exc:
            raise CreateFinancialExceptionError(
                f"could not generate exception identity: {exc}",
                stage="request_validation",
                condition_id=condition_id,
            ) from exc
        if not isinstance(exception_id, uuid.UUID):
            raise CreateFinancialExceptionError(
                "id_factory must return a UUID",
                stage="request_validation",
                condition_id=condition_id,
            )

        repository = FinancialExceptionRepository(session_factory)
        try:
            created = repository.create_exception(
                condition_id=condition_id,
                exception_id=exception_id,
                created_at=created_at,
                expected_matching_run_id=validated.matching_run_id,
            )
        except FinancialExceptionStateError as exc:
            raise CreateFinancialExceptionError(
                f"financial exception origin is not available: {exc}",
                stage="condition_state",
                condition_id=condition_id,
            ) from exc
        except FinancialExceptionIntegrityError as exc:
            raise CreateFinancialExceptionError(
                f"financial exception origin is invalid: {exc}",
                stage="origin_validation",
                condition_id=condition_id,
            ) from exc
        except FinancialExceptionPersistenceError as exc:
            raise CreateFinancialExceptionError(
                f"could not persist financial exception atomically: {exc}",
                stage="persistence",
                condition_id=condition_id,
            ) from exc
        except Exception as exc:
            raise CreateFinancialExceptionError(
                f"could not persist financial exception atomically: {exc}",
                stage="persistence",
                condition_id=condition_id,
            ) from exc

        return CreateFinancialExceptionResult(
            exception=created.exception,
            creation_event=created.creation_event,
            reused_existing=created.reused_existing,
        )


def create_financial_exception(
    request: CreateFinancialExceptionRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> CreateFinancialExceptionResult:
    """Run one financial exception creation with default application wiring."""
    return CreateFinancialExceptionUseCase(
        session_factory=session_factory,
        clock=clock,
        id_factory=id_factory,
    ).execute(request)


__all__ = [
    "CreateFinancialExceptionError",
    "CreateFinancialExceptionRequest",
    "CreateFinancialExceptionResult",
    "CreateFinancialExceptionUseCase",
    "create_financial_exception",
]
