"""matching run finalization

Adds the nullable `limitation_context` JSONB column to `matching_run`. The
column records the structural reasons behind a `PARTIALLY_COMPLETED` or `FAILED`
status. It carries no new table and no `run_stage_outcome` or
`technical_processing_condition` structure.

Historical finalization context is never inferred. If any `matching_run` row
already holds a `PARTIALLY_COMPLETED` or `FAILED` status, the upgrade stops
before adding the column and reports the affected row set through `found_set`
and `found_set_ids`. Such a run was finalized without a stored limitation
context, and the approved design forbids fabricating one.

Revision ID: 20261229_0006
Revises: 20261229_0005
Create Date: 2026-12-29
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261229_0006"
down_revision: str | None = "20261229_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LIMITATION_REQUIRED_STATUSES = ("PARTIALLY_COMPLETED", "FAILED")


def _require_no_historical_limited_runs() -> None:
    """Stop before schema change when finalized limited runs cannot be labeled."""
    connection = op.get_bind()
    run_ids = list(
        connection.execute(
            sa.text(
                "SELECT matching_run_id::text FROM matching_run "
                "WHERE run_status IN ('PARTIALLY_COMPLETED', 'FAILED') "
                "ORDER BY matching_run_id"
            )
        ).scalars()
    )
    if run_ids:
        raise RuntimeError(
            "cannot add matching_run.limitation_context: historical matching runs "
            "hold a PARTIALLY_COMPLETED or FAILED status without an established "
            "limitation context; found_set=matching_run, "
            f"found_set_ids={run_ids}"
        )


def upgrade() -> None:
    _require_no_historical_limited_runs()
    op.add_column(
        "matching_run",
        sa.Column(
            "limitation_context",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("matching_run", "limitation_context")
