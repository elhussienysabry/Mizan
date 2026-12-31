"""Focused unit tests for the operator CLI."""

from __future__ import annotations

import pytest
from typer.testing import CliRunner

import mizan.interfaces.cli.main as cli_module

pytestmark = pytest.mark.unit

runner = CliRunner()


def test_root_help_lists_operator_groups() -> None:
    result = runner.invoke(cli_module.app, ["--help"])
    assert result.exit_code == 0
    for name in (
        "health",
        "ingest",
        "canonicalize",
        "matching",
        "evidence",
        "analyze",
        "exceptions",
        "compare",
        "demo",
        "canonicalization",
    ):
        assert name in result.output


def test_matching_help_lists_lifecycle_commands() -> None:
    result = runner.invoke(cli_module.app, ["matching", "--help"])
    assert result.exit_code == 0
    for name in ("register-rule", "start", "execute", "finalize", "list", "show"):
        assert name in result.output


def test_matching_show_rejects_invalid_uuid() -> None:
    result = runner.invoke(cli_module.app, ["matching", "show", "not-a-uuid"])
    assert result.exit_code == 2
    assert "matching_run_id must be a UUID." in result.output
    assert "Traceback" not in result.output


def test_matching_start_refuses_deferred_bank_boundary() -> None:
    result = runner.invoke(
        cli_module.app,
        [
            "matching",
            "start",
            "--snapshot-id",
            "11111111-1111-1111-1111-111111111111",
            "--ingestion-run-id",
            "22222222-2222-2222-2222-222222222222",
            "--canonicalization-run-id",
            "33333333-3333-3333-3333-333333333333",
            "--rule-version-id",
            "44444444-4444-4444-4444-444444444444",
            "--boundary",
            "gateway_settlements_to_bank_transactions",
        ],
    )
    assert result.exit_code == 2
    assert "deferred" in result.output.lower()
    assert "Traceback" not in result.output


def test_demo_help_lists_setup_run_and_reset() -> None:
    result = runner.invoke(cli_module.app, ["demo", "--help"])
    assert result.exit_code == 0
    for name in ("setup", "run", "reset"):
        assert name in result.output
