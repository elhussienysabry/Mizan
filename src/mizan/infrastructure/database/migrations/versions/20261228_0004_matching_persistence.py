"""matching persistence

Adds the matching persistence foundation after the canonical persistence
revision: one matching run identity, comparison units and their members, boundary
outcomes, match groups, candidate sets, evidence packets, evidence references,
evidence markers, and the shared reference-target registry.

The upgrade is additive only. It adds no column, constraint, or data to an
existing table. Two non-partial unique indexes are added to the approved
canonicalization relations so that same-run composite foreign keys can point at a
canonicalization run and its canonical records.

Revision ID: 20261228_0004
Revises: 20261227_0003
Create Date: 2026-12-28
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261228_0004"
down_revision: str | None = "20261227_0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

BOUNDARY_VALUES = (
    "orders_to_payments",
    "payments_to_gateway_settlements",
    "gateway_settlements_to_bank_transactions",
)
COMPOSITION_VALUES = ("1:1", "1:N", "N:1")
ELIGIBILITY_STATES = ("Eligible", "Ineligible", "Undetermined")
DISPOSITION_VALUES = (
    "Confirmed Match",
    "Ambiguous Candidate",
    "Unmatched / Exception",
)
EVIDENCE_MARKER_KINDS = ("available", "missing", "unavailable", "contradictory", "unresolved")
EVIDENCE_TARGET_KINDS = (
    "source_file",
    "raw_source_record",
    "validation_result",
    "canonical_record",
    "comparison_unit",
    "reconciliation_run",
)
MATCHING_RUN_STATUSES = ("RUNNING", "COMPLETED", "PARTIALLY_COMPLETED", "FAILED")


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def _text_or_absent(column: str) -> str:
    return f"{column} IS NULL OR length({column}) > 0"


def upgrade() -> None:
    # Unique indexes that make same-run composite foreign keys possible without
    # changing any existing canonicalization column, constraint, or row.
    op.create_index(
        "uq_canonicalization_run_id_ingestion_run",
        "canonicalization_run",
        ["canonicalization_run_id", "ingestion_run_id"],
        unique=True,
    )
    op.create_index(
        "uq_canonical_record_run_record",
        "canonical_record",
        ["canonicalization_run_id", "canonical_record_id"],
        unique=True,
    )

    op.create_table(
        "matching_run",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("snapshot_id", sa.Uuid(), nullable=False),
        sa.Column("ingestion_run_id", sa.Uuid(), nullable=False),
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("rule_version_id", sa.Uuid(), nullable=False),
        sa.Column("declared_boundaries", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("run_status", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("finalized_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "jsonb_typeof(declared_boundaries) = 'array' "
            "AND jsonb_array_length(declared_boundaries) > 0 "
            "AND declared_boundaries <@ "
            '\'["orders_to_payments", "payments_to_gateway_settlements", '
            '"gateway_settlements_to_bank_transactions"]\'::jsonb',
            name=op.f("ck_matching_run_declared_boundaries_allowed"),
        ),
        sa.CheckConstraint(
            _in_list("run_status", MATCHING_RUN_STATUSES),
            name=op.f("ck_matching_run_run_status_allowed"),
        ),
        sa.CheckConstraint(
            "(run_status = 'RUNNING' AND finalized_at IS NULL) OR "
            "(run_status IN ('COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED') "
            "AND finalized_at IS NOT NULL)",
            name=op.f("ck_matching_run_run_status_finalized_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["canonicalization_run_id", "ingestion_run_id"],
            [
                "canonicalization_run.canonicalization_run_id",
                "canonicalization_run.ingestion_run_id",
            ],
            name="fk_matching_run_canonicalization_run",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["ingestion_run_id", "snapshot_id"],
            ["processing_run.run_id", "processing_run.snapshot_id"],
            name="fk_matching_run_ingestion_run_snapshot",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name="fk_matching_run_rule_version",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name=op.f("fk_matching_run_snapshot_id_input_snapshot"),
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("matching_run_id", name=op.f("pk_matching_run")),
        sa.UniqueConstraint(
            "matching_run_id",
            "canonicalization_run_id",
            name="uq_matching_run_run_canonicalization",
        ),
    )
    op.create_index("ix_matching_run_snapshot_id", "matching_run", ["snapshot_id"], unique=False)
    op.create_index(
        "ix_matching_run_canonicalization_run_id",
        "matching_run",
        ["canonicalization_run_id"],
        unique=False,
    )
    op.create_index(
        "ix_matching_run_rule_version_id", "matching_run", ["rule_version_id"], unique=False
    )

    op.create_table(
        "comparison_unit",
        sa.Column("comparison_unit_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("composition", sa.Text(), nullable=False),
        sa.Column("eligibility_state", sa.Text(), nullable=False),
        sa.Column("eligibility_basis", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _in_list("boundary", BOUNDARY_VALUES),
            name=op.f("ck_comparison_unit_boundary_allowed"),
        ),
        sa.CheckConstraint(
            _in_list("composition", COMPOSITION_VALUES),
            name=op.f("ck_comparison_unit_composition_allowed"),
        ),
        sa.CheckConstraint(
            _in_list("eligibility_state", ELIGIBILITY_STATES),
            name=op.f("ck_comparison_unit_eligibility_state_allowed"),
        ),
        sa.CheckConstraint(
            _text_or_absent("eligibility_basis"),
            name=op.f("ck_comparison_unit_eligibility_basis_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_comparison_unit_matching_run",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("comparison_unit_id", name=op.f("pk_comparison_unit")),
        sa.UniqueConstraint(
            "matching_run_id",
            "comparison_unit_id",
            name="uq_comparison_unit_run_unit",
        ),
    )
    op.create_index(
        "ix_comparison_unit_run_boundary",
        "comparison_unit",
        ["matching_run_id", "boundary"],
        unique=False,
    )

    op.create_table(
        "comparison_unit_member",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("comparison_unit_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["canonicalization_run_id", "canonical_record_id"],
            [
                "canonical_record.canonicalization_run_id",
                "canonical_record.canonical_record_id",
            ],
            name="fk_comparison_unit_member_canonical_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "canonicalization_run_id"],
            ["matching_run.matching_run_id", "matching_run.canonicalization_run_id"],
            name="fk_comparison_unit_member_run",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "comparison_unit_id"],
            ["comparison_unit.matching_run_id", "comparison_unit.comparison_unit_id"],
            name="fk_comparison_unit_member_unit",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "comparison_unit_id",
            "canonical_record_id",
            name=op.f("pk_comparison_unit_member"),
        ),
    )
    op.create_index(
        "ix_comparison_unit_member_canonical_record_id",
        "comparison_unit_member",
        ["canonical_record_id"],
        unique=False,
    )

    op.create_table(
        "boundary_outcome",
        sa.Column("boundary_outcome_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("comparison_unit_id", sa.Uuid(), nullable=False),
        sa.Column("boundary", sa.Text(), nullable=False),
        sa.Column("disposition", sa.Text(), nullable=False),
        sa.Column("reason_code", sa.Text(), nullable=True),
        sa.Column("unresolved_marker", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _in_list("boundary", BOUNDARY_VALUES),
            name=op.f("ck_boundary_outcome_boundary_allowed"),
        ),
        sa.CheckConstraint(
            _in_list("disposition", DISPOSITION_VALUES),
            name=op.f("ck_boundary_outcome_disposition_allowed"),
        ),
        sa.CheckConstraint(
            "reason_code IS NOT NULL OR unresolved_marker IS NOT NULL",
            name=op.f("ck_boundary_outcome_reason_or_unresolved_marker"),
        ),
        sa.CheckConstraint(
            _text_or_absent("reason_code"),
            name=op.f("ck_boundary_outcome_reason_code_non_empty"),
        ),
        sa.CheckConstraint(
            _text_or_absent("unresolved_marker"),
            name=op.f("ck_boundary_outcome_unresolved_marker_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "comparison_unit_id"],
            ["comparison_unit.matching_run_id", "comparison_unit.comparison_unit_id"],
            name="fk_boundary_outcome_comparison_unit",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("boundary_outcome_id", name=op.f("pk_boundary_outcome")),
        sa.UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            name="uq_boundary_outcome_run_outcome",
        ),
        sa.UniqueConstraint(
            "matching_run_id",
            "comparison_unit_id",
            name="uq_boundary_outcome_run_unit",
        ),
    )
    op.create_index(
        "ix_boundary_outcome_run_disposition",
        "boundary_outcome",
        ["matching_run_id", "disposition"],
        unique=False,
    )

    op.create_table(
        "match_group",
        sa.Column("match_group_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary_outcome_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_match_group_boundary_outcome",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("match_group_id", name=op.f("pk_match_group")),
        sa.UniqueConstraint("matching_run_id", "match_group_id", name="uq_match_group_run_group"),
        sa.UniqueConstraint(
            "matching_run_id", "boundary_outcome_id", name="uq_match_group_run_outcome"
        ),
    )

    op.create_table(
        "match_group_member",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("match_group_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["canonicalization_run_id", "canonical_record_id"],
            [
                "canonical_record.canonicalization_run_id",
                "canonical_record.canonical_record_id",
            ],
            name="fk_match_group_member_canonical_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "canonicalization_run_id"],
            ["matching_run.matching_run_id", "matching_run.canonicalization_run_id"],
            name="fk_match_group_member_run",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "match_group_id"],
            ["match_group.matching_run_id", "match_group.match_group_id"],
            name="fk_match_group_member_group",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "match_group_id", "canonical_record_id", name=op.f("pk_match_group_member")
        ),
    )
    op.create_index(
        "ix_match_group_member_canonical_record_id",
        "match_group_member",
        ["canonical_record_id"],
        unique=False,
    )

    op.create_table(
        "candidate_set",
        sa.Column("candidate_set_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary_outcome_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_candidate_set_boundary_outcome",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("candidate_set_id", name=op.f("pk_candidate_set")),
        sa.UniqueConstraint("matching_run_id", "candidate_set_id", name="uq_candidate_set_run_set"),
        sa.UniqueConstraint(
            "matching_run_id", "boundary_outcome_id", name="uq_candidate_set_run_outcome"
        ),
    )

    op.create_table(
        "candidate_set_member",
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("canonicalization_run_id", sa.Uuid(), nullable=False),
        sa.Column("candidate_set_id", sa.Uuid(), nullable=False),
        sa.Column("canonical_record_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["canonicalization_run_id", "canonical_record_id"],
            [
                "canonical_record.canonicalization_run_id",
                "canonical_record.canonical_record_id",
            ],
            name="fk_candidate_set_member_canonical_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "canonicalization_run_id"],
            ["matching_run.matching_run_id", "matching_run.canonicalization_run_id"],
            name="fk_candidate_set_member_run",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "candidate_set_id"],
            ["candidate_set.matching_run_id", "candidate_set.candidate_set_id"],
            name="fk_candidate_set_member_set",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint(
            "candidate_set_id", "canonical_record_id", name=op.f("pk_candidate_set_member")
        ),
    )
    op.create_index(
        "ix_candidate_set_member_canonical_record_id",
        "candidate_set_member",
        ["canonical_record_id"],
        unique=False,
    )

    op.create_table(
        "evidence_packet",
        sa.Column("evidence_packet_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary_outcome_id", sa.Uuid(), nullable=False),
        sa.Column("assembled_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_evidence_packet_boundary_outcome",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("evidence_packet_id", name=op.f("pk_evidence_packet")),
        sa.UniqueConstraint(
            "matching_run_id", "evidence_packet_id", name="uq_evidence_packet_run_packet"
        ),
        sa.UniqueConstraint(
            "matching_run_id", "boundary_outcome_id", name="uq_evidence_packet_run_outcome"
        ),
    )

    op.create_table(
        "reference_target",
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("target_kind", sa.Text(), nullable=False),
        sa.Column("source_file_id", sa.Uuid(), nullable=True),
        sa.Column("raw_source_record_id", sa.Uuid(), nullable=True),
        sa.Column("validation_result_id", sa.Uuid(), nullable=True),
        sa.Column("canonical_record_id", sa.Uuid(), nullable=True),
        sa.Column("comparison_unit_id", sa.Uuid(), nullable=True),
        sa.Column("matching_run_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            _in_list("target_kind", EVIDENCE_TARGET_KINDS),
            name=op.f("ck_reference_target_target_kind_allowed"),
        ),
        sa.CheckConstraint(
            "num_nonnulls(source_file_id, raw_source_record_id, validation_result_id, "
            "canonical_record_id, comparison_unit_id, matching_run_id) = 1",
            name=op.f("ck_reference_target_exactly_one_target"),
        ),
        sa.CheckConstraint(
            "(target_kind = 'source_file' AND source_file_id IS NOT NULL) OR "
            "(target_kind = 'raw_source_record' AND raw_source_record_id IS NOT NULL) OR "
            "(target_kind = 'validation_result' AND validation_result_id IS NOT NULL) OR "
            "(target_kind = 'canonical_record' AND canonical_record_id IS NOT NULL) OR "
            "(target_kind = 'comparison_unit' AND comparison_unit_id IS NOT NULL) OR "
            "(target_kind = 'reconciliation_run' AND matching_run_id IS NOT NULL)",
            name=op.f("ck_reference_target_target_kind_matches_column"),
        ),
        sa.ForeignKeyConstraint(
            ["canonical_record_id"],
            ["canonical_record.canonical_record_id"],
            name="fk_reference_target_canonical_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["comparison_unit_id"],
            ["comparison_unit.comparison_unit_id"],
            name="fk_reference_target_comparison_unit",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_reference_target_matching_run",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["raw_source_record_id"],
            ["raw_source_record.record_id"],
            name="fk_reference_target_raw_source_record",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["source_file_id"],
            ["source_file.file_id"],
            name="fk_reference_target_source_file",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["validation_result_id"],
            ["validation_result.result_id"],
            name="fk_reference_target_validation_result",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("target_id", name=op.f("pk_reference_target")),
    )
    op.create_index(
        "ix_reference_target_target_kind", "reference_target", ["target_kind"], unique=False
    )

    op.create_table(
        "evidence_reference",
        sa.Column("evidence_reference_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_packet_id", sa.Uuid(), nullable=False),
        sa.Column("target_id", sa.Uuid(), nullable=False),
        sa.Column("cited_location", sa.Text(), nullable=True),
        sa.Column("cited_value_context", sa.Text(), nullable=True),
        sa.CheckConstraint(
            _text_or_absent("cited_location"),
            name=op.f("ck_evidence_reference_cited_location_non_empty"),
        ),
        sa.CheckConstraint(
            _text_or_absent("cited_value_context"),
            name=op.f("ck_evidence_reference_cited_value_context_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_evidence_reference_packet",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["target_id"],
            ["reference_target.target_id"],
            name="fk_evidence_reference_target",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("evidence_reference_id", name=op.f("pk_evidence_reference")),
        sa.UniqueConstraint(
            "matching_run_id",
            "evidence_packet_id",
            "evidence_reference_id",
            name="uq_evidence_reference_packet_reference",
        ),
    )
    op.create_index(
        "ix_evidence_reference_target_id", "evidence_reference", ["target_id"], unique=False
    )

    op.create_table(
        "evidence_marker",
        sa.Column("evidence_marker_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("evidence_packet_id", sa.Uuid(), nullable=False),
        sa.Column("marker_kind", sa.Text(), nullable=False),
        sa.Column("marker_context", sa.Text(), nullable=True),
        sa.Column("related_reference_id", sa.Uuid(), nullable=True),
        sa.CheckConstraint(
            _in_list("marker_kind", EVIDENCE_MARKER_KINDS),
            name=op.f("ck_evidence_marker_marker_kind_allowed"),
        ),
        sa.CheckConstraint(
            _text_or_absent("marker_context"),
            name=op.f("ck_evidence_marker_marker_context_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_evidence_marker_packet",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id", "related_reference_id"],
            [
                "evidence_reference.matching_run_id",
                "evidence_reference.evidence_packet_id",
                "evidence_reference.evidence_reference_id",
            ],
            name="fk_evidence_marker_related_reference",
            onupdate="RESTRICT",
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("evidence_marker_id", name=op.f("pk_evidence_marker")),
    )
    op.create_index(
        "ix_evidence_marker_packet_id",
        "evidence_marker",
        ["matching_run_id", "evidence_packet_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_evidence_marker_packet_id", table_name="evidence_marker")
    op.drop_table("evidence_marker")
    op.drop_index("ix_evidence_reference_target_id", table_name="evidence_reference")
    op.drop_table("evidence_reference")
    op.drop_index("ix_reference_target_target_kind", table_name="reference_target")
    op.drop_table("reference_target")
    op.drop_table("evidence_packet")
    op.drop_index("ix_candidate_set_member_canonical_record_id", table_name="candidate_set_member")
    op.drop_table("candidate_set_member")
    op.drop_table("candidate_set")
    op.drop_index("ix_match_group_member_canonical_record_id", table_name="match_group_member")
    op.drop_table("match_group_member")
    op.drop_table("match_group")
    op.drop_index("ix_boundary_outcome_run_disposition", table_name="boundary_outcome")
    op.drop_table("boundary_outcome")
    op.drop_index(
        "ix_comparison_unit_member_canonical_record_id", table_name="comparison_unit_member"
    )
    op.drop_table("comparison_unit_member")
    op.drop_index("ix_comparison_unit_run_boundary", table_name="comparison_unit")
    op.drop_table("comparison_unit")
    op.drop_index("ix_matching_run_rule_version_id", table_name="matching_run")
    op.drop_index("ix_matching_run_canonicalization_run_id", table_name="matching_run")
    op.drop_index("ix_matching_run_snapshot_id", table_name="matching_run")
    op.drop_table("matching_run")
    op.drop_index("uq_canonical_record_run_record", table_name="canonical_record")
    op.drop_index("uq_canonicalization_run_id_ingestion_run", table_name="canonicalization_run")
