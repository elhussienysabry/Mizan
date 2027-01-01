"""PostgreSQL integration tests for Evidence Packet recording.

These tests cover the application use case against the isolated PostgreSQL test
database: packet persistence, provenance coexistence, cardinality, target kinds,
ownership and run isolation, rollback, and immutability. They never point at
the developer database.
"""

from __future__ import annotations

import hashlib
import threading
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

import mizan.infrastructure.database.repositories.matching as matching_repository_module
from mizan.application.use_cases import (
    BoundaryOutcomeRecordingError,
    DeclaredBoundaryOutcome,
    DeclaredBoundaryOutcomeComposition,
    EvidencePacketMarkerInput,
    EvidencePacketRecordingError,
    EvidencePacketReferenceInput,
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
    GetMatchingRunResultRequest,
    GetMatchingRunResultUseCase,
    MatchingRunFinalizationError,
    MatchingRunResult,
    RecordDeclaredBoundaryOutcomesRequest,
    RecordDeclaredBoundaryOutcomesUseCase,
    RecordEvidencePacketRequest,
    RecordEvidencePacketUseCase,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryEvaluation,
    BoundaryOutcome,
    CandidateSet,
    ComparisonUnit,
    ComparisonUnitMember,
    EvidenceMarkerKind,
    EvidenceTargetKind,
    MatchGroup,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalRecord,
    MappingConfigurationVersion,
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
    EvidenceMarker as EvidenceMarkerModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidencePacket as EvidencePacketModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidenceReference as EvidenceReferenceModel,
)
from mizan.infrastructure.database.models.matching import (
    MatchGroup as MatchGroupModel,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingRepository,
    MatchingRunStateError,
)
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"

NOW = datetime(2026, 8, 1, tzinfo=UTC)
ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"
ORDERS_TO_PAYMENTS = ReconciliationBoundary.ORDERS_TO_PAYMENTS

TRUNCATE_TABLES = (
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
class Context:
    snapshot_id: uuid.UUID
    rule_version_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    file_id: uuid.UUID
    raw_record_ids: tuple[uuid.UUID, ...]
    validation_result_ids: tuple[uuid.UUID, ...]
    canonical_record_ids: tuple[uuid.UUID, ...]
    orders: tuple[uuid.UUID, ...]
    payments: tuple[uuid.UUID, ...]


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


def _seed_context(
    session_factory: sessionmaker[Session],
    *,
    label: str = "evidence-packet",
) -> Context:
    suffix = uuid.uuid4().hex
    snapshot_id = uuid.uuid4()
    file_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()
    record_ids = tuple(uuid.uuid4() for _ in range(10))
    validation_result_ids = tuple(uuid.uuid4() for _ in range(10))
    canonical_record_ids = tuple(uuid.uuid4() for _ in range(10))
    record_types = (ORDER_TYPE,) * 5 + (PAYMENT_TYPE,) * 5

    with session_factory() as session:
        session.add_all(
            [
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=NOW,
                    supplied_reference=f"{label}-{suffix}",
                    period_context=None,
                ),
                RuleConfigurationVersion(
                    rule_version_id=rule_version_id,
                    version_label=f"matching-rules-{label}-{suffix}",
                    configuration_format_version="1",
                    definition_payload={"scope": "matching"},
                    provisional_label="matching rules provisional under OQ-004",
                    declared_at=NOW,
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
                for index, record_id in enumerate(record_ids)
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
                for result_id, record_id in zip(validation_result_ids, record_ids, strict=True)
            ]
        )
        session.flush()
        canonical_records = [
            CanonicalRecord(
                canonical_record_id=canonical_record_id,
                canonicalization_run_id=canonicalization_run_id,
                source_record_id=record_id,
                ingestion_validation_result_id=result_id,
                canonical_record_type=record_type,
            )
            for canonical_record_id, record_id, result_id, record_type in zip(
                canonical_record_ids,
                record_ids,
                validation_result_ids,
                record_types,
                strict=True,
            )
        ]
        session.add_all(canonical_records)
        session.commit()

    orders = tuple(
        record.canonical_record_id
        for record in canonical_records
        if record.canonical_record_type == ORDER_TYPE
    )
    payments = tuple(
        record.canonical_record_id
        for record in canonical_records
        if record.canonical_record_type == PAYMENT_TYPE
    )
    return Context(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        ingestion_run_id=ingestion_run_id,
        canonicalization_run_id=canonicalization_run_id,
        file_id=file_id,
        raw_record_ids=record_ids,
        validation_result_ids=validation_result_ids,
        canonical_record_ids=canonical_record_ids,
        orders=orders,
        payments=payments,
    )


@pytest.fixture
def context(session_factory: sessionmaker[Session]) -> Context:
    return _seed_context(session_factory)


def _create_run(session_factory: sessionmaker[Session], context: Context) -> uuid.UUID:
    run = MatchingRepository(session_factory).create_run(
        snapshot_id=context.snapshot_id,
        ingestion_run_id=context.ingestion_run_id,
        canonicalization_run_id=context.canonicalization_run_id,
        rule_version_id=context.rule_version_id,
        boundaries=(ORDERS_TO_PAYMENTS,),
        started_at=NOW,
    )
    return run.matching_run_id


def _create_unit(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    order_ids: tuple[uuid.UUID, ...],
    payment_ids: tuple[uuid.UUID, ...],
    composition: RelationshipComposition = RelationshipComposition.ONE_TO_ONE,
    eligibility: UnitEligibility = UnitEligibility.ELIGIBLE,
) -> ComparisonUnit:
    unit = ComparisonUnit(
        comparison_unit_id=uuid.uuid4(),
        run_id=run_id,
        boundary=ORDERS_TO_PAYMENTS,
        composition=composition,
        eligibility=eligibility,
        members=tuple(
            ComparisonUnitMember(
                canonical_record_id=order_id,
                canonical_record_type=ORDER_TYPE,
                side=MemberSide.FIRST_STAGE,
            )
            for order_id in order_ids
        )
        + tuple(
            ComparisonUnitMember(
                canonical_record_id=payment_id,
                canonical_record_type=PAYMENT_TYPE,
                side=MemberSide.SECOND_STAGE,
            )
            for payment_id in payment_ids
        ),
    )
    MatchingRepository(session_factory).create_comparison_unit(unit, recorded_at=NOW)
    return unit


def _record_caller_outcome(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    unit: ComparisonUnit,
    *,
    disposition: BoundaryDisposition = BoundaryDisposition.UNMATCHED_EXCEPTION,
    composition: DeclaredBoundaryOutcomeComposition | None = None,
) -> uuid.UUID:
    result = RecordDeclaredBoundaryOutcomesUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        RecordDeclaredBoundaryOutcomesRequest(
            matching_run_id=run_id,
            outcomes=(
                DeclaredBoundaryOutcome(
                    comparison_unit_id=unit.comparison_unit_id,
                    disposition=disposition,
                    reason_code="caller declared",
                    composition=composition,
                ),
            ),
        )
    )
    return result.outcomes[0].boundary_outcome_id


