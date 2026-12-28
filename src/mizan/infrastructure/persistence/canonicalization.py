"""Adapters from eligible ingestion evidence to canonical persistence models.

The transformation engine is pure and returns canonical model contracts that do
not carry MIZAN-generated identifiers or database rows. This module adapts one
eligible persisted raw record into an engine input and adapts one explicit
transformation result into the approved canonical persistence rows. It performs
no database writes; repositories own transaction boundaries and integrity
guards.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from types import MappingProxyType

from mizan.infrastructure.database.models.canonical import (
    CanonicalBankTransaction as CanonicalBankTransactionRow,
)
from mizan.infrastructure.database.models.canonical import (
    CanonicalOrder as CanonicalOrderRow,
)
from mizan.infrastructure.database.models.canonical import (
    CanonicalPaymentEvent as CanonicalPaymentEventRow,
)
from mizan.infrastructure.database.models.canonical import (
    CanonicalRecord as CanonicalRecordRow,
)
from mizan.infrastructure.database.models.canonical import (
    CanonicalSettlementBatch as CanonicalSettlementBatchRow,
)
from mizan.infrastructure.database.models.canonical import (
    CanonicalSettlementLine as CanonicalSettlementLineRow,
)
from mizan.infrastructure.database.models.canonical import (
    TransformationOutcome as TransformationOutcomeRow,
)
from mizan.infrastructure.database.repositories.canonical_records import CanonicalRecordDetail
from mizan.infrastructure.database.repositories.canonicalization import EligibleRecord
from mizan.infrastructure.ingestion.models import (
    RawRecord,
    RecordResult,
    RecordStatus,
    UnavailableValue,
)
from mizan.infrastructure.ingestion.schemas import SourceCategory
from mizan.infrastructure.processing.transformation.contracts import (
    CanonicalBankTransaction,
    CanonicalModel,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    TransformationFailure,
    TransformationOutcome,
    TransformationResult,
)


def record_result_from_eligible(eligible: EligibleRecord) -> RecordResult:
    """Build the exact valid ingestion result consumed by the transformation engine.

    The raw header/cells snapshot and immutable source location context are
    copied unchanged. Cell-count mismatches remain visible to the engine so it
    can turn them into a record-level parsing failure instead of crashing while
    constructing the input.
    """
    header = eligible.extracted_header if eligible.extracted_header is not None else ()
    cells = eligible.cells
    if len(header) == len(cells):
        values = MappingProxyType(dict(zip(header, cells, strict=True)))
    else:
        values = MappingProxyType({})
    source_category = (
        SourceCategory(eligible.source_category) if eligible.source_category is not None else None
    )
    raw_record = RawRecord(
        file_name=eligible.file_name,
        source_category=source_category,
        snapshot_reference=eligible.snapshot_reference,
        row_number=eligible.source_row_number,
        record_number=eligible.record_ordinal,
        header=header,
        cells=cells,
        values=values,
    )
    return RecordResult(
        raw_record=raw_record,
        status=RecordStatus.VALID,
        parsed_values=MappingProxyType({}),
    )


def _detail_from_model(
    model: CanonicalModel,
    canonical_record_id: uuid.UUID,
) -> CanonicalRecordDetail:
    if isinstance(model, CanonicalOrder):
        return CanonicalOrderRow(
            canonical_record_id=canonical_record_id,
            canonical_record_type=model.canonical_record_type,
            order_id=model.order_id,
            order_reference=model.order_reference,
            order_created_at=model.order_created_at,
            order_status=model.order_status,
            order_amount=model.order_amount,
            currency=model.currency,
        )
    if isinstance(model, CanonicalPaymentEvent):
        merchant_order_reference = (
            None
            if isinstance(model.merchant_order_reference, UnavailableValue)
            else model.merchant_order_reference
        )
        return CanonicalPaymentEventRow(
            canonical_record_id=canonical_record_id,
            canonical_record_type=model.canonical_record_type,
            payment_id=model.payment_id,
            event_type=model.event_type,
            event_status=model.event_status,
            event_amount=model.event_amount,
            currency=model.currency,
            gateway_reference=model.gateway_reference,
            event_timestamp=model.event_timestamp,
            merchant_order_reference=merchant_order_reference,
            merchant_order_reference_available=model.merchant_order_reference_available,
        )
    if isinstance(model, CanonicalSettlementBatch):
        return CanonicalSettlementBatchRow(
            canonical_record_id=canonical_record_id,
            canonical_record_type=model.canonical_record_type,
            settlement_batch_id=model.settlement_batch_id,
            settlement_date=model.settlement_date,
            gross_amount=model.gross_amount,
            documented_fee_amount=model.documented_fee_amount,
            documented_adjustment_amount=model.documented_adjustment_amount,
            unexplained_residual_amount=model.unexplained_residual_amount,
            net_payout=model.net_payout,
            currency=model.currency,
            line_detail_available=model.line_detail_available,
        )
    if isinstance(model, CanonicalSettlementLine):
        return CanonicalSettlementLineRow(
            canonical_record_id=canonical_record_id,
            canonical_record_type=model.canonical_record_type,
            settlement_line_id=model.settlement_line_id,
            settlement_batch_id=model.settlement_batch_id,
            gateway_reference=model.gateway_reference,
            line_type=model.line_type,
            line_amount=model.line_amount,
            currency=model.currency,
        )
    if isinstance(model, CanonicalBankTransaction):
        value_date = None if isinstance(model.value_date, UnavailableValue) else model.value_date
        bank_reference = (
            None if isinstance(model.bank_reference, UnavailableValue) else model.bank_reference
        )
        narrative = None if isinstance(model.narrative, UnavailableValue) else model.narrative
        return CanonicalBankTransactionRow(
            canonical_record_id=canonical_record_id,
            canonical_record_type=model.canonical_record_type,
            bank_transaction_id=model.bank_transaction_id,
            account_reference=model.account_reference,
            posted_amount=model.posted_amount,
            currency=model.currency,
            direction=model.direction,
            posting_date=model.posting_date,
            value_date=value_date,
            value_date_available=model.value_date_available,
            bank_reference=bank_reference,
            bank_reference_available=model.bank_reference_available,
            narrative=narrative,
            narrative_available=model.narrative_available,
        )
    raise ValueError(f"unsupported canonical model type: {type(model).__name__}")


def build_success_bundle(
    *,
    canonicalization_run_id: uuid.UUID,
    eligible: EligibleRecord,
    result: TransformationResult,
    recorded_at: datetime,
) -> tuple[CanonicalRecordRow, CanonicalRecordDetail, TransformationOutcomeRow]:
    """Build root, matching typed detail, and successful outcome rows."""
    if result.outcome is not TransformationOutcome.CANONICALIZED:
        raise ValueError("success bundle requires a CANONICALIZED transformation result")
    if result.canonical_model is None:
        raise ValueError("successful transformation result has no canonical model")
    canonical_model = result.canonical_model
    canonical_record_id = uuid.uuid4()
    root = CanonicalRecordRow(
        canonical_record_id=canonical_record_id,
        canonicalization_run_id=canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        canonical_record_type=canonical_model.canonical_record_type,
    )
    detail = _detail_from_model(canonical_model, canonical_record_id)
    outcome = TransformationOutcomeRow(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        outcome=TransformationOutcome.CANONICALIZED.value,
        canonical_record_id=canonical_record_id,
        failure_stage=None,
        failure_code=None,
        failure_message=None,
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=recorded_at,
    )
    return root, detail, outcome


def _failure_field_context(failure: TransformationFailure) -> str | None:
    """Preserve applicable source/target field context in the outcome field text."""
    source_field = failure.source_field
    target_field = failure.target_field
    if source_field is not None and target_field is not None:
        if source_field == target_field:
            return source_field
        return f"{source_field} -> {target_field}"
    if source_field is not None:
        return source_field
    return target_field


def build_failed_outcome(
    *,
    canonicalization_run_id: uuid.UUID,
    eligible: EligibleRecord,
    result: TransformationResult,
    recorded_at: datetime,
) -> TransformationOutcomeRow:
    """Build one TRANSFORMATION_FAILED outcome without a canonical record link."""
    if result.outcome is not TransformationOutcome.TRANSFORMATION_FAILED:
        raise ValueError("failed outcome builder requires a TRANSFORMATION_FAILED result")
    failure = result.failure
    if failure is None:
        raise ValueError("failed transformation result has no failure details")
    return TransformationOutcomeRow(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        outcome=TransformationOutcome.TRANSFORMATION_FAILED.value,
        canonical_record_id=None,
        failure_stage=failure.stage.value,
        failure_code=failure.code,
        failure_message=failure.message,
        failure_field_name=_failure_field_context(failure),
        failure_original_value=failure.original_value,
        recorded_at=recorded_at,
    )


__all__ = [
    "build_failed_outcome",
    "build_success_bundle",
    "record_result_from_eligible",
]
