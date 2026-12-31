"""Application use case for recording explicit comparison declarations.

The use case records one matching run's declared identity definition and
per-boundary evaluation completeness. It never infers an anchor rule or a
boundary evaluation status, and declarations are insert-once/idempotent.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.comparison.contracts import (
    BoundaryEvaluationStatus,
    IdentityDefinition,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.run_comparison import (
    RunComparisonIntegrityError,
    RunComparisonPersistenceError,
    RunComparisonRepository,
    RunComparisonStateError,
)


class RecordComparisonContextError(RuntimeError):
    """Raised when comparison declarations cannot be recorded safely."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id


@dataclass(frozen=True)
class RecordComparisonContextRequest:
    """Explicit identity definition and boundary evaluations for one run."""

    matching_run_id: uuid.UUID
    identity_definition: IdentityDefinition
    boundary_evaluations: tuple[BoundaryEvaluationStatus, ...]


@dataclass(frozen=True)
class RecordComparisonContextResult:
    """Recorded declarations and whether identical rows already existed."""

    matching_run_id: uuid.UUID
    identity_definition: IdentityDefinition
    boundary_evaluations: tuple[BoundaryEvaluationStatus, ...]
    reused_existing: bool


def _validate_request(request: object) -> RecordComparisonContextRequest:
    if not isinstance(request, RecordComparisonContextRequest):
        raise RecordComparisonContextError(
            "request must be a RecordComparisonContextRequest",
            stage="request_validation",
        )
    if not isinstance(request.matching_run_id, uuid.UUID):
        raise RecordComparisonContextError(
            "matching_run_id must be a UUID",
            stage="request_validation",
        )
    if not isinstance(request.identity_definition, IdentityDefinition):
        raise RecordComparisonContextError(
            "identity_definition must be an IdentityDefinition",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    if not isinstance(request.boundary_evaluations, tuple) or any(
        not isinstance(item, BoundaryEvaluationStatus) for item in request.boundary_evaluations
    ):
        raise RecordComparisonContextError(
            "boundary_evaluations must be a tuple of BoundaryEvaluationStatus",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    return request


class RecordComparisonContextUseCase:
    """Record explicit comparison context for one matching run."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(self, request: RecordComparisonContextRequest) -> RecordComparisonContextResult:
        validated = _validate_request(request)
        run_id = validated.matching_run_id
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RecordComparisonContextError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=run_id,
            ) from exc
        try:
            recorded_at = self._clock()
        except Exception as exc:
            raise RecordComparisonContextError(
                f"could not read declaration time: {exc}",
                stage="request_validation",
                matching_run_id=run_id,
            ) from exc
        if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None:
            raise RecordComparisonContextError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                matching_run_id=run_id,
            )
        repository = RunComparisonRepository(session_factory)
        try:
            recorded = repository.record_context(
                matching_run_id=run_id,
                identity_definition=validated.identity_definition,
                boundary_evaluations=validated.boundary_evaluations,
                recorded_at=recorded_at,
            )
        except RunComparisonStateError as exc:
            raise RecordComparisonContextError(
                f"matching run is not available: {exc}",
                stage="run_state",
                matching_run_id=run_id,
            ) from exc
        except RunComparisonIntegrityError as exc:
            raise RecordComparisonContextError(
                f"comparison context declaration is invalid: {exc}",
                stage="declaration_validation",
                matching_run_id=run_id,
            ) from exc
        except RunComparisonPersistenceError as exc:
            raise RecordComparisonContextError(
                f"could not record comparison context atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise RecordComparisonContextError(
                f"could not record comparison context atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        return RecordComparisonContextResult(
            matching_run_id=run_id,
            identity_definition=recorded.identity_definition,
            boundary_evaluations=recorded.boundary_evaluations,
            reused_existing=recorded.reused_existing,
        )


def record_comparison_context(
    request: RecordComparisonContextRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> RecordComparisonContextResult:
    """Record explicit comparison declarations with default application wiring."""
    return RecordComparisonContextUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "RecordComparisonContextError",
    "RecordComparisonContextRequest",
    "RecordComparisonContextResult",
    "RecordComparisonContextUseCase",
    "record_comparison_context",
]
