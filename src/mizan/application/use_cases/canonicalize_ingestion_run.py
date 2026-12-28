"""Application use case for canonicalizing one finalized ingestion run.

The use case coordinates existing components only: it resolves one immutable,
integrity-verified mapping configuration version, creates a new
canonicalization run bound to a finalized ingestion run, checks run/file-level
mapping and source-schema compatibility before processing records, transforms
each eligible valid record independently, persists successful canonical records
and failure outcomes in their own transactions, and finalizes the run in a
separate transaction only after complete consistent coverage is verified.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.canonical_records import (
    CanonicalRecordRepository,
)
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationRepository,
    EligibleRecord,
)
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionRepository,
    RuleConfigurationVersionRecord,
)
from mizan.infrastructure.database.repositories.mapping_configuration import (
    MappingConfigurationRepository,
)
from mizan.infrastructure.persistence.canonicalization import (
    build_failed_outcome,
    build_success_bundle,
    record_result_from_eligible,
)
from mizan.infrastructure.persistence.mapping_configuration import (
    BaselineMappingResolver,
)
from mizan.infrastructure.processing.transformation import (
    CanonicalTransformationEngine,
    TransformationConfigurationError,
    TransformationOutcome,
)


class CanonicalizationExecutionError(RuntimeError):
    """Raised when a canonicalization execution fails at run/file level."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        canonicalization_run_id: uuid.UUID | None = None,
        ingestion_run_id: uuid.UUID | None = None,
        mapping_version_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.canonicalization_run_id = canonicalization_run_id
        self.ingestion_run_id = ingestion_run_id
        self.mapping_version_id = mapping_version_id


@dataclass(frozen=True)
class CanonicalizeIngestionRunRequest:
    """Explicit ingestion run and optional exact mapping version for one execution."""

    ingestion_run_id: uuid.UUID
    mapping_version_id: uuid.UUID | None = None


@dataclass(frozen=True)
class CanonicalizationExecutionResult:
    """Structured outcome of one finalized canonicalization run."""

    canonicalization_run_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    mapping_version_id: uuid.UUID
    run_status: str
    finalized: bool
    eligible_records: int
    successful_records: int
    failed_records: int
    canonical_records: int
    started_at: datetime
    finalized_at: datetime | None


def _extract_ingestion_schema_version(
    configuration: RuleConfigurationVersionRecord,
) -> str:
    payload = configuration.definition_payload
    if not isinstance(payload, dict):
        raise ValueError("bound ingestion configuration payload is not a JSON object")
    schema_version = payload.get("ingestion_schema_version")
    if not isinstance(schema_version, str) or not schema_version.strip():
        raise ValueError(
            "bound ingestion configuration does not declare an explicit " "ingestion_schema_version"
        )
    return schema_version


def _validate_eligible_source_files(
    engine: CanonicalTransformationEngine,
    eligible_records: tuple[EligibleRecord, ...],
    *,
    ingestion_schema_version: str,
) -> None:
    seen_file_ids: set[uuid.UUID] = set()
    for record in eligible_records:
        if record.file_id in seen_file_ids:
            continue
        seen_file_ids.add(record.file_id)
        if record.source_category is None:
            raise TransformationConfigurationError(
                f"{record.file_name} source category is missing from preserved file context"
            )
        header = record.extracted_header if record.extracted_header is not None else ()
        engine.validate_source_compatibility(
            file_name=record.file_name,
            header=header,
            ingestion_schema_version=ingestion_schema_version,
            source_category=record.source_category,
        )


