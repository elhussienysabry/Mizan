"""PostgreSQL integration tests for Phase 8.11 run comparison.

These tests exercise explicit comparison declarations, comparison persistence,
idempotency and attempt rules, refusals and limitations, Q-1/Q-2/Q-3 isolation,
source-run immutability, transaction rollback, concurrency serialisation, schema
guards, and migration downgrade/upgrade preservation against the isolated test
database. They never point at the developer database.
"""

from __future__ import annotations

import hashlib
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    GetRunComparisonRequest,
    GetRunComparisonUseCase,
    ListRunComparisonAttemptsRequest,
    ListRunComparisonAttemptsUseCase,
    RecordComparisonContextError,
    RecordComparisonContextRequest,
    RecordComparisonContextUseCase,
    RequestRunComparisonRequest,
    RequestRunComparisonUseCase,
    RunComparisonError,
)
from mizan.domain.comparison import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    ComparabilityState,
    ComparisonEvaluationError,
    ComparisonInput,
    ComparisonItem,
    CompletionState,
    ConditionComparisonStatus,
    EvidenceAvailability,
    IdentityDefinition,
    IdentityState,
    InconsistencyStatus,
    InitiationOrigin,
    LimitationCode,
    OutcomeClassification,
    PairingResult,
    PeriodContextState,
    RefusalCondition,
    UncomparedGroupKind,
    encode_identity_key,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryEvaluation,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.contracts import (
    BoundaryOutcome as BoundaryOutcomeContract,
)
from mizan.domain.matching.contracts import (
    CandidateSet as CandidateSetContract,
)
from mizan.domain.matching.contracts import (
    ComparisonUnit as ComparisonUnitContract,
)
from mizan.domain.matching.contracts import (
    ComparisonUnitMember as ComparisonUnitMemberContract,
)
from mizan.domain.matching.contracts import (
    MatchGroup as MatchGroupContract,
)
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    MappingConfigurationVersion,
)
from mizan.infrastructure.database.models.comparison import (
    MatchingRunBoundaryEvaluation,
    MatchingRunIdentityBoundaryDeclaration,
    MatchingRunIdentityDefinition,
    RunComparison,
    RunComparisonCondition,
    RunComparisonItem,
    RunComparisonTechnicalCondition,
    RunComparisonUncomparedGroup,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialConditionAmount as FinancialConditionAmountModel,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition as FinancialDiscrepancyConditionModel,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RawSourceRecord,
    RuleConfigurationVersion,
    SourceFile,
    ValidationResult,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome as BoundaryOutcomeModel,
)
from mizan.infrastructure.database.models.matching import (
    CandidateSet as CandidateSetModel,
)
from mizan.infrastructure.database.models.matching import (
    CandidateSetMember,
    EvidenceMarker,
    EvidenceReference,
    MatchGroupMember,
    MatchingRun,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.matching import (
    ComparisonUnit as ComparisonUnitModel,
)
from mizan.infrastructure.database.models.matching import (
    ComparisonUnitMember as ComparisonUnitMemberModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidencePacket as EvidencePacketModel,
)
from mizan.infrastructure.database.models.matching import (
    MatchGroup as MatchGroupModel,
)
from mizan.infrastructure.database.repositories.matching import MatchingRepository
from mizan.infrastructure.database.repositories.run_comparison import (
    RunComparisonIntegrityError,
    RunComparisonRepository,
    RunComparisonStateError,
)
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
ORDERS = ReconciliationBoundary.ORDERS_TO_PAYMENTS
PAYMENTS = ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS
ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"
SHARED_PERIOD = {"from": "2026-01-01", "to": "2026-01-31"}

NEW_TABLES = (
    "matching_run_identity_definition",
    "matching_run_identity_boundary_declaration",
    "matching_run_boundary_evaluation",
    "run_comparison",
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
)

TRUNCATE_TABLES = (
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
    "run_comparison",
    "matching_run_identity_boundary_declaration",
    "matching_run_identity_definition",
    "matching_run_boundary_evaluation",
    "financial_condition_amount",
    "financial_discrepancy_condition",
    "financial_exception_history_event",
    "financial_exception",
    "evidence_marker",
    "evidence_reference",
    "reference_target",
    "evidence_packet",
    "candidate_set_member",
    "candidate_set",
    "match_group_member",
    "match_group",
    "boundary_outcome",
    "comparison_unit_member",
    "comparison_unit",
    "matching_run",
    "transformation_outcome",
    "canonical_bank_transaction",
    "canonical_settlement_line",
    "canonical_settlement_batch",
    "canonical_payment_event",
    "canonical_order",
    "canonical_record",
    "canonicalization_run",
    "mapping_configuration_version",
    "technical_condition",
    "validation_result",
    "raw_source_record",
    "source_file",
    "processing_run",
    "rule_configuration_version",
    "input_snapshot",
)


@dataclass(frozen=True)
class SeededContext:
    snapshot_id: uuid.UUID
    rule_version_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    file_id: uuid.UUID
    order_ids: dict[str, uuid.UUID]
    payment_ids: dict[str, uuid.UUID]


@dataclass(frozen=True)
class UnitSpec:
    key: str
    order_keys: tuple[str, ...]
    payment_keys: tuple[str, ...]
    composition: RelationshipComposition = RelationshipComposition.ONE_TO_ONE
    disposition: BoundaryDisposition = BoundaryDisposition.CONFIRMED_MATCH
    provenance: ProvenanceSource = ProvenanceSource.ENGINE_EVALUATED
    reason_code: str | None = "recorded reason"
    unresolved_marker: str | None = None
    eligibility: UnitEligibility = UnitEligibility.ELIGIBLE


@dataclass(frozen=True)
class OutcomeRef:
    boundary_outcome_id: uuid.UUID
    comparison_unit_id: uuid.UUID
    evidence_packet_id: uuid.UUID | None


@dataclass(frozen=True)
class BuiltRun:
    run_id: uuid.UUID
    outcomes: dict[str, OutcomeRef]
    unit_ids: dict[str, uuid.UUID]


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine, truncate_test_tables) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        truncate_test_tables(connection, TRUNCATE_TABLES)
    return build_session_factory(migrated_engine)


def _seed_rule_version(
    session_factory: sessionmaker[Session],
    *,
    label: str = "rules",
) -> uuid.UUID:
    suffix = uuid.uuid4().hex
    rule_version_id = uuid.uuid4()
    with session_factory() as session:
        session.add(
            RuleConfigurationVersion(
                rule_version_id=rule_version_id,
                version_label=f"matching-rules-{label}-{suffix}",
                configuration_format_version="1",
                definition_payload={"scope": "matching"},
                provisional_label="comparison integration rules",
                declared_at=NOW,
            )
        )
        session.commit()
    return rule_version_id


