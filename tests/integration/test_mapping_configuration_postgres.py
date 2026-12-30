"""PostgreSQL integration tests for mapping configuration persistence and resolution."""

from __future__ import annotations

import copy
import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import MappingConfigurationVersion
from mizan.infrastructure.database.repositories.mapping_configuration import (
    MappingConfigurationRepository,
)
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.persistence import BaselineMappingResolver
from mizan.infrastructure.processing import (
    BASELINE_MAPPING_VERSION_LABEL,
    MappingConfigurationConflictError,
    MappingConfigurationError,
    MappingConfigurationNotFoundError,
    MappingDefinitionError,
    MappingIntegrityError,
    build_baseline_mapping_payload,
    canonical_json_sha256,
)

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine, truncate_test_tables) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        truncate_test_tables(
            connection,
            "mapping_configuration_version",
            restart_identity=False,
        )
    return build_session_factory(migrated_engine)


@pytest.fixture
def repository(session_factory: sessionmaker[Session]) -> MappingConfigurationRepository:
    return MappingConfigurationRepository(session_factory)


def _alternate_valid_payload() -> dict[str, object]:
    payload = copy.deepcopy(build_baseline_mapping_payload())
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    fields = schemas[0]["fields"]
    assert isinstance(fields, list)
    fields[0]["target_field"], fields[1]["target_field"] = (
        fields[1]["target_field"],
        fields[0]["target_field"],
    )
    return payload


def _count_versions(session_factory: sessionmaker[Session]) -> int:
    with session_factory() as session:
        return int(session.scalar(select(func.count()).select_from(MappingConfigurationVersion)))


def test_create_and_retrieve_mapping_version_exactly(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    payload = build_baseline_mapping_payload()
    expected_digest = canonical_json_sha256(payload)
    declared_at = datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC)

    version_id = repository.insert_mapping_configuration_version(
        version_label="canonical-mapping-1",
        configuration_format_version="1",
        definition_payload=payload,
        declared_at=declared_at,
    )
    record = repository.get_mapping_configuration_version(version_id)
    by_label = repository.get_mapping_configuration_version_by_label("canonical-mapping-1")

    assert record is not None
    assert record.mapping_version_id == version_id
    assert record.version_label == "canonical-mapping-1"
    assert record.configuration_format_version == "1"
    assert record.definition_payload == payload
    assert record.definition_sha256 == expected_digest
    assert record.declared_at == declared_at
    assert by_label == record
    assert _count_versions(session_factory) == 1

    record.definition_payload["scope"] = "mutated-read-copy"
    reread = repository.get_mapping_configuration_version(version_id)
    assert reread is not None
    assert reread.definition_payload == payload


