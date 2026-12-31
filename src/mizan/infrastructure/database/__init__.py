"""Database foundation, approved ingestion persistence models, and repositories."""

from mizan.infrastructure.database import models
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.engine import (
    build_session_factory,
    create_engine_from_settings,
    dispose_engine,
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
    "dispose_engine",
    "get_engine",
    "get_session_factory",
    "models",
    "session_scope",
]
