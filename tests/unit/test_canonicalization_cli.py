"""Focused unit tests for the Typer canonicalization CLI command."""

from __future__ import annotations

import re
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

import mizan.interfaces.cli.main as cli_module
from mizan.application.use_cases import (
    CanonicalizationExecutionError,
    CanonicalizationExecutionResult,
    CanonicalizeIngestionRunRequest,
)
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationRunCreationError,
)
from mizan.infrastructure.processing.mapping_configuration import (
    MappingConfigurationNotFoundError,
)
from mizan.infrastructure.processing.transformation import (
    TransformationConfigurationError,
)

pytestmark = pytest.mark.unit

runner = CliRunner()

INGESTION_RUN_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
MAPPING_VERSION_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
CANONICALIZATION_RUN_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")

_ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*m")


def _plain(text: str) -> str:
    return _ANSI_ESCAPE.sub("", text)


def _result(**overrides: Any) -> CanonicalizationExecutionResult:
    values: dict[str, Any] = {
        "canonicalization_run_id": CANONICALIZATION_RUN_ID,
        "ingestion_run_id": INGESTION_RUN_ID,
        "mapping_version_id": MAPPING_VERSION_ID,
        "run_status": "COMPLETED",
        "finalized": True,
        "eligible_records": 20,
        "successful_records": 20,
        "failed_records": 0,
        "canonical_records": 20,
        "started_at": datetime(2026, 2, 1, tzinfo=UTC),
        "finalized_at": datetime(2026, 2, 1, 0, 1, tzinfo=UTC),
    }
    values.update(overrides)
    return CanonicalizationExecutionResult(**values)


class _FakeUseCase:
    last_request: CanonicalizeIngestionRunRequest | None = None
    last_session_factory: object | None = None
    result: CanonicalizationExecutionResult | None = None
    error: CanonicalizationExecutionError | None = None
    error_cause: Exception | None = None

    def __init__(self, *, session_factory: object, clock: object = None) -> None:
        type(self).last_session_factory = session_factory

    def execute(
        self,
        request: CanonicalizeIngestionRunRequest,
    ) -> CanonicalizationExecutionResult:
        type(self).last_request = request
        if type(self).error is not None:
            if type(self).error_cause is not None:
                raise type(self).error from type(self).error_cause
            raise type(self).error
        assert type(self).result is not None
        return type(self).result


def _reset_fake() -> None:
    _FakeUseCase.last_request = None
    _FakeUseCase.last_session_factory = None
    _FakeUseCase.result = None
    _FakeUseCase.error = None
    _FakeUseCase.error_cause = None


def _install_fake(monkeypatch: pytest.MonkeyPatch) -> None:
    _reset_fake()
    monkeypatch.setattr(cli_module, "CanonicalizeIngestionRunUseCase", _FakeUseCase)


def _set_error(
    *,
    message: str,
    stage: str,
    cause: Exception | None = None,
    canonicalization_run_id: uuid.UUID | None = None,
    ingestion_run_id: uuid.UUID | None = INGESTION_RUN_ID,
    mapping_version_id: uuid.UUID | None = MAPPING_VERSION_ID,
) -> None:
    _FakeUseCase.result = None
    _FakeUseCase.error = CanonicalizationExecutionError(
        message,
        stage=stage,
        canonicalization_run_id=canonicalization_run_id,
        ingestion_run_id=ingestion_run_id,
        mapping_version_id=mapping_version_id,
    )
    _FakeUseCase.error_cause = cause


def test_canonicalize_command_appears_in_help() -> None:
    top_level = runner.invoke(cli_module.app, ["--help"])
    command_help = runner.invoke(cli_module.app, ["canonicalize", "--help"])

    assert top_level.exit_code == 0
    assert "canonicalize" in _plain(top_level.output)
    assert command_help.exit_code == 0
    assert "--ingestion-run-id" in _plain(command_help.output)
    assert "--mapping-version-id" in _plain(command_help.output)


def test_cli_requires_ingestion_run_id_option() -> None:
    result = runner.invoke(cli_module.app, ["canonicalize"])

    assert result.exit_code == 2
    assert "--ingestion-run-id" in _plain(result.output)


