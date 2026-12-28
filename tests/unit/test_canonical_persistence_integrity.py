"""Unit tests for successful canonical record bundle guards before database access."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from mizan.infrastructure.database.models.canonical import (
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    TransformationOutcome,
)
from mizan.infrastructure.database.repositories.canonical_records import (
    CanonicalRecordIntegrityError,
    CanonicalRecordRepository,
)

pytestmark = pytest.mark.unit


class _NeverSessionFactory:
    """Fail if a repository reaches PostgreSQL for preflight-invalid input."""

    def __call__(self) -> object:
        raise AssertionError("session factory must not be used for invalid bundles")


def _ids() -> tuple[uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID, uuid.UUID]:
    return (
        uuid.uuid4(),
        uuid.uuid4(),
        uuid.uuid4(),
        uuid.uuid4(),
        uuid.uuid4(),
    )


def _bundle():
    root_id, run_id, source_id, validation_id, outcome_id = _ids()
    now = datetime(2026, 1, 1, tzinfo=UTC)
    root = CanonicalRecord(
        canonical_record_id=root_id,
        canonicalization_run_id=run_id,
        source_record_id=source_id,
        ingestion_validation_result_id=validation_id,
        canonical_record_type="CanonicalOrder",
    )
    detail = CanonicalOrder(
        canonical_record_id=root_id,
        canonical_record_type="CanonicalOrder",
        order_id="ORD-1",
        order_reference="NS-REF-1",
        order_created_at=now,
        order_status="confirmed",
        order_amount=Decimal("100.00"),
        currency="EGP",
    )
    outcome = TransformationOutcome(
        outcome_id=outcome_id,
        canonicalization_run_id=run_id,
        source_record_id=source_id,
        ingestion_validation_result_id=validation_id,
        outcome="CANONICALIZED",
        canonical_record_id=root_id,
        failure_stage=None,
        failure_code=None,
        failure_message=None,
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=now,
    )
    return root, detail, outcome


def _payment_detail(root_id: uuid.UUID) -> CanonicalPaymentEvent:
    return CanonicalPaymentEvent(
        canonical_record_id=root_id,
        canonical_record_type="CanonicalPaymentEvent",
        payment_id="PAY-1",
        event_type="capture",
        event_status="captured",
        event_amount=Decimal("100.00"),
        currency="EGP",
        gateway_reference="GW-1",
        event_timestamp=datetime(2026, 1, 1, tzinfo=UTC),
        merchant_order_reference=None,
        merchant_order_reference_available=False,
    )


def test_repository_public_surface_has_no_update_or_delete_operations() -> None:
    public_methods = {name for name in dir(CanonicalRecordRepository) if not name.startswith("_")}

    assert public_methods == {"insert_successful_record"}


def test_success_bundle_requires_one_successful_outcome() -> None:
    repository = CanonicalRecordRepository(_NeverSessionFactory())  # type: ignore[arg-type]
    root, detail, success_outcome = _bundle()

    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[detail],
            outcome=None,
        )

    failed_outcome = TransformationOutcome(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=root.canonicalization_run_id,
        source_record_id=root.source_record_id,
        ingestion_validation_result_id=root.ingestion_validation_result_id,
        outcome="TRANSFORMATION_FAILED",
        canonical_record_id=None,
        failure_stage="parsing",
        failure_code="invalid_value",
        failure_message="invalid value",
        failure_field_name="order_amount",
        failure_original_value="bad",
        recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[detail],
            outcome=failed_outcome,
        )

    mismatched_outcome = TransformationOutcome(
        outcome_id=success_outcome.outcome_id,
        canonicalization_run_id=success_outcome.canonicalization_run_id,
        source_record_id=success_outcome.source_record_id,
        ingestion_validation_result_id=success_outcome.ingestion_validation_result_id,
        outcome="CANONICALIZED",
        canonical_record_id=uuid.uuid4(),
        failure_stage=None,
        failure_code=None,
        failure_message=None,
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=success_outcome.recorded_at,
    )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[detail],
            outcome=mismatched_outcome,
        )


def test_success_bundle_requires_exactly_one_matching_detail_type() -> None:
    repository = CanonicalRecordRepository(_NeverSessionFactory())  # type: ignore[arg-type]
    root, detail, outcome = _bundle()

    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[],
            outcome=outcome,
        )

    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[detail, detail],
            outcome=outcome,
        )

    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[_payment_detail(root.canonical_record_id)],
            outcome=outcome,
        )

    mismatched_root = CanonicalRecord(
        canonical_record_id=uuid.uuid4(),
        canonicalization_run_id=root.canonicalization_run_id,
        source_record_id=root.source_record_id,
        ingestion_validation_result_id=root.ingestion_validation_result_id,
        canonical_record_type="CanonicalOrder",
    )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=mismatched_root,
            details=[detail],
            outcome=outcome,
        )


def test_success_bundle_rejects_failure_details_on_successful_outcome() -> None:
    repository = CanonicalRecordRepository(_NeverSessionFactory())  # type: ignore[arg-type]
    root, detail, outcome = _bundle()
    outcome.failure_field_name = "order_amount"

    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=root,
            details=[detail],
            outcome=outcome,
        )
