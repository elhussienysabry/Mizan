"""Property checks for canonical consistency and money invariants."""

from __future__ import annotations

import csv
from decimal import Decimal
from pathlib import Path
from types import MappingProxyType

import pytest
from hypothesis import given
from hypothesis import strategies as st

from mizan.infrastructure.ingestion import (
    ORDERS,
    SOURCE_SCHEMAS,
    RawRecord,
    RecordResult,
    RecordStatus,
    codes,
    ingest_directory,
    validate_record,
)
from mizan.infrastructure.processing import (
    CanonicalOrder,
    CanonicalTransformationEngine,
    IneligibleRecordError,
    ResolvedMappingDefinition,
    TransformationOutcome,
    build_baseline_mapping_payload,
)

pytestmark = pytest.mark.property

_DECIMAL_TEXT = st.from_regex(r"^[+-]?\d{1,12}(?:\.\d{1,8})?$", fullmatch=True)
_ORDER_STATUSES = ("confirmed", "fulfilled", "cancelled")
_MISSING_AMOUNT_TEXT = st.sampled_from(("", " ", "[UNAVAILABLE]"))
_NON_EGP_CURRENCY = st.sampled_from(("USD", "EUR", "GBP", "usd", "EGPX", "JPY", ""))
_COMPANION_ROW_COUNT = 4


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


def _order_row(
    index: int,
    amount: str,
    *,
    status: str = "confirmed",
    currency: str = "EGP",
) -> dict[str, str]:
    return {
        "order_id": f"ORD-{index}",
        "order_reference": f"NS-REF-{index}",
        "order_created_at": "2026-01-05T10:00:00Z",
        "order_status": status,
        "order_amount": amount,
        "currency": currency,
    }


def _write_directory(root: Path, order_rows: list[dict[str, str]]) -> None:
    companions = _valid_companion_rows()
    for schema in SOURCE_SCHEMAS:
        if schema.file_name == ORDERS.file_name:
            _write_source(root / schema.file_name, schema, order_rows)
        else:
            _write_source(root / schema.file_name, schema, companions[schema.file_name])


def _orders_file(report):
    return next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )


def _raw_record(schema, values: dict[str, str], *, record_number: int = 1) -> RawRecord:
    header = schema.column_names
    cells = tuple(values.get(name, "") for name in header)
    return RawRecord(
        file_name=schema.file_name,
        source_category=schema.source_category,
        snapshot_reference="snap-property",
        row_number=record_number + 1,
        record_number=record_number,
        header=header,
        cells=cells,
        values=MappingProxyType(dict(zip(header, cells, strict=True))),
    )


def _validated_record(schema, values: dict[str, str], *, record_number: int = 1) -> RecordResult:
    raw_record = _raw_record(schema, values, record_number=record_number)
    validation = validate_record(schema, raw_record)
    status = RecordStatus.VALID if not validation.issues else RecordStatus.INVALID
    return RecordResult(
        raw_record=raw_record,
        status=status,
        parsed_values=validation.parsed_values,
        issues=validation.issues,
    )


def _engine() -> CanonicalTransformationEngine:
    return CanonicalTransformationEngine(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
        )
    )


def _canonical_fingerprint(model: CanonicalOrder) -> tuple[object, ...]:
    return (
        model.canonical_record_type,
        model.source.file_name,
        model.source.row_number,
        model.source.record_number,
        model.order_id,
        model.order_reference,
        model.order_created_at,
        model.order_status,
        model.order_amount,
        model.currency,
    )


@given(amount=_MISSING_AMOUNT_TEXT)
def test_unavailable_required_amount_is_never_zero_or_canonicalized(amount: str) -> None:
    values = _order_row(1, amount)
    record = _validated_record(ORDERS, values)

    assert record.status is RecordStatus.INVALID
    assert "order_amount" not in record.parsed_values or record.parsed_values["order_amount"] in (
        None,
        "",
    )
    assert record.parsed_values.get("order_amount") != Decimal("0")
    assert record.parsed_values.get("order_amount") != Decimal("0.00")
    assert any(issue.code == codes.CODE_REQUIRED_FIELD_MISSING for issue in record.issues)
    with pytest.raises(IneligibleRecordError):
        _engine().transform(record)


