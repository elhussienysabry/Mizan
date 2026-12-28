"""Application use cases coordinating MIZAN behavior."""

from mizan.application.use_cases.canonicalize_ingestion_run import (
    CanonicalizationExecutionError,
    CanonicalizationExecutionResult,
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
    run_canonicalization,
)
from mizan.application.use_cases.create_matching_run import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
    MatchingRunCreationError,
    MatchingRunCreationResult,
    create_matching_run,
)
from mizan.application.use_cases.ingest_directory import (
    INGESTION_CONFIGURATION_VERSION_LABEL,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    IngestionExecutionError,
    IngestionExecutionResult,
    run_ingestion,
)
from mizan.application.use_cases.record_comparison_units import (
    ComparisonUnitRecordingError,
    ComparisonUnitRecordingResult,
    DeclaredComparisonUnit,
    DeclaredComparisonUnitMember,
    RecordComparisonUnitsRequest,
    RecordComparisonUnitsUseCase,
    RecordedComparisonUnit,
    record_declared_comparison_units,
)

__all__ = [
    "INGESTION_CONFIGURATION_VERSION_LABEL",
    "CanonicalizationExecutionError",
    "CanonicalizationExecutionResult",
    "CanonicalizeIngestionRunRequest",
    "CanonicalizeIngestionRunUseCase",
    "CreateMatchingRunRequest",
    "ComparisonUnitRecordingError",
    "ComparisonUnitRecordingResult",
    "CreateMatchingRunUseCase",
    "DeclaredComparisonUnit",
    "DeclaredComparisonUnitMember",
    "IngestDirectoryRequest",
    "IngestDirectoryUseCase",
    "IngestionExecutionError",
    "IngestionExecutionResult",
    "MatchingRunCreationError",
    "MatchingRunCreationResult",
    "RecordComparisonUnitsRequest",
    "RecordComparisonUnitsUseCase",
    "RecordedComparisonUnit",
    "create_matching_run",
    "record_declared_comparison_units",
    "run_canonicalization",
    "run_ingestion",
]
