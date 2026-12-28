"""Transactional persistence guard for complete successful canonical records.

The approved design inserts a successful canonical record as one transaction:
the shared ``canonical_record`` root, exactly one matching typed detail row, and
exactly one ``CANONICALIZED`` ``transformation_outcome``. The database enforces
outcome-to-record lineage and detail type matching, while this repository
transaction boundary enforces the converse completeness rules without adding
database triggers. No update or delete method is exposed.
"""

from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import (
    CanonicalBankTransaction,
    CanonicalizationRun,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    TransformationOutcome,
)
from mizan.infrastructure.database.models.ingestion import (
    ProcessingRun,
    RawSourceRecord,
    ValidationResult,
)

CanonicalRecordDetail = (
    CanonicalOrder
    | CanonicalPaymentEvent
    | CanonicalSettlementBatch
    | CanonicalSettlementLine
    | CanonicalBankTransaction
)

_DETAIL_TYPE_BY_CANONICAL_TYPE: dict[str, type[CanonicalRecordDetail]] = {
    "CanonicalOrder": CanonicalOrder,
    "CanonicalPaymentEvent": CanonicalPaymentEvent,
    "CanonicalSettlementBatch": CanonicalSettlementBatch,
    "CanonicalSettlementLine": CanonicalSettlementLine,
    "CanonicalBankTransaction": CanonicalBankTransaction,
}


class CanonicalPersistenceError(RuntimeError):
    """Base error for canonical record persistence operations."""


class CanonicalRecordIntegrityError(CanonicalPersistenceError):
    """Raised when a canonical record bundle violates completeness or lineage."""


def _validate_success_bundle(
    *,
    canonical_record: CanonicalRecord,
    details: Sequence[CanonicalRecordDetail],
    outcome: TransformationOutcome | None,
) -> tuple[CanonicalRecordDetail, TransformationOutcome]:
    if not isinstance(canonical_record, CanonicalRecord):
        raise CanonicalRecordIntegrityError("canonical_record must be a CanonicalRecord")
    expected_detail_type = _DETAIL_TYPE_BY_CANONICAL_TYPE.get(
        canonical_record.canonical_record_type
    )
    if expected_detail_type is None:
        raise CanonicalRecordIntegrityError(
            "canonical_record has unsupported canonical_record_type: "
            f"{canonical_record.canonical_record_type!r}"
        )

    if isinstance(details, str | bytes) or not isinstance(details, Sequence):
        raise CanonicalRecordIntegrityError("details must be a sequence of detail records")
    detail_list = list(details)
    if len(detail_list) != 1:
        raise CanonicalRecordIntegrityError(
            "exactly one matching typed detail record is required for a canonical record"
        )
    detail = detail_list[0]
    if not isinstance(detail, expected_detail_type):
        raise CanonicalRecordIntegrityError(
            f"canonical record type {canonical_record.canonical_record_type!r} "
            f"requires a {expected_detail_type.__name__} detail record"
        )
    if detail.canonical_record_id != canonical_record.canonical_record_id:
        raise CanonicalRecordIntegrityError(
            "detail canonical_record_id does not match the canonical record root"
        )
    if detail.canonical_record_type != canonical_record.canonical_record_type:
        raise CanonicalRecordIntegrityError(
            "detail canonical_record_type does not match the canonical record root"
        )

    if outcome is None:
        raise CanonicalRecordIntegrityError(
            "a canonical record requires one successful transformation outcome"
        )
    if not isinstance(outcome, TransformationOutcome):
        raise CanonicalRecordIntegrityError("outcome must be a TransformationOutcome")
    if outcome.outcome != "CANONICALIZED":
        raise CanonicalRecordIntegrityError(
            "a canonical record requires a CANONICALIZED transformation outcome"
        )
    if outcome.canonical_record_id != canonical_record.canonical_record_id:
        raise CanonicalRecordIntegrityError(
            "successful outcome canonical_record_id does not match the canonical record root"
        )
    if outcome.canonicalization_run_id != canonical_record.canonicalization_run_id:
        raise CanonicalRecordIntegrityError(
            "successful outcome canonicalization_run_id does not match the canonical record root"
        )
    if outcome.source_record_id != canonical_record.source_record_id:
        raise CanonicalRecordIntegrityError(
            "successful outcome source_record_id does not match the canonical record root"
        )
    if outcome.ingestion_validation_result_id != canonical_record.ingestion_validation_result_id:
        raise CanonicalRecordIntegrityError(
            "successful outcome ingestion_validation_result_id does not match "
            "the canonical record root"
        )
    if any(
        value is not None
        for value in (
            outcome.failure_stage,
            outcome.failure_code,
            outcome.failure_message,
            outcome.failure_field_name,
            outcome.failure_original_value,
        )
    ):
        raise CanonicalRecordIntegrityError(
            "a successful transformation outcome must not carry failure details"
        )
    return detail, outcome


