"""SQLAlchemy models for the approved canonical processing persistence layer.

These tables are limited to immutable mapping versions, canonicalization runs,
transformation outcomes, the shared canonical-record root, and the five typed
canonical record detail tables. They contain no matching, reconciliation,
investigation, or financial adjustment structures.
"""

from __future__ import annotations

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from mizan.infrastructure.database.base import Base

CANONICAL_RECORD_TYPES = (
    "CanonicalOrder",
    "CanonicalPaymentEvent",
    "CanonicalSettlementBatch",
    "CanonicalSettlementLine",
    "CanonicalBankTransaction",
)

CANONICALIZATION_RUN_STATUSES = (
    "RUNNING",
    "COMPLETED",
    "PARTIALLY_COMPLETED",
    "FAILED",
)

TRANSFORMATION_OUTCOMES = (
    "CANONICALIZED",
    "TRANSFORMATION_FAILED",
)

TRANSFORMATION_FAILURE_STAGES = (
    "parsing",
    "type_conversion",
    "field_mapping",
    "canonical_model_construction",
)


class MappingConfigurationVersion(Base):
    """One immutable canonicalization mapping definition and integrity hash."""

    __tablename__ = "mapping_configuration_version"
    __table_args__ = (
        UniqueConstraint("version_label", name="uq_mapping_configuration_version_label"),
        CheckConstraint("length(version_label) > 0", name="version_label_non_empty"),
        CheckConstraint(
            "length(configuration_format_version) > 0",
            name="format_version_non_empty",
        ),
        CheckConstraint(
            "jsonb_typeof(definition_payload) = 'object'", name="definition_payload_object"
        ),
        CheckConstraint(
            "definition_sha256 ~ '^[0-9a-f]{64}$'",
            name="definition_sha256_hex",
        ),
    )

    mapping_version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    version_label: Mapped[str] = mapped_column(Text, nullable=False)
    configuration_format_version: Mapped[str] = mapped_column(Text, nullable=False)
    definition_payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    definition_sha256: Mapped[str] = mapped_column(Text, nullable=False)
    declared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CanonicalizationRun(Base):
    """One canonicalization execution bound to an ingestion run and mapping version."""

    __tablename__ = "canonicalization_run"
    __table_args__ = (
        ForeignKeyConstraint(
            ["mapping_version_id"],
            ["mapping_configuration_version.mapping_version_id"],
            name="fk_canonicalization_run_mapping_version",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "run_status IN ('RUNNING', 'COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED')",
            name="run_status_allowed",
        ),
        CheckConstraint(
            "(run_status = 'RUNNING' AND finalized_at IS NULL) OR "
            "(run_status IN ('COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED') "
            "AND finalized_at IS NOT NULL)",
            name="run_status_finalized_pairing",
        ),
        Index("ix_canonicalization_run_ingestion_run_id", "ingestion_run_id"),
        Index("ix_canonicalization_run_mapping_version_id", "mapping_version_id"),
    )

    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    ingestion_run_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("processing_run.run_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    mapping_version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    run_status: Mapped[str] = mapped_column(Text, nullable=False, default="RUNNING")
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class CanonicalRecord(Base):
    """Shared provenance and identity root for one successful canonical record."""

    __tablename__ = "canonical_record"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonicalization_run_id"],
            ["canonicalization_run.canonicalization_run_id"],
            name="fk_canonical_record_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["ingestion_validation_result_id"],
            ["validation_result.result_id"],
            name="fk_canonical_record_validation_result",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "canonical_record_type IN ('CanonicalOrder', 'CanonicalPaymentEvent', "
            "'CanonicalSettlementBatch', 'CanonicalSettlementLine', "
            "'CanonicalBankTransaction')",
            name="canonical_record_type_allowed",
        ),
        UniqueConstraint(
            "canonicalization_run_id",
            "source_record_id",
            name="uq_canonical_record_run_source_record",
        ),
        UniqueConstraint(
            "canonical_record_id",
            "canonical_record_type",
            name="uq_canonical_record_id_type",
        ),
        UniqueConstraint(
            "canonicalization_run_id",
            "source_record_id",
            "ingestion_validation_result_id",
            "canonical_record_id",
            name="uq_canonical_record_outcome_link",
        ),
    )

    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    source_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("raw_source_record.record_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    ingestion_validation_result_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    canonical_record_type: Mapped[str] = mapped_column(Text, nullable=False)


class TransformationOutcome(Base):
    """One success or failure outcome for an eligible raw record in a run."""

    __tablename__ = "transformation_outcome"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonicalization_run_id"],
            ["canonicalization_run.canonicalization_run_id"],
            name="fk_transformation_outcome_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["ingestion_validation_result_id"],
            ["validation_result.result_id"],
            name="fk_transformation_outcome_validation_result",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            [
                "canonicalization_run_id",
                "source_record_id",
                "ingestion_validation_result_id",
                "canonical_record_id",
            ],
            [
                "canonical_record.canonicalization_run_id",
                "canonical_record.source_record_id",
                "canonical_record.ingestion_validation_result_id",
                "canonical_record.canonical_record_id",
            ],
            name="fk_transformation_outcome_canonical_record_link",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "outcome IN ('CANONICALIZED', 'TRANSFORMATION_FAILED')",
            name="outcome_allowed",
        ),
        CheckConstraint(
            "failure_stage IS NULL OR failure_stage IN "
            "('parsing', 'type_conversion', 'field_mapping', "
            "'canonical_model_construction')",
            name="failure_stage_allowed",
        ),
        CheckConstraint(
            "failure_code IS NULL OR length(failure_code) > 0",
            name="failure_code_non_empty",
        ),
        CheckConstraint(
            "failure_message IS NULL OR length(failure_message) > 0",
            name="failure_message_non_empty",
        ),
        CheckConstraint(
            "(outcome = 'CANONICALIZED' AND canonical_record_id IS NOT NULL "
            "AND failure_stage IS NULL AND failure_code IS NULL "
            "AND failure_message IS NULL AND failure_field_name IS NULL "
            "AND failure_original_value IS NULL) OR "
            "(outcome = 'TRANSFORMATION_FAILED' AND canonical_record_id IS NULL "
            "AND failure_stage IS NOT NULL AND failure_code IS NOT NULL "
            "AND length(failure_code) > 0 AND failure_message IS NOT NULL "
            "AND length(failure_message) > 0)",
            name="outcome_consistency",
        ),
        UniqueConstraint(
            "canonicalization_run_id",
            "source_record_id",
            name="uq_transformation_outcome_run_source_record",
        ),
        UniqueConstraint(
            "canonical_record_id",
            name="uq_transformation_outcome_canonical_record_id",
        ),
    )

    outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    source_record_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("raw_source_record.record_id", ondelete="RESTRICT", onupdate="RESTRICT"),
        nullable=False,
    )
    ingestion_validation_result_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), nullable=False
    )
    outcome: Mapped[str] = mapped_column(Text, nullable=False)
    canonical_record_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    failure_stage: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_field_name: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_original_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class CanonicalOrder(Base):
    """Typed canonical order details."""

    __tablename__ = "canonical_order"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            ["canonical_record.canonical_record_id", "canonical_record.canonical_record_type"],
            name="fk_canonical_order_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "canonical_record_type = 'CanonicalOrder'",
            name="canonical_record_type_matches",
        ),
    )

    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_type: Mapped[str] = mapped_column(Text, nullable=False)
    order_id: Mapped[str] = mapped_column(Text, nullable=False)
    order_reference: Mapped[str] = mapped_column(Text, nullable=False)
    order_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    order_status: Mapped[str] = mapped_column(Text, nullable=False)
    order_amount: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)