def _seed_context(
    session_factory: sessionmaker[Session],
    *,
    label: str = "comparison",
    period_context: dict[str, object] | None = None,
    rule_version_id: uuid.UUID | None = None,
    orders: tuple[tuple[str, str], ...] = (("ORD-1", "REF-1"),),
    payments: tuple[tuple[str, str, str | None], ...] = (("PAY-1", "GW-1", "REF-1"),),
) -> SeededContext:
    suffix = uuid.uuid4().hex
    snapshot_id = uuid.uuid4()
    file_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()
    if rule_version_id is None:
        rule_version_id = _seed_rule_version(session_factory, label=label)

    records: list[tuple[str, str, uuid.UUID]] = []
    order_ids: dict[str, uuid.UUID] = {}
    payment_ids: dict[str, uuid.UUID] = {}
    canonical_rows: list[tuple[str, dict[str, object]]] = []

    for order_id, order_reference in orders:
        canonical_record_id = uuid.uuid4()
        order_ids[order_id] = canonical_record_id
        records.append((ORDER_TYPE, order_id, canonical_record_id))
        canonical_rows.append(
            (
                ORDER_TYPE,
                {
                    "canonical_record_id": canonical_record_id,
                    "canonical_record_type": ORDER_TYPE,
                    "order_id": order_id,
                    "order_reference": order_reference,
                    "order_created_at": NOW,
                    "order_status": "paid",
                    "order_amount": Decimal("100.00"),
                    "currency": "EGP",
                },
            )
        )
    for payment_id, gateway_reference, merchant_order_reference in payments:
        canonical_record_id = uuid.uuid4()
        payment_ids[payment_id] = canonical_record_id
        records.append((PAYMENT_TYPE, payment_id, canonical_record_id))
        canonical_rows.append(
            (
                PAYMENT_TYPE,
                {
                    "canonical_record_id": canonical_record_id,
                    "canonical_record_type": PAYMENT_TYPE,
                    "payment_id": payment_id,
                    "event_type": "capture",
                    "event_status": "captured",
                    "event_amount": Decimal("100.00"),
                    "currency": "EGP",
                    "gateway_reference": gateway_reference,
                    "event_timestamp": NOW,
                    "merchant_order_reference": merchant_order_reference,
                    "merchant_order_reference_available": merchant_order_reference is not None,
                },
            )
        )

    raw_record_ids = [uuid.uuid4() for _ in records]
    validation_result_ids = [uuid.uuid4() for _ in records]
    with session_factory() as session:
        session.add_all(
            [
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=NOW,
                    supplied_reference=f"{label}-{suffix}",
                    period_context=period_context,
                ),
                MappingConfigurationVersion(
                    mapping_version_id=mapping_version_id,
                    version_label=f"canonical-mapping-{label}-{suffix}",
                    configuration_format_version="1",
                    definition_payload={
                        "scope": "canonicalization_mapping",
                        "canonical_contract_version": "1",
                        "source_schemas": [],
                    },
                    definition_sha256=hashlib.sha256(f"{label}-{suffix}".encode()).hexdigest(),
                    declared_at=NOW,
                ),
                SourceFile(
                    file_id=file_id,
                    snapshot_id=snapshot_id,
                    file_ordinal=1,
                    supplied_file_name=f"{label}-{suffix}.csv",
                    source_category="Orders",
                    file_content=None,
                    size_bytes=None,
                    sha256=None,
                    extracted_header=None,
                ),
            ]
        )
        session.flush()
        session.add(
            ProcessingRun(
                run_id=ingestion_run_id,
                snapshot_id=snapshot_id,
                rule_version_id=rule_version_id,
                started_at=NOW,
                run_status="finalized",
                finalized_at=NOW,
            )
        )
        session.flush()
        session.add(
            CanonicalizationRun(
                canonicalization_run_id=canonicalization_run_id,
                ingestion_run_id=ingestion_run_id,
                mapping_version_id=mapping_version_id,
                started_at=NOW,
                run_status="COMPLETED",
                finalized_at=NOW,
            )
        )
        session.flush()
        session.add_all(
            [
                RawSourceRecord(
                    record_id=record_id,
                    snapshot_id=snapshot_id,
                    file_id=file_id,
                    record_ordinal=index + 1,
                    source_row_number=index + 2,
                    cells=["value"],
                )
                for index, record_id in enumerate(raw_record_ids)
            ]
        )
        session.flush()
        session.add_all(
            [
                ValidationResult(
                    result_id=result_id,
                    run_id=ingestion_run_id,
                    snapshot_id=snapshot_id,
                    subject_kind="record",
                    source_file_id=None,
                    raw_record_id=record_id,
                    outcome="valid",
                    recorded_at=NOW,
                )
                for result_id, record_id in zip(validation_result_ids, raw_record_ids, strict=True)
            ]
        )
        session.flush()
        session.add_all(
            [
                CanonicalRecord(
                    canonical_record_id=canonical_record_id,
                    canonicalization_run_id=canonicalization_run_id,
                    source_record_id=raw_record_id,
                    ingestion_validation_result_id=validation_result_id,
                    canonical_record_type=record_type,
                )
                for (
                    record_type,
                    _key,
                    canonical_record_id,
                ), raw_record_id, validation_result_id in zip(
                    records, raw_record_ids, validation_result_ids, strict=True
                )
            ]
        )
        session.flush()
        for record_type, payload in canonical_rows:
            if record_type == ORDER_TYPE:
                session.add(CanonicalOrder(**payload))
            else:
                session.add(CanonicalPaymentEvent(**payload))
        session.commit()

    return SeededContext(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        ingestion_run_id=ingestion_run_id,
        canonicalization_run_id=canonicalization_run_id,
        file_id=file_id,
        order_ids=order_ids,
        payment_ids=payment_ids,
    )


def _build_run(
    session_factory: sessionmaker[Session],
    context: SeededContext,
    specs: tuple[UnitSpec, ...],
    *,
    rule_version_id: uuid.UUID | None = None,
    started_at: datetime = NOW,
    finalize: bool = True,
    boundaries: tuple[ReconciliationBoundary, ...] = (ORDERS,),
) -> BuiltRun:
    repository = MatchingRepository(session_factory)
    run = repository.create_run(
        snapshot_id=context.snapshot_id,
        ingestion_run_id=context.ingestion_run_id,
        canonicalization_run_id=context.canonicalization_run_id,
        rule_version_id=rule_version_id or context.rule_version_id,
        boundaries=boundaries,
        started_at=started_at,
    )
    run_id = run.matching_run_id
    outcomes: dict[str, OutcomeRef] = {}
    unit_ids: dict[str, uuid.UUID] = {}

    for spec in specs:
        comparison_unit_id = uuid.uuid4()
        members = tuple(
            ComparisonUnitMemberContract(
                canonical_record_id=context.order_ids[key],
                canonical_record_type=ORDER_TYPE,
                side=MemberSide.FIRST_STAGE,
            )
            for key in spec.order_keys
        ) + tuple(
            ComparisonUnitMemberContract(
                canonical_record_id=context.payment_ids[key],
                canonical_record_type=PAYMENT_TYPE,
                side=MemberSide.SECOND_STAGE,
            )
            for key in spec.payment_keys
        )
        unit = ComparisonUnitContract(
            comparison_unit_id=comparison_unit_id,
            run_id=run_id,
            boundary=ORDERS,
            composition=spec.composition,
            eligibility=spec.eligibility,
            members=members,
        )
        repository.create_comparison_unit(unit, recorded_at=started_at)
        unit_ids[spec.key] = comparison_unit_id
        if spec.eligibility is not UnitEligibility.ELIGIBLE:
            continue

        outcome_id = uuid.uuid4()
        outcome = BoundaryOutcomeContract(
            boundary_outcome_id=outcome_id,
            run_id=run_id,
            boundary=ORDERS,
            disposition=spec.disposition,
            disposition_provenance=spec.provenance,
            reason_code=spec.reason_code,
            unresolved_marker=spec.unresolved_marker,
        )
        match_group = None
        candidate_set = None
        member_record_ids = unit.member_record_ids
        if spec.disposition is BoundaryDisposition.CONFIRMED_MATCH:
            match_group = MatchGroupContract(
                match_group_id=uuid.uuid4(),
                run_id=run_id,
                boundary_outcome_id=outcome_id,
                member_record_ids=member_record_ids,
            )
        elif spec.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
            candidate_set = CandidateSetContract(
                candidate_set_id=uuid.uuid4(),
                run_id=run_id,
                boundary_outcome_id=outcome_id,
                member_record_ids=member_record_ids,
            )
        repository.record_boundary_evaluation(
            BoundaryEvaluation(
                unit=unit,
                outcome=outcome,
                match_group=match_group,
                candidate_set=candidate_set,
            ),
            recorded_at=started_at,
        )
        packet_id = uuid.uuid4()
        with session_factory() as session:
            session.add(
                EvidencePacketModel(
                    evidence_packet_id=packet_id,
                    matching_run_id=run_id,
                    boundary_outcome_id=outcome_id,
                    assembled_at=started_at,
                )
            )
            session.commit()
        outcomes[spec.key] = OutcomeRef(
            boundary_outcome_id=outcome_id,
            comparison_unit_id=comparison_unit_id,
            evidence_packet_id=packet_id,
        )

    if finalize:
        repository.finalize_run(run_id, finalized_at=started_at)
    return BuiltRun(run_id=run_id, outcomes=outcomes, unit_ids=unit_ids)


