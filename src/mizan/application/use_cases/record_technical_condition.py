"""Application use case for recording a technical processing condition."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.technical_processing.contracts import (
    TechnicalProcessingCondition,
    TechnicalScopeKind,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.technical_processing import (
    TechnicalProcessingIntegrityError,
    TechnicalProcessingPersistenceError,
    TechnicalProcessingRepository,
    TechnicalProcessingStateError,
)


class RecordTechnicalConditionError(RuntimeError):
    """Raised when a technical processing condition cannot be recorded safely."""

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
class RecordTechnicalConditionRequest:
    """Request to record one technical condition for one subject target."""

    matching_run_id: uuid.UUID
    subject_kind: TechnicalScopeKind | str
    subject_id: uuid.UUID
    condition_code: str | None = None
    unresolved_marker: str | None = None
    condition_id: uuid.UUID | None = None


@dataclass(frozen=True)
class RecordTechnicalConditionResult:
    """Recorded or reused technical condition."""

    condition: TechnicalProcessingCondition
    reused_existing: bool


def _validate_request(request: object) -> RecordTechnicalConditionRequest:
    if not isinstance(request, RecordTechnicalConditionRequest):
        raise RecordTechnicalConditionError(
            "request must be a RecordTechnicalConditionRequest",
            stage="request_validation",
        )
    if not isinstance(request.matching_run_id, uuid.UUID):
        raise RecordTechnicalConditionError(
            "matching_run_id must be a UUID",
            stage="request_validation",
        )
    if not isinstance(request.subject_id, uuid.UUID):
        raise RecordTechnicalConditionError(
            "subject_id must be a UUID",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    if not isinstance(request.subject_kind, TechnicalScopeKind):
        try:
            TechnicalScopeKind(request.subject_kind)
        except (TypeError, ValueError) as exc:
            raise RecordTechnicalConditionError(
                f"unsupported subject_kind: {request.subject_kind!r}",
                stage="request_validation",
                matching_run_id=request.matching_run_id,
            ) from exc
    if request.condition_id is not None and not isinstance(request.condition_id, uuid.UUID):
        raise RecordTechnicalConditionError(
            "condition_id must be a UUID or None",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    for field_name in ("condition_code", "unresolved_marker"):
        value = getattr(request, field_name)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise RecordTechnicalConditionError(
                f"{field_name} must be non-empty text or None",
                stage="request_validation",
                matching_run_id=request.matching_run_id,
            )
    return request


class RecordTechnicalConditionUseCase:
    """Validate and record one technical condition without changing other data."""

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

    def execute(self, request: RecordTechnicalConditionRequest) -> RecordTechnicalConditionResult:
        validated = _validate_request(request)
        run_id = validated.matching_run_id
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RecordTechnicalConditionError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=run_id,
            ) from exc
        try:
            recorded_at = self._clock()
        except Exception as exc:
            raise RecordTechnicalConditionError(
                f"could not read recording time: {exc}",
                stage="request_validation",
                matching_run_id=run_id,
            ) from exc
        if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None:
            raise RecordTechnicalConditionError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                matching_run_id=run_id,
            )
        condition_id = validated.condition_id
        if condition_id is None:
            try:
                condition_id = self._id_factory()
            except Exception as exc:
                raise RecordTechnicalConditionError(
                    f"could not generate condition identity: {exc}",
                    stage="request_validation",
                    matching_run_id=run_id,
                ) from exc
            if not isinstance(condition_id, uuid.UUID):
                raise RecordTechnicalConditionError(
                    "id_factory must return a UUID",
                    stage="request_validation",
                    matching_run_id=run_id,
                )

        repository = TechnicalProcessingRepository(session_factory)
        try:
            recorded = repository.record_technical_condition(
                matching_run_id=run_id,
                subject_kind=validated.subject_kind,
                subject_id=validated.subject_id,
                condition_code=validated.condition_code,
                unresolved_marker=validated.unresolved_marker,
                condition_id=condition_id,
                recorded_at=recorded_at,
            )
        except TechnicalProcessingStateError as exc:
            raise RecordTechnicalConditionError(
                f"technical condition subject is not available: {exc}",
                stage="subject_state",
                matching_run_id=run_id,
            ) from exc
        except TechnicalProcessingIntegrityError as exc:
            raise RecordTechnicalConditionError(
                f"technical condition violates an integrity rule: {exc}",
                stage="integrity",
                matching_run_id=run_id,
            ) from exc
        except TechnicalProcessingPersistenceError as exc:
            raise RecordTechnicalConditionError(
                f"could not persist technical condition atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise RecordTechnicalConditionError(
                f"could not persist technical condition atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        return RecordTechnicalConditionResult(
            condition=recorded.condition,
            reused_existing=recorded.reused_existing,
        )


def record_technical_condition(
    request: RecordTechnicalConditionRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> RecordTechnicalConditionResult:
    """Record one technical condition with default application wiring."""
    return RecordTechnicalConditionUseCase(
        session_factory=session_factory,
        clock=clock,
        id_factory=id_factory,
    ).execute(request)


__all__ = [
    "RecordTechnicalConditionError",
    "RecordTechnicalConditionRequest",
    "RecordTechnicalConditionResult",
    "RecordTechnicalConditionUseCase",
    "record_technical_condition",
]