def _record_evaluated_outcome(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    unit: ComparisonUnit,
    *,
    disposition: BoundaryDisposition = BoundaryDisposition.UNMATCHED_EXCEPTION,
) -> uuid.UUID:
    outcome = BoundaryOutcome(
        boundary_outcome_id=uuid.uuid4(),
        run_id=run_id,
        boundary=unit.boundary,
        disposition=disposition,
        disposition_provenance=ProvenanceSource.ENGINE_EVALUATED,
        reason_code=None,
        unresolved_marker="evaluation policy remains provisional",
    )
    match_group = None
    candidate_set = None
    if disposition is BoundaryDisposition.CONFIRMED_MATCH:
        match_group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=unit.member_record_ids,
        )
    elif disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
        candidate_set = CandidateSet(
            candidate_set_id=uuid.uuid4(),
            run_id=run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=unit.member_record_ids,
        )
    MatchingRepository(session_factory).record_boundary_evaluation(
        BoundaryEvaluation(
            unit=unit,
            outcome=outcome,
            match_group=match_group,
            candidate_set=candidate_set,
        ),
        recorded_at=NOW,
    )
    return outcome.boundary_outcome_id


def _record_packet(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    outcome_id: uuid.UUID,
    *,
    references: tuple[EvidencePacketReferenceInput, ...] = (),
    markers: tuple[EvidencePacketMarkerInput, ...] = (),
    assembled_at: datetime = NOW,
    packet_id: uuid.UUID | None = None,
):
    return RecordEvidencePacketUseCase(
        session_factory=session_factory,
        clock=lambda: assembled_at,
        id_factory=(lambda: packet_id) if packet_id is not None else uuid.uuid4,
    ).execute(
        RecordEvidencePacketRequest(
            matching_run_id=run_id,
            boundary_outcome_id=outcome_id,
            references=references,
            markers=markers,
        )
    )


def _reference(
    target_kind: EvidenceTargetKind,
    target_id: uuid.UUID,
    *,
    cited_location: str | None = None,
    cited_value_context: str | None = None,
) -> EvidencePacketReferenceInput:
    return EvidencePacketReferenceInput(
        target_kind=target_kind,
        target_id=target_id,
        cited_location=cited_location,
        cited_value_context=cited_value_context,
    )


def _marker(
    marker_kind: EvidenceMarkerKind,
    marker_context: str,
    *,
    related_reference_index: int | None = None,
) -> EvidencePacketMarkerInput:
    return EvidencePacketMarkerInput(
        marker_kind=marker_kind,
        marker_context=marker_context,
        related_reference_index=related_reference_index,
    )


def _count(session_factory: sessionmaker[Session], model: type[object]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(model)) or 0


def _assert_no_packet_records(session_factory: sessionmaker[Session]) -> None:
    assert _count(session_factory, EvidencePacketModel) == 0
    assert _count(session_factory, ReferenceTarget) == 0
    assert _count(session_factory, EvidenceReferenceModel) == 0
    assert _count(session_factory, EvidenceMarkerModel) == 0


def _row_state(row: object) -> tuple[object, ...]:
    return tuple(
        getattr(row, column.name)  # type: ignore[arg-type]
        for column in row.__table__.columns  # type: ignore[attr-defined]
    )


def _table_state(session: Session, model: type[object]) -> list[tuple[object, ...]]:
    rows = session.scalars(select(model)).all()  # type: ignore[arg-type]
    return sorted((_row_state(row) for row in rows), key=repr)


