"""Fixtures for database integration tests.

The tests use PostgreSQL. They never use SQLite. They run against a separate
database named `<POSTGRES_DB>_test`, so developer data is not touched.
The test database is created when it is missing and kept afterwards.
"""

from __future__ import annotations

import os

import psycopg
import pytest
from sqlalchemy.engine import make_url

from mizan.infrastructure.database.engine import create_engine_from_settings
from mizan.infrastructure.database.settings import DatabaseSettings

TEST_DATABASE_SUFFIX = "_test"


def _settings_from_url(value: str) -> DatabaseSettings:
    url = make_url(value)
    drivername = "postgresql+psycopg" if url.drivername == "postgresql" else url.drivername
    return DatabaseSettings(
        host=url.host or "localhost",
        port=url.port or 5432,
        database=url.database or "mizan_test",
        user=url.username or "",
        password=url.password or "",
        connect_timeout=5,
        drivername=drivername,
    )


@pytest.fixture(scope="session")
def test_settings() -> DatabaseSettings:
    """Return the settings of the isolated integration-test database."""
    override = os.environ.get("MIZAN_TEST_DATABASE_URL", "").strip()
    if override:
        return _settings_from_url(override)

    base = DatabaseSettings.from_env()
    return base.with_database(f"{base.database}{TEST_DATABASE_SUFFIX}")


@pytest.fixture(scope="session")
def prepared_database(test_settings: DatabaseSettings) -> DatabaseSettings:
    """Create the test database when it is missing, then return its settings."""
    with psycopg.connect(
        host=test_settings.host,
        port=test_settings.port,
        dbname="postgres",
        user=test_settings.user,
        password=test_settings.password,
        connect_timeout=test_settings.connect_timeout,
        autocommit=True,
    ) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (test_settings.database,)
        ).fetchone()
        if not exists:
            connection.execute(f'CREATE DATABASE "{test_settings.database}"')

    return test_settings


@pytest.fixture(scope="session")
def engine(prepared_database: DatabaseSettings):
    """Return one engine for the test session and dispose it at the end."""
    created_engine = create_engine_from_settings(prepared_database)
    try:
        yield created_engine
    finally:
        created_engine.dispose()
