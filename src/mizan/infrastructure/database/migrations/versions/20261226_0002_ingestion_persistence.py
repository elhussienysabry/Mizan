"""ingestion persistence

Adds the seven approved ingestion persistence relations after the empty
database-foundation baseline. The upgrade is additive only and does not alter
or remove existing foundation objects.

Revision ID: 20261226_0002
Revises: 20261222_0001
Create Date: 2026-12-26
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261226_0002"
down_revision: str | None = "20261222_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "input_snapshot",
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("declared_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("supplied_reference", sa.Text(), nullable=True),
        sa.Column(
            "period_context",
            postgresql.JSONB(astext_type=sa.Text(), none_as_null=True),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint("snapshot_id", name=op.f("pk_input_snapshot")),
    )
    op.create_table(
        "rule_configuration_version",
        sa.Column("rule_version_id", sa.Uuid(), nullable=False),
        sa.Column("version_label", sa.Text(), nullable=False),
        sa.Column("configuration_format_version", sa.Text(), nullable=False),
        sa.Column("definition_payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("provisional_label", sa.Text(), nullable=True),
        sa.Column("declared_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "length(configuration_format_version) > 0",
            name=op.f("ck_rule_configuration_version_configuration_format_version_non_empty"),
        ),
        sa.CheckConstraint(
            "length(version_label) > 0",
            name=op.f("ck_rule_configuration_version_version_label_non_empty"),
        ),
        sa.PrimaryKeyConstraint("rule_version_id", name=op.f("pk_rule_configuration_version")),
        sa.UniqueConstraint("version_label", name="uq_rule_configuration_version_label"),
    )
    op.create_table(
        "processing_run",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("rule_version_id", sa.Uuid(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("run_status", sa.Text(), nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "(run_status = 'open' AND finalized_at IS NULL) OR "
            "(run_status = 'finalized' AND finalized_at IS NOT NULL)",
            name=op.f("ck_processing_run_run_status_finalized_pairing"),
        ),
        sa.CheckConstraint(
            "run_status IN ('open', 'finalized')",
            name=op.f("ck_processing_run_run_status_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name=op.f("fk_processing_run_rule_version_id_rule_configuration_version"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name=op.f("fk_processing_run_snapshot_id_input_snapshot"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("run_id", name=op.f("pk_processing_run")),
        sa.UniqueConstraint("run_id", "snapshot_id", name="uq_processing_run_id_snapshot"),
    )
    op.create_index(
        "ix_processing_run_rule_version_id", "processing_run", ["rule_version_id"], unique=False
    )
    op.create_index(
        "ix_processing_run_snapshot_id", "processing_run", ["snapshot_id"], unique=False
    )
    op.create_table(
        "source_file",
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("file_ordinal", sa.Integer(), nullable=False),
        sa.Column("supplied_file_name", sa.Text(), nullable=False),
        sa.Column("source_category", sa.Text(), nullable=True),
        sa.Column("file_content", sa.LargeBinary(), nullable=True),
        sa.Column("size_bytes", sa.BigInteger(), nullable=True),
        sa.Column("sha256", sa.Text(), nullable=True),
        sa.Column(
            "extracted_header",
            postgresql.JSONB(astext_type=sa.Text(), none_as_null=True),
            nullable=True,
        ),
        sa.CheckConstraint(
            "extracted_header IS NULL OR jsonb_typeof(extracted_header) = 'array'",
            name=op.f("ck_source_file_extracted_header_array"),
        ),
        sa.CheckConstraint(
            "sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$'",
            name=op.f("ck_source_file_sha256_hex"),
        ),
        sa.CheckConstraint(
            "source_category IS NULL OR source_category IN "
            "('Orders', 'Payment Transactions', 'Gateway Settlements', 'Bank Transactions')",
            name=op.f("ck_source_file_source_category_allowed"),
        ),
        sa.CheckConstraint(
            "(file_content IS NULL AND size_bytes IS NULL AND sha256 IS NULL) OR "
            "(file_content IS NOT NULL AND size_bytes IS NOT NULL AND sha256 IS NOT NULL "
            "AND octet_length(file_content) = size_bytes)",
            name=op.f("ck_source_file_content_size_hash_pairing"),
        ),
        sa.CheckConstraint("file_ordinal > 0", name=op.f("ck_source_file_file_ordinal_positive")),
        sa.CheckConstraint(
            "length(supplied_file_name) > 0",
            name=op.f("ck_source_file_supplied_file_name_non_empty"),
        ),
        sa.CheckConstraint(
            "size_bytes IS NULL OR size_bytes >= 0",
            name=op.f("ck_source_file_size_bytes_non_negative"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name=op.f("fk_source_file_snapshot_id_input_snapshot"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("file_id", name=op.f("pk_source_file")),
        sa.UniqueConstraint("snapshot_id", "file_id", name="uq_source_file_snapshot_file"),
        sa.UniqueConstraint("snapshot_id", "file_ordinal", name="uq_source_file_snapshot_ordinal"),
    )
    op.create_table(
        "raw_source_record",
        sa.Column("record_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("file_id", sa.Uuid(), nullable=False),
        sa.Column("record_ordinal", sa.Integer(), nullable=False),
        sa.Column("source_row_number", sa.Integer(), nullable=False),
        sa.Column("cells", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.CheckConstraint(
            "jsonb_typeof(cells) = 'array'",
            name=op.f("ck_raw_source_record_cells_array"),
        ),
        sa.CheckConstraint(
            "record_ordinal > 0",
            name=op.f("ck_raw_source_record_record_ordinal_positive"),
        ),
        sa.CheckConstraint(
            "source_row_number > 0",
            name=op.f("ck_raw_source_record_source_row_number_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "file_id"],
            ["source_file.snapshot_id", "source_file.file_id"],
            name="fk_raw_source_record_snapshot_file",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("record_id", name=op.f("pk_raw_source_record")),
        sa.UniqueConstraint("file_id", "record_ordinal", name="uq_raw_source_record_file_ordinal"),
        sa.UniqueConstraint(
            "snapshot_id", "record_id", name="uq_raw_source_record_snapshot_record"
        ),
    )
    op.create_table(
        "validation_result",
        sa.Column("result_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("subject_kind", sa.Text(), nullable=False),
        sa.Column("source_file_id", sa.Uuid(), nullable=True),
        sa.Column("raw_record_id", sa.Uuid(), nullable=True),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "(subject_kind = 'file' AND source_file_id IS NOT NULL "
            "AND raw_record_id IS NULL AND outcome IN ('passed', 'failed')) OR "
            "(subject_kind = 'record' AND raw_record_id IS NOT NULL "
            "AND source_file_id IS NULL AND outcome IN ('valid', 'invalid', 'rejected'))",
            name=op.f("ck_validation_result_subject_outcome_allowed"),
        ),
        sa.CheckConstraint(
            "subject_kind IN ('file', 'record')",
            name=op.f("ck_validation_result_subject_kind_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "snapshot_id"],
            ["processing_run.run_id", "processing_run.snapshot_id"],
            name="fk_validation_result_run_snapshot",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "raw_record_id"],
            ["raw_source_record.snapshot_id", "raw_source_record.record_id"],
            name="fk_validation_result_snapshot_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "source_file_id"],
            ["source_file.snapshot_id", "source_file.file_id"],
            name="fk_validation_result_snapshot_file",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("result_id", name=op.f("pk_validation_result")),
        sa.UniqueConstraint("run_id", "raw_record_id", name="uq_validation_result_run_record"),
        sa.UniqueConstraint("run_id", "result_id", name="uq_validation_result_run_result"),
        sa.UniqueConstraint("run_id", "source_file_id", name="uq_validation_result_run_file"),
    )
    op.create_index(
        "ix_validation_result_raw_record_id", "validation_result", ["raw_record_id"], unique=False
    )
    op.create_index("ix_validation_result_run_id", "validation_result", ["run_id"], unique=False)
    op.create_index(
        "ix_validation_result_source_file_id",
        "validation_result",
        ["source_file_id"],
        unique=False,
    )
    op.create_table(
        "technical_condition",
        sa.Column("condition_id", sa.Uuid(), nullable=False),
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("validation_result_id", sa.Uuid(), nullable=True),
        sa.Column("finding_kind", sa.Text(), nullable=False),
        sa.Column("stage", sa.Text(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("file_name_context", sa.Text(), nullable=True),
        sa.Column("source_row_number", sa.Integer(), nullable=True),
        sa.Column("source_record_number", sa.Integer(), nullable=True),
        sa.Column("field_name", sa.Text(), nullable=True),
        sa.Column("original_value", sa.Text(), nullable=True),
        sa.Column("related_record_id", sa.Uuid(), nullable=True),
        sa.Column("related_source_row_number", sa.Integer(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "finding_kind IN ('issue', 'observation')",
            name=op.f("ck_technical_condition_finding_kind_allowed"),
        ),
        sa.CheckConstraint(
            "stage IN ('input_handling', 'preservation_extraction', 'file_validation', "
            "'record_validation', 'record_release')",
            name=op.f("ck_technical_condition_stage_allowed"),
        ),
        sa.CheckConstraint(
            "length(code) > 0",
            name=op.f("ck_technical_condition_code_non_empty"),
        ),
        sa.CheckConstraint(
            "validation_result_id IS NOT NULL OR related_record_id IS NULL",
            name=op.f("ck_technical_condition_run_level_no_record_reference"),
        ),
        sa.CheckConstraint(
            "related_source_row_number IS NULL OR related_source_row_number > 0",
            name=op.f("ck_technical_condition_related_source_row_number_positive"),
        ),
        sa.CheckConstraint(
            "source_record_number IS NULL OR source_record_number > 0",
            name=op.f("ck_technical_condition_source_record_number_positive"),
        ),
        sa.CheckConstraint(
            "source_row_number IS NULL OR source_row_number > 0",
            name=op.f("ck_technical_condition_source_row_number_positive"),
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "snapshot_id"],
            ["processing_run.run_id", "processing_run.snapshot_id"],
            name="fk_technical_condition_run_snapshot",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["run_id", "validation_result_id"],
            ["validation_result.run_id", "validation_result.result_id"],
            name="fk_technical_condition_run_result",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id", "related_record_id"],
            ["raw_source_record.snapshot_id", "raw_source_record.record_id"],
            name="fk_technical_condition_snapshot_related_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("condition_id", name=op.f("pk_technical_condition")),
    )
    op.create_index(
        "ix_technical_condition_related_record_id",
        "technical_condition",
        ["related_record_id"],
        unique=False,
    )
    op.create_index(
        "ix_technical_condition_run_id", "technical_condition", ["run_id"], unique=False
    )
    op.create_index(
        "ix_technical_condition_validation_result_id",
        "technical_condition",
        ["validation_result_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_technical_condition_validation_result_id", table_name="technical_condition")
    op.drop_index("ix_technical_condition_run_id", table_name="technical_condition")
    op.drop_index("ix_technical_condition_related_record_id", table_name="technical_condition")
    op.drop_table("technical_condition")
    op.drop_index("ix_validation_result_source_file_id", table_name="validation_result")
    op.drop_index("ix_validation_result_run_id", table_name="validation_result")
    op.drop_index("ix_validation_result_raw_record_id", table_name="validation_result")
    op.drop_table("validation_result")
    op.drop_table("raw_source_record")
    op.drop_table("source_file")
    op.drop_index("ix_processing_run_snapshot_id", table_name="processing_run")
    op.drop_index("ix_processing_run_rule_version_id", table_name="processing_run")
    op.drop_table("processing_run")
    op.drop_table("rule_configuration_version")
    op.drop_table("input_snapshot")
