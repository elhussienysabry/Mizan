"""PostgreSQL integration tests for caller-declared boundary outcome intake.

These tests cover the application use case and repository against the isolated
test database: explicit caller-declared provenance, disposition-aligned declared
composition, duplicate and conversion prevention, cross-run isolation, and
single-transaction rollback. They never point at the developer database.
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

from mizan.application.use_cases import (
    BoundaryOutcomeRecordingError,
    DeclaredBoundaryOutcome,
    DeclaredBoundaryOutcomeComposition,
    RecordDeclaredBoundaryOutcomesRequest,
    RecordDeclaredBoundaryOutcomesUseCase,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryEvaluation,
    BoundaryOutcome,
    ComparisonUnit,
    ComparisonUnitMember,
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
)
from mizan.infrastructure.database.models.matching import (
    MatchGroup as MatchGroupModel,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRepository,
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
    orders: tuple[uuid.UUID, ...]
    payments: tuple[uuid.UUID, ...]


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


@pytest.fixture
def context(session_factory: sessionmaker[Session]) -> Context:
    snapshot_id = uuid.uuid4()
    file_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()
    record_ids = tuple(uuid.uuid4() for _ in range(10))
    validation_result_ids = tuple(uuid.uuid4() for _ in range(10))
    record_types = (ORDER_TYPE,) * 5 + (PAYMENT_TYPE,) * 5

    with session_factory() as session:
        session.add_all(
            [
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=NOW,
                    supplied_reference="declared-boundary-outcomes",
                    period_context=None,
                ),
                RuleConfigurationVersion(
                    rule_version_id=rule_version_id,
                    version_label="matching-rules-outcomes-1",
                    configuration_format_version="1",
                    definition_payload={"scope": "matching"},
                    provisional_label="matching rules provisional under OQ-004",
                    declared_at=NOW,
                ),
                MappingConfigurationVersion(
                    mapping_version_id=mapping_version_id,
                    version_label="canonical-mapping-outcomes-1",
                    configuration_format_version="1",
                    definition_payload={
                        "scope": "canonicalization_mapping",
                        "canonical_contract_version": "1",
                        "source_schemas": [],
                    },
                    definition_sha256=hashlib.sha256(b"declared-boundary-outcomes").hexdigest(),
                    declared_at=NOW,
                ),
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
                canonical_record_id=uuid.uuid4(),
                canonicalization_run_id=canonicalization_run_id,
                source_record_id=record_id,
                ingestion_validation_result_id=result_id,
                canonical_record_type=record_type,
            )
            for record_id, result_id, record_type in zip(
                record_ids, validation_result_ids, record_types, strict=True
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
        orders=orders,
        payments=payments,
    )


def _create_run(
    session_factory: sessionmaker[Session],
    context: Context,
) -> uuid.UUID:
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


def _declared(
    comparison_unit_id: uuid.UUID,
    disposition: BoundaryDisposition = BoundaryDisposition.UNMATCHED_EXCEPTION,
    *,
    reason_code: str | None = "declared by the caller",
    unresolved_marker: str | None = None,
    composition: DeclaredBoundaryOutcomeComposition | None = None,
) -> DeclaredBoundaryOutcome:
    return DeclaredBoundaryOutcome(
        comparison_unit_id=comparison_unit_id,
        disposition=disposition,
        reason_code=reason_code,
        unresolved_marker=unresolved_marker,
        composition=composition,
    )


def _execute(
    session_factory: sessionmaker[Session],
    matching_run_id: uuid.UUID,
    outcomes: tuple[DeclaredBoundaryOutcome, ...],
):
    return RecordDeclaredBoundaryOutcomesUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        RecordDeclaredBoundaryOutcomesRequest(
            matching_run_id=matching_run_id,
            outcomes=outcomes,
        )
    )


def _count(session_factory: sessionmaker[Session], model: type[object]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(model)) or 0


def test_intake_persists_all_declared_dispositions_with_composition_and_provenance(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    confirmed = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    ambiguous = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:3],
        composition=RelationshipComposition.ONE_TO_MANY,
    )
    unmatched = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[2:3],
        payment_ids=context.payments[3:4],
    )
    confirmed_members = (context.orders[0], context.payments[0])
    ambiguous_members = (context.orders[1], context.payments[1], context.payments[2])

    result = _execute(
        session_factory,
        run_id,
        (
            _declared(
                confirmed.comparison_unit_id,
                BoundaryDisposition.CONFIRMED_MATCH,
                composition=DeclaredBoundaryOutcomeComposition(
                    kind="match_group",
                    member_record_ids=confirmed_members,
                ),
            ),
            _declared(
                ambiguous.comparison_unit_id,
                BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                composition=DeclaredBoundaryOutcomeComposition(
                    kind="candidate_set",
                    member_record_ids=ambiguous_members,
                ),
            ),
            _declared(
                unmatched.comparison_unit_id,
                BoundaryDisposition.UNMATCHED_EXCEPTION,
                reason_code=None,
                unresolved_marker="caller supplied no reason category",
            ),
        ),
    )

    assert result.matching_run_id == run_id
    assert result.canonicalization_run_id == context.canonicalization_run_id
    assert result.recorded_at == NOW
    assert result.outcome_count == 3
    assert {outcome.disposition_provenance for outcome in result.outcomes} == {
        ProvenanceSource.CALLER_DECLARED
    }
    assert {outcome.recorded_at for outcome in result.outcomes} == {NOW}
    assert result.outcomes[0].composition is not None
    assert result.outcomes[0].composition.kind == "match_group"
    assert result.outcomes[0].composition.member_record_ids == confirmed_members
    assert result.outcomes[1].composition is not None
    assert result.outcomes[1].composition.kind == "candidate_set"
    assert result.outcomes[1].composition.member_record_ids == ambiguous_members
    assert result.outcomes[2].composition is None

    with session_factory() as session:
        outcomes = {
            row.boundary_outcome_id: row
            for row in session.scalars(
                select(BoundaryOutcomeModel).where(BoundaryOutcomeModel.matching_run_id == run_id)
            ).all()
        }
        groups = session.scalars(select(MatchGroupModel)).all()
        candidate_sets = session.scalars(select(CandidateSetModel)).all()
        group_members = session.scalars(select(MatchGroupMember)).all()
        candidate_members = session.scalars(select(CandidateSetMember)).all()

    assert set(outcomes) == {outcome.boundary_outcome_id for outcome in result.outcomes}
    for outcome in result.outcomes:
        row = outcomes[outcome.boundary_outcome_id]
        assert row.matching_run_id == run_id
        assert row.comparison_unit_id == outcome.comparison_unit_id
        assert row.boundary == "orders_to_payments"
        assert row.disposition == outcome.disposition.value
        assert row.disposition_provenance == "caller_declared"
        assert row.reason_code == outcome.reason_code
        assert row.unresolved_marker == outcome.unresolved_marker
        assert row.recorded_at == NOW
    assert [group.boundary_outcome_id for group in groups] == [
        result.outcomes[0].boundary_outcome_id
    ]
    assert [candidate_set.boundary_outcome_id for candidate_set in candidate_sets] == [
        result.outcomes[1].boundary_outcome_id
    ]
    assert {member.canonical_record_id for member in group_members} == set(confirmed_members)
    assert {member.canonical_record_id for member in candidate_members} == set(ambiguous_members)


def test_declared_and_evaluated_provenance_coexist_in_one_run(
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

    _execute(
        session_factory,
        run_id,
        (_declared(declared_unit.comparison_unit_id),),
    )
    evaluation_outcome = BoundaryOutcome(
        boundary_outcome_id=uuid.uuid4(),
        run_id=run_id,
        boundary=ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        disposition_provenance=ProvenanceSource.ENGINE_EVALUATED,
        reason_code=None,
        unresolved_marker="evaluation policy remains provisional",
    )
    evaluation = BoundaryEvaluation(
        unit=evaluated_unit,
        outcome=evaluation_outcome,
        match_group=MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=run_id,
            boundary_outcome_id=evaluation_outcome.boundary_outcome_id,
            member_record_ids=evaluated_unit.member_record_ids,
        ),
    )
    MatchingRepository(session_factory).record_boundary_evaluation(
        evaluation,
        recorded_at=NOW,
    )

    with session_factory() as session:
        outcomes = session.scalars(
            select(BoundaryOutcomeModel).where(BoundaryOutcomeModel.matching_run_id == run_id)
        ).all()
    assert {
        (outcome.comparison_unit_id, outcome.disposition_provenance) for outcome in outcomes
    } == {
        (declared_unit.comparison_unit_id, "caller_declared"),
        (evaluated_unit.comparison_unit_id, "engine_evaluated"),
    }


@pytest.mark.parametrize(
    ("disposition", "composition_kind"),
    [
        (BoundaryDisposition.CONFIRMED_MATCH, None),
        (BoundaryDisposition.AMBIGUOUS_CANDIDATE, None),
        (BoundaryDisposition.CONFIRMED_MATCH, "candidate_set"),
        (BoundaryDisposition.AMBIGUOUS_CANDIDATE, "match_group"),
    ],
)
def test_invalid_declared_composition_is_rejected_without_writing(
    session_factory: sessionmaker[Session],
    context: Context,
    disposition: BoundaryDisposition,
    composition_kind: str | None,
) -> None:
    run_id = _create_run(session_factory, context)
    unit = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    composition = (
        None
        if composition_kind is None
        else DeclaredBoundaryOutcomeComposition(
            kind=composition_kind,
            member_record_ids=tuple(unit.member_record_ids),
        )
    )

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        _execute(
            session_factory,
            run_id,
            (
                _declared(
                    unit.comparison_unit_id,
                    disposition,
                    composition=composition,
                ),
            ),
        )

    assert excinfo.value.stage == "outcome_validation"
    assert _count(session_factory, BoundaryOutcomeModel) == 0
    assert _count(session_factory, MatchGroupModel) == 0
    assert _count(session_factory, CandidateSetModel) == 0


def test_foreign_unit_composition_member_rolls_back_the_whole_batch(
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

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        _execute(
            session_factory,
            run_id,
            (
                _declared(first.comparison_unit_id),
                _declared(
                    second.comparison_unit_id,
                    BoundaryDisposition.CONFIRMED_MATCH,
                    composition=DeclaredBoundaryOutcomeComposition(
                        kind="match_group",
                        member_record_ids=(context.orders[0], context.payments[1]),
                    ),
                ),
            ),
        )

    assert excinfo.value.stage == "persistence"
    assert "belong to the evaluated unit" in str(excinfo.value)
    assert _count(session_factory, BoundaryOutcomeModel) == 0
    assert _count(session_factory, MatchGroupModel) == 0
    assert _count(session_factory, CandidateSetModel) == 0


def test_duplicate_outcome_is_rejected_without_overwriting_or_converting(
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
    first = _execute(
        session_factory,
        run_id,
        (_declared(unit.comparison_unit_id, reason_code="first declaration"),),
    )
    original_outcome_id = first.outcomes[0].boundary_outcome_id

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        _execute(
            session_factory,
            run_id,
            (
                _declared(
                    unit.comparison_unit_id,
                    BoundaryDisposition.CONFIRMED_MATCH,
                    composition=DeclaredBoundaryOutcomeComposition(
                        kind="match_group",
                        member_record_ids=tuple(unit.member_record_ids),
                    ),
                ),
            ),
        )
    assert excinfo.value.stage == "persistence"
    assert "already holds a boundary outcome" in str(excinfo.value)

    evaluated_outcome = BoundaryOutcome(
        boundary_outcome_id=uuid.uuid4(),
        run_id=run_id,
        boundary=ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        disposition_provenance=ProvenanceSource.ENGINE_EVALUATED,
        reason_code="evaluation attempted on the same unit",
    )
    with pytest.raises(MatchingIntegrityError, match="already holds a boundary outcome"):
        MatchingRepository(session_factory).record_boundary_evaluation(
            BoundaryEvaluation(
                unit=unit,
                outcome=evaluated_outcome,
                match_group=MatchGroup(
                    match_group_id=uuid.uuid4(),
                    run_id=run_id,
                    boundary_outcome_id=evaluated_outcome.boundary_outcome_id,
                    member_record_ids=unit.member_record_ids,
                ),
            ),
            recorded_at=NOW,
        )

    with session_factory() as session:
        outcomes = session.scalars(select(BoundaryOutcomeModel)).all()
        groups = session.scalars(select(MatchGroupModel)).all()
        candidate_sets = session.scalars(select(CandidateSetModel)).all()
    assert len(outcomes) == 1
    assert outcomes[0].boundary_outcome_id == original_outcome_id
    assert outcomes[0].disposition == "Unmatched / Exception"
    assert outcomes[0].disposition_provenance == "caller_declared"
    assert groups == []
    assert candidate_sets == []


def test_invalid_or_duplicate_units_and_finalized_runs_write_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    run_id = _create_run(session_factory, context)
    eligible = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[:1],
        payment_ids=context.payments[:1],
    )
    ineligible = _create_unit(
        session_factory,
        run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
        eligibility=UnitEligibility.INELIGIBLE,
    )

    with pytest.raises(BoundaryOutcomeRecordingError) as unknown:
        _execute(
            session_factory,
            run_id,
            (_declared(uuid.uuid4()),),
        )
    assert unknown.value.stage == "persistence"
    assert "comparison unit not found" in str(unknown.value)

    with pytest.raises(BoundaryOutcomeRecordingError) as ineligible_error:
        _execute(
            session_factory,
            run_id,
            (_declared(ineligible.comparison_unit_id),),
        )
    assert ineligible_error.value.stage == "persistence"
    assert "eligible comparison unit" in str(ineligible_error.value)

    with pytest.raises(BoundaryOutcomeRecordingError) as duplicate_units:
        _execute(
            session_factory,
            run_id,
            (
                _declared(eligible.comparison_unit_id),
                _declared(eligible.comparison_unit_id),
            ),
        )
    assert duplicate_units.value.stage == "persistence"
    assert "must not repeat a comparison unit" in str(duplicate_units.value)

    with session_factory() as session:
        session.execute(
            update(MatchingRun)
            .where(MatchingRun.matching_run_id == run_id)
            .values(run_status="COMPLETED", finalized_at=NOW)
        )
        session.commit()
    with pytest.raises(BoundaryOutcomeRecordingError) as finalized:
        _execute(
            session_factory,
            run_id,
            (_declared(eligible.comparison_unit_id),),
        )
    assert finalized.value.stage == "run_resolution"
    assert "COMPLETED" in str(finalized.value)
    assert _count(session_factory, BoundaryOutcomeModel) == 0


def test_outcomes_stay_isolated_between_matching_runs(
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
    _create_unit(
        session_factory,
        second_run_id,
        order_ids=context.orders[1:2],
        payment_ids=context.payments[1:2],
    )

    _execute(
        session_factory,
        first_run_id,
        (_declared(first_unit.comparison_unit_id),),
    )

    with session_factory() as session:
        second_outcomes = session.scalars(
            select(BoundaryOutcomeModel).where(
                BoundaryOutcomeModel.matching_run_id == second_run_id
            )
        ).all()
    assert second_outcomes == []

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        _execute(
            session_factory,
            second_run_id,
            (_declared(first_unit.comparison_unit_id),),
        )
    assert excinfo.value.stage == "persistence"
    assert "another matching run" in str(excinfo.value)
    assert _count(session_factory, BoundaryOutcomeModel) == 1
