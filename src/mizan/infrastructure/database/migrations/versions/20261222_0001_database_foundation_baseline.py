"""database foundation baseline

This revision is deliberately empty. It creates the Alembic version record only.
No MIZAN business table exists, because the physical table design is still a
proposal (`docs/06-technical-design/physical-database-design.md`, `ADR-006` Proposed).

Revision ID: 20261222_0001
Revises:
Create Date: 2026-12-22
"""

from __future__ import annotations

from collections.abc import Sequence

revision: str = "20261222_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the baseline. No DDL is required."""
    pass


def downgrade() -> None:
    """Remove the baseline. No DDL is required."""
    pass