def _immutable_state(
    session_factory: sessionmaker[Session],
) -> dict[str, list[tuple[object, ...]]]:
    models = {
        "boundary_outcome": BoundaryOutcomeModel,
        "match_group": MatchGroupModel,
        "match_group_member": MatchGroupMember,
        "candidate_set": CandidateSetModel,
        "candidate_set_member": CandidateSetMember,
        "comparison_unit": ComparisonUnitModel,
        "comparison_unit_member": ComparisonUnitMemberModel,
        "canonical_record": CanonicalRecord,
        "source_file": SourceFile,
        "raw_source_record": RawSourceRecord,
        "validation_result": ValidationResult,
    }
    with session_factory() as session:
        return {name: _table_state(session, model) for name, model in models.items()}


def test_records_packet_with_references_targets_markers_and_association(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    packet_id = uuid.uuid4()

    result = _record_packet(
        session_factory,
        run_id,
        outcome_id,
        packet_id=packet_id,
        references=(
            _reference(
                EvidenceTargetKind.CANONICAL_RECORD,
                context.orders[0],
                cited_location="Orders row 2",
                cited_value_context="ORD-1001",
            ),
            _reference(
                EvidenceTargetKind.RAW_SOURCE_RECORD,
                context.raw_record_ids[0],
            ),
        ),
        markers=(
            _marker(
                EvidenceMarkerKind.UNAVAILABLE,
                "bank reference was not supplied",
                related_reference_index=1,
            ),
            _marker(
                EvidenceMarkerKind.MISSING,
                "no settlement line detail",
                related_reference_index=None,
            ),
        ),
    )

    assert result.evidence_packet_id == packet_id
    assert result.matching_run_id == run_id
    assert result.boundary_outcome_id == outcome_id
    assert result.assembled_at == NOW

    with session_factory() as session:
        packet = session.get(EvidencePacketModel, packet_id)
        assert packet is not None
        assert packet.matching_run_id == run_id
        assert packet.boundary_outcome_id == outcome_id
        assert packet.assembled_at == NOW

        references = session.scalars(
            select(EvidenceReferenceModel).where(
                EvidenceReferenceModel.evidence_packet_id == packet_id
            )
        ).all()
        assert len(references) == 2
        references_by_target: dict[uuid.UUID, tuple[ReferenceTarget, EvidenceReferenceModel]] = {}
        for reference in references:
            target = session.get(ReferenceTarget, reference.target_id)
            assert target is not None
            if target.target_kind == "canonical_record":
                references_by_target[target.canonical_record_id] = (target, reference)
            else:
                assert target.target_kind == "raw_source_record"
                references_by_target[target.raw_source_record_id] = (target, reference)

        canonical_target, canonical_reference = references_by_target[context.orders[0]]
        assert canonical_target.canonical_record_id == context.orders[0]
        assert canonical_reference.cited_location == "Orders row 2"
        assert canonical_reference.cited_value_context == "ORD-1001"
        raw_target, raw_reference = references_by_target[context.raw_record_ids[0]]
        assert raw_target.raw_source_record_id == context.raw_record_ids[0]
        assert raw_reference.cited_location is None
        assert raw_reference.cited_value_context is None

        markers = session.scalars(
            select(EvidenceMarkerModel).where(EvidenceMarkerModel.evidence_packet_id == packet_id)
        ).all()
        assert len(markers) == 2
        markers_by_kind = {marker.marker_kind: marker for marker in markers}
        unavailable = markers_by_kind["unavailable"]
        assert unavailable.marker_context == "bank reference was not supplied"
        related_reference = session.get(EvidenceReferenceModel, unavailable.related_reference_id)
        assert related_reference is not None
        related_target = session.get(ReferenceTarget, related_reference.target_id)
        assert related_target is not None
        assert related_target.raw_source_record_id == context.raw_record_ids[0]
        missing = markers_by_kind["missing"]
        assert missing.marker_context == "no settlement line detail"
        assert missing.related_reference_id is None


def test_provenance_coexists_and_recording_does_not_change_outcomes(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    declared_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    evaluated_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )
    declared_outcome_id = _record_caller_outcome(
        session_factory,
        run_id,
        declared_unit,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
    )
    evaluated_outcome_id = _record_evaluated_outcome(
        session_factory,
        run_id,
        evaluated_unit,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
    )

    declared_result = _record_packet(
        session_factory,
        run_id,
        declared_outcome_id,
        references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[0]),),
    )
    evaluated_result = _record_packet(
        session_factory,
        run_id,
        evaluated_outcome_id,
        references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[1]),),
    )

    with session_factory() as session:
        assert session.get(EvidencePacketModel, declared_result.evidence_packet_id) is not None
        assert session.get(EvidencePacketModel, evaluated_result.evidence_packet_id) is not None
        declared_outcome = session.get(BoundaryOutcomeModel, declared_outcome_id)
        evaluated_outcome = session.get(BoundaryOutcomeModel, evaluated_outcome_id)
        assert declared_outcome is not None
        assert evaluated_outcome is not None
        assert declared_outcome.disposition_provenance == "caller_declared"
        assert declared_outcome.disposition == "Unmatched / Exception"
        assert evaluated_outcome.disposition_provenance == "engine_evaluated"
        assert evaluated_outcome.disposition == "Confirmed Match"