def _declaration(
    boundary: ReconciliationBoundary = ORDERS,
    *,
    side: MemberSide = MemberSide.FIRST_STAGE,
    role: str = ORDER_TYPE,
    reference_field: str | None = "order_reference",
) -> BoundaryIdentityDeclaration:
    return BoundaryIdentityDeclaration(
        boundary=boundary,
        anchor_side=side,
        anchor_member_role=role,
        anchor_reference_category=AnchorReferenceCategory.SUPPLIED_REFERENCE,
        anchor_reference_field=reference_field,
    )


def _definition(
    ref: str = "identity-v1",
    *,
    boundaries: tuple[BoundaryIdentityDeclaration, ...] | None = None,
) -> IdentityDefinition:
    if boundaries is None:
        boundaries = (_declaration(ORDERS),)
    return IdentityDefinition(identity_definition_ref=ref, boundaries=boundaries)


def _declare(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    definition: IdentityDefinition,
    complete: bool = True,
    reason: str | None = None,
    boundary: ReconciliationBoundary = ORDERS,
):
    return RecordComparisonContextUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        RecordComparisonContextRequest(
            matching_run_id=run_id,
            identity_definition=definition,
            boundary_evaluations=(
                BoundaryEvaluationStatus(boundary=boundary, complete=complete, reason=reason),
            ),
        )
    )


def _compare(
    session_factory: sessionmaker[Session],
    baseline_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
    *,
    boundaries: tuple[ReconciliationBoundary, ...] = (ORDERS,),
    id_factory=uuid.uuid4,
    evaluator=None,
):
    kwargs: dict[str, object] = {
        "session_factory": session_factory,
        "clock": lambda: NOW,
        "id_factory": id_factory,
    }
    if evaluator is not None:
        kwargs["evaluator"] = evaluator
    return RequestRunComparisonUseCase(**kwargs).execute(
        RequestRunComparisonRequest(
            baseline_run_id=baseline_run_id,
            target_run_id=target_run_id,
            requested_boundaries=boundaries,
        )
    )


def _read(session_factory: sessionmaker[Session], comparison_id: uuid.UUID):
    return GetRunComparisonUseCase(session_factory=session_factory).execute(
        GetRunComparisonRequest(comparison_id=comparison_id)
    )


def _row_state(row: object) -> tuple[object, ...]:
    return tuple(
        getattr(row, column.name)  # type: ignore[arg-type]
        for column in row.__table__.columns  # type: ignore[attr-defined]
    )


def _table_state(session: Session, model: type[object]) -> list[tuple[object, ...]]:
    rows = session.scalars(select(model)).all()  # type: ignore[arg-type]
    return sorted((_row_state(row) for row in rows), key=repr)


def _matching_state(
    session_factory: sessionmaker[Session],
    run_ids: tuple[uuid.UUID, ...],
) -> dict[str, list[tuple[object, ...]]]:
    models = {
        "matching_run": MatchingRun,
        "comparison_unit": ComparisonUnitModel,
        "comparison_unit_member": ComparisonUnitMemberModel,
        "boundary_outcome": BoundaryOutcomeModel,
        "match_group": MatchGroupModel,
        "match_group_member": MatchGroupMember,
        "candidate_set": CandidateSetModel,
        "candidate_set_member": CandidateSetMember,
        "evidence_packet": EvidencePacketModel,
        "evidence_reference": EvidenceReference,
        "evidence_marker": EvidenceMarker,
        "reference_target": ReferenceTarget,
    }
    with session_factory() as session:
        state: dict[str, list[tuple[object, ...]]] = {}
        for name, model in models.items():
            rows = session.scalars(select(model)).all()
            if hasattr(model, "matching_run_id"):
                rows = [row for row in rows if row.matching_run_id in run_ids]  # type: ignore[attr-defined]
            state[name] = sorted((_row_state(row) for row in rows), key=repr)
        return state


def _count(session_factory: sessionmaker[Session], model: type[object]) -> int:
    with session_factory() as session:
        return int(session.scalar(select(func.count()).select_from(model)) or 0)


def _insert_condition(
    session_factory: sessionmaker[Session],
    *,
    run_id: uuid.UUID,
    boundary_outcome_id: uuid.UUID,
    category: str,
    unresolved_marker: str | None = None,
    amounts: tuple[tuple[str, str | None, str], ...] = (),
) -> uuid.UUID:
    condition_id = uuid.uuid4()
    with session_factory() as session:
        session.add(
            FinancialDiscrepancyConditionModel(
                condition_id=condition_id,
                matching_run_id=run_id,
                boundary_outcome_id=boundary_outcome_id,
                category_code=category,
                unresolved_marker=unresolved_marker,
                recorded_at=NOW,
            )
        )
        session.flush()
        for amount_role, amount_value, availability in amounts:
            session.add(
                FinancialConditionAmountModel(
                    amount_id=uuid.uuid4(),
                    matching_run_id=run_id,
                    condition_id=condition_id,
                    amount_role=amount_role,
                    component_kind=None,
                    amount_value=Decimal(amount_value) if amount_value is not None else None,
                    currency="EGP",
                    availability=availability,
                )
            )
        session.commit()
    return condition_id


def _delete_packet(session_factory: sessionmaker[Session], packet_id: uuid.UUID) -> None:
    with session_factory() as session:
        packet = session.get(EvidencePacketModel, packet_id)
        assert packet is not None
        session.delete(packet)
        session.commit()


def test_record_context_is_explicit_idempotent_and_rejects_conflicts(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    run = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",)),),
    )
    definition = _definition("identity-v1")

    first = _declare(session_factory, run.run_id, definition=definition)
    assert first.reused_existing is False
    assert first.identity_definition.to_payload() == definition.to_payload()
    second = _declare(session_factory, run.run_id, definition=definition)
    assert second.reused_existing is True

    with pytest.raises(RecordComparisonContextError) as different_ref:
        _declare(session_factory, run.run_id, definition=_definition("identity-v2"))
    assert different_ref.value.stage == "declaration_validation"

    with pytest.raises(RecordComparisonContextError) as different_status:
        _declare(
            session_factory,
            run.run_id,
            definition=definition,
            complete=False,
            reason="still evaluating",
        )
    assert different_status.value.stage == "declaration_validation"

    undeclared = _definition(
        "identity-v1",
        boundaries=(
            _declaration(ORDERS),
            _declaration(
                PAYMENTS,
                side=MemberSide.SECOND_STAGE,
                role="CanonicalSettlementLine",
                reference_field="gateway_reference",
            ),
        ),
    )
    with pytest.raises(RecordComparisonContextError) as outside:
        _declare(session_factory, run.run_id, definition=undeclared)
    assert outside.value.stage == "declaration_validation"

    with pytest.raises(RecordComparisonContextError) as missing:
        _declare(session_factory, uuid.uuid4(), definition=definition)
    assert missing.value.stage == "run_state"

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(MatchingRunIdentityDefinition)) == 1
        assert (
            session.scalar(select(func.count()).select_from(MatchingRunIdentityBoundaryDeclaration))
            == 1
        )
        assert session.scalar(select(func.count()).select_from(MatchingRunBoundaryEvaluation)) == 1


def test_complete_identical_comparison_persists_reloads_and_preserves_sources(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    baseline = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="matched"),),
    )
    target = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="matched"),),
        started_at=datetime(2026, 12, 30, 12, 1, tzinfo=UTC),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    before = _matching_state(session_factory, (baseline.run_id, target.run_id))

    created = _compare(session_factory, baseline.run_id, target.run_id)
    result = created.comparison
    assert created.reused_existing is False
    assert result.completion_state is CompletionState.COMPLETED
    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.inconsistency_status is InconsistencyStatus.ABSENT
    assert result.refusal_condition is None
    assert result.initiation_origin is InitiationOrigin.REQUESTED
    assert result.attempt_number == 1
    assert result.created_at == NOW
    assert len(result.input_identity) == 64
    assert result.limitations == ()
    assert result.technical_conditions == ()
    assert result.items[0].classification is OutcomeClassification.UNCHANGED
    assert result.items[0].pairing_result is PairingResult.PAIRED
    assert result.items[0].item_id is not None
    assert result.items[0].baseline_outcome_id == baseline.outcomes["u1"].boundary_outcome_id
    assert result.items[0].target_outcome_id == target.outcomes["u1"].boundary_outcome_id
    assert result.items[0].baseline_evidence_availability is EvidenceAvailability.AVAILABLE
    assert result.items[0].baseline_evidence_packet_id == baseline.outcomes["u1"].evidence_packet_id
    assert result.outcome_coverage["complete"] is True
    assert result.boundary_summaries[0].classification_counts["Unchanged"] == 1

    reloaded = _read(session_factory, result.comparison_id)
    assert reloaded.comparison_id == result.comparison_id
    assert reloaded.input_identity == result.input_identity
    assert reloaded.completion_state is result.completion_state
    assert reloaded.items == result.items
    assert reloaded.boundary_summaries == result.boundary_summaries
    attempts = ListRunComparisonAttemptsUseCase(session_factory=session_factory).execute(
        ListRunComparisonAttemptsRequest(input_identity=result.input_identity)
    )
    assert [attempt.comparison_id for attempt in attempts] == [result.comparison_id]
    assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == before


