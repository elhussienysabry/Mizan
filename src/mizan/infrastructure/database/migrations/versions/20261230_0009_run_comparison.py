"""run comparison

Adds additive Phase 8.11 run comparison and explicit declaration tables:

* `matching_run_identity_definition` and
  `matching_run_identity_boundary_declaration` record an explicitly declared
  per-run identity definition without inferring a default anchor rule.
* `matching_run_boundary_evaluation` records explicit per-boundary evaluation
  completeness.
* `run_comparison`, `run_comparison_item`, `run_comparison_uncompared_group`,
  `run_comparison_condition`, and `run_comparison_technical_condition` store
  immutable comparison attempts, classified items or diagnostic partial items,
  uncompared groups, separate financial-condition comparisons, and
  comparison-scoped technical conditions.

No existing table, row, matching decision, discrepancy condition, exception,
or evidence packet is modified. Q-1, Q-2, and Q-3 remain pending and no
automatic comparison initiation is introduced.

Revision ID: 20261230_0009
Revises: 20261230_0008
Create Date: 2026-12-30
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261230_0009"
down_revision: str | None = "20261230_0008"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NEW_TABLES = (
    "matching_run_identity_definition",
    "matching_run_identity_boundary_declaration",
    "matching_run_boundary_evaluation",
    "run_comparison",
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
)

GUARDED_TABLES = NEW_TABLES


def _create_guard_functions() -> None:
    op.execute(
        """
        CREATE FUNCTION mizan_comparison_header_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION 'run_comparison rows are immutable and cannot be truncated';
            END IF;
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION 'run_comparison rows are immutable and cannot be deleted';
            END IF;
            IF TG_OP = 'UPDATE' THEN
                RAISE EXCEPTION 'run_comparison rows are immutable and cannot be updated';
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION mizan_comparison_immutable_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION '% rows are immutable and cannot be truncated', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION '% rows are immutable and cannot be deleted', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'UPDATE' THEN
                RAISE EXCEPTION '% rows are immutable and cannot be updated', TG_TABLE_NAME;
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )
    op.execute(
        """
        CREATE FUNCTION mizan_comparison_child_guard() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            parent_state text;
        BEGIN
            IF TG_OP = 'TRUNCATE' THEN
                RAISE EXCEPTION '% rows are immutable and cannot be truncated', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'DELETE' THEN
                RAISE EXCEPTION '% rows are immutable and cannot be deleted', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'UPDATE' THEN
                RAISE EXCEPTION '% rows are immutable and cannot be updated', TG_TABLE_NAME;
            END IF;
            IF TG_OP = 'INSERT' THEN
                SELECT completion_state
                INTO parent_state
                FROM run_comparison
                WHERE comparison_id = NEW.comparison_id;
                IF NOT FOUND THEN
                    RAISE EXCEPTION 'comparison % not found', NEW.comparison_id;
                END IF;
                IF TG_TABLE_NAME = 'run_comparison_item' THEN
                    IF NEW.item_kind = 'Comparison'
                       AND parent_state NOT IN ('Completed', 'Completed with Limitations') THEN
                        RAISE EXCEPTION
                            'comparison items require a completed comparison attempt';
                    ELSIF NEW.item_kind = 'Diagnostic' AND parent_state <> 'Failed' THEN
                        RAISE EXCEPTION
                            'diagnostic partial items require a failed comparison attempt';
                    END IF;
                ELSIF parent_state NOT IN ('Completed', 'Completed with Limitations') THEN
                    RAISE EXCEPTION
                        '% rows require a completed comparison attempt', TG_TABLE_NAME;
                END IF;
                RETURN NEW;
            END IF;
            RETURN NEW;
        END;
        $$;
        """
    )