class CanonicalizeIngestionRunUseCase:
    """Coordinate one canonicalization execution over a finalized ingestion run."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(
        self,
        request: CanonicalizeIngestionRunRequest,
    ) -> CanonicalizationExecutionResult:
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise CanonicalizationExecutionError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                ingestion_run_id=request.ingestion_run_id,
                mapping_version_id=request.mapping_version_id,
            ) from exc

        ingestion_repository = IngestionRepository(session_factory)
        mapping_repository = MappingConfigurationRepository(session_factory)
        canonicalization_repository = CanonicalizationRepository(session_factory)
        canonical_record_repository = CanonicalRecordRepository(session_factory)

        try:
            mapping_resolver = BaselineMappingResolver(
                mapping_repository,
                clock=self._clock,
            )
            mapping = mapping_resolver.resolve(request.mapping_version_id)
        except Exception as exc:
            raise CanonicalizationExecutionError(
                f"could not resolve mapping configuration version: {exc}",
                stage="mapping_resolution",
                ingestion_run_id=request.ingestion_run_id,
                mapping_version_id=request.mapping_version_id,
            ) from exc

        try:
            run = canonicalization_repository.create_run(
                ingestion_run_id=request.ingestion_run_id,
                mapping_version_id=mapping.mapping_version_id,
                started_at=self._clock(),
            )
        except Exception as exc:
            raise CanonicalizationExecutionError(
                f"could not create canonicalization run: {exc}",
                stage="run_creation",
                ingestion_run_id=request.ingestion_run_id,
                mapping_version_id=mapping.mapping_version_id,
            ) from exc

        run_id = run.canonicalization_run_id
        try:
            ingestion_run = ingestion_repository.get_run(run.ingestion_run_id)
            if ingestion_run is None:
                raise ValueError(f"ingestion run not found: {run.ingestion_run_id}")
            configuration = ingestion_repository.get_rule_configuration_version(
                ingestion_run.rule_version_id
            )
            if configuration is None:
                raise ValueError(
                    "bound ingestion configuration version not found: "
                    f"{ingestion_run.rule_version_id}"
                )
            ingestion_schema_version = _extract_ingestion_schema_version(configuration)
            engine = CanonicalTransformationEngine(mapping)
            eligible_records = canonicalization_repository.list_eligible_records(
                run.ingestion_run_id
            )
            _validate_eligible_source_files(
                engine,
                eligible_records,
                ingestion_schema_version=ingestion_schema_version,
            )
        except Exception as exc:
            raise CanonicalizationExecutionError(
                f"preflight compatibility check failed: {exc}",
                stage="preflight",
                canonicalization_run_id=run_id,
                ingestion_run_id=run.ingestion_run_id,
                mapping_version_id=run.mapping_version_id,
            ) from exc

        for eligible in eligible_records:
            try:
                record_result = record_result_from_eligible(eligible)
                transformation_result = engine.transform(record_result)
                recorded_at = self._clock()
                if transformation_result.outcome is TransformationOutcome.CANONICALIZED:
                    root, detail, outcome = build_success_bundle(
                        canonicalization_run_id=run_id,
                        eligible=eligible,
                        result=transformation_result,
                        recorded_at=recorded_at,
                    )
                    canonical_record_repository.insert_successful_record(
                        canonical_record=root,
                        details=[detail],
                        outcome=outcome,
                    )
                else:
                    failed_outcome = build_failed_outcome(
                        canonicalization_run_id=run_id,
                        eligible=eligible,
                        result=transformation_result,
                        recorded_at=recorded_at,
                    )
                    canonicalization_repository.insert_failed_outcome(outcome=failed_outcome)
            except Exception as exc:
                raise CanonicalizationExecutionError(
                    f"record canonicalization failed: {exc}",
                    stage="record_processing",
                    canonicalization_run_id=run_id,
                    ingestion_run_id=run.ingestion_run_id,
                    mapping_version_id=run.mapping_version_id,
                ) from exc

        try:
            finalization = canonicalization_repository.finalize_run(
                canonicalization_run_id=run_id,
                finalized_at=self._clock(),
            )
        except Exception as exc:
            raise CanonicalizationExecutionError(
                f"canonicalization run finalization failed: {exc}",
                stage="finalization",
                canonicalization_run_id=run_id,
                ingestion_run_id=run.ingestion_run_id,
                mapping_version_id=run.mapping_version_id,
            ) from exc

        return CanonicalizationExecutionResult(
            canonicalization_run_id=finalization.canonicalization_run_id,
            ingestion_run_id=finalization.ingestion_run_id,
            mapping_version_id=finalization.mapping_version_id,
            run_status=finalization.run_status,
            finalized=True,
            eligible_records=finalization.eligible_records,
            successful_records=finalization.successful_records,
            failed_records=finalization.failed_records,
            canonical_records=finalization.canonical_records,
            started_at=run.started_at,
            finalized_at=finalization.finalized_at,
        )


def run_canonicalization(
    request: CanonicalizeIngestionRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> CanonicalizationExecutionResult:
    """Execute one canonicalization request with the configured application defaults."""
    return CanonicalizeIngestionRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "CanonicalizationExecutionError",
    "CanonicalizationExecutionResult",
    "CanonicalizeIngestionRunRequest",
    "CanonicalizeIngestionRunUseCase",
    "run_canonicalization",
]
