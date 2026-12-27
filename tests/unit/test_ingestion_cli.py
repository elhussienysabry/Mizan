"""Focused unit tests for the Typer ingestion CLI."""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import mizan.interfaces.cli.main as cli_module
from mizan.application.use_cases import (
    IngestDirectoryRequest,
    IngestionExecutionError,
    IngestionExecutionResult,
)
from mizan.infrastructure.database import engine as database_engine
from mizan.infrastructure.database import settings as database_settings

pytestmark = pytest.mark.unit

runner = CliRunner()


def _result(**overrides: Any) -> IngestionExecutionResult:
    values: dict[str, Any] = {
        "source_directory": Path("/tmp/data"),
        "snapshot_id": uuid.UUID("11111111-1111-1111-1111-111111111111"),
        "run_id": uuid.UUID("22222222-2222-2222-2222-222222222222"),
        "rule_version_id": uuid.UUID("33333333-3333-3333-3333-333333333333"),
        "snapshot_created": True,
        "run_status": "finalized",
        "finalized": True,
        "files_discovered": 5,
        "recognized_files": 5,
        "unsupported_files": 0,
        "files_passed": 5,
        "files_failed": 0,
        "raw_records_preserved": 10,
        "valid_records": 10,
        "invalid_records": 0,
        "rejected_records": 0,
        "released_records": 10,
        "technical_issue_count": 0,
        "observation_count": 2,
    }
    values.update(overrides)
    return IngestionExecutionResult(**values)


class _FakeUseCase:
    last_request: IngestDirectoryRequest | None = None
    last_session_factory: object | None = None
    result: IngestionExecutionResult | None = None
    error: Exception | None = None

    def __init__(self, *, session_factory: object, clock: object = None) -> None:
        type(self).last_session_factory = session_factory

    def execute(self, request: IngestDirectoryRequest) -> IngestionExecutionResult:
        type(self).last_request = request
        if type(self).error is not None:
            raise type(self).error
        assert type(self).result is not None
        return type(self).result


def test_cli_requires_directory_argument() -> None:
    result = runner.invoke(cli_module.app, [])
    assert result.exit_code != 0


def test_cli_rejects_missing_directory(tmp_path: Path) -> None:
    missing = tmp_path / "does-not-exist"
    result = runner.invoke(cli_module.app, ["ingest", str(missing)])
    assert result.exit_code == 2
    assert "does not exist" in result.output


def test_cli_rejects_path_that_is_not_directory(tmp_path: Path) -> None:
    file_path = tmp_path / "source.csv"
    file_path.write_text("a,b\n1,2\n", encoding="utf-8")
    result = runner.invoke(cli_module.app, ["ingest", str(file_path)])
    assert result.exit_code == 2
    assert "not a directory" in result.output or "is a file" in result.output


def test_cli_passes_explicit_context_and_prints_summary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.last_request = None
    _FakeUseCase.last_session_factory = None
    _FakeUseCase.error = None
    _FakeUseCase.result = _result(source_directory=tmp_path)
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)
    rule_version_id = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")

    result = runner.invoke(
        cli_module.app,
        [
            "ingest",
            str(tmp_path),
            "--snapshot-reference",
            "snap-cli",
            "--period",
            "2026-01",
            "--rule-version-id",
            str(rule_version_id),
        ],
    )
    assert result.exit_code == 0
    assert _FakeUseCase.last_request is not None
    request = _FakeUseCase.last_request
    assert request.source_directory == tmp_path
    assert request.snapshot_reference == "snap-cli"
    assert request.period_context == {"declared_period": "2026-01"}
    assert request.snapshot_id is None
    assert request.rule_version_id == rule_version_id
    output = result.output
    assert "Ingestion run finalized" in output
    assert "Finalization status: finalized" in output
    assert "Snapshot ID: 11111111-1111-1111-1111-111111111111" in output
    assert "Run ID: 22222222-2222-2222-2222-222222222222" in output
    assert "Rule version ID: 33333333-3333-3333-3333-333333333333" in output
    assert "Files: 5 discovered" in output
    assert "passed: 5, failed: 0" in output
    assert "Records: 10 preserved" in output
    assert "valid: 10, invalid: 0, rejected: 0" in output
    assert "Technical issues: 0" in output
    assert "Observations: 2" in output