def _create_guards() -> None:
    for table in GUARDED_TABLES:
        if table == "run_comparison":
            func = "mizan_comparison_header_guard()"
        elif table in (
            "run_comparison_item",
            "run_comparison_uncompared_group",
            "run_comparison_condition",
            "run_comparison_technical_condition",
        ):
            func = "mizan_comparison_child_guard()"
        else:
            func = "mizan_comparison_immutable_guard()"
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_guard
            BEFORE INSERT OR UPDATE OR DELETE ON {table}
            FOR EACH ROW EXECUTE FUNCTION {func};
            """
        )
        op.execute(
            f"""
            CREATE TRIGGER trg_{table}_truncate_guard
            BEFORE TRUNCATE ON {table}
            FOR EACH STATEMENT EXECUTE FUNCTION {func};
            """
        )


def upgrade() -> None:
    op.create_table(
        "matching_run_identity_definition",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("identity_definition_ref", sa.Text(), nullable=False),
        sa.Column("declared_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "matching_run_id", name=op.f("pk_matching_run_identity_definition")
        ),
        sa.CheckConstraint(
            "length(identity_definition_ref) > 0",
            name=op.f("ck_matching_run_identity_definition_identity_definition_ref_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_matching_run_identity_definition_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )
    op.create_table(
        "matching_run_identity_boundary_declaration",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("anchor_side", sa.Text(), nullable=False),
        sa.Column("anchor_member_role", sa.Text(), nullable=False),
        sa.Column("anchor_reference_category", sa.Text(), nullable=False),
        sa.Column("anchor_reference_field", sa.Text(), nullable=True),
        sa.Column("declared_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "matching_run_id",
            "boundary",
            name=op.f("pk_matching_run_identity_boundary_declaration"),
        ),
        sa.CheckConstraint(
            "anchor_member_role IN ('CanonicalOrder', 'CanonicalPaymentEvent', 'CanonicalSettlementBatch', 'CanonicalSettlementLine', 'CanonicalBankTransaction')",  # noqa: E501
            name=op.f("ck_matching_run_identity_boundary_declaration_anchor_member_role_allowed"),
        ),
        sa.CheckConstraint(
            "anchor_reference_category IN ('supplied_reference', 'positional_discriminator')",
            name=op.f(
                "ck_matching_run_identity_boundary_declaration_anchor_reference_category_allowed"
            ),
        ),
        sa.CheckConstraint(
            "anchor_side IN ('first_stage', 'second_stage')",
            name=op.f("ck_matching_run_identity_boundary_declaration_anchor_side_allowed"),
        ),
        sa.CheckConstraint(
            "boundary IN ('orders_to_payments', 'payments_to_gateway_settlements', 'gateway_settlements_to_bank_transactions')",  # noqa: E501
            name=op.f("ck_matching_run_identity_boundary_declaration_boundary_allowed"),
        ),
        sa.CheckConstraint(
            "(anchor_reference_category = 'supplied_reference' AND anchor_reference_field IS NOT NULL AND length(anchor_reference_field) > 0) OR (anchor_reference_category = 'positional_discriminator' AND anchor_reference_field IS NULL)",  # noqa: E501
            name=op.f(
                "ck_matching_run_identity_boundary_declaration_reference_category_field_pairing"
            ),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run_identity_definition.matching_run_id"],
            name="fk_identity_boundary_declaration_definition",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )
    op.create_table(
        "matching_run_boundary_evaluation",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("complete", sa.Boolean(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "matching_run_id", "boundary", name=op.f("pk_matching_run_boundary_evaluation")
        ),
        sa.CheckConstraint(
            "boundary IN ('orders_to_payments', 'payments_to_gateway_settlements', 'gateway_settlements_to_bank_transactions')",  # noqa: E501
            name=op.f("ck_matching_run_boundary_evaluation_boundary_allowed"),
        ),
        sa.CheckConstraint(
            "(complete = TRUE AND reason IS NULL) OR (complete = FALSE AND reason IS NOT NULL AND length(reason) > 0)",  # noqa: E501
            name=op.f("ck_matching_run_boundary_evaluation_completeness_reason_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_matching_run_boundary_evaluation_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )
    op.create_table(
        "run_comparison",
        sa.Column("comparison_id", sa.Uuid(), nullable=False),
        sa.Column("input_identity", sa.Text(), nullable=False),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("initiation_origin", sa.Text(), nullable=False),
        sa.Column("baseline_run_id", sa.Uuid(), nullable=False),
        sa.Column("target_run_id", sa.Uuid(), nullable=False),
        sa.Column("baseline_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("target_snapshot_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_rule_version_id", sa.Uuid(), nullable=True),
        sa.Column("target_rule_version_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_identity_definition_ref", sa.Text(), nullable=True),
        sa.Column("target_identity_definition_ref", sa.Text(), nullable=True),
        sa.Column(
            "requested_boundary_scope", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column(
            "evaluated_boundary_scope", postgresql.JSONB(astext_type=sa.Text()), nullable=False
        ),
        sa.Column("excluded_boundaries", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("period_context", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("comparability_state", sa.Text(), nullable=False),
        sa.Column("completion_state", sa.Text(), nullable=False),
        sa.Column("inconsistency_status", sa.Text(), nullable=False),
        sa.Column("refusal_condition", sa.Text(), nullable=True),
        sa.Column("refusal_detail", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("limitations", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("boundary_summaries", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("outcome_coverage", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("evidence_coverage", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("baseline_content_fingerprint", sa.Text(), nullable=True),
        sa.Column("target_content_fingerprint", sa.Text(), nullable=True),
        sa.Column("failure_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("comparison_id", name=op.f("pk_run_comparison")),
        sa.CheckConstraint(
            "attempt_number > 0", name=op.f("ck_run_comparison_attempt_number_positive")
        ),
        sa.CheckConstraint(
            "baseline_content_fingerprint IS NULL OR length(baseline_content_fingerprint) > 0",
            name=op.f("ck_run_comparison_baseline_fingerprint_non_empty"),
        ),
        sa.CheckConstraint(
            "baseline_identity_definition_ref IS NULL OR length(baseline_identity_definition_ref) > 0",  # noqa: E501
            name=op.f("ck_run_comparison_baseline_identity_ref_non_empty"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(boundary_summaries) = 'array'",
            name=op.f("ck_run_comparison_boundary_summaries_array"),
        ),
        sa.CheckConstraint(
            "comparability_state IN ('Identical Condition', 'Different Declared Condition', 'Not Comparable')",  # noqa: E501
            name=op.f("ck_run_comparison_comparability_state_allowed"),
        ),
        sa.CheckConstraint(
            "completion_state IN ('Refused', 'Failed', 'Completed with Limitations', 'Completed')",
            name=op.f("ck_run_comparison_completion_state_allowed"),
        ),
        sa.CheckConstraint(
            "baseline_run_id <> target_run_id", name=op.f("ck_run_comparison_distinct_runs")
        ),
        sa.CheckConstraint(
            "jsonb_typeof(evaluated_boundary_scope) = 'array'",
            name=op.f("ck_run_comparison_evaluated_scope_array"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(evidence_coverage) = 'object'",
            name=op.f("ck_run_comparison_evidence_coverage_object"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(excluded_boundaries) = 'array'",
            name=op.f("ck_run_comparison_excluded_boundaries_array"),
        ),
        sa.CheckConstraint(
            "failure_message IS NULL OR length(failure_message) > 0",
            name=op.f("ck_run_comparison_failure_message_non_empty"),
        ),
        sa.CheckConstraint(
            "inconsistency_status IN ('Present', 'Absent', 'Undetermined')",
            name=op.f("ck_run_comparison_inconsistency_status_allowed"),
        ),
        sa.CheckConstraint(
            "initiation_origin IN ('Requested', 'Automatic')",
            name=op.f("ck_run_comparison_initiation_origin_allowed"),
        ),
        sa.CheckConstraint(
            "input_identity ~ '^[0-9a-f]{64}$'", name=op.f("ck_run_comparison_input_identity_hex")
        ),
        sa.CheckConstraint(
            "jsonb_typeof(limitations) = 'array'", name=op.f("ck_run_comparison_limitations_array")
        ),
        sa.CheckConstraint(
            "jsonb_typeof(outcome_coverage) = 'object'",
            name=op.f("ck_run_comparison_outcome_coverage_object"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(period_context) = 'object'",
            name=op.f("ck_run_comparison_period_context_object"),
        ),
        sa.CheckConstraint(
            "refusal_condition IN ('Run Unavailable', 'Scope Undeclared', 'Scope Outside Run Declaration', 'Identity Definition Missing', 'Identity Definition Mismatch', 'Run Not Terminal', 'Comparison Context Changed')",  # noqa: E501
            name=op.f("ck_run_comparison_refusal_condition_allowed"),
        ),
        sa.CheckConstraint(
            "(completion_state = 'Refused' AND refusal_condition IS NOT NULL) OR (completion_state <> 'Refused' AND refusal_condition IS NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_refusal_condition_pairing"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(refusal_detail) = 'object'",
            name=op.f("ck_run_comparison_refusal_detail_object"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(requested_boundary_scope) = 'array'",
            name=op.f("ck_run_comparison_requested_scope_array"),
        ),
        sa.CheckConstraint(
            "target_content_fingerprint IS NULL OR length(target_content_fingerprint) > 0",
            name=op.f("ck_run_comparison_target_fingerprint_non_empty"),
        ),
        sa.CheckConstraint(
            "target_identity_definition_ref IS NULL OR length(target_identity_definition_ref) > 0",
            name=op.f("ck_run_comparison_target_identity_ref_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["baseline_rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name="fk_run_comparison_baseline_rule_version",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["baseline_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_run_comparison_baseline_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["baseline_snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name="fk_run_comparison_baseline_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name="fk_run_comparison_target_rule_version",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_run_comparison_target_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name="fk_run_comparison_target_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.UniqueConstraint(
            "comparison_id", "baseline_run_id", name="uq_run_comparison_id_baseline"
        ),
        sa.UniqueConstraint("comparison_id", "target_run_id", name="uq_run_comparison_id_target"),
        sa.UniqueConstraint(
            "input_identity", "attempt_number", name="uq_run_comparison_input_attempt"
        ),
    )
    op.create_index(
        "ix_run_comparison_baseline_target",
        "run_comparison",
        ["baseline_run_id", "target_run_id"],
        unique=False,
    )
    op.create_index(
        "uq_run_comparison_completed_input_identity",
        "run_comparison",
        ["input_identity"],
        unique=True,
        postgresql_where=sa.text("completion_state = 'Completed'"),
    )
    op.create_table(
        "run_comparison_item",
        sa.Column("comparison_item_id", sa.Uuid(), nullable=False),
        sa.Column("comparison_id", sa.Uuid(), nullable=False),
        sa.Column("item_kind", sa.Text(), nullable=False),
        sa.Column("is_incomplete", sa.Boolean(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("identity_key", sa.Text(), nullable=False),
        sa.Column("anchor_side", sa.Text(), nullable=False),
        sa.Column("anchor_reference", sa.Text(), nullable=False),
        sa.Column("identity_state", sa.Text(), nullable=False),
        sa.Column("pairing_result", sa.Text(), nullable=False),
        sa.Column("classification", sa.Text(), nullable=True),
        sa.Column("baseline_run_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_outcome_id", sa.Uuid(), nullable=True),
        sa.Column("target_run_id", sa.Uuid(), nullable=True),
        sa.Column("target_outcome_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_disposition", sa.Text(), nullable=True),
        sa.Column("target_disposition", sa.Text(), nullable=True),
        sa.Column("baseline_provenance", sa.Text(), nullable=True),
        sa.Column("target_provenance", sa.Text(), nullable=True),
        sa.Column("baseline_composition", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("target_composition", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("difference_detail", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("baseline_evidence_packet_id", sa.Uuid(), nullable=True),
        sa.Column("target_evidence_packet_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_evidence_availability", sa.Text(), nullable=False),
        sa.Column("target_evidence_availability", sa.Text(), nullable=False),
        sa.Column("baseline_reason_code", sa.Text(), nullable=True),
        sa.Column("baseline_unresolved_marker", sa.Text(), nullable=True),
        sa.Column("target_reason_code", sa.Text(), nullable=True),
        sa.Column("target_unresolved_marker", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("comparison_item_id", name=op.f("pk_run_comparison_item")),
        sa.CheckConstraint(
            "length(anchor_reference) > 0",
            name=op.f("ck_run_comparison_item_anchor_reference_non_empty"),
        ),
        sa.CheckConstraint(
            "anchor_side IN ('first_stage', 'second_stage')",
            name=op.f("ck_run_comparison_item_anchor_side_allowed"),
        ),
        sa.CheckConstraint(
            "baseline_disposition IN ('Confirmed Match', 'Ambiguous Candidate', 'Unmatched / Exception')",  # noqa: E501
            name=op.f("ck_run_comparison_item_baseline_disposition_allowed"),
        ),
        sa.CheckConstraint(
            "baseline_evidence_availability IN ('Available', 'Unavailable', 'Absent')",
            name=op.f("ck_run_comparison_item_baseline_evidence_availability_allowed"),
        ),
        sa.CheckConstraint(
            "(baseline_evidence_availability = 'Available' AND baseline_evidence_packet_id IS NOT NULL) OR (baseline_evidence_availability = 'Unavailable' AND baseline_outcome_id IS NOT NULL) OR (baseline_evidence_availability = 'Absent' AND baseline_outcome_id IS NULL AND baseline_evidence_packet_id IS NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_baseline_evidence_availability_pairing"),
        ),
        sa.CheckConstraint(
            "baseline_unresolved_marker IS NULL OR length(baseline_unresolved_marker) > 0",
            name=op.f("ck_run_comparison_item_baseline_marker_non_empty"),
        ),
        sa.CheckConstraint(
            "(baseline_outcome_id IS NULL AND baseline_disposition IS NULL AND baseline_provenance IS NULL) OR (baseline_outcome_id IS NOT NULL AND baseline_disposition IS NOT NULL AND baseline_provenance IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_baseline_outcome_attributes_pairing"),
        ),
        sa.CheckConstraint(
            "baseline_provenance IN ('caller_declared', 'engine_evaluated')",
            name=op.f("ck_run_comparison_item_baseline_provenance_allowed"),
        ),
        sa.CheckConstraint(
            "baseline_reason_code IS NULL OR length(baseline_reason_code) > 0",
            name=op.f("ck_run_comparison_item_baseline_reason_non_empty"),
        ),
        sa.CheckConstraint(
            "(baseline_run_id IS NULL AND baseline_outcome_id IS NULL) OR (baseline_run_id IS NOT NULL AND baseline_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_baseline_run_outcome_pairing"),
        ),
        sa.CheckConstraint(
            "boundary IN ('orders_to_payments', 'payments_to_gateway_settlements', 'gateway_settlements_to_bank_transactions')",  # noqa: E501
            name=op.f("ck_run_comparison_item_boundary_allowed"),
        ),
        sa.CheckConstraint(
            "classification IN ('Added Outcome', 'Dropped Outcome', 'Changed Outcome', 'Regrouped Outcome', 'Unchanged')",  # noqa: E501
            name=op.f("ck_run_comparison_item_classification_allowed"),
        ),
        sa.CheckConstraint(
            "classification IS NULL OR (classification = 'Added Outcome' AND baseline_outcome_id IS NULL AND target_outcome_id IS NOT NULL) OR (classification = 'Dropped Outcome' AND baseline_outcome_id IS NOT NULL AND target_outcome_id IS NULL) OR (classification IN ('Changed Outcome', 'Regrouped Outcome', 'Unchanged') AND baseline_outcome_id IS NOT NULL AND target_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_classification_presence_shape"),
        ),
        sa.CheckConstraint(
            "classification IS NULL OR identity_state = 'Resolved'",
            name=op.f("ck_run_comparison_item_classification_requires_resolved"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(difference_detail) = 'array'",
            name=op.f("ck_run_comparison_item_difference_detail_array"),
        ),
        sa.CheckConstraint(
            "length(identity_key) > 0", name=op.f("ck_run_comparison_item_identity_key_non_empty")
        ),
        sa.CheckConstraint(
            "identity_state IN ('Resolved', 'Unidentifiable', 'Collision')",
            name=op.f("ck_run_comparison_item_identity_state_allowed"),
        ),
        sa.CheckConstraint(
            "item_kind IN ('Comparison', 'Diagnostic')",
            name=op.f("ck_run_comparison_item_item_kind_allowed"),
        ),
        sa.CheckConstraint(
            "(item_kind = 'Comparison' AND is_incomplete = FALSE AND classification IS NOT NULL) OR (item_kind = 'Diagnostic' AND is_incomplete = TRUE AND classification IS NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_item_kind_completeness_pairing"),
        ),
        sa.CheckConstraint(
            "pairing_result IN ('Paired', 'Baseline only', 'Target only', 'Unpaired: unidentifiable', 'Unpaired: anchor side mismatch')",  # noqa: E501
            name=op.f("ck_run_comparison_item_pairing_result_allowed"),
        ),
        sa.CheckConstraint(
            "target_disposition IN ('Confirmed Match', 'Ambiguous Candidate', 'Unmatched / Exception')",  # noqa: E501
            name=op.f("ck_run_comparison_item_target_disposition_allowed"),
        ),
        sa.CheckConstraint(
            "target_evidence_availability IN ('Available', 'Unavailable', 'Absent')",
            name=op.f("ck_run_comparison_item_target_evidence_availability_allowed"),
        ),
        sa.CheckConstraint(
            "(target_evidence_availability = 'Available' AND target_evidence_packet_id IS NOT NULL) OR (target_evidence_availability = 'Unavailable' AND target_outcome_id IS NOT NULL) OR (target_evidence_availability = 'Absent' AND target_outcome_id IS NULL AND target_evidence_packet_id IS NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_target_evidence_availability_pairing"),
        ),
        sa.CheckConstraint(
            "target_unresolved_marker IS NULL OR length(target_unresolved_marker) > 0",
            name=op.f("ck_run_comparison_item_target_marker_non_empty"),
        ),
        sa.CheckConstraint(
            "(target_outcome_id IS NULL AND target_disposition IS NULL AND target_provenance IS NULL) OR (target_outcome_id IS NOT NULL AND target_disposition IS NOT NULL AND target_provenance IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_target_outcome_attributes_pairing"),
        ),
        sa.CheckConstraint(
            "target_provenance IN ('caller_declared', 'engine_evaluated')",
            name=op.f("ck_run_comparison_item_target_provenance_allowed"),
        ),
        sa.CheckConstraint(
            "target_reason_code IS NULL OR length(target_reason_code) > 0",
            name=op.f("ck_run_comparison_item_target_reason_non_empty"),
        ),
        sa.CheckConstraint(
            "(target_run_id IS NULL AND target_outcome_id IS NULL) OR (target_run_id IS NOT NULL AND target_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_item_target_run_outcome_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["baseline_run_id", "baseline_evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_run_comparison_item_baseline_evidence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id", "baseline_run_id"],
            ["run_comparison.comparison_id", "run_comparison.baseline_run_id"],
            name="fk_run_comparison_item_baseline_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["baseline_run_id", "baseline_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_item_baseline_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_item_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_run_id", "target_evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_run_comparison_item_target_evidence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id", "target_run_id"],
            ["run_comparison.comparison_id", "run_comparison.target_run_id"],
            name="fk_run_comparison_item_target_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_run_id", "target_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_item_target_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )
    op.create_index(
        "ix_run_comparison_item_comparison", "run_comparison_item", ["comparison_id"], unique=False
    )
    op.create_index(
        "uq_run_comparison_item_comparison_identity",
        "run_comparison_item",
        ["comparison_id", "identity_key"],
        unique=True,
        postgresql_where=sa.text("item_kind = 'Comparison'"),
    )
    op.create_table(
        "run_comparison_uncompared_group",
        sa.Column("uncompared_id", sa.Uuid(), nullable=False),
        sa.Column("comparison_id", sa.Uuid(), nullable=False),
        sa.Column("group_kind", sa.Text(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("anchor_side", sa.Text(), nullable=True),
        sa.Column("anchor_reference", sa.Text(), nullable=True),
        sa.Column("identity_key", sa.Text(), nullable=True),
        sa.Column("identity_state", sa.Text(), nullable=True),
        sa.Column("reason_code", sa.Text(), nullable=False),
        sa.Column("baseline_run_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_outcome_id", sa.Uuid(), nullable=True),
        sa.Column("target_run_id", sa.Uuid(), nullable=True),
        sa.Column("target_outcome_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_provenance", sa.Text(), nullable=True),
        sa.Column("target_provenance", sa.Text(), nullable=True),
        sa.Column("baseline_composition", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("target_composition", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("detail", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint("uncompared_id", name=op.f("pk_run_comparison_uncompared_group")),
        sa.CheckConstraint(
            "anchor_reference IS NULL OR length(anchor_reference) > 0",
            name=op.f("ck_run_comparison_uncompared_group_anchor_reference_non_empty"),
        ),
        sa.CheckConstraint(
            "anchor_side IS NULL OR length(anchor_side) > 0",
            name=op.f("ck_run_comparison_uncompared_group_anchor_side_valid_or_absent"),
        ),
        sa.CheckConstraint(
            "baseline_provenance IN ('caller_declared', 'engine_evaluated')",
            name=op.f("ck_run_comparison_uncompared_group_baseline_provenance_allowed"),
        ),
        sa.CheckConstraint(
            "(baseline_run_id IS NULL AND baseline_outcome_id IS NULL) OR (baseline_run_id IS NOT NULL AND baseline_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_uncompared_group_baseline_run_outcome_pairing"),
        ),
        sa.CheckConstraint(
            "boundary IN ('orders_to_payments', 'payments_to_gateway_settlements', 'gateway_settlements_to_bank_transactions')",  # noqa: E501
            name=op.f("ck_run_comparison_uncompared_group_boundary_allowed"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(detail) = 'object'",
            name=op.f("ck_run_comparison_uncompared_group_detail_object"),
        ),
        sa.CheckConstraint(
            "group_kind IN ('Unidentifiable (baseline)', 'Unidentifiable (target)', 'Collision (baseline)', 'Collision (target)', 'Anchor Side Mismatch', 'Provenance Mismatch')",  # noqa: E501
            name=op.f("ck_run_comparison_uncompared_group_group_kind_allowed"),
        ),
        sa.CheckConstraint(
            "identity_key IS NULL OR length(identity_key) > 0",
            name=op.f("ck_run_comparison_uncompared_group_identity_key_non_empty"),
        ),
        sa.CheckConstraint(
            "identity_state IN ('Resolved', 'Unidentifiable', 'Collision')",
            name=op.f("ck_run_comparison_uncompared_group_identity_state_allowed"),
        ),
        sa.CheckConstraint(
            "length(reason_code) > 0",
            name=op.f("ck_run_comparison_uncompared_group_reason_code_non_empty"),
        ),
        sa.CheckConstraint(
            "baseline_outcome_id IS NOT NULL OR target_outcome_id IS NOT NULL",
            name=op.f("ck_run_comparison_uncompared_group_requires_outcome_reference"),
        ),
        sa.CheckConstraint(
            "target_provenance IN ('caller_declared', 'engine_evaluated')",
            name=op.f("ck_run_comparison_uncompared_group_target_provenance_allowed"),
        ),
        sa.CheckConstraint(
            "(target_run_id IS NULL AND target_outcome_id IS NULL) OR (target_run_id IS NOT NULL AND target_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_uncompared_group_target_run_outcome_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id", "baseline_run_id"],
            ["run_comparison.comparison_id", "run_comparison.baseline_run_id"],
            name="fk_run_comparison_uncompared_baseline_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["baseline_run_id", "baseline_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_uncompared_baseline_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_uncompared_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id", "target_run_id"],
            ["run_comparison.comparison_id", "run_comparison.target_run_id"],
            name="fk_run_comparison_uncompared_target_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_run_id", "target_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_uncompared_target_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
    )
    op.create_index(
        "ix_run_comparison_uncompared_comparison",
        "run_comparison_uncompared_group",
        ["comparison_id"],
        unique=False,
    )
    op.create_table(
        "run_comparison_condition",
        sa.Column("condition_comparison_id", sa.Uuid(), nullable=False),
        sa.Column("comparison_id", sa.Uuid(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("identity_key", sa.Text(), nullable=False),
        sa.Column("anchor_side", sa.Text(), nullable=False),
        sa.Column("anchor_reference", sa.Text(), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("reason_code", sa.Text(), nullable=True),
        sa.Column("baseline_run_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_outcome_id", sa.Uuid(), nullable=True),
        sa.Column("target_run_id", sa.Uuid(), nullable=True),
        sa.Column("target_outcome_id", sa.Uuid(), nullable=True),
        sa.Column("baseline_conditions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("target_conditions", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("difference_detail", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.PrimaryKeyConstraint(
            "condition_comparison_id", name=op.f("pk_run_comparison_condition")
        ),
        sa.CheckConstraint(
            "length(anchor_reference) > 0",
            name=op.f("ck_run_comparison_condition_anchor_reference_non_empty"),
        ),
        sa.CheckConstraint(
            "anchor_side IN ('first_stage', 'second_stage')",
            name=op.f("ck_run_comparison_condition_anchor_side_allowed"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(baseline_conditions) = 'array'",
            name=op.f("ck_run_comparison_condition_baseline_conditions_array"),
        ),
        sa.CheckConstraint(
            "(baseline_run_id IS NULL AND baseline_outcome_id IS NULL) OR (baseline_run_id IS NOT NULL AND baseline_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_condition_baseline_run_outcome_pairing"),
        ),
        sa.CheckConstraint(
            "boundary IN ('orders_to_payments', 'payments_to_gateway_settlements', 'gateway_settlements_to_bank_transactions')",  # noqa: E501
            name=op.f("ck_run_comparison_condition_boundary_allowed"),
        ),
        sa.CheckConstraint(
            "category IN ('amount_difference_observed', 'missing_counterpart_observed', 'ambiguous_relationship_unresolved')",  # noqa: E501
            name=op.f("ck_run_comparison_condition_category_allowed"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(difference_detail) = 'array'",
            name=op.f("ck_run_comparison_condition_difference_detail_array"),
        ),
        sa.CheckConstraint(
            "length(identity_key) > 0",
            name=op.f("ck_run_comparison_condition_identity_key_non_empty"),
        ),
        sa.CheckConstraint(
            "reason_code IS NULL OR length(reason_code) > 0",
            name=op.f("ck_run_comparison_condition_reason_code_non_empty"),
        ),
        sa.CheckConstraint(
            "baseline_outcome_id IS NOT NULL OR target_outcome_id IS NOT NULL",
            name=op.f("ck_run_comparison_condition_requires_outcome_reference"),
        ),
        sa.CheckConstraint(
            "status IN ('Newly Observed', 'No Longer Observed', 'Unchanged', 'Changed', 'Unreliable')",  # noqa: E501
            name=op.f("ck_run_comparison_condition_status_allowed"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(target_conditions) = 'array'",
            name=op.f("ck_run_comparison_condition_target_conditions_array"),
        ),
        sa.CheckConstraint(
            "(target_run_id IS NULL AND target_outcome_id IS NULL) OR (target_run_id IS NOT NULL AND target_outcome_id IS NOT NULL)",  # noqa: E501
            name=op.f("ck_run_comparison_condition_target_run_outcome_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id", "baseline_run_id"],
            ["run_comparison.comparison_id", "run_comparison.baseline_run_id"],
            name="fk_run_comparison_condition_baseline_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["baseline_run_id", "baseline_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_condition_baseline_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_condition_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id", "target_run_id"],
            ["run_comparison.comparison_id", "run_comparison.target_run_id"],
            name="fk_run_comparison_condition_target_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_run_id", "target_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_condition_target_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.UniqueConstraint(
            "comparison_id",
            "boundary",
            "identity_key",
            "category",
            name="uq_run_comparison_condition_identity_category",
        ),
    )
    op.create_index(
        "ix_run_comparison_condition_comparison",
        "run_comparison_condition",
        ["comparison_id"],
        unique=False,
    )
    op.create_table(
        "run_comparison_technical_condition",
        sa.Column("technical_condition_id", sa.Uuid(), nullable=False),
        sa.Column("comparison_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.Text(), nullable=False),
        sa.Column("condition_key", sa.Text(), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint(
            "technical_condition_id", name=op.f("pk_run_comparison_technical_condition")
        ),
        sa.CheckConstraint(
            "length(code) > 0", name=op.f("ck_run_comparison_technical_condition_code_non_empty")
        ),
        sa.CheckConstraint(
            "length(condition_key) > 0",
            name=op.f("ck_run_comparison_technical_condition_condition_key_non_empty"),
        ),
        sa.CheckConstraint(
            "jsonb_typeof(details) = 'object'",
            name=op.f("ck_run_comparison_technical_condition_details_object"),
        ),
        sa.CheckConstraint(
            "length(message) > 0",
            name=op.f("ck_run_comparison_technical_condition_message_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_technical_condition_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.UniqueConstraint(
            "comparison_id",
            "code",
            "condition_key",
            name="uq_run_comparison_technical_condition_key",
        ),
    )

    _create_guard_functions()
    _create_guards()


def downgrade() -> None:
    for table in reversed(GUARDED_TABLES):
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_truncate_guard ON {table};")
        op.execute(f"DROP TRIGGER IF EXISTS trg_{table}_guard ON {table};")
    op.execute("DROP FUNCTION IF EXISTS mizan_comparison_child_guard();")
    op.execute("DROP FUNCTION IF EXISTS mizan_comparison_immutable_guard();")
    op.execute("DROP FUNCTION IF EXISTS mizan_comparison_header_guard();")
    for table in reversed(NEW_TABLES):
        if table == "run_comparison_condition":
            op.drop_index("ix_run_comparison_condition_comparison", table_name=table)
        elif table == "run_comparison_uncompared_group":
            op.drop_index("ix_run_comparison_uncompared_comparison", table_name=table)
        elif table == "run_comparison_item":
            op.drop_index("ix_run_comparison_item_comparison", table_name=table)
            op.drop_index("uq_run_comparison_item_comparison_identity", table_name=table)
        elif table == "run_comparison":
            op.drop_index("uq_run_comparison_completed_input_identity", table_name=table)
            op.drop_index("ix_run_comparison_baseline_target", table_name=table)
        op.drop_table(table)
