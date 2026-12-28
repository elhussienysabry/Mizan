"""Persistence adapters connecting domain/infrastructure models to repositories."""

from mizan.infrastructure.persistence.canonicalization import (
    build_failed_outcome,
    build_success_bundle,
    record_result_from_eligible,
)
from mizan.infrastructure.persistence.ingestion import (
    IngestionPersistenceAdapter,
    PersistedIngestionRun,
    SnapshotMismatchError,
    build_ingestion_configuration_payload,
)
from mizan.infrastructure.persistence.mapping_configuration import (
    BaselineMappingResolver,
)

__all__ = [
    "BaselineMappingResolver",
    "IngestionPersistenceAdapter",
    "PersistedIngestionRun",
    "SnapshotMismatchError",
    "build_failed_outcome",
    "build_ingestion_configuration_payload",
    "build_success_bundle",
    "record_result_from_eligible",
]
