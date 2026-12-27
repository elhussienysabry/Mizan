"""Application use case for ingesting and persisting one supplied directory.

The use case coordinates existing components only: it validates the supplied
input directory, initializes the configured database repository, creates or
selects one immutable ingestion/validation configuration version, runs the
read-only ingestion and validation pass, persists the resulting report through
the ingestion persistence adapter, and returns one structured execution result.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionRepository,
    RuleConfigurationVersionRecord,
)
from mizan.infrastructure.ingestion import IngestionReport, ingest_directory
from mizan.infrastructure.ingestion.schemas import INGESTION_SCHEMA_VERSION
from mizan.infrastructure.persistence import (
    IngestionPersistenceAdapter,
    build_ingestion_configuration_payload,
)

INGESTION_CONFIGURATION_VERSION_LABEL = f"ingestion-validation-{INGESTION_SCHEMA_VERSION}"


class IngestionExecutionError(RuntimeError):
    """Raised when an ingestion execution cannot be validated, run, or persisted."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


@dataclass(frozen=True)
class IngestDirectoryRequest:
    """Explicit input and context for one ingestion execution."""

    source_directory: str | Path
    snapshot_reference: str | None = None
    period_context: Mapping[str, object] | None = None
    declared_at: datetime | None = None
    snapshot_id: uuid.UUID | None = None
    rule_version_id: uuid.UUID | None = None


@dataclass(frozen=True)
class IngestionExecutionResult:
    """Structured outcome of one finalized ingestion run."""

    source_directory: Path
    snapshot_id: uuid.UUID
    run_id: uuid.UUID
    rule_version_id: uuid.UUID
    snapshot_created: bool
    run_status: str
    finalized: bool
    files_discovered: int
    recognized_files: int
    unsupported_files: int
    files_passed: int
    files_failed: int
    raw_records_preserved: int
    valid_records: int
    invalid_records: int
    rejected_records: int
    released_records: int
    technical_issue_count: int
    observation_count: int

    @property
    def finalization_status(self) -> str:
        return self.run_status

    @property
    def has_invalid_records(self) -> bool:
        return (
            self.files_failed > 0
            or self.invalid_records > 0
            or self.rejected_records > 0
        )


def _ensure_configuration_version(
    repository: IngestionRepository,
    *,
    declared_at: datetime,
) -> uuid.UUID:
    """Select the current immutable ingestion configuration or create it once."""
    payload = build_ingestion_configuration_payload()
    existing = repository.get_rule_configuration_version_by_label(
        INGESTION_CONFIGURATION_VERSION_LABEL
    )
    if existing is not None:
        if (
            existing.configuration_format_version != INGESTION_SCHEMA_VERSION
            or existing.definition_payload != payload
            or existing.provisional_label != INGESTION_SCHEMA_VERSION
        ):
            raise IngestionExecutionError(
                "existing ingestion configuration version "
                f"{INGESTION_CONFIGURATION_VERSION_LABEL!r} does not match the current "
                "ingestion/validation definition",
                stage="configuration",
            )
        return existing.rule_version_id
    return repository.insert_rule_configuration_version(
        version_label=INGESTION_CONFIGURATION_VERSION_LABEL,
        configuration_format_version=INGESTION_SCHEMA_VERSION,
        definition_payload=payload,
        provisional_label=INGESTION_SCHEMA_VERSION,
        declared_at=declared_at,
    )


