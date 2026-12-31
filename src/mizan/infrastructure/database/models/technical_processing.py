"""ORM models for technical processing outcomes and conditions.

Both relations reference an existing `reference_target` subject and a matching
run. They never reference or change a boundary outcome, financial discrepancy
condition, exception, source record, or canonical record. Records are
append-only through the repository and protected by PostgreSQL triggers.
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
from sqlalchemy.orm import Mapped, mapped_column

from mizan.infrastructure.database.base import Base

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


class RunStageOutcome(Base):
    """One recorded stage processing outcome for a subject, separate from dispositions."""

    __tablename__ = "run_stage_outcome"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_run_stage_outcome_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["subject_target_id"],
            ["reference_target.target_id"],
            name="fk_run_stage_outcome_subject_target",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "stage_name",
            "subject_target_id",
            name="uq_run_stage_outcome_run_stage_subject",
        ),
        CheckConstraint(_in_list("stage_name", STAGE_NAMES), name="stage_name_allowed"),
        CheckConstraint(
            _in_list("processing_outcome", PROCESSING_OUTCOMES),
            name="processing_outcome_allowed",
        ),
        CheckConstraint(_text_or_absent("reason_code"), name="reason_code_non_empty"),
        CheckConstraint(_text_or_absent("unresolved_marker"), name="unresolved_marker_non_empty"),
        CheckConstraint(
            "reason_code IS NULL OR unresolved_marker IS NULL",
            name="reason_or_unresolved_marker_exclusive",
        ),
        CheckConstraint(
            "(processing_outcome IN ('rejected', 'limited_not_executed') "
            "AND (reason_code IS NOT NULL OR unresolved_marker IS NOT NULL)) OR "
            "(processing_outcome IN ('processed', 'not_applicable'))",
            name="processing_outcome_reason_pairing",
        ),
        Index("ix_run_stage_outcome_run_stage", "matching_run_id", "stage_name"),
        Index("ix_run_stage_outcome_subject_target", "subject_target_id"),
    )

    stage_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    stage_name: Mapped[str] = mapped_column(Text, nullable=False)
    subject_target_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    processing_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    reason_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    unresolved_marker: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class TechnicalProcessingCondition(Base):
    """One technical condition linked to a real subject target and run."""

    __tablename__ = "technical_processing_condition"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_technical_processing_condition_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["subject_target_id"],
            ["reference_target.target_id"],
            name="fk_technical_processing_condition_subject_target",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        CheckConstraint(
            _in_list("scope_kind", TECHNICAL_SCOPE_KINDS),
            name="scope_kind_allowed",
        ),
        CheckConstraint(_text_or_absent("condition_code"), name="condition_code_non_empty"),
        CheckConstraint(_text_or_absent("unresolved_marker"), name="unresolved_marker_non_empty"),
        CheckConstraint(
            "(condition_code IS NOT NULL AND unresolved_marker IS NULL) OR "
            "(condition_code IS NULL AND unresolved_marker IS NOT NULL)",
            name="code_or_unresolved_marker_required",
        ),
        Index(
            "ix_technical_processing_condition_run_scope",
            "matching_run_id",
            "scope_kind",
        ),
        Index(
            "ix_technical_processing_condition_subject_target",
            "subject_target_id",
        ),
    )

    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    subject_target_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    scope_kind: Mapped[str] = mapped_column(Text, nullable=False)
    condition_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    unresolved_marker: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


__all__ = [
    "PROCESSING_OUTCOMES",
    "STAGE_NAMES",
    "TECHNICAL_SCOPE_KINDS",
    "RunStageOutcome",
    "TechnicalProcessingCondition",
]
