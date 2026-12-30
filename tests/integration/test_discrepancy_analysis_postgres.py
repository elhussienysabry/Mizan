"""PostgreSQL integration tests for Phase 8.9 financial discrepancy analysis."""

from __future__ import annotations

import threading
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.analyze_financial_discrepancies import (
    AnalyzeFinancialDiscrepanciesRequest,
    AnalyzeFinancialDiscrepanciesUseCase,
    DiscrepancyAnalysisError,
)
from mizan.application.use_cases.create_matching_run import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    execute_matching_run,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    start_matching_run,
)
from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_MISSING_COUNTERPART,
    AmountAvailability,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
    FinancialDiscrepancyCondition,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.discrepancy import (
    FinancialConditionAmount as FinancialConditionAmountModel,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition as FinancialDiscrepancyConditionModel,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    EvidenceMarker,
    EvidencePacket,
    EvidenceReference,
)
from mizan.infrastructure.database.models.matching import (
    ComparisonUnit as ComparisonUnitModel,
)
from mizan.infrastructure.database.repositories.discrepancy import (
    FinancialDiscrepancyIntegrityError,
    FinancialDiscrepancyRepository,
    FinancialDiscrepancyStateError,
)
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.database.repositories.matching import MatchingRepository
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.verification.matching_local_route import (
    BOUNDARIES,
    seed_local_verification_context,
)

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture(scope="module")
def session_factory(migrated_engine) -> sessionmaker[Session]:
    return build_session_factory(migrated_engine)


@pytest.fixture(scope="module")
def seeded_context(session_factory):
    return seed_local_verification_context(session_factory)


def _start_and_execute(
    session_factory,
    seeded_context,
    *,
    finalize: bool = True,
) -> uuid.UUID:
    started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    execute_matching_run(
        ExecuteMatchingRunRequest(
            matching_run_id=started.matching_run_id,
            finalize=finalize,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    return started.matching_run_id


def _matching_state(session_factory, run_id: uuid.UUID) -> tuple[int, int, int, dict[str, int]]:
    with session_factory() as session:
        units = session.scalar(
            select(func.count())
            .select_from(ComparisonUnitModel)
            .where(ComparisonUnitModel.matching_run_id == run_id)
        )
        outcomes = list(
            session.scalars(
                select(BoundaryOutcome).where(BoundaryOutcome.matching_run_id == run_id)
            ).all()
        )
        packets = session.scalar(
            select(func.count())
            .select_from(EvidencePacket)
            .where(EvidencePacket.matching_run_id == run_id)
        )
    dispositions = Counter(outcome.disposition for outcome in outcomes)
    return int(units or 0), len(outcomes), int(packets or 0), dict(dispositions)


def _condition_counts(session_factory, run_id: uuid.UUID) -> tuple[int, int]:
    with session_factory() as session:
        conditions = session.scalar(
            select(func.count())
            .select_from(FinancialDiscrepancyConditionModel)
            .where(FinancialDiscrepancyConditionModel.matching_run_id == run_id)
        )
        amounts = session.scalar(
            select(func.count())
            .select_from(FinancialConditionAmountModel)
            .where(FinancialConditionAmountModel.matching_run_id == run_id)
        )
    return int(conditions or 0), int(amounts or 0)


def _evidence_state(session_factory, run_id: uuid.UUID) -> tuple[int, int, int]:
    with session_factory() as session:
        references = session.scalar(
            select(func.count())
            .select_from(EvidenceReference)
            .where(EvidenceReference.matching_run_id == run_id)
        )
        markers = session.scalar(
            select(func.count())
            .select_from(EvidenceMarker)
            .where(EvidenceMarker.matching_run_id == run_id)
        )
        targets = session.scalar(
            select(func.count(func.distinct(EvidenceReference.target_id))).where(
                EvidenceReference.matching_run_id == run_id
            )
        )
    return int(references or 0), int(markers or 0), int(targets or 0)


def _run(session_factory, run_id: uuid.UUID):
    return AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=run_id))