def _validate_success_lineage(
    session: Session,
    *,
    canonical_record: CanonicalRecord,
) -> None:
    run = session.get(CanonicalizationRun, canonical_record.canonicalization_run_id)
    if run is None:
        raise CanonicalRecordIntegrityError(
            f"canonicalization run not found: {canonical_record.canonicalization_run_id}"
        )
    if run.run_status != "RUNNING" or run.finalized_at is not None:
        raise CanonicalRecordIntegrityError(
            f"canonicalization run {run.canonicalization_run_id} is not RUNNING"
        )

    ingestion_run = session.get(ProcessingRun, run.ingestion_run_id)
    if ingestion_run is None:
        raise CanonicalRecordIntegrityError(
            f"ingestion run not found for canonicalization run {run.canonicalization_run_id}"
        )
    if ingestion_run.run_status != "finalized" or ingestion_run.finalized_at is None:
        raise CanonicalRecordIntegrityError(
            f"ingestion run {ingestion_run.run_id} is not finalized"
        )

    validation = session.get(ValidationResult, canonical_record.ingestion_validation_result_id)
    if validation is None:
        raise CanonicalRecordIntegrityError(
            "ingestion validation result not found for successful canonical record"
        )
    if (
        validation.run_id != ingestion_run.run_id
        or validation.snapshot_id != ingestion_run.snapshot_id
        or validation.subject_kind != "record"
        or validation.outcome != "valid"
        or validation.raw_record_id != canonical_record.source_record_id
    ):
        raise CanonicalRecordIntegrityError(
            "successful canonical record does not reference a valid record-level ingestion "
            "validation result for the bound ingestion run"
        )

    raw_record = session.get(RawSourceRecord, canonical_record.source_record_id)
    if raw_record is None or raw_record.snapshot_id != ingestion_run.snapshot_id:
        raise CanonicalRecordIntegrityError(
            "successful canonical record source does not belong to the bound snapshot"
        )


class CanonicalRecordRepository:
    """Persist complete successful canonical records atomically."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def insert_successful_record(
        self,
        *,
        canonical_record: CanonicalRecord,
        details: Sequence[CanonicalRecordDetail],
        outcome: TransformationOutcome | None,
    ) -> None:
        """Insert root, matching typed detail, and successful outcome in one transaction."""
        detail, verified_outcome = _validate_success_bundle(
            canonical_record=canonical_record,
            details=details,
            outcome=outcome,
        )
        with session_scope(self._session_factory) as session:
            _validate_success_lineage(session, canonical_record=canonical_record)
            session.add(canonical_record)
            session.flush()
            session.add(detail)
            session.flush()
            session.add(verified_outcome)
            session.flush()


__all__ = [
    "CanonicalPersistenceError",
    "CanonicalRecordDetail",
    "CanonicalRecordIntegrityError",
    "CanonicalRecordRepository",
]
