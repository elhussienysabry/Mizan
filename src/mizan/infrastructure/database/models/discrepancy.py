"""ORM models for observable financial conditions derived from matching results.

These tables store derived financial observations linked to one persisted
boundary outcome and one matching run. They never store a replacement boundary
disposition, source-data correction, automatic adjustment, rank, score, severity,
or root cause. Exact decimal amounts use PostgreSQL NUMERIC without rounding.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    Numeric,
    Text,
    UniqueConstraint,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column

from mizan.infrastructure.database.base import Base

CONDITION_CATEGORIES = (
    "amount_difference_observed",
    "missing_counterpart_observed",
    "ambiguous_relationship_unresolved",
)

AMOUNT_ROLES = (
    "first_stage_amount",
    "second_stage_amount",
    "amount_difference",
    "present_record_amount",
    "missing_counterpart_amount",
)

AMOUNT_AVAILABILITIES = ("available", "missing", "unavailable")


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def _text_or_absent(column: str) -> str:
    return f"{column} IS NULL OR length({column}) > 0"


class FinancialDiscrepancyCondition(Base):
    """One observable financial condition associated with one boundary outcome."""

    __tablename__ = "financial_discrepancy_condition"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_financial_discrepancy_condition_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_financial_discrepancy_condition_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "condition_id",
            name="uq_financial_discrepancy_condition_run_condition",
        ),
        UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            "category_code",
            name="uq_financial_discrepancy_condition_outcome_category",
        ),
        CheckConstraint(
            _in_list("category_code", CONDITION_CATEGORIES),
            name="category_code_allowed",
        ),
        CheckConstraint(_text_or_absent("unresolved_marker"), name="unresolved_marker_non_empty"),
        Index(
            "ix_financial_discrepancy_condition_run_outcome",
            "matching_run_id",
            "boundary_outcome_id",
        ),
    )

    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    boundary_outcome_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    category_code: Mapped[str] = mapped_column(Text, nullable=False)
    unresolved_marker: Mapped[str | None] = mapped_column(Text, nullable=True)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class FinancialConditionAmount(Base):
    """One typed exact-decimal amount role attached to a financial condition."""

    __tablename__ = "financial_condition_amount"
    __table_args__ = (
        ForeignKeyConstraint(
            ["matching_run_id", "condition_id"],
            [
                "financial_discrepancy_condition.matching_run_id",
                "financial_discrepancy_condition.condition_id",
            ],
            name="fk_financial_condition_amount_condition",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        UniqueConstraint(
            "matching_run_id",
            "condition_id",
            "amount_role",
            name="uq_financial_condition_amount_condition_role",
        ),
        CheckConstraint(_in_list("amount_role", AMOUNT_ROLES), name="amount_role_allowed"),
        CheckConstraint(_text_or_absent("component_kind"), name="component_kind_non_empty"),
        CheckConstraint("currency = 'EGP'", name="currency_egp_only"),
        CheckConstraint(
            _in_list("availability", AMOUNT_AVAILABILITIES),
            name="availability_allowed",
        ),
        CheckConstraint(
            "(availability = 'available' AND amount_value IS NOT NULL) OR "
            "(availability IN ('missing', 'unavailable') AND amount_value IS NULL)",
            name="availability_value_pairing",
        ),
        Index(
            "ix_financial_condition_amount_run_condition",
            "matching_run_id",
            "condition_id",
        ),
    )

    amount_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    matching_run_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    condition_id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    amount_role: Mapped[str] = mapped_column(Text, nullable=False)
    component_kind: Mapped[str | None] = mapped_column(Text, nullable=True)
    amount_value: Mapped[Decimal | None] = mapped_column(Numeric(asdecimal=True), nullable=True)
    currency: Mapped[str] = mapped_column(Text, nullable=False)
    availability: Mapped[str] = mapped_column(Text, nullable=False)


__all__ = [
    "AMOUNT_AVAILABILITIES",
    "AMOUNT_ROLES",
    "CONDITION_CATEGORIES",
    "FinancialConditionAmount",
    "FinancialDiscrepancyCondition",
]
