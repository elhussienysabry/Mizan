"""PostgreSQL integration tests for the ingestion application workflow and CLI."""

from __future__ import annotations

import csv
import hashlib
import os
import re
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from typer.testing import CliRunner

from mizan.application.use_cases import (
    INGESTION_CONFIGURATION_VERSION_LABEL,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    IngestionExecutionError,
)
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    SOURCE_SCHEMAS,
)
from mizan.infrastructure.persistence import (
    SnapshotMismatchError,
    build_ingestion_configuration_payload,
)
from mizan.interfaces.cli.main import build_app

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"

TABLES = (
    "input_snapshot",
    "source_file",
    "raw_source_record",
    "rule_configuration_version",
    "processing_run",
    "validation_result",
    "technical_condition",
)


class _Clock:
    def __init__(self) -> None:
        self._current = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        value = self._current
        self._current += timedelta(seconds=1)
        return value


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine, truncate_test_tables):
    with migrated_engine.begin() as connection:
        truncate_test_tables(
            connection,
            "technical_condition, validation_result, raw_source_record, "
            "source_file, processing_run, rule_configuration_version, input_snapshot",
            restart_identity=False,
        )
    return build_session_factory(migrated_engine)


def _valid_values() -> dict[str, list[dict[str, str]]]:
    return {
        ORDERS.file_name: [
            {
                "order_id": "ORD-1",
                "order_reference": "NS-REF-1",
                "order_created_at": "2026-01-05T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "100.00",
                "currency": "EGP",
            }
        ],
        PAYMENTS.file_name: [
            {
                "payment_id": "PAY-1",
                "event_type": "capture",
                "event_status": "captured",
                "event_amount": "100.00",
                "currency": "EGP",
                "gateway_reference": "GW-1",
                "event_timestamp": "2026-01-05T10:05:00Z",
                "merchant_order_reference": "NS-REF-1",
            }
        ],
        GATEWAY_SETTLEMENTS.file_name: [
            {
                "settlement_batch_id": "SET-1",
                "settlement_date": "2026-01-06",
                "gross_amount": "100.00",
                "documented_fee_amount": "1.50",
                "documented_adjustment_amount": "0.00",
                "unexplained_residual_amount": "0.00",
                "net_payout": "98.50",
                "currency": "EGP",
                "line_detail_available": "true",
            }
        ],
        GATEWAY_SETTLEMENT_LINES.file_name: [
            {
                "settlement_line_id": "LINE-1",
                "settlement_batch_id": "SET-1",
                "gateway_reference": "GW-1",
                "line_type": "capture",
                "line_amount": "100.00",
                "currency": "EGP",
            }
        ],
        BANK_TRANSACTIONS.file_name: [
            {
                "bank_transaction_id": "BNK-1",
                "account_reference": "ACC-1",
                "posted_amount": "98.50",
                "currency": "EGP",
                "direction": "credit",
                "posting_date": "2026-01-07",
                "value_date": "2026-01-07",
                "bank_reference": "BNK-REF-1",
                "narrative": "SETTLEMENT SET-1",
            }
        ],
    }


def _write_source(path: Path, schema, rows: list[dict[str, str]]) -> bytes:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(schema.column_names)
        for row in rows:
            writer.writerow([row.get(name, "") for name in schema.column_names])
    return path.read_bytes()


def _write_valid_directory(root: Path) -> dict[str, bytes]:
    values = _valid_values()
    return {
        schema.file_name: _write_source(root / schema.file_name, schema, values[schema.file_name])
        for schema in SOURCE_SCHEMAS
    }


def _write_invalid_orders_file(root: Path) -> bytes:
    values = _valid_values()
    bad_order = dict(values[ORDERS.file_name][0])
    bad_order["order_id"] = "ORD-2"
    bad_order["order_reference"] = "NS-REF-2"
    bad_order["order_amount"] = "12O.50"
    return _write_source(
        root / ORDERS.file_name,
        ORDERS,
        [*values[ORDERS.file_name], bad_order],
    )


def _file_state(root: Path) -> dict[str, tuple[int, str]]:
    return {
        path.name: (path.stat().st_mtime_ns, hashlib.sha256(path.read_bytes()).hexdigest())
        for path in sorted(root.iterdir())
        if path.is_file()
    }


def _table_counts(session_factory) -> dict[str, int]:
    with session_factory() as session:
        return {
            table: int(session.execute(text(f'SELECT count(*) FROM "{table}"')).scalar_one())
            for table in TABLES
        }