def test_outcome_changes_regrouping_add_drop_and_reprocessing_inconsistency(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="outcome-changes",
        period_context=SHARED_PERIOD,
        orders=(
            ("ORD-1", "REF-1"),
            ("ORD-3", "REF-3"),
            ("ORD-4", "REF-4"),
            ("ORD-5", "REF-5"),
            ("ORD-6", "REF-6"),
        ),
        payments=(
            ("PAY-1", "GW-1", "REF-1"),
            ("PAY-3", "GW-3", "REF-3"),
            ("PAY-4", "GW-4", "REF-3"),
            ("PAY-5", "GW-5", "REF-4"),
            ("PAY-6", "GW-6", "REF-5"),
            ("PAY-7", "GW-7", "REF-6"),
        ),
    )
    baseline = _build_run(
        session_factory,
        context,
        (
            UnitSpec(
                "changed",
                ("ORD-1",),
                ("PAY-1",),
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                reason_code="same",
            ),
            UnitSpec(
                "regrouped",
                ("ORD-3",),
                ("PAY-3",),
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                reason_code="same",
            ),
            UnitSpec(
                "dropped",
                ("ORD-5",),
                ("PAY-6",),
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                reason_code="dropped",
            ),
            UnitSpec(
                "unchanged",
                ("ORD-6",),
                ("PAY-7",),
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                reason_code="unmatched",
            ),
        ),
    )
    target = _build_run(
        session_factory,
        context,
        (
            UnitSpec(
                "changed",
                ("ORD-1",),
                ("PAY-1",),
                disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                reason_code="same",
            ),
            UnitSpec(
                "regrouped",
                ("ORD-3",),
                ("PAY-3", "PAY-4"),
                composition=RelationshipComposition.ONE_TO_MANY,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                reason_code="same",
            ),
            UnitSpec(
                "added",
                ("ORD-4",),
                ("PAY-5",),
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                reason_code="added",
            ),
            UnitSpec(
                "unchanged",
                ("ORD-6",),
                ("PAY-7",),
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                reason_code="unmatched",
            ),
        ),
        started_at=datetime(2026, 12, 30, 12, 1, tzinfo=UTC),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.completion_state is CompletionState.COMPLETED
    assert result.inconsistency_status is InconsistencyStatus.PRESENT
    by_reference = {item.anchor_reference: item for item in result.items}
    assert set(by_reference) == {"REF-1", "REF-3", "REF-4", "REF-5", "REF-6"}
    assert by_reference["REF-1"].classification is OutcomeClassification.CHANGED
    assert by_reference["REF-1"].baseline_disposition is BoundaryDisposition.CONFIRMED_MATCH
    assert by_reference["REF-1"].target_disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE
    assert by_reference["REF-3"].classification is OutcomeClassification.REGROUPED
    assert by_reference["REF-3"].baseline_composition["arity"] == "1:1"
    assert by_reference["REF-3"].target_composition["arity"] == "1:N"
    assert by_reference["REF-4"].classification is OutcomeClassification.ADDED
    assert by_reference["REF-4"].pairing_result is PairingResult.TARGET_ONLY
    assert by_reference["REF-4"].baseline_outcome_id is None
    assert by_reference["REF-4"].baseline_evidence_availability is EvidenceAvailability.ABSENT
    assert by_reference["REF-5"].classification is OutcomeClassification.DROPPED
    assert by_reference["REF-5"].pairing_result is PairingResult.BASELINE_ONLY
    assert by_reference["REF-5"].target_outcome_id is None
    assert by_reference["REF-5"].target_evidence_availability is EvidenceAvailability.ABSENT
    assert by_reference["REF-6"].classification is OutcomeClassification.UNCHANGED
    assert result.boundary_summaries[0].classification_counts == {
        "Added Outcome": 1,
        "Changed Outcome": 1,
        "Dropped Outcome": 1,
        "Regrouped Outcome": 1,
        "Unchanged": 1,
    }
    assert any(
        limitation.code is LimitationCode.REGROUPING_DETECTION_LIMITED
        for limitation in result.limitations
    )
    assert [technical.code for technical in result.technical_conditions] == [
        "Reprocessing Inconsistency"
    ]
    technical = result.technical_conditions[0]
    assert technical.technical_condition_id is not None
    assert technical.recorded_at == NOW
    reloaded = _read(session_factory, result.comparison_id)
    assert reloaded.technical_conditions == result.technical_conditions
    assert reloaded.items == result.items


def test_provenance_mismatch_is_uncompared_and_caller_declared_is_preserved(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="provenance",
        period_context=SHARED_PERIOD,
        orders=(("ORD-1", "REF-1"), ("ORD-2", "REF-2"), ("ORD-3", "REF-3")),
        payments=(
            ("PAY-1", "GW-1", "REF-1"),
            ("PAY-2", "GW-2", "REF-2"),
            ("PAY-3", "GW-3", "REF-3"),
        ),
    )
    baseline = _build_run(
        session_factory,
        context,
        (
            UnitSpec("mismatch", ("ORD-1",), ("PAY-1",), reason_code="same"),
            UnitSpec(
                "caller-confirmed",
                ("ORD-2",),
                ("PAY-2",),
                provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared same",
            ),
            UnitSpec(
                "caller-unmatched",
                ("ORD-3",),
                ("PAY-3",),
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared unmatched",
            ),
        ),
    )
    target = _build_run(
        session_factory,
        context,
        (
            UnitSpec(
                "mismatch",
                ("ORD-1",),
                ("PAY-1",),
                provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="same",
            ),
            UnitSpec(
                "caller-confirmed",
                ("ORD-2",),
                ("PAY-2",),
                provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared same",
            ),
            UnitSpec(
                "caller-unmatched",
                ("ORD-3",),
                ("PAY-3",),
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared unmatched",
            ),
        ),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert {item.anchor_reference for item in result.items} == {"REF-2", "REF-3"}
    for item in result.items:
        assert item.classification is OutcomeClassification.UNCHANGED
        assert item.baseline_provenance is ProvenanceSource.CALLER_DECLARED
        assert item.target_provenance is ProvenanceSource.CALLER_DECLARED
    assert len(result.uncompared_groups) == 1
    group = result.uncompared_groups[0]
    assert group.group_kind is UncomparedGroupKind.PROVENANCE_MISMATCH
    assert group.anchor_reference == "REF-1"
    assert group.baseline_provenance is ProvenanceSource.ENGINE_EVALUATED
    assert group.target_provenance is ProvenanceSource.CALLER_DECLARED
    assert group.baseline_outcome_id == baseline.outcomes["mismatch"].boundary_outcome_id
    assert group.target_outcome_id == target.outcomes["mismatch"].boundary_outcome_id
    assert group.detail["baseline_provenance"] == "engine_evaluated"
    assert group.detail["target_provenance"] == "caller_declared"
    assert any(
        limitation.code is LimitationCode.PROVENANCE_MISMATCH for limitation in result.limitations
    )
    assert result.boundary_summaries[0].provenance_mismatch == 1
    reloaded = _read(session_factory, result.comparison_id)
    assert reloaded.uncompared_groups == result.uncompared_groups
    assert reloaded.items == result.items


def test_financial_conditions_compare_separately_from_outcome_changes(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="conditions",
        period_context=SHARED_PERIOD,
        orders=(("ORD-1", "REF-1"), ("ORD-2", "REF-2")),
        payments=(("PAY-1", "GW-1", "REF-1"), ("PAY-2", "GW-2", "REF-2")),
    )
    baseline = _build_run(
        session_factory,
        context,
        (
            UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),
            UnitSpec("u2", ("ORD-2",), ("PAY-2",), reason_code="baseline-reason"),
        ),
    )
    target = _build_run(
        session_factory,
        context,
        (
            UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),
            UnitSpec("u2", ("ORD-2",), ("PAY-2",), reason_code="target-reason"),
        ),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    outcome1_baseline = baseline.outcomes["u1"].boundary_outcome_id
    outcome1_target = target.outcomes["u1"].boundary_outcome_id
    outcome2_baseline = baseline.outcomes["u2"].boundary_outcome_id
    outcome2_target = target.outcomes["u2"].boundary_outcome_id
    _insert_condition(
        session_factory,
        run_id=baseline.run_id,
        boundary_outcome_id=outcome1_baseline,
        category="amount_difference_observed",
        amounts=(("first_stage_amount", "100.00", "available"),),
    )
    _insert_condition(
        session_factory,
        run_id=target.run_id,
        boundary_outcome_id=outcome1_target,
        category="amount_difference_observed",
        amounts=(("first_stage_amount", "105.00", "available"),),
    )
    _insert_condition(
        session_factory,
        run_id=baseline.run_id,
        boundary_outcome_id=outcome1_baseline,
        category="ambiguous_relationship_unresolved",
        unresolved_marker="ambiguous unresolved",
    )
    _insert_condition(
        session_factory,
        run_id=target.run_id,
        boundary_outcome_id=outcome1_target,
        category="missing_counterpart_observed",
        unresolved_marker="missing counterpart",
    )
    _insert_condition(
        session_factory,
        run_id=baseline.run_id,
        boundary_outcome_id=outcome2_baseline,
        category="amount_difference_observed",
        amounts=(("first_stage_amount", "50.00", "available"),),
    )
    _insert_condition(
        session_factory,
        run_id=target.run_id,
        boundary_outcome_id=outcome2_target,
        category="amount_difference_observed",
        amounts=(("first_stage_amount", "50.00", "available"),),
    )

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    outcomes = {item.anchor_reference: item for item in result.items}
    assert outcomes["REF-1"].classification is OutcomeClassification.UNCHANGED
    assert outcomes["REF-2"].classification is OutcomeClassification.CHANGED
    conditions = {
        (row.anchor_reference, row.category.value): row for row in result.condition_comparisons
    }
    assert conditions[("REF-1", "amount_difference_observed")].status is (
        ConditionComparisonStatus.CHANGED
    )
    assert conditions[("REF-1", "ambiguous_relationship_unresolved")].status is (
        ConditionComparisonStatus.NO_LONGER_OBSERVED
    )
    assert conditions[("REF-1", "missing_counterpart_observed")].status is (
        ConditionComparisonStatus.NEWLY_OBSERVED
    )
    assert conditions[("REF-2", "amount_difference_observed")].status is (
        ConditionComparisonStatus.UNCHANGED
    )
    assert all(row.condition_comparison_id is not None for row in result.condition_comparisons)
    assert result.inconsistency_status is InconsistencyStatus.PRESENT
    reloaded = _read(session_factory, result.comparison_id)
    assert reloaded.condition_comparisons == result.condition_comparisons


def test_missing_evidence_is_a_limitation_without_blocking_absence_finding(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    baseline = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),),
    )
    target = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    _delete_packet(session_factory, baseline.outcomes["u1"].evidence_packet_id)

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.ABSENT
    assert result.outcome_coverage["complete"] is True
    assert result.items[0].classification is OutcomeClassification.UNCHANGED
    assert result.items[0].baseline_evidence_availability is EvidenceAvailability.UNAVAILABLE
    assert result.items[0].baseline_evidence_packet_id is None
    assert result.items[0].target_evidence_availability is EvidenceAvailability.AVAILABLE
    evidence_limitations = [
        item for item in result.limitations if item.code is LimitationCode.EVIDENCE_UNAVAILABLE
    ]
    assert len(evidence_limitations) == 1
    details = evidence_limitations[0].details
    assert details["role"] == "baseline"
    assert details["run_id"] == str(baseline.run_id)
    assert details["boundary_outcome_id"] == str(baseline.outcomes["u1"].boundary_outcome_id)
    assert details["evidence_packet_id"] is None
    assert details["count"] == 1