def test_second_packet_for_same_outcome_is_rejected_without_changes(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    first = _record_packet(
        session_factory,
        run_id,
        outcome_id,
        references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[0]),),
        markers=(_marker(EvidenceMarkerKind.MISSING, "initial marker"),),
    )
    packet_count = _count(session_factory, EvidencePacketModel)
    target_count = _count(session_factory, ReferenceTarget)
    reference_count = _count(session_factory, EvidenceReferenceModel)
    marker_count = _count(session_factory, EvidenceMarkerModel)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[1]),),
            markers=(_marker(EvidenceMarkerKind.UNAVAILABLE, "replacement marker"),),
        )

    assert excinfo.value.stage == "persistence"
    assert "already holds an evidence packet" in str(excinfo.value)
    assert _count(session_factory, EvidencePacketModel) == packet_count == 1
    assert _count(session_factory, ReferenceTarget) == target_count == 1
    assert _count(session_factory, EvidenceReferenceModel) == reference_count == 1
    assert _count(session_factory, EvidenceMarkerModel) == marker_count == 1
    with session_factory() as session:
        packet = session.get(EvidencePacketModel, first.evidence_packet_id)
        assert packet is not None


def test_different_outcomes_in_one_run_each_receive_one_packet(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    first_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    second_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )
    first_outcome = _record_caller_outcome(session_factory, run_id, first_unit)
    second_outcome = _record_caller_outcome(session_factory, run_id, second_unit)

    first = _record_packet(session_factory, run_id, first_outcome)
    second = _record_packet(session_factory, run_id, second_outcome)

    assert first.evidence_packet_id != second.evidence_packet_id
    assert _count(session_factory, EvidencePacketModel) == 2
    with session_factory() as session:
        packets = {
            packet.evidence_packet_id: packet
            for packet in session.scalars(select(EvidencePacketModel)).all()
        }
    assert packets[first.evidence_packet_id].boundary_outcome_id == first_outcome
    assert packets[second.evidence_packet_id].boundary_outcome_id == second_outcome
    assert {packet.matching_run_id for packet in packets.values()} == {run_id}


def test_empty_packet_persists_successfully(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    packet_id = uuid.uuid4()

    result = _record_packet(session_factory, run_id, outcome_id, packet_id=packet_id)

    assert result.evidence_packet_id == packet_id
    assert _count(session_factory, EvidencePacketModel) == 1
    assert _count(session_factory, ReferenceTarget) == 0
    assert _count(session_factory, EvidenceReferenceModel) == 0
    assert _count(session_factory, EvidenceMarkerModel) == 0
    with session_factory() as session:
        packet = session.get(EvidencePacketModel, packet_id)
        assert packet is not None
        assert packet.boundary_outcome_id == outcome_id


def test_all_supported_target_kinds_and_multiple_references_persist(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    expected_targets = (
        (EvidenceTargetKind.SOURCE_FILE, context.file_id),
        (EvidenceTargetKind.RAW_SOURCE_RECORD, context.raw_record_ids[0]),
        (EvidenceTargetKind.VALIDATION_RESULT, context.validation_result_ids[0]),
        (EvidenceTargetKind.CANONICAL_RECORD, context.orders[0]),
        (EvidenceTargetKind.COMPARISON_UNIT, unit.comparison_unit_id),
        (EvidenceTargetKind.RECONCILIATION_RUN, run_id),
    )
    references = tuple(
        _reference(kind, target_id, cited_location=f"location {index}")
        for index, (kind, target_id) in enumerate(expected_targets)
    )
    markers = (
        _marker(
            EvidenceMarkerKind.AVAILABLE,
            "source file is available",
            related_reference_index=0,
        ),
        _marker(
            EvidenceMarkerKind.UNRESOLVED,
            "run context needs review",
            related_reference_index=5,
        ),
    )

    result = _record_packet(
        session_factory,
        run_id,
        outcome_id,
        references=references,
        markers=markers,
    )

    assert _count(session_factory, EvidenceReferenceModel) == 6
    assert _count(session_factory, ReferenceTarget) == 6
    assert _count(session_factory, EvidenceMarkerModel) == 2
    with session_factory() as session:
        stored_references = {
            reference.evidence_reference_id: reference
            for reference in session.scalars(
                select(EvidenceReferenceModel).where(
                    EvidenceReferenceModel.evidence_packet_id == result.evidence_packet_id
                )
            ).all()
        }
        by_target_kind: dict[str, ReferenceTarget] = {}
        for reference in stored_references.values():
            target = session.get(ReferenceTarget, reference.target_id)
            assert target is not None
            by_target_kind[target.target_kind] = target
            assert reference.matching_run_id == run_id

        target_columns = {
            EvidenceTargetKind.SOURCE_FILE.value: "source_file_id",
            EvidenceTargetKind.RAW_SOURCE_RECORD.value: "raw_source_record_id",
            EvidenceTargetKind.VALIDATION_RESULT.value: "validation_result_id",
            EvidenceTargetKind.CANONICAL_RECORD.value: "canonical_record_id",
            EvidenceTargetKind.COMPARISON_UNIT.value: "comparison_unit_id",
            EvidenceTargetKind.RECONCILIATION_RUN.value: "matching_run_id",
        }
        assert set(by_target_kind) == set(target_columns)
        for kind, target_id in expected_targets:
            target = by_target_kind[kind.value]
            matching_columns = [
                column for column in target_columns.values() if getattr(target, column) is not None
            ]
            assert matching_columns == [target_columns[kind.value]]
            assert getattr(target, target_columns[kind.value]) == target_id

        stored_markers = session.scalars(
            select(EvidenceMarkerModel).where(
                EvidenceMarkerModel.evidence_packet_id == result.evidence_packet_id
            )
        ).all()
        markers_by_context = {marker.marker_context: marker for marker in stored_markers}
        first_marker = markers_by_context["source file is available"]
        first_reference = session.get(EvidenceReferenceModel, first_marker.related_reference_id)
        assert first_reference is not None
        first_target = session.get(ReferenceTarget, first_reference.target_id)
        assert first_target is not None
        assert first_target.source_file_id == context.file_id
        second_marker = markers_by_context["run context needs review"]
        second_reference = session.get(EvidenceReferenceModel, second_marker.related_reference_id)
        assert second_reference is not None
        second_target = session.get(ReferenceTarget, second_reference.target_id)
        assert second_target is not None
        assert second_target.matching_run_id == run_id


def test_outcome_from_another_matching_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    first_run_id = _create_run(session_factory, context)
    second_run_id = _create_run(session_factory, context)
    first_unit = _create_unit(
        session_factory,
        first_run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    second_unit = _create_unit(
        session_factory,
        second_run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )
    _record_caller_outcome(session_factory, first_run_id, first_unit)
    second_outcome_id = _record_caller_outcome(session_factory, second_run_id, second_unit)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(session_factory, first_run_id, second_outcome_id)

    assert excinfo.value.stage == "persistence"
    assert "another matching run" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_target_from_another_snapshot_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    other_context = _seed_context(session_factory, label="other-snapshot")

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(_reference(EvidenceTargetKind.SOURCE_FILE, other_context.file_id),),
        )

    assert excinfo.value.stage == "persistence"
    assert "snapshot" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_target_from_another_ingestion_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    other_context = _seed_context(session_factory, label="other-ingestion")

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(
                _reference(
                    EvidenceTargetKind.VALIDATION_RESULT,
                    other_context.validation_result_ids[0],
                ),
            ),
        )

    assert excinfo.value.stage == "persistence"
    assert "ingestion run" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_target_from_another_canonicalization_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    other_context = _seed_context(session_factory, label="other-canonicalization")

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(
                _reference(
                    EvidenceTargetKind.CANONICAL_RECORD,
                    other_context.orders[0],
                ),
            ),
        )

    assert excinfo.value.stage == "persistence"
    assert "canonicalization context" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_comparison_unit_from_another_matching_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    first_run_id = _create_run(session_factory, context)
    second_run_id = _create_run(session_factory, context)
    first_unit = _create_unit(
        session_factory,
        first_run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    second_unit = _create_unit(
        session_factory,
        second_run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )
    outcome_id = _record_caller_outcome(session_factory, first_run_id, first_unit)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            first_run_id,
            outcome_id,
            references=(
                _reference(
                    EvidenceTargetKind.COMPARISON_UNIT,
                    second_unit.comparison_unit_id,
                ),
            ),
        )

    assert excinfo.value.stage == "persistence"
    assert "comparison unit must belong to the matching run" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_missing_target_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, uuid.uuid4()),),
        )

    assert excinfo.value.stage == "persistence"
    assert "canonical record not found" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_missing_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(session_factory, uuid.uuid4(), uuid.uuid4())

    assert excinfo.value.stage == "run_resolution"
    assert "not found" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


