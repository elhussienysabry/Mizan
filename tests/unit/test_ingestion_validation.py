"""Unit tests for schema, field, and record validation."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from types import MappingProxyType

import pytest

from mizan.infrastructure.ingestion import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    UNAVAILABLE_VALUE,
    ProcessingStage,
    RawRecord,
    codes,
    parse_field_value,
    validate_header,
    validate_record,
)


def _field(schema, name: str):
    return next(field for field in schema.fields if field.name == name)


def _raw_order(values: dict[str, str], cells: tuple[str, ...] | None = None) -> RawRecord:
    ordered_cells = tuple(values.get(name, "") for name in ORDERS.column_names)
    return RawRecord(
        file_name=ORDERS.file_name,
        source_category=ORDERS.source_category,
        snapshot_reference="snap-1",
        row_number=2,
        record_number=1,
        header=ORDERS.column_names,
        cells=ordered_cells if cells is None else cells,
        values=MappingProxyType(values),
    )


def _valid_order_values() -> dict[str, str]:
    return {
        "order_id": "ORD-1",
        "order_reference": "NS-REF-1",
        "order_created_at": "2026-01-05T10:00:00Z",
        "order_status": "confirmed",
        "order_amount": "100.00",
        "currency": "EGP",
    }


@pytest.mark.unit
@pytest.mark.parametrize("raw", ("12.50", "12.3456", "-3.00", "0", "+7"))
def test_amounts_parse_as_exact_decimals_without_rounding_or_bounds(raw: str) -> None:
    value, issue = parse_field_value(
        _field(ORDERS, "order_amount"),
        raw,
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )

    assert issue is None
    assert isinstance(value, Decimal)
    assert value == Decimal(raw)


@pytest.mark.unit
@pytest.mark.parametrize("raw", ("12O.50", "NaN", "Infinity", "1e3", "1,000.00", " 12.50"))
def test_malformed_amounts_are_invalid_and_keep_original_value(raw: str) -> None:
    value, issue = parse_field_value(
        _field(ORDERS, "order_amount"),
        raw,
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )

    assert value is None
    assert issue is not None
    assert issue.code == codes.CODE_AMOUNT_INVALID
    assert issue.original_value == raw
    assert issue.field_name == "order_amount"
    assert issue.stage is ProcessingStage.RECORD_VALIDATION


@pytest.mark.unit
def test_currency_is_strictly_egp() -> None:
    field = _field(ORDERS, "currency")
    for raw in ("USD", "egp", " EGP ", "EUR"):
        value, issue = parse_field_value(
            field,
            raw,
            file_name=ORDERS.file_name,
            row_number=2,
            record_number=1,
        )
        assert value is None
        assert issue is not None
        assert issue.code == codes.CODE_CURRENCY_INVALID
        assert issue.original_value == raw

    value, issue = parse_field_value(
        field,
        "EGP",
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )
    assert value == "EGP"
    assert issue is None


@pytest.mark.unit
def test_dates_and_timestamps_are_distinct_and_strict() -> None:
    date_field = _field(BANK_TRANSACTIONS, "posting_date")
    timestamp_field = _field(ORDERS, "order_created_at")

    parsed_date, issue = parse_field_value(
        date_field,
        "2026-01-07",
        file_name=BANK_TRANSACTIONS.file_name,
        row_number=2,
        record_number=1,
    )
    assert issue is None
    assert parsed_date == date(2026, 1, 7)
    assert type(parsed_date) is date

    parsed_timestamp, issue = parse_field_value(
        timestamp_field,
        "2026-01-07T08:30:15Z",
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )
    assert issue is None
    assert parsed_timestamp == datetime(2026, 1, 7, 8, 30, 15, tzinfo=UTC)

    for raw in ("2026-02-30", "2026-1-7", "20260107", "2026-01-07T00:00:00Z"):
        value, issue = parse_field_value(
            date_field,
            raw,
            file_name=BANK_TRANSACTIONS.file_name,
            row_number=2,
            record_number=1,
        )
        assert value is None
        assert issue is not None
        assert issue.code == codes.CODE_DATE_INVALID

    for raw in (
        "2026-13-45T99:00:00Z",
        "2026-01-07T08:30:15",
        "2026-01-07T08:30:15+00:00",
        "2026-01-07",
    ):
        value, issue = parse_field_value(
            timestamp_field,
            raw,
            file_name=ORDERS.file_name,
            row_number=2,
            record_number=1,
        )
        assert value is None
        assert issue is not None
        assert issue.code == codes.CODE_TIMESTAMP_INVALID


@pytest.mark.unit
def test_enum_and_boolean_fields_use_declared_values() -> None:
    status_field = _field(ORDERS, "order_status")
    value, issue = parse_field_value(
        status_field,
        "confirmed",
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )
    assert value == "confirmed"
    assert issue is None

    value, issue = parse_field_value(
        status_field,
        "mystery",
        file_name=ORDERS.file_name,
        row_number=2,
        record_number=1,
    )
    assert value is None
    assert issue is not None
    assert issue.code == codes.CODE_VALUE_NOT_ALLOWED

    boolean_field = _field(GATEWAY_SETTLEMENTS, "line_detail_available")
    true_value, true_issue = parse_field_value(
        boolean_field,
        "true",
        file_name="gateway_settlements.csv",
        row_number=2,
        record_number=1,
    )
    false_value, false_issue = parse_field_value(
        boolean_field,
        "false",
        file_name="gateway_settlements.csv",
        row_number=2,
        record_number=1,
    )
    invalid_value, invalid_issue = parse_field_value(
        boolean_field,
        "yes",
        file_name="gateway_settlements.csv",
        row_number=2,
        record_number=1,
    )
    assert (true_value, true_issue) == (True, None)
    assert (false_value, false_issue) == (False, None)
    assert invalid_value is None
    assert invalid_issue is not None
    assert invalid_issue.code == codes.CODE_BOOLEAN_INVALID


@pytest.mark.unit
def test_required_fields_reject_empty_and_unavailable_marker() -> None:
    field = _field(PAYMENTS, "gateway_reference")
    for raw in ("", "   ", "[UNAVAILABLE]"):
        value, issue = parse_field_value(
            field,
            raw,
            file_name=PAYMENTS.file_name,
            row_number=2,
            record_number=1,
        )
        assert value is None
        assert issue is not None
        assert issue.code == codes.CODE_REQUIRED_FIELD_MISSING
        assert issue.original_value == raw


@pytest.mark.unit
def test_optional_fields_mark_absence_unavailable_and_validate_when_present() -> None:
    optional = _field(BANK_TRANSACTIONS, "value_date")
    for raw in ("", "   ", "[UNAVAILABLE]"):
        value, issue = parse_field_value(
            optional,
            raw,
            file_name=BANK_TRANSACTIONS.file_name,
            row_number=2,
            record_number=1,
        )
        assert value is UNAVAILABLE_VALUE
        assert issue is None

    value, issue = parse_field_value(
        optional,
        "2026-02-30",
        file_name=BANK_TRANSACTIONS.file_name,
        row_number=2,
        record_number=1,
    )
    assert value is None
    assert issue is not None
    assert issue.code == codes.CODE_DATE_INVALID


@pytest.mark.unit
def test_validate_record_parses_valid_order_into_typed_values() -> None:
    validation = validate_record(ORDERS, _raw_order(_valid_order_values()))

    assert validation.issues == ()
    assert validation.parsed_values["order_id"] == "ORD-1"
    assert validation.parsed_values["order_amount"] == Decimal("100.00")
    assert isinstance(validation.parsed_values["order_amount"], Decimal)
    assert validation.parsed_values["order_created_at"] == datetime(
        2026, 1, 5, 10, 0, 0, tzinfo=UTC
    )


@pytest.mark.unit
def test_validate_record_keeps_failure_context_and_valid_fields() -> None:
    values = _valid_order_values()
    values["order_amount"] = "12O.50"
    validation = validate_record(ORDERS, _raw_order(values))

    assert len(validation.issues) == 1
    issue = validation.issues[0]
    assert issue.code == codes.CODE_AMOUNT_INVALID
    assert issue.original_value == "12O.50"
    assert issue.row_number == 2
    assert issue.record_number == 1
    assert "order_amount" not in validation.parsed_values
    assert validation.parsed_values["order_id"] == "ORD-1"


@pytest.mark.unit
def test_validate_record_detects_empty_and_wrong_width_rows() -> None:
    blank = validate_record(
        ORDERS,
        _raw_order({}, cells=()),
    )
    assert [issue.code for issue in blank.issues] == [codes.CODE_ROW_EMPTY]

    short = validate_record(
        ORDERS,
        _raw_order(_valid_order_values(), cells=("ORD-1", "NS-REF-1")),
    )
    assert [issue.code for issue in short.issues] == [codes.CODE_ROW_COLUMN_COUNT_MISMATCH]
    assert short.issues[0].original_value == "ORD-1,NS-REF-1"


@pytest.mark.unit
def test_header_validation_accepts_exact_header_and_reports_variants() -> None:
    assert validate_header(ORDERS, ORDERS.column_names, file_name=ORDERS.file_name) == ()

    swapped = (ORDERS.column_names[1], ORDERS.column_names[0], *ORDERS.column_names[2:])
    codes_for_swapped = [
        issue.code for issue in validate_header(ORDERS, swapped, file_name=ORDERS.file_name)
    ]
    assert codes_for_swapped == [codes.CODE_HEADER_COLUMN_ORDER_MISMATCH]

    missing = ORDERS.column_names[:-1]
    missing_issues = validate_header(ORDERS, missing, file_name=ORDERS.file_name)
    assert [issue.code for issue in missing_issues] == [codes.CODE_HEADER_MISSING_COLUMNS]

    extra = (*ORDERS.column_names, "extra")
    extra_issues = validate_header(ORDERS, extra, file_name=ORDERS.file_name)
    assert [issue.code for issue in extra_issues] == [codes.CODE_HEADER_UNEXPECTED_COLUMNS]

    duplicate = (
        "order_id",
        "order_id",
        "order_created_at",
        "order_status",
        "order_amount",
        "currency",
    )
    duplicate_issues = validate_header(ORDERS, duplicate, file_name=ORDERS.file_name)
    duplicate_codes = {issue.code for issue in duplicate_issues}
    assert codes.CODE_HEADER_DUPLICATE_COLUMNS in duplicate_codes
    assert codes.CODE_HEADER_MISSING_COLUMNS in duplicate_codes

    blank_issues = validate_header(ORDERS, ("", ""), file_name=ORDERS.file_name)
    assert [issue.code for issue in blank_issues] == [codes.CODE_HEADER_MISSING]