def test_local_route_analysis_produces_only_supported_observable_conditions(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    before_matching = _matching_state(session_factory, run_id)
    before_evidence = _evidence_state(session_factory, run_id)
    assert before_matching == (
        20,
        18,
        18,
        {
            "Confirmed Match": 11,
            "Ambiguous Candidate": 2,
            "Unmatched / Exception": 5,
        },
    )

    result = _run(session_factory, run_id)
    assert result.reused_existing is False
    assert result.context.total_units == 20
    assert result.context.eligible_units == 18
    assert result.context.ineligible_units == 1
    assert result.context.undetermined_units == 1
    assert result.context.engine_evaluated_outcomes == 18
    assert result.context.caller_declared_outcomes == 0

    assert result.summary["conditions_total"] == 7
    assert result.summary["condition_categories"] == {
        "ambiguous_relationship_unresolved": 2,
        "amount_difference_observed": 1,
        "missing_counterpart_observed": 4,
    }
    assert result.summary["reused_existing"] is False

    conditions = result.conditions
    assert len(conditions) == 7
    assert _condition_counts(session_factory, run_id) == (7, 11)

    amount_difference = [
        condition
        for condition in conditions
        if condition.category is FinancialConditionCategory.AMOUNT_DIFFERENCE
    ]
    assert len(amount_difference) == 1
    amount_values = {
        amount.amount_role: amount.amount_value for amount in amount_difference[0].amounts
    }
    assert amount_values == {
        FinancialAmountRole.FIRST_STAGE_AMOUNT: Decimal("400.00"),
        FinancialAmountRole.SECOND_STAGE_AMOUNT: Decimal("350.00"),
        FinancialAmountRole.AMOUNT_DIFFERENCE: Decimal("50.00"),
    }
    assert amount_difference[0].unresolved_marker is None

    missing_conditions = [
        condition
        for condition in conditions
        if condition.category is FinancialConditionCategory.MISSING_COUNTERPART
    ]
    assert len(missing_conditions) == 4
    present_amounts: list[Decimal] = []
    for condition in missing_conditions:
        assert condition.unresolved_marker is not None
        by_role = {amount.amount_role: amount for amount in condition.amounts}
        present = by_role[FinancialAmountRole.PRESENT_RECORD_AMOUNT]
        absent = by_role[FinancialAmountRole.MISSING_COUNTERPART_AMOUNT]
        assert present.availability is AmountAvailability.AVAILABLE
        assert present.currency == "EGP"
        assert present.amount_value is not None
        present_amounts.append(present.amount_value)
        assert absent.availability is AmountAvailability.MISSING
        assert absent.amount_value is None
        assert absent.currency == "EGP"
    assert sorted(present_amounts) == sorted(
        [Decimal("200.00"), Decimal("100.00"), Decimal("100.00"), Decimal("80.00")]
    )

    ambiguous_conditions = [
        condition
        for condition in conditions
        if condition.category is FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP
    ]
    assert len(ambiguous_conditions) == 2
    for condition in ambiguous_conditions:
        assert condition.amounts == ()
        assert condition.unresolved_marker is not None

    # Conditions link to real persisted outcomes and evidence packets.
    with session_factory() as session:
        outcome_ids = set(
            session.scalars(
                select(BoundaryOutcome.boundary_outcome_id).where(
                    BoundaryOutcome.matching_run_id == run_id,
                    BoundaryOutcome.disposition_provenance == "engine_evaluated",
                )
            ).all()
        )
        packet_outcome_ids = set(
            session.scalars(
                select(EvidencePacket.boundary_outcome_id).where(
                    EvidencePacket.matching_run_id == run_id
                )
            ).all()
        )
    assert {condition.boundary_outcome_id for condition in conditions} <= outcome_ids
    assert {condition.boundary_outcome_id for condition in conditions} <= packet_outcome_ids

    # Analysis must not alter matching decisions, evidence packets, or source outcomes.
    assert _matching_state(session_factory, run_id) == before_matching
    assert _evidence_state(session_factory, run_id) == before_evidence

    second = _run(session_factory, run_id)
    assert second.reused_existing is True
    assert [condition.condition_id for condition in second.conditions] == [
        condition.condition_id for condition in conditions
    ]
    assert _condition_counts(session_factory, run_id) == (7, 11)
    assert _matching_state(session_factory, run_id) == before_matching
    assert _evidence_state(session_factory, run_id) == before_evidence


def test_concurrent_analysis_persists_one_result_set(session_factory, seeded_context) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    barrier = threading.Barrier(2)

    def worker():
        barrier.wait()
        return _run(session_factory, run_id)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))

    assert sorted(result.reused_existing for result in results) == [False, True]
    assert all(len(result.conditions) == 7 for result in results)
    assert {condition.condition_id for condition in results[0].conditions} == {
        condition.condition_id for condition in results[1].conditions
    }
    assert _condition_counts(session_factory, run_id) == (7, 11)