def test_missing_evidence_does_not_hide_a_determinable_difference(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    baseline = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="baseline"),),
    )
    target = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="target"),),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    _delete_packet(session_factory, target.outcomes["u1"].evidence_packet_id)

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.PRESENT
    assert result.items[0].classification is OutcomeClassification.CHANGED
    assert result.items[0].target_evidence_availability is EvidenceAvailability.UNAVAILABLE
    assert any(
        limitation.code is LimitationCode.EVIDENCE_UNAVAILABLE for limitation in result.limitations
    )
    assert [technical.code for technical in result.technical_conditions] == [
        "Reprocessing Inconsistency"
    ]


def test_incomplete_boundary_is_excluded_and_completed_with_limitations_repeats(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    baseline = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),),
    )
    target = _build_run(
        session_factory,
        context,
        (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),),
    )
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(
        session_factory,
        target.run_id,
        definition=definition,
        complete=False,
        reason="boundary evaluation interrupted",
    )

    first = _compare(session_factory, baseline.run_id, target.run_id)
    result = first.comparison
    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items == ()
    assert result.uncompared_groups == ()
    assert result.evaluated_boundary_scope == ()
    assert len(result.excluded_boundaries) == 1
    assert result.excluded_boundaries[0].reason == "boundary_evaluation_incomplete"
    assert result.boundary_summaries[0].evaluated is False
    assert result.boundary_summaries[0].exclusion_reason == "boundary_evaluation_incomplete"
    assert result.outcome_coverage["complete"] is False
    assert any(
        limitation.code is LimitationCode.BOUNDARY_EVALUATION_INCOMPLETE
        for limitation in result.limitations
    )

    second = _compare(session_factory, baseline.run_id, target.run_id)
    assert second.reused_existing is False
    assert second.comparison.comparison_id != result.comparison_id
    assert second.comparison.attempt_number == 2
    assert second.comparison.input_identity == result.input_identity
    attempts = ListRunComparisonAttemptsUseCase(session_factory=session_factory).execute(
        ListRunComparisonAttemptsRequest(input_identity=result.input_identity)
    )
    assert [attempt.attempt_number for attempt in attempts] == [1, 2]
    assert _read(session_factory, result.comparison_id).completion_state is (
        CompletionState.COMPLETED_WITH_LIMITATIONS
    )


