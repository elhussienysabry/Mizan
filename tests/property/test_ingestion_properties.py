"""Property checks for exact decimals and ingestion row accounting."""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from mizan.infrastructure.ingestion import (
    ORDERS,
    SOURCE_SCHEMAS,
    FileStatus,
    RecordStatus,
    codes,
    ingest_directory,
    parse_field_value,
)

pytestmark = pytest.mark.property

_DECIMAL_TEXT = st.from_regex(r"^[+-]?\d{1,12}(?:\.\d{1,8})?$", fullmatch=True)
_INVALID_AMOUNT_TEXT = st.sampled_from(
    (
        "not-a-decimal",
        "1e3",
        "NaN",
        "Infinity",
        "1,000.00",
        " 12.50",
        "12O.50",
        "=100.00",
        "+1+1",
    )
)
_ORDER_STATUSES = ("confirmed", "fulfilled", "cancelled")
_COMPANION_ROW_COUNT = 4
_P02_EDGE_AMOUNTS = (
    "0",
    "0.00",
    "-0",
    "-1.50",
    "100.00",
    "1.10",
    "+7",
    "999999999999.12345678",
)


def _write_source(
    path: Path,
    schema,
    rows: list[dict[str, str]],
    header: tuple[str, ...] | None = None,
) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(schema.column_names if header is None else header)
        for row in rows:
            writer.writerow([row.get(name, "") for name in schema.column_names])


def _valid_companion_rows() -> dict[str, list[dict[str, str]]]:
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


def _order_row(index: int, amount: str, status: str = "confirmed") -> dict[str, str]:
    return {
        "order_id": f"ORD-{index}",
        "order_reference": f"NS-REF-{index}",
        "order_created_at": "2026-01-05T10:00:00Z",
        "order_status": status,
        "order_amount": amount,
        "currency": "EGP",
    }


def _write_directory(
    root: Path,
    order_rows: list[dict[str, str]],
    *,
    orders_header: tuple[str, ...] | None = None,
) -> None:
    companions = _valid_companion_rows()
    for schema in SOURCE_SCHEMAS:
        if schema.file_name == ORDERS.file_name:
            _write_source(
                root / schema.file_name,
                schema,
                order_rows,
                header=orders_header,
            )
        else:
            _write_source(root / schema.file_name, schema, companions[schema.file_name])


def _orders_file(report):
    return next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )


def _assert_decimal_matches_supplied_text(parsed: object, amount: str) -> None:
    expected = Decimal(amount)
    assert isinstance(parsed, Decimal)
    assert parsed == expected
    assert parsed.as_tuple() == expected.as_tuple()
    if "." in amount:
        fraction = amount.split(".", 1)[1]
        assert parsed.as_tuple().exponent == -len(fraction)


def _assert_row_accounting(report, supplied_order_rows: int) -> None:
    orders = _orders_file(report)
    accounted = (
        len(orders.valid_records) + len(orders.invalid_records) + len(orders.rejected_records)
    )
    summary = report.summary
    unique_records = {
        (record.raw_record.file_name, record.raw_record.record_number) for record in report.records
    }

    assert len(orders.records) == supplied_order_rows
    assert accounted == supplied_order_rows
    assert [record.raw_record.record_number for record in orders.records] == list(
        range(1, supplied_order_rows + 1)
    )
    assert all(record.raw_record.cells for record in orders.records)
    assert summary.raw_records_preserved == len(report.records)
    assert (
        summary.valid_records + summary.invalid_records + summary.rejected_records
        == summary.raw_records_preserved
    )
    assert summary.raw_records_preserved == supplied_order_rows + _COMPANION_ROW_COUNT
    assert len(unique_records) == len(report.records)


@given(amount=_DECIMAL_TEXT)
def test_declared_decimal_text_round_trips_without_rounding(amount: str) -> None:
    parsed, issue = parse_field_value(
        ORDERS.field("order_amount"),
        amount,
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )

    assert issue is None
    _assert_decimal_matches_supplied_text(parsed, amount)


@pytest.mark.parametrize("amount", _P02_EDGE_AMOUNTS)
def test_documented_decimal_edge_amounts_keep_value_and_scale(amount: str) -> None:
    parsed, issue = parse_field_value(
        ORDERS.field("order_amount"),
        amount,
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )

    assert issue is None
    _assert_decimal_matches_supplied_text(parsed, amount)


@given(amount=_DECIMAL_TEXT)
def test_declared_decimal_text_survives_csv_write_and_ingest(
    tmp_path_factory: pytest.TempPathFactory,
    amount: str,
) -> None:
    root = tmp_path_factory.mktemp("decimal-round-trip")
    _write_directory(root, [_order_row(1, amount)])

    report = ingest_directory(root)
    orders = _orders_file(report)
    record = orders.records[0]

    assert orders.status is FileStatus.PASSED
    assert record.status is RecordStatus.VALID
    assert record.raw_record.values["order_amount"] == amount
    _assert_decimal_matches_supplied_text(record.parsed_values["order_amount"], amount)


@given(amount=_INVALID_AMOUNT_TEXT)
def test_invalid_decimal_text_is_classified_and_original_value_preserved(
    tmp_path_factory: pytest.TempPathFactory,
    amount: str,
) -> None:
    root = tmp_path_factory.mktemp("invalid-decimal")
    _write_directory(root, [_order_row(1, amount)])

    report = ingest_directory(root)
    record = _orders_file(report).records[0]
    amount_issues = [issue for issue in record.issues if issue.field_name == "order_amount"]

    assert record.status is RecordStatus.INVALID
    assert record.raw_record.values["order_amount"] == amount
    assert "order_amount" not in record.parsed_values
    assert amount_issues
    assert amount_issues[0].code == codes.CODE_AMOUNT_INVALID
    assert amount_issues[0].original_value == amount


