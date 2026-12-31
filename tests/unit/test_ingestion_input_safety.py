"""Verification of approved CSV input-safety behavior.

These tests cover the structural obligations that cell content is data and that
a supplied file name is not followed as a filesystem path.
"""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import pytest

from mizan.infrastructure.ingestion import (
    ORDERS,
    SOURCE_SCHEMAS,
    FileStatus,
    RecordStatus,
    codes,
    discover_source_files,
    ingest_directory,
    read_source_csv,
)

pytestmark = pytest.mark.unit

_FORMULA_VALUES = (
    "=SUM(A1:A2)",
    "+1+1",
    "-1+1",
    "@SUM(A1:A2)",
    "=1+1",
    "+CMD|' /C calc'!A0",
    "-2+3",
    '=HYPERLINK("http://example.invalid")',
)
_INJECTION_VALUES = (
    "'; DROP TABLE source_file;--",
    "{{7*7}}",
    'he said "hi"',
    'quoted \\"value\\"',
    "shell;|&<>$()",
)
_CRAFTED_FILE_NAMES = (
    "..orders.csv",
    r"..\..\outside.csv",
    r"..\outside\should-not-escape.csv",
    "orders.csv.bak..",
)


def _valid_values() -> dict[str, list[dict[str, str]]]:
    return {
        "orders.csv": [
            {
                "order_id": "ORD-1",
                "order_reference": "NS-REF-1",
                "order_created_at": "2026-01-05T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "100.00",
                "currency": "EGP",
            }
        ],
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


def _write_source(path: Path, schema, rows: list[dict[str, str]]) -> bytes:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(schema.column_names)
        for row in rows:
            writer.writerow([row.get(name, "") for name in schema.column_names])
    return path.read_bytes()


def _write_valid_directory(root: Path) -> dict[str, bytes]:
    values = _valid_values()
    written: dict[str, bytes] = {}
    for schema in SOURCE_SCHEMAS:
        written[schema.file_name] = _write_source(
            root / schema.file_name,
            schema,
            values[schema.file_name],
        )
    return written


def _orders_with(order_id: str, order_reference: str, order_amount: str = "100.00"):
    return [
        {
            "order_id": order_id,
            "order_reference": order_reference,
            "order_created_at": "2026-01-05T10:00:00Z",
            "order_status": "confirmed",
            "order_amount": order_amount,
            "currency": "EGP",
        }
    ]


@pytest.mark.parametrize("formula", _FORMULA_VALUES)
def test_formula_leading_cell_is_preserved_as_text(tmp_path: Path, formula: str) -> None:
    path = tmp_path / "orders.csv"
    original = _write_source(path, ORDERS, _orders_with(formula, "NS-REF-1"))

    result = read_source_csv(path)

    assert result.content == original
    assert result.rows[0].cells[0] == formula
    assert path.read_bytes() == original


@pytest.mark.parametrize("payload", (*_FORMULA_VALUES, *_INJECTION_VALUES))
def test_ingestion_treats_command_like_cells_as_data(tmp_path: Path, payload: str) -> None:
    originals = _write_valid_directory(tmp_path)
    originals["orders.csv"] = _write_source(
        tmp_path / "orders.csv",
        ORDERS,
        _orders_with(payload, payload),
    )
    before = {path.name: path.read_bytes() for path in tmp_path.iterdir()}

    report = ingest_directory(tmp_path)
    orders = next(
        file_result for file_result in report.files if file_result.file_name == "orders.csv"
    )
    record = orders.records[0]

    assert orders.status is FileStatus.PASSED
    assert record.status is RecordStatus.VALID
    assert record.raw_record.values["order_id"] == payload
    assert record.raw_record.values["order_reference"] == payload
    assert record.parsed_values["order_id"] == payload
    assert record.parsed_values["order_amount"] == Decimal("100.00")
    assert {path.name: path.read_bytes() for path in tmp_path.iterdir()} == before
    assert originals["orders.csv"] == (tmp_path / "orders.csv").read_bytes()


def test_quoted_formula_and_escaped_quotes_remain_cell_text(tmp_path: Path) -> None:
    path = tmp_path / "orders.csv"
    original = (
        b"order_id,order_reference,order_created_at,order_status,order_amount,currency\n"
        b'"=SUM(A1:A2)","he said ""hi""",2026-01-05T10:00:00Z,confirmed,100.00,EGP\n'
    )
    path.write_bytes(original)

    result = read_source_csv(path)
    report_root = tmp_path / "source"
    report_root.mkdir()
    _write_valid_directory(report_root)
    (report_root / "orders.csv").write_bytes(original)
    report = ingest_directory(report_root)
    orders = next(
        file_result for file_result in report.files if file_result.file_name == "orders.csv"
    )

    assert result.content == original
    assert result.rows[0].cells[0] == "=SUM(A1:A2)"
    assert result.rows[0].cells[1] == 'he said "hi"'
    assert orders.records[0].raw_record.values["order_id"] == "=SUM(A1:A2)"
    assert orders.records[0].raw_record.values["order_reference"] == 'he said "hi"'
    assert path.read_bytes() == original
    assert (report_root / "orders.csv").read_bytes() == original


def test_command_substitution_cells_are_not_executed(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    sentinel = tmp_path / "command-must-not-run"
    _write_valid_directory(source)
    payloads = (
        f"$(touch {sentinel})",
        f"`touch {sentinel}`",
        f"; touch {sentinel}",
        f"| touch {sentinel}",
    )
    _write_source(
        source / "orders.csv",
        ORDERS,
        [_orders_with(payload, payload)[0] for payload in payloads],
    )
    before_names = {path.name for path in tmp_path.iterdir()}

    report = ingest_directory(source)
    orders = next(
        file_result for file_result in report.files if file_result.file_name == "orders.csv"
    )

    assert sentinel.exists() is False
    assert {path.name for path in tmp_path.iterdir()} == before_names
    assert [record.raw_record.values["order_id"] for record in orders.records] == list(payloads)
    assert all(record.status is RecordStatus.VALID for record in orders.records)


def test_formula_leading_amount_is_not_evaluated(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    formula_amount = "=100.00"
    _write_source(
        tmp_path / "orders.csv",
        ORDERS,
        _orders_with("ORD-1", "NS-REF-1", order_amount=formula_amount),
    )

    report = ingest_directory(tmp_path)
    orders = next(
        file_result for file_result in report.files if file_result.file_name == "orders.csv"
    )
    record = orders.records[0]
    amount_issues = [issue for issue in record.issues if issue.field_name == "order_amount"]

    assert record.status is RecordStatus.INVALID
    assert record.raw_record.values["order_amount"] == formula_amount
    assert "order_amount" not in record.parsed_values
    assert amount_issues
    assert amount_issues[0].code == codes.CODE_AMOUNT_INVALID
    assert amount_issues[0].original_value == formula_amount


@pytest.mark.parametrize("crafted_name", _CRAFTED_FILE_NAMES)
def test_crafted_file_name_is_stored_as_declared_content(
    tmp_path: Path,
    crafted_name: str,
) -> None:
    source = tmp_path / "source"
    outside = tmp_path / "outside"
    source.mkdir()
    outside.mkdir()
    originals = _write_valid_directory(source)
    crafted_path = source / crafted_name
    crafted_bytes = b"not-a-supported-source\n"
    crafted_path.write_bytes(crafted_bytes)
    sentinel = outside / "should-not-be-written.txt"
    sentinel.write_text("untouched", encoding="utf-8")
    outside_before = {path.name: path.read_bytes() for path in outside.iterdir()}
    parent_before = {path.name for path in tmp_path.iterdir()}

    discovery = discover_source_files(source)
    crafted = next(entry for entry in discovery.files if entry.file_name == crafted_name)
    report = ingest_directory(source)
    ingested = next(
        file_result for file_result in report.files if file_result.file_name == crafted_name
    )
    unsupported_issues = [
        issue for issue in ingested.issues if issue.code == codes.CODE_UNSUPPORTED_FILE
    ]

    assert crafted.path == crafted_path
    assert crafted.path.parent == source
    assert crafted.path.resolve().is_relative_to(source.resolve())
    assert crafted.schema is None
    assert ingested.file_name == crafted_name
    assert ingested.preserved_content == crafted_bytes
    assert ingested.path == crafted_path
    assert ingested.path.resolve().is_relative_to(source.resolve())
    assert unsupported_issues
    assert unsupported_issues[0].file_name == crafted_name
    assert crafted_name in unsupported_issues[0].message
    assert str(crafted.path.resolve()) not in unsupported_issues[0].message
    assert str(source.resolve()) not in unsupported_issues[0].message
    assert sentinel.read_text(encoding="utf-8") == "untouched"
    assert {path.name: path.read_bytes() for path in outside.iterdir()} == outside_before
    assert list(outside.iterdir()) == [sentinel]
    assert {path.name for path in tmp_path.iterdir()} == parent_before
    for file_name, content in originals.items():
        assert (source / file_name).read_bytes() == content
    assert crafted_path.read_bytes() == crafted_bytes
    assert crafted_path.parent == source