def test_q1_identity_definition_mismatch_is_refused_without_mapping(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target_ref = _build_run(session_factory, context, specs)
    target_declaration = _build_run(session_factory, context, specs)
    _declare(session_factory, baseline.run_id, definition=_definition("identity-v1"))
    _declare(session_factory, target_ref.run_id, definition=_definition("identity-v2"))
    _declare(
        session_factory,
        target_declaration.run_id,
        definition=_definition(
            "identity-v1",
            boundaries=(_declaration(ORDERS, reference_field="order_id"),),
        ),
    )

    for target_run in (target_ref, target_declaration):
        result = _compare(session_factory, baseline.run_id, target_run.run_id).comparison
        assert result.comparability_state is ComparabilityState.NOT_COMPARABLE
        assert result.completion_state is CompletionState.REFUSED
        assert result.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISMATCH
        assert result.refusal_detail["q1_pending"] is True
        assert result.refusal_detail["declared_mapping_applied"] is False
        assert result.items == ()
        assert result.uncompared_groups == ()
        assert result.condition_comparisons == ()
        assert result.evaluated_boundary_scope == ()
        assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
        assert (
            any(
                limitation.code is LimitationCode.REGROUPING_DETECTION_LIMITED
                for limitation in result.limitations
            )
            is False
        )


def test_q2_unidentifiable_boundary_is_excluded_and_conditions_are_unreliable(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="q2",
        period_context=SHARED_PERIOD,
        orders=(("ORD-1", "REF-1"), ("ORD-2", "REF-2"), ("ORD-3", "REF-3")),
        payments=(
            ("PAY-1", "GW-1", "REF-1"),
            ("PAY-2", "GW-2", "REF-2"),
        ),
    )
    specs = (
        UnitSpec("resolved", ("ORD-1",), ("PAY-1",), reason_code="same"),
        UnitSpec(
            "multi-anchor",
            ("ORD-2", "ORD-3"),
            ("PAY-2",),
            composition=RelationshipComposition.MANY_TO_ONE,
            reason_code="same",
        ),
    )
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    _insert_condition(
        session_factory,
        run_id=baseline.run_id,
        boundary_outcome_id=baseline.outcomes["resolved"].boundary_outcome_id,
        category="amount_difference_observed",
        amounts=(("first_stage_amount", "100.00", "available"),),
    )
    _insert_condition(
        session_factory,
        run_id=target.run_id,
        boundary_outcome_id=target.outcomes["resolved"].boundary_outcome_id,
        category="amount_difference_observed",
        amounts=(("first_stage_amount", "110.00", "available"),),
    )

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items == ()
    assert result.evaluated_boundary_scope == ()
    assert result.excluded_boundaries[0].reason == "q2_unidentifiable_outcome_policy_pending"
    assert result.excluded_boundaries[0].detail["q2_pending"] is True
    assert result.boundary_summaries[0].unidentifiable_baseline == 1
    assert result.boundary_summaries[0].unidentifiable_target == 1
    kinds = [group.group_kind for group in result.uncompared_groups]
    assert UncomparedGroupKind.UNIDENTIFIABLE_BASELINE in kinds
    assert UncomparedGroupKind.UNIDENTIFIABLE_TARGET in kinds
    q2_limitations = [
        limitation
        for limitation in result.limitations
        if limitation.code is LimitationCode.UNIDENTIFIABLE_OUTCOMES_PENDING_Q2
    ]
    assert len(q2_limitations) == 1
    assert q2_limitations[0].details["q2_pending"] is True
    assert len(result.condition_comparisons) == 1
    assert result.condition_comparisons[0].status is ConditionComparisonStatus.UNRELIABLE
    assert result.condition_comparisons[0].reason_code == "q2_unidentifiable_policy_pending"
    assert result.boundary_summaries[0].condition_counts["Unreliable"] == 1


def test_collision_records_technical_condition_and_persists_it(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="collision",
        period_context=SHARED_PERIOD,
        orders=(("ORD-1", "DUP"), ("ORD-2", "DUP")),
        payments=(("PAY-1", "GW-1", "ORD-1"), ("PAY-2", "GW-2", "ORD-2")),
    )
    specs = (
        UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),
        UnitSpec("u2", ("ORD-2",), ("PAY-2",), reason_code="same"),
    )
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.items == ()
    assert result.boundary_summaries[0].collision_baseline == 2
    assert result.boundary_summaries[0].collision_target == 2
    assert any(
        limitation.code is LimitationCode.IDENTITY_DEFINITION_COLLISION
        for limitation in result.limitations
    )
    assert [technical.code for technical in result.technical_conditions] == [
        "Identity Definition Collision"
    ]
    technical = result.technical_conditions[0]
    assert technical.condition_key == "boundary:orders_to_payments"
    assert technical.technical_condition_id is not None
    assert technical.recorded_at == NOW
    reloaded = _read(session_factory, result.comparison_id)
    assert reloaded.technical_conditions == result.technical_conditions
    assert reloaded.boundary_summaries == result.boundary_summaries


def test_refusal_preconditions_scope_terminal_state_and_pending_q3(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="refusals",
        period_context=SHARED_PERIOD,
        orders=(("ORD-1", "REF-1"), ("ORD-2", "REF-2")),
        payments=(("PAY-1", "GW-1", "REF-1"), ("PAY-2", "GW-2", "REF-2")),
    )
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    running = _build_run(
        session_factory,
        context,
        specs,
        finalize=False,
        started_at=datetime(2026, 12, 30, 12, 2, tzinfo=UTC),
    )

    missing = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert missing.completion_state is CompletionState.REFUSED
    assert missing.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISSING
    assert missing.items == ()

    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    outside = _compare(
        session_factory,
        baseline.run_id,
        target.run_id,
        boundaries=(ORDERS, PAYMENTS),
    ).comparison
    assert outside.refusal_condition is RefusalCondition.SCOPE_OUTSIDE_RUN_DECLARATION
    assert outside.items == ()

    empty_scope = _compare(
        session_factory,
        baseline.run_id,
        target.run_id,
        boundaries=(),
    ).comparison
    assert empty_scope.refusal_condition is RefusalCondition.SCOPE_UNDECLARED
    assert empty_scope.items == ()

    not_terminal = _compare(session_factory, baseline.run_id, running.run_id).comparison
    assert not_terminal.refusal_condition is RefusalCondition.RUN_NOT_TERMINAL
    assert not_terminal.comparability_state is ComparabilityState.NOT_COMPARABLE
    assert not_terminal.items == ()
    assert not_terminal.diagnostic_partial_items == ()
    detail_runs = not_terminal.refusal_detail["runs"]
    assert detail_runs[0]["role"] == "target"
    assert detail_runs[0]["run_status"] == "RUNNING"

    with pytest.raises(RunComparisonError) as same_run:
        _compare(session_factory, baseline.run_id, baseline.run_id)
    assert same_run.value.stage == "request_validation"

    with pytest.raises(RunComparisonError) as missing_run:
        _compare(session_factory, baseline.run_id, uuid.uuid4())
    assert missing_run.value.stage == "run_state"

    repo = RunComparisonRepository(session_factory)
    with pytest.raises(RunComparisonIntegrityError):
        repo.request_comparison(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(ORDERS,),
            created_at=NOW,
            initiation_origin=InitiationOrigin.AUTOMATIC,
        )
    with pytest.raises(RunComparisonStateError):
        repo.request_comparison(
            baseline_run_id=baseline.run_id,
            target_run_id=uuid.uuid4(),
            requested_boundaries=(ORDERS,),
            created_at=NOW,
        )

    comparison_ids = []
    with session_factory() as session:
        comparison_ids = list(session.scalars(select(RunComparison.comparison_id)).all())
    assert len(comparison_ids) == 4
    assert all(session_comparison_id is not None for session_comparison_id in comparison_ids)
    with session_factory() as session:
        refused = session.scalars(
            select(RunComparison).where(RunComparison.completion_state == "Refused")
        ).all()
        assert len(refused) == 4
        assert all(row.refusal_condition is not None for row in refused)
        assert all(row.initiation_origin != "Automatic" for row in refused)


def test_different_rule_version_is_reported_without_reprocessing_inconsistency(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    second_rule = _seed_rule_version(session_factory, label="target-rule")
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs, rule_version_id=second_rule)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.comparability_state is ComparabilityState.DIFFERENT_DECLARED_CONDITION
    assert result.completion_state is CompletionState.COMPLETED
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items[0].classification is OutcomeClassification.UNCHANGED
    assert result.technical_conditions == ()
    assert result.baseline_rule_version_id == context.rule_version_id
    assert result.target_rule_version_id == second_rule


