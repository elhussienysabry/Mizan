"""Unit tests for canonicalization persistence adapters and result mapping."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from mizan.infrastructure.database.models.canonical import (
    CanonicalBankTransaction,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
)
from mizan.infrastructure.database.models.canonical import (
    TransformationOutcome as TransformationOutcomeRow,
)
from mizan.infrastructure.database.repositories.canonicalization import EligibleRecord
from mizan.infrastructure.ingestion.models import RecordStatus
from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    FileSchema,
    SourceCategory,
)
from mizan.infrastructure.persistence import (
    build_failed_outcome,
    build_success_bundle,
    record_result_from_eligible,
)
from mizan.infrastructure.processing import (
    CanonicalTransformationEngine,
    ResolvedMappingDefinition,
    TransformationFailure,
    TransformationOutcome,
    TransformationResult,
    TransformationStage,
    build_baseline_mapping_payload,
)
from mizan.infrastructure.processing.transformation.stages import (
    FAILURE_CODE_INVALID_SOURCE_SHAPE,
)

pytestmark = pytest.mark.unit

NOW = datetime(2026, 2, 1, tzinfo=UTC)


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
            "merchant_order_reference": "[UNAVAILABLE]",
        },
        GATEWAY_SETTLEMENTS.file_name: {
            "settlement_batch_id": "SET-1",
            "settlement_date": "2026-01-06",
            "gross_amount": "100.20",
            "documented_fee_amount": "1.50",
            "documented_adjustment_amount": "-0.20",
            "unexplained_residual_amount": "0.10",
            "net_payout": "98.60",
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
            "posted_amount": "98.60",
            "currency": "EGP",
            "direction": "credit",
            "posting_date": "2026-01-07",
            "value_date": "[UNAVAILABLE]",
            "bank_reference": "BNK-REF-1",
            "narrative": "SETTLEMENT SET-1",
        },
    }


def _eligible(
    schema: FileSchema,
    values: dict[str, str] | None = None,
    *,
    header: tuple[str, ...] | None = None,
    cells: tuple[str, ...] | None = None,
) -> EligibleRecord:
    source_values = _values()[schema.file_name] if values is None else values
    actual_header = schema.column_names if header is None else header
    actual_cells = (
        tuple(source_values[field.name] for field in schema.fields) if cells is None else cells
    )
    return EligibleRecord(
        raw_record_id=uuid.uuid4(),
        validation_result_id=uuid.uuid4(),
        snapshot_id=uuid.uuid4(),
        snapshot_reference="snap-001",
        file_id=uuid.uuid4(),
        file_ordinal=1,
        file_name=schema.file_name,
        source_category=schema.source_category.value,
        extracted_header=actual_header,
        record_ordinal=1,
        source_row_number=2,
        cells=actual_cells,
    )


def _engine() -> CanonicalTransformationEngine:
    return CanonicalTransformationEngine(
        ResolvedMappingDefinition(
            configuration_format_version="1",
            definition_payload=build_baseline_mapping_payload(),
        )
    )


def test_record_result_from_eligible_preserves_raw_evidence_and_context() -> None:
    eligible = _eligible(ORDERS)

    record_result = record_result_from_eligible(eligible)

    assert record_result.status is RecordStatus.VALID
    assert record_result.raw_record.file_name == ORDERS.file_name
    assert record_result.raw_record.source_category is SourceCategory.ORDERS
    assert record_result.raw_record.snapshot_reference == "snap-001"
    assert record_result.raw_record.row_number == eligible.source_row_number
    assert record_result.raw_record.record_number == eligible.record_ordinal
    assert record_result.raw_record.header == ORDERS.column_names
    assert record_result.raw_record.cells == eligible.cells
    assert dict(record_result.raw_record.values) == dict(
        zip(ORDERS.column_names, eligible.cells, strict=True)
    )


def test_record_result_from_eligible_keeps_malformed_shape_for_engine_failure() -> None:
    eligible = _eligible(ORDERS, cells=_eligible(ORDERS).cells[:-1])

    record_result = record_result_from_eligible(eligible)

    assert record_result.status is RecordStatus.VALID
    assert record_result.raw_record.cells == eligible.cells
    assert record_result.raw_record.header == ORDERS.column_names
    assert dict(record_result.raw_record.values) == {}


@pytest.mark.parametrize(
    ("schema", "expected_detail_type"),
    (
        (ORDERS, CanonicalOrder),
        (PAYMENTS, CanonicalPaymentEvent),
        (GATEWAY_SETTLEMENTS, CanonicalSettlementBatch),
        (GATEWAY_SETTLEMENT_LINES, CanonicalSettlementLine),
        (BANK_TRANSACTIONS, CanonicalBankTransaction),
    ),
)
def test_build_success_bundle_maps_each_canonical_model(
    schema: FileSchema,
    expected_detail_type: type[object],
) -> None:
    eligible = _eligible(schema)
    result = _engine().transform(record_result_from_eligible(eligible))
    run_id = uuid.uuid4()

    root, detail, outcome = build_success_bundle(
        canonicalization_run_id=run_id,
        eligible=eligible,
        result=result,
        recorded_at=NOW,
    )

    assert isinstance(root, CanonicalRecord)
    assert root.canonicalization_run_id == run_id
    assert root.source_record_id == eligible.raw_record_id
    assert root.ingestion_validation_result_id == eligible.validation_result_id
    assert root.canonical_record_type == expected_detail_type.__name__
    assert isinstance(detail, expected_detail_type)
    assert detail.canonical_record_id == root.canonical_record_id
    assert detail.canonical_record_type == root.canonical_record_type
    assert isinstance(outcome, TransformationOutcomeRow)
    assert outcome.canonicalization_run_id == run_id
    assert outcome.source_record_id == eligible.raw_record_id
    assert outcome.ingestion_validation_result_id == eligible.validation_result_id
    assert outcome.outcome == "CANONICALIZED"
    assert outcome.canonical_record_id == root.canonical_record_id
    assert outcome.failure_stage is None
    assert outcome.failure_code is None
    assert outcome.failure_message is None
    assert outcome.failure_field_name is None
    assert outcome.failure_original_value is None
    assert outcome.recorded_at == NOW


def test_build_success_bundle_maps_unavailable_fields_and_exact_decimals() -> None:
    engine = _engine()
    payment_eligible = _eligible(PAYMENTS)
    payment_root, payment_detail, _ = build_success_bundle(
        canonicalization_run_id=uuid.uuid4(),
        eligible=payment_eligible,
        result=engine.transform(record_result_from_eligible(payment_eligible)),
        recorded_at=NOW,
    )
    bank_eligible = _eligible(BANK_TRANSACTIONS)
    bank_root, bank_detail, _ = build_success_bundle(
        canonicalization_run_id=uuid.uuid4(),
        eligible=bank_eligible,
        result=engine.transform(record_result_from_eligible(bank_eligible)),
        recorded_at=NOW,
    )

    assert isinstance(payment_detail, CanonicalPaymentEvent)
    assert payment_detail.canonical_record_id == payment_root.canonical_record_id
    assert payment_detail.merchant_order_reference is None
    assert payment_detail.merchant_order_reference_available is False
    assert payment_detail.event_amount == Decimal("100.00")
    assert isinstance(bank_detail, CanonicalBankTransaction)
    assert bank_detail.canonical_record_id == bank_root.canonical_record_id
    assert bank_detail.value_date is None
    assert bank_detail.value_date_available is False
    assert bank_detail.bank_reference == "BNK-REF-1"
    assert bank_detail.bank_reference_available is True
    assert bank_detail.narrative == "SETTLEMENT SET-1"
    assert bank_detail.narrative_available is True


def test_build_failed_outcome_preserves_stage_code_message_and_field_context() -> None:
    eligible = _eligible(ORDERS, cells=_eligible(ORDERS).cells[:-1])
    result = _engine().transform(record_result_from_eligible(eligible))
    run_id = uuid.uuid4()

    outcome = build_failed_outcome(
        canonicalization_run_id=run_id,
        eligible=eligible,
        result=result,
        recorded_at=NOW,
    )

    assert outcome.canonicalization_run_id == run_id
    assert outcome.source_record_id == eligible.raw_record_id
    assert outcome.ingestion_validation_result_id == eligible.validation_result_id
    assert outcome.outcome == "TRANSFORMATION_FAILED"
    assert outcome.canonical_record_id is None
    assert outcome.failure_stage == "parsing"
    assert outcome.failure_code == FAILURE_CODE_INVALID_SOURCE_SHAPE
    assert outcome.failure_message
    assert outcome.failure_field_name is None
    assert outcome.failure_original_value is None


def test_build_failed_outcome_records_type_conversion_field_and_original_value() -> None:
    values = dict(_values()[ORDERS.file_name])
    values["order_amount"] = "not-a-decimal"
    eligible = _eligible(ORDERS, values)
    result = _engine().transform(record_result_from_eligible(eligible))

    outcome = build_failed_outcome(
        canonicalization_run_id=uuid.uuid4(),
        eligible=eligible,
        result=result,
        recorded_at=NOW,
    )

    assert outcome.failure_stage == "type_conversion"
    assert outcome.failure_code == "amount_invalid"
    assert "order_amount" in (outcome.failure_message or "")
    assert outcome.failure_field_name == "order_amount"
    assert outcome.failure_original_value == "not-a-decimal"


def test_failed_outcome_builder_preserves_distinct_source_and_target_field_context() -> None:
    eligible = _eligible(ORDERS)
    failure = TransformationFailure(
        stage=TransformationStage.FIELD_MAPPING,
        code="mapping_error",
        message="mapping failed",
        source_file=ORDERS.file_name,
        target_model="CanonicalOrder",
        source_field="order_reference",
        target_field="order_amount",
        original_value="bad",
    )
    result = TransformationResult.failed(
        source=_engine().transform(record_result_from_eligible(eligible)).source,
        failure=failure,
    )

    outcome = build_failed_outcome(
        canonicalization_run_id=uuid.uuid4(),
        eligible=eligible,
        result=result,
        recorded_at=NOW,
    )

    assert outcome.failure_stage == "field_mapping"
    assert outcome.failure_field_name == "order_reference -> order_amount"
    assert outcome.failure_original_value == "bad"


def test_result_builders_reject_mismatched_outcome_kinds() -> None:
    eligible = _eligible(ORDERS)
    result = _engine().transform(record_result_from_eligible(eligible))

    with pytest.raises(ValueError):
        build_success_bundle(
            canonicalization_run_id=uuid.uuid4(),
            eligible=eligible,
            result=TransformationResult.failed(
                source=result.source,
                failure=TransformationFailure(
                    stage=TransformationStage.PARSING,
                    code="invalid_source_shape",
                    message="bad shape",
                    source_file=ORDERS.file_name,
                    target_model="CanonicalOrder",
                ),
            ),
            recorded_at=NOW,
        )
    with pytest.raises(ValueError):
        build_failed_outcome(
            canonicalization_run_id=uuid.uuid4(),
            eligible=eligible,
            result=result,
            recorded_at=NOW,
        )
    assert result.outcome is TransformationOutcome.CANONICALIZED
