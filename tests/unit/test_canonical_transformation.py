"""Unit tests for the pure canonical transformation engine and its models."""

from __future__ import annotations

import copy
import decimal
from dataclasses import replace
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from types import MappingProxyType

import pytest

from mizan.infrastructure.ingestion import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENTS,
    INGESTION_SCHEMA_VERSION,
    ORDERS,
    PAYMENTS,
    UNAVAILABLE_VALUE,
    RawRecord,
    RecordResult,
    RecordStatus,
    codes,
    validate_record,
)
from mizan.infrastructure.ingestion.schemas import (
    GATEWAY_SETTLEMENT_LINES,
    SCHEMA_BY_FILE,
    SourceCategory,
)
from mizan.infrastructure.processing import (
    CanonicalBankTransaction,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    CanonicalSourceContext,
    CanonicalTransformationEngine,
    IneligibleRecordError,
    MappedCanonicalValues,
    ParsedSourceRecord,
    ResolvedMappingDefinition,
    TransformationConfigurationError,
    TransformationFailure,
    TransformationOutcome,
    TransformationResult,
    TransformationStage,
    TransformationStageFailure,
    TypedSourceRecord,
    build_baseline_mapping_payload,
    compile_mapping_definition,
    construct_canonical_model,
    convert_source_types,
    generate_transformation_result,
    map_fields,
    parse_source_record,
    validate_mapping_definition,
)
from mizan.infrastructure.processing.transformation.stages import (
    FAILURE_CODE_INVALID_SOURCE_SHAPE,
    FAILURE_CODE_UNAVAILABLE_REQUIRED_TARGET,
    FAILURE_CODE_UNREPRESENTABLE_TARGET_VALUE,
)

pytestmark = pytest.mark.unit


def _values() -> dict[str, dict[str, str]]:
    return {
        ORDERS.file_name: {
            "order_id": "ORD-1",
            "order_reference": "NS-REF-1",
            "order_created_at": "2026-01-05T10:00:00Z",
            "order_status": "confirmed",
            "order_amount": "100.00",
            "currency": "EGP",
        },
        PAYMENTS.file_name: {
            "payment_id": "PAY-1",
            "event_type": "capture",
            "event_status": "captured",
            "event_amount": "100.00",
            "currency": "EGP",
            "gateway_reference": "GW-1",
            "event_timestamp": "2026-01-05T10:05:00Z",
            "merchant_order_reference": "NS-REF-1",
        },
        GATEWAY_SETTLEMENTS.file_name: {
            "settlement_batch_id": "SET-1",
            "settlement_date": "2026-01-06",
            "gross_amount": "100.00",
            "documented_fee_amount": "1.50",
            "documented_adjustment_amount": "0.00",
            "unexplained_residual_amount": "0.00",
            "net_payout": "98.50",
            "currency": "EGP",
            "line_detail_available": "true",
        },
        GATEWAY_SETTLEMENT_LINES.file_name: {
            "settlement_line_id": "LINE-1",
            "settlement_batch_id": "SET-1",
            "gateway_reference": "GW-1",
            "line_type": "capture",
            "line_amount": "100.00",
            "currency": "EGP",
        },
        BANK_TRANSACTIONS.file_name: {
            "bank_transaction_id": "BNK-1",
            "account_reference": "ACC-1",
            "posted_amount": "98.50",
            "currency": "EGP",
            "direction": "credit",
            "posting_date": "2026-01-07",
            "value_date": "2026-01-07",
            "bank_reference": "BNK-REF-1",
            "narrative": "SETTLEMENT SET-1",
        },
    }


def _raw_record(
    schema,
    values: dict[str, str],
    *,
    header: tuple[str, ...] | None = None,
    cells: tuple[str, ...] | None = None,
    file_name: str | None = None,
    source_category: SourceCategory | None = None,
    snapshot_reference: str | None = "snap-001",
    row_number: int = 2,
    record_number: int = 1,
) -> RawRecord:
    actual_header = schema.column_names if header is None else header
    actual_cells = tuple(values.get(name, "") for name in actual_header) if cells is None else cells
    mapped_values = (
        MappingProxyType(dict(zip(actual_header, actual_cells, strict=True)))
        if len(actual_header) == len(actual_cells)
        else MappingProxyType({})
    )
    return RawRecord(
        file_name=schema.file_name if file_name is None else file_name,
        source_category=schema.source_category if source_category is None else source_category,
        snapshot_reference=snapshot_reference,
        row_number=row_number,
        record_number=record_number,
        header=actual_header,
        cells=actual_cells,
        values=mapped_values,
    )