def test_period_context_mismatch_and_unavailability_are_reported_without_normalisation(
    session_factory: sessionmaker[Session],
) -> None:
    shared_rule = _seed_rule_version(session_factory, label="shared-rule")
    baseline_context = _seed_context(
        session_factory,
        label="period-baseline",
        rule_version_id=shared_rule,
        period_context={"from": "2026-01-01", "to": "2026-01-31"},
    )
    target_context = _seed_context(
        session_factory,
        label="period-target",
        rule_version_id=shared_rule,
        period_context={"from": "2026-02-01", "to": "2026-02-28"},
    )
    unavailable_context = _seed_context(
        session_factory,
        label="period-unavailable",
        period_context=None,
    )
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, baseline_context, specs)
    target = _build_run(session_factory, target_context, specs)
    unavailable_baseline = _build_run(session_factory, unavailable_context, specs)
    unavailable_target = _build_run(session_factory, unavailable_context, specs)
    definition = _definition("identity-v1")
    for run_id in (
        baseline.run_id,
        target.run_id,
        unavailable_baseline.run_id,
        unavailable_target.run_id,
    ):
        _declare(session_factory, run_id, definition=definition)

    mismatch = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert mismatch.comparability_state is ComparabilityState.DIFFERENT_DECLARED_CONDITION
    assert mismatch.period_context.state is PeriodContextState.MISMATCH
    assert mismatch.period_context.baseline == {"from": "2026-01-01", "to": "2026-01-31"}
    assert mismatch.period_context.target == {"from": "2026-02-01", "to": "2026-02-28"}
    assert mismatch.items
    assert mismatch.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert any(
        limitation.code is LimitationCode.PERIOD_CONTEXT_MISMATCH
        for limitation in mismatch.limitations
    )
    assert not any(
        technical.code == "Reprocessing Inconsistency"
        for technical in mismatch.technical_conditions
    )

    unavailable = _compare(
        session_factory,
        unavailable_baseline.run_id,
        unavailable_target.run_id,
    ).comparison
    assert unavailable.period_context.state is PeriodContextState.UNAVAILABLE
    assert unavailable.period_context.baseline is None
    assert unavailable.period_context.target is None
    assert any(
        limitation.code is LimitationCode.PERIOD_CONTEXT_UNAVAILABLE
        for limitation in unavailable.limitations
    )
    assert unavailable.items[0].classification is OutcomeClassification.UNCHANGED


