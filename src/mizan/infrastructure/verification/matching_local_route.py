"""Local-only Phase 8.8 matching verification route.

The route seeds controlled synthetic canonical evidence into PostgreSQL, runs
both supported boundaries across two independent scopes, verifies expected
outcomes, eligibility, evidence, provenance, and determinism, and records a
local JSON result. It uses no real data and never mutates source records.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    MatchingRunExecutionResult,
    execute_matching_run,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    start_matching_run,
)
from mizan.domain.matching.contracts import (
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.engine import (
    REASON_AMOUNT_OUTSIDE_TOLERANCE,
    REASON_NO_COUNTERPART,
)
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    MappingConfigurationVersion,
    TransformationOutcome,
)
from mizan.infrastructure.database.models.ingestion import (
    ProcessingRun,
    ValidationResult,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    CandidateSet,
    CandidateSetMember,
    ComparisonUnitMember,
    EvidenceMarker,
    EvidencePacket,
    EvidenceReference,
    MatchGroup,
    MatchGroupMember,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.matching import ComparisonUnit as ComparisonUnitModel
from mizan.infrastructure.database.repositories.canonical_records import (
    CanonicalRecordRepository,
)
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionRepository,
    NewRawRecord,
    NewSourceFile,
)
from mizan.infrastructure.processing.matching_rules import build_matching_rule_payload

FIXED_NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
BOUNDARIES = (
    ReconciliationBoundary.ORDERS_TO_PAYMENTS,
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
)


@dataclass(frozen=True)
class CanonicalSpec:
    label: str
    file_name: str
    source_category: str
    record_type: str
    detail_fields: dict[str, object]


@dataclass(frozen=True)
class ExpectedUnit:
    boundary: ReconciliationBoundary
    labels: frozenset[str]
    eligibility: UnitEligibility
    disposition: str | None
    reason_code: str | None
    composition: RelationshipComposition | None = None


@dataclass(frozen=True)
class LocalVerificationFixture:
    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    record_ids_by_label: dict[str, uuid.UUID]
    label_by_record_id: dict[uuid.UUID, str]


def _order(label: str, file_name: str, status: str, amount: str, reference: str) -> CanonicalSpec:
    return CanonicalSpec(
        label=label,
        file_name=file_name,
        source_category="Orders",
        record_type="CanonicalOrder",
        detail_fields={
            "order_id": label,
            "order_reference": reference,
            "order_created_at": FIXED_NOW - timedelta(days=1),
            "order_status": status,
            "order_amount": Decimal(amount),
            "currency": "EGP",
        },
    )


def _payment(
    label: str,
    file_name: str,
    event_type: str,
    event_status: str,
    amount: str,
    gateway_reference: str,
    merchant_reference: str | None,
) -> CanonicalSpec:
    return CanonicalSpec(
        label=label,
        file_name=file_name,
        source_category="Payment Transactions",
        record_type="CanonicalPaymentEvent",
        detail_fields={
            "payment_id": label,
            "event_type": event_type,
            "event_status": event_status,
            "event_amount": Decimal(amount),
            "currency": "EGP",
            "gateway_reference": gateway_reference,
            "event_timestamp": FIXED_NOW,
            "merchant_order_reference": merchant_reference,
            "merchant_order_reference_available": merchant_reference is not None,
        },
    )


def _batch(
    label: str,
    file_name: str,
    *,
    line_detail_available: bool,
    adjustment: str = "0.00",
    residual: str = "0.00",
    gross: str = "1000.00",
    net: str = "1000.00",
) -> CanonicalSpec:
    return CanonicalSpec(
        label=label,
        file_name=file_name,
        source_category="Gateway Settlements",
        record_type="CanonicalSettlementBatch",
        detail_fields={
            "settlement_batch_id": label,
            "settlement_date": date(2026, 1, 2),
            "gross_amount": Decimal(gross),
            "documented_fee_amount": Decimal("0.00"),
            "documented_adjustment_amount": Decimal(adjustment),
            "unexplained_residual_amount": Decimal(residual),
            "net_payout": Decimal(net),
            "currency": "EGP",
            "line_detail_available": line_detail_available,
        },
    )


def _line(
    label: str,
    file_name: str,
    batch_id: str,
    line_type: str,
    amount: str,
    gateway_reference: str,
) -> CanonicalSpec:
    return CanonicalSpec(
        label=label,
        file_name=file_name,
        source_category="Gateway Settlements",
        record_type="CanonicalSettlementLine",
        detail_fields={
            "settlement_line_id": label,
            "settlement_batch_id": batch_id,
            "gateway_reference": gateway_reference,
            "line_type": line_type,
            "line_amount": Decimal(amount),
            "currency": "EGP",
        },
    )


def build_local_scopes() -> list[dict[str, object]]:
    return [
        {
            "scope_id": "scope-a",
            "gateway_id": "gateway-a",
            "bank_account_reference": "bank-account-a",
            "source_files": [
                {"supplied_file_name": "scope-a-orders.csv", "source_category": "Orders"},
                {
                    "supplied_file_name": "scope-a-payments.csv",
                    "source_category": "Payment Transactions",
                },
                {
                    "supplied_file_name": "scope-a-settlements.csv",
                    "source_category": "Gateway Settlements",
                },
                {
                    "supplied_file_name": "scope-a-settlement-lines.csv",
                    "source_category": "Gateway Settlements",
                },
            ],
        },
        {
            "scope_id": "scope-b",
            "gateway_id": "gateway-b",
            "bank_account_reference": "bank-account-b",
            "source_files": [
                {"supplied_file_name": "scope-b-orders.csv", "source_category": "Orders"},
                {
                    "supplied_file_name": "scope-b-payments.csv",
                    "source_category": "Payment Transactions",
                },
                {
                    "supplied_file_name": "scope-b-settlements.csv",
                    "source_category": "Gateway Settlements",
                },
                {
                    "supplied_file_name": "scope-b-settlement-lines.csv",
                    "source_category": "Gateway Settlements",
                },
            ],
        },
    ]


def build_local_canonical_specs() -> list[CanonicalSpec]:
    a_orders = "scope-a-orders.csv"
    a_payments = "scope-a-payments.csv"
    a_batches = "scope-a-settlements.csv"
    a_lines = "scope-a-settlement-lines.csv"
    b_orders = "scope-b-orders.csv"
    b_payments = "scope-b-payments.csv"
    b_batches = "scope-b-settlements.csv"
    b_lines = "scope-b-settlement-lines.csv"
    return [
        # Scope A: Orders ↔ Payments cases.
        _order("O-A1", a_orders, "confirmed", "100.00", "REF-A1"),
        _order("O-A2", a_orders, "confirmed", "200.00", "REF-A2"),
        _order("O-A3", a_orders, "confirmed", "300.00", "REF-A3"),
        _order("O-A4", a_orders, "confirmed", "400.00", "REF-A4"),
        _order("O-A5", a_orders, "cancelled", "500.00", "REF-A5"),
        _order("O-A6", a_orders, "fulfilled", "60.00", "REF-A6"),
        _payment("P-A1", a_payments, "capture", "captured", "100.00", "GW-A1", "REF-A1"),
        _payment("P-A2", a_payments, "capture", "captured", "200.00", "GW-A2", None),
        _payment("P-A3a", a_payments, "capture", "captured", "300.00", "GW-A3", "REF-A3"),
        _payment("P-A3b", a_payments, "capture", "captured", "300.00", "GW-A3B", "REF-A3"),
        _payment("P-A4", a_payments, "capture", "captured", "350.00", "GW-A4", "REF-A4"),
        _payment("P-AX", a_payments, "capture", "captured", "60.00", "GW-SHARED", "REF-A6"),
        _payment(
            "P-A-REFUND",
            a_payments,
            "refund",
            "refunded",
            "999.00",
            "GW-A-REFUND",
            "REF-A1",
        ),
        _payment(
            "P-A-AUTH",
            a_payments,
            "authorization",
            "approved",
            "100.00",
            "GW-A-AUTH",
            "REF-A1",
        ),
        # Scope A: Payments ↔ Gateway Settlement Lines cases.
        _batch("B-A1", a_batches, line_detail_available=True),
        _batch("B-A-NOLINE", a_batches, line_detail_available=False),
        _batch(
            "B-A-ADJ",
            a_batches,
            line_detail_available=True,
            adjustment="10.00",
            gross="1010.00",
            net="1010.00",
        ),
        _line("L-A1", a_lines, "B-A1", "capture", "100.00", "GW-A1"),
        _line("L-A2", a_lines, "B-A1", "capture", "200.00", "GW-A2"),
        _line("L-A3a", a_lines, "B-A1", "capture", "300.00", "GW-A3"),
        _line("L-A3B1", a_lines, "B-A1", "capture", "300.00", "GW-A3B"),
        _line("L-A3B2", a_lines, "B-A1", "capture", "300.00", "GW-A3B"),
        _line("L-A4", a_lines, "B-A1", "capture", "350.00", "GW-A4"),
        _line("L-AX", a_lines, "B-A1", "capture", "60.00", "GW-SHARED"),
        _line("L-A-EXTRA", a_lines, "B-A1", "capture", "80.00", "GW-EXTRA"),
        _line("L-A-REFUND", a_lines, "B-A1", "refund", "999.00", "GW-A-REFUND"),
        # Scope B: independent scope isolation and shared gateway reference cases.
        _order("O-B1", b_orders, "confirmed", "100.00", "REF-B1"),
        _order("O-B2", b_orders, "fulfilled", "61.00", "REF-B2"),
        _payment("P-B1", b_payments, "capture", "captured", "100.00", "GW-B1", "REF-B1"),
        _payment(
            "P-B-CROSS",
            b_payments,
            "capture",
            "captured",
            "100.00",
            "GW-B-CROSS",
            "REF-A1",
        ),
        _payment("P-BX", b_payments, "capture", "captured", "61.00", "GW-SHARED", "REF-B2"),
        _batch("B-B1", b_batches, line_detail_available=True),
        _line("L-B1", b_lines, "B-B1", "capture", "100.00", "GW-B1"),
        _line("L-BX", b_lines, "B-B1", "capture", "61.00", "GW-SHARED"),
    ]


def build_expected_units() -> tuple[ExpectedUnit, ...]:
    op = ReconciliationBoundary.ORDERS_TO_PAYMENTS
    ps = ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS
    return (
        ExpectedUnit(
            op,
            frozenset({"O-A1", "P-A1"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
            RelationshipComposition.ONE_TO_ONE,
        ),
        ExpectedUnit(
            op,
            frozenset({"O-A2"}),
            UnitEligibility.ELIGIBLE,
            "Unmatched / Exception",
            REASON_NO_COUNTERPART,
        ),
        ExpectedUnit(
            op,
            frozenset({"O-A3", "P-A3a", "P-A3b"}),
            UnitEligibility.ELIGIBLE,
            "Ambiguous Candidate",
            "multiple_exact_key_candidates",
            RelationshipComposition.ONE_TO_MANY,
        ),
        ExpectedUnit(
            op,
            frozenset({"O-A4", "P-A4"}),
            UnitEligibility.ELIGIBLE,
            "Unmatched / Exception",
            REASON_AMOUNT_OUTSIDE_TOLERANCE,
            RelationshipComposition.ONE_TO_ONE,
        ),
        ExpectedUnit(op, frozenset({"O-A5"}), UnitEligibility.INELIGIBLE, None, None),
        ExpectedUnit(
            op,
            frozenset({"O-A6", "P-AX"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(op, frozenset({"P-A2"}), UnitEligibility.UNDETERMINED, None, None),
        ExpectedUnit(
            op,
            frozenset({"O-B1", "P-B1"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            op,
            frozenset({"O-B2", "P-BX"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            op,
            frozenset({"P-B-CROSS"}),
            UnitEligibility.ELIGIBLE,
            "Unmatched / Exception",
            REASON_NO_COUNTERPART,
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-A1", "L-A1"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-A2", "L-A2"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-A3a", "L-A3a"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-A3b", "L-A3B1", "L-A3B2"}),
            UnitEligibility.ELIGIBLE,
            "Ambiguous Candidate",
            "multiple_exact_key_candidates",
            RelationshipComposition.ONE_TO_MANY,
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-A4", "L-A4"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-AX", "L-AX"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-B1", "L-B1"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-BX", "L-BX"}),
            UnitEligibility.ELIGIBLE,
            "Confirmed Match",
            "exact_key_and_amount_confirmed",
        ),
        ExpectedUnit(
            ps,
            frozenset({"P-B-CROSS"}),
            UnitEligibility.ELIGIBLE,
            "Unmatched / Exception",
            REASON_NO_COUNTERPART,
        ),
        ExpectedUnit(
            ps,
            frozenset({"L-A-EXTRA"}),
            UnitEligibility.ELIGIBLE,
            "Unmatched / Exception",
            REASON_NO_COUNTERPART,
        ),
    )


EXPECTED_EXCLUDED_REASONS = {
    "non_capture_payment": 2,
    "non_capture_settlement_line": 1,
    "settlement_batch_without_line_detail": 1,
    "settlement_batch_adjustment_or_residual": 1,
}


def seed_local_verification_context(
    session_factory: sessionmaker[Session],
    *,
    now: datetime = FIXED_NOW,
) -> LocalVerificationFixture:
    """Create one complete run-scoped context with two scopes and both boundaries."""
    ingestion = IngestionRepository(session_factory)
    rule_payload = build_matching_rule_payload(scopes=build_local_scopes())
    rule_version_id = ingestion.insert_rule_configuration_version(
        version_label=f"phase-8.8-local-verification-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=rule_payload,
        provisional_label="Phase 8.8 local verification fixture",
        declared_at=now,
    )

    specs = build_local_canonical_specs()
    specs_by_file: dict[str, list[CanonicalSpec]] = {}
    for spec in specs:
        specs_by_file.setdefault(spec.file_name, []).append(spec)

    new_files: list[NewSourceFile] = []
    for file_name, file_specs in specs_by_file.items():
        content = ("label\n" + "\n".join(spec.label for spec in file_specs) + "\n").encode()
        new_files.append(
            NewSourceFile(
                supplied_file_name=file_name,
                source_category=file_specs[0].source_category,
                file_content=content,
                size_bytes=len(content),
                sha256=hashlib.sha256(content).hexdigest(),
                extracted_header=("label",),
                records=tuple(
                    NewRawRecord(
                        record_ordinal=index + 1,
                        source_row_number=index + 2,
                        cells=(spec.label,),
                    )
                    for index, spec in enumerate(file_specs)
                ),
            )
        )
    snapshot_id = ingestion.insert_snapshot(
        declared_at=now,
        supplied_reference="phase-8.8-local-verification",
        period_context=None,
        files=tuple(new_files),
    )
    snapshot = ingestion.get_snapshot(snapshot_id)
    assert snapshot is not None
    raw_ids_by_file: dict[str, list[uuid.UUID]] = {
        file.supplied_file_name: [record.record_id for record in file.records]
        for file in snapshot.files
    }

    ingestion_run_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    validation_rows: list[ValidationResult] = []
    validation_id_by_label: dict[str, uuid.UUID] = {}
    raw_id_by_label: dict[str, uuid.UUID] = {}
    for file_name, file_specs in specs_by_file.items():
        raw_ids = raw_ids_by_file[file_name]
        assert len(raw_ids) == len(file_specs)
        for spec, raw_id in zip(file_specs, raw_ids, strict=True):
            validation_id = uuid.uuid4()
            validation_id_by_label[spec.label] = validation_id
            raw_id_by_label[spec.label] = raw_id
            validation_rows.append(
                ValidationResult(
                    result_id=validation_id,
                    run_id=ingestion_run_id,
                    snapshot_id=snapshot_id,
                    subject_kind="record",
                    source_file_id=None,
                    raw_record_id=raw_id,
                    outcome="valid",
                    recorded_at=now,
                )
            )

    with session_scope(session_factory) as session:
        session.add(
            ProcessingRun(
                run_id=ingestion_run_id,
                snapshot_id=snapshot_id,
                rule_version_id=rule_version_id,
                started_at=now,
                run_status="finalized",
                finalized_at=now,
            )
        )
        session.flush()
        session.add(
            MappingConfigurationVersion(
                mapping_version_id=mapping_version_id,
                version_label=f"phase-8.8-local-verification-mapping-{uuid.uuid4()}",
                configuration_format_version="1",
                definition_payload={
                    "scope": "canonicalization_mapping",
                    "canonical_contract_version": "1",
                    "source_schemas": [],
                },
                definition_sha256=hashlib.sha256(b"phase-8.8-local-verification").hexdigest(),
                declared_at=now,
            )
        )
        session.flush()
        session.add(
            CanonicalizationRun(
                canonicalization_run_id=canonicalization_run_id,
                ingestion_run_id=ingestion_run_id,
                mapping_version_id=mapping_version_id,
                started_at=now,
                run_status="RUNNING",
                finalized_at=None,
            )
        )
        session.flush()
        session.add_all(validation_rows)
        session.flush()

    canonical_repo = CanonicalRecordRepository(session_factory)
    record_ids_by_label: dict[str, uuid.UUID] = {}
    for spec in specs:
        canonical_id = uuid.uuid4()
        record_ids_by_label[spec.label] = canonical_id
        root = CanonicalRecord(
            canonical_record_id=canonical_id,
            canonicalization_run_id=canonicalization_run_id,
            source_record_id=raw_id_by_label[spec.label],
            ingestion_validation_result_id=validation_id_by_label[spec.label],
            canonical_record_type=spec.record_type,
        )
        if spec.record_type == "CanonicalOrder":
            detail = CanonicalOrder(
                canonical_record_id=canonical_id,
                canonical_record_type=spec.record_type,
                **spec.detail_fields,
            )
        elif spec.record_type == "CanonicalPaymentEvent":
            detail = CanonicalPaymentEvent(
                canonical_record_id=canonical_id,
                canonical_record_type=spec.record_type,
                **spec.detail_fields,
            )
        elif spec.record_type == "CanonicalSettlementBatch":
            detail = CanonicalSettlementBatch(
                canonical_record_id=canonical_id,
                canonical_record_type=spec.record_type,
                **spec.detail_fields,
            )
        else:
            detail = CanonicalSettlementLine(
                canonical_record_id=canonical_id,
                canonical_record_type=spec.record_type,
                **spec.detail_fields,
            )
        outcome = TransformationOutcome(
            outcome_id=uuid.uuid4(),
            canonicalization_run_id=canonicalization_run_id,
            source_record_id=raw_id_by_label[spec.label],
            ingestion_validation_result_id=validation_id_by_label[spec.label],
            outcome="CANONICALIZED",
            canonical_record_id=canonical_id,
            failure_stage=None,
            failure_code=None,
            failure_message=None,
            failure_field_name=None,
            failure_original_value=None,
            recorded_at=now,
        )
        canonical_repo.insert_successful_record(
            canonical_record=root,
            details=(detail,),
            outcome=outcome,
        )

    with session_scope(session_factory) as session:
        run_row = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run_row is not None
        run_row.run_status = "COMPLETED"
        run_row.finalized_at = now
        session.flush()

    return LocalVerificationFixture(
        snapshot_id=snapshot_id,
        ingestion_run_id=ingestion_run_id,
        canonicalization_run_id=canonicalization_run_id,
        rule_version_id=rule_version_id,
        record_ids_by_label=record_ids_by_label,
        label_by_record_id={record_id: label for label, record_id in record_ids_by_label.items()},
    )


def _run_signature(
    result: MatchingRunExecutionResult,
    fixture: LocalVerificationFixture,
) -> list[dict[str, object]]:
    signature: list[dict[str, object]] = []
    for unit_result in result.evaluation.unit_results:
        unit = unit_result.unit
        outcome = unit_result.outcome
        signature.append(
            {
                "boundary": unit.boundary.value,
                "members": sorted(
                    fixture.label_by_record_id[member.canonical_record_id]
                    for member in unit.members
                ),
                "composition": unit.composition.value,
                "eligibility": unit.eligibility.value,
                "eligibility_basis": unit.eligibility_basis,
                "disposition": outcome.disposition.value if outcome else None,
                "reason_code": outcome.reason_code if outcome else None,
                "composition_members": sorted(
                    fixture.label_by_record_id[record_id]
                    for record_id in (outcome.composition_member_ids if outcome else ())
                ),
            }
        )
    signature.sort(key=lambda item: (item["boundary"], item["members"]))
    return signature


def _verify_persisted_result(
    session_factory: sessionmaker[Session],
    result: MatchingRunExecutionResult,
    fixture: LocalVerificationFixture,
) -> dict[str, object]:
    checks: dict[str, object] = {}
    run_id = result.matching_run_id
    with session_factory() as session:
        units = session.scalars(
            select(ComparisonUnitModel).where(ComparisonUnitModel.matching_run_id == run_id)
        ).all()
        unit_ids = [unit.comparison_unit_id for unit in units]
        members = session.scalars(
            select(ComparisonUnitMember).where(
                ComparisonUnitMember.comparison_unit_id.in_(tuple(unit_ids))
            )
        ).all()
        members_by_unit: dict[uuid.UUID, set[uuid.UUID]] = {}
        for member in members:
            members_by_unit.setdefault(member.comparison_unit_id, set()).add(
                member.canonical_record_id
            )
        outcomes = session.scalars(
            select(BoundaryOutcome).where(BoundaryOutcome.matching_run_id == run_id)
        ).all()
        outcome_by_unit = {outcome.comparison_unit_id: outcome for outcome in outcomes}
        match_groups = session.scalars(
            select(MatchGroup).where(MatchGroup.matching_run_id == run_id)
        ).all()
        match_group_id_by_outcome = {
            group.boundary_outcome_id: group.match_group_id for group in match_groups
        }
        candidate_sets = session.scalars(
            select(CandidateSet).where(CandidateSet.matching_run_id == run_id)
        ).all()
        candidate_set_id_by_outcome = {
            candidate_set.boundary_outcome_id: candidate_set.candidate_set_id
            for candidate_set in candidate_sets
        }
        packets = session.scalars(
            select(EvidencePacket).where(EvidencePacket.matching_run_id == run_id)
        ).all()
        packet_by_outcome = {packet.boundary_outcome_id: packet for packet in packets}
        references = session.scalars(
            select(EvidenceReference).where(EvidenceReference.matching_run_id == run_id)
        ).all()
        refs_by_packet: dict[uuid.UUID, list[EvidenceReference]] = {}
        for reference in references:
            refs_by_packet.setdefault(reference.evidence_packet_id, []).append(reference)
        markers = session.scalars(
            select(EvidenceMarker).where(EvidenceMarker.matching_run_id == run_id)
        ).all()
        markers_by_packet: dict[uuid.UUID, list[EvidenceMarker]] = {}
        for marker in markers:
            markers_by_packet.setdefault(marker.evidence_packet_id, []).append(marker)
        target_ids = [reference.target_id for reference in references]
        targets = (
            session.scalars(
                select(ReferenceTarget).where(ReferenceTarget.target_id.in_(tuple(target_ids)))
            ).all()
            if target_ids
            else []
        )
        targets_by_id = {target.target_id: target for target in targets}
        group_members = session.scalars(
            select(MatchGroupMember).where(MatchGroupMember.matching_run_id == run_id)
        ).all()
        group_members_by_group: dict[uuid.UUID, set[uuid.UUID]] = {}
        for member in group_members:
            group_members_by_group.setdefault(member.match_group_id, set()).add(
                member.canonical_record_id
            )
        candidate_members = session.scalars(
            select(CandidateSetMember).where(CandidateSetMember.matching_run_id == run_id)
        ).all()
        candidate_members_by_set: dict[uuid.UUID, set[uuid.UUID]] = {}
        for member in candidate_members:
            candidate_members_by_set.setdefault(member.candidate_set_id, set()).add(
                member.canonical_record_id
            )

    expected = build_expected_units()
    assert len(units) == len(expected), f"unit count mismatch: {len(units)} != {len(expected)}"
    actual_by_key: dict[tuple[str, frozenset[str], UnitEligibility], ExpectedUnit] = {}
    for unit in units:
        labels = frozenset(
            fixture.label_by_record_id[record_id]
            for record_id in members_by_unit[unit.comparison_unit_id]
        )
        actual_by_key[(unit.boundary, labels, UnitEligibility(unit.eligibility_state))] = (
            ExpectedUnit(unit.boundary, labels, UnitEligibility(unit.eligibility_state), None, None)
        )

    for expected_unit in expected:
        key = (expected_unit.boundary.value, expected_unit.labels, expected_unit.eligibility)
        assert key in actual_by_key, f"missing expected unit: {expected_unit}"
        unit_id = next(
            unit.comparison_unit_id
            for unit in units
            if unit.boundary == expected_unit.boundary.value
            and UnitEligibility(unit.eligibility_state) is expected_unit.eligibility
            and frozenset(
                fixture.label_by_record_id[record_id]
                for record_id in members_by_unit[unit.comparison_unit_id]
            )
            == expected_unit.labels
        )
        outcome = outcome_by_unit.get(unit_id)
        if expected_unit.disposition is None:
            assert outcome is None, f"unexpected outcome for {expected_unit.labels}"
            continue
        assert outcome is not None, f"missing outcome for {expected_unit.labels}"
        assert outcome.disposition == expected_unit.disposition, (
            f"disposition mismatch for {expected_unit.labels}: "
            f"{outcome.disposition} != {expected_unit.disposition}"
        )
        assert outcome.reason_code == expected_unit.reason_code, (
            f"reason mismatch for {expected_unit.labels}: "
            f"{outcome.reason_code} != {expected_unit.reason_code}"
        )
        assert outcome.disposition_provenance == "engine_evaluated"
        if expected_unit.composition is not None:
            unit_row = next(unit for unit in units if unit.comparison_unit_id == unit_id)
            assert unit_row.composition == expected_unit.composition.value
        # Evidence packet and provenance checks.
        packet = packet_by_outcome.get(outcome.boundary_outcome_id)
        assert packet is not None, f"missing evidence packet for {expected_unit.labels}"
        packet_refs = refs_by_packet.get(packet.evidence_packet_id, [])
        packet_markers = markers_by_packet.get(packet.evidence_packet_id, [])
        assert packet_refs, f"empty evidence references for {expected_unit.labels}"
        canonical_target_count = 0
        has_unit_target = False
        has_run_target = False
        for reference in packet_refs:
            target = targets_by_id[reference.target_id]
            if target.target_kind == "canonical_record":
                canonical_target_count += 1
            elif target.target_kind == "comparison_unit":
                has_unit_target = target.comparison_unit_id == unit_id
            elif target.target_kind == "reconciliation_run":
                has_run_target = target.matching_run_id == run_id
        assert canonical_target_count == len(
            expected_unit.labels
        ), f"canonical evidence reference mismatch for {expected_unit.labels}"
        assert has_unit_target and has_run_target
        match_group_id = match_group_id_by_outcome.get(outcome.boundary_outcome_id)
        candidate_set_id = candidate_set_id_by_outcome.get(outcome.boundary_outcome_id)
        if outcome.disposition == "Ambiguous Candidate":
            assert candidate_set_id is not None and match_group_id is None
            assert candidate_members_by_set.get(candidate_set_id, set()) == members_by_unit[unit_id]
            assert any(marker.marker_kind == "unresolved" for marker in packet_markers)
        elif outcome.disposition == "Unmatched / Exception":
            assert match_group_id is None and candidate_set_id is None
            assert packet_markers, f"missing unmatched marker for {expected_unit.labels}"
        elif outcome.disposition == "Confirmed Match":
            assert match_group_id is not None and candidate_set_id is None
            assert group_members_by_group.get(match_group_id, set()) == members_by_unit[unit_id]

    assert len(outcomes) == sum(1 for item in expected if item.disposition is not None)
    assert len(packets) == len(outcomes)
    assert all(outcome.disposition_provenance == "engine_evaluated" for outcome in outcomes)
    checks["stored_units"] = len(units)
    checks["stored_outcomes"] = len(outcomes)
    checks["stored_evidence_packets"] = len(packets)
    checks["stored_evidence_references"] = len(references)
    checks["stored_evidence_markers"] = len(markers)
    checks["stored_reference_targets"] = len(targets)
    return checks


def run_local_matching_verification(
    session_factory: sessionmaker[Session],
    *,
    result_path: Path | None = None,
) -> dict[str, Any]:
    """Run the full local verification route twice and record its local result."""
    fixture = seed_local_verification_context(session_factory)

    def execute_once() -> MatchingRunExecutionResult:
        started = start_matching_run(
            StartMatchingRunRequest(
                snapshot_id=fixture.snapshot_id,
                ingestion_run_id=fixture.ingestion_run_id,
                canonicalization_run_id=fixture.canonicalization_run_id,
                rule_version_id=fixture.rule_version_id,
                boundaries=BOUNDARIES,
            ),
            session_factory=session_factory,
            clock=lambda: FIXED_NOW,
        )
        return execute_matching_run(
            ExecuteMatchingRunRequest(matching_run_id=started.matching_run_id),
            session_factory=session_factory,
            clock=lambda: FIXED_NOW,
        )

    first = execute_once()
    first_signature = _run_signature(first, fixture)
    checks = _verify_persisted_result(session_factory, first, fixture)

    summary = first.summary
    assert summary["units_total"] == 20, summary
    assert summary["outcomes_total"] == 18, summary
    assert summary["eligibility"] == {"Eligible": 18, "Ineligible": 1, "Undetermined": 1}, summary
    assert summary["dispositions"] == {
        "Ambiguous Candidate": 2,
        "Confirmed Match": 11,
        "Unmatched / Exception": 5,
    }, summary
    assert summary["excluded_total"] == 5, summary
    assert summary["excluded_reasons"] == EXPECTED_EXCLUDED_REASONS, summary
    assert first.run_status == "PARTIALLY_COMPLETED", first.run_status
    assert first.finalization is not None
    assert first.finalization.run_status == "PARTIALLY_COMPLETED"

    second = execute_once()
    second_signature = _run_signature(second, fixture)
    assert second_signature == first_signature, "matching evaluation is not deterministic"
    assert second.rule_version_id == first.rule_version_id == fixture.rule_version_id

    result: dict[str, Any] = {
        "route": "phase-8.8-matching-local-verification",
        "status": "passed",
        "scopes": ["scope-a", "scope-b"],
        "boundaries": [boundary.value for boundary in BOUNDARIES],
        "rule_version_id": str(fixture.rule_version_id),
        "first_run_id": str(first.matching_run_id),
        "second_run_id": str(second.matching_run_id),
        "first_run_status": first.run_status,
        "second_run_status": second.run_status,
        "summary": summary,
        "persistence_checks": checks,
        "deterministic": second_signature == first_signature,
        "expected_units_verified": len(build_expected_units()),
        "expected_excluded_reasons": EXPECTED_EXCLUDED_REASONS,
    }
    if result_path is not None:
        result_path.parent.mkdir(parents=True, exist_ok=True)
        result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
    return result


__all__ = [
    "EXPECTED_EXCLUDED_REASONS",
    "LocalVerificationFixture",
    "build_expected_units",
    "build_local_canonical_specs",
    "build_local_scopes",
    "run_local_matching_verification",
    "seed_local_verification_context",
]