def test_persistence_rejects_mismatched_category_and_running_context(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    condition_id = uuid.uuid4()
    with session_factory() as session:
        confirmed_outcome = session.scalars(
            select(BoundaryOutcome).where(
                BoundaryOutcome.matching_run_id == run_id,
                BoundaryOutcome.disposition == "Confirmed Match",
            )
        ).first()
    assert confirmed_outcome is not None
    amounts = (
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.FIRST_STAGE_AMOUNT,
            amount_value=Decimal("100.00"),
        ),
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.SECOND_STAGE_AMOUNT,
            amount_value=Decimal("90.00"),
        ),
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.AMOUNT_DIFFERENCE,
            amount_value=Decimal("10.00"),
        ),
    )
    mismatched = FinancialDiscrepancyCondition(
        condition_id=condition_id,
        run_id=run_id,
        boundary_outcome_id=confirmed_outcome.boundary_outcome_id,
        category=FinancialConditionCategory.AMOUNT_DIFFERENCE,
        amounts=amounts,
    )
    repository = FinancialDiscrepancyRepository(session_factory)
    with pytest.raises(FinancialDiscrepancyIntegrityError, match="amount_outside_tolerance"):
        repository.persist_analysis(
            matching_run_id=run_id,
            conditions=(mismatched,),
            recorded_at=NOW,
        )
    assert _condition_counts(session_factory, run_id) == (0, 0)

    running_id = _start_and_execute(session_factory, seeded_context, finalize=False)
    with pytest.raises(FinancialDiscrepancyStateError, match="finalized"):
        repository.load_analysis_context(running_id)
    missing_id = uuid.uuid4()
    missing_condition = FinancialDiscrepancyCondition(
        condition_id=missing_id,
        run_id=running_id,
        boundary_outcome_id=uuid.uuid4(),
        category=FinancialConditionCategory.MISSING_COUNTERPART,
        unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
        amounts=(
            FinancialConditionAmount(
                amount_id=uuid.uuid4(),
                condition_id=missing_id,
                amount_role=FinancialAmountRole.PRESENT_RECORD_AMOUNT,
                amount_value=Decimal("100.00"),
            ),
            FinancialConditionAmount(
                amount_id=uuid.uuid4(),
                condition_id=missing_id,
                amount_role=FinancialAmountRole.MISSING_COUNTERPART_AMOUNT,
                availability=AmountAvailability.MISSING,
            ),
        ),
    )
    with pytest.raises(FinancialDiscrepancyStateError, match="finalized"):
        repository.persist_analysis(
            matching_run_id=running_id,
            conditions=(missing_condition,),
            recorded_at=NOW,
        )
    assert _condition_counts(session_factory, running_id) == (0, 0)


