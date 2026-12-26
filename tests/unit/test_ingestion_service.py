"""Unit tests for ingestion orchestration, preservation, and reporting."""

from __future__ import annotations

import csv
import hashlib
from decimal import Decimal
from pathlib import Path

import pytest

from mizan.infrastructure.ingestion import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    SCHEMA_BY_FILE,
    FileStatus,
    RecordStatus,
    codes,
    ingest_directory,
)
from mizan.infrastructure.ingestion.schemas import SOURCE_SCHEMAS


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


def _write_source(
    path: Path,
    schema,
    rows: list[dict[str, str]],
    *,
    header: tuple[str, ...] | None = None,
) -> bytes:
    fieldnames = schema.column_names if header is None else header
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fieldnames)
        for row in rows:
            writer.writerow([row.get(name, "") for name in fieldnames])
    return path.read_bytes()


def _write_valid_directory(root: Path) -> dict[str, bytes]:
    values = _valid_values()
    return {
        schema.file_name: _write_source(
            root / schema.file_name,
            schema,
            values[schema.file_name],
        )
        for schema in SOURCE_SCHEMAS
    }


@pytest.mark.unit
def test_valid_directory_passes_and_releases_typed_records(tmp_path: Path) -> None:
    original_bytes = _write_valid_directory(tmp_path)

    report = ingest_directory(tmp_path, snapshot_reference="snap-001")

    assert report.ok is True
    assert report.snapshot_reference == "snap-001"
    assert report.missing_expected_files == ()
    assert report.issues == ()
    assert report.summary.files_discovered == 5
    assert report.summary.recognized_files == 5
    assert report.summary.files_passed == 5
    assert report.summary.raw_records_preserved == 5
    assert report.summary.valid_records == 5
    assert report.summary.released_records == 5
    assert report.summary.invalid_records == 0
    assert report.summary.rejected_records == 0
    assert all(file_result.status is FileStatus.PASSED for file_result in report.files)
    assert all(record.is_released for record in report.records)
    assert all(record.raw_record.snapshot_reference == "snap-001" for record in report.records)
    assert any("not proven financially correct" in item for item in report.limitations)
    assert any("Persistence" in item for item in report.limitations)

    for file_result in report.files:
        assert file_result.preserved_content == original_bytes[file_result.file_name]
        assert (
            file_result.sha256 == hashlib.sha256(original_bytes[file_result.file_name]).hexdigest()
        )
        assert (tmp_path / file_result.file_name).read_bytes() == original_bytes[
            file_result.file_name
        ]

    orders = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    bank = next(
        file_result
        for file_result in report.files
        if file_result.file_name == BANK_TRANSACTIONS.file_name
    )
    settlements = next(
        file_result
        for file_result in report.files
        if file_result.file_name == GATEWAY_SETTLEMENTS.file_name
    )
    order_amount = orders.records[0].parsed_values["order_amount"]
    assert isinstance(order_amount, Decimal)
    assert order_amount == Decimal("100.00")
    assert settlements.records[0].parsed_values["line_detail_available"] is True
    assert bank.records[0].parsed_values["posting_date"].isoformat() == "2026-01-07"


