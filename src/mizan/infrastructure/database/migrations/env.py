"""Alembic environment for MIZAN.

The URL comes from the centralized database settings. A URL passed through the
Alembic `Config` attributes takes priority, which lets tests use a separate
database without changing the environment.
"""

from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from mizan.infrastructure.database import models as _models  # noqa: F401
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.settings import (
    DEFAULT_CONNECT_TIMEOUT_SECONDS,
    DatabaseConfigurationError,
    DatabaseSettings,
)

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name, disable_existing_loggers=False)

# Alembic compares this metadata with the database for autogenerate.
target_metadata = Base.metadata


def _database_url() -> str:
    """Return the URL to use, from an override, the ini file, or settings."""
    override = config.attributes.get("database_url")
    if override:
        return str(override)

    ini_url = config.get_main_option("sqlalchemy.url")
    if ini_url:
        return ini_url

    return DatabaseSettings.from_env().sqlalchemy_url()


def _connect_timeout() -> int:
    """Return the configured connect timeout, or the default when settings fail."""
    try:
        return DatabaseSettings.from_env().connect_timeout
    except DatabaseConfigurationError:
        return DEFAULT_CONNECT_TIMEOUT_SECONDS


def run_migrations_offline() -> None:
    """Run migrations without a live database connection."""
    context.configure(
        url=_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against a live database connection."""
    connectable = create_engine(
        _database_url(),
        poolclass=pool.NullPool,
        connect_args={"connect_timeout": _connect_timeout()},
    )

    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                compare_type=True,
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
