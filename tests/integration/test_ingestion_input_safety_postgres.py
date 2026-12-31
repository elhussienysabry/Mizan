"""PostgreSQL verification that input-safety metadata and cells persist unchanged."""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from mizan.application.use_cases import IngestDirectoryRequest, IngestDirectoryUseCase
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.schemas import ORDERS, SOURCE_SCHEMAS

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
_FORMULA = "=SUM(A1:A2)"
_PLUS_FORMULA = "+1+1"
_CRAFTED_NAME = r"..\..\outside.csv"
_INVALID_AMOUNT = "=100.00"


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


def _write_source(path: Path, schema, rows: list[dict[str, str]]) -> bytes:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(schema.column_names)
        for row in rows:
            writer.writerow([row.get(name, "") for name in schema.column_names])
    return path.read_bytes()


def _companion_rows() -> dict[str, list[dict[str, str]]]:
    return {
        "payments.csv": [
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
        "gateway_settlements.csv": [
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
        "gateway_settlement_lines.csv": [
            {
                "settlement_line_id": "LINE-1",
                "settlement_batch_id": "SET-1",
                "gateway_reference": "GW-1",
                "line_type": "capture",
                "line_amount": "100.00",
                "currency": "EGP",
            }
        ],
        "bank_transactions.csv": [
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


def _write_directory(root: Path) -> dict[str, bytes]:
    rows = {
        "orders.csv": [
            {
                "order_id": _FORMULA,
                "order_reference": _PLUS_FORMULA,
                "order_created_at": "2026-01-05T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "100.00",
                "currency": "EGP",
            },
            {
                "order_id": "ORD-2",
                "order_reference": "NS-REF-2",
                "order_created_at": "2026-01-05T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": _INVALID_AMOUNT,
                "currency": "EGP",
            },
        ],
        **_companion_rows(),
    }
    written: dict[str, bytes] = {}
    for schema in SOURCE_SCHEMAS:
        written[schema.file_name] = _write_source(
            root / schema.file_name,
            schema,
            rows[schema.file_name],
        )
    return written


def _assert_isolated_test_database(
    prepared_database: DatabaseSettings,
    session_factory,
) -> None:
    configured = DatabaseSettings.from_env()
    assert not (
        prepared_database.host == configured.host
        and prepared_database.port == configured.port
        and prepared_database.database == configured.database
    )
    assert prepared_database.database != configured.database
    with session_factory() as session:
        current_database, server_port = session.execute(
            text("SELECT current_database(), inet_server_port()")
        ).one()
    assert current_database == prepared_database.database
    assert server_port == prepared_database.port


def test_persisted_input_safety_evidence_keeps_original_content_and_counts(
    session_factory,
    prepared_database: DatabaseSettings,
    tmp_path: Path,
) -> None:
    _assert_isolated_test_database(prepared_database, session_factory)
    source = tmp_path / "source"
    outside = tmp_path / "outside"
    source.mkdir()
    outside.mkdir()
    originals = _write_directory(source)
    crafted_bytes = b"not-a-supported-source\n"
    crafted_path = source / _CRAFTED_NAME
    crafted_path.write_bytes(crafted_bytes)
    sentinel = outside / "should-not-be-written.txt"
    sentinel.write_text("untouched", encoding="utf-8")

    result = IngestDirectoryUseCase(session_factory=session_factory).execute(
        IngestDirectoryRequest(source_directory=source)
    )
    repository = IngestionRepository(session_factory)
    snapshot = repository.get_snapshot(result.snapshot_id)
    reread = IngestionRepository(session_factory).get_snapshot(result.snapshot_id)
    assert snapshot is not None
    assert reread is not None
    orders_file = next(
        item for item in snapshot.files if item.supplied_file_name == ORDERS.file_name
    )
    crafted_file = next(item for item in snapshot.files if item.supplied_file_name == _CRAFTED_NAME)
    validation_results = repository.list_validation_results(result.run_id)
    conditions = repository.list_technical_conditions(result.run_id)

    with session_factory() as session:
        stored_file_count = session.scalar(text("SELECT count(*) FROM source_file"))
        stored_record_count = session.scalar(text("SELECT count(*) FROM raw_source_record"))
        stored_names = tuple(
            session.scalars(text("SELECT supplied_file_name FROM source_file ORDER BY 1"))
        )

    record_outcomes = [item.outcome for item in validation_results if item.subject_kind == "record"]

    assert result.finalized is True
    assert result.files_discovered == 6
    assert result.recognized_files == 5
    assert result.unsupported_files == 1
    assert result.raw_records_preserved == 6
    assert result.valid_records == 5
    assert result.invalid_records == 1
    assert result.rejected_records == 0
    assert orders_file.file_content == originals["orders.csv"]
    assert orders_file.records[0].cells[0] == _FORMULA
    assert orders_file.records[0].cells[1] == _PLUS_FORMULA
    assert orders_file.records[1].cells[4] == _INVALID_AMOUNT
    assert len(orders_file.records) == 2
    assert crafted_file.supplied_file_name == _CRAFTED_NAME
    assert crafted_file.file_content == crafted_bytes
    assert crafted_file.source_category is None
    assert crafted_file.records == ()
    assert reread.files == snapshot.files
    assert stored_file_count == 6
    assert stored_record_count == 6
    assert _CRAFTED_NAME in stored_names
    assert ORDERS.file_name in stored_names
    assert record_outcomes.count("valid") == 5
    assert record_outcomes.count("invalid") == 1
    assert any(
        condition.code == "amount_invalid" and condition.original_value == _INVALID_AMOUNT
        for condition in conditions
    )
    assert any(
        condition.code == "unsupported_file" and condition.file_name_context == _CRAFTED_NAME
        for condition in conditions
    )
    assert sentinel.read_text(encoding="utf-8") == "untouched"
    assert list(outside.iterdir()) == [sentinel]
    assert crafted_path.read_bytes() == crafted_bytes
    assert (source / "orders.csv").read_bytes() == originals["orders.csv"]