@pytest.mark.parametrize(
    "status",
    ["COMPLETED", "PARTIALLY_COMPLETED", "FAILED"],
)
def test_non_running_finalized_run_is_rejected_without_writes(
    session_factory: sessionmaker[Session],
    context: Context,
    status: str,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    with session_factory() as session:
        session.execute(
            update(MatchingRun)
            .where(MatchingRun.matching_run_id == run_id)
            .values(run_status=status, finalized_at=NOW)
        )
        session.commit()

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(session_factory, run_id, outcome_id)

    assert excinfo.value.stage == "run_resolution"
    assert status in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_failure_after_earlier_reference_insert_rolls_back_everything(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(
                _reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[0]),
                _reference(EvidenceTargetKind.CANONICAL_RECORD, uuid.uuid4()),
            ),
        )

    assert excinfo.value.stage == "persistence"
    assert "canonical record not found" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_marker_insertion_failure_rolls_back_everything(
    session_factory: sessionmaker[Session],
    context: Context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)

    def failing_marker(*args: object, **kwargs: object) -> None:
        raise RuntimeError("simulated marker insertion failure")

    monkeypatch.setattr(matching_repository_module, "EvidenceMarker", failing_marker)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        _record_packet(
            session_factory,
            run_id,
            outcome_id,
            references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[0]),),
            markers=(
                _marker(
                    EvidenceMarkerKind.MISSING,
                    "marker that cannot be inserted",
                    related_reference_index=0,
                ),
            ),
        )

    assert excinfo.value.stage == "persistence"
    assert "simulated marker insertion failure" in str(excinfo.value)
    _assert_no_packet_records(session_factory)


def test_recording_packet_does_not_modify_outcome_composition_or_source_records(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(
        session_factory,
        run_id,
        unit,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        composition=DeclaredBoundaryOutcomeComposition(
            kind="match_group",
            member_record_ids=unit.member_record_ids,
        ),
    )
    before = _immutable_state(session_factory)

    result = _record_packet(
        session_factory,
        run_id,
        outcome_id,
        references=(
            _reference(
                EvidenceTargetKind.SOURCE_FILE,
                context.file_id,
                cited_location="File 1",
            ),
            _reference(
                EvidenceTargetKind.RAW_SOURCE_RECORD,
                context.raw_record_ids[0],
            ),
            _reference(
                EvidenceTargetKind.VALIDATION_RESULT,
                context.validation_result_ids[0],
            ),
            _reference(
                EvidenceTargetKind.CANONICAL_RECORD,
                context.orders[0],
            ),
            _reference(
                EvidenceTargetKind.COMPARISON_UNIT,
                unit.comparison_unit_id,
            ),
            _reference(
                EvidenceTargetKind.RECONCILIATION_RUN,
                run_id,
            ),
        ),
        markers=(
            _marker(
                EvidenceMarkerKind.UNAVAILABLE,
                "bank reference was not supplied",
                related_reference_index=0,
            ),
        ),
    )

    assert result.evidence_packet_id is not None
    after = _immutable_state(session_factory)
    assert after == before


# --- Matching run finalization (Phase 8.5) ---------------------------------


def _finalize(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
    *,
    execution_failure: str | None = None,
    finalized_at: datetime = NOW,
):
    return FinalizeMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: finalized_at,
    ).execute(
        FinalizeMatchingRunRequest(
            matching_run_id=run_id,
            execution_failure=execution_failure,
        )
    )


