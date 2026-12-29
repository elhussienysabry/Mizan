"""Application use case for finalizing one matching run.

The use case takes an explicit request for one existing matching run, asks the
repository to derive the approved terminal status under a parent-row lock, and
returns the stored finalization facts. Status derivation and the evidence packet
precondition live in one repository transaction so the transition is atomic.

The status matrix is fixed:

* zero comparison units reject finalization unless an explicit execution
  failure is supplied;
* all-ineligible units produce ``COMPLETED``;
* any ``Undetermined`` unit produces ``PARTIALLY_COMPLETED``;
* eligible units without an ``engine_evaluated`` outcome produce
  ``PARTIALLY_COMPLETED``;
* caller-declared outcomes never count as evaluated coverage;
* an explicit execution failure produces ``FAILED`` with recorded failure
  context.

Repeated finalization is rejected. The use case never evaluates matching rules,
creates outcomes, records evidence packets, retries, resumes, or writes any
structure except the run status, finalization time, and limitation context.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.matching import (
    FinalizedMatchingRunRecord,
    MatchingPersistenceError,
    MatchingRepository,
    MatchingRunStateError,
)


class MatchingRunFinalizationError(RuntimeError):
    """Raised when one matching run cannot be finalized."""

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
class FinalizeMatchingRunRequest:
    """One run to finalize, with an optional explicit execution failure."""

    matching_run_id: uuid.UUID
    execution_failure: str | None = None


@dataclass(frozen=True)
class MatchingRunFinalizationResult:
    """Stored terminal status, limitation context, and declared coverage."""

    matching_run_id: uuid.UUID
    run_status: str
    finalized_at: datetime
    limitation_context: dict[str, object] | None
    outcome_ids: tuple[uuid.UUID, ...]
    total_units: int
    eligible_units: int
    undetermined_units: int
    engine_evaluated_eligible_units: int
    caller_declared_outcomes: int

    @property
    def evaluated_coverage_complete(self) -> bool:
        """Return True only when every eligible unit has an engine-evaluated outcome."""
        return self.eligible_units == self.engine_evaluated_eligible_units


def _error(
    message: str,
    *,
    stage: str,
    request: object,
) -> MatchingRunFinalizationError:
    matching_run_id = None
    if isinstance(request, FinalizeMatchingRunRequest) and isinstance(
        request.matching_run_id, uuid.UUID
    ):
        matching_run_id = request.matching_run_id
    return MatchingRunFinalizationError(
        message,
        stage=stage,
        matching_run_id=matching_run_id,
    )


def _validate_request(request: object) -> FinalizeMatchingRunRequest:
    if not isinstance(request, FinalizeMatchingRunRequest):
        raise _error(
            "request must be a FinalizeMatchingRunRequest",
            stage="request_validation",
            request=request,
        )
    if not isinstance(request.matching_run_id, uuid.UUID):
        raise _error(
            "matching_run_id must be a UUID",
            stage="request_validation",
            request=request,
        )
    if request.execution_failure is not None:
        if not isinstance(request.execution_failure, str):
            raise _error(
                "execution_failure must be a string or None",
                stage="request_validation",
                request=request,
            )
        if not request.execution_failure.strip():
            raise _error(
                "execution_failure must not be blank",
                stage="request_validation",
                request=request,
            )
    return request


def _result_from_record(record: FinalizedMatchingRunRecord) -> MatchingRunFinalizationResult:
    return MatchingRunFinalizationResult(
        matching_run_id=record.matching_run_id,
        run_status=record.run_status,
        finalized_at=record.finalized_at,
        limitation_context=record.limitation_context,
        outcome_ids=record.outcome_ids,
        total_units=record.total_units,
        eligible_units=record.eligible_units,
        undetermined_units=record.undetermined_units,
        engine_evaluated_eligible_units=record.engine_evaluated_eligible_units,
        caller_declared_outcomes=record.caller_declared_outcomes,
    )


class FinalizeMatchingRunUseCase:
    """Finalize one existing RUNNING matching run atomically."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(self, request: FinalizeMatchingRunRequest) -> MatchingRunFinalizationResult:
        validated = _validate_request(request)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise MatchingRunFinalizationError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=validated.matching_run_id,
            ) from exc

        try:
            finalized_at = self._clock()
        except Exception as exc:
            raise _error(
                f"could not read finalization time: {exc}",
                stage="request_validation",
                request=validated,
            ) from exc
        if not isinstance(finalized_at, datetime):
            raise _error(
                "clock must return a datetime",
                stage="request_validation",
                request=validated,
            )
        if finalized_at.tzinfo is None:
            raise _error(
                "finalized_at must carry a time zone",
                stage="request_validation",
                request=validated,
            )

        repository = MatchingRepository(session_factory)
        try:
            record = repository.finalize_run(
                validated.matching_run_id,
                finalized_at=finalized_at,
                execution_failure=validated.execution_failure,
            )
        except MatchingRunStateError as exc:
            raise MatchingRunFinalizationError(
                f"matching run cannot be finalized: {exc}",
                stage="run_state",
                matching_run_id=validated.matching_run_id,
            ) from exc
        except MatchingPersistenceError as exc:
            raise MatchingRunFinalizationError(
                f"matching run cannot be finalized: {exc}",
                stage="finalization",
                matching_run_id=validated.matching_run_id,
            ) from exc
        except Exception as exc:
            raise MatchingRunFinalizationError(
                f"could not finalize matching run: {exc}",
                stage="finalization",
                matching_run_id=validated.matching_run_id,
            ) from exc

        return _result_from_record(record)


def finalize_matching_run(
    request: FinalizeMatchingRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> MatchingRunFinalizationResult:
    """Execute one matching run finalization with application defaults."""
    return FinalizeMatchingRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "FinalizeMatchingRunRequest",
    "FinalizeMatchingRunUseCase",
    "MatchingRunFinalizationError",
    "MatchingRunFinalizationResult",
    "finalize_matching_run",
]