def _record(
    schema,
    values: dict[str, str],
    *,
    status: RecordStatus = RecordStatus.VALID,
    **raw_kwargs,
) -> RecordResult:
    raw_record = _raw_record(schema, values, **raw_kwargs)
    validation = validate_record(schema, raw_record)
    return RecordResult(
        raw_record=raw_record,
        status=status,
        parsed_values=validation.parsed_values,
        issues=validation.issues,
    )


def _engine(
    payload: dict[str, object] | None = None,
) -> CanonicalTransformationEngine:
    mapping = build_baseline_mapping_payload() if payload is None else payload
    return CanonicalTransformationEngine(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=mapping,
        )
    )


def _alternate_order_swap_payload() -> dict[str, object]:
    payload = copy.deepcopy(build_baseline_mapping_payload())
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    fields = schemas[0]["fields"]
    assert isinstance(fields, list)
    fields[0]["target_field"], fields[1]["target_field"] = (
        fields[1]["target_field"],
        fields[0]["target_field"],
    )
    validate_mapping_definition(payload, configuration_format_version="1")
    return payload


def _source_context(raw_record: RawRecord) -> CanonicalSourceContext:
    return CanonicalSourceContext(
        file_name=raw_record.file_name,
        source_category=raw_record.source_category,
        snapshot_reference=raw_record.snapshot_reference,
        row_number=raw_record.row_number,
        record_number=raw_record.record_number,
    )


def test_orders_transform_to_canonical_order_preserving_exact_values() -> None:
    values = _values()[ORDERS.file_name]
    record = _record(ORDERS, values)
    engine = _engine()

    result = engine.transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    assert result.target_model == "CanonicalOrder"
    assert result.failure is None
    assert result.source == _source_context(record.raw_record)
    model = result.canonical_model
    assert isinstance(model, CanonicalOrder)
    assert model.source == _source_context(record.raw_record)
    assert model.order_id == "ORD-1"
    assert model.order_reference == "NS-REF-1"
    assert model.order_created_at == datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
    assert model.order_created_at.utcoffset() == timedelta(0)
    assert model.order_status == "confirmed"
    assert model.order_amount == Decimal("100.00")
    assert type(model.order_amount) is Decimal
    assert model.currency == "EGP"


def test_payment_transform_preserves_event_semantics_and_optional_reference() -> None:
    values = _values()[PAYMENTS.file_name]
    values.update(
        {
            "event_type": "refund",
            "event_status": "refunded",
            "event_amount": "55.1250",
            "gateway_reference": "GW-REF-9",
            "event_timestamp": "2026-02-03T04:05:06Z",
            "merchant_order_reference": "  NS-REF-1  ",
        }
    )
    record = _record(PAYMENTS, values)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalPaymentEvent)
    assert model.payment_id == "PAY-1"
    assert model.event_type == "refund"
    assert model.event_status == "refunded"
    assert model.event_amount == Decimal("55.1250")
    assert type(model.event_amount) is Decimal
    assert model.event_timestamp == datetime(2026, 2, 3, 4, 5, 6, tzinfo=UTC)
    assert model.merchant_order_reference == "  NS-REF-1  "
    assert model.merchant_order_reference_available is True


@pytest.mark.parametrize("raw_merchant_reference", ("[UNAVAILABLE]", "", "   "))
def test_payment_missing_optional_reference_maps_to_unavailable(
    raw_merchant_reference: str,
) -> None:
    values = _values()[PAYMENTS.file_name]
    values["merchant_order_reference"] = raw_merchant_reference
    record = _record(PAYMENTS, values, snapshot_reference="snap-pay", row_number=9)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalPaymentEvent)
    assert model.merchant_order_reference is UNAVAILABLE_VALUE
    assert model.merchant_order_reference_available is False
    assert model.source.snapshot_reference == "snap-pay"
    assert model.source.row_number == 9


def test_settlement_batch_transform_keeps_all_components_separate() -> None:
    values = _values()[GATEWAY_SETTLEMENTS.file_name]
    values.update(
        {
            "settlement_date": "2026-03-04",
            "gross_amount": "100.1000",
            "documented_fee_amount": "1.25",
            "documented_adjustment_amount": "-0.50",
            "unexplained_residual_amount": "0.0001",
            "net_payout": "98.3499",
            "line_detail_available": "false",
        }
    )
    record = _record(GATEWAY_SETTLEMENTS, values)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalSettlementBatch)
    assert model.settlement_batch_id == "SET-1"
    assert model.settlement_date == date(2026, 3, 4)
    assert type(model.settlement_date) is date
    assert model.gross_amount == Decimal("100.1000")
    assert model.documented_fee_amount == Decimal("1.25")
    assert model.documented_adjustment_amount == Decimal("-0.50")
    assert model.unexplained_residual_amount == Decimal("0.0001")
    assert model.net_payout == Decimal("98.3499")
    assert all(
        type(amount) is Decimal
        for amount in (
            model.gross_amount,
            model.documented_fee_amount,
            model.documented_adjustment_amount,
            model.unexplained_residual_amount,
            model.net_payout,
        )
    )
    assert model.line_detail_available is False
    assert model.currency == "EGP"


