"""SQLAlchemy models for the approved ingestion persistence layer.

These tables are limited to technical ingestion evidence, configuration context,
run history, validation outcomes, and technical conditions. They do not contain
matching, reconciliation, canonical, or financial outcome structures.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Integer,
    LargeBinary,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from mizan.infrastructure.database.base import Base

SOURCE_CATEGORIES = (
    "Orders",
    "Payment Transactions",
    "Gateway Settlements",
    "Bank Transactions",
)

PROCESSING_STAGES = (
    "input_handling",
    "preservation_extraction",
    "file_validation",
    "record_validation",
    "record_release",
)


def utc_now() -> datetime:
    """Return the current timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class InputSnapshot(Base):
    """One explicitly declared input file set."""

    __tablename__ = "input_snapshot"

    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    declared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    supplied_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    period_context: Mapped[dict[str, object] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )


class SourceFile(Base):
    """One supplied file occurrence within a snapshot."""

    __tablename__ = "source_file"
    __table_args__ = (
        UniqueConstraint("snapshot_id", "file_ordinal", name="uq_source_file_snapshot_ordinal"),
        UniqueConstraint("snapshot_id", "file_id", name="uq_source_file_snapshot_file"),
        CheckConstraint("file_ordinal > 0", name="file_ordinal_positive"),
        CheckConstraint("length(supplied_file_name) > 0", name="supplied_file_name_non_empty"),
        CheckConstraint("size_bytes IS NULL OR size_bytes >= 0", name="size_bytes_non_negative"),
        CheckConstraint(
            "sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$'",
            name="sha256_hex",
        ),
        CheckConstraint(
            "source_category IS NULL OR source_category IN "
            "('Orders', 'Payment Transactions', 'Gateway Settlements', 'Bank Transactions')",
            name="source_category_allowed",
        ),
        CheckConstraint(
            "(file_content IS NULL AND size_bytes IS NULL AND sha256 IS NULL) OR "
            "(file_content IS NOT NULL AND size_bytes IS NOT NULL AND sha256 IS NOT NULL "
            "AND octet_length(file_content) = size_bytes)",
            name="content_size_hash_pairing",
        ),
        CheckConstraint(
            "extracted_header IS NULL OR jsonb_typeof(extracted_header) = 'array'",
            name="extracted_header_array",
        ),
    )

    file_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("input_snapshot.snapshot_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    file_ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    supplied_file_name: Mapped[str] = mapped_column(Text, nullable=False)
    source_category: Mapped[str | None] = mapped_column(Text, nullable=True)
    file_content: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    size_bytes: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    sha256: Mapped[str | None] = mapped_column(Text, nullable=True)
    extracted_header: Mapped[list[str] | None] = mapped_column(
        JSONB(none_as_null=True), nullable=True
    )


class RawSourceRecord(Base):
    """One preserved extracted source row."""

    __tablename__ = "raw_source_record"
    __table_args__ = (
        ForeignKeyConstraint(
            ["snapshot_id", "file_id"],
            ["source_file.snapshot_id", "source_file.file_id"],
            name="fk_raw_source_record_snapshot_file",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint("file_id", "record_ordinal", name="uq_raw_source_record_file_ordinal"),
        UniqueConstraint("snapshot_id", "record_id", name="uq_raw_source_record_snapshot_record"),
        CheckConstraint("record_ordinal > 0", name="record_ordinal_positive"),
        CheckConstraint("source_row_number > 0", name="source_row_number_positive"),
        CheckConstraint("jsonb_typeof(cells) = 'array'", name="cells_array"),
    )

    record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    file_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    record_ordinal: Mapped[int] = mapped_column(Integer, nullable=False)
    source_row_number: Mapped[int] = mapped_column(Integer, nullable=False)
    cells: Mapped[list[str]] = mapped_column(JSONB, nullable=False)


class RuleConfigurationVersion(Base):
    """Immutable ingestion/validation configuration context for a run."""

    __tablename__ = "rule_configuration_version"
    __table_args__ = (
        UniqueConstraint("version_label", name="uq_rule_configuration_version_label"),
        CheckConstraint("length(version_label) > 0", name="version_label_non_empty"),
        CheckConstraint(
            "length(configuration_format_version) > 0",
            name="configuration_format_version_non_empty",
        ),
    )

    rule_version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    version_label: Mapped[str] = mapped_column(Text, nullable=False)
    configuration_format_version: Mapped[str] = mapped_column(Text, nullable=False)
    definition_payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    provisional_label: Mapped[str | None] = mapped_column(Text, nullable=True)
    declared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ProcessingRun(Base):
    """One processing attempt bound to one snapshot and one configuration version."""

    __tablename__ = "processing_run"
    __table_args__ = (
        UniqueConstraint("run_id", "snapshot_id", name="uq_processing_run_id_snapshot"),
        CheckConstraint(
            "run_status IN ('open', 'finalized')",
            name="run_status_allowed",
        ),
        CheckConstraint(
            "(run_status = 'open' AND finalized_at IS NULL) OR "
            "(run_status = 'finalized' AND finalized_at IS NOT NULL)",
            name="run_status_finalized_pairing",
        ),
        Index("ix_processing_run_snapshot_id", "snapshot_id"),
        Index("ix_processing_run_rule_version_id", "rule_version_id"),
    )

    run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("input_snapshot.snapshot_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    rule_version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey(
            "rule_configuration_version.rule_version_id",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        nullable=False,
    )
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    run_status: Mapped[str] = mapped_column(Text, nullable=False, default="open")
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class ValidationResult(Base):
    """One run-scoped technical validation result for a file or raw record."""

    __tablename__ = "validation_result"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "snapshot_id"],
            ["processing_run.run_id", "processing_run.snapshot_id"],
            name="fk_validation_result_run_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["snapshot_id", "source_file_id"],
            ["source_file.snapshot_id", "source_file.file_id"],
            name="fk_validation_result_snapshot_file",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["snapshot_id", "raw_record_id"],
            ["raw_source_record.snapshot_id", "raw_source_record.record_id"],
            name="fk_validation_result_snapshot_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "subject_kind IN ('file', 'record')",
            name="subject_kind_allowed",
        ),
        CheckConstraint(
            "(subject_kind = 'file' AND source_file_id IS NOT NULL "
            "AND raw_record_id IS NULL AND outcome IN ('passed', 'failed')) OR "
            "(subject_kind = 'record' AND raw_record_id IS NOT NULL "
            "AND source_file_id IS NULL AND outcome IN ('valid', 'invalid', 'rejected'))",
            name="subject_outcome_allowed",
        ),
        UniqueConstraint("run_id", "source_file_id", name="uq_validation_result_run_file"),
        UniqueConstraint("run_id", "raw_record_id", name="uq_validation_result_run_record"),
        UniqueConstraint("run_id", "result_id", name="uq_validation_result_run_result"),
        Index("ix_validation_result_run_id", "run_id"),
        Index("ix_validation_result_source_file_id", "source_file_id"),
        Index("ix_validation_result_raw_record_id", "raw_record_id"),
    )

    result_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_kind: Mapped[str] = mapped_column(Text, nullable=False)
    source_file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    raw_record_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TechnicalCondition(Base):
    """One structured technical issue or observation."""

    __tablename__ = "technical_condition"
    __table_args__ = (
        ForeignKeyConstraint(
            ["run_id", "snapshot_id"],
            ["processing_run.run_id", "processing_run.snapshot_id"],
            name="fk_technical_condition_run_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["run_id", "validation_result_id"],
            ["validation_result.run_id", "validation_result.result_id"],
            name="fk_technical_condition_run_result",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["snapshot_id", "related_record_id"],
            ["raw_source_record.snapshot_id", "raw_source_record.record_id"],
            name="fk_technical_condition_snapshot_related_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint("finding_kind IN ('issue', 'observation')", name="finding_kind_allowed"),
        CheckConstraint(
            "stage IN ('input_handling', 'preservation_extraction', 'file_validation', "
            "'record_validation', 'record_release')",
            name="stage_allowed",
        ),
        CheckConstraint("length(code) > 0", name="code_non_empty"),
        CheckConstraint(
            "validation_result_id IS NOT NULL OR related_record_id IS NULL",
            name="run_level_no_record_reference",
        ),
        CheckConstraint(
            "source_row_number IS NULL OR source_row_number > 0",
            name="source_row_number_positive",
        ),
        CheckConstraint(
            "source_record_number IS NULL OR source_record_number > 0",
            name="source_record_number_positive",
        ),
        CheckConstraint(
            "related_source_row_number IS NULL OR related_source_row_number > 0",
            name="related_source_row_number_positive",
        ),
        Index("ix_technical_condition_run_id", "run_id"),
        Index("ix_technical_condition_validation_result_id", "validation_result_id"),
        Index("ix_technical_condition_related_record_id", "related_record_id"),
    )

    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    validation_result_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    finding_kind: Mapped[str] = mapped_column(Text, nullable=False)
    stage: Mapped[str] = mapped_column(Text, nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    file_name_context: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_row_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    source_record_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    field_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    original_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_record_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    related_source_row_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


__all__ = [
    "InputSnapshot",
    "ProcessingRun",
    "RawSourceRecord",
    "RuleConfigurationVersion",
    "SourceFile",
    "TechnicalCondition",
    "ValidationResult",
]