def test_cli_uses_default_baseline_mapping_and_prints_completed_summary(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _FakeUseCase.result = _result()

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 0
    assert _FakeUseCase.last_request is not None
    assert _FakeUseCase.last_request.ingestion_run_id == INGESTION_RUN_ID
    assert _FakeUseCase.last_request.mapping_version_id is None
    output = result.output
    assert "Canonicalization run finalized" in output
    assert f"Canonicalization run ID: {CANONICALIZATION_RUN_ID}" in output
    assert f"Ingestion run ID: {INGESTION_RUN_ID}" in output
    assert f"Mapping version ID: {MAPPING_VERSION_ID}" in output
    assert "Final status: COMPLETED" in output
    assert "Eligible records: 20" in output
    assert "Successfully canonicalized: 20" in output
    assert "Transformation failures: 0" in output
    assert "Canonical records persisted: 20" in output
    assert "Execution state: finalized" in output


def test_cli_passes_explicit_historical_mapping_version(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _FakeUseCase.result = _result(mapping_version_id=MAPPING_VERSION_ID)

    result = runner.invoke(
        cli_module.app,
        [
            "canonicalize",
            "--ingestion-run-id",
            str(INGESTION_RUN_ID),
            "--mapping-version-id",
            str(MAPPING_VERSION_ID),
        ],
    )

    assert result.exit_code == 0
    assert _FakeUseCase.last_request is not None
    assert _FakeUseCase.last_request.ingestion_run_id == INGESTION_RUN_ID
    assert _FakeUseCase.last_request.mapping_version_id == MAPPING_VERSION_ID
    assert f"Mapping version ID: {MAPPING_VERSION_ID}" in result.output


@pytest.mark.parametrize("option", ("--ingestion-run-id", "--mapping-version-id"))
def test_cli_rejects_malformed_uuid(option: str) -> None:
    arguments = ["canonicalize"]
    if option == "--ingestion-run-id":
        arguments.extend([option, "not-a-uuid"])
    else:
        arguments.extend(["--ingestion-run-id", str(INGESTION_RUN_ID), option, "not-a-uuid"])

    result = runner.invoke(cli_module.app, arguments)

    assert result.exit_code == 2
    output = _plain(result.output)
    assert "Invalid value" in output
    assert option in output


def test_cli_rejects_missing_ingestion_run_with_usage_exit_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _set_error(
        message="could not create canonicalization run: ingestion run not found",
        stage="run_creation",
        cause=CanonicalizationRunCreationError("ingestion run not found"),
    )

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 2
    assert "Canonicalization failed [run_creation]" in result.output
    assert "ingestion run not found" in result.output
    assert "Canonicalization run ID: not created" in result.output
    assert "Execution state: not started" in result.output


def test_cli_rejects_nonfinalized_ingestion_run_with_usage_exit_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _set_error(
        message="could not create canonicalization run: ingestion run is not finalized",
        stage="run_creation",
        cause=CanonicalizationRunCreationError("ingestion run is not finalized"),
    )

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 2
    assert "ingestion run is not finalized" in result.output
    assert "Canonicalization run finalized" not in result.output


def test_cli_rejects_nonexistent_explicit_mapping_version_with_usage_exit_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _set_error(
        message="could not resolve mapping configuration version: not found",
        stage="mapping_resolution",
        cause=MappingConfigurationNotFoundError("not found"),
    )

    result = runner.invoke(
        cli_module.app,
        [
            "canonicalize",
            "--ingestion-run-id",
            str(INGESTION_RUN_ID),
            "--mapping-version-id",
            str(MAPPING_VERSION_ID),
        ],
    )

    assert result.exit_code == 2
    assert "mapping configuration version" in result.output
    assert "not created" in result.output


def test_cli_reports_partially_completed_run_with_zero_exit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _FakeUseCase.result = _result(
        run_status="PARTIALLY_COMPLETED",
        eligible_records=20,
        successful_records=18,
        failed_records=2,
        canonical_records=18,
    )

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 0
    assert "Final status: PARTIALLY_COMPLETED" in result.output
    assert "Eligible records: 20" in result.output
    assert "Successfully canonicalized: 18" in result.output
    assert "Transformation failures: 2" in result.output


def test_cli_reports_finalized_failed_status_with_failure_exit_code(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _FakeUseCase.result = _result(
        run_status="FAILED",
        successful_records=0,
        failed_records=20,
        canonical_records=0,
    )

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 1
    assert "Final status: FAILED" in result.output
    assert "Successfully canonicalized: 0" in result.output
    assert "Transformation failures: 20" in result.output


def test_cli_reports_run_level_failure_and_unfinalized_state_with_exit_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _set_error(
        message="preflight compatibility check failed: source header is incompatible",
        stage="preflight",
        cause=TransformationConfigurationError("source header is incompatible"),
        canonicalization_run_id=CANONICALIZATION_RUN_ID,
    )

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 1
    assert "Canonicalization failed [preflight]" in result.output
    assert f"Canonicalization run ID: {CANONICALIZATION_RUN_ID}" in result.output
    assert "Execution state: RUNNING (not finalized)" in result.output
    assert "source header is incompatible" in result.output
    assert "Traceback" not in result.output


def test_cli_reports_record_processing_failure_with_exit_one(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _set_error(
        message="record canonicalization failed: simulated persistence outage",
        stage="record_processing",
        cause=RuntimeError("simulated persistence outage"),
        canonicalization_run_id=CANONICALIZATION_RUN_ID,
    )

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 1
    assert "Canonicalization failed [record_processing]" in result.output
    assert "RUNNING (not finalized)" in result.output


def test_cli_uses_runtime_session_factory_by_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _FakeUseCase.result = _result()
    sentinel_factory = object()
    calls: list[str] = []

    def provider() -> object:
        calls.append("called")
        return sentinel_factory

    monkeypatch.setattr(cli_module, "get_session_factory", provider)

    result = runner.invoke(
        cli_module.app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 0
    assert calls == ["called"]
    assert _FakeUseCase.last_session_factory is sentinel_factory


def test_cli_build_app_injects_session_factory_provider(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install_fake(monkeypatch)
    _FakeUseCase.result = _result()
    sentinel_factory = object()
    calls: list[str] = []

    injected_app = cli_module.build_app(
        session_factory_provider=lambda: calls.append("injected") or sentinel_factory
    )
    result = runner.invoke(
        injected_app,
        ["canonicalize", "--ingestion-run-id", str(INGESTION_RUN_ID)],
    )

    assert result.exit_code == 0
    assert calls == ["injected"]
    assert _FakeUseCase.last_session_factory is sentinel_factory


def test_cli_contains_no_direct_transformation_or_persistence_logic() -> None:
    source = Path(cli_module.__file__).read_text(encoding="utf-8")

    for forbidden in (
        "CanonicalTransformationEngine",
        "CanonicalRecordRepository",
        "CanonicalizationRepository",
        "BaselineMappingResolver",
        "session_scope",
        "insert_successful_record",
        "insert_failed_outcome",
        "engine.transform",
        "SELECT ",
    ):
        assert forbidden not in source
