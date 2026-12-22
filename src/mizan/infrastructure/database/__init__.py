"""Database foundation: settings, engine, session factory, base, and health check.

No business table or repository is defined yet.
"""

from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.engine import (
    build_session_factory,
    create_engine_from_settings,
    get_engine,
    get_session_factory,
    session_scope,
)
from mizan.infrastructure.database.health import DatabaseHealth, check_database_health
from mizan.infrastructure.database.settings import DatabaseConfigurationError, DatabaseSettings

__all__ = [
    "Base",
    "DatabaseConfigurationError",
    "DatabaseHealth",
    "DatabaseSettings",
    "build_session_factory",
    "check_database_health",
    "create_engine_from_settings",
    "get_engine",
    "get_session_factory",
    "session_scope",
]
