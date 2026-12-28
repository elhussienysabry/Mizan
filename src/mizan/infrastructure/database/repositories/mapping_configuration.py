"""Insert/read repository for immutable canonicalization mapping versions.

Mapping versions are insert-only. Insert computes the SHA-256 digest from the
canonical JSON representation of the complete definition payload. Every read
re-verifies the stored payload against the stored digest and rejects mismatch.
There are no update or delete operations on declared mapping versions.
"""

from __future__ import annotations

import copy
import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import (
    MappingConfigurationVersion,
)
from mizan.infrastructure.processing.canonical_json import (
    CanonicalJsonError,
    canonical_json_sha256,
)
from mizan.infrastructure.processing.mapping_configuration import (
    MappingConfigurationConflictError,
    MappingConfigurationError,
    MappingIntegrityError,
    mapping_definition_sha256,
    validate_mapping_definition,
)


@dataclass(frozen=True)
class MappingConfigurationVersionRecord:
    """Read view of one immutable mapping configuration version."""

    mapping_version_id: uuid.UUID
    version_label: str
    configuration_format_version: str
    definition_payload: dict[str, object]
    definition_sha256: str
    declared_at: datetime


def verify_mapping_configuration_row(
    row: MappingConfigurationVersion,
) -> MappingConfigurationVersionRecord:
    """Verify one loaded mapping row and return its immutable read view.

    This module-level helper is shared by repositories that must verify mapping
    integrity inside their own transaction without opening a second session.
    """
    payload = copy.deepcopy(row.definition_payload)
    try:
        actual_digest = canonical_json_sha256(payload)
    except CanonicalJsonError as exc:
        raise MappingIntegrityError(
            f"mapping configuration version {row.mapping_version_id} has an "
            f"invalid stored definition: {exc}"
        ) from exc
    if actual_digest != row.definition_sha256:
        raise MappingIntegrityError(
            f"mapping configuration version {row.mapping_version_id} definition "
            "does not match its stored SHA-256"
        )
    validate_mapping_definition(
        payload,
        configuration_format_version=row.configuration_format_version,
    )
    return MappingConfigurationVersionRecord(
        mapping_version_id=row.mapping_version_id,
        version_label=row.version_label,
        configuration_format_version=row.configuration_format_version,
        definition_payload=payload,
        definition_sha256=row.definition_sha256,
        declared_at=row.declared_at,
    )


class MappingConfigurationRepository:
    """Repository for immutable canonicalization mapping configuration versions."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def insert_mapping_configuration_version(
        self,
        *,
        version_label: str,
        configuration_format_version: str,
        definition_payload: dict[str, object],
        declared_at: datetime,
    ) -> uuid.UUID:
        """Validate, hash, and insert a new immutable mapping version."""
        if not isinstance(version_label, str) or not version_label:
            raise MappingConfigurationError("mapping version_label must be non-empty")
        validate_mapping_definition(
            definition_payload,
            configuration_format_version=configuration_format_version,
        )
        payload = copy.deepcopy(definition_payload)
        digest = mapping_definition_sha256(payload)
        mapping_version_id = uuid.uuid4()

        try:
            with session_scope(self._session_factory) as session:
                existing = session.scalar(
                    select(MappingConfigurationVersion.mapping_version_id).where(
                        MappingConfigurationVersion.version_label == version_label
                    )
                )
                if existing is not None:
                    raise MappingConfigurationConflictError(
                        f"mapping configuration version label already exists: {version_label!r}"
                    )
                session.add(
                    MappingConfigurationVersion(
                        mapping_version_id=mapping_version_id,
                        version_label=version_label,
                        configuration_format_version=configuration_format_version,
                        definition_payload=payload,
                        definition_sha256=digest,
                        declared_at=declared_at,
                    )
                )
                session.flush()
        except IntegrityError as exc:
            raise MappingConfigurationConflictError(
                f"mapping configuration version label already exists: {version_label!r}"
            ) from exc
        return mapping_version_id

    def get_mapping_configuration_version(
        self,
        mapping_version_id: uuid.UUID,
    ) -> MappingConfigurationVersionRecord | None:
        """Read one mapping version by exact identity and verify integrity."""
        with self._session_factory() as session:
            row = session.get(MappingConfigurationVersion, mapping_version_id)
            return verify_mapping_configuration_row(row) if row is not None else None

    def get_mapping_configuration_version_by_label(
        self,
        version_label: str,
    ) -> MappingConfigurationVersionRecord | None:
        """Read one mapping version by its unique label and verify integrity."""
        with self._session_factory() as session:
            row = session.scalar(
                select(MappingConfigurationVersion).where(
                    MappingConfigurationVersion.version_label == version_label
                )
            )
            return verify_mapping_configuration_row(row) if row is not None else None


__all__ = [
    "MappingConfigurationRepository",
    "MappingConfigurationVersionRecord",
    "verify_mapping_configuration_row",
]