def test_settlement_line_transform_preserves_distinct_line_type() -> None:
    values = _values()[GATEWAY_SETTLEMENT_LINES.file_name]
    values.update(
        {
            "settlement_line_id": "LINE-9",
            "gateway_reference": "GW-9",
            "line_type": "refund",
            "line_amount": "-25.7500",
        }
    )
    record = _record(GATEWAY_SETTLEMENT_LINES, values)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalSettlementLine)
    assert model.settlement_line_id == "LINE-9"
    assert model.settlement_batch_id == "SET-1"
    assert model.gateway_reference == "GW-9"
    assert model.line_type == "refund"
    assert model.line_amount == Decimal("-25.7500")
    assert type(model.line_amount) is Decimal
    assert model.currency == "EGP"


def test_bank_transaction_preserves_direction_dates_and_generic_text() -> None:
    values = _values()[BANK_TRANSACTIONS.file_name]
    values.update(
        {
            "direction": "debit",
            "posted_amount": "-98.500",
            "posting_date": "2026-01-08",
            "value_date": "2026-01-09",
            "bank_reference": "BNK-REF-88",
            "narrative": "INWARD TRANSFER",
        }
    )
    record = _record(BANK_TRANSACTIONS, values)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalBankTransaction)
    assert model.direction == "debit"
    assert model.posted_amount == Decimal("-98.500")
    assert type(model.posted_amount) is Decimal
    assert model.posting_date == date(2026, 1, 8)
    assert model.value_date == date(2026, 1, 9)
    assert model.bank_reference == "BNK-REF-88"
    assert model.narrative == "INWARD TRANSFER"
    assert model.value_date_available is True
    assert model.bank_reference_available is True
    assert model.narrative_available is True


@pytest.mark.parametrize(
    ("value_date", "bank_reference", "narrative"),
    (
        ("[UNAVAILABLE]", "[UNAVAILABLE]", "[UNAVAILABLE]"),
        ("", "", ""),
        ("   ", "   ", "   "),
    ),
)
def test_bank_transaction_optional_fields_map_to_unavailable(
    value_date: str,
    bank_reference: str,
    narrative: str,
) -> None:
    values = _values()[BANK_TRANSACTIONS.file_name]
    values.update(
        {
            "value_date": value_date,
            "bank_reference": bank_reference,
            "narrative": narrative,
        }
    )
    record = _record(BANK_TRANSACTIONS, values)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalBankTransaction)
    assert model.value_date is UNAVAILABLE_VALUE
    assert model.bank_reference is UNAVAILABLE_VALUE
    assert model.narrative is UNAVAILABLE_VALUE
    assert model.value_date_available is False
    assert model.bank_reference_available is False
    assert model.narrative_available is False


def test_transformation_follows_exact_mapping_not_hardcoded_field_names() -> None:
    values = _values()[ORDERS.file_name]
    record = _record(ORDERS, values)
    payload = _alternate_order_swap_payload()

    result = _engine(payload).transform(record)

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalOrder)
    assert model.order_id == "NS-REF-1"
    assert model.order_reference == "ORD-1"
    assert model.order_amount == Decimal("100.00")


def test_invalid_source_shape_returns_parsing_failure() -> None:
    values = _values()[ORDERS.file_name]
    raw_record = _raw_record(
        ORDERS,
        values,
        cells=tuple(values[name] for name in ORDERS.column_names[:-1]),
    )
    record = RecordResult(
        raw_record=raw_record,
        status=RecordStatus.VALID,
        parsed_values=MappingProxyType({}),
    )

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.TRANSFORMATION_FAILED
    assert result.canonical_model is None
    assert result.failure is not None
    assert result.failure.stage is TransformationStage.PARSING
    assert result.failure.code == FAILURE_CODE_INVALID_SOURCE_SHAPE
    assert result.failure.source_file == ORDERS.file_name
    assert result.failure.target_model == "CanonicalOrder"
    assert result.source == _source_context(raw_record)


