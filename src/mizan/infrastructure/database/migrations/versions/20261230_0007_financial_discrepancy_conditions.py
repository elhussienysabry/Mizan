"""financial discrepancy conditions

Adds two additive tables for observable financial conditions linked to existing
boundary outcomes and their exact-decimal amount roles:

* `financial_discrepancy_condition` links one condition to one run and one
  boundary outcome.
* `financial_condition_amount` stores exact EGP decimal amounts with explicit
  availability; missing or unavailable roles carry no fabricated value.

No existing table, row, source record, or matching disposition is modified.
Taxonomy classifications, root causes, severity, and automatic adjustments are
not introduced.

Revision ID: 20261230_0007
Revises: 20261229_0006
Create Date: 2026-12-30
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261230_0007"
down_revision: str | None = "20261229_0006"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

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


def upgrade() -> None:
    op.create_table(
        "financial_discrepancy_condition",
        sa.Column("condition_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("boundary_outcome_id", sa.Uuid(), nullable=False),
        sa.Column("category_code", sa.Text(), nullable=False),
        sa.Column("unresolved_marker", sa.Text(), nullable=True),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            _in_list("category_code", CONDITION_CATEGORIES),
            name=op.f("ck_financial_discrepancy_condition_category_code_allowed"),
        ),
        sa.CheckConstraint(
            _text_or_absent("unresolved_marker"),
            name=op.f("ck_financial_discrepancy_condition_unresolved_marker_non_empty"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id"],
            ["matching_run.matching_run_id"],
            name="fk_financial_discrepancy_condition_matching_run",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "boundary_outcome_id"],
            ["boundary_outcome.matching_run_id", "boundary_outcome.boundary_outcome_id"],
            name="fk_financial_discrepancy_condition_boundary_outcome",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("condition_id", name=op.f("pk_financial_discrepancy_condition")),
        sa.UniqueConstraint(
            "matching_run_id",
            "condition_id",
            name="uq_financial_discrepancy_condition_run_condition",
        ),
        sa.UniqueConstraint(
            "matching_run_id",
            "boundary_outcome_id",
            "category_code",
            name="uq_financial_discrepancy_condition_outcome_category",
        ),
    )
    op.create_index(
        "ix_financial_discrepancy_condition_run_outcome",
        "financial_discrepancy_condition",
        ["matching_run_id", "boundary_outcome_id"],
        unique=False,
    )

    op.create_table(
        "financial_condition_amount",
        sa.Column("amount_id", sa.Uuid(), nullable=False),
        sa.Column("matching_run_id", sa.Uuid(), nullable=False),
        sa.Column("condition_id", sa.Uuid(), nullable=False),
        sa.Column("amount_role", sa.Text(), nullable=False),
        sa.Column("component_kind", sa.Text(), nullable=True),
        sa.Column("amount_value", sa.Numeric(asdecimal=True), nullable=True),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("availability", sa.Text(), nullable=False),
        sa.CheckConstraint(
            _in_list("amount_role", AMOUNT_ROLES),
            name=op.f("ck_financial_condition_amount_amount_role_allowed"),
        ),
        sa.CheckConstraint(
            _text_or_absent("component_kind"),
            name=op.f("ck_financial_condition_amount_component_kind_non_empty"),
        ),
        sa.CheckConstraint(
            "currency = 'EGP'",
            name=op.f("ck_financial_condition_amount_currency_egp_only"),
        ),
        sa.CheckConstraint(
            _in_list("availability", AMOUNT_AVAILABILITIES),
            name=op.f("ck_financial_condition_amount_availability_allowed"),
        ),
        sa.CheckConstraint(
            "(availability = 'available' AND amount_value IS NOT NULL) OR "
            "(availability IN ('missing', 'unavailable') AND amount_value IS NULL)",
            name=op.f("ck_financial_condition_amount_availability_value_pairing"),
        ),
        sa.ForeignKeyConstraint(
            ["matching_run_id", "condition_id"],
            [
                "financial_discrepancy_condition.matching_run_id",
                "financial_discrepancy_condition.condition_id",
            ],
            name="fk_financial_condition_amount_condition",
            ondelete="RESTRICT",
            onupdate="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("amount_id", name=op.f("pk_financial_condition_amount")),
        sa.UniqueConstraint(
            "matching_run_id",
            "condition_id",
            "amount_role",
            name="uq_financial_condition_amount_condition_role",
        ),
    )
    op.create_index(
        "ix_financial_condition_amount_run_condition",
        "financial_condition_amount",
        ["matching_run_id", "condition_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "ix_financial_condition_amount_run_condition",
        table_name="financial_condition_amount",
    )
    op.drop_table("financial_condition_amount")
    op.drop_index(
        "ix_financial_discrepancy_condition_run_outcome",
        table_name="financial_discrepancy_condition",
    )
    op.drop_table("financial_discrepancy_condition")
