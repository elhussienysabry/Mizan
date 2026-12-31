"""Isolated backup and restore verification against PostgreSQL.

The tests dump the isolated test database and restore into a separate empty
database. They never restore into the configured development database.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from mizan.infrastructure.database.backup import (
    DatabaseBackupError,
    backup_database,
    restore_database,
)
from mizan.infrastructure.database.engine import create_engine_from_settings
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
RESTORE_SUFFIX = "_restore_verify"


def _require_client_tools() -> None:
    missing = [name for name in ("pg_dump", "pg_restore", "psql") if shutil.which(name) is None]
    if missing:
        pytest.skip("PostgreSQL client tools are required for backup verification")


def _drop_database(settings: DatabaseSettings, database: str) -> None:
    with psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname="postgres",
        user=settings.user,
        password=settings.password,
        connect_timeout=settings.connect_timeout,
        autocommit=True,
    ) as connection:
        connection.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = %s AND pid <> pg_backend_pid()
            """,
            (database,),
        )
        connection.execute(f'DROP DATABASE IF EXISTS "{database}"')


@pytest.fixture
def migrated_test_database(engine, prepared_database: DatabaseSettings) -> DatabaseSettings:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return prepared_database


def test_backup_and_isolated_restore_preserve_schema(
    migrated_test_database: DatabaseSettings,
    tmp_path: Path,
) -> None:
    _require_client_tools()
    dump_path = tmp_path / "mizan_test.dump"
    written = backup_database(migrated_test_database, dump_path)
    assert written.is_file()
    assert written.stat().st_size > 0

    restore_name = f"{migrated_test_database.database}{RESTORE_SUFFIX}"
    _drop_database(migrated_test_database, restore_name)
    try:
        restored = restore_database(
            migrated_test_database,
            written,
            target_database=restore_name,
            configured_database=DatabaseSettings.from_env().database,
        )
        assert restored == restore_name
        restored_settings = migrated_test_database.with_database(restore_name)
        engine = create_engine_from_settings(restored_settings)
        try:
            with engine.connect() as connection:
                revision = connection.execute(
                    text("SELECT version_num FROM alembic_version")
                ).scalar()
                tables = connection.execute(
                    text(
                        """
                        SELECT count(*)
                        FROM information_schema.tables
                        WHERE table_schema = 'public'
                        """
                    )
                ).scalar()
        finally:
            engine.dispose()
        assert revision == "20261230_0010"
        assert tables is not None and tables > 1
    finally:
        _drop_database(migrated_test_database, restore_name)


def test_restore_refuses_non_empty_target(
    migrated_test_database: DatabaseSettings,
    tmp_path: Path,
) -> None:
    _require_client_tools()
    dump_path = tmp_path / "mizan_test.dump"
    backup_database(migrated_test_database, dump_path)
    with pytest.raises(DatabaseBackupError, match="not empty"):
        restore_database(
            migrated_test_database,
            dump_path,
            target_database=migrated_test_database.database,
            configured_database="some_other_database",
            allow_configured_database=True,
        )


def test_restore_refuses_configured_development_database(
    migrated_test_database: DatabaseSettings,
    tmp_path: Path,
) -> None:
    _require_client_tools()
    dump_path = tmp_path / "mizan_test.dump"
    backup_database(migrated_test_database, dump_path)
    configured = DatabaseSettings.from_env().database
    with pytest.raises(DatabaseBackupError, match="configured development database"):
        restore_database(
            migrated_test_database,
            dump_path,
            target_database=configured,
            configured_database=configured,
        )