@pytest.mark.parametrize(
    "header",
    (
        ORDERS.column_names[:-1],
        tuple(reversed(ORDERS.column_names)),
        (*ORDERS.column_names, "extra_column"),
    ),
    ids=("missing-column", "reordered-header", "unexpected-column"),
)
def test_header_mismatch_is_run_level_configuration_error_not_record_failure(
    header: tuple[str, ...],
) -> None:
    values = _values()[ORDERS.file_name]
    record = _record(
        ORDERS,
        {name: values[name] for name in header if name in values},
        header=header,
    )

    with pytest.raises(TransformationConfigurationError):
        _engine().transform(record)


def test_direct_parse_stage_also_rejects_header_mismatch_as_run_level_error() -> None:
    compiled_mapping = compile_mapping_definition(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
        )
    )
    compiled_schema = compiled_mapping.schema_for(ORDERS.file_name)
    assert compiled_schema is not None
    values = _values()[ORDERS.file_name]
    raw_record = _raw_record(
        ORDERS,
        values,
        header=tuple(reversed(ORDERS.column_names)),
    )

    with pytest.raises(TransformationConfigurationError):
        parse_source_record(compiled_schema, raw_record)


@pytest.mark.parametrize(
    ("field_name", "raw_value", "expected_code"),
    (
        ("order_amount", "NaN", codes.CODE_AMOUNT_INVALID),
        ("order_amount", "1e3", codes.CODE_AMOUNT_INVALID),
        ("order_created_at", "2026-01-05T10:00:00", codes.CODE_TIMESTAMP_INVALID),
        ("order_status", "mystery", codes.CODE_VALUE_NOT_ALLOWED),
        ("currency", "USD", codes.CODE_CURRENCY_INVALID),
        ("order_id", "", codes.CODE_REQUIRED_FIELD_MISSING),
    ),
)
def test_unconvertible_source_value_returns_type_conversion_failure(
    field_name: str,
    raw_value: str,
    expected_code: str,
) -> None:
    values = _values()[ORDERS.file_name]
    values[field_name] = raw_value
    record = _record(ORDERS, values)

    result = _engine().transform(record)

    assert result.outcome is TransformationOutcome.TRANSFORMATION_FAILED
    assert result.canonical_model is None
    failure = result.failure
    assert failure is not None
    assert failure.stage is TransformationStage.TYPE_CONVERSION
    assert failure.code == expected_code
    assert failure.source_field == field_name
    assert failure.target_field == field_name
    assert failure.original_value == raw_value
    assert failure.target_model == "CanonicalOrder"
    assert failure.source_file == ORDERS.file_name


def test_unrepresentable_target_value_returns_construction_failure() -> None:
    compiled_mapping = compile_mapping_definition(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
        )
    )
    compiled_schema = compiled_mapping.schema_for(ORDERS.file_name)
    assert compiled_schema is not None
    source = CanonicalSourceContext(
        file_name=ORDERS.file_name,
        source_category=ORDERS.source_category,
        snapshot_reference="snap-001",
        row_number=2,
        record_number=1,
    )
    parsed = ParsedSourceRecord(
        source=source,
        raw_values=MappingProxyType({name: "ignored" for name in ORDERS.column_names}),
    )
    typed_values: dict[str, object] = {
        "order_id": "ORD-1",
        "order_reference": "NS-REF-1",
        "order_created_at": datetime(2026, 1, 5, 10, 0, tzinfo=UTC),
        "order_status": "confirmed",
        "order_amount": "not-a-decimal",
        "currency": "EGP",
    }
    typed = TypedSourceRecord(parsed=parsed, typed_values=MappingProxyType(typed_values))
    mapped = map_fields(typed, compiled_schema)

    with pytest.raises(TransformationStageFailure) as exc_info:
        construct_canonical_model(mapped, compiled_schema)

    failure = exc_info.value.failure
    assert failure.stage is TransformationStage.CANONICAL_MODEL_CONSTRUCTION
    assert failure.code == FAILURE_CODE_UNREPRESENTABLE_TARGET_VALUE
    assert failure.target_field == "order_amount"
    assert failure.target_model == "CanonicalOrder"