def test_use_case_persists_and_finalizes_valid_run(
    tmp_path: Path,
    session_factory,
) -> None:
    original = _write_valid_directory(tmp_path)
    before = _file_state(tmp_path)
    use_case = IngestDirectoryUseCase(session_factory=session_factory, clock=_Clock())

    result = use_case.execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_reference="workflow-valid",
            period_context={"declared_period": "2026-01"},
        )
    )

    assert result.run_status == "finalized"
    assert result.finalization_status == "finalized"
    assert result.finalized is True
    assert result.snapshot_created is True
    assert result.files_discovered == 5
    assert result.recognized_files == 5
    assert result.unsupported_files == 0
    assert result.files_passed == 5
    assert result.files_failed == 0
    assert result.raw_records_preserved == 5
    assert result.valid_records == 5
    assert result.invalid_records == 0
    assert result.rejected_records == 0
    assert result.released_records == 5
    assert result.technical_issue_count == 0
    assert result.observation_count == 0
    assert result.has_invalid_records is False

    repository = IngestionRepository(session_factory)
    configuration = repository.get_rule_configuration_version_by_label(
        INGESTION_CONFIGURATION_VERSION_LABEL
    )
    assert configuration is not None
    assert configuration.rule_version_id == result.rule_version_id
    assert configuration.definition_payload == build_ingestion_configuration_payload()
    assert configuration.version_label == INGESTION_CONFIGURATION_VERSION_LABEL

    run = repository.get_run(result.run_id)
    assert run is not None
    assert run.snapshot_id == result.snapshot_id
    assert run.rule_version_id == result.rule_version_id
    assert run.run_status == "finalized"
    assert run.finalized_at is not None

    snapshot = repository.get_snapshot(result.snapshot_id)
    assert snapshot is not None
    assert snapshot.supplied_reference == "workflow-valid"
    assert snapshot.period_context == {"declared_period": "2026-01"}
    assert len(snapshot.files) == 5
    for stored_file in snapshot.files:
        assert stored_file.file_content == original[stored_file.supplied_file_name]

    assert _table_counts(session_factory) == {
        "input_snapshot": 1,
        "source_file": 5,
        "raw_source_record": 5,
        "rule_configuration_version": 1,
        "processing_run": 1,
        "validation_result": 10,
        "technical_condition": 0,
    }
    assert _file_state(tmp_path) == before


def test_use_case_reuses_configuration_and_reprocessing_creates_new_run(
    tmp_path: Path,
    session_factory,
) -> None:
    _write_valid_directory(tmp_path)
    before = _file_state(tmp_path)
    use_case = IngestDirectoryUseCase(session_factory=session_factory, clock=_Clock())

    first = use_case.execute(IngestDirectoryRequest(source_directory=tmp_path))
    second = use_case.execute(IngestDirectoryRequest(source_directory=tmp_path))

    assert first.snapshot_created is True
    assert second.snapshot_created is True
    assert first.snapshot_id != second.snapshot_id
    assert first.run_id != second.run_id
    assert first.rule_version_id == second.rule_version_id

    reprocessed = use_case.execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_id=first.snapshot_id,
        )
    )
    assert reprocessed.snapshot_created is False
    assert reprocessed.snapshot_id == first.snapshot_id
    assert reprocessed.run_id not in {first.run_id, second.run_id}
    assert reprocessed.rule_version_id == first.rule_version_id
    assert reprocessed.finalized is True

    repository = IngestionRepository(session_factory)
    runs = repository.list_runs_for_snapshot(first.snapshot_id)
    assert len(runs) == 2
    assert {run.run_id for run in runs} == {first.run_id, reprocessed.run_id}
    assert all(run.run_status == "finalized" for run in runs)
    counts = _table_counts(session_factory)
    assert counts["input_snapshot"] == 2
    assert counts["rule_configuration_version"] == 1
    assert counts["processing_run"] == 3
    assert _file_state(tmp_path) == before


def test_use_case_finalizes_run_with_invalid_records(
    tmp_path: Path,
    session_factory,
) -> None:
    _write_valid_directory(tmp_path)
    _write_invalid_orders_file(tmp_path)
    before = _file_state(tmp_path)
    use_case = IngestDirectoryUseCase(session_factory=session_factory, clock=_Clock())

    result = use_case.execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_reference="workflow-invalid",
        )
    )

    assert result.finalized is True
    assert result.run_status == "finalized"
    assert result.snapshot_created is True
    assert result.files_discovered == 5
    assert result.files_passed == 5
    assert result.files_failed == 0
    assert result.raw_records_preserved == 6
    assert result.valid_records == 5
    assert result.invalid_records == 1
    assert result.rejected_records == 0
    assert result.released_records == 5
    assert result.technical_issue_count >= 1
    assert result.has_invalid_records is True

    repository = IngestionRepository(session_factory)
    run = repository.get_run(result.run_id)
    assert run is not None
    assert run.run_status == "finalized"
    results = repository.list_validation_results(result.run_id)
    record_outcomes = [
        validation.outcome for validation in results if validation.subject_kind == "record"
    ]
    assert record_outcomes.count("invalid") == 1
    assert record_outcomes.count("valid") == 5
    assert _table_counts(session_factory)["technical_condition"] >= 1
    assert _file_state(tmp_path) == before