@pytest.mark.unit
def test_invalid_records_are_preserved_and_other_records_are_released(
    tmp_path: Path,
) -> None:
    _write_valid_directory(tmp_path)
    rows = [
        _valid_values()[ORDERS.file_name][0],
        {
            **_valid_values()[ORDERS.file_name][0],
            "order_id": "ORD-2",
            "order_amount": "12O.50",
        },
        {
            **_valid_values()[ORDERS.file_name][0],
            "order_id": "ORD-3",
            "order_created_at": "2026-02-30T10:00:00Z",
        },
    ]
    original_bytes = _write_source(tmp_path / ORDERS.file_name, ORDERS, rows)

    report = ingest_directory(tmp_path)

    orders = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    assert orders.status is FileStatus.PASSED
    assert [record.status for record in orders.records] == [
        RecordStatus.VALID,
        RecordStatus.INVALID,
        RecordStatus.INVALID,
    ]
    assert orders.records[0].is_released is True
    assert orders.records[1].is_released is False
    assert orders.records[1].raw_record.values["order_amount"] == "12O.50"
    assert [issue.code for issue in orders.records[1].issues] == [codes.CODE_AMOUNT_INVALID]
    assert orders.records[1].issues[0].original_value == "12O.50"
    assert orders.records[1].raw_record.row_number == 3
    assert orders.records[1].raw_record.record_number == 2
    assert orders.records[1].reason is not None
    assert orders.records[2].issues[0].code == codes.CODE_TIMESTAMP_INVALID
    assert report.summary.valid_records == 5
    assert report.summary.invalid_records == 2
    assert report.summary.released_records == 5
    assert report.ok is False
    assert (tmp_path / ORDERS.file_name).read_bytes() == original_bytes