def test_unavailable_required_target_value_returns_construction_failure() -> None:
    compiled_mapping = compile_mapping_definition(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
        )
    )
    compiled_schema = compiled_mapping.schema_for(ORDERS.file_name)
    assert compiled_schema is not None
    source = CanonicalSourceContext(
        file_name=ORDERS.file_name,
        source_category=ORDERS.source_category,
        snapshot_reference="snap-001",
        row_number=2,
        record_number=1,
    )
    parsed = ParsedSourceRecord(
        source=source,
        raw_values=MappingProxyType({name: "ignored" for name in ORDERS.column_names}),
    )
    typed_values: dict[str, object] = {
        "order_id": UNAVAILABLE_VALUE,
        "order_reference": "NS-REF-1",
        "order_created_at": datetime(2026, 1, 5, 10, 0, tzinfo=UTC),
        "order_status": "confirmed",
        "order_amount": Decimal("100.00"),
        "currency": "EGP",
    }
    typed = TypedSourceRecord(parsed=parsed, typed_values=MappingProxyType(typed_values))
    mapped = MappedCanonicalValues(
        typed_record=typed,
        target_values=MappingProxyType(typed_values),
    )

    with pytest.raises(TransformationStageFailure) as exc_info:
        construct_canonical_model(mapped, compiled_schema)

    failure = exc_info.value.failure
    assert failure.stage is TransformationStage.CANONICAL_MODEL_CONSTRUCTION
    assert failure.code == FAILURE_CODE_UNAVAILABLE_REQUIRED_TARGET
    assert failure.target_field == "order_id"


def test_pipeline_stages_are_explicit_and_feed_one_model() -> None:
    compiled_mapping = compile_mapping_definition(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
        )
    )
    compiled_schema = compiled_mapping.schema_for(GATEWAY_SETTLEMENTS.file_name)
    assert compiled_schema is not None
    values = _values()[GATEWAY_SETTLEMENTS.file_name]
    raw_record = _raw_record(GATEWAY_SETTLEMENTS, values)

    parsed = parse_source_record(compiled_schema, raw_record)
    typed = convert_source_types(parsed, compiled_schema)
    mapped = map_fields(typed, compiled_schema)
    model = construct_canonical_model(mapped, compiled_schema)

    assert isinstance(parsed, ParsedSourceRecord)
    assert isinstance(typed, TypedSourceRecord)
    assert isinstance(mapped, MappedCanonicalValues)
    assert parsed.raw_values["gross_amount"] == "100.00"
    assert typed.typed_values["gross_amount"] == Decimal("100.00")
    assert mapped.target_values["net_payout"] == Decimal("98.50")
    assert isinstance(model, CanonicalSettlementBatch)
    assert model.net_payout == Decimal("98.50")


def test_result_generation_stage_builds_success_and_failure_results() -> None:
    source = CanonicalSourceContext(
        file_name=ORDERS.file_name,
        source_category=ORDERS.source_category,
        snapshot_reference="snap-001",
        row_number=2,
        record_number=1,
    )
    model = (
        CanonicalTransformationEngine(_engine_mapping())
        .transform(_record(ORDERS, _values()[ORDERS.file_name]))
        .canonical_model
    )
    assert model is not None

    success = generate_transformation_result(source=source, canonical_model=model)
    failure = TransformationFailure(
        stage=TransformationStage.PARSING,
        code="example",
        message="example failure",
        source_file=ORDERS.file_name,
        target_model="CanonicalOrder",
    )
    failed = generate_transformation_result(source=source, failure=failure)

    assert success.outcome is TransformationOutcome.CANONICALIZED
    assert success.canonical_model is model
    assert failed.outcome is TransformationOutcome.TRANSFORMATION_FAILED
    assert failed.failure is failure
    with pytest.raises(ValueError):
        generate_transformation_result(
            source=source,
            canonical_model=model,
            failure=failure,
        )
    with pytest.raises(ValueError):
        generate_transformation_result(source=source)


def _engine_mapping() -> ResolvedMappingDefinition:
    return ResolvedMappingDefinition(
        configuration_format_version="1",
        definition_payload=build_baseline_mapping_payload(),
    )


@pytest.mark.parametrize(
    ("schema", "field_name", "valid_choices"),
    (
        (ORDERS, "order_status", ("confirmed", "fulfilled", "cancelled")),
        (PAYMENTS, "event_type", ("attempt", "authorization", "capture", "refund")),
        (
            PAYMENTS,
            "event_status",
            ("approved", "failed", "captured", "refunded", "declined"),
        ),
        (GATEWAY_SETTLEMENT_LINES, "line_type", ("capture", "refund")),
        (BANK_TRANSACTIONS, "direction", ("credit", "debit")),
    ),
)
def test_all_enum_tokens_are_preserved_without_semantic_remapping(
    schema,
    field_name: str,
    valid_choices: tuple[str, ...],
) -> None:
    for choice in valid_choices:
        values = _values()[schema.file_name]
        if field_name in ("event_type", "event_status"):
            values.update({"event_type": "capture", "event_status": "captured"})
        values[field_name] = choice
        record = _record(schema, values)

        result = _engine().transform(record)

        assert result.outcome is TransformationOutcome.CANONICALIZED
        model = result.canonical_model
        assert model is not None
        assert getattr(model, field_name) == choice


