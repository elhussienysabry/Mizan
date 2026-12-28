"""Application use case for creating one matching run with a resolved context.

The use case does one thing: it takes an explicit request, resolves the immutable
execution context (snapshot, ingestion run, canonicalization run, and rule
configuration version), validates the declared boundaries, and asks the matching
repository to store one new RUNNING matching run in a single transaction.

Every call creates a new run. The use case never reuses, resumes, or overwrites
a previous run, and it never finalizes the run it creates. It applies no matching
rule, generates no comparison unit, and creates no candidate set.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import MatchingRunContext, ReconciliationBoundary
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
    MatchingRunRecord,
)


class MatchingRunCreationError(RuntimeError):
    """Raised when one matching run cannot be created from its declared context."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        snapshot_id: uuid.UUID | None = None,
        ingestion_run_id: uuid.UUID | None = None,
        canonicalization_run_id: uuid.UUID | None = None,
        rule_version_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.snapshot_id = snapshot_id
        self.ingestion_run_id = ingestion_run_id
        self.canonicalization_run_id = canonicalization_run_id
        self.rule_version_id = rule_version_id


@dataclass(frozen=True)
class CreateMatchingRunRequest:
    """Explicit execution context for one new matching run."""

    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    boundaries: tuple[ReconciliationBoundary, ...]


@dataclass(frozen=True)
class MatchingRunCreationResult:
    """Structured outcome of one matching run creation."""

    matching_run_id: uuid.UUID
    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    rule_version_label: str
    boundaries: tuple[ReconciliationBoundary, ...]
    run_status: str
    started_at: datetime
    finalized_at: datetime | None

    @property
    def context(self) -> MatchingRunContext:
        """Return the declared run context of the created run."""
        return MatchingRunContext(
            run_id=self.matching_run_id,
            snapshot_id=self.snapshot_id,
            rule_version_id=self.rule_version_id,
            rule_version_label=self.rule_version_label,
            boundaries=self.boundaries,
        )


def _resolve_declared_boundaries(
    declared: tuple[ReconciliationBoundary, ...],
    *,
    request: CreateMatchingRunRequest,
) -> tuple[ReconciliationBoundary, ...]:
    """Return the declared boundaries as domain values, in declared order."""
    if not declared:
        raise MatchingRunCreationError(
            "a matching run requires at least one declared boundary",
            stage="boundary_validation",
            snapshot_id=request.snapshot_id,
            ingestion_run_id=request.ingestion_run_id,
            canonicalization_run_id=request.canonicalization_run_id,
            rule_version_id=request.rule_version_id,
        )

    resolved: list[ReconciliationBoundary] = []
    for value in declared:
        try:
            boundary = ReconciliationBoundary(value)
        except ValueError as exc:
            raise MatchingRunCreationError(
                f"unknown matching boundary: {value!r}",
                stage="boundary_validation",
                snapshot_id=request.snapshot_id,
                ingestion_run_id=request.ingestion_run_id,
                canonicalization_run_id=request.canonicalization_run_id,
                rule_version_id=request.rule_version_id,
            ) from exc
        if boundary in resolved:
            raise MatchingRunCreationError(
                f"the boundary {boundary.name} is declared more than once",
                stage="boundary_validation",
                snapshot_id=request.snapshot_id,
                ingestion_run_id=request.ingestion_run_id,
                canonicalization_run_id=request.canonicalization_run_id,
                rule_version_id=request.rule_version_id,
            )
        resolved.append(boundary)
    return tuple(resolved)


def _result_from_record(record: MatchingRunRecord) -> MatchingRunCreationResult:
    return MatchingRunCreationResult(
        matching_run_id=record.matching_run_id,
        snapshot_id=record.snapshot_id,
        ingestion_run_id=record.ingestion_run_id,
        canonicalization_run_id=record.canonicalization_run_id,
        rule_version_id=record.rule_version_id,
        rule_version_label=record.rule_version_label,
        boundaries=tuple(ReconciliationBoundary(value) for value in record.declared_boundaries),
        run_status=record.run_status,
        started_at=record.started_at,
        finalized_at=record.finalized_at,
    )


class CreateMatchingRunUseCase:
    """Create one new matching run over one settled canonical context."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(self, request: CreateMatchingRunRequest) -> MatchingRunCreationResult:
        boundaries = _resolve_declared_boundaries(request.boundaries, request=request)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise MatchingRunCreationError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                snapshot_id=request.snapshot_id,
                ingestion_run_id=request.ingestion_run_id,
                canonicalization_run_id=request.canonicalization_run_id,
                rule_version_id=request.rule_version_id,
            ) from exc

        repository = MatchingRepository(session_factory)
        try:
            record = repository.create_run(
                snapshot_id=request.snapshot_id,
                ingestion_run_id=request.ingestion_run_id,
                canonicalization_run_id=request.canonicalization_run_id,
                rule_version_id=request.rule_version_id,
                boundaries=boundaries,
                started_at=self._clock(),
            )
        except MatchingPersistenceError as exc:
            raise MatchingRunCreationError(
                f"matching execution context is not usable: {exc}",
                stage="context_resolution",
                snapshot_id=request.snapshot_id,
                ingestion_run_id=request.ingestion_run_id,
                canonicalization_run_id=request.canonicalization_run_id,
                rule_version_id=request.rule_version_id,
            ) from exc
        except Exception as exc:
            raise MatchingRunCreationError(
                f"could not create matching run: {exc}",
                stage="run_creation",
                snapshot_id=request.snapshot_id,
                ingestion_run_id=request.ingestion_run_id,
                canonicalization_run_id=request.canonicalization_run_id,
                rule_version_id=request.rule_version_id,
            ) from exc

        return _result_from_record(record)


def create_matching_run(
    request: CreateMatchingRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> MatchingRunCreationResult:
    """Execute one matching run creation with the configured application defaults."""
    return CreateMatchingRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "CreateMatchingRunRequest",
    "CreateMatchingRunUseCase",
    "MatchingRunCreationError",
    "MatchingRunCreationResult",
    "create_matching_run",
]
