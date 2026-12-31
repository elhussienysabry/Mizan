"""technical processing path

Adds the two additive tables for the technical processing path:

* `run_stage_outcome` records one stage-level processing outcome for a real
  subject target inside one matching run, separate from boundary dispositions.
* `technical_processing_condition` records one technical condition linked to a
  real subject target inside one matching run, separate from financial
  discrepancy conditions.

Both tables reference existing `reference_target` rows and never modify an
  existing table, row, matching decision, financial condition, exception, or
evidence packet. Vocabulary values are the approved Phase 8.12 tokens
derived from the execution design; no matching policy, financial policy, or
root cause is introduced. PostgreSQL triggers reject UPDATE, DELETE, and
TRUNCATE on both tables, matching the append-only protections used by earlier
migrations.

Revision ID: 20261230_0010
Revises: 20261230_0009
Create Date: 2026-12-31
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261230_0010"
down_revision: str | None = "20261230_0009"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STAGE_NAMES = (
    "ingestion_and_validation",
    "canonical_processing",
    "comparison_unit_preparation",
    "matching_evaluation",
    "run_completion",
)
PROCESSING_OUTCOMES = (
    "processed",
    "rejected",
    "not_applicable",
    "limited_not_executed",
)
TECHNICAL_SCOPE_KINDS = (
    "source_file",
    "raw_source_record",
    "validation_result",
    "canonical_record",
    "comparison_unit",
    "reconciliation_run",
)


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def _text_or_absent(column: str) -> str:
    return f"{column} IS NULL OR length({column}) > 0"


GUARDED_TABLES = (
    "run_stage_outcome",
    "technical_processing_condition",
)


def _create_guards() -> None:
    op.execute(
        """
        CREATE FUNCTION mizan_technical_processing_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION '% rows are append-only and cannot be truncated', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION '% rows are append-only and cannot be deleted', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'UPDATE' THEN
                RAISE EXCEPTION '% rows are append-only and cannot be updated', TG_TABLE_NAME;
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    for table in GUARDED_TABLES:
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_guard
            BEFORE INSERT OR UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION mizan_technical_processing_guard();
            """
        )
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_truncate_guard
            BEFORE TRUNCATE ON {table}
            FOR EACH STATEMENT EXECUTE FUNCTION mizan_technical_processing_guard();
            """
        )


def upgrade() -> None:
    op.create_table(
        "run_stage_outcome",
        sa.Column("stage_outcome_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("stage_name", sa.Text(), nullable=False),
        sa.Column("subject_target_id", sa.Uuid(), nullable=False),
        sa.Column("processing_outcome", sa.Text(), nullable=False),
        sa.Column("reason_code", sa.Text(), nullable=True),
        sa.Column("unresolved_marker", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _in_list("stage_name", STAGE_NAMES),
            name=op.f("ck_run_stage_outcome_stage_name_allowed"),
        ),
        sa.CheckConstraint(
            _in_list("processing_outcome", PROCESSING_OUTCOMES),
            name=op.f("ck_run_stage_outcome_processing_outcome_allowed"),
        ),
        sa.CheckConstraint(
            _text_or_absent("reason_code"),
            name=op.f("ck_run_stage_outcome_reason_code_non_empty"),
        ),
        sa.CheckConstraint(
            _text_or_absent("unresolved_marker"),
            name=op.f("ck_run_stage_outcome_unresolved_marker_non_empty"),
        ),
        sa.CheckConstraint(
            "reason_code IS NULL OR unresolved_marker IS NULL",
            name=op.f("ck_run_stage_outcome_reason_or_unresolved_marker_exclusive"),
        ),
        sa.CheckConstraint(
            "(processing_outcome IN ('rejected', 'limited_not_executed') "
            "AND (reason_code IS NOT NULL OR unresolved_marker IS NOT NULL)) OR "
            "(processing_outcome IN ('processed', 'not_applicable'))",
            name=op.f("ck_run_stage_outcome_processing_outcome_reason_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_run_stage_outcome_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["subject_target_id"],
            ["reference_target.target_id"],
            name="fk_run_stage_outcome_subject_target",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("stage_outcome_id", name=op.f("pk_run_stage_outcome")),
        sa.UniqueConstraint(
            "matching_run_id",
            "stage_name",
            "subject_target_id",
            name="uq_run_stage_outcome_run_stage_subject",
        ),
    )
    op.create_index(
        "ix_run_stage_outcome_run_stage",
        "run_stage_outcome",
        ["matching_run_id", "stage_name"],
        unique=False,
    )
    op.create_index(
        "ix_run_stage_outcome_subject_target",
        "run_stage_outcome",
        ["subject_target_id"],
        unique=False,
    )

    op.create_table(
        "technical_processing_condition",
        sa.Column("condition_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("subject_target_id", sa.Uuid(), nullable=False),
        sa.Column("scope_kind", sa.Text(), nullable=False),
        sa.Column("condition_code", sa.Text(), nullable=True),
        sa.Column("unresolved_marker", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _in_list("scope_kind", TECHNICAL_SCOPE_KINDS),
            name=op.f("ck_technical_processing_condition_scope_kind_allowed"),
        ),
        sa.CheckConstraint(
            _text_or_absent("condition_code"),
            name=op.f("ck_technical_processing_condition_condition_code_non_empty"),
        ),
        sa.CheckConstraint(
            _text_or_absent("unresolved_marker"),
            name=op.f("ck_technical_processing_condition_unresolved_marker_non_empty"),
        ),
        sa.CheckConstraint(
            "(condition_code IS NOT NULL AND unresolved_marker IS NULL) OR "
            "(condition_code IS NULL AND unresolved_marker IS NOT NULL)",
            name=op.f("ck_technical_processing_condition_code_or_unresolved_marker_required"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_technical_processing_condition_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["subject_target_id"],
            ["reference_target.target_id"],
            name="fk_technical_processing_condition_subject_target",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "condition_id",
            name=op.f("pk_technical_processing_condition"),
        ),
    )
    op.create_index(
        "ix_technical_processing_condition_run_scope",
        "technical_processing_condition",
        ["matching_run_id", "scope_kind"],
        unique=False,
    )
    op.create_index(
        "ix_technical_processing_condition_subject_target",
        "technical_processing_condition",
        ["subject_target_id"],
        unique=False,
    )
    _create_guards()


def downgrade() -> None:
    for table in reversed(GUARDED_TABLES):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_truncate_guard ON {table};")
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_guard ON {table};")
    op.execute("DROP FUNCTION IF EXISTS mizan_technical_processing_guard();")
    op.drop_index(
        "ix_technical_processing_condition_subject_target",
        table_name="technical_processing_condition",
    )
    op.drop_index(
        "ix_technical_processing_condition_run_scope",
        table_name="technical_processing_condition",
    )
    op.drop_table("technical_processing_condition")
    op.drop_index(
        "ix_run_stage_outcome_subject_target",
        table_name="run_stage_outcome",
    )
    op.drop_index(
        "ix_run_stage_outcome_run_stage",
        table_name="run_stage_outcome",
    )
    op.drop_table("run_stage_outcome")