class IngestDirectoryUseCase:
    """Coordinate one directory ingestion run through the approved components."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
        ingestion_runner: Callable[..., IngestionReport] = ingest_directory,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._ingestion_runner = ingestion_runner

    def execute(self, request: IngestDirectoryRequest) -> IngestionExecutionResult:
        source_directory = _validate_request(request)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
            repository = IngestionRepository(session_factory)
        except Exception as exc:
            raise IngestionExecutionError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc

        try:
            rule_version_id = self._resolve_rule_version(repository, request)
        except IngestionExecutionError:
            raise
        except Exception as exc:
            raise IngestionExecutionError(
                f"could not resolve ingestion configuration version: {exc}",
                stage="configuration",
            ) from exc

        try:
            report = self._ingestion_runner(
                source_directory,
                snapshot_reference=request.snapshot_reference,
            )
        except Exception as exc:
            raise IngestionExecutionError(
                f"ingestion and validation failed: {exc}",
                stage="ingestion",
            ) from exc

        adapter = IngestionPersistenceAdapter(repository, clock=self._clock)
        try:
            persisted = adapter.persist_report(
                report,
                rule_version_id=rule_version_id,
                snapshot_id=request.snapshot_id,
                declared_at=request.declared_at,
                period_context=request.period_context,
            )
        except Exception as exc:
            raise IngestionExecutionError(
                f"persistence or run finalization failed: {exc}",
                stage="persistence",
            ) from exc

        try:
            run = repository.get_run(persisted.run_id)
        except Exception as exc:
            raise IngestionExecutionError(
                f"could not verify run finalization: {exc}",
                stage="persistence",
            ) from exc
        if run is None or run.run_status != "finalized" or run.finalized_at is None:
            raise IngestionExecutionError(
                f"processing run {persisted.run_id} was not finalized",
                stage="persistence",
            )

        summary = report.summary
        return IngestionExecutionResult(
            source_directory=report.source_directory,
            snapshot_id=persisted.snapshot_id,
            run_id=persisted.run_id,
            rule_version_id=persisted.rule_version_id,
            snapshot_created=persisted.snapshot_created,
            run_status=run.run_status,
            finalized=True,
            files_discovered=summary.files_discovered,
            recognized_files=summary.recognized_files,
            unsupported_files=summary.unsupported_files,
            files_passed=summary.files_passed,
            files_failed=summary.files_failed,
            raw_records_preserved=summary.raw_records_preserved,
            valid_records=summary.valid_records,
            invalid_records=summary.invalid_records,
            rejected_records=summary.rejected_records,
            released_records=summary.released_records,
            technical_issue_count=summary.issue_count,
            observation_count=summary.observations,
        )

    def _resolve_rule_version(
        self,
        repository: IngestionRepository,
        request: IngestDirectoryRequest,
    ) -> uuid.UUID:
        if request.rule_version_id is not None:
            existing: RuleConfigurationVersionRecord | None = (
                repository.get_rule_configuration_version(request.rule_version_id)
            )
            if existing is None:
                raise IngestionExecutionError(
                    f"rule configuration version not found: {request.rule_version_id}",
                    stage="configuration",
                )
            return existing.rule_version_id
        return _ensure_configuration_version(
            repository,
            declared_at=self._clock(),
        )


def _validate_request(request: IngestDirectoryRequest) -> Path:
    raw_directory = request.source_directory
    if isinstance(raw_directory, str) and not raw_directory.strip():
        raise IngestionExecutionError(
            "source directory must not be empty",
            stage="input_validation",
        )
    source_directory = Path(raw_directory)
    if not source_directory.exists():
        raise IngestionExecutionError(
            f"source directory does not exist: {source_directory}",
            stage="input_validation",
        )
    if not source_directory.is_dir():
        raise IngestionExecutionError(
            f"source path is not a directory: {source_directory}",
            stage="input_validation",
        )
    if request.snapshot_reference is not None and not request.snapshot_reference.strip():
        raise IngestionExecutionError(
            "snapshot reference must not be blank when supplied",
            stage="input_validation",
        )
    if request.snapshot_id is not None and (
        request.snapshot_reference is not None
        or request.period_context is not None
        or request.declared_at is not None
    ):
        raise IngestionExecutionError(
            "snapshot context for a new snapshot cannot be supplied with an existing snapshot_id",
            stage="input_validation",
        )
    return source_directory


def run_ingestion(
    request: IngestDirectoryRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
    ingestion_runner: Callable[..., IngestionReport] = ingest_directory,
) -> IngestionExecutionResult:
    """Execute one ingestion request with the configured application defaults."""
    return IngestDirectoryUseCase(
        session_factory=session_factory,
        clock=clock,
        ingestion_runner=ingestion_runner,
    ).execute(request)


__all__ = [
    "INGESTION_CONFIGURATION_VERSION_LABEL",
    "IngestDirectoryRequest",
    "IngestDirectoryUseCase",
    "IngestionExecutionError",
    "IngestionExecutionResult",
    "run_ingestion",
]