def test_exact_historical_mapping_version_retrieval(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    old_payload = build_baseline_mapping_payload()
    new_payload = _alternate_valid_payload()
    old_id = repository.insert_mapping_configuration_version(
        version_label="mapping-history-1",
        configuration_format_version="1",
        definition_payload=old_payload,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    new_id = repository.insert_mapping_configuration_version(
        version_label="mapping-history-2",
        configuration_format_version="1",
        definition_payload=new_payload,
        declared_at=datetime(2026, 1, 2, tzinfo=UTC),
    )
    resolver = BaselineMappingResolver(repository)

    old_record = resolver.resolve(old_id)
    new_record = resolver.resolve(new_id)

    assert old_record.mapping_version_id == old_id
    assert old_record.definition_payload == old_payload
    assert old_record.definition_sha256 == canonical_json_sha256(old_payload)
    assert new_record.mapping_version_id == new_id
    assert new_record.definition_payload == new_payload
    assert new_record.definition_sha256 == canonical_json_sha256(new_payload)
    assert _count_versions(session_factory) == 2


def test_duplicate_label_with_identical_definition_is_idempotent_through_resolver(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    resolver = BaselineMappingResolver(repository)
    first_at = datetime(2026, 1, 1, tzinfo=UTC)
    second_at = datetime(2026, 1, 2, tzinfo=UTC)

    first = resolver.resolve_baseline(declared_at=first_at)
    second = resolver.resolve_baseline(declared_at=second_at)

    assert first.mapping_version_id == second.mapping_version_id
    assert second == first
    assert second.declared_at == first_at
    assert _count_versions(session_factory) == 1

    with pytest.raises(MappingConfigurationConflictError):
        repository.insert_mapping_configuration_version(
            version_label=BASELINE_MAPPING_VERSION_LABEL,
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
            declared_at=second_at,
        )


def test_duplicate_label_with_different_definition_fails_explicitly(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    existing_id = repository.insert_mapping_configuration_version(
        version_label=BASELINE_MAPPING_VERSION_LABEL,
        configuration_format_version="1",
        definition_payload=_alternate_valid_payload(),
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    resolver = BaselineMappingResolver(repository)

    with pytest.raises(MappingConfigurationConflictError):
        resolver.resolve_baseline(declared_at=datetime(2026, 1, 2, tzinfo=UTC))

    assert _count_versions(session_factory) == 1
    stored = repository.get_mapping_configuration_version(existing_id)
    assert stored is not None
    assert stored.definition_payload == _alternate_valid_payload()

    with pytest.raises(MappingConfigurationConflictError):
        repository.insert_mapping_configuration_version(
            version_label=BASELINE_MAPPING_VERSION_LABEL,
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
            declared_at=datetime(2026, 1, 3, tzinfo=UTC),
        )


def test_baseline_resolver_first_creates_then_reuses_one_version(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    resolver = BaselineMappingResolver(repository)
    expected_payload = build_baseline_mapping_payload()

    first = resolver.resolve(declared_at=datetime(2026, 1, 1, 10, 0, tzinfo=UTC))
    second = resolver.resolve()

    assert first.mapping_version_id == second.mapping_version_id
    assert first.version_label == BASELINE_MAPPING_VERSION_LABEL
    assert first.configuration_format_version == "1"
    assert first.definition_payload == expected_payload
    assert first.definition_sha256 == canonical_json_sha256(expected_payload)
    assert _count_versions(session_factory) == 1


def test_resolver_by_explicit_identity_and_missing_version(
    repository: MappingConfigurationRepository,
) -> None:
    custom_id = repository.insert_mapping_configuration_version(
        version_label="custom-mapping-1",
        configuration_format_version="1",
        definition_payload=_alternate_valid_payload(),
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    resolver = BaselineMappingResolver(repository)

    resolved = resolver.resolve(custom_id)
    assert resolved.mapping_version_id == custom_id

    missing_id = uuid.uuid4()
    with pytest.raises(MappingConfigurationNotFoundError):
        resolver.resolve(missing_id)

    with pytest.raises(MappingConfigurationError):
        resolver.resolve(custom_id, declared_at=datetime(2026, 1, 1, tzinfo=UTC))


def test_invalid_mapping_definition_is_rejected_without_persisting(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    invalid_payload = build_baseline_mapping_payload()
    invalid_payload["scope"] = "not_a_mapping"

    with pytest.raises(MappingDefinitionError):
        repository.insert_mapping_configuration_version(
            version_label="invalid-mapping",
            configuration_format_version="1",
            definition_payload=invalid_payload,
            declared_at=datetime(2026, 1, 1, tzinfo=UTC),
        )

    with pytest.raises(MappingDefinitionError):
        repository.insert_mapping_configuration_version(
            version_label="unsupported-format",
            configuration_format_version="2",
            definition_payload=build_baseline_mapping_payload(),
            declared_at=datetime(2026, 1, 1, tzinfo=UTC),
        )

    assert _count_versions(session_factory) == 0


def test_tampered_stored_payload_triggers_integrity_error(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    version_id = repository.insert_mapping_configuration_version(
        version_label="canonical-mapping-1",
        configuration_format_version="1",
        definition_payload=build_baseline_mapping_payload(),
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE mapping_configuration_version "
                "SET definition_payload = jsonb_set("
                "definition_payload, '{scope}', to_jsonb('tampered'::text)) "
                "WHERE mapping_version_id = :version_id"
            ),
            {"version_id": version_id},
        )
        session.commit()

    with pytest.raises(MappingIntegrityError):
        repository.get_mapping_configuration_version(version_id)
    with pytest.raises(MappingIntegrityError):
        repository.get_mapping_configuration_version_by_label("canonical-mapping-1")


def test_tampered_stored_hash_triggers_integrity_error(
    repository: MappingConfigurationRepository,
    session_factory: sessionmaker[Session],
) -> None:
    version_id = repository.insert_mapping_configuration_version(
        version_label="canonical-mapping-1",
        configuration_format_version="1",
        definition_payload=build_baseline_mapping_payload(),
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE mapping_configuration_version "
                "SET definition_sha256 = :digest "
                "WHERE mapping_version_id = :version_id"
            ),
            {"digest": "0" * 64, "version_id": version_id},
        )
        session.commit()

    with pytest.raises(MappingIntegrityError):
        repository.get_mapping_configuration_version(version_id)
    with pytest.raises(MappingIntegrityError):
        BaselineMappingResolver(repository).resolve_baseline()


def test_mapping_repository_exposes_no_mutation_operations() -> None:
    public_methods = {
        name for name in dir(MappingConfigurationRepository) if not name.startswith("_")
    }

    assert public_methods == {
        "get_mapping_configuration_version",
        "get_mapping_configuration_version_by_label",
        "insert_mapping_configuration_version",
    }
