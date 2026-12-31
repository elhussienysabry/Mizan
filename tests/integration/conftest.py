"""Fixtures for database integration tests.

The tests use PostgreSQL. They never use SQLite. They run against a separate
database named `<POSTGRES_DB>_test`, so developer data is not touched.
The test database is created when it is missing and kept afterwards.
"""

from __future__ import annotations

import os
from collections.abc import Callable, Iterable

import psycopg
import pytest
from sqlalchemy import text
from sqlalchemy.engine import Connection, make_url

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


@pytest.fixture
def truncate_test_tables() -> Callable[..., None]:
    """Return a helper that resets test tables without disabling exception guards
    during the test itself.

    Exception tables protect their rows from TRUNCATE. Integration fixtures need
    to reset the database between tests, so the helper temporarily disables user
    triggers on those two tables inside the reset transaction and always
    re-enables them before commit.
    """

    guarded_tables = (
        "financial_exception",
        "financial_exception_history_event",
        "matching_run_identity_definition",
        "matching_run_identity_boundary_declaration",
        "matching_run_boundary_evaluation",
        "run_comparison",
        "run_comparison_item",
        "run_comparison_uncompared_group",
        "run_comparison_condition",
        "run_comparison_technical_condition",
        "run_stage_outcome",
        "technical_processing_condition",
    )

    def _truncate(
        connection: Connection,
        table_names: Iterable[str] | str,
        *,
        restart_identity: bool = True,
    ) -> None:
        table_list = table_names if isinstance(table_names, str) else ", ".join(table_names)
        existing_guarded = [
            table
            for table in guarded_tables
            if connection.scalar(text(f"SELECT to_regclass('public.{table}') IS NOT NULL"))
        ]
        for table in existing_guarded:
            connection.execute(text(f"ALTER TABLE {table} DISABLE TRIGGER USER"))
        try:
            options = "RESTART IDENTITY CASCADE" if restart_identity else "CASCADE"
            connection.execute(text(f"TRUNCATE TABLE {table_list} {options}"))
        finally:
            for table in existing_guarded:
                connection.execute(text(f"ALTER TABLE {table} ENABLE TRIGGER USER"))

    return _truncate