def test_settlement_batch_boolean_and_bank_date_conversion_are_strict() -> None:
    settlement_values = _values()[GATEWAY_SETTLEMENTS.file_name]
    settlement_values["line_detail_available"] = "yes"
    settlement_result = _engine().transform(_record(GATEWAY_SETTLEMENTS, settlement_values))
    assert settlement_result.outcome is TransformationOutcome.TRANSFORMATION_FAILED
    assert settlement_result.failure is not None
    assert settlement_result.failure.stage is TransformationStage.TYPE_CONVERSION
    assert settlement_result.failure.code == codes.CODE_BOOLEAN_INVALID
    assert settlement_result.failure.source_field == "line_detail_available"

    bank_values = _values()[BANK_TRANSACTIONS.file_name]
    bank_values["posting_date"] = "2026-02-30"
    bank_result = _engine().transform(_record(BANK_TRANSACTIONS, bank_values))
    assert bank_result.outcome is TransformationOutcome.TRANSFORMATION_FAILED
    assert bank_result.failure is not None
    assert bank_result.failure.stage is TransformationStage.TYPE_CONVERSION
    assert bank_result.failure.code == codes.CODE_DATE_INVALID
    assert bank_result.failure.source_field == "posting_date"


def test_decimal_conversion_is_exact_and_independent_of_decimal_context() -> None:
    values = _values()[GATEWAY_SETTLEMENTS.file_name]
    values["gross_amount"] = "+12345678901234567890.1234567890"
    with decimal.localcontext() as context:
        context.prec = 3
        result = _engine().transform(_record(GATEWAY_SETTLEMENTS, values))

    assert result.outcome is TransformationOutcome.CANONICALIZED
    model = result.canonical_model
    assert isinstance(model, CanonicalSettlementBatch)
    assert model.gross_amount == Decimal("+12345678901234567890.1234567890")
    assert str(model.gross_amount) == "12345678901234567890.1234567890"


def test_unmapped_source_file_raises_run_level_configuration_error() -> None:
    values = _values()[ORDERS.file_name]
    record = _record(ORDERS, values, file_name="unknown_source.csv")

    with pytest.raises(TransformationConfigurationError):
        _engine().transform(record)


@pytest.mark.parametrize(
    "mutation",
    (
        "format_version",
        "wrong_scope",
        "target_kind_mismatch",
        "target_required_mismatch",
        "target_enum_choices_mismatch",
    ),
)
def test_incompatible_mapping_definitions_raise_run_level_configuration_error(
    mutation: str,
) -> None:
    if mutation == "format_version":
        with pytest.raises(TransformationConfigurationError):
            CanonicalTransformationEngine(
                ResolvedMappingDefinition(
                    configuration_format_version="2",
                    definition_payload=build_baseline_mapping_payload(),
                )
            )
        return

    payload = copy.deepcopy(build_baseline_mapping_payload())
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    if mutation == "wrong_scope":
        payload["scope"] = "other"
    elif mutation == "target_kind_mismatch":
        fields = schemas[0]["fields"]
        assert isinstance(fields, list)
        by_source = {field["source_field"]: field for field in fields}
        by_source["order_id"]["target_field"] = "order_amount"
        by_source["order_amount"]["target_field"] = "order_id"
        # Phase 2 format validation accepts this structural permutation; the
        # transformation contract check must reject the incompatible types.
        validate_mapping_definition(payload, configuration_format_version="1")
    elif mutation == "target_required_mismatch":
        fields = schemas[4]["fields"]
        assert isinstance(fields, list)
        by_source = {field["source_field"]: field for field in fields}
        by_source["posting_date"]["target_field"] = "value_date"
        by_source["value_date"]["target_field"] = "posting_date"
        validate_mapping_definition(payload, configuration_format_version="1")
    elif mutation == "target_enum_choices_mismatch":
        fields = schemas[1]["fields"]
        assert isinstance(fields, list)
        by_source = {field["source_field"]: field for field in fields}
        by_source["event_type"]["target_field"] = "event_status"
        by_source["event_status"]["target_field"] = "event_type"
        validate_mapping_definition(payload, configuration_format_version="1")

    with pytest.raises(TransformationConfigurationError):
        _engine(payload)