def test_repeat_reverse_context_change_refusal_and_revert_reuse(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    first = _compare(session_factory, baseline.run_id, target.run_id)
    assert first.reused_existing is False
    assert first.comparison.completion_state is CompletionState.COMPLETED
    repeated = _compare(session_factory, baseline.run_id, target.run_id)
    assert repeated.reused_existing is True
    assert repeated.comparison.comparison_id == first.comparison.comparison_id
    assert repeated.comparison.attempt_number == 1
    assert _count(session_factory, RunComparison) == 1

    reversed_result = _compare(session_factory, target.run_id, baseline.run_id)
    assert reversed_result.reused_existing is False
    assert reversed_result.comparison.comparison_id != first.comparison.comparison_id
    assert reversed_result.comparison.input_identity != first.comparison.input_identity
    assert reversed_result.comparison.baseline_run_id == target.run_id
    assert reversed_result.comparison.target_run_id == baseline.run_id
    assert reversed_result.comparison.attempt_number == 1
    assert reversed_result.comparison.items[0].classification is (OutcomeClassification.UNCHANGED)
    assert _count(session_factory, RunComparison) == 2

    with session_factory() as session:
        outcome = session.scalars(
            select(BoundaryOutcomeModel).where(
                BoundaryOutcomeModel.matching_run_id == target.run_id
            )
        ).one()
        outcome.reason_code = "changed reason"
        session.commit()

    changed = _compare(session_factory, baseline.run_id, target.run_id)
    assert changed.reused_existing is False
    assert changed.comparison.comparison_id != first.comparison.comparison_id
    assert changed.comparison.input_identity == first.comparison.input_identity
    assert changed.comparison.attempt_number == 2
    assert changed.comparison.completion_state is CompletionState.REFUSED
    assert changed.comparison.refusal_condition is RefusalCondition.COMPARISON_CONTEXT_CHANGED
    assert changed.comparison.refusal_detail["previous_attempt_number"] == 1
    assert changed.comparison.items == ()
    assert _count(session_factory, RunComparison) == 3

    with session_factory() as session:
        outcome = session.scalars(
            select(BoundaryOutcomeModel).where(
                BoundaryOutcomeModel.matching_run_id == target.run_id
            )
        ).one()
        outcome.reason_code = "same"
        session.commit()

    reverted = _compare(session_factory, baseline.run_id, target.run_id)
    assert reverted.reused_existing is True
    assert reverted.comparison.comparison_id == first.comparison.comparison_id
    assert reverted.comparison.attempt_number == 1
    assert reverted.comparison.completion_state is CompletionState.COMPLETED
    assert _count(session_factory, RunComparison) == 3


def test_failed_comparison_retains_diagnostic_items_and_allows_new_attempt(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    baseline_outcome = baseline.outcomes["u1"]
    target_outcome = target.outcomes["u1"]
    partial_item = ComparisonItem(
        boundary=ORDERS,
        identity_key=encode_identity_key(ORDERS, MemberSide.FIRST_STAGE, "REF-1"),
        anchor_side=MemberSide.FIRST_STAGE,
        anchor_reference="REF-1",
        identity_state=IdentityState.RESOLVED,
        pairing_result=PairingResult.PAIRED,
        classification=OutcomeClassification.UNCHANGED,
        baseline_outcome_id=baseline_outcome.boundary_outcome_id,
        target_outcome_id=target_outcome.boundary_outcome_id,
        baseline_disposition=BoundaryDisposition.CONFIRMED_MATCH,
        target_disposition=BoundaryDisposition.CONFIRMED_MATCH,
        baseline_provenance=ProvenanceSource.ENGINE_EVALUATED,
        target_provenance=ProvenanceSource.ENGINE_EVALUATED,
        baseline_composition=None,
        target_composition=None,
        difference_detail=(),
        baseline_evidence_packet_id=baseline_outcome.evidence_packet_id,
        target_evidence_packet_id=target_outcome.evidence_packet_id,
        baseline_evidence_availability=EvidenceAvailability.AVAILABLE,
        target_evidence_availability=EvidenceAvailability.AVAILABLE,
        baseline_reason_code="same",
        baseline_unresolved_marker=None,
        target_reason_code="same",
        target_unresolved_marker=None,
    )

    def failing_evaluator(_comparison_input: ComparisonInput):
        raise ComparisonEvaluationError(
            "simulated evaluator failure",
            partial_items=(partial_item,),
        )

    before = _matching_state(session_factory, (baseline.run_id, target.run_id))
    failed = _compare(
        session_factory,
        baseline.run_id,
        target.run_id,
        evaluator=failing_evaluator,
    )
    failed_result = failed.comparison
    assert failed_result.completion_state is CompletionState.FAILED
    assert failed_result.is_failed is True
    assert failed_result.attempt_number == 1
    assert failed_result.items == ()
    assert failed_result.uncompared_groups == ()
    assert failed_result.condition_comparisons == ()
    assert failed_result.boundary_summaries == ()
    assert failed_result.technical_conditions == ()
    assert failed_result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert len(failed_result.diagnostic_partial_items) == 1
    diagnostic = failed_result.diagnostic_partial_items[0]
    assert diagnostic.item_kind.value == "Diagnostic"
    assert diagnostic.is_incomplete is True
    assert diagnostic.classification is None
    assert diagnostic.item_id is not None
    assert failed_result.outcome_coverage["error"] == "simulated evaluator failure"
    assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == before
    with session_factory() as session:
        header = session.get(RunComparison, failed_result.comparison_id)
        assert header is not None
        assert header.failure_message == "simulated evaluator failure"
        item_row = session.scalars(
            select(RunComparisonItem).where(
                RunComparisonItem.comparison_id == failed_result.comparison_id
            )
        ).one()
        assert item_row.item_kind == "Diagnostic"
        assert item_row.is_incomplete is True
        assert item_row.classification is None
    reloaded_failed = _read(session_factory, failed_result.comparison_id)
    assert reloaded_failed == failed_result

    second = _compare(session_factory, baseline.run_id, target.run_id)
    assert second.reused_existing is False
    assert second.comparison.comparison_id != failed_result.comparison_id
    assert second.comparison.attempt_number == 2
    assert second.comparison.completion_state is CompletionState.COMPLETED
    assert len(second.comparison.items) == 1
    assert second.comparison.diagnostic_partial_items == ()
    retained = _read(session_factory, failed_result.comparison_id)
    assert retained.completion_state is CompletionState.FAILED
    assert len(retained.diagnostic_partial_items) == 1


def test_concurrent_requests_serialise_to_one_completed_attempt(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)

    barrier = threading.Barrier(2)

    def _run_request():
        barrier.wait(timeout=10)
        return _compare(session_factory, baseline.run_id, target.run_id)

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [executor.submit(_run_request) for _ in range(2)]
        results = [future.result(timeout=30) for future in futures]

    assert len({result.comparison.comparison_id for result in results}) == 1
    assert sorted(result.reused_existing for result in results) == [False, True]
    assert all(
        result.comparison.completion_state is CompletionState.COMPLETED for result in results
    )
    assert _count(session_factory, RunComparison) == 1
    assert _count(session_factory, RunComparisonItem) == 1


def test_persist_failure_rolls_back_every_comparison_row(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(
        session_factory,
        label="rollback",
        period_context=SHARED_PERIOD,
        orders=(("ORD-1", "REF-1"), ("ORD-2", "REF-2")),
        payments=(("PAY-1", "GW-1", "REF-1"), ("PAY-2", "GW-2", "REF-2")),
    )
    specs = (
        UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),
        UnitSpec("u2", ("ORD-2",), ("PAY-2",), reason_code="same"),
    )
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    before = _matching_state(session_factory, (baseline.run_id, target.run_id))

    fixed_id = uuid.uuid4()
    with pytest.raises(RunComparisonError) as failure:
        _compare(
            session_factory,
            baseline.run_id,
            target.run_id,
            id_factory=lambda: fixed_id,
        )
    assert failure.value.stage == "persistence"
    for model in (
        RunComparison,
        RunComparisonItem,
        RunComparisonUncomparedGroup,
        RunComparisonCondition,
        RunComparisonTechnicalCondition,
    ):
        assert _count(session_factory, model) == 0
    assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == before


def test_database_guards_constraints_and_source_immutability(
    migrated_engine,
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    before = _matching_state(session_factory, (baseline.run_id, target.run_id))
    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == before

    comparison_id = result.comparison_id
    item_id = result.items[0].item_id
    assert item_id is not None

    def _rejected(statement: str, params: dict[str, object] | None = None) -> None:
        with pytest.raises(DBAPIError):
            with migrated_engine.begin() as connection:
                connection.execute(text(statement), params or {})

    _rejected(
        "UPDATE run_comparison SET failure_message = 'changed' WHERE comparison_id = :id",
        {"id": comparison_id},
    )
    _rejected(
        "DELETE FROM run_comparison WHERE comparison_id = :id",
        {"id": comparison_id},
    )
    _rejected("TRUNCATE TABLE run_comparison CASCADE")
    _rejected(
        "UPDATE run_comparison_item SET classification = 'Unchanged' "
        "WHERE comparison_item_id = :id",
        {"id": item_id},
    )
    _rejected(
        "DELETE FROM run_comparison_item WHERE comparison_item_id = :id",
        {"id": item_id},
    )
    _rejected(
        "UPDATE matching_run_identity_definition SET identity_definition_ref = 'changed' "
        "WHERE matching_run_id = :id",
        {"id": baseline.run_id},
    )
    _rejected(
        "DELETE FROM matching_run_identity_definition WHERE matching_run_id = :id",
        {"id": baseline.run_id},
    )
    _rejected(
        "TRUNCATE TABLE matching_run_identity_definition CASCADE",
    )
    _rejected(
        "DELETE FROM matching_run_identity_boundary_declaration " "WHERE matching_run_id = :id",
        {"id": baseline.run_id},
    )
    _rejected(
        "UPDATE matching_run_identity_boundary_declaration SET anchor_side = 'second_stage' "
        "WHERE matching_run_id = :id",
        {"id": baseline.run_id},
    )
    _rejected(
        "TRUNCATE TABLE matching_run_boundary_evaluation CASCADE",
    )

    with session_factory() as session:
        item_row = session.get(RunComparisonItem, item_id)
        assert item_row is not None
        cross_run_item = RunComparisonItem(
            comparison_item_id=uuid.uuid4(),
            comparison_id=comparison_id,
            item_kind=item_row.item_kind,
            is_incomplete=item_row.is_incomplete,
            boundary=item_row.boundary,
            identity_key=f"{item_row.identity_key}:cross-run",
            anchor_side=item_row.anchor_side,
            anchor_reference=item_row.anchor_reference,
            identity_state=item_row.identity_state,
            pairing_result=item_row.pairing_result,
            classification=item_row.classification,
            baseline_run_id=item_row.baseline_run_id,
            baseline_outcome_id=item_row.target_outcome_id,
            target_run_id=item_row.target_run_id,
            target_outcome_id=item_row.target_outcome_id,
            baseline_disposition=item_row.baseline_disposition,
            target_disposition=item_row.target_disposition,
            baseline_provenance=item_row.baseline_provenance,
            target_provenance=item_row.target_provenance,
            baseline_composition=item_row.baseline_composition,
            target_composition=item_row.target_composition,
            difference_detail=item_row.difference_detail,
            baseline_evidence_packet_id=item_row.baseline_evidence_packet_id,
            target_evidence_packet_id=item_row.target_evidence_packet_id,
            baseline_evidence_availability=item_row.baseline_evidence_availability,
            target_evidence_availability=item_row.target_evidence_availability,
            baseline_reason_code=item_row.baseline_reason_code,
            baseline_unresolved_marker=item_row.baseline_unresolved_marker,
            target_reason_code=item_row.target_reason_code,
            target_unresolved_marker=item_row.target_unresolved_marker,
        )
        session.add(cross_run_item)
        with pytest.raises(DBAPIError):
            session.commit()
        session.rollback()

    refused = _compare(
        session_factory,
        baseline.run_id,
        _build_run(session_factory, context, specs).run_id,
    ).comparison
    assert refused.completion_state is CompletionState.REFUSED
    assert refused.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISSING
    with session_factory() as session:
        session.add(
            RunComparisonTechnicalCondition(
                technical_condition_id=uuid.uuid4(),
                comparison_id=refused.comparison_id,
                code="Child Guard Probe",
                condition_key="probe",
                message="must be rejected on refused parent",
                details={},
                recorded_at=NOW,
            )
        )
        with pytest.raises(DBAPIError):
            session.commit()
        session.rollback()


def test_migration_downgrade_and_upgrade_preserve_matching_records(
    migrated_engine,
    prepared_database: DatabaseSettings,
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_context(session_factory, period_context=SHARED_PERIOD)
    specs = (UnitSpec("u1", ("ORD-1",), ("PAY-1",), reason_code="same"),)
    baseline = _build_run(session_factory, context, specs)
    target = _build_run(session_factory, context, specs)
    definition = _definition("identity-v1")
    _declare(session_factory, baseline.run_id, definition=definition)
    _declare(session_factory, target.run_id, definition=definition)
    result = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert result.completion_state is CompletionState.COMPLETED
    origin_before = _matching_state(session_factory, (baseline.run_id, target.run_id))

    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    try:
        command.downgrade(config, "20261230_0008")
        tables = set(inspect(migrated_engine).get_table_names())
        for table in NEW_TABLES:
            assert table not in tables
        assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == origin_before
    finally:
        command.upgrade(config, "head")

    tables = set(inspect(migrated_engine).get_table_names())
    for table in NEW_TABLES:
        assert table in tables
    assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == origin_before
    for model in (
        RunComparison,
        RunComparisonItem,
        RunComparisonUncomparedGroup,
        RunComparisonCondition,
        RunComparisonTechnicalCondition,
        MatchingRunIdentityDefinition,
        MatchingRunIdentityBoundaryDeclaration,
        MatchingRunBoundaryEvaluation,
    ):
        assert _count(session_factory, model) == 0

    recreated = _declare(session_factory, baseline.run_id, definition=definition)
    assert recreated.reused_existing is False
    _declare(session_factory, target.run_id, definition=definition)
    compared = _compare(session_factory, baseline.run_id, target.run_id).comparison
    assert compared.completion_state is CompletionState.COMPLETED
    assert compared.items[0].classification is OutcomeClassification.UNCHANGED
    assert _matching_state(session_factory, (baseline.run_id, target.run_id)) == origin_before
