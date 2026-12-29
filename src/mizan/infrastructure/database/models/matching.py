"""SQLAlchemy models for the approved matching persistence layer.

These tables record declared structural facts only: matching runs, comparison
units and their members, boundary outcomes, match groups, candidate sets, and
evidence packets with their shared reference targets. They hold no matching
rule, eligibility rule, tolerance, priority, rank, score, or selection column,
and they never write to source or canonical records.

The approved physical design uses one conceptual `reconciliation_run`. This
repository already separates ingestion (`processing_run`) from canonicalization
(`canonicalization_run`), and canonical records are bound to their
canonicalization run. A matching execution therefore has its own `matching_run`
identity that points at exactly one canonicalization run and at the ingestion
run and snapshot behind it. Canonical membership is never bound to an ingestion
run.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalRecord,
)

MATCHING_RUN_STATUSES = (
    "RUNNING",
    "COMPLETED",
    "PARTIALLY_COMPLETED",
    "FAILED",
)

# Declared boundaries. The stored wording is the structural boundary key, not a
# new project identifier.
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

PROVENANCE_SOURCES = ("caller_declared", "engine_evaluated")

EVIDENCE_MARKER_KINDS = (
    "available",
    "missing",
    "unavailable",
    "contradictory",
    "unresolved",
)

EVIDENCE_TARGET_KINDS = (
    "source_file",
    "raw_source_record",
    "validation_result",
    "canonical_record",
    "comparison_unit",
    "reconciliation_run",
)


def _in_list(column: str, values: tuple[str, ...]) -> str:
    """Return a check expression that limits one text column to a value list."""
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def _text_or_absent(column: str) -> str:
    """Return a check expression that rejects an empty text when it is present."""
    return f"{column} IS NULL OR length({column}) > 0"


# Unique indexes on the previously approved canonicalization relations. They add
# no column, constraint, or data to those tables; they exist only so the matching
# layer can hold same-run composite foreign keys to a canonicalization run and to
# its canonical records. PostgreSQL accepts a non-partial unique index as a
# foreign-key target.
Index(
    "uq_canonicalization_run_id_ingestion_run",
    CanonicalizationRun.canonicalization_run_id,
    CanonicalizationRun.ingestion_run_id,
    unique=True,
)
Index(
    "uq_canonical_record_run_record",
    CanonicalRecord.canonicalization_run_id,
    CanonicalRecord.canonical_record_id,
    unique=True,
)


class MatchingRun(Base):
    """One matching execution bound to one canonical context and one rule version."""

    __tablename__ = "matching_run"
    __table_args__ = (
        ForeignKeyConstraint(
            ["snapshot_id"],
            ["input_snapshot.snapshot_id"],
            name="fk_matching_run_snapshot_id_input_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["canonicalization_run_id", "ingestion_run_id"],
            [
                "canonicalization_run.canonicalization_run_id",
                "canonicalization_run.ingestion_run_id",
            ],
            name="fk_matching_run_canonicalization_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["ingestion_run_id", "snapshot_id"],
            ["processing_run.run_id", "processing_run.snapshot_id"],
            name="fk_matching_run_ingestion_run_snapshot",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["rule_version_id"],
            ["rule_configuration_version.rule_version_id"],
            name="fk_matching_run_rule_version",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "canonicalization_run_id",
            name="uq_matching_run_run_canonicalization",
        ),
        CheckConstraint(_in_list("run_status", MATCHING_RUN_STATUSES), name="run_status_allowed"),
        CheckConstraint(
            "(run_status = 'RUNNING' AND finalized_at IS NULL) OR "
            "(run_status IN ('COMPLETED', 'PARTIALLY_COMPLETED', 'FAILED') "
            "AND finalized_at IS NOT NULL)",
            name="run_status_finalized_pairing",
        ),
        CheckConstraint(
            "jsonb_typeof(declared_boundaries) = 'array' "
            "AND jsonb_array_length(declared_boundaries) > 0 "
            "AND declared_boundaries <@ "
            '\'["orders_to_payments", "payments_to_gateway_settlements", '
            '"gateway_settlements_to_bank_transactions"]\'::jsonb',
            name="declared_boundaries_allowed",
        ),
        Index("ix_matching_run_snapshot_id", "snapshot_id"),
        Index("ix_matching_run_canonicalization_run_id", "canonicalization_run_id"),
        Index("ix_matching_run_rule_version_id", "rule_version_id"),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    snapshot_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    ingestion_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    rule_version_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    declared_boundaries: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    run_status: Mapped[str] = mapped_column(Text, nullable=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    limitation_context: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)


class ComparisonUnit(Base):
    """One item evaluated at one declared boundary within one matching run."""

    __tablename__ = "comparison_unit"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_comparison_unit_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "comparison_unit_id",
            name="uq_comparison_unit_run_unit",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint(_in_list("composition", COMPOSITION_VALUES), name="composition_allowed"),
        CheckConstraint(
            _in_list("eligibility_state", ELIGIBILITY_STATES),
            name="eligibility_state_allowed",
        ),
        CheckConstraint(_text_or_absent("eligibility_basis"), name="eligibility_basis_non_empty"),
        Index("ix_comparison_unit_run_boundary", "matching_run_id", "boundary"),
    )

    comparison_unit_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    composition: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_state: Mapped[str] = mapped_column(Text, nullable=False)
    eligibility_basis: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ComparisonUnitMember(Base):
    """One canonical-record member of a comparison unit, within the same run."""

    __tablename__ = "comparison_unit_member"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "comparison_unit_id"],
            ["comparison_unit.matching_run_id", "comparison_unit.comparison_unit_id"],
            name="fk_comparison_unit_member_unit",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "canonicalization_run_id"],
            ["matching_run.matching_run_id", "matching_run.canonicalization_run_id"],
            name="fk_comparison_unit_member_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["canonicalization_run_id", "canonical_record_id"],
            ["canonical_record.canonicalization_run_id", "canonical_record.canonical_record_id"],
            name="fk_comparison_unit_member_canonical_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        Index("ix_comparison_unit_member_canonical_record_id", "canonical_record_id"),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    comparison_unit_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)


class BoundaryOutcome(Base):
    """One boundary disposition for one evaluated comparison unit."""

    __tablename__ = "boundary_outcome"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "comparison_unit_id"],
            ["comparison_unit.matching_run_id", "comparison_unit.comparison_unit_id"],
            name="fk_boundary_outcome_comparison_unit",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            name="uq_boundary_outcome_run_outcome",
        ),
        UniqueConstraint(
            "matching_run_id",
            "comparison_unit_id",
            name="uq_boundary_outcome_run_unit",
        ),
        CheckConstraint(_in_list("boundary", BOUNDARY_VALUES), name="boundary_allowed"),
        CheckConstraint(_in_list("disposition", DISPOSITION_VALUES), name="disposition_allowed"),
        CheckConstraint(
            _in_list("disposition_provenance", PROVENANCE_SOURCES),
            name="disposition_provenance_allowed",
        ),
        CheckConstraint(
            "reason_code IS NOT NULL OR unresolved_marker IS NOT NULL",
            name="reason_or_unresolved_marker",
        ),
        CheckConstraint(_text_or_absent("reason_code"), name="reason_code_non_empty"),
        CheckConstraint(_text_or_absent("unresolved_marker"), name="unresolved_marker_non_empty"),
        Index("ix_boundary_outcome_run_disposition", "matching_run_id", "disposition"),
    )

    boundary_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    comparison_unit_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary: Mapped[str] = mapped_column(Text, nullable=False)
    disposition: Mapped[str] = mapped_column(Text, nullable=False)
    disposition_provenance: Mapped[str] = mapped_column(Text, nullable=False)
    reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    unresolved_marker: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class MatchGroup(Base):
    """Confirmed composition, recorded only for a `Confirmed Match` outcome."""

    __tablename__ = "match_group"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_match_group_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint("matching_run_id", "match_group_id", name="uq_match_group_run_group"),
        UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            name="uq_match_group_run_outcome",
        ),
    )

    match_group_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)


class MatchGroupMember(Base):
    """One canonical-record member of a confirmed match group, within the same run."""

    __tablename__ = "match_group_member"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "match_group_id"],
            ["match_group.matching_run_id", "match_group.match_group_id"],
            name="fk_match_group_member_group",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "canonicalization_run_id"],
            ["matching_run.matching_run_id", "matching_run.canonicalization_run_id"],
            name="fk_match_group_member_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["canonicalization_run_id", "canonical_record_id"],
            ["canonical_record.canonicalization_run_id", "canonical_record.canonical_record_id"],
            name="fk_match_group_member_canonical_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        Index("ix_match_group_member_canonical_record_id", "canonical_record_id"),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    match_group_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)


class CandidateSet(Base):
    """Unranked candidate composition, recorded only for an `Ambiguous Candidate` outcome."""

    __tablename__ = "candidate_set"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_candidate_set_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint("matching_run_id", "candidate_set_id", name="uq_candidate_set_run_set"),
        UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            name="uq_candidate_set_run_outcome",
        ),
    )

    candidate_set_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)


class CandidateSetMember(Base):
    """One canonical-record candidate in a candidate set, within the same run."""

    __tablename__ = "candidate_set_member"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "candidate_set_id"],
            ["candidate_set.matching_run_id", "candidate_set.candidate_set_id"],
            name="fk_candidate_set_member_set",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "canonicalization_run_id"],
            ["matching_run.matching_run_id", "matching_run.canonicalization_run_id"],
            name="fk_candidate_set_member_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["canonicalization_run_id", "canonical_record_id"],
            ["canonical_record.canonicalization_run_id", "canonical_record.canonical_record_id"],
            name="fk_candidate_set_member_canonical_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        Index("ix_candidate_set_member_canonical_record_id", "canonical_record_id"),
    )

    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    canonicalization_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    candidate_set_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    canonical_record_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)


class EvidencePacket(Base):
    """Evidence artifact assembled for exactly one boundary outcome."""

    __tablename__ = "evidence_packet"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_evidence_packet_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id", "evidence_packet_id", name="uq_evidence_packet_run_packet"
        ),
        UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            name="uq_evidence_packet_run_outcome",
        ),
    )

    evidence_packet_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    assembled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ReferenceTarget(Base):
    """Shared target row that resolves to exactly one existing record.

    Every target column is a real foreign key, and the checks require exactly one
    non-null target that agrees with `target_kind`. There is no unconstrained
    target type and identifier pair.
    """

    __tablename__ = "reference_target"
    __table_args__ = (
        ForeignKeyConstraint(
            ["source_file_id"],
            ["source_file.file_id"],
            name="fk_reference_target_source_file",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["raw_source_record_id"],
            ["raw_source_record.record_id"],
            name="fk_reference_target_raw_source_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["validation_result_id"],
            ["validation_result.result_id"],
            name="fk_reference_target_validation_result",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["canonical_record_id"],
            ["canonical_record.canonical_record_id"],
            name="fk_reference_target_canonical_record",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["comparison_unit_id"],
            ["comparison_unit.comparison_unit_id"],
            name="fk_reference_target_comparison_unit",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_reference_target_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(_in_list("target_kind", EVIDENCE_TARGET_KINDS), name="target_kind_allowed"),
        CheckConstraint(
            "num_nonnulls(source_file_id, raw_source_record_id, validation_result_id, "
            "canonical_record_id, comparison_unit_id, matching_run_id) = 1",
            name="exactly_one_target",
        ),
        CheckConstraint(
            "(target_kind = 'source_file' AND source_file_id IS NOT NULL) OR "
            "(target_kind = 'raw_source_record' AND raw_source_record_id IS NOT NULL) OR "
            "(target_kind = 'validation_result' AND validation_result_id IS NOT NULL) OR "
            "(target_kind = 'canonical_record' AND canonical_record_id IS NOT NULL) OR "
            "(target_kind = 'comparison_unit' AND comparison_unit_id IS NOT NULL) OR "
            "(target_kind = 'reconciliation_run' AND matching_run_id IS NOT NULL)",
            name="target_kind_matches_column",
        ),
        Index("ix_reference_target_target_kind", "target_kind"),
    )

    target_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    target_kind: Mapped[str] = mapped_column(Text, nullable=False)
    source_file_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    raw_source_record_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    validation_result_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )
    canonical_record_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    comparison_unit_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)
    matching_run_id: Mapped[uuid.UUID | None] = mapped_column(Uuid(as_uuid=True), nullable=True)


class EvidenceReference(Base):
    """Link from an evidence packet to one existing target through a reference target."""

    __tablename__ = "evidence_reference"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_evidence_reference_packet",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["target_id"],
            ["reference_target.target_id"],
            name="fk_evidence_reference_target",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "evidence_packet_id",
            "evidence_reference_id",
            name="uq_evidence_reference_packet_reference",
        ),
        CheckConstraint(_text_or_absent("cited_location"), name="cited_location_non_empty"),
        CheckConstraint(
            _text_or_absent("cited_value_context"), name="cited_value_context_non_empty"
        ),
        Index("ix_evidence_reference_target_id", "target_id"),
    )

    evidence_reference_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    evidence_packet_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    target_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    cited_location: Mapped[str | None] = mapped_column(Text, nullable=True)
    cited_value_context: Mapped[str | None] = mapped_column(Text, nullable=True)


class EvidenceMarker(Base):
    """Explicit missing, unavailable, contradictory, or unresolved evidence note."""

    __tablename__ = "evidence_marker"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_evidence_marker_packet",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id", "related_reference_id"],
            [
                "evidence_reference.matching_run_id",
                "evidence_reference.evidence_packet_id",
                "evidence_reference.evidence_reference_id",
            ],
            name="fk_evidence_marker_related_reference",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(_in_list("marker_kind", EVIDENCE_MARKER_KINDS), name="marker_kind_allowed"),
        CheckConstraint(_text_or_absent("marker_context"), name="marker_context_non_empty"),
        Index("ix_evidence_marker_packet_id", "matching_run_id", "evidence_packet_id"),
    )

    evidence_marker_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    evidence_packet_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    marker_kind: Mapped[str] = mapped_column(Text, nullable=False)
    marker_context: Mapped[str | None] = mapped_column(Text, nullable=True)
    related_reference_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), nullable=True
    )


__all__ = [
    "BOUNDARY_VALUES",
    "COMPOSITION_VALUES",
    "DISPOSITION_VALUES",
    "ELIGIBILITY_STATES",
    "EVIDENCE_MARKER_KINDS",
    "EVIDENCE_TARGET_KINDS",
    "MATCHING_RUN_STATUSES",
    "PROVENANCE_SOURCES",
    "BoundaryOutcome",
    "CandidateSet",
    "CandidateSetMember",
    "ComparisonUnit",
    "ComparisonUnitMember",
    "EvidenceMarker",
    "EvidencePacket",
    "EvidenceReference",
    "MatchGroup",
    "MatchGroupMember",
    "MatchingRun",
    "ReferenceTarget",
]