def test_stage_helpers_raise_run_level_errors_for_malformed_compiled_schema() -> None:
    compiled_mapping = compile_mapping_definition(_engine_mapping())
    compiled_schema = compiled_mapping.schema_for(ORDERS.file_name)
    assert compiled_schema is not None
    source = CanonicalSourceContext(
        file_name=ORDERS.file_name,
        source_category=ORDERS.source_category,
        snapshot_reference="snap-001",
        row_number=2,
        record_number=1,
    )
    parsed = ParsedSourceRecord(
        source=source,
        raw_values=MappingProxyType(dict(_values()[ORDERS.file_name])),
    )

    unapproved_schema = replace(compiled_schema, file_name="unknown.csv")
    with pytest.raises(TransformationConfigurationError):
        convert_source_types(parsed, unapproved_schema)

    missing_target_schema = replace(compiled_schema, fields=compiled_schema.fields[:-1])
    typed = convert_source_types(parsed, compiled_schema)
    with pytest.raises(TransformationConfigurationError):
        map_fields(typed, missing_target_schema)


def test_source_schema_compatibility_gate_is_run_level() -> None:
    engine = _engine()
    validated_schema = engine.validate_source_compatibility(
        file_name=ORDERS.file_name,
        header=ORDERS.column_names,
        ingestion_schema_version=INGESTION_SCHEMA_VERSION,
        source_category=ORDERS.source_category,
    )
    assert validated_schema.file_name == ORDERS.file_name

    with pytest.raises(TransformationConfigurationError):
        engine.validate_source_compatibility(
            file_name=ORDERS.file_name,
            header=tuple(reversed(ORDERS.column_names)),
        )
    with pytest.raises(TransformationConfigurationError):
        engine.validate_source_compatibility(
            file_name=ORDERS.file_name,
            header=ORDERS.column_names[:-1],
        )
    with pytest.raises(TransformationConfigurationError):
        engine.validate_source_compatibility(
            file_name=ORDERS.file_name,
            header=ORDERS.column_names,
            ingestion_schema_version="9.9.9",
        )
    with pytest.raises(TransformationConfigurationError):
        engine.validate_source_compatibility(
            file_name=ORDERS.file_name,
            header=ORDERS.column_names,
            source_category=SourceCategory.BANK_TRANSACTIONS,
        )
    with pytest.raises(TransformationConfigurationError):
        engine.validate_source_compatibility(
            file_name="unknown.csv",
            header=ORDERS.column_names,
        )


def test_transform_enforces_source_category_compatibility_before_stages() -> None:
    record = _record(
        ORDERS,
        _values()[ORDERS.file_name],
        source_category=SourceCategory.BANK_TRANSACTIONS,
    )

    with pytest.raises(TransformationConfigurationError):
        _engine().transform(record)


@pytest.mark.parametrize("status", (RecordStatus.INVALID, RecordStatus.REJECTED))
def test_invalid_or_rejected_ingestion_records_are_not_eligible(
    status: RecordStatus,
) -> None:
    values = _values()[ORDERS.file_name]
    if status is RecordStatus.INVALID:
        values["order_amount"] = "not-a-decimal"
    record = _record(ORDERS, values, status=status)
    assert record.status is status

    with pytest.raises(IneligibleRecordError):
        _engine().transform(record)


def test_repeated_transformation_is_deterministic_and_does_not_mutate_inputs() -> None:
    payload = build_baseline_mapping_payload()
    payload_before = copy.deepcopy(payload)
    record = _record(ORDERS, _values()[ORDERS.file_name])
    raw_before = record.raw_record
    raw_cells = raw_before.cells
    raw_values = dict(raw_before.values)
    raw_header = raw_before.header
    engine = _engine(payload)

    first = engine.transform(record)
    second = engine.transform(record)
    other_engine_result = _engine(payload).transform(record)

    assert first.outcome is TransformationOutcome.CANONICALIZED
    assert first == second
    assert first == other_engine_result
    assert payload == payload_before
    assert record.raw_record == raw_before
    assert record.raw_record.cells == raw_cells
    assert dict(record.raw_record.values) == raw_values
    assert record.raw_record.header == raw_header


def test_engine_snapshot_is_not_affected_by_later_mapping_or_record_mutation() -> None:
    payload = build_baseline_mapping_payload()
    engine = _engine(payload)
    values = _values()[ORDERS.file_name]
    record = _record(ORDERS, values)
    baseline_result = engine.transform(record)

    # Mutate the caller-owned definition after the engine was created. The
    # engine must keep using its compiled immutable snapshot.
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    fields = schemas[0]["fields"]
    assert isinstance(fields, list)
    fields[0]["target_field"], fields[1]["target_field"] = (
        fields[1]["target_field"],
        fields[0]["target_field"],
    )
    after_mutation = engine.transform(record)

    assert after_mutation == baseline_result
    model = after_mutation.canonical_model
    assert isinstance(model, CanonicalOrder)
    assert model.order_id == "ORD-1"
    assert model.order_reference == "NS-REF-1"