def test_use_case_reports_persistence_failure_for_changed_existing_snapshot(
    tmp_path: Path,
    session_factory,
) -> None:
    _write_valid_directory(tmp_path)
    use_case = IngestDirectoryUseCase(session_factory=session_factory, clock=_Clock())
    first = use_case.execute(IngestDirectoryRequest(source_directory=tmp_path))

    _write_invalid_orders_file(tmp_path)
    with pytest.raises(IngestionExecutionError) as exc_info:
        use_case.execute(
            IngestDirectoryRequest(
                source_directory=tmp_path,
                snapshot_id=first.snapshot_id,
            )
        )

    assert exc_info.value.stage == "persistence"
    assert isinstance(exc_info.value.__cause__, SnapshotMismatchError)
    repository = IngestionRepository(session_factory)
    assert repository.get_run(first.run_id) is not None
    counts = _table_counts(session_factory)
    assert counts["processing_run"] == 1
    assert counts["input_snapshot"] == 1


def test_cli_runs_against_isolated_test_database_and_preserves_files(
    tmp_path: Path,
    session_factory,
) -> None:
    _write_valid_directory(tmp_path)
    before = _file_state(tmp_path)
    app = build_app(session_factory_provider=lambda: session_factory)
    runner = CliRunner()

    result = runner.invoke(
        app,
        [
            "ingest",
            str(tmp_path),
            "--snapshot-reference",
            "cli-valid",
            "--period",
            "2026-01",
        ],
    )

    assert result.exit_code == 0
    assert "Ingestion run finalized" in result.output
    assert "Finalization status: finalized" in result.output
    snapshot_match = re.search(r"Snapshot ID: ([0-9a-f-]+)", result.output)
    run_match = re.search(r"Run ID: ([0-9a-f-]+)", result.output)
    rule_match = re.search(r"Rule version ID: ([0-9a-f-]+)", result.output)
    assert snapshot_match is not None
    assert run_match is not None
    assert rule_match is not None
    snapshot_id = uuid.UUID(snapshot_match.group(1))
    run_id = uuid.UUID(run_match.group(1))
    rule_version_id = uuid.UUID(rule_match.group(1))

    repository = IngestionRepository(session_factory)
    snapshot = repository.get_snapshot(snapshot_id)
    assert snapshot is not None
    assert snapshot.supplied_reference == "cli-valid"
    assert snapshot.period_context == {"declared_period": "2026-01"}
    run = repository.get_run(run_id)
    assert run is not None
    assert run.run_status == "finalized"
    assert run.snapshot_id == snapshot_id
    assert run.rule_version_id == rule_version_id
    assert _file_state(tmp_path) == before


def test_cli_finalizes_invalid_record_run_with_zero_exit(
    tmp_path: Path,
    session_factory,
) -> None:
    _write_valid_directory(tmp_path)
    _write_invalid_orders_file(tmp_path)
    before = _file_state(tmp_path)
    app = build_app(session_factory_provider=lambda: session_factory)
    runner = CliRunner()

    result = runner.invoke(app, ["ingest", str(tmp_path)])

    assert result.exit_code == 0
    assert "Ingestion run finalized" in result.output
    assert "Finalization status: finalized" in result.output
    assert "invalid: 1, rejected: 0" in result.output
    assert "finalized with invalid/rejected records" in result.output
    run_match = re.search(r"Run ID: ([0-9a-f-]+)", result.output)
    assert run_match is not None
    repository = IngestionRepository(session_factory)
    run = repository.get_run(uuid.UUID(run_match.group(1)))
    assert run is not None
    assert run.run_status == "finalized"
    assert _file_state(tmp_path) == before


def test_integration_database_is_isolated_from_configured_database(
    test_settings: DatabaseSettings,
) -> None:
    configured = DatabaseSettings.from_env()
    assert test_settings.database != configured.database
    assert test_settings.safe_target != configured.safe_target
    if not os.environ.get("MIZAN_TEST_DATABASE_URL", "").strip():
        assert test_settings.database == f"{configured.database}_test"
        assert test_settings.host == configured.host
        assert test_settings.port == configured.port