class CanonicalPaymentEvent(Base):
    """Typed canonical payment event details."""

    __tablename__ = "canonical_payment_event"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            ["canonical_record.canonical_record_id", "canonical_record.canonical_record_type"],
            name="fk_canonical_payment_event_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "canonical_record_type = 'CanonicalPaymentEvent'",
            name="canonical_record_type_matches",
        ),
        CheckConstraint(
            "(merchant_order_reference_available = TRUE "
            "AND merchant_order_reference IS NOT NULL) OR "
            "(merchant_order_reference_available = FALSE "
            "AND merchant_order_reference IS NULL)",
            name="merchant_order_reference_pairing",
        ),
    )

    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_type: Mapped[str] = mapped_column(Text, nullable=False)
    payment_id: Mapped[str] = mapped_column(Text, nullable=False)
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    event_status: Mapped[str] = mapped_column(Text, nullable=False)
    event_amount: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)
    gateway_reference: Mapped[str] = mapped_column(Text, nullable=False)
    event_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    merchant_order_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    merchant_order_reference_available: Mapped[bool] = mapped_column(Boolean, nullable=False)


class CanonicalSettlementBatch(Base):
    """Typed canonical gateway settlement batch details."""

    __tablename__ = "canonical_settlement_batch"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            ["canonical_record.canonical_record_id", "canonical_record.canonical_record_type"],
            name="fk_canonical_settlement_batch_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "canonical_record_type = 'CanonicalSettlementBatch'",
            name="canonical_record_type_matches",
        ),
    )

    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_type: Mapped[str] = mapped_column(Text, nullable=False)
    settlement_batch_id: Mapped[str] = mapped_column(Text, nullable=False)
    settlement_date: Mapped[date] = mapped_column(Date, nullable=False)
    gross_amount: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    documented_fee_amount: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    documented_adjustment_amount: Mapped[Decimal] = mapped_column(
        Numeric(asdecimal=True), nullable=False
    )
    unexplained_residual_amount: Mapped[Decimal] = mapped_column(
        Numeric(asdecimal=True), nullable=False
    )
    net_payout: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)
    line_detail_available: Mapped[bool] = mapped_column(Boolean, nullable=False)


