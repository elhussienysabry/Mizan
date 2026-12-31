"""ORM models for Phase 8.11 run comparison records.

The tables are additive. They never alter matching runs, outcomes, comparison
units, compositions, financial conditions, exception records, or evidence
packets. Comparison declarations and comparison results are immutable/insert-once
and protected by PostgreSQL triggers and exact composite foreign keys.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Integer,
    Text,
    UniqueConstraint,
    Uuid,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from mizan.infrastructure.database.base import Base

BOUNDARY_VALUES = (
    "orders_to_payments",
    "payments_to_gateway_settlements",
    "gateway_settlements_to_bank_transactions",
)
ANCHOR_SIDES = ("first_stage", "second_stage")
ANCHOR_REFERENCE_CATEGORIES = ("supplied_reference", "positional_discriminator")
CANONICAL_RECORD_TYPE_VALUES = (
    "CanonicalOrder",
    "CanonicalPaymentEvent",
    "CanonicalSettlementBatch",
    "CanonicalSettlementLine",
    "CanonicalBankTransaction",
)
INITIATION_ORIGINS = ("Requested", "Automatic")
COMPARABILITY_STATES = (
    "Identical Condition",
    "Different Declared Condition",
    "Not Comparable",
)
COMPLETION_STATES = (
    "Refused",
    "Failed",
    "Completed with Limitations",
    "Completed",
)
INCONSISTENCY_STATUSES = ("Present", "Absent", "Undetermined")
REFUSAL_CONDITIONS = (
    "Run Unavailable",
    "Scope Undeclared",
    "Scope Outside Run Declaration",
    "Identity Definition Missing",
    "Identity Definition Mismatch",
    "Run Not Terminal",
    "Comparison Context Changed",
)
IDENTITY_STATES = ("Resolved", "Unidentifiable", "Collision")
PAIRING_RESULTS = (
    "Paired",
    "Baseline only",
    "Target only",
    "Unpaired: unidentifiable",
    "Unpaired: anchor side mismatch",
)
OUTCOME_CLASSIFICATIONS = (
    "Added Outcome",
    "Dropped Outcome",
    "Changed Outcome",
    "Regrouped Outcome",
    "Unchanged",
)
UNCOMPARED_GROUP_KINDS = (
    "Unidentifiable (baseline)",
    "Unidentifiable (target)",
    "Collision (baseline)",
    "Collision (target)",
    "Anchor Side Mismatch",
    "Provenance Mismatch",
)
CONDITION_COMPARISON_STATUSES = (
    "Newly Observed",
    "No Longer Observed",
    "Unchanged",
    "Changed",
    "Unreliable",
)
EVIDENCE_AVAILABILITIES = ("Available", "Unavailable", "Absent")
COMPARISON_ITEM_KINDS = ("Comparison", "Diagnostic")
DISPOSITION_VALUES = (
    "Confirmed Match",
    "Ambiguous Candidate",
    "Unmatched / Exception",
)
PROVENANCE_SOURCES = ("caller_declared", "engine_evaluated")
CONDITION_CATEGORIES = (
    "amount_difference_observed",
    "missing_counterpart_observed",
    "ambiguous_relationship_unresolved",
)


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def _text_or_absent(column: str) -> str:
    return f"{column} IS NULL OR length({column}) > 0"


class MatchingRunIdentityDefinition(Base):
    """Explicitly declared identity definition for one matching run."""

    __tablename__ = "matching_run_identity_definition"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_matching_run_identity_definition_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            "length(identity_definition_ref) > 0",
            name="identity_definition_ref_non_empty",
        ),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    identity_definition_ref: Mapped[str] = mapped_column(Text, nullable=False)
    declared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MatchingRunIdentityBoundaryDeclaration(Base):
    """Explicit per-boundary anchor declaration belonging to a run definition."""

    __tablename__ = "matching_run_identity_boundary_declaration"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run_identity_definition.matching_run_id"],
            name="fk_identity_boundary_declaration_definition",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint(_in_list("anchor_side", ANCHOR_SIDES), name="anchor_side_allowed"),
        CheckConstraint(
            _in_list("anchor_member_role", CANONICAL_RECORD_TYPE_VALUES),
            name="anchor_member_role_allowed",
        ),
        CheckConstraint(
            _in_list("anchor_reference_category", ANCHOR_REFERENCE_CATEGORIES),
            name="anchor_reference_category_allowed",
        ),
        CheckConstraint(
            "(anchor_reference_category = 'supplied_reference' "
            "AND anchor_reference_field IS NOT NULL "
            "AND length(anchor_reference_field) > 0) OR "
            "(anchor_reference_category = 'positional_discriminator' "
            "AND anchor_reference_field IS NULL)",
            name="reference_category_field_pairing",
        ),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    boundary: Mapped[str] = mapped_column(Text, primary_key=True)
    anchor_side: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_member_role: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_reference_category: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_reference_field: Mapped[str | None] = mapped_column(Text, nullable=True)
    declared_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MatchingRunBoundaryEvaluation(Base):
    """Explicit recorded completeness of one boundary in one matching run."""

    __tablename__ = "matching_run_boundary_evaluation"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_matching_run_boundary_evaluation_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint(
            "(complete = TRUE AND reason IS NULL) OR "
            "(complete = FALSE AND reason IS NOT NULL AND length(reason) > 0)",
            name="completeness_reason_pairing",
        ),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    boundary: Mapped[str] = mapped_column(Text, primary_key=True)
    complete: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RunComparison(Base):
    """Immutable comparison attempt header."""

    __tablename__ = "run_comparison"
    __table_args__ = (
        ForeignKeyConstraint(
            ["baseline_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_run_comparison_baseline_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_run_comparison_target_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["baseline_snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name="fk_run_comparison_baseline_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name="fk_run_comparison_target_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["baseline_rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name="fk_run_comparison_baseline_rule_version",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name="fk_run_comparison_target_rule_version",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "comparison_id",
            "baseline_run_id",
            name="uq_run_comparison_id_baseline",
        ),
        UniqueConstraint(
            "comparison_id",
            "target_run_id",
            name="uq_run_comparison_id_target",
        ),
        UniqueConstraint(
            "input_identity",
            "attempt_number",
            name="uq_run_comparison_input_attempt",
        ),
        CheckConstraint(
            "baseline_run_id <> target_run_id",
            name="distinct_runs",
        ),
        CheckConstraint("attempt_number > 0", name="attempt_number_positive"),
        CheckConstraint("input_identity ~ '^[0-9a-f]{64}$'", name="input_identity_hex"),
        CheckConstraint(
            _in_list("initiation_origin", INITIATION_ORIGINS),
            name="initiation_origin_allowed",
        ),
        CheckConstraint(
            _in_list("comparability_state", COMPARABILITY_STATES),
            name="comparability_state_allowed",
        ),
        CheckConstraint(
            _in_list("completion_state", COMPLETION_STATES),
            name="completion_state_allowed",
        ),
        CheckConstraint(
            _in_list("inconsistency_status", INCONSISTENCY_STATUSES),
            name="inconsistency_status_allowed",
        ),
        CheckConstraint(
            _in_list("refusal_condition", REFUSAL_CONDITIONS),
            name="refusal_condition_allowed",
        ),
        CheckConstraint(
            "(completion_state = 'Refused' AND refusal_condition IS NOT NULL) OR "
            "(completion_state <> 'Refused' AND refusal_condition IS NULL)",
            name="refusal_condition_pairing",
        ),
        CheckConstraint(
            _text_or_absent("baseline_identity_definition_ref"),
            name="baseline_identity_ref_non_empty",
        ),
        CheckConstraint(
            _text_or_absent("target_identity_definition_ref"),
            name="target_identity_ref_non_empty",
        ),
        CheckConstraint(
            _text_or_absent("baseline_content_fingerprint"),
            name="baseline_fingerprint_non_empty",
        ),
        CheckConstraint(
            _text_or_absent("target_content_fingerprint"),
            name="target_fingerprint_non_empty",
        ),
        CheckConstraint(
            _text_or_absent("failure_message"),
            name="failure_message_non_empty",
        ),
        CheckConstraint(
            "jsonb_typeof(requested_boundary_scope) = 'array'",
            name="requested_scope_array",
        ),
        CheckConstraint(
            "jsonb_typeof(evaluated_boundary_scope) = 'array'",
            name="evaluated_scope_array",
        ),
        CheckConstraint(
            "jsonb_typeof(excluded_boundaries) = 'array'",
            name="excluded_boundaries_array",
        ),
        CheckConstraint(
            "jsonb_typeof(period_context) = 'object'",
            name="period_context_object",
        ),
        CheckConstraint(
            "jsonb_typeof(refusal_detail) = 'object'",
            name="refusal_detail_object",
        ),
        CheckConstraint(
            "jsonb_typeof(limitations) = 'array'",
            name="limitations_array",
        ),
        CheckConstraint(
            "jsonb_typeof(boundary_summaries) = 'array'",
            name="boundary_summaries_array",
        ),
        CheckConstraint(
            "jsonb_typeof(outcome_coverage) = 'object'",
            name="outcome_coverage_object",
        ),
        CheckConstraint(
            "jsonb_typeof(evidence_coverage) = 'object'",
            name="evidence_coverage_object",
        ),
        Index("ix_run_comparison_baseline_target", "baseline_run_id", "target_run_id"),
        Index(
            "uq_run_comparison_completed_input_identity",
            "input_identity",
            unique=True,
            postgresql_where=text("completion_state = 'Completed'"),
        ),
    )

    comparison_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    input_identity: Mapped[str] = mapped_column(Text, nullable=False)
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    initiation_origin: Mapped[str] = mapped_column(Text, nullable=False)
    baseline_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    target_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    baseline_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    target_snapshot_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_rule_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    target_rule_version_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    baseline_identity_definition_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_identity_definition_ref: Mapped[str | None] = mapped_column(Text, nullable=True)
    requested_boundary_scope: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    evaluated_boundary_scope: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    excluded_boundaries: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    period_context: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    comparability_state: Mapped[str] = mapped_column(Text, nullable=False)
    completion_state: Mapped[str] = mapped_column(Text, nullable=False)
    inconsistency_status: Mapped[str] = mapped_column(Text, nullable=False)
    refusal_condition: Mapped[str | None] = mapped_column(Text, nullable=True)
    refusal_detail: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    limitations: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    boundary_summaries: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    outcome_coverage: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    evidence_coverage: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    baseline_content_fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_content_fingerprint: Mapped[str | None] = mapped_column(Text, nullable=True)
    failure_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class RunComparisonItem(Base):
    """Immutable classified comparison item or failed-attempt diagnostic partial item."""

    __tablename__ = "run_comparison_item"
    __table_args__ = (
        ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_item_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_id", "baseline_run_id"],
            ["run_comparison.comparison_id", "run_comparison.baseline_run_id"],
            name="fk_run_comparison_item_baseline_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_id", "target_run_id"],
            ["run_comparison.comparison_id", "run_comparison.target_run_id"],
            name="fk_run_comparison_item_target_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["baseline_run_id", "baseline_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_item_baseline_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_run_id", "target_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_item_target_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["baseline_run_id", "baseline_evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_run_comparison_item_baseline_evidence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_run_id", "target_evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_run_comparison_item_target_evidence",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(_in_list("item_kind", COMPARISON_ITEM_KINDS), name="item_kind_allowed"),
        CheckConstraint(
            "(item_kind = 'Comparison' AND is_incomplete = FALSE AND classification IS NOT NULL) "
            "OR (item_kind = 'Diagnostic' AND is_incomplete = TRUE "
            "AND classification IS NULL)",
            name="item_kind_completeness_pairing",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint("length(identity_key) > 0", name="identity_key_non_empty"),
        CheckConstraint(_in_list("anchor_side", ANCHOR_SIDES), name="anchor_side_allowed"),
        CheckConstraint("length(anchor_reference) > 0", name="anchor_reference_non_empty"),
        CheckConstraint(_in_list("identity_state", IDENTITY_STATES), name="identity_state_allowed"),
        CheckConstraint(_in_list("pairing_result", PAIRING_RESULTS), name="pairing_result_allowed"),
        CheckConstraint(
            _in_list("classification", OUTCOME_CLASSIFICATIONS),
            name="classification_allowed",
        ),
        CheckConstraint(
            "classification IS NULL OR "
            "(classification = 'Added Outcome' AND baseline_outcome_id IS NULL "
            "AND target_outcome_id IS NOT NULL) OR "
            "(classification = 'Dropped Outcome' AND baseline_outcome_id IS NOT NULL "
            "AND target_outcome_id IS NULL) OR "
            "(classification IN ('Changed Outcome', 'Regrouped Outcome', 'Unchanged') "
            "AND baseline_outcome_id IS NOT NULL AND target_outcome_id IS NOT NULL)",
            name="classification_presence_shape",
        ),
        CheckConstraint(
            "classification IS NULL OR identity_state = 'Resolved'",
            name="classification_requires_resolved",
        ),
        CheckConstraint(
            "(baseline_run_id IS NULL AND baseline_outcome_id IS NULL) OR "
            "(baseline_run_id IS NOT NULL AND baseline_outcome_id IS NOT NULL)",
            name="baseline_run_outcome_pairing",
        ),
        CheckConstraint(
            "(target_run_id IS NULL AND target_outcome_id IS NULL) OR "
            "(target_run_id IS NOT NULL AND target_outcome_id IS NOT NULL)",
            name="target_run_outcome_pairing",
        ),
        CheckConstraint(
            "(baseline_outcome_id IS NULL AND baseline_disposition IS NULL "
            "AND baseline_provenance IS NULL) OR "
            "(baseline_outcome_id IS NOT NULL AND baseline_disposition IS NOT NULL "
            "AND baseline_provenance IS NOT NULL)",
            name="baseline_outcome_attributes_pairing",
        ),
        CheckConstraint(
            "(target_outcome_id IS NULL AND target_disposition IS NULL "
            "AND target_provenance IS NULL) OR "
            "(target_outcome_id IS NOT NULL AND target_disposition IS NOT NULL "
            "AND target_provenance IS NOT NULL)",
            name="target_outcome_attributes_pairing",
        ),
        CheckConstraint(
            _in_list("baseline_disposition", DISPOSITION_VALUES),
            name="baseline_disposition_allowed",
        ),
        CheckConstraint(
            _in_list("target_disposition", DISPOSITION_VALUES),
            name="target_disposition_allowed",
        ),
        CheckConstraint(
            _in_list("baseline_provenance", PROVENANCE_SOURCES),
            name="baseline_provenance_allowed",
        ),
        CheckConstraint(
            _in_list("target_provenance", PROVENANCE_SOURCES),
            name="target_provenance_allowed",
        ),
        CheckConstraint(
            _in_list("baseline_evidence_availability", EVIDENCE_AVAILABILITIES),
            name="baseline_evidence_availability_allowed",
        ),
        CheckConstraint(
            _in_list("target_evidence_availability", EVIDENCE_AVAILABILITIES),
            name="target_evidence_availability_allowed",
        ),
        CheckConstraint(
            "(baseline_evidence_availability = 'Available' "
            "AND baseline_evidence_packet_id IS NOT NULL) OR "
            "(baseline_evidence_availability = 'Unavailable' "
            "AND baseline_outcome_id IS NOT NULL) OR "
            "(baseline_evidence_availability = 'Absent' "
            "AND baseline_outcome_id IS NULL AND baseline_evidence_packet_id IS NULL)",
            name="baseline_evidence_availability_pairing",
        ),
        CheckConstraint(
            "(target_evidence_availability = 'Available' "
            "AND target_evidence_packet_id IS NOT NULL) OR "
            "(target_evidence_availability = 'Unavailable' "
            "AND target_outcome_id IS NOT NULL) OR "
            "(target_evidence_availability = 'Absent' "
            "AND target_outcome_id IS NULL AND target_evidence_packet_id IS NULL)",
            name="target_evidence_availability_pairing",
        ),
        CheckConstraint(
            "jsonb_typeof(difference_detail) = 'array'",
            name="difference_detail_array",
        ),
        CheckConstraint(_text_or_absent("baseline_reason_code"), name="baseline_reason_non_empty"),
        CheckConstraint(
            _text_or_absent("baseline_unresolved_marker"),
            name="baseline_marker_non_empty",
        ),
        CheckConstraint(_text_or_absent("target_reason_code"), name="target_reason_non_empty"),
        CheckConstraint(
            _text_or_absent("target_unresolved_marker"),
            name="target_marker_non_empty",
        ),
        Index("ix_run_comparison_item_comparison", "comparison_id"),
        Index(
            "uq_run_comparison_item_comparison_identity",
            "comparison_id",
            "identity_key",
            unique=True,
            postgresql_where=text("item_kind = 'Comparison'"),
        ),
    )

    comparison_item_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    comparison_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    item_kind: Mapped[str] = mapped_column(Text, nullable=False)
    is_incomplete: Mapped[bool] = mapped_column(Boolean, nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    identity_key: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_side: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_reference: Mapped[str] = mapped_column(Text, nullable=False)
    identity_state: Mapped[str] = mapped_column(Text, nullable=False)
    pairing_result: Mapped[str] = mapped_column(Text, nullable=False)
    classification: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_outcome_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    target_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    target_outcome_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_disposition: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_disposition: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_provenance: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_provenance: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_composition: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    target_composition: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    difference_detail: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    baseline_evidence_packet_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    target_evidence_packet_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    baseline_evidence_availability: Mapped[str] = mapped_column(Text, nullable=False)
    target_evidence_availability: Mapped[str] = mapped_column(Text, nullable=False)
    baseline_reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_unresolved_marker: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_unresolved_marker: Mapped[str | None] = mapped_column(Text, nullable=True)


class RunComparisonUncomparedGroup(Base):
    """Immutable uncompared-group entry of one completed comparison."""

    __tablename__ = "run_comparison_uncompared_group"
    __table_args__ = (
        ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_uncompared_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_id", "baseline_run_id"],
            ["run_comparison.comparison_id", "run_comparison.baseline_run_id"],
            name="fk_run_comparison_uncompared_baseline_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_id", "target_run_id"],
            ["run_comparison.comparison_id", "run_comparison.target_run_id"],
            name="fk_run_comparison_uncompared_target_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["baseline_run_id", "baseline_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_uncompared_baseline_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_run_id", "target_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_uncompared_target_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            _in_list("group_kind", UNCOMPARED_GROUP_KINDS),
            name="group_kind_allowed",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint(
            _text_or_absent("anchor_side"),
            name="anchor_side_valid_or_absent",
        ),
        CheckConstraint(
            _text_or_absent("anchor_reference"),
            name="anchor_reference_non_empty",
        ),
        CheckConstraint(_text_or_absent("identity_key"), name="identity_key_non_empty"),
        CheckConstraint(
            _in_list("identity_state", IDENTITY_STATES),
            name="identity_state_allowed",
        ),
        CheckConstraint("length(reason_code) > 0", name="reason_code_non_empty"),
        CheckConstraint(
            "(baseline_run_id IS NULL AND baseline_outcome_id IS NULL) OR "
            "(baseline_run_id IS NOT NULL AND baseline_outcome_id IS NOT NULL)",
            name="baseline_run_outcome_pairing",
        ),
        CheckConstraint(
            "(target_run_id IS NULL AND target_outcome_id IS NULL) OR "
            "(target_run_id IS NOT NULL AND target_outcome_id IS NOT NULL)",
            name="target_run_outcome_pairing",
        ),
        CheckConstraint(
            "baseline_outcome_id IS NOT NULL OR target_outcome_id IS NOT NULL",
            name="requires_outcome_reference",
        ),
        CheckConstraint(
            _in_list("baseline_provenance", PROVENANCE_SOURCES),
            name="baseline_provenance_allowed",
        ),
        CheckConstraint(
            _in_list("target_provenance", PROVENANCE_SOURCES),
            name="target_provenance_allowed",
        ),
        CheckConstraint("jsonb_typeof(detail) = 'object'", name="detail_object"),
        Index("ix_run_comparison_uncompared_comparison", "comparison_id"),
    )

    uncompared_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    comparison_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    group_kind: Mapped[str] = mapped_column(Text, nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_side: Mapped[str | None] = mapped_column(Text, nullable=True)
    anchor_reference: Mapped[str | None] = mapped_column(Text, nullable=True)
    identity_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    identity_state: Mapped[str | None] = mapped_column(Text, nullable=True)
    reason_code: Mapped[str] = mapped_column(Text, nullable=False)
    baseline_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_outcome_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    target_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    target_outcome_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_provenance: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_provenance: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_composition: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    target_composition: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    detail: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)


class RunComparisonCondition(Base):
    """Immutable financial-condition comparison separate from outcome changes."""

    __tablename__ = "run_comparison_condition"
    __table_args__ = (
        ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_condition_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_id", "baseline_run_id"],
            ["run_comparison.comparison_id", "run_comparison.baseline_run_id"],
            name="fk_run_comparison_condition_baseline_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_id", "target_run_id"],
            ["run_comparison.comparison_id", "run_comparison.target_run_id"],
            name="fk_run_comparison_condition_target_header_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["baseline_run_id", "baseline_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_condition_baseline_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_run_id", "target_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_run_comparison_condition_target_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "comparison_id",
            "boundary",
            "identity_key",
            "category",
            name="uq_run_comparison_condition_identity_category",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint("length(identity_key) > 0", name="identity_key_non_empty"),
        CheckConstraint(_in_list("anchor_side", ANCHOR_SIDES), name="anchor_side_allowed"),
        CheckConstraint("length(anchor_reference) > 0", name="anchor_reference_non_empty"),
        CheckConstraint(_in_list("category", CONDITION_CATEGORIES), name="category_allowed"),
        CheckConstraint(
            _in_list("status", CONDITION_COMPARISON_STATUSES),
            name="status_allowed",
        ),
        CheckConstraint(_text_or_absent("reason_code"), name="reason_code_non_empty"),
        CheckConstraint(
            "(baseline_run_id IS NULL AND baseline_outcome_id IS NULL) OR "
            "(baseline_run_id IS NOT NULL AND baseline_outcome_id IS NOT NULL)",
            name="baseline_run_outcome_pairing",
        ),
        CheckConstraint(
            "(target_run_id IS NULL AND target_outcome_id IS NULL) OR "
            "(target_run_id IS NOT NULL AND target_outcome_id IS NOT NULL)",
            name="target_run_outcome_pairing",
        ),
        CheckConstraint(
            "baseline_outcome_id IS NOT NULL OR target_outcome_id IS NOT NULL",
            name="requires_outcome_reference",
        ),
        CheckConstraint(
            "jsonb_typeof(baseline_conditions) = 'array'",
            name="baseline_conditions_array",
        ),
        CheckConstraint(
            "jsonb_typeof(target_conditions) = 'array'",
            name="target_conditions_array",
        ),
        CheckConstraint(
            "jsonb_typeof(difference_detail) = 'array'",
            name="difference_detail_array",
        ),
        Index("ix_run_comparison_condition_comparison", "comparison_id"),
    )

    condition_comparison_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    comparison_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    identity_key: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_side: Mapped[str] = mapped_column(Text, nullable=False)
    anchor_reference: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(Text, nullable=False)
    reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    baseline_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_outcome_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    target_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    target_outcome_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    baseline_conditions: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    target_conditions: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    difference_detail: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)


class RunComparisonTechnicalCondition(Base):
    """Immutable comparison-scoped technical condition."""

    __tablename__ = "run_comparison_technical_condition"
    __table_args__ = (
        ForeignKeyConstraint(
            ["comparison_id"],
            ["run_comparison.comparison_id"],
            name="fk_run_comparison_technical_condition_comparison",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "comparison_id",
            "code",
            "condition_key",
            name="uq_run_comparison_technical_condition_key",
        ),
        CheckConstraint("length(code) > 0", name="code_non_empty"),
        CheckConstraint("length(condition_key) > 0", name="condition_key_non_empty"),
        CheckConstraint("length(message) > 0", name="message_non_empty"),
        CheckConstraint("jsonb_typeof(details) = 'object'", name="details_object"),
    )

    technical_condition_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    comparison_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    code: Mapped[str] = mapped_column(Text, nullable=False)
    condition_key: Mapped[str] = mapped_column(Text, nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


__all__ = [
    "ANCHOR_REFERENCE_CATEGORIES",
    "ANCHOR_SIDES",
    "COMPARABILITY_STATES",
    "COMPARISON_ITEM_KINDS",
    "COMPLETION_STATES",
    "CONDITION_CATEGORIES",
    "CONDITION_COMPARISON_STATUSES",
    "EVIDENCE_AVAILABILITIES",
    "IDENTITY_STATES",
    "INCONSISTENCY_STATUSES",
    "INITIATION_ORIGINS",
    "OUTCOME_CLASSIFICATIONS",
    "PAIRING_RESULTS",
    "REFUSAL_CONDITIONS",
    "UNCOMPARED_GROUP_KINDS",
    "MatchingRunBoundaryEvaluation",
    "MatchingRunIdentityBoundaryDeclaration",
    "MatchingRunIdentityDefinition",
    "RunComparison",
    "RunComparisonCondition",
    "RunComparisonItem",
    "RunComparisonTechnicalCondition",
    "RunComparisonUncomparedGroup",
]
