"""PostgreSQL integration tests for the comparison unit intake workflow.

These tests cover caller-declared unit persistence against the isolated test
database: unit and member rows, matching run association, canonical lineage,
declared-boundary enforcement, append-only duplicates, run isolation, and
transaction rollback. They never point at the developer database.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text, update
from sqlalchemy.orm import Session, sessionmaker

import mizan.infrastructure.database.repositories.matching as matching_repository_module
from mizan.application.use_cases import (
    ComparisonUnitRecordingError,
    DeclaredComparisonUnit,
    DeclaredComparisonUnitMember,
    RecordComparisonUnitsRequest,
    RecordComparisonUnitsUseCase,
)
from mizan.domain.matching.contracts import (
    MemberSide,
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
    ComparisonUnit as ComparisonUnitModel,
)
from mizan.infrastructure.database.models.matching import (
    ComparisonUnitMember as ComparisonUnitMemberModel,
)
from mizan.infrastructure.database.models.matching import MatchingRun
from mizan.infrastructure.database.repositories.matching import MatchingRepository
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"

NOW = datetime(2026, 6, 1, tzinfo=UTC)

ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"
SETTLEMENT_TYPE = "CanonicalSettlementBatch"
BANK_TYPE = "CanonicalBankTransaction"

ORDERS_TO_PAYMENTS = ReconciliationBoundary.ORDERS_TO_PAYMENTS
PAYMENTS_TO_SETTLEMENTS = ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS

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
    mapping_version_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    other_canonicalization_run_id: uuid.UUID
    orders: tuple[uuid.UUID, ...]
    payments: tuple[uuid.UUID, ...]
    settlements: tuple[uuid.UUID, ...]
    banks: tuple[uuid.UUID, ...]
    foreign_orders: tuple[uuid.UUID, ...]


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        connection.execute(
            text(f"TRUNCATE TABLE {', '.join(TRUNCATE_TABLES)} RESTART IDENTITY CASCADE")
        )
    return build_session_factory(migrated_engine)


def _seed(session_factory: sessionmaker[Session]) -> Context:
    snapshot_id = uuid.uuid4()
    file_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()
    other_canonicalization_run_id = uuid.uuid4()

    record_ids = tuple(uuid.uuid4() for _ in range(20))
    validation_result_ids = tuple(uuid.uuid4() for _ in range(20))

    with session_factory() as session:
        session.add_all(
            [
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=NOW,
                    supplied_reference="comparison-unit-intake",
                    period_context=None,
                ),
                RuleConfigurationVersion(
                    rule_version_id=rule_version_id,
                    version_label="matching-rules-intake-1",
                    configuration_format_version="1",
                    definition_payload={"scope": "matching"},
                    provisional_label="matching rules provisional under OQ-004",
                    declared_at=NOW,
                ),
                MappingConfigurationVersion(
                    mapping_version_id=mapping_version_id,
                    version_label="canonical-mapping-intake-1",
                    configuration_format_version="1",
                    definition_payload={
                        "scope": "canonicalization_mapping",
                        "canonical_contract_version": "1",
                        "source_schemas": [],
                    },
                    definition_sha256=hashlib.sha256(b"comparison-unit-intake").hexdigest(),
                    declared_at=NOW,
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                SourceFile(
                    file_id=file_id,
                    snapshot_id=snapshot_id,
                    file_ordinal=1,
                    supplied_file_name="orders.csv",
                    source_category="Orders",
                    file_content=None,
                    size_bytes=None,
                    sha256=None,
                    extracted_header=None,
                ),
                ProcessingRun(
                    run_id=ingestion_run_id,
                    snapshot_id=snapshot_id,
                    rule_version_id=rule_version_id,
                    started_at=NOW,
                    run_status="finalized",
                    finalized_at=NOW,
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                CanonicalizationRun(
                    canonicalization_run_id=canonicalization_run_id,
                    ingestion_run_id=ingestion_run_id,
                    mapping_version_id=mapping_version_id,
                    started_at=NOW,
                    run_status="COMPLETED",
                    finalized_at=NOW,
                ),
                CanonicalizationRun(
                    canonicalization_run_id=other_canonicalization_run_id,
                    ingestion_run_id=ingestion_run_id,
                    mapping_version_id=mapping_version_id,
                    started_at=NOW,
                    run_status="COMPLETED",
                    finalized_at=NOW,
                ),
            ]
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

        canonical_types = (
            ORDER_TYPE,
            ORDER_TYPE,
            ORDER_TYPE,
            ORDER_TYPE,
            PAYMENT_TYPE,
            PAYMENT_TYPE,
            PAYMENT_TYPE,
            PAYMENT_TYPE,
            SETTLEMENT_TYPE,
            SETTLEMENT_TYPE,
            BANK_TYPE,
            BANK_TYPE,
            ORDER_TYPE,
            ORDER_TYPE,
            ORDER_TYPE,
            ORDER_TYPE,
            PAYMENT_TYPE,
            PAYMENT_TYPE,
            PAYMENT_TYPE,
            PAYMENT_TYPE,
        )
        canonical_records = [
            CanonicalRecord(
                canonical_record_id=uuid.uuid4(),
                canonicalization_run_id=(
                    canonicalization_run_id if index < 12 else other_canonicalization_run_id
                ),
                source_record_id=record_id,
                ingestion_validation_result_id=result_id,
                canonical_record_type=record_type,
            )
            for index, (record_id, result_id, record_type) in enumerate(
                zip(record_ids, validation_result_ids, canonical_types, strict=True)
            )
        ]
        session.add_all(canonical_records)
        session.commit()

    def _ids(record_type: str, canonicalization_run_id: uuid.UUID) -> tuple[uuid.UUID, ...]:
        return tuple(
            record.canonical_record_id
            for record in canonical_records
            if record.canonical_record_type == record_type
            and record.canonicalization_run_id == canonicalization_run_id
        )

    return Context(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        ingestion_run_id=ingestion_run_id,
        mapping_version_id=mapping_version_id,
        canonicalization_run_id=canonicalization_run_id,
        other_canonicalization_run_id=other_canonicalization_run_id,
        orders=_ids(ORDER_TYPE, canonicalization_run_id),
        payments=_ids(PAYMENT_TYPE, canonicalization_run_id),
        settlements=_ids(SETTLEMENT_TYPE, canonicalization_run_id),
        banks=_ids(BANK_TYPE, canonicalization_run_id),
        foreign_orders=_ids(ORDER_TYPE, other_canonicalization_run_id),
    )


@pytest.fixture
def context(session_factory: sessionmaker[Session]) -> Context:
    return _seed(session_factory)


def _new_matching_run(
    session_factory: sessionmaker[Session],
    context: Context,
    *,
    boundaries: tuple[ReconciliationBoundary, ...] = (
        ORDERS_TO_PAYMENTS,
        PAYMENTS_TO_SETTLEMENTS,
    ),
):
    return MatchingRepository(session_factory).create_run(
        snapshot_id=context.snapshot_id,
        ingestion_run_id=context.ingestion_run_id,
        canonicalization_run_id=context.canonicalization_run_id,
        rule_version_id=context.rule_version_id,
        boundaries=boundaries,
        started_at=NOW,
    )


def _member(
    canonical_record_id: uuid.UUID,
    canonical_record_type: str,
    side: MemberSide,
) -> DeclaredComparisonUnitMember:
    return DeclaredComparisonUnitMember(
        canonical_record_id=canonical_record_id,
        canonical_record_type=canonical_record_type,
        side=side,
    )


def _order_payment_unit(
    context: Context,
    *,
    composition: RelationshipComposition = RelationshipComposition.ONE_TO_ONE,
    orders: int = 1,
    payments: int = 1,
    boundary: ReconciliationBoundary = ORDERS_TO_PAYMENTS,
    eligibility: UnitEligibility = UnitEligibility.ELIGIBLE,
    eligibility_basis: str | None = "declared by the caller",
) -> DeclaredComparisonUnit:
    members = [
        _member(context.orders[index], ORDER_TYPE, MemberSide.FIRST_STAGE)
        for index in range(orders)
    ]
    members.extend(
        _member(context.payments[index], PAYMENT_TYPE, MemberSide.SECOND_STAGE)
        for index in range(payments)
    )
    return DeclaredComparisonUnit(
        boundary=boundary,
        composition=composition,
        eligibility=eligibility,
        members=tuple(members),
        eligibility_basis=eligibility_basis,
    )


def _execute(
    session_factory: sessionmaker[Session],
    matching_run_id: uuid.UUID,
    units: tuple[DeclaredComparisonUnit, ...],
):
    return RecordComparisonUnitsUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(RecordComparisonUnitsRequest(matching_run_id=matching_run_id, units=units))


def _count(session_factory: sessionmaker[Session], model: type[object]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(model)) or 0


def _units_for(session_factory: sessionmaker[Session], matching_run_id: uuid.UUID):
    with session_factory() as session:
        return tuple(
            session.scalars(
                select(ComparisonUnitModel).where(
                    ComparisonUnitModel.matching_run_id == matching_run_id
                )
            ).all()
        )


def test_intake_persists_units_and_members_with_their_run(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    units = (
        _order_payment_unit(context),
        _order_payment_unit(
            context,
            composition=RelationshipComposition.ONE_TO_MANY,
            payments=2,
        ),
        _order_payment_unit(
            context,
            composition=RelationshipComposition.MANY_TO_ONE,
            orders=2,
            eligibility=UnitEligibility.UNDETERMINED,
            eligibility_basis=None,
        ),
    )

    result = _execute(session_factory, run.matching_run_id, units)

    assert result.matching_run_id == run.matching_run_id
    assert result.canonicalization_run_id == context.canonicalization_run_id
    assert result.recorded_at == NOW
    assert result.unit_count == 3
    assert result.member_count == 8

    stored = _units_for(session_factory, run.matching_run_id)
    assert len(stored) == 3
    by_id = {unit.comparison_unit_id: unit for unit in stored}
    assert set(by_id) == {unit.comparison_unit_id for unit in result.units}

    one_to_one = by_id[result.units[0].comparison_unit_id]
    assert one_to_one.boundary == "orders_to_payments"
    assert one_to_one.composition == "1:1"
    assert one_to_one.eligibility_state == "Eligible"
    assert one_to_one.eligibility_basis == "declared by the caller"
    assert one_to_one.recorded_at == NOW

    undetermined = by_id[result.units[2].comparison_unit_id]
    assert undetermined.composition == "N:1"
    assert undetermined.eligibility_state == "Undetermined"
    assert undetermined.eligibility_basis is None

    with session_factory() as session:
        members = session.scalars(
            select(ComparisonUnitMemberModel).where(
                ComparisonUnitMemberModel.matching_run_id == run.matching_run_id
            )
        ).all()
        assert len(members) == 8
        for member in members:
            assert member.canonicalization_run_id == context.canonicalization_run_id
        assert {member.canonical_record_id for member in members} == {
            member.canonical_record_id for unit in units for member in unit.members
        }


def test_one_run_can_hold_units_for_different_declared_boundaries(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    units = (
        _order_payment_unit(context),
        DeclaredComparisonUnit(
            boundary=PAYMENTS_TO_SETTLEMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            eligibility=UnitEligibility.ELIGIBLE,
            members=(
                _member(context.payments[3], PAYMENT_TYPE, MemberSide.FIRST_STAGE),
                _member(context.settlements[0], SETTLEMENT_TYPE, MemberSide.SECOND_STAGE),
            ),
        ),
    )

    result = _execute(session_factory, run.matching_run_id, units)

    assert result.unit_count == 2
    stored = _units_for(session_factory, run.matching_run_id)
    assert {unit.boundary for unit in stored} == {
        "orders_to_payments",
        "payments_to_gateway_settlements",
    }


def test_unknown_canonical_record_writes_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    units = (
        _order_payment_unit(context),
        DeclaredComparisonUnit(
            boundary=ORDERS_TO_PAYMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            eligibility=UnitEligibility.ELIGIBLE,
            members=(
                _member(context.orders[2], ORDER_TYPE, MemberSide.FIRST_STAGE),
                _member(uuid.uuid4(), PAYMENT_TYPE, MemberSide.SECOND_STAGE),
            ),
        ),
    )

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, run.matching_run_id, units)

    assert excinfo.value.stage == "persistence"
    assert "canonical record not found" in str(excinfo.value)
    assert _count(session_factory, ComparisonUnitModel) == 0
    assert _count(session_factory, ComparisonUnitMemberModel) == 0


def test_record_from_another_canonicalization_run_writes_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    units = (
        DeclaredComparisonUnit(
            boundary=ORDERS_TO_PAYMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            eligibility=UnitEligibility.ELIGIBLE,
            members=(
                _member(context.foreign_orders[0], ORDER_TYPE, MemberSide.FIRST_STAGE),
                _member(context.payments[0], PAYMENT_TYPE, MemberSide.SECOND_STAGE),
            ),
        ),
    )

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, run.matching_run_id, units)

    assert excinfo.value.stage == "persistence"
    assert "does not belong to the matching run's canonicalization context" in str(excinfo.value)
    assert _count(session_factory, ComparisonUnitModel) == 0


def test_member_side_that_does_not_match_its_record_type_writes_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    units = (
        DeclaredComparisonUnit(
            boundary=ORDERS_TO_PAYMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            eligibility=UnitEligibility.ELIGIBLE,
            members=(
                _member(context.payments[1], ORDER_TYPE, MemberSide.FIRST_STAGE),
                _member(context.payments[2], PAYMENT_TYPE, MemberSide.SECOND_STAGE),
            ),
        ),
    )

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, run.matching_run_id, units)

    assert excinfo.value.stage == "persistence"
    assert "has type 'CanonicalPaymentEvent', not 'CanonicalOrder'" in str(excinfo.value)
    assert _count(session_factory, ComparisonUnitModel) == 0


def test_composition_that_disagrees_with_the_member_counts_writes_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    units = (_order_payment_unit(context, composition=RelationshipComposition.ONE_TO_MANY),)

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, run.matching_run_id, units)

    assert excinfo.value.stage == "unit_validation"
    assert _count(session_factory, ComparisonUnitModel) == 0


def test_boundary_that_the_run_does_not_declare_writes_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context, boundaries=(ORDERS_TO_PAYMENTS,))
    units = (
        DeclaredComparisonUnit(
            boundary=PAYMENTS_TO_SETTLEMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            eligibility=UnitEligibility.ELIGIBLE,
            members=(
                _member(context.payments[0], PAYMENT_TYPE, MemberSide.FIRST_STAGE),
                _member(context.settlements[0], SETTLEMENT_TYPE, MemberSide.SECOND_STAGE),
            ),
        ),
    )

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, run.matching_run_id, units)

    assert excinfo.value.stage == "persistence"
    assert "is not declared for this matching run" in str(excinfo.value)
    assert _count(session_factory, ComparisonUnitModel) == 0


def test_a_run_that_is_no_longer_running_accepts_no_units(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    with session_factory() as session:
        session.execute(
            update(MatchingRun)
            .where(MatchingRun.matching_run_id == run.matching_run_id)
            .values(run_status="COMPLETED", finalized_at=NOW)
        )
        session.commit()

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, run.matching_run_id, (_order_payment_unit(context),))

    assert excinfo.value.stage == "run_resolution"
    assert "COMPLETED" in str(excinfo.value)
    assert _count(session_factory, ComparisonUnitModel) == 0


def test_failure_during_a_later_unit_rolls_back_the_whole_batch(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    original = matching_repository_module._insert_unit
    calls: list[int] = []

    def _fail_on_second(session: Session, **kwargs: object) -> None:
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("simulated failure while writing the second unit")
        original(session, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(matching_repository_module, "_insert_unit", _fail_on_second)

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(
            session_factory,
            run.matching_run_id,
            (_order_payment_unit(context), _order_payment_unit(context, orders=1)),
        )

    assert excinfo.value.stage == "persistence"
    assert len(calls) == 2
    assert _count(session_factory, ComparisonUnitModel) == 0
    assert _count(session_factory, ComparisonUnitMemberModel) == 0


def test_two_matching_runs_stay_isolated(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    first_run = _new_matching_run(session_factory, context)
    second_run = _new_matching_run(session_factory, context)

    first = _execute(session_factory, first_run.matching_run_id, (_order_payment_unit(context),))
    second = _execute(
        session_factory,
        second_run.matching_run_id,
        (
            _order_payment_unit(
                context, composition=RelationshipComposition.ONE_TO_MANY, payments=2
            ),
        ),
    )

    assert first.matching_run_id != second.matching_run_id
    assert _count(session_factory, ComparisonUnitModel) == 2
    assert _count(session_factory, ComparisonUnitMemberModel) == 5

    first_units = _units_for(session_factory, first_run.matching_run_id)
    second_units = _units_for(session_factory, second_run.matching_run_id)
    assert len(first_units) == 1
    assert len(second_units) == 1
    assert first_units[0].comparison_unit_id == first.units[0].comparison_unit_id
    assert second_units[0].comparison_unit_id == second.units[0].comparison_unit_id
    assert first_units[0].composition == "1:1"
    assert second_units[0].composition == "1:N"

    with session_factory() as session:
        first_members = session.scalars(
            select(ComparisonUnitMemberModel).where(
                ComparisonUnitMemberModel.comparison_unit_id == first_units[0].comparison_unit_id
            )
        ).all()
        assert len(first_members) == 2


def test_repeating_a_declaration_creates_a_separate_unit(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    declaration = _order_payment_unit(context)

    first = _execute(session_factory, run.matching_run_id, (declaration,))
    second = _execute(session_factory, run.matching_run_id, (declaration,))

    assert first.units[0].comparison_unit_id != second.units[0].comparison_unit_id
    assert _count(session_factory, ComparisonUnitModel) == 2
    assert _count(session_factory, ComparisonUnitMemberModel) == 4
    assert len(_units_for(session_factory, run.matching_run_id)) == 2


def test_previously_recorded_units_stay_unchanged(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run = _new_matching_run(session_factory, context)
    first = _execute(session_factory, run.matching_run_id, (_order_payment_unit(context),))

    second = _execute(
        session_factory,
        run.matching_run_id,
        (_order_payment_unit(context, composition=RelationshipComposition.MANY_TO_ONE, orders=2),),
    )

    stored = {
        unit.comparison_unit_id: unit for unit in _units_for(session_factory, run.matching_run_id)
    }
    assert set(stored) == {
        first.units[0].comparison_unit_id,
        second.units[0].comparison_unit_id,
    }
    retained = stored[first.units[0].comparison_unit_id]
    assert retained.composition == "1:1"
    assert retained.eligibility_basis == "declared by the caller"
    assert retained.recorded_at == NOW
    with session_factory() as session:
        members = session.scalars(
            select(ComparisonUnitMemberModel).where(
                ComparisonUnitMemberModel.comparison_unit_id == retained.comparison_unit_id
            )
        ).all()
        assert len(members) == 2


def test_unknown_matching_run_is_reported_without_writing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        _execute(session_factory, uuid.uuid4(), (_order_payment_unit(context),))

    assert excinfo.value.stage == "run_resolution"
    assert _count(session_factory, ComparisonUnitModel) == 0