class CanonicalSettlementLine(Base):
    """Typed canonical gateway settlement line details."""

    __tablename__ = "canonical_settlement_line"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            ["canonical_record.canonical_record_id", "canonical_record.canonical_record_type"],
            name="fk_canonical_settlement_line_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "canonical_record_type = 'CanonicalSettlementLine'",
            name="canonical_record_type_matches",
        ),
    )

    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_type: Mapped[str] = mapped_column(Text, nullable=False)
    settlement_line_id: Mapped[str] = mapped_column(Text, nullable=False)
    settlement_batch_id: Mapped[str] = mapped_column(Text, nullable=False)
    gateway_reference: Mapped[str] = mapped_column(Text, nullable=False)
    line_type: Mapped[str] = mapped_column(Text, nullable=False)
    line_amount: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)


class CanonicalBankTransaction(Base):
    """Typed canonical bank transaction details."""

    __tablename__ = "canonical_bank_transaction"
    __table_args__ = (
        ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            ["canonical_record.canonical_record_id", "canonical_record.canonical_record_type"],
            name="fk_canonical_bank_transaction_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "canonical_record_type = 'CanonicalBankTransaction'",
            name="canonical_record_type_matches",
        ),
        CheckConstraint(
            "(value_date_available = TRUE AND value_date IS NOT NULL) OR "
            "(value_date_available = FALSE AND value_date IS NULL)",
            name="value_date_availability",
        ),
        CheckConstraint(
            "(bank_reference_available = TRUE AND bank_reference IS NOT NULL) OR "
            "(bank_reference_available = FALSE AND bank_reference IS NULL)",
            name="bank_reference_availability",
        ),
        CheckConstraint(
            "(narrative_available = TRUE AND narrative IS NOT NULL) OR "
            "(narrative_available = FALSE AND narrative IS NULL)",
            name="narrative_availability",
        ),
    )

    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_type: Mapped[str] = mapped_column(Text, nullable=False)
    bank_transaction_id: Mapped[str] = mapped_column(Text, nullable=False)
    account_reference: Mapped[str] = mapped_column(Text, nullable=False)
    posted_amount: Mapped[Decimal] = mapped_column(Numeric(asdecimal=True), nullable=False)
    currency: Mapped[str] = mapped_column(Text, nullable=False)
    direction: Mapped[str] = mapped_column(Text, nullable=False)
    posting_date: Mapped[date] = mapped_column(Date, nullable=False)
    value_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    value_date_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    bank_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    bank_reference_available: Mapped[bool] = mapped_column(Boolean, nullable=False)
    narrative: Mapped[str | None] = mapped_column(Text, nullable=True)
    narrative_available: Mapped[bool] = mapped_column(Boolean, nullable=False)


__all__ = [
    "CANONICALIZATION_RUN_STATUSES",
    "CANONICAL_RECORD_TYPES",
    "TRANSFORMATION_FAILURE_STAGES",
    "TRANSFORMATION_OUTCOMES",
    "CanonicalBankTransaction",
    "CanonicalOrder",
    "CanonicalPaymentEvent",
    "CanonicalRecord",
    "CanonicalSettlementBatch",
    "CanonicalSettlementLine",
    "CanonicalizationRun",
    "MappingConfigurationVersion",
    "TransformationOutcome",
]
