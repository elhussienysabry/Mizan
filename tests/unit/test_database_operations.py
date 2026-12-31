"""Unit tests for operational CLI commands and restore guards."""

from __future__ import annotations

from pathlib import Path

import pytest
from typer.testing import CliRunner

import mizan.interfaces.cli.main as cli_module
from mizan.infrastructure.database.backup import (
    DatabaseBackupError,
    filter_restore_sql,
    restore_database,
)
from mizan.infrastructure.database.health import DatabaseHealth
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.unit

runner = CliRunner()


def test_cli_db_health_reports_healthy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        cli_module,
        "check_database_health",
        lambda: DatabaseHealth(
            healthy=True, detail="healthy: localhost:5432/mizan answered SELECT 1"
        ),
    )
    result = runner.invoke(cli_module.app, ["db-health"])
    assert result.exit_code == 0
    assert "healthy: localhost:5432/mizan" in result.output
    assert "mizanpass" not in result.output


def test_cli_db_health_reports_unhealthy(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        cli_module,
        "check_database_health",
        lambda: DatabaseHealth(
            healthy=False, detail="unhealthy: localhost:5432/mizan is not reachable"
        ),
    )
    result = runner.invoke(cli_module.app, ["db-health"])
    assert result.exit_code == 1
    assert "unhealthy" in result.output


def test_cli_redacts_password_from_unexpected_ingestion_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POSTGRES_PASSWORD", "leaked-secret")

    class _Boom:
        def __init__(self, *, session_factory: object, clock: object = None) -> None:
            del session_factory, clock

        def execute(self, request: object) -> None:
            del request
            raise RuntimeError("connection failed for password leaked-secret")

    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _Boom)
    monkeypatch.setattr(cli_module, "get_session_factory", lambda: object())
    monkeypatch.setattr(cli_module, "dispose_engine", lambda: None)

    result = runner.invoke(cli_module.app, ["ingest", str(tmp_path)])
    assert result.exit_code == 1
    assert "leaked-secret" not in result.output
    assert "Ingestion failed:" in result.output


def test_filter_restore_sql_drops_transaction_timeout() -> None:
    sql = "SET statement_timeout = 0;\nSET transaction_timeout = 0;\nSELECT 1;\n"
    filtered = filter_restore_sql(sql)
    assert "SET transaction_timeout = 0;" not in filtered
    assert "SET statement_timeout = 0;" in filtered
    assert "SELECT 1;" in filtered


def test_restore_refuses_configured_database_without_authorization(tmp_path: Path) -> None:
    dump = tmp_path / "mizan.dump"
    dump.write_bytes(b"not-a-real-dump")
    settings = DatabaseSettings(
        host="localhost",
        port=5432,
        database="mizan",
        user="mizan",
        password="mizanpass",
    )
    with pytest.raises(DatabaseBackupError, match="configured development database"):
        restore_database(
            settings,
            dump,
            target_database="mizan",
            configured_database="mizan",
        )


def test_restore_refuses_reserved_database_name(tmp_path: Path) -> None:
    dump = tmp_path / "mizan.dump"
    dump.write_bytes(b"not-a-real-dump")
    settings = DatabaseSettings(
        host="localhost",
        port=5432,
        database="mizan",
        user="mizan",
        password="mizanpass",
    )
    with pytest.raises(DatabaseBackupError, match="reserved database"):
        restore_database(
            settings,
            dump,
            target_database="postgres",
            configured_database="mizan",
        )


def test_restore_rejects_unsafe_database_name(tmp_path: Path) -> None:
    dump = tmp_path / "mizan.dump"
    dump.write_bytes(b"not-a-real-dump")
    settings = DatabaseSettings(
        host="localhost",
        port=5432,
        database="mizan",
        user="mizan",
        password="mizanpass",
    )
    with pytest.raises(DatabaseBackupError, match="simple identifier"):
        restore_database(
            settings,
            dump,
            target_database="mizan;drop",
            configured_database="mizan",
        )
