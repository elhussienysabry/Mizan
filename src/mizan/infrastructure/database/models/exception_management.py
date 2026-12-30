"""ORM models for exceptions raised from eligible financial conditions.

An exception row links one originating condition, matching run, boundary
outcome, and evidence packet. It stores no investigation state, taxonomy
classification, severity, priority, root cause, responsibility, SLA, closure
authority, or financial adjustment. Its append-only history records only the
factual system creation event and links to the same run.

Database constraints keep every link in the same matching run and enforce one
exception per originating condition. PostgreSQL triggers enforce origin
eligibility, condition/outcome/evidence alignment, immutable exception rows,
append-only creation history, truncate protection, and the presence of one
creation event for every exception. The repository mirrors these rules inside
one transaction for clear application-level errors.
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

EXCEPTION_HISTORY_EVENT_KINDS = ("created",)


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


class FinancialException(Base):
    """One exception raised from one eligible financial discrepancy condition."""

    __tablename__ = "financial_exception"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_financial_exception_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "condition_id"],
            [
                "financial_discrepancy_condition.matching_run_id",
                "financial_discrepancy_condition.condition_id",
            ],
            name="fk_financial_exception_condition",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_financial_exception_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "evidence_packet_id"],
            ["evidence_packet.matching_run_id", "evidence_packet.evidence_packet_id"],
            name="fk_financial_exception_evidence_packet",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "condition_id",
            name="uq_financial_exception_condition",
        ),
        UniqueConstraint(
            "matching_run_id",
            "exception_id",
            name="uq_financial_exception_run_exception",
        ),
        Index(
            "ix_financial_exception_run_outcome",
            "matching_run_id",
            "boundary_outcome_id",
        ),
        Index(
            "ix_financial_exception_run_created",
            "matching_run_id",
            "created_at",
        ),
    )

    exception_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    evidence_packet_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class FinancialExceptionHistoryEvent(Base):
    """One immutable creation audit event for a raised exception."""

    __tablename__ = "financial_exception_history_event"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "exception_id"],
            ["financial_exception.matching_run_id", "financial_exception.exception_id"],
            name="fk_financial_exception_history_event_exception",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "exception_id",
            "event_kind",
            name="uq_financial_exception_history_event_exception_kind",
        ),
        CheckConstraint(
            _in_list("event_kind", EXCEPTION_HISTORY_EVENT_KINDS),
            name="event_kind_allowed",
        ),
    )

    history_event_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    exception_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    event_kind: Mapped[str] = mapped_column(Text, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


__all__ = [
    "EXCEPTION_HISTORY_EVENT_KINDS",
    "FinancialException",
    "FinancialExceptionHistoryEvent",
]