@pytest.mark.unit
def test_duplicate_rows_stay_valid_and_produce_observations(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    payment = _valid_values()[PAYMENTS.file_name][0]
    same_identifier_different_row = {
        **payment,
        "event_status": "declined",
        "event_amount": "99.00",
    }
    _write_source(
        tmp_path / PAYMENTS.file_name,
        PAYMENTS,
        [payment, dict(payment), same_identifier_different_row],
    )

    report = ingest_directory(tmp_path)

    payments = next(
        file_result for file_result in report.files if file_result.file_name == PAYMENTS.file_name
    )
    assert payments.status is FileStatus.PASSED
    assert len(payments.records) == 3
    assert all(record.status is RecordStatus.VALID for record in payments.records)
    assert all(record.is_released for record in payments.records)
    assert payments.records[1].observations[0].code == codes.CODE_DUPLICATE_ROW_OBSERVED
    assert payments.records[1].observations[0].related_row_number == 2
    assert payments.records[2].observations[0].code == codes.CODE_REPEATED_IDENTIFIER_OBSERVED
    assert payments.records[2].observations[0].field_name == "payment_id"
    assert report.summary.observations == 2
    assert report.summary.raw_records_preserved == 7
    assert report.ok is True


@pytest.mark.unit
def test_ingestion_does_not_validate_cross_file_relationships_or_arithmetic(
    tmp_path: Path,
) -> None:
    _write_valid_directory(tmp_path)
    payment = _valid_values()[PAYMENTS.file_name][0]
    payment["merchant_order_reference"] = "ORDER-DOES-NOT-EXIST"
    payment["gateway_reference"] = "AMBIGUOUS-GW"
    _write_source(tmp_path / PAYMENTS.file_name, PAYMENTS, [payment])

    line = _valid_values()[GATEWAY_SETTLEMENT_LINES.file_name][0]
    line["settlement_batch_id"] = "BATCH-DOES-NOT-EXIST"
    line["gateway_reference"] = "UNKNOWN-GW"
    _write_source(tmp_path / GATEWAY_SETTLEMENT_LINES.file_name, GATEWAY_SETTLEMENT_LINES, [line])

    settlement = _valid_values()[GATEWAY_SETTLEMENTS.file_name][0]
    settlement["net_payout"] = "999.99"
    _write_source(
        tmp_path / GATEWAY_SETTLEMENTS.file_name,
        GATEWAY_SETTLEMENTS,
        [settlement],
    )

    report = ingest_directory(tmp_path)

    assert report.ok is True
    assert all(record.status is RecordStatus.VALID for record in report.records)
    assert all(file_result.status is FileStatus.PASSED for file_result in report.files)


@pytest.mark.unit
def test_header_failure_rejects_extracted_rows_and_preserves_raw_cells(
    tmp_path: Path,
) -> None:
    _write_valid_directory(tmp_path)
    row = _valid_values()[ORDERS.file_name][0]
    original_bytes = _write_source(
        tmp_path / ORDERS.file_name,
        ORDERS,
        [row],
        header=ORDERS.column_names[:-1],
    )

    report = ingest_directory(tmp_path)

    orders = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    assert orders.status is FileStatus.FAILED
    assert [issue.code for issue in orders.issues] == [codes.CODE_HEADER_MISSING_COLUMNS]
    assert len(orders.records) == 1
    record = orders.records[0]
    assert record.status is RecordStatus.REJECTED
    assert record.is_released is False
    assert record.parsed_values == {}
    assert record.raw_record.cells == (
        "ORD-1",
        "NS-REF-1",
        "2026-01-05T10:00:00Z",
        "confirmed",
        "100.00",
    )
    assert record.blocking_file_issue_codes == (codes.CODE_HEADER_MISSING_COLUMNS,)
    assert record.reason is not None
    assert orders.preserved_content == original_bytes
    assert report.ok is False


@pytest.mark.unit
def test_malformed_csv_blocks_release_of_previously_extracted_rows(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    row = _valid_values()[ORDERS.file_name][0]
    header = ",".join(ORDERS.column_names)
    cells = ",".join(row[name] for name in ORDERS.column_names)
    original = f'{header}\n{cells}\n"unterminated,row\n'.encode()
    (tmp_path / ORDERS.file_name).write_bytes(original)

    report = ingest_directory(tmp_path)

    orders = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    assert orders.status is FileStatus.FAILED
    assert [issue.code for issue in orders.issues] == [codes.CODE_CSV_MALFORMED]
    assert orders.preserved_content == original
    assert len(orders.records) == 1
    assert orders.records[0].raw_record.values["order_id"] == "ORD-1"
    assert orders.records[0].status is RecordStatus.REJECTED
    assert orders.records[0].blocking_file_issue_codes == (codes.CODE_CSV_MALFORMED,)
    assert report.summary.rejected_records == 1
    assert report.summary.valid_records == 4
    assert report.ok is False


@pytest.mark.unit
def test_invalid_encoding_preserves_bytes_with_zero_raw_records(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    original = b"order_id,order_reference\n\xff,2\n"
    (tmp_path / ORDERS.file_name).write_bytes(original)

    report = ingest_directory(tmp_path)

    orders = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    assert orders.status is FileStatus.FAILED
    assert orders.preserved_content == original
    assert orders.records == ()
    assert [issue.code for issue in orders.issues] == [codes.CODE_FILE_ENCODING_INVALID]
    assert report.summary.valid_records == 4
    assert report.ok is False


@pytest.mark.unit
def test_unsupported_file_is_reported_with_preserved_content(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    original = b"unexpected,file\n1,2\n"
    (tmp_path / "extra.csv").write_bytes(original)

    report = ingest_directory(tmp_path)

    extra = next(
        file_result for file_result in report.files if file_result.file_name == "extra.csv"
    )
    assert extra.status is FileStatus.FAILED
    assert extra.schema is None
    assert extra.source_category is None
    assert extra.preserved_content == original
    assert extra.records == ()
    assert extra.issues[0].code == codes.CODE_UNSUPPORTED_FILE
    assert report.summary.unsupported_files == 1
    assert report.summary.valid_records == 5
    assert report.ok is False


@pytest.mark.unit
def test_empty_file_fails_and_is_not_treated_as_empty_valid(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    (tmp_path / BANK_TRANSACTIONS.file_name).write_bytes(b"")

    report = ingest_directory(tmp_path)

    bank = next(
        file_result
        for file_result in report.files
        if file_result.file_name == BANK_TRANSACTIONS.file_name
    )
    assert bank.status is FileStatus.FAILED
    assert bank.content_preserved is True
    assert bank.preserved_content == b""
    assert bank.records == ()
    assert [issue.code for issue in bank.issues] == [codes.CODE_FILE_EMPTY]
    assert report.ok is False


@pytest.mark.unit
def test_missing_required_file_is_reported_and_optional_lines_can_be_absent(
    tmp_path: Path,
) -> None:
    _write_valid_directory(tmp_path)
    (tmp_path / GATEWAY_SETTLEMENT_LINES.file_name).unlink()

    without_optional = ingest_directory(tmp_path)
    assert without_optional.ok is True
    assert without_optional.missing_expected_files == ()
    assert without_optional.summary.files_discovered == 4

    (tmp_path / BANK_TRANSACTIONS.file_name).unlink()
    with_missing_required = ingest_directory(tmp_path)

    assert with_missing_required.missing_expected_files == (BANK_TRANSACTIONS.file_name,)
    assert [issue.code for issue in with_missing_required.issues] == [
        codes.CODE_MISSING_EXPECTED_FILE
    ]
    assert with_missing_required.ok is False


@pytest.mark.unit
def test_header_only_settlement_lines_file_is_valid_and_empty(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    _write_source(tmp_path / GATEWAY_SETTLEMENT_LINES.file_name, GATEWAY_SETTLEMENT_LINES, [])

    report = ingest_directory(tmp_path)

    lines = next(
        file_result
        for file_result in report.files
        if file_result.file_name == GATEWAY_SETTLEMENT_LINES.file_name
    )
    assert lines.status is FileStatus.PASSED
    assert lines.records == ()
    assert report.ok is True


@pytest.mark.unit
def test_row_shape_mismatch_and_blank_row_are_invalid(tmp_path: Path) -> None:
    _write_valid_directory(tmp_path)
    row = _valid_values()[ORDERS.file_name][0]
    header = ORDERS.column_names
    with (tmp_path / ORDERS.file_name).open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerow([row[name] for name in header])
        writer.writerow([row["order_id"], "too-short"])
        writer.writerow([])

    report = ingest_directory(tmp_path)

    orders = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    assert orders.status is FileStatus.PASSED
    assert [record.status for record in orders.records] == [
        RecordStatus.VALID,
        RecordStatus.INVALID,
        RecordStatus.INVALID,
    ]
    assert [issue.code for issue in orders.records[1].issues] == [
        codes.CODE_ROW_COLUMN_COUNT_MISMATCH
    ]
    assert [issue.code for issue in orders.records[2].issues] == [codes.CODE_ROW_EMPTY]
    assert orders.records[1].raw_record.cells == ("ORD-1", "too-short")
    assert orders.records[2].raw_record.cells == ()


@pytest.mark.unit
def test_ingestion_does_not_change_source_file_content_or_mtime(tmp_path: Path) -> None:
    original_bytes = _write_valid_directory(tmp_path)
    before = {
        path.name: (path.stat().st_mtime_ns, path.read_bytes()) for path in tmp_path.iterdir()
    }

    ingest_directory(tmp_path)

    after = {path.name: (path.stat().st_mtime_ns, path.read_bytes()) for path in tmp_path.iterdir()}
    assert after == before
    assert {name: content for name, (_, content) in after.items()} == original_bytes


@pytest.mark.unit
def test_ingest_missing_directory_returns_structured_failure(tmp_path: Path) -> None:
    report = ingest_directory(tmp_path / "missing", snapshot_reference="snap")

    assert report.files == ()
    assert report.snapshot_reference == "snap"
    assert len(report.issues) == 1
    assert report.issues[0].code == codes.CODE_SOURCE_DIRECTORY_NOT_FOUND
    assert report.ok is False


@pytest.mark.unit
def test_all_declared_file_names_have_a_schema() -> None:
    assert set(SCHEMA_BY_FILE) == {
        ORDERS.file_name,
        PAYMENTS.file_name,
        GATEWAY_SETTLEMENTS.file_name,
        GATEWAY_SETTLEMENT_LINES.file_name,
        BANK_TRANSACTIONS.file_name,
    }
