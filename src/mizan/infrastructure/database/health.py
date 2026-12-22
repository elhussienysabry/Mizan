"""Reusable database health check.

The check runs `SELECT 1`. It reports a result and does not raise for a database
problem. It never returns the connection string, the user, or the password.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError

from mizan.infrastructure.database.engine import create_engine_from_settings
from mizan.infrastructure.database.settings import DatabaseConfigurationError, DatabaseSettings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DatabaseHealth:
    """Result of one database health check."""

    healthy: bool
    detail: str

    def __bool__(self) -> bool:
        return self.healthy


def check_database_health(
    engine: Engine | None = None,
    settings: DatabaseSettings | None = None,
) -> DatabaseHealth:
    """Return the health of the database.

    When no engine is given, one is built from the settings or from the
    environment. A failure gives an unhealthy result, not an exception.
    """
    owned_engine: Engine | None = None
    target = "database"
    try:
        if engine is None:
            if settings is None:
                settings = DatabaseSettings.from_env()
            target = settings.safe_target
            owned_engine = create_engine_from_settings(settings)
            engine = owned_engine

        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError, DatabaseConfigurationError) as exc:
        logger.warning("Database health check failed for %s (%s)", target, type(exc).__name__)
        return DatabaseHealth(healthy=False, detail=f"unhealthy: {target} is not reachable")
    finally:
        if owned_engine is not None:
            owned_engine.dispose()

    return DatabaseHealth(healthy=True, detail=f"healthy: {target} answered SELECT 1")
