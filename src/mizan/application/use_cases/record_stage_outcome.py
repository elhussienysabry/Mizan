"""Application use case for recording a technical stage processing outcome."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.technical_processing.contracts import (
    ProcessingOutcome,
    StageName,
    StageProcessingOutcome,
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


class RecordStageOutcomeError(RuntimeError):
    """Raised when a technical stage outcome cannot be recorded safely."""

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
class RecordStageOutcomeRequest:
    """Request to record one stage processing outcome for one subject."""

    matching_run_id: uuid.UUID
    stage_name: StageName | str
    subject_kind: TechnicalScopeKind | str
    subject_id: uuid.UUID
    processing_outcome: ProcessingOutcome | str
    reason_code: str | None = None
    unresolved_marker: str | None = None


@dataclass(frozen=True)
class RecordStageOutcomeResult:
    """Recorded or reused stage outcome."""

    outcome: StageProcessingOutcome
    reused_existing: bool


def _enum_value(enum_type: type, value: object) -> object:
    if isinstance(value, enum_type):
        return value
    try:
        return enum_type(value)  # type: ignore[call-arg]
    except (TypeError, ValueError):
        return None


def _validate_request(request: object) -> RecordStageOutcomeRequest:
    if not isinstance(request, RecordStageOutcomeRequest):
        raise RecordStageOutcomeError(
            "request must be a RecordStageOutcomeRequest",
            stage="request_validation",
        )
    if not isinstance(request.matching_run_id, uuid.UUID):
        raise RecordStageOutcomeError(
            "matching_run_id must be a UUID",
            stage="request_validation",
        )
    if not isinstance(request.subject_id, uuid.UUID):
        raise RecordStageOutcomeError(
            "subject_id must be a UUID",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    if _enum_value(StageName, request.stage_name) is None:
        raise RecordStageOutcomeError(
            f"unsupported stage_name: {request.stage_name!r}",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    if _enum_value(TechnicalScopeKind, request.subject_kind) is None:
        raise RecordStageOutcomeError(
            f"unsupported subject_kind: {request.subject_kind!r}",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    if _enum_value(ProcessingOutcome, request.processing_outcome) is None:
        raise RecordStageOutcomeError(
            f"unsupported processing_outcome: {request.processing_outcome!r}",
            stage="request_validation",
            matching_run_id=request.matching_run_id,
        )
    for field_name in ("reason_code", "unresolved_marker"):
        value = getattr(request, field_name)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise RecordStageOutcomeError(
                f"{field_name} must be non-empty text or None",
                stage="request_validation",
                matching_run_id=request.matching_run_id,
            )
    return request


class RecordStageOutcomeUseCase:
    """Validate and record one stage outcome without changing other records."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(self, request: RecordStageOutcomeRequest) -> RecordStageOutcomeResult:
        validated = _validate_request(request)
        run_id = validated.matching_run_id
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RecordStageOutcomeError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=run_id,
            ) from exc
        try:
            recorded_at = self._clock()
        except Exception as exc:
            raise RecordStageOutcomeError(
                f"could not read recording time: {exc}",
                stage="request_validation",
                matching_run_id=run_id,
            ) from exc
        if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None:
            raise RecordStageOutcomeError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                matching_run_id=run_id,
            )

        repository = TechnicalProcessingRepository(session_factory)
        try:
            recorded = repository.record_stage_outcome(
                matching_run_id=run_id,
                stage_name=validated.stage_name,
                subject_kind=validated.subject_kind,
                subject_id=validated.subject_id,
                processing_outcome=validated.processing_outcome,
                reason_code=validated.reason_code,
                unresolved_marker=validated.unresolved_marker,
                recorded_at=recorded_at,
            )
        except TechnicalProcessingStateError as exc:
            raise RecordStageOutcomeError(
                f"technical stage outcome subject is not available: {exc}",
                stage="subject_state",
                matching_run_id=run_id,
            ) from exc
        except TechnicalProcessingIntegrityError as exc:
            raise RecordStageOutcomeError(
                f"technical stage outcome violates an integrity rule: {exc}",
                stage="integrity",
                matching_run_id=run_id,
            ) from exc
        except TechnicalProcessingPersistenceError as exc:
            raise RecordStageOutcomeError(
                f"could not persist technical stage outcome atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise RecordStageOutcomeError(
                f"could not persist technical stage outcome atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        return RecordStageOutcomeResult(
            outcome=recorded.outcome,
            reused_existing=recorded.reused_existing,
        )


def record_stage_outcome(
    request: RecordStageOutcomeRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> RecordStageOutcomeResult:
    """Record one technical stage outcome with default application wiring."""
    return RecordStageOutcomeUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "RecordStageOutcomeError",
    "RecordStageOutcomeRequest",
    "RecordStageOutcomeResult",
    "RecordStageOutcomeUseCase",
    "record_stage_outcome",
]