@given(
    rows=st.lists(
        st.tuples(
            st.booleans(),
            _DECIMAL_TEXT,
            st.sampled_from(_ORDER_STATUSES),
        ),
        min_size=0,
        max_size=6,
    )
)
def test_accepted_invalid_and_rejected_rows_account_for_every_supplied_row(
    tmp_path_factory: pytest.TempPathFactory,
    rows: list[tuple[bool, str, str]],
) -> None:
    root = tmp_path_factory.mktemp("ingestion-property")
    order_rows: list[dict[str, str]] = []
    for index, (valid, amount, status) in enumerate(rows, start=1):
        order_rows.append(_order_row(index, amount if valid else "not-a-decimal", status))

    _write_directory(root, order_rows)
    report = ingest_directory(root)
    orders = _orders_file(report)

    _assert_row_accounting(report, len(order_rows))
    assert all(
        record.raw_record.values["order_id"] == f"ORD-{index}"
        for index, record in enumerate(orders.records, start=1)
    )
    assert all(
        record.status is RecordStatus.VALID and record.raw_record.values["order_amount"] == amount
        for record, (is_valid, amount, _) in zip(orders.records, rows, strict=True)
        if is_valid
    )
    assert all(
        record.status is RecordStatus.INVALID
        and record.raw_record.values["order_amount"] == "not-a-decimal"
        for record, (is_valid, _, _) in zip(orders.records, rows, strict=True)
        if not is_valid
    )


@given(
    rows=st.lists(
        st.tuples(_DECIMAL_TEXT, st.sampled_from(_ORDER_STATUSES)),
        min_size=1,
        max_size=5,
    )
)
def test_file_level_failure_rejects_and_preserves_every_extracted_row(
    tmp_path_factory: pytest.TempPathFactory,
    rows: list[tuple[str, str]],
) -> None:
    root = tmp_path_factory.mktemp("rejected-rows")
    order_rows = [
        _order_row(index, amount, status) for index, (amount, status) in enumerate(rows, start=1)
    ]
    _write_directory(root, order_rows, orders_header=ORDERS.column_names[:-1])

    report = ingest_directory(root)
    orders = _orders_file(report)

    _assert_row_accounting(report, len(order_rows))
    assert orders.status is FileStatus.FAILED
    assert all(record.status is RecordStatus.REJECTED for record in orders.records)
    assert all(record.is_released is False for record in orders.records)
    assert [record.raw_record.cells[0] for record in orders.records] == [
        row["order_id"] for row in order_rows
    ]
    assert [record.raw_record.cells[4] for record in orders.records] == [
        row["order_amount"] for row in order_rows
    ]


@given(copies=st.integers(min_value=2, max_value=5), amount=_DECIMAL_TEXT)
def test_duplicate_rows_are_counted_separately_and_not_removed(
    tmp_path_factory: pytest.TempPathFactory,
    copies: int,
    amount: str,
) -> None:
    root = tmp_path_factory.mktemp("duplicate-rows")
    repeated = _order_row(1, amount)
    order_rows = [dict(repeated) for _ in range(copies)]
    _write_directory(root, order_rows)

    report = ingest_directory(root)
    orders = _orders_file(report)
    duplicate_observations = [
        observation
        for record in orders.records
        for observation in record.observations
        if observation.code == codes.CODE_DUPLICATE_ROW_OBSERVED
    ]

    _assert_row_accounting(report, copies)
    assert all(record.status is RecordStatus.VALID for record in orders.records)
    assert all(record.raw_record.values["order_amount"] == amount for record in orders.records)
    assert len(duplicate_observations) == copies - 1
    assert report.summary.observations >= copies - 1


def test_header_only_orders_file_accounts_for_zero_supplied_rows(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    root = tmp_path_factory.mktemp("header-only")
    _write_directory(root, [])

    report = ingest_directory(root)
    orders = _orders_file(report)

    _assert_row_accounting(report, 0)
    assert orders.status is FileStatus.PASSED
    assert orders.records == ()
    assert report.ok is True


def test_malformed_csv_preserves_and_counts_rows_extracted_before_the_error(
    tmp_path_factory: pytest.TempPathFactory,
) -> None:
    root = tmp_path_factory.mktemp("malformed-csv")
    order_row = _order_row(1, "100.00")
    _write_directory(root, [order_row])
    header = ",".join(ORDERS.column_names)
    cells = ",".join(order_row[name] for name in ORDERS.column_names)
    original = f'{header}\n{cells}\n"unterminated,row\n'.encode()
    (root / ORDERS.file_name).write_bytes(original)

    report = ingest_directory(root)
    orders = _orders_file(report)

    _assert_row_accounting(report, 1)
    assert orders.status is FileStatus.FAILED
    assert orders.preserved_content == original
    assert len(orders.records) == 1
    assert orders.records[0].status is RecordStatus.REJECTED
    assert orders.records[0].raw_record.values["order_id"] == "ORD-1"
    assert orders.records[0].raw_record.values["order_amount"] == "100.00"
    assert report.ok is False
