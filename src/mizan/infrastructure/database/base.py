"""Declarative base for MIZAN database models.

The approved ingestion persistence models share this metadata and naming
convention so Alembic revisions remain stable and readable.
"""

from __future__ import annotations

from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Naming convention for constraints and indexes. It keeps future Alembic
# revisions stable and readable. It adds no table and no business rule.
NAMING_CONVENTION = {
    "ix": "ix_%(table_name)s_%(column_0_N_name)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_N_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Declarative base shared by every MIZAN ORM model and by Alembic."""

    metadata = MetaData(naming_convention=NAMING_CONVENTION)
