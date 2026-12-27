"""canonical persistence

Adds the nine approved canonical processing persistence relations after the
ingestion persistence revision. The upgrade is additive only and does not alter
or remove existing ingestion tables, constraints, or data.

Revision ID: 20261227_0003
Revises: 20261226_0002
Create Date: 2026-12-27
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261227_0003"
down_revision: str | None = "20261226_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "mapping_configuration_version",
        sa.Column("mapping_version_id", sa.Uuid(), nullable=False),
        sa.Column("version_label", sa.Text(), nullable=False),
        sa.Column("configuration_format_version", sa.Text(), nullable=False),
        sa.Column(
            "definition_payload",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
        ),
        sa.Column("definition_sha256", sa.Text(), nullable=False),
        sa.Column("declared_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "length(configuration_format_version) > 0",
            name=op.f("ck_mapping_configuration_version_format_version_non_empty"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(definition_payload) = 'object'",
            name=op.f("ck_mapping_configuration_version_definition_payload_object"),
        ),
        sa.CheckConstraint(
            "definition_sha256 ~ '^[0-9a-f]{64}$'",
            name=op.f("ck_mapping_configuration_version_definition_sha256_hex"),
        ),
        sa.CheckConstraint(
            "length(version_label) > 0",
            name=op.f("ck_mapping_configuration_version_version_label_non_empty"),
        ),
        sa.PrimaryKeyConstraint(
            "mapping_version_id", name=op.f("pk_mapping_configuration_version")
        ),
        sa.UniqueConstraint("version_label", name="uq_mapping_configuration_version_label"),
    )
    op.create_table(
        "canonicalization_run",
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("ingestion_run_id", sa.Uuid(), nullable=False),
        sa.Column("mapping_version_id", sa.Uuid(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("run_status", sa.Text(), nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(run_status = 'RUNNING' AND finalized_at IS NULL) OR "
            "(run_status IN ('COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED') "
            "AND finalized_at IS NOT NULL)",
            name=op.f("ck_canonicalization_run_run_status_finalized_pairing"),
        ),
        sa.CheckConstraint(
            "run_status IN ('RUNNING', 'COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED')",
            name=op.f("ck_canonicalization_run_run_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id"],
            ["processing_run.run_id"],
            name=op.f("fk_canonicalization_run_ingestion_run_id_processing_run"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["mapping_version_id"],
            ["mapping_configuration_version.mapping_version_id"],
            name=op.f("fk_canonicalization_run_mapping_version"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonicalization_run_id", name=op.f("pk_canonicalization_run")),
    )
    op.create_index(
        "ix_canonicalization_run_ingestion_run_id",
        "canonicalization_run",
        ["ingestion_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_canonicalization_run_mapping_version_id",
        "canonicalization_run",
        ["mapping_version_id"],
        unique=False,
    )
    op.create_table(
        "canonical_record",
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("source_record_id", sa.Uuid(), nullable=False),
        sa.Column("ingestion_validation_result_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_type", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "canonical_record_type IN ('CanonicalOrder', 'CanonicalPaymentEvent', "
            "'CanonicalSettlementBatch', 'CanonicalSettlementLine', "
            "'CanonicalBankTransaction')",
            name=op.f("ck_canonical_record_canonical_record_type_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["canonicalization_run_id"],
            ["canonicalization_run.canonicalization_run_id"],
            name=op.f("fk_canonical_record_run"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_validation_result_id"],
            ["validation_result.result_id"],
            name=op.f("fk_canonical_record_validation_result"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_record_id"],
            ["raw_source_record.record_id"],
            name=op.f("fk_canonical_record_source_record_id_raw_source_record"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonical_record_id", name=op.f("pk_canonical_record")),
        sa.UniqueConstraint(
            "canonical_record_id",
            "canonical_record_type",
            name="uq_canonical_record_id_type",
        ),
        sa.UniqueConstraint(
            "canonicalization_run_id",
            "source_record_id",
            "ingestion_validation_result_id",
            "canonical_record_id",
            name="uq_canonical_record_outcome_link",
        ),
        sa.UniqueConstraint(
            "canonicalization_run_id",
            "source_record_id",
            name="uq_canonical_record_run_source_record",
        ),
    )
    op.create_table(
        "canonical_order",
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_type", sa.Text(), nullable=False),
        sa.Column("order_id", sa.Text(), nullable=False),
        sa.Column("order_reference", sa.Text(), nullable=False),
        sa.Column("order_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("order_status", sa.Text(), nullable=False),
        sa.Column("order_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "canonical_record_type = 'CanonicalOrder'",
            name=op.f("ck_canonical_order_canonical_record_type_matches"),
        ),
        sa.ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            [
                "canonical_record.canonical_record_id",
                "canonical_record.canonical_record_type",
            ],
            name="fk_canonical_order_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonical_record_id", name=op.f("pk_canonical_order")),
    )
    op.create_table(
        "canonical_payment_event",
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_type", sa.Text(), nullable=False),
        sa.Column("payment_id", sa.Text(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("event_status", sa.Text(), nullable=False),
        sa.Column("event_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("gateway_reference", sa.Text(), nullable=False),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("merchant_order_reference", sa.Text(), nullable=True),
        sa.Column("merchant_order_reference_available", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "canonical_record_type = 'CanonicalPaymentEvent'",
            name=op.f("ck_canonical_payment_event_canonical_record_type_matches"),
        ),
        sa.CheckConstraint(
            "(merchant_order_reference_available = TRUE "
            "AND merchant_order_reference IS NOT NULL) OR "
            "(merchant_order_reference_available = FALSE "
            "AND merchant_order_reference IS NULL)",
            name=op.f("ck_canonical_payment_event_merchant_order_reference_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            [
                "canonical_record.canonical_record_id",
                "canonical_record.canonical_record_type",
            ],
            name="fk_canonical_payment_event_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonical_record_id", name=op.f("pk_canonical_payment_event")),
    )
    op.create_table(
        "canonical_settlement_batch",
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_type", sa.Text(), nullable=False),
        sa.Column("settlement_batch_id", sa.Text(), nullable=False),
        sa.Column("settlement_date", sa.Date(), nullable=False),
        sa.Column("gross_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("documented_fee_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("documented_adjustment_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("unexplained_residual_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("net_payout", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("line_detail_available", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "canonical_record_type = 'CanonicalSettlementBatch'",
            name=op.f("ck_canonical_settlement_batch_canonical_record_type_matches"),
        ),
        sa.ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            [
                "canonical_record.canonical_record_id",
                "canonical_record.canonical_record_type",
            ],
            name="fk_canonical_settlement_batch_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonical_record_id", name=op.f("pk_canonical_settlement_batch")),
    )
    op.create_table(
        "canonical_settlement_line",
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_type", sa.Text(), nullable=False),
        sa.Column("settlement_line_id", sa.Text(), nullable=False),
        sa.Column("settlement_batch_id", sa.Text(), nullable=False),
        sa.Column("gateway_reference", sa.Text(), nullable=False),
        sa.Column("line_type", sa.Text(), nullable=False),
        sa.Column("line_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "canonical_record_type = 'CanonicalSettlementLine'",
            name=op.f("ck_canonical_settlement_line_canonical_record_type_matches"),
        ),
        sa.ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            [
                "canonical_record.canonical_record_id",
                "canonical_record.canonical_record_type",
            ],
            name="fk_canonical_settlement_line_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonical_record_id", name=op.f("pk_canonical_settlement_line")),
    )
    op.create_table(
        "canonical_bank_transaction",
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_type", sa.Text(), nullable=False),
        sa.Column("bank_transaction_id", sa.Text(), nullable=False),
        sa.Column("account_reference", sa.Text(), nullable=False),
        sa.Column("posted_amount", sa.Numeric(asdecimal=True), nullable=False),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("direction", sa.Text(), nullable=False),
        sa.Column("posting_date", sa.Date(), nullable=False),
        sa.Column("value_date", sa.Date(), nullable=True),
        sa.Column("value_date_available", sa.Boolean(), nullable=False),
        sa.Column("bank_reference", sa.Text(), nullable=True),
        sa.Column("bank_reference_available", sa.Boolean(), nullable=False),
        sa.Column("narrative", sa.Text(), nullable=True),
        sa.Column("narrative_available", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "canonical_record_type = 'CanonicalBankTransaction'",
            name=op.f("ck_canonical_bank_transaction_canonical_record_type_matches"),
        ),
        sa.CheckConstraint(
            "(bank_reference_available = TRUE AND bank_reference IS NOT NULL) OR "
            "(bank_reference_available = FALSE AND bank_reference IS NULL)",
            name=op.f("ck_canonical_bank_transaction_bank_reference_availability"),
        ),
        sa.CheckConstraint(
            "(narrative_available = TRUE AND narrative IS NOT NULL) OR "
            "(narrative_available = FALSE AND narrative IS NULL)",
            name=op.f("ck_canonical_bank_transaction_narrative_availability"),
        ),
        sa.CheckConstraint(
            "(value_date_available = TRUE AND value_date IS NOT NULL) OR "
            "(value_date_available = FALSE AND value_date IS NULL)",
            name=op.f("ck_canonical_bank_transaction_value_date_availability"),
        ),
        sa.ForeignKeyConstraint(
            ["canonical_record_id", "canonical_record_type"],
            [
                "canonical_record.canonical_record_id",
                "canonical_record.canonical_record_type",
            ],
            name="fk_canonical_bank_transaction_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("canonical_record_id", name=op.f("pk_canonical_bank_transaction")),
    )
    op.create_table(
        "transformation_outcome",
        sa.Column("outcome_id", sa.Uuid(), nullable=False),
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("source_record_id", sa.Uuid(), nullable=False),
        sa.Column("ingestion_validation_result_id", sa.Uuid(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("canonical_record_id", sa.Uuid(), nullable=True),
        sa.Column("failure_stage", sa.Text(), nullable=True),
        sa.Column("failure_code", sa.Text(), nullable=True),
        sa.Column("failure_message", sa.Text(), nullable=True),
        sa.Column("failure_field_name", sa.Text(), nullable=True),
        sa.Column("failure_original_value", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "outcome IN ('CANONICALIZED', 'TRANSFORMATION_FAILED')",
            name=op.f("ck_transformation_outcome_outcome_allowed"),
        ),
        sa.CheckConstraint(
            "(outcome = 'CANONICALIZED' AND canonical_record_id IS NOT NULL "
            "AND failure_stage IS NULL AND failure_code IS NULL "
            "AND failure_message IS NULL AND failure_field_name IS NULL "
            "AND failure_original_value IS NULL) OR "
            "(outcome = 'TRANSFORMATION_FAILED' AND canonical_record_id IS NULL "
            "AND failure_stage IS NOT NULL AND failure_code IS NOT NULL "
            "AND length(failure_code) > 0 AND failure_message IS NOT NULL "
            "AND length(failure_message) > 0)",
            name=op.f("ck_transformation_outcome_outcome_consistency"),
        ),
        sa.CheckConstraint(
            "failure_stage IS NULL OR failure_stage IN "
            "('parsing', 'type_conversion', 'field_mapping', "
            "'canonical_model_construction')",
            name=op.f("ck_transformation_outcome_failure_stage_allowed"),
        ),
        sa.CheckConstraint(
            "failure_code IS NULL OR length(failure_code) > 0",
            name=op.f("ck_transformation_outcome_failure_code_non_empty"),
        ),
        sa.CheckConstraint(
            "failure_message IS NULL OR length(failure_message) > 0",
            name=op.f("ck_transformation_outcome_failure_message_non_empty"),
        ),
        sa.ForeignKeyConstraint(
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
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["canonicalization_run_id"],
            ["canonicalization_run.canonicalization_run_id"],
            name=op.f("fk_transformation_outcome_run"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_validation_result_id"],
            ["validation_result.result_id"],
            name=op.f("fk_transformation_outcome_validation_result"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_record_id"],
            ["raw_source_record.record_id"],
            name=op.f("fk_transformation_outcome_source_record_id_raw_source_record"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("outcome_id", name=op.f("pk_transformation_outcome")),
        sa.UniqueConstraint(
            "canonical_record_id",
            name="uq_transformation_outcome_canonical_record_id",
        ),
        sa.UniqueConstraint(
            "canonicalization_run_id",
            "source_record_id",
            name="uq_transformation_outcome_run_source_record",
        ),
    )


def downgrade() -> None:
    op.drop_table("transformation_outcome")
    op.drop_table("canonical_bank_transaction")
    op.drop_table("canonical_settlement_line")
    op.drop_table("canonical_settlement_batch")
    op.drop_table("canonical_payment_event")
    op.drop_table("canonical_order")
    op.drop_table("canonical_record")
    op.drop_index(
        "ix_canonicalization_run_mapping_version_id",
        table_name="canonicalization_run",
    )
    op.drop_index(
        "ix_canonicalization_run_ingestion_run_id",
        table_name="canonicalization_run",
    )
    op.drop_table("canonicalization_run")
    op.drop_table("mapping_configuration_version")
