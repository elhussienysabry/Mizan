"""Application use case for explicit Phase 8.11 run comparison requests.

Only the explicit request path is implemented. Automatic initiation remains
pending Q-3 and no reconciliation completion path calls this use case.
Comparison never modifies either source run, outcome, composition, condition,
exception, or evidence packet.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.comparison.comparator import (
    compare_runs as compare_recorded_runs,
)
from mizan.domain.comparison.contracts import (
    ComparisonInput,
    InitiationOrigin,
    RunComparisonResult,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.run_comparison import (
    RunComparisonIntegrityError,
    RunComparisonPersistenceError,
    RunComparisonRepository,
    RunComparisonStateError,
)


class RunComparisonError(RuntimeError):
    """Raised when a run comparison request cannot be executed safely."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        baseline_run_id: uuid.UUID | None = None,
        target_run_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.baseline_run_id = baseline_run_id
        self.target_run_id = target_run_id


@dataclass(frozen=True)
class RequestRunComparisonRequest:
    """Explicit ordered baseline/target comparison request."""

    baseline_run_id: uuid.UUID
    target_run_id: uuid.UUID
    requested_boundaries: tuple[ReconciliationBoundary, ...]


@dataclass(frozen=True)
class RequestRunComparisonResult:
    """Persisted or reused comparison result."""

    comparison: RunComparisonResult
    reused_existing: bool


def _validate_request(request: object) -> RequestRunComparisonRequest:
    if not isinstance(request, RequestRunComparisonRequest):
        raise RunComparisonError(
            "request must be a RequestRunComparisonRequest",
            stage="request_validation",
        )
    if not isinstance(request.baseline_run_id, uuid.UUID):
        raise RunComparisonError(
            "baseline_run_id must be a UUID",
            stage="request_validation",
        )
    if not isinstance(request.target_run_id, uuid.UUID):
        raise RunComparisonError(
            "target_run_id must be a UUID",
            stage="request_validation",
            baseline_run_id=request.baseline_run_id,
        )
    if request.baseline_run_id == request.target_run_id:
        raise RunComparisonError(
            "baseline and target must be distinct runs",
            stage="request_validation",
            baseline_run_id=request.baseline_run_id,
            target_run_id=request.target_run_id,
        )
    if not isinstance(request.requested_boundaries, tuple) or any(
        not isinstance(boundary, ReconciliationBoundary)
        for boundary in request.requested_boundaries
    ):
        raise RunComparisonError(
            "requested_boundaries must be a tuple of ReconciliationBoundary values",
            stage="request_validation",
            baseline_run_id=request.baseline_run_id,
            target_run_id=request.target_run_id,
        )
    if len(request.requested_boundaries) != len(set(request.requested_boundaries)):
        raise RunComparisonError(
            "requested_boundaries must not repeat a boundary",
            stage="request_validation",
            baseline_run_id=request.baseline_run_id,
            target_run_id=request.target_run_id,
        )
    return request


class RequestRunComparisonUseCase:
    """Execute one explicit comparison request and persist it atomically."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
        id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
        evaluator: Callable[[ComparisonInput], RunComparisonResult] = compare_recorded_runs,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._id_factory = id_factory
        self._evaluator = evaluator

    def execute(self, request: RequestRunComparisonRequest) -> RequestRunComparisonResult:
        validated = _validate_request(request)
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RunComparisonError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        try:
            created_at = self._clock()
        except Exception as exc:
            raise RunComparisonError(
                f"could not read comparison time: {exc}",
                stage="request_validation",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        if not isinstance(created_at, datetime) or created_at.tzinfo is None:
            raise RunComparisonError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            )
        try:
            comparison_id = self._id_factory()
        except Exception as exc:
            raise RunComparisonError(
                f"could not generate comparison identity: {exc}",
                stage="request_validation",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        if not isinstance(comparison_id, uuid.UUID):
            raise RunComparisonError(
                "id_factory must return a UUID",
                stage="request_validation",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            )
        repository = RunComparisonRepository(
            session_factory,
            id_factory=self._id_factory,
        )
        try:
            outcome = repository.request_comparison(
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
                requested_boundaries=validated.requested_boundaries,
                created_at=created_at,
                comparison_id=comparison_id,
                initiation_origin=InitiationOrigin.REQUESTED,
                evaluator=self._evaluator,
            )
        except RunComparisonStateError as exc:
            raise RunComparisonError(
                f"comparison run is not available: {exc}",
                stage="run_state",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        except RunComparisonIntegrityError as exc:
            raise RunComparisonError(
                f"comparison request or stored history is invalid: {exc}",
                stage="request_validation",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        except RunComparisonPersistenceError as exc:
            raise RunComparisonError(
                f"could not persist comparison atomically: {exc}",
                stage="persistence",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        except Exception as exc:
            raise RunComparisonError(
                f"could not persist comparison atomically: {exc}",
                stage="persistence",
                baseline_run_id=validated.baseline_run_id,
                target_run_id=validated.target_run_id,
            ) from exc
        return RequestRunComparisonResult(
            comparison=outcome.result,
            reused_existing=outcome.reused_existing,
        )


def request_run_comparison(
    request: RequestRunComparisonRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
    evaluator: Callable[[ComparisonInput], RunComparisonResult] = compare_recorded_runs,
) -> RequestRunComparisonResult:
    """Run one explicit comparison request with default application wiring."""
    return RequestRunComparisonUseCase(
        session_factory=session_factory,
        clock=clock,
        id_factory=id_factory,
        evaluator=evaluator,
    ).execute(request)


__all__ = [
    "RequestRunComparisonRequest",
    "RequestRunComparisonResult",
    "RequestRunComparisonUseCase",
    "RunComparisonError",
    "request_run_comparison",
]