def test_cli_passes_existing_snapshot_id(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.last_request = None
    _FakeUseCase.error = None
    _FakeUseCase.result = _result(source_directory=tmp_path, snapshot_created=False)
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)
    snapshot_id = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")

    result = runner.invoke(
        cli_module.app,
        ["ingest", str(tmp_path), "--snapshot-id", str(snapshot_id)],
    )

    assert result.exit_code == 0
    assert _FakeUseCase.last_request is not None
    request = _FakeUseCase.last_request
    assert request.snapshot_id == snapshot_id
    assert request.snapshot_reference is None
    assert request.period_context is None
    assert "Snapshot created: no" in result.output


def test_cli_prints_invalid_record_finalization_with_zero_exit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.error = None
    _FakeUseCase.result = _result(
        source_directory=tmp_path,
        files_failed=1,
        invalid_records=2,
        rejected_records=1,
        valid_records=7,
        released_records=7,
        technical_issue_count=3,
    )
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)

    result = runner.invoke(cli_module.app, ["ingest", str(tmp_path)])

    assert result.exit_code == 0
    assert "Ingestion run finalized" in result.output
    assert "Finalization status: finalized" in result.output
    assert "invalid: 2, rejected: 1" in result.output
    assert "finalized with invalid/rejected records" in result.output


def test_cli_exits_nonzero_for_persistence_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.result = None
    _FakeUseCase.error = IngestionExecutionError(
        "persistence or run finalization failed: boom",
        stage="persistence",
    )
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)

    result = runner.invoke(cli_module.app, ["ingest", str(tmp_path)])

    assert result.exit_code == 1
    assert "Ingestion failed [persistence]" in result.output
    assert "boom" in result.output
    assert "Ingestion run finalized" not in result.output


def test_cli_exits_nonzero_for_execution_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.result = None
    _FakeUseCase.error = IngestionExecutionError("ingestion failed", stage="ingestion")
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)

    result = runner.invoke(cli_module.app, ["ingest", str(tmp_path)])

    assert result.exit_code == 1
    assert "Ingestion failed [ingestion]" in result.output


def test_cli_exits_with_usage_code_for_use_case_input_validation_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.result = None
    _FakeUseCase.error = IngestionExecutionError(
        "snapshot context conflict",
        stage="input_validation",
    )
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)

    result = runner.invoke(cli_module.app, ["ingest", str(tmp_path)])

    assert result.exit_code == 2
    assert "Ingestion failed [input_validation]" in result.output


def test_cli_uses_runtime_session_factory_by_default(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.error = None
    _FakeUseCase.result = _result(source_directory=tmp_path)
    sentinel_factory = object()
    calls: list[str] = []

    def provider() -> object:
        calls.append("called")
        return sentinel_factory

    monkeypatch.setattr(cli_module, "get_session_factory", provider)
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)

    result = runner.invoke(cli_module.app, ["ingest", str(tmp_path)])

    assert result.exit_code == 0
    assert calls == ["called"]
    assert _FakeUseCase.last_session_factory is sentinel_factory


def test_cli_build_app_injects_session_factory_provider(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _FakeUseCase.error = None
    _FakeUseCase.result = _result(source_directory=tmp_path)
    sentinel_factory = object()
    calls: list[str] = []
    monkeypatch.setattr(cli_module, "IngestDirectoryUseCase", _FakeUseCase)

    injected_app = cli_module.build_app(
        session_factory_provider=lambda: calls.append("injected") or sentinel_factory
    )
    result = runner.invoke(injected_app, ["ingest", str(tmp_path)])

    assert result.exit_code == 0
    assert calls == ["injected"]
    assert _FakeUseCase.last_session_factory is sentinel_factory


def test_default_database_target_ignores_integration_test_database_override(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "MIZAN_ENV=development",
                "POSTGRES_HOST=localhost",
                "POSTGRES_PORT=5433",
                "POSTGRES_DB=mizan",
                "POSTGRES_USER=test_user",
                "POSTGRES_PASSWORD=test_password",
            ]
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(database_settings, "_ENV_FILE", env_file)
    for name in (
        "MIZAN_ENV",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
        "POSTGRES_DB",
        "POSTGRES_USER",
        "POSTGRES_PASSWORD",
        "DATABASE_URL",
        "MIZAN_DB_CONNECT_TIMEOUT",
    ):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(
        "MIZAN_TEST_DATABASE_URL",
        "postgresql://test_user:test_password@localhost:5433/mizan_test",
    )
    database_engine.get_engine.cache_clear()
    database_engine.get_session_factory.cache_clear()
    try:
        engine = database_engine.get_engine()
        try:
            assert engine.url.host == "localhost"
            assert engine.url.port == 5433
            assert engine.url.database == "mizan"
        finally:
            engine.dispose()
    finally:
        database_engine.get_engine.cache_clear()
        database_engine.get_session_factory.cache_clear()
