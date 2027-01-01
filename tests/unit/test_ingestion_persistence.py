"""Unit tests for the ingestion persistence schema, configuration, and write guards."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

import pytest
from sqlalchemy import LargeBinary
from sqlalchemy.dialects import postgresql

from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.ingestion import (
    EvidenceIntegrityError,
    IngestionPersistenceError,
    IngestionRepository,
    NewRawRecord,
    NewSourceFile,
)
from mizan.infrastructure.ingestion.schemas import INGESTION_SCHEMA_VERSION, SOURCE_SCHEMAS
from mizan.infrastructure.persistence import build_ingestion_configuration_payload

pytestmark = pytest.mark.unit

INGESTION_TABLES = {
    "input_snapshot",
    "source_file",
    "raw_source_record",
    "rule_configuration_version",
    "processing_run",
    "validation_result",
    "technical_condition",
}


class _NeverSessionFactory:
    """Fail if a repository reaches the database for preflight-invalid input."""

    def __call__(self) -> object:
        raise AssertionError("session factory must not be used for invalid input")


def _valid_bytes() -> bytes:
    return b"order_id,order_amount\nORD-1,100.00\n"


def _valid_new_file() -> NewSourceFile:
    content = _valid_bytes()
    return NewSourceFile(
        supplied_file_name="orders.csv",
        source_category="Orders",
        file_content=content,
        size_bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        extracted_header=("order_id", "order_amount"),
        records=(
            NewRawRecord(
                record_ordinal=1,
                source_row_number=2,
                cells=("ORD-1", "100.00"),
            ),
        ),
    )


def test_metadata_declares_the_seven_approved_ingestion_relations() -> None:
    assert INGESTION_TABLES <= set(Base.metadata.tables)

    source_file = Base.metadata.tables["source_file"]
    content_type = source_file.c.file_content.type
    assert isinstance(content_type, LargeBinary)
    assert content_type.compile(dialect=postgresql.dialect()) == "BYTEA"

    validation_result = Base.metadata.tables["validation_result"]
    assert {constraint.name for constraint in validation_result.constraints} >= {
        "fk_validation_result_run_snapshot",
        "fk_validation_result_snapshot_file",
        "fk_validation_result_snapshot_record",
        "uq_validation_result_run_file",
        "uq_validation_result_run_record",
    }

    technical_condition = Base.metadata.tables["technical_condition"]
    assert {constraint.name for constraint in technical_condition.constraints} >= {
        "fk_technical_condition_run_result",
        "fk_technical_condition_snapshot_related_record",
    }

    for table_name in INGESTION_TABLES:
        for column in Base.metadata.tables[table_name].columns:
            assert column.type.__class__.__name__.upper() not in {"NUMERIC", "FLOAT", "REAL"}


def test_ingestion_configuration_payload_describes_only_ingestion_validation() -> None:
    payload = build_ingestion_configuration_payload()

    assert payload["scope"] == "ingestion_validation"
    assert payload["ingestion_schema_version"] == INGESTION_SCHEMA_VERSION
    assert payload["provisional"] is True
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    assert [entry["file_name"] for entry in schemas] == [
        schema.file_name for schema in SOURCE_SCHEMAS
    ]
    assert "matching" not in json.dumps(payload).lower()
    json.dumps(payload)


def test_write_guard_rejects_mismatched_integrity_metadata_without_touching_database() -> None:
    repository = IngestionRepository(_NeverSessionFactory())  # type: ignore[arg-type]
    valid = _valid_new_file()
    now = utc_now()

    bad_digest = NewSourceFile(
        supplied_file_name=valid.supplied_file_name,
        source_category=valid.source_category,
        file_content=valid.file_content,
        size_bytes=valid.size_bytes,
        sha256="0" * 64,
        extracted_header=valid.extracted_header,
    )
    with pytest.raises(EvidenceIntegrityError):
        repository.insert_snapshot(
            declared_at=now,
            supplied_reference=None,
            period_context=None,
            files=(bad_digest,),
        )

    bad_size = NewSourceFile(
        supplied_file_name=valid.supplied_file_name,
        source_category=valid.source_category,
        file_content=valid.file_content,
        size_bytes=len(_valid_bytes()) + 1,
        sha256=valid.sha256,
        extracted_header=valid.extracted_header,
    )
    with pytest.raises(EvidenceIntegrityError):
        repository.insert_snapshot(
            declared_at=now,
            supplied_reference=None,
            period_context=None,
            files=(bad_size,),
        )

    metadata_without_bytes = NewSourceFile(
        supplied_file_name=valid.supplied_file_name,
        source_category=valid.source_category,
        file_content=None,
        size_bytes=0,
        sha256="0" * 64,
        extracted_header=None,
    )
    with pytest.raises(EvidenceIntegrityError):
        repository.insert_snapshot(
            declared_at=now,
            supplied_reference=None,
            period_context=None,
            files=(metadata_without_bytes,),
        )

    records_without_bytes = NewSourceFile(
        supplied_file_name=valid.supplied_file_name,
        source_category=valid.source_category,
        file_content=None,
        size_bytes=None,
        sha256=None,
        extracted_header=None,
        records=(
            NewRawRecord(
                record_ordinal=1,
                source_row_number=1,
                cells=("ORD-1",),
            ),
        ),
    )
    with pytest.raises(EvidenceIntegrityError):
        repository.insert_snapshot(
            declared_at=now,
            supplied_reference=None,
            period_context=None,
            files=(records_without_bytes,),
        )


def test_repository_public_surface_has_no_evidence_update_or_delete_operations() -> None:
    public_methods = {name for name in dir(IngestionRepository) if not name.startswith("_")}

    assert public_methods == {
        "finalize_run",
        "get_rule_configuration_version",
        "get_rule_configuration_version_by_label",
        "get_run",
        "get_snapshot",
        "get_source_file",
        "insert_file_validation",
        "insert_rule_configuration_version",
        "insert_run",
        "insert_run_conditions",
        "insert_snapshot",
        "list_rule_configuration_versions",
        "list_runs",
        "list_runs_for_snapshot",
        "list_technical_conditions",
        "list_validation_results",
    }


def test_write_guard_rejects_duplicate_record_ordinals_without_touching_database() -> None:
    repository = IngestionRepository(_NeverSessionFactory())  # type: ignore[arg-type]
    valid = _valid_new_file()
    duplicate_records = NewSourceFile(
        supplied_file_name=valid.supplied_file_name,
        source_category=valid.source_category,
        file_content=valid.file_content,
        size_bytes=valid.size_bytes,
        sha256=valid.sha256,
        extracted_header=valid.extracted_header,
        records=(
            NewRawRecord(record_ordinal=1, source_row_number=2, cells=("ORD-1", "100.00")),
            NewRawRecord(record_ordinal=1, source_row_number=3, cells=("ORD-2", "200.00")),
        ),
    )

    with pytest.raises(IngestionPersistenceError):
        repository.insert_snapshot(
            declared_at=datetime(2026, 1, 1, tzinfo=UTC),
            supplied_reference=None,
            period_context=None,
            files=(duplicate_records,),
        )