def test_load_context_rejects_outcome_without_evidence_packet(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    with session_factory() as session:
        packet = session.scalars(
            select(EvidencePacket).where(EvidencePacket.matching_run_id == run_id).limit(1)
        ).one()
        packet_id = packet.evidence_packet_id
        session.execute(
            delete(EvidenceMarker).where(
                EvidenceMarker.matching_run_id == run_id,
                EvidenceMarker.evidence_packet_id == packet_id,
            )
        )
        session.execute(
            delete(EvidenceReference).where(
                EvidenceReference.matching_run_id == run_id,
                EvidenceReference.evidence_packet_id == packet_id,
            )
        )
        session.delete(packet)
        session.commit()
    repository = FinancialDiscrepancyRepository(session_factory)
    with pytest.raises(FinancialDiscrepancyIntegrityError, match="evidence packet"):
        repository.load_analysis_context(run_id)


def test_analysis_persistence_rejects_cross_run_outcome_and_rolls_back(
    session_factory, seeded_context
) -> None:
    first_run_id = _start_and_execute(session_factory, seeded_context)
    second_run_id = _start_and_execute(session_factory, seeded_context)
    first_result = _run(session_factory, first_run_id)
    assert first_result.conditions

    tampered = tuple(
        replace(condition, run_id=second_run_id) for condition in first_result.analysis.conditions
    )
    repository = FinancialDiscrepancyRepository(session_factory)
    with pytest.raises(FinancialDiscrepancyIntegrityError, match="boundary outcome"):
        repository.persist_analysis(
            matching_run_id=second_run_id,
            conditions=tampered,
            recorded_at=NOW,
        )
    assert _condition_counts(session_factory, second_run_id) == (0, 0)
    assert _condition_counts(session_factory, first_run_id) == (7, 11)


def test_analysis_rejects_running_and_generic_rule_runs(session_factory, seeded_context) -> None:
    running_id = _start_and_execute(session_factory, seeded_context, finalize=False)
    with pytest.raises(DiscrepancyAnalysisError) as running_error:
        _run(session_factory, running_id)
    assert running_error.value.stage == "run_state"
    assert _condition_counts(session_factory, running_id) == (0, 0)

    ingestion = IngestionRepository(session_factory)
    generic_id = ingestion.insert_rule_configuration_version(
        version_label=f"discrepancy-generic-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload={"scope": "matching"},
        provisional_label=None,
        declared_at=NOW,
    )
    generic_created = CreateMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        CreateMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=generic_id,
            boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
        )
    )
    MatchingRepository(session_factory).finalize_run(
        generic_created.matching_run_id,
        finalized_at=NOW,
        execution_failure="generic legacy run with no evaluated outcomes",
    )
    with pytest.raises(DiscrepancyAnalysisError) as generic_error:
        _run(session_factory, generic_created.matching_run_id)
    assert generic_error.value.stage == "rule_validation"
    assert _condition_counts(session_factory, generic_created.matching_run_id) == (0, 0)


def test_discrepancy_migration_downgrade_reupgrade_preserves_matching_records(
    migrated_engine, prepared_database, session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    before_matching = _matching_state(session_factory, run_id)
    before_evidence = _evidence_state(session_factory, run_id)
    _run(session_factory, run_id)
    assert _condition_counts(session_factory, run_id) == (7, 11)

    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    try:
        command.downgrade(config, "20261229_0006")
        assert _matching_state(session_factory, run_id) == before_matching
        assert _evidence_state(session_factory, run_id) == before_evidence
    finally:
        command.upgrade(config, "head")

    assert _matching_state(session_factory, run_id) == before_matching
    assert _evidence_state(session_factory, run_id) == before_evidence
    assert _condition_counts(session_factory, run_id) == (0, 0)
    rerun = _run(session_factory, run_id)
    assert rerun.reused_existing is False
    assert _condition_counts(session_factory, run_id) == (7, 11)
    assert _matching_state(session_factory, run_id) == before_matching