@given(currency=_NON_EGP_CURRENCY, amount=_DECIMAL_TEXT)
def test_non_egp_record_never_reaches_a_canonical_financial_value(
    currency: str,
    amount: str,
) -> None:
    values = _order_row(1, amount, currency=currency)
    record = _validated_record(ORDERS, values)

    assert record.status is RecordStatus.INVALID
    assert record.raw_record.values["currency"] == currency
    assert record.parsed_values.get("currency") != "EGP"
    assert "order_amount" not in record.parsed_values or isinstance(
        record.parsed_values.get("order_amount"), Decimal
    )
    with pytest.raises(IneligibleRecordError):
        _engine().transform(record)


@given(
    rows=st.lists(
        st.tuples(_DECIMAL_TEXT, st.sampled_from(_ORDER_STATUSES), st.booleans()),
        min_size=1,
        max_size=5,
    )
)
def test_every_canonical_order_traces_to_exactly_one_valid_raw_record(
    tmp_path_factory: pytest.TempPathFactory,
    rows: list[tuple[str, str, bool]],
) -> None:
    root = tmp_path_factory.mktemp("canonical-provenance")
    order_rows = [
        _order_row(index, amount if valid else "not-a-decimal", status=status)
        for index, (amount, status, valid) in enumerate(rows, start=1)
    ]
    _write_directory(root, order_rows)

    report = ingest_directory(root)
    orders = _orders_file(report)
    engine = _engine()
    canonical_models: list[CanonicalOrder] = []
    expected_valid_locations = {
        (ORDERS.file_name, index + 1, index)
        for index, (_amount, _status, valid) in enumerate(rows, start=1)
        if valid
    }

    assert len(orders.records) == len(rows)
    for record, (_amount, _status, valid) in zip(orders.records, rows, strict=True):
        if valid:
            assert record.status is RecordStatus.VALID
            result = engine.transform(record)
            assert result.outcome is TransformationOutcome.CANONICALIZED
            model = result.canonical_model
            assert isinstance(model, CanonicalOrder)
            assert model.source.file_name == record.raw_record.file_name
            assert model.source.row_number == record.raw_record.row_number
            assert model.source.record_number == record.raw_record.record_number
            canonical_models.append(model)
        else:
            assert record.status is RecordStatus.INVALID
            with pytest.raises(IneligibleRecordError):
                engine.transform(record)

    locations = {
        (model.source.file_name, model.source.row_number, model.source.record_number)
        for model in canonical_models
    }
    assert len(canonical_models) == len(expected_valid_locations)
    assert len(locations) == len(canonical_models)
    assert locations == expected_valid_locations
    assert report.summary.raw_records_preserved == len(order_rows) + _COMPANION_ROW_COUNT


@given(amount=_DECIMAL_TEXT, status=st.sampled_from(_ORDER_STATUSES))
def test_same_declared_input_produces_equal_canonical_order_values(
    amount: str,
    status: str,
) -> None:
    values = _order_row(1, amount, status=status)
    record = _validated_record(ORDERS, values)
    engine = _engine()

    first = engine.transform(record)
    second = engine.transform(record)

    assert first.outcome is TransformationOutcome.CANONICALIZED
    assert second.outcome is TransformationOutcome.CANONICALIZED
    assert isinstance(first.canonical_model, CanonicalOrder)
    assert isinstance(second.canonical_model, CanonicalOrder)
    assert _canonical_fingerprint(first.canonical_model) == _canonical_fingerprint(
        second.canonical_model
    )
    assert first.canonical_model.order_amount == Decimal(amount)
    assert first.canonical_model.currency == "EGP"
    assert first.source == second.source


@given(amount=_DECIMAL_TEXT)
def test_canonical_order_amount_preserves_supplied_decimal_scale(amount: str) -> None:
    record = _validated_record(ORDERS, _order_row(1, amount))
    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalOrder)
    expected = Decimal(amount)
    assert model.order_amount == expected
    assert model.order_amount.as_tuple() == expected.as_tuple()
    if "." in amount:
        assert model.order_amount.as_tuple().exponent == -len(amount.split(".", 1)[1])
