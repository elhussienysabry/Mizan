"""Read-only application queries for ingestion and canonicalization runs.

These queries reuse existing repository reads. They do not ingest, validate,
canonicalize, or change any stored record.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationPersistenceError,
    CanonicalizationRepository,
    CanonicalizationRunCounts,
    CanonicalizationRunRecord,
)
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionPersistenceError,
    IngestionRepository,
    ProcessingRunRecord,
    TechnicalConditionRecord,
    ValidationResultRecord,
)


class IngestionQueryError(RuntimeError):
    """Raised when an ingestion or canonicalization query cannot complete safely."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


def _resolve_factory(
    session_factory: sessionmaker[Session] | None,
) -> sessionmaker[Session]:
    try:
        return session_factory if session_factory is not None else get_session_factory()
    except Exception as exc:
        raise IngestionQueryError(
            f"could not initialize database access: {exc}",
            stage="database_initialization",
        ) from exc


@dataclass(frozen=True)
class GetIngestionRunRequest:
    """Request to retrieve one ingestion run."""

    run_id: uuid.UUID


@dataclass(frozen=True)
class GetIngestionRunResult:
    """One ingestion run and its retained processing information."""

    run: ProcessingRunRecord
    validation_results: tuple[ValidationResultRecord, ...]
    technical_conditions: tuple[TechnicalConditionRecord, ...]


class GetIngestionRunUseCase:
    """Retrieve one ingestion run with validation and technical records."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetIngestionRunRequest) -> GetIngestionRunResult:
        if not isinstance(request, GetIngestionRunRequest):
            raise IngestionQueryError(
                "request must be a GetIngestionRunRequest",
                stage="request_validation",
            )
        if not isinstance(request.run_id, uuid.UUID):
            raise IngestionQueryError("run_id must be a UUID", stage="request_validation")
        session_factory = _resolve_factory(self._session_factory)
        repository = IngestionRepository(session_factory)
        try:
            run = repository.get_run(request.run_id)
            if run is None:
                raise IngestionQueryError(
                    f"ingestion run not found: {request.run_id}",
                    stage="not_found",
                )
            validation_results = repository.list_validation_results(request.run_id)
            technical_conditions = repository.list_technical_conditions(request.run_id)
        except IngestionQueryError:
            raise
        except IngestionPersistenceError as exc:
            raise IngestionQueryError(
                f"could not read ingestion run: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise IngestionQueryError(
                f"could not read ingestion run: {exc}",
                stage="query",
            ) from exc
        return GetIngestionRunResult(
            run=run,
            validation_results=validation_results,
            technical_conditions=technical_conditions,
        )


@dataclass(frozen=True)
class ListIngestionRunsForSnapshotRequest:
    """Request to list retained ingestion runs for one snapshot."""

    snapshot_id: uuid.UUID


@dataclass(frozen=True)
class ListIngestionRunsForSnapshotResult:
    """Retained ingestion runs for one snapshot."""

    snapshot_id: uuid.UUID
    runs: tuple[ProcessingRunRecord, ...]


class ListIngestionRunsForSnapshotUseCase:
    """List retained ingestion runs for one snapshot."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(
        self, request: ListIngestionRunsForSnapshotRequest
    ) -> ListIngestionRunsForSnapshotResult:
        if not isinstance(request, ListIngestionRunsForSnapshotRequest):
            raise IngestionQueryError(
                "request must be a ListIngestionRunsForSnapshotRequest",
                stage="request_validation",
            )
        if not isinstance(request.snapshot_id, uuid.UUID):
            raise IngestionQueryError(
                "snapshot_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory)
        repository = IngestionRepository(session_factory)
        try:
            runs = repository.list_runs_for_snapshot(request.snapshot_id)
        except IngestionPersistenceError as exc:
            raise IngestionQueryError(
                f"could not list ingestion runs: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise IngestionQueryError(
                f"could not list ingestion runs: {exc}",
                stage="query",
            ) from exc
        return ListIngestionRunsForSnapshotResult(snapshot_id=request.snapshot_id, runs=runs)


@dataclass(frozen=True)
class GetCanonicalizationRunRequest:
    """Request to retrieve one canonicalization run."""

    canonicalization_run_id: uuid.UUID


@dataclass(frozen=True)
class GetCanonicalizationRunResult:
    """One canonicalization run and its stored outcome counts."""

    run: CanonicalizationRunRecord
    counts: CanonicalizationRunCounts


class GetCanonicalizationRunUseCase:
    """Retrieve one canonicalization run."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetCanonicalizationRunRequest) -> GetCanonicalizationRunResult:
        if not isinstance(request, GetCanonicalizationRunRequest):
            raise IngestionQueryError(
                "request must be a GetCanonicalizationRunRequest",
                stage="request_validation",
            )
        if not isinstance(request.canonicalization_run_id, uuid.UUID):
            raise IngestionQueryError(
                "canonicalization_run_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory)
        repository = CanonicalizationRepository(session_factory)
        try:
            run = repository.get_run(request.canonicalization_run_id)
        except CanonicalizationPersistenceError as exc:
            raise IngestionQueryError(
                f"could not read canonicalization run: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise IngestionQueryError(
                f"could not read canonicalization run: {exc}",
                stage="query",
            ) from exc
        if run is None:
            raise IngestionQueryError(
                f"canonicalization run not found: {request.canonicalization_run_id}",
                stage="not_found",
            )
        try:
            counts = repository.summarize_run_counts(run)
        except CanonicalizationPersistenceError as exc:
            raise IngestionQueryError(
                f"could not read canonicalization counts: {exc}",
                stage="query",
            ) from exc
        except Exception as exc:
            raise IngestionQueryError(
                f"could not read canonicalization counts: {exc}",
                stage="query",
            ) from exc
        return GetCanonicalizationRunResult(run=run, counts=counts)


def get_ingestion_run(
    request: GetIngestionRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> GetIngestionRunResult:
    """Retrieve one ingestion run with default application wiring."""
    return GetIngestionRunUseCase(session_factory=session_factory).execute(request)


def list_ingestion_runs_for_snapshot(
    request: ListIngestionRunsForSnapshotRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> ListIngestionRunsForSnapshotResult:
    """List ingestion runs for one snapshot with default application wiring."""
    return ListIngestionRunsForSnapshotUseCase(session_factory=session_factory).execute(request)


def get_canonicalization_run(
    request: GetCanonicalizationRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> GetCanonicalizationRunResult:
    """Retrieve one canonicalization run with default application wiring."""
    return GetCanonicalizationRunUseCase(session_factory=session_factory).execute(request)


__all__ = [
    "GetCanonicalizationRunRequest",
    "GetCanonicalizationRunResult",
    "GetCanonicalizationRunUseCase",
    "GetIngestionRunRequest",
    "GetIngestionRunResult",
    "GetIngestionRunUseCase",
    "IngestionQueryError",
    "ListIngestionRunsForSnapshotRequest",
    "ListIngestionRunsForSnapshotResult",
    "ListIngestionRunsForSnapshotUseCase",
    "get_canonicalization_run",
    "get_ingestion_run",
    "list_ingestion_runs_for_snapshot",
]