def test_records_do_not_depend_on_other_records_or_cross_run_state() -> None:
    engine = _engine()
    order_record = _record(ORDERS, _values()[ORDERS.file_name], row_number=2)
    payment_record = _record(PAYMENTS, _values()[PAYMENTS.file_name], row_number=7)

    first_order = engine.transform(order_record)
    payment = engine.transform(payment_record)
    second_order = engine.transform(order_record)

    assert first_order.outcome is TransformationOutcome.CANONICALIZED
    assert payment.outcome is TransformationOutcome.CANONICALIZED
    assert first_order == second_order
    assert first_order.canonical_model is not None
    assert isinstance(first_order.canonical_model, CanonicalOrder)
    assert payment.canonical_model is not None
    assert isinstance(payment.canonical_model, CanonicalPaymentEvent)
    assert first_order.canonical_model.source.row_number == 2
    assert payment.canonical_model.source.row_number == 7


def test_every_eligible_record_receives_one_result_and_result_invariants_hold() -> None:
    engine = _engine()
    values = _values()
    for schema in (
        ORDERS,
        PAYMENTS,
        GATEWAY_SETTLEMENTS,
        GATEWAY_SETTLEMENT_LINES,
        BANK_TRANSACTIONS,
    ):
        result = engine.transform(_record(schema, values[schema.file_name]))
        assert result.outcome is TransformationOutcome.CANONICALIZED
        assert result.canonical_model is not None
        assert result.failure is None
        assert result.target_model == result.canonical_model.canonical_record_type

    failed = engine.transform(
        _record(
            ORDERS,
            {
                **_values()[ORDERS.file_name],
                "order_amount": "bad",
            },
        )
    )
    assert failed.outcome is TransformationOutcome.TRANSFORMATION_FAILED
    assert failed.canonical_model is None
    assert failed.failure is not None


def test_result_contract_rejects_inconsistent_success_or_failure_states() -> None:
    source = CanonicalSourceContext(
        file_name=ORDERS.file_name,
        source_category=ORDERS.source_category,
        snapshot_reference="snap-001",
        row_number=2,
        record_number=1,
    )
    failure = TransformationFailure(
        stage=TransformationStage.PARSING,
        code="example",
        message="example failure",
        source_file=ORDERS.file_name,
        target_model="CanonicalOrder",
    )

    with pytest.raises(ValueError):
        TransformationResult(
            outcome=TransformationOutcome.CANONICALIZED,
            source=source,
            target_model="CanonicalOrder",
            canonical_model=None,
        )
    with pytest.raises(ValueError):
        TransformationResult(
            outcome=TransformationOutcome.TRANSFORMATION_FAILED,
            source=source,
            target_model="CanonicalOrder",
            failure=None,
        )
    success = _engine().transform(_record(ORDERS, _values()[ORDERS.file_name]))
    with pytest.raises(ValueError):
        TransformationResult(
            outcome=TransformationOutcome.TRANSFORMATION_FAILED,
            source=source,
            target_model="CanonicalOrder",
            canonical_model=success.canonical_model,
            failure=failure,
        )
    with pytest.raises(ValueError):
        TransformationResult(
            outcome=TransformationOutcome.CANONICALIZED,
            source=source,
            target_model="CanonicalOrder",
            canonical_model=success.canonical_model,
            failure=failure,
        )


def test_resolved_mapping_protocol_and_runtime_type_guard() -> None:
    class _DuckMapping:
        configuration_format_version = "1"
        definition_payload = build_baseline_mapping_payload()

    engine = CanonicalTransformationEngine(_DuckMapping())  # type: ignore[arg-type]
    result = engine.transform(_record(ORDERS, _values()[ORDERS.file_name]))

    assert result.outcome is TransformationOutcome.CANONICALIZED
    with pytest.raises(TypeError):
        engine.transform(object())  # type: ignore[arg-type]
    with pytest.raises(TransformationConfigurationError):
        CanonicalTransformationEngine(
            ResolvedMappingDefinition(
                configuration_format_version="1",
                definition_payload={"bad": "shape"},
            )
        )
    assert SCHEMA_BY_FILE[ORDERS.file_name] is ORDERS
