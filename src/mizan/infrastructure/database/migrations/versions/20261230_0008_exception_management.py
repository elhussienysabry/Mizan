"""exception management

Adds two additive tables for exceptions raised from eligible financial
discrepancy conditions:

* `financial_exception` links one exception to one originating condition,
  matching run, boundary outcome, and evidence packet, with one exception per
  condition and no investigation status or workflow state.
* `financial_exception_history_event` stores immutable append-only factual
  creation audit history.

PostgreSQL triggers enforce origin eligibility and alignment, immutable
exception rows, append-only creation history, truncate protection, and one
creation event for every exception. No existing table, row, matching decision,
discrepancy condition, evidence packet, or source record is modified. Taxonomy,
severity, priority, root cause, responsibility, SLA, investigation status,
workflow transitions, and closure policy are not introduced.

Revision ID: 20261230_0008
Revises: 20261230_0007
Create Date: 2026-12-30
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261230_0008"
down_revision: str | None = "20261230_0007"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

EXCEPTION_HISTORY_EVENT_KINDS = ("created",)


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def upgrade() -> None:
    op.create_table(
        "financial_exception",
        sa.Column("exception_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("condition_id", sa.Uuid(), nullable=False),
        sa.Column("boundary_outcome_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_packet_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_financial_exception_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "condition_id"],
            [
                "financial_discrepancy_condition.matching_run_id",
                "financial_discrepancy_condition.condition_id",
            ],
            name="fk_financial_exception_condition",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_financial_exception_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_financial_exception_evidence_packet",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("exception_id", name=op.f("pk_financial_exception")),
        sa.UniqueConstraint("condition_id", name="uq_financial_exception_condition"),
        sa.UniqueConstraint(
            "matching_run_id",
            "exception_id",
            name="uq_financial_exception_run_exception",
        ),
    )
    op.create_index(
        "ix_financial_exception_run_outcome",
        "financial_exception",
        ["matching_run_id", "boundary_outcome_id"],
        unique=False,
    )
    op.create_index(
        "ix_financial_exception_run_created",
        "financial_exception",
        ["matching_run_id", "created_at"],
        unique=False,
    )

    op.create_table(
        "financial_exception_history_event",
        sa.Column("history_event_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("exception_id", sa.Uuid(), nullable=False),
        sa.Column("event_kind", sa.Text(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _in_list("event_kind", EXCEPTION_HISTORY_EVENT_KINDS),
            name=op.f("ck_financial_exception_history_event_event_kind_allowed"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "exception_id"],
            ["financial_exception.matching_run_id", "financial_exception.exception_id"],
            name="fk_financial_exception_history_event_exception",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "history_event_id",
            name=op.f("pk_financial_exception_history_event"),
        ),
        sa.UniqueConstraint(
            "matching_run_id",
            "exception_id",
            "event_kind",
            name="uq_financial_exception_history_event_exception_kind",
        ),
    )

    op.execute(
        """
        CREATE FUNCTION mizan_financial_exception_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            run_status text;
            finalized_at timestamptz;
            condition_outcome_id uuid;
            condition_category text;
            condition_marker text;
            outcome_disposition text;
            outcome_reason text;
            outcome_provenance text;
            outcome_unit_id uuid;
            outcome_boundary text;
            unit_boundary text;
            unit_eligibility text;
            packet_outcome_id uuid;
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION
                    'financial_exception rows are immutable and cannot be truncated';
            END IF;
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION
                    'financial_exception rows are immutable and cannot be deleted';
            END IF;
            IF TG_OP = 'UPDATE' THEN
                RAISE EXCEPTION
                    'financial_exception rows are immutable and cannot be updated';
            END IF;
            IF TG_OP = 'INSERT' THEN
                SELECT matching_run.run_status, matching_run.finalized_at
                INTO run_status, finalized_at
                FROM matching_run
                WHERE matching_run.matching_run_id = NEW.matching_run_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION 'matching run not found: %', NEW.matching_run_id;
                END IF;
                IF run_status = 'RUNNING' OR finalized_at IS NULL THEN
                    RAISE EXCEPTION
                        'matching run must be finalized before raising an exception';
                END IF;

                SELECT condition.boundary_outcome_id,
                       condition.category_code,
                       condition.unresolved_marker
                INTO condition_outcome_id, condition_category, condition_marker
                FROM financial_discrepancy_condition AS condition
                WHERE condition.matching_run_id = NEW.matching_run_id
                  AND condition.condition_id = NEW.condition_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION
                        'condition must belong to the same matching run';
                END IF;
                IF condition_outcome_id IS DISTINCT FROM NEW.boundary_outcome_id THEN
                    RAISE EXCEPTION
                        'financial exception boundary outcome must match its originating condition';
                END IF;
                IF NOT (
                    (condition_category = 'amount_difference_observed'
                        AND condition_marker IS NULL)
                    OR (condition_category = 'missing_counterpart_observed'
                        AND condition_marker IS NOT DISTINCT FROM
                            'missing_counterpart_financial_conclusion_unresolved')
                    OR (condition_category = 'ambiguous_relationship_unresolved'
                        AND condition_marker IS NOT DISTINCT FROM
                            'ambiguous_candidates_prevent_financial_comparison')
                ) THEN
                    RAISE EXCEPTION
                        'condition category % / marker % is not a supported pairing',
                        condition_category, condition_marker;
                END IF;

                SELECT outcome.disposition,
                       outcome.reason_code,
                       outcome.disposition_provenance,
                       outcome.comparison_unit_id,
                       outcome.boundary
                INTO outcome_disposition,
                     outcome_reason,
                     outcome_provenance,
                     outcome_unit_id,
                     outcome_boundary
                FROM boundary_outcome AS outcome
                WHERE outcome.matching_run_id = NEW.matching_run_id
                  AND outcome.boundary_outcome_id = NEW.boundary_outcome_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION
                        'boundary outcome must belong to the same matching run';
                END IF;
                IF outcome_provenance IS DISTINCT FROM 'engine_evaluated' THEN
                    RAISE EXCEPTION
                        'exception requires an engine_evaluated boundary outcome';
                END IF;
                IF NOT (
                    (condition_category = 'amount_difference_observed'
                        AND outcome_disposition = 'Unmatched / Exception'
                        AND outcome_reason IS NOT DISTINCT FROM 'amount_outside_tolerance')
                    OR (condition_category = 'missing_counterpart_observed'
                        AND outcome_disposition = 'Unmatched / Exception'
                        AND outcome_reason IS NOT DISTINCT FROM 'no_exact_key_counterpart')
                    OR (condition_category = 'ambiguous_relationship_unresolved'
                        AND outcome_disposition = 'Ambiguous Candidate')
                ) THEN
                    RAISE EXCEPTION
                        'condition category % does not align with outcome % / %',
                        condition_category, outcome_disposition, outcome_reason;
                END IF;

                SELECT unit.boundary, unit.eligibility_state
                INTO unit_boundary, unit_eligibility
                FROM comparison_unit AS unit
                WHERE unit.matching_run_id = NEW.matching_run_id
                  AND unit.comparison_unit_id = outcome_unit_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION
                        'condition boundary outcome requires its comparison unit';
                END IF;
                IF unit_boundary IS DISTINCT FROM outcome_boundary THEN
                    RAISE EXCEPTION
                        'boundary outcome boundary must match its comparison unit';
                END IF;
                IF unit_eligibility IS DISTINCT FROM 'Eligible' THEN
                    RAISE EXCEPTION
                        'exception requires an Eligible comparison unit';
                END IF;

                SELECT packet.boundary_outcome_id
                INTO packet_outcome_id
                FROM evidence_packet AS packet
                WHERE packet.matching_run_id = NEW.matching_run_id
                  AND packet.evidence_packet_id = NEW.evidence_packet_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION 'evidence packet must belong to the same run';
                END IF;
                IF packet_outcome_id IS DISTINCT FROM NEW.boundary_outcome_id THEN
                    RAISE EXCEPTION
                        'evidence packet must belong to the exception boundary outcome';
                END IF;
                RETURN NEW;
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_financial_exception_guard
        BEFORE INSERT OR UPDATE OR DELETE ON financial_exception
        FOR EACH ROW EXECUTE FUNCTION mizan_financial_exception_guard();
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_financial_exception_truncate_guard
        BEFORE TRUNCATE ON financial_exception
        FOR EACH STATEMENT EXECUTE FUNCTION mizan_financial_exception_guard();
        """
    )
    op.execute(
        """
        CREATE FUNCTION mizan_financial_exception_history_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION
                    'financial_exception_history_event is append-only and cannot be truncated';
            END IF;
            IF TG_OP <> 'INSERT' THEN
                RAISE EXCEPTION 'financial_exception_history_event is append-only';
            END IF;
            IF NOT EXISTS (
                SELECT 1
                FROM financial_exception
                WHERE matching_run_id = NEW.matching_run_id
                  AND exception_id = NEW.exception_id
            ) THEN
                RAISE EXCEPTION
                    'financial_exception_history_event requires an existing exception';
            END IF;
            IF NEW.event_kind IS DISTINCT FROM 'created' THEN
                RAISE EXCEPTION
                    'financial_exception_history_event only records creation';
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_financial_exception_history_guard
        BEFORE INSERT OR UPDATE OR DELETE ON financial_exception_history_event
        FOR EACH ROW EXECUTE FUNCTION mizan_financial_exception_history_guard();
        """
    )
    op.execute(
        """
        CREATE TRIGGER trg_financial_exception_history_truncate_guard
        BEFORE TRUNCATE ON financial_exception_history_event
        FOR EACH STATEMENT EXECUTE FUNCTION mizan_financial_exception_history_guard();
        """
    )
    op.execute(
        """
        CREATE FUNCTION mizan_financial_exception_consistency_check() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            event_count integer;
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM financial_exception
                WHERE matching_run_id = NEW.matching_run_id
                  AND exception_id = NEW.exception_id
            ) THEN
                RAISE EXCEPTION
                    'financial exception history requires an existing exception';
            END IF;
            SELECT count(*)
            INTO event_count
            FROM financial_exception_history_event
            WHERE matching_run_id = NEW.matching_run_id
              AND exception_id = NEW.exception_id;
            IF event_count <> 1 THEN
                RAISE EXCEPTION
                    'financial exception must have exactly one creation history event';
            END IF;
            RETURN NULL;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_financial_exception_consistency
        AFTER INSERT ON financial_exception
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION mizan_financial_exception_consistency_check();
        """
    )
    op.execute(
        """
        CREATE CONSTRAINT TRIGGER trg_financial_exception_history_consistency
        AFTER INSERT ON financial_exception_history_event
        DEFERRABLE INITIALLY DEFERRED
        FOR EACH ROW EXECUTE FUNCTION mizan_financial_exception_consistency_check();
        """
    )


def downgrade() -> None:
    op.execute(
        "DROP TRIGGER IF EXISTS trg_financial_exception_history_truncate_guard "
        "ON financial_exception_history_event;"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_financial_exception_truncate_guard " "ON financial_exception;"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_financial_exception_history_consistency "
        "ON financial_exception_history_event;"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_financial_exception_consistency " "ON financial_exception;"
    )
    op.execute(
        "DROP TRIGGER IF EXISTS trg_financial_exception_history_guard "
        "ON financial_exception_history_event;"
    )
    op.execute("DROP TRIGGER IF EXISTS trg_financial_exception_guard ON financial_exception;")
    op.execute("DROP FUNCTION IF EXISTS mizan_financial_exception_consistency_check();")
    op.execute("DROP FUNCTION IF EXISTS mizan_financial_exception_history_guard();")
    op.execute("DROP FUNCTION IF EXISTS mizan_financial_exception_guard();")
    op.drop_table("financial_exception_history_event")
    op.drop_index(
        "ix_financial_exception_run_created",
        table_name="financial_exception",
    )
    op.drop_index(
        "ix_financial_exception_run_outcome",
        table_name="financial_exception",
    )
    op.drop_table("financial_exception")
