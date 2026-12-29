"""matching provenance

Adds the mandatory `disposition_provenance` column to `boundary_outcome` with
no server default and a CHECK restricted to `caller_declared` and
`engine_evaluated`.

Historical provenance is never inferred. If any `boundary_outcome` row already
exists, the upgrade stops before adding the column and reports the affected row
set through `found_set` and `found_set_ids`. On an empty table the column is
added `NOT NULL` with no backfill because none is needed.

Revision ID: 20261229_0005
Revises: 20261228_0004
Create Date: 2026-12-29
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261229_0005"
down_revision: str | None = "20261228_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PROVENANCE_SOURCES = ("caller_declared", "engine_evaluated")


def _in_list(column: str, values: tuple[str, ...]) -> str:
    joined = ", ".join(f"'{value}'" for value in values)
    return f"{column} IN ({joined})"


def _require_no_historical_outcomes() -> None:
    """Stop before schema change when pre-existing outcomes cannot be labeled."""
    connection = op.get_bind()
    outcome_ids = list(
        connection.execute(
            sa.text(
                "SELECT boundary_outcome_id::text FROM boundary_outcome "
                "ORDER BY boundary_outcome_id"
            )
        ).scalars()
    )
    if outcome_ids:
        raise RuntimeError(
            "cannot add boundary_outcome.disposition_provenance: historical "
            "boundary_outcome rows exist and their provenance cannot be inferred; "
            f"found_set=boundary_outcome, found_set_ids={outcome_ids}"
        )


def upgrade() -> None:
    _require_no_historical_outcomes()
    op.add_column(
        "boundary_outcome",
        sa.Column("disposition_provenance", sa.Text(), nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_boundary_outcome_disposition_provenance_allowed"),
        "boundary_outcome",
        _in_list("disposition_provenance", PROVENANCE_SOURCES),
    )


def downgrade() -> None:
    op.drop_constraint(
        op.f("ck_boundary_outcome_disposition_provenance_allowed"),
        "boundary_outcome",
        type_="check",
    )
    op.drop_column("boundary_outcome", "disposition_provenance")