def _run_row(session_factory: sessionmaker[Session], run_id: uuid.UUID) -> MatchingRun:
    with session_factory() as session:
        row = session.get(MatchingRun, run_id)
        assert row is not None
        return row


def _reason_codes(result) -> set[str]:
    context = result.limitation_context
    assert context is not None
    reasons = context["structural_reasons"]
    assert isinstance(reasons, list)
    return {reason["code"] for reason in reasons}


def test_all_ineligible_units_finalize_completed(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
        eligibility=UnitEligibility.INELIGIBLE,
    )

    result = _finalize(session_factory, run_id)

    assert result.run_status == "COMPLETED"
    assert result.limitation_context is None
    assert result.finalized_at == NOW
    assert result.total_units == 2
    assert result.eligible_units == 0
    assert result.engine_evaluated_eligible_units == 0
    row = _run_row(session_factory, run_id)
    assert row.run_status == "COMPLETED"
    assert row.finalized_at == NOW
    assert row.limitation_context is None


def test_all_eligible_engine_evaluated_units_finalize_completed(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_evaluated_outcome(session_factory, run_id, unit)
    _record_packet(session_factory, run_id, outcome_id)

    result = _finalize(session_factory, run_id)

    assert result.run_status == "COMPLETED"
    assert result.limitation_context is None
    assert result.evaluated_coverage_complete is True
    assert result.outcome_ids == (outcome_id,)


def test_caller_declared_outcome_never_counts_as_evaluated_coverage(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    _record_packet(session_factory, run_id, outcome_id)

    result = _finalize(session_factory, run_id)

    assert result.run_status == "PARTIALLY_COMPLETED"
    assert _reason_codes(result) == {"eligible_units_without_engine_evaluated_outcome"}
    assert result.caller_declared_outcomes == 1
    assert result.engine_evaluated_eligible_units == 0
    assert result.evaluated_coverage_complete is False
    row = _run_row(session_factory, run_id)
    assert row.run_status == "PARTIALLY_COMPLETED"
    assert row.limitation_context is not None
    assert row.limitation_context["status"] == "PARTIALLY_COMPLETED"
    assert row.limitation_context["coverage"]["caller_declared_outcomes"] == 1


def test_any_undetermined_unit_finalizes_partially_completed(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    evaluated_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    undetermined_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
        eligibility=UnitEligibility.UNDETERMINED,
    )
    outcome_id = _record_evaluated_outcome(session_factory, run_id, evaluated_unit)
    _record_packet(session_factory, run_id, outcome_id)

    result = _finalize(session_factory, run_id)

    assert result.run_status == "PARTIALLY_COMPLETED"
    assert _reason_codes(result) == {"undetermined_units_present"}
    context_value = result.limitation_context
    assert context_value is not None
    assert context_value["structural_reasons"][0]["unit_ids"] == [
        str(undetermined_unit.comparison_unit_id)
    ]
    assert result.undetermined_units == 1


def test_zero_units_without_failure_is_rejected_and_run_stays_running(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        _finalize(session_factory, run_id)

    assert excinfo.value.stage == "run_state"
    assert "zero comparison units" in str(excinfo.value)
    row = _run_row(session_factory, run_id)
    assert row.run_status == "RUNNING"
    assert row.finalized_at is None
    assert row.limitation_context is None


def test_zero_units_with_explicit_execution_failure_finalizes_failed(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)

    result = _finalize(
        session_factory,
        run_id,
        execution_failure="unit preparation failed",
    )

    assert result.run_status == "FAILED"
    assert result.total_units == 0
    assert _reason_codes(result) == {"explicit_execution_failure"}
    context_value = result.limitation_context
    assert context_value is not None
    assert context_value["execution_failure"]["message"] == "unit preparation failed"


def test_execution_failure_with_units_finalizes_failed(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )

    result = _finalize(session_factory, run_id, execution_failure="stage crashed")

    assert result.run_status == "FAILED"
    assert result.total_units == 1
    assert _reason_codes(result) == {"explicit_execution_failure"}


def test_missing_packet_blocks_finalization_even_with_failure(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_evaluated_outcome(session_factory, run_id, unit)

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        _finalize(session_factory, run_id)

    assert excinfo.value.stage == "finalization"
    assert "evidence packet" in str(excinfo.value)
    assert str(outcome_id) in str(excinfo.value)
    row = _run_row(session_factory, run_id)
    assert row.run_status == "RUNNING"
    assert row.finalized_at is None

    with pytest.raises(MatchingRunFinalizationError):
        _finalize(session_factory, run_id, execution_failure="should still need packets")
    row = _run_row(session_factory, run_id)
    assert row.run_status == "RUNNING"
    assert row.finalized_at is None


def test_repeated_finalization_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )
    first = _finalize(session_factory, run_id)

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        _finalize(session_factory, run_id, finalized_at=datetime(2026, 8, 2, tzinfo=UTC))

    assert excinfo.value.stage == "run_state"
    assert "not RUNNING" in str(excinfo.value)
    row = _run_row(session_factory, run_id)
    assert row.run_status == first.run_status
    assert row.finalized_at == first.finalized_at
    assert row.limitation_context == first.limitation_context


def test_finalization_preserves_bindings_and_child_records(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    _record_packet(
        session_factory,
        run_id,
        outcome_id,
        references=(_reference(EvidenceTargetKind.CANONICAL_RECORD, context.orders[0]),),
    )
    before_children = _immutable_state(session_factory)
    before_row = _run_row(session_factory, run_id)
    before_bindings = (
        before_row.snapshot_id,
        before_row.ingestion_run_id,
        before_row.canonicalization_run_id,
        before_row.rule_version_id,
        tuple(before_row.declared_boundaries),
        before_row.started_at,
    )

    _finalize(session_factory, run_id)

    after_row = _run_row(session_factory, run_id)
    after_bindings = (
        after_row.snapshot_id,
        after_row.ingestion_run_id,
        after_row.canonicalization_run_id,
        after_row.rule_version_id,
        tuple(after_row.declared_boundaries),
        after_row.started_at,
    )
    assert after_bindings == before_bindings
    assert _immutable_state(session_factory) == before_children


def test_terminal_run_rejects_every_matching_write_path(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    outcome_id = _record_caller_outcome(session_factory, run_id, unit)
    _record_packet(session_factory, run_id, outcome_id)
    _finalize(session_factory, run_id)

    repository = MatchingRepository(session_factory)
    with pytest.raises(MatchingRunStateError):
        repository.create_comparison_unit(
            _create_unit_model(run_id, context.orders[1], context.payments[1]),
            recorded_at=NOW,
        )
    with pytest.raises(BoundaryOutcomeRecordingError):
        _record_caller_outcome(session_factory, run_id, unit)
    with pytest.raises(MatchingRunStateError):
        _record_evaluated_outcome(session_factory, run_id, unit)
    with pytest.raises(EvidencePacketRecordingError):
        _record_packet(session_factory, run_id, outcome_id)


def _create_unit_model(
    run_id: uuid.UUID,
    order_id: uuid.UUID,
    payment_id: uuid.UUID,
) -> ComparisonUnit:
    return ComparisonUnit(
        comparison_unit_id=uuid.uuid4(),
        run_id=run_id,
        boundary=ORDERS_TO_PAYMENTS,
        composition=RelationshipComposition.ONE_TO_ONE,
        eligibility=UnitEligibility.ELIGIBLE,
        members=(
            ComparisonUnitMember(
                canonical_record_id=order_id,
                canonical_record_type=ORDER_TYPE,
                side=MemberSide.FIRST_STAGE,
            ),
            ComparisonUnitMember(
                canonical_record_id=payment_id,
                canonical_record_type=PAYMENT_TYPE,
                side=MemberSide.SECOND_STAGE,
            ),
        ),
    )


def test_concurrent_finalization_allows_exactly_one_success(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )
    barrier = threading.Barrier(2)
    successes: list[object] = []
    failures: list[MatchingRunFinalizationError] = []

    def worker() -> None:
        barrier.wait()
        try:
            successes.append(_finalize(session_factory, run_id))
        except MatchingRunFinalizationError as exc:
            failures.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert len(successes) == 1
    assert len(failures) == 1
    assert failures[0].stage == "run_state"
    row = _run_row(session_factory, run_id)
    assert row.run_status == "COMPLETED"


def test_concurrent_writer_never_writes_after_finalization(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )
    barrier = threading.Barrier(2)
    writer_outcomes: list[str] = []

    def finalizer() -> None:
        barrier.wait()
        _finalize(session_factory, run_id)

    def writer() -> None:
        barrier.wait()
        try:
            MatchingRepository(session_factory).create_comparison_unit(
                _create_unit_model(run_id, context.orders[2], context.payments[2]),
                recorded_at=NOW,
            )
        except MatchingRunStateError:
            writer_outcomes.append("rejected")
        else:
            writer_outcomes.append("accepted")

    threads = [threading.Thread(target=finalizer), threading.Thread(target=writer)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

        row = _run_row(session_factory, run_id)
    assert writer_outcomes in (["accepted"], ["rejected"])
    with session_factory() as session:
        unit_count = session.scalar(
            select(func.count())
            .select_from(ComparisonUnitModel)
            .where(ComparisonUnitModel.matching_run_id == run_id)
        )
    if writer_outcomes == ["accepted"]:
        # The extra eligible unit has no engine-evaluated outcome yet.
        assert unit_count == 2
        assert row.run_status == "PARTIALLY_COMPLETED"
    else:
        assert unit_count == 1
        assert row.run_status == "COMPLETED"


def test_finalizing_one_run_does_not_touch_another(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    first_run_id = _create_run(session_factory, context)
    second_run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        first_run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )
    _create_unit(
        session_factory,
        second_run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
        eligibility=UnitEligibility.INELIGIBLE,
    )

    _finalize(session_factory, first_run_id)

    second = _run_row(session_factory, second_run_id)
    assert second.run_status == "RUNNING"
    assert second.finalized_at is None
    assert second.limitation_context is None

    _finalize(session_factory, second_run_id)
    assert _run_row(session_factory, second_run_id).run_status == "COMPLETED"


def test_finalization_failure_rolls_back_under_parent_lock(
    session_factory: sessionmaker[Session],
    context: Context,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run_id = _create_run(session_factory, context)
    _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )

    def failing_derivation(*args: object, **kwargs: object) -> object:
        raise RuntimeError("simulated status derivation failure")

    monkeypatch.setattr(matching_repository_module, "_derive_final_status", failing_derivation)

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        _finalize(session_factory, run_id)

    assert excinfo.value.stage == "finalization"
    assert "simulated status derivation failure" in str(excinfo.value)
    row = _run_row(session_factory, run_id)
    assert row.run_status == "RUNNING"
    assert row.finalized_at is None
    assert row.limitation_context is None


def _query_run_result(
    session_factory: sessionmaker[Session],
    run_id: uuid.UUID,
) -> MatchingRunResult:
    return GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=run_id)
    )


def test_query_counts_engine_evaluated_confirmed_matches_only(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    first = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    second = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )
    _record_evaluated_outcome(
        session_factory,
        run_id,
        first,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
    )
    _record_evaluated_outcome(
        session_factory,
        run_id,
        second,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
    )

    result = _query_run_result(session_factory, run_id)

    assert result.run_status == "RUNNING"
    assert len(result.outcomes) == 2
    assert all(
        outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH
        and outcome.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
        for outcome in result.outcomes
    )
    assert result.engine_evaluated_outcome_count == 2
    assert result.caller_declared_outcome_count == 0
    assert result.confirmed_match_count == 2
    assert result.disposition_counts_by_boundary_provenance() == {
        ORDERS_TO_PAYMENTS.value: {"engine_evaluated": {"Confirmed Match": 2}}
    }
    assert result.financial_conditions == ()
    assert result.technical_conditions == ()
    assert result.exceptions == ()


def test_query_excludes_persisted_caller_declared_confirmed_matches(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    declared_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    declared_outcome_id = _record_caller_outcome(
        session_factory,
        run_id,
        declared_unit,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        composition=DeclaredBoundaryOutcomeComposition(
            kind="match_group",
            member_record_ids=declared_unit.member_record_ids,
        ),
    )

    result = _query_run_result(session_factory, run_id)
    stored = next(
        outcome for outcome in result.outcomes if outcome.boundary_outcome_id == declared_outcome_id
    )

    assert stored.disposition is BoundaryDisposition.CONFIRMED_MATCH
    assert stored.disposition_provenance is ProvenanceSource.CALLER_DECLARED
    assert result.engine_evaluated_outcome_count == 0
    assert result.caller_declared_outcome_count == 1
    assert result.confirmed_match_count == 0
    assert result.disposition_counts_by_boundary_provenance() == {
        ORDERS_TO_PAYMENTS.value: {"caller_declared": {"Confirmed Match": 1}}
    }
    assert len(result.outcomes) == 1
    assert result.run_status == "RUNNING"


def test_query_mixed_provenance_keeps_caller_declared_confirmed_match_visible(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    evaluated_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    declared_unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )
    evaluated_outcome_id = _record_evaluated_outcome(
        session_factory,
        run_id,
        evaluated_unit,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
    )
    declared_outcome_id = _record_caller_outcome(
        session_factory,
        run_id,
        declared_unit,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        composition=DeclaredBoundaryOutcomeComposition(
            kind="match_group",
            member_record_ids=declared_unit.member_record_ids,
        ),
    )
    _record_packet(session_factory, run_id, evaluated_outcome_id)
    _record_packet(session_factory, run_id, declared_outcome_id)

    before = _query_run_result(session_factory, run_id)
    stored_before = {
        (outcome.boundary_outcome_id, outcome.disposition, outcome.disposition_provenance)
        for outcome in before.outcomes
    }

    assert before.engine_evaluated_outcome_count == 1
    assert before.caller_declared_outcome_count == 1
    assert before.confirmed_match_count == 1
    assert before.disposition_counts_by_boundary_provenance() == {
        ORDERS_TO_PAYMENTS.value: {
            "caller_declared": {"Confirmed Match": 1},
            "engine_evaluated": {"Confirmed Match": 1},
        }
    }
    assert len(before.outcomes) == 2

    finalization = FinalizeMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(FinalizeMatchingRunRequest(matching_run_id=run_id))
    after = _query_run_result(session_factory, run_id)

    assert finalization.run_status == "PARTIALLY_COMPLETED"
    assert finalization.engine_evaluated_eligible_units == 1
    assert finalization.caller_declared_outcomes == 1
    assert finalization.evaluated_coverage_complete is False
    assert after.run_status == "PARTIALLY_COMPLETED"
    assert after.finalized_at == finalization.finalized_at
    assert after.limitation_context == finalization.limitation_context
    assert after.confirmed_match_count == 1
    assert after.engine_evaluated_outcome_count == 1
    assert after.caller_declared_outcome_count == 1
    assert {
        (outcome.boundary_outcome_id, outcome.disposition, outcome.disposition_provenance)
        for outcome in after.outcomes
    } == stored_before
    assert after.limitation_context is not None
    assert after.limitation_context["coverage"]["caller_declared_outcomes"] == 1
    assert after.limitation_context["coverage"]["engine_evaluated_eligible_units"] == 1
