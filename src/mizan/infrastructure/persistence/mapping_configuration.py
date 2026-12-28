"""Deterministic resolution of the baseline canonicalization mapping version.

The resolver creates the immutable ``canonical-mapping-1`` version once, reuses
it only when its canonical payload and integrity hash match the approved
baseline, and fails explicitly when the same label carries a different
definition. Historical versions remain retrievable by exact ``mapping_version_id``
without consulting the label or any mutable "latest" pointer.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from datetime import datetime

from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.mapping_configuration import (
    MappingConfigurationRepository,
    MappingConfigurationVersionRecord,
)
from mizan.infrastructure.processing.canonical_json import canonical_json_bytes
from mizan.infrastructure.processing.mapping_configuration import (
    BASELINE_MAPPING_VERSION_LABEL,
    MAPPING_CONFIGURATION_FORMAT_VERSION,
    MappingConfigurationConflictError,
    MappingConfigurationError,
    MappingConfigurationNotFoundError,
    build_baseline_mapping_payload,
    mapping_definition_sha256,
)


class BaselineMappingResolver:
    """Resolve the approved baseline mapping version deterministically."""

    def __init__(
        self,
        repository: MappingConfigurationRepository,
        *,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._repository = repository
        self._clock = clock

    def resolve(
        self,
        mapping_version_id: uuid.UUID | None = None,
        *,
        declared_at: datetime | None = None,
    ) -> MappingConfigurationVersionRecord:
        """Resolve by exact version identity, or resolve/create the baseline label."""
        if mapping_version_id is not None:
            if declared_at is not None:
                raise MappingConfigurationError(
                    "declared_at is only accepted when resolving the baseline by label"
                )
            record = self._repository.get_mapping_configuration_version(mapping_version_id)
            if record is None:
                raise MappingConfigurationNotFoundError(
                    f"mapping configuration version not found: {mapping_version_id}"
                )
            return record
        return self.resolve_baseline(declared_at=declared_at)

    def resolve_baseline(
        self,
        *,
        declared_at: datetime | None = None,
    ) -> MappingConfigurationVersionRecord:
        """Return the baseline version, creating it exactly once if absent."""
        expected_payload = build_baseline_mapping_payload()
        expected_bytes = canonical_json_bytes(expected_payload)
        expected_digest = mapping_definition_sha256(expected_payload)

        existing = self._repository.get_mapping_configuration_version_by_label(
            BASELINE_MAPPING_VERSION_LABEL
        )
        if existing is not None:
            self._verify_expected(existing, expected_bytes, expected_digest)
            return existing

        timestamp = declared_at if declared_at is not None else self._clock()
        try:
            mapping_version_id = self._repository.insert_mapping_configuration_version(
                version_label=BASELINE_MAPPING_VERSION_LABEL,
                configuration_format_version=MAPPING_CONFIGURATION_FORMAT_VERSION,
                definition_payload=expected_payload,
                declared_at=timestamp,
            )
        except MappingConfigurationConflictError:
            existing = self._repository.get_mapping_configuration_version_by_label(
                BASELINE_MAPPING_VERSION_LABEL
            )
            if existing is None:
                raise
            self._verify_expected(existing, expected_bytes, expected_digest)
            return existing

        record = self._repository.get_mapping_configuration_version(mapping_version_id)
        if record is None:
            raise MappingConfigurationError(
                f"mapping configuration version not found after insert: {mapping_version_id}"
            )
        self._verify_expected(record, expected_bytes, expected_digest)
        return record

    @staticmethod
    def _verify_expected(
        record: MappingConfigurationVersionRecord,
        expected_bytes: bytes,
        expected_digest: str,
    ) -> None:
        if (
            record.configuration_format_version != MAPPING_CONFIGURATION_FORMAT_VERSION
            or record.definition_sha256 != expected_digest
            or canonical_json_bytes(record.definition_payload) != expected_bytes
        ):
            raise MappingConfigurationConflictError(
                "mapping configuration version "
                f"{BASELINE_MAPPING_VERSION_LABEL!r} ({record.mapping_version_id}) "
                "already exists with a different definition"
            )


__all__ = ["BaselineMappingResolver"]
