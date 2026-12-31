"""Logical backup and isolated restore helpers for the MIZAN database.

These helpers wrap ``pg_dump`` and ``pg_restore``. They do not implement
point-in-time recovery, retention, or a backup schedule. Restore refuses the
configured development database unless the operator authorizes that target, and
it refuses a non-empty target so existing data is not overwritten.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import psycopg

from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.shared.utilities.redaction import redact_text

_IDENTIFIER = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_RESERVED_DATABASES = frozenset({"postgres", "template0", "template1"})
_UNSUPPORTED_RESTORE_SET = re.compile(r"^\s*SET\s+transaction_timeout\s*=", re.IGNORECASE)


class DatabaseBackupError(RuntimeError):
    """Raised when a backup or restore cannot be completed safely."""


def require_postgres_client_tools() -> None:
    """Fail closed when the PostgreSQL client tools are not installed."""
    missing = [name for name in ("pg_dump", "pg_restore", "psql") if shutil.which(name) is None]
    if missing:
        raise DatabaseBackupError("PostgreSQL client tools are required: " + ", ".join(missing))


def validate_database_name(name: str) -> str:
    """Return a database name that is safe to use as a PostgreSQL identifier."""
    if not _IDENTIFIER.fullmatch(name):
        raise DatabaseBackupError(
            "Database name must be a simple identifier: letters, digits, and underscore."
        )
    return name


def _client_env(settings: DatabaseSettings) -> dict[str, str]:
    env = os.environ.copy()
    env["PGPASSWORD"] = settings.password
    env["PGHOST"] = settings.host
    env["PGPORT"] = str(settings.port)
    env["PGUSER"] = settings.user
    env["PGDATABASE"] = settings.database
    return env


def _run_client(
    command: list[str],
    settings: DatabaseSettings,
    *,
    stdin: str | None = None,
) -> str:
    completed = subprocess.run(
        command,
        check=False,
        capture_output=True,
        text=True,
        env=_client_env(settings),
        input=stdin,
    )
    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "client command failed").strip()
        raise DatabaseBackupError(
            redact_text(detail, extra_secrets=(settings.password, settings.sqlalchemy_url()))
        )
    return completed.stdout


def filter_restore_sql(sql: str) -> str:
    """Drop SET commands that older PostgreSQL servers do not recognize."""
    return "".join(
        line for line in sql.splitlines(keepends=True) if not _UNSUPPORTED_RESTORE_SET.match(line)
    )


def _restore_dump(dump_path: Path, settings: DatabaseSettings) -> None:
    """Restore a custom-format dump, skipping GUCs that PostgreSQL 16 rejects."""
    sql = _run_client(
        [
            "pg_restore",
            "--no-owner",
            "--no-acl",
            "--exit-on-error",
            "-f",
            "-",
            str(dump_path),
        ],
        settings,
    )
    _run_client(
        ["psql", "--dbname", settings.database, "-v", "ON_ERROR_STOP=1"],
        settings,
        stdin=filter_restore_sql(sql),
    )


def backup_database(settings: DatabaseSettings, output_path: Path) -> Path:
    """Write a custom-format dump of ``settings.database`` to ``output_path``."""
    require_postgres_client_tools()
    validate_database_name(settings.database)
    destination = output_path.expanduser().resolve()
    destination.parent.mkdir(parents=True, exist_ok=True)
    _run_client(
        [
            "pg_dump",
            "--format=custom",
            "--no-owner",
            "--no-acl",
            f"--file={destination}",
            settings.database,
        ],
        settings,
    )
    verify_dump_file(destination, settings)
    return destination


def verify_dump_file(dump_path: Path, settings: DatabaseSettings) -> None:
    """Confirm that ``pg_restore`` can read the dump table of contents."""
    require_postgres_client_tools()
    if not dump_path.is_file():
        raise DatabaseBackupError(f"Dump file does not exist: {dump_path}")
    _run_client(["pg_restore", "--list", str(dump_path)], settings)


def _connect_admin(settings: DatabaseSettings) -> psycopg.Connection:
    try:
        return psycopg.connect(
            host=settings.host,
            port=settings.port,
            dbname="postgres",
            user=settings.user,
            password=settings.password,
            connect_timeout=settings.connect_timeout,
            autocommit=True,
        )
    except psycopg.Error as exc:
        raise DatabaseBackupError(
            redact_text(
                "could not connect to PostgreSQL for restore preparation",
                extra_secrets=(settings.password, settings.sqlalchemy_url()),
            )
        ) from exc


def _database_exists(settings: DatabaseSettings, database: str) -> bool:
    with _connect_admin(settings) as connection:
        row = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (database,),
        ).fetchone()
    return row is not None


def _user_table_count(settings: DatabaseSettings) -> int:
    try:
        with psycopg.connect(
            host=settings.host,
            port=settings.port,
            dbname=settings.database,
            user=settings.user,
            password=settings.password,
            connect_timeout=settings.connect_timeout,
        ) as connection:
            row = connection.execute(
                """
                SELECT count(*)
                FROM information_schema.tables
                WHERE table_schema NOT IN ('pg_catalog', 'information_schema')
                """
            ).fetchone()
    except psycopg.Error as exc:
        raise DatabaseBackupError(
            redact_text(
                f"could not inspect restore target {settings.database}",
                extra_secrets=(settings.password, settings.sqlalchemy_url()),
            )
        ) from exc
    return int(row[0]) if row is not None else 0


def ensure_empty_restore_target(settings: DatabaseSettings) -> None:
    """Create the restore database when missing, and refuse a non-empty target."""
    validate_database_name(settings.database)
    if not _database_exists(settings, settings.database):
        with _connect_admin(settings) as connection:
            connection.execute(f'CREATE DATABASE "{settings.database}"')
        return
    if _user_table_count(settings) > 0:
        raise DatabaseBackupError(
            f"Restore target {settings.database} is not empty. "
            "Restore into a new empty database."
        )


def restore_database(
    source_settings: DatabaseSettings,
    dump_path: Path,
    *,
    target_database: str,
    configured_database: str,
    allow_configured_database: bool = False,
) -> str:
    """Restore ``dump_path`` into an empty target database.

    The configured development database is refused unless
    ``allow_configured_database`` is true. Even then, a non-empty target is
    refused.
    """
    target = validate_database_name(target_database)
    configured = validate_database_name(configured_database)
    if target in _RESERVED_DATABASES:
        raise DatabaseBackupError(
            f"Refusing to restore into reserved database {target}. "
            "Restore into a new empty application database."
        )
    if target == configured and not allow_configured_database:
        raise DatabaseBackupError(
            "Refusing to restore into the configured development database "
            f"{configured}. Restore into an isolated database, or pass "
            "--allow-configured-database only after explicit authorization."
        )

    require_postgres_client_tools()
    dump = dump_path.expanduser().resolve()
    verify_dump_file(dump, source_settings)
    target_settings = source_settings.with_database(target)
    ensure_empty_restore_target(target_settings)
    _restore_dump(dump, target_settings)
    return target
