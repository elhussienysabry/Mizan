"""PostgreSQL integration tests for Phase 8.10 exception management."""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.analyze_financial_discrepancies import (
    AnalyzeFinancialDiscrepanciesRequest,
    AnalyzeFinancialDiscrepanciesUseCase,
)
from mizan.application.use_cases.create_financial_exception import (
    CreateFinancialExceptionError,
    CreateFinancialExceptionRequest,
    CreateFinancialExceptionUseCase,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    execute_matching_run,
)
from mizan.application.use_cases.query_financial_exceptions import (
    FinancialExceptionQueryError,
    GetFinancialExceptionRequest,
    GetFinancialExceptionUseCase,
    ListFinancialExceptionsRequest,
    ListFinancialExceptionsUseCase,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    start_matching_run,
)
from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_MISSING_COUNTERPART,
    FinancialConditionCategory,
)
from mizan.domain.exception_management.contracts import ExceptionHistoryEventKind
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.discrepancy import (
    FinancialConditionAmount as FinancialConditionAmountModel,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition as FinancialDiscrepancyConditionModel,
)
from mizan.infrastructure.database.models.exception_management import (
    FinancialException as FinancialExceptionModel,
)
from mizan.infrastructure.database.models.exception_management import (
    FinancialExceptionHistoryEvent as FinancialExceptionHistoryEventModel,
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
from mizan.infrastructure.database.repositories import (
    exception_management as exception_repository_module,
)
from mizan.infrastructure.database.repositories.exception_management import (
    FinancialExceptionRepository,
)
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


def _analyze(session_factory, run_id: uuid.UUID):
    return AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(AnalyzeFinancialDiscrepanciesRequest(matching_run_id=run_id))


def _analyzed_run(session_factory, seeded_context):
    run_id = _start_and_execute(session_factory, seeded_context)
    analysis = _analyze(session_factory, run_id)
    return run_id, analysis.conditions


def _condition_by_category(conditions, category: FinancialConditionCategory):
    return next(condition for condition in conditions if condition.category is category)


def _create_exception(
    session_factory,
    condition_id: uuid.UUID,
    *,
    matching_run_id: uuid.UUID | None = None,
    created_at: datetime = NOW,
    exception_id: uuid.UUID | None = None,
):
    kwargs: dict[str, object] = {
        "session_factory": session_factory,
        "clock": lambda: created_at,
    }
    if exception_id is not None:
        kwargs["id_factory"] = lambda: exception_id
    return CreateFinancialExceptionUseCase(**kwargs).execute(  # type: ignore[arg-type]
        CreateFinancialExceptionRequest(
            condition_id=condition_id,
            matching_run_id=matching_run_id,
        )
    )


def _origin_state(session_factory, run_id: uuid.UUID) -> tuple[int, ...]:
    with session_factory() as session:
        units = session.scalar(
            select(func.count())
            .select_from(ComparisonUnitModel)
            .where(ComparisonUnitModel.matching_run_id == run_id)
        )
        outcomes = session.scalar(
            select(func.count())
            .select_from(BoundaryOutcome)
            .where(BoundaryOutcome.matching_run_id == run_id)
        )
        packets = session.scalar(
            select(func.count())
            .select_from(EvidencePacket)
            .where(EvidencePacket.matching_run_id == run_id)
        )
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
    return tuple(
        int(value or 0)
        for value in (units, outcomes, packets, references, markers, conditions, amounts)
    )


def _exception_counts(
    session_factory,
    *,
    run_id: uuid.UUID | None = None,
    condition_id: uuid.UUID | None = None,
) -> tuple[int, int]:
    with session_factory() as session:
        exceptions = select(func.count()).select_from(FinancialExceptionModel)
        histories = select(func.count()).select_from(FinancialExceptionHistoryEventModel)
        if run_id is not None:
            exceptions = exceptions.where(FinancialExceptionModel.matching_run_id == run_id)
            histories = histories.where(
                FinancialExceptionHistoryEventModel.matching_run_id == run_id
            )
        if condition_id is not None:
            exceptions = exceptions.where(FinancialExceptionModel.condition_id == condition_id)
            histories = histories.join(
                FinancialExceptionModel,
                (
                    FinancialExceptionModel.matching_run_id
                    == FinancialExceptionHistoryEventModel.matching_run_id
                )
                & (
                    FinancialExceptionModel.exception_id
                    == FinancialExceptionHistoryEventModel.exception_id
                ),
            ).where(FinancialExceptionModel.condition_id == condition_id)
        exception_count = session.scalar(exceptions)
        history_count = session.scalar(histories)
    return int(exception_count or 0), int(history_count or 0)


def _insert_condition(
    session_factory,
    *,
    run_id: uuid.UUID,
    boundary_outcome_id: uuid.UUID,
    category: str,
    unresolved_marker: str | None,
    condition_id: uuid.UUID | None = None,
) -> uuid.UUID:
    condition_id = condition_id or uuid.uuid4()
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
        session.commit()
    return condition_id


def _raw_insert_exception(
    session: Session,
    *,
    matching_run_id: uuid.UUID,
    condition_id: uuid.UUID,
    boundary_outcome_id: uuid.UUID,
    evidence_packet_id: uuid.UUID,
    exception_id: uuid.UUID | None = None,
    created_at: datetime = NOW,
) -> None:
    session.execute(
        text(
            "INSERT INTO financial_exception "
            "(exception_id, matching_run_id, condition_id, boundary_outcome_id, "
            "evidence_packet_id, created_at) "
            "VALUES (:exception_id, :matching_run_id, :condition_id, "
            ":boundary_outcome_id, :evidence_packet_id, :created_at)"
        ),
        {
            "exception_id": exception_id or uuid.uuid4(),
            "matching_run_id": matching_run_id,
            "condition_id": condition_id,
            "boundary_outcome_id": boundary_outcome_id,
            "evidence_packet_id": evidence_packet_id,
            "created_at": created_at,
        },
    )


def _outcome(session_factory, run_id: uuid.UUID, *, disposition: str, reason_code: str | None):
    with session_factory() as session:
        statement = select(BoundaryOutcome).where(
            BoundaryOutcome.matching_run_id == run_id,
            BoundaryOutcome.disposition == disposition,
        )
        if reason_code is not None:
            statement = statement.where(BoundaryOutcome.reason_code == reason_code)
        return session.scalars(statement).first()


def test_creation_links_supported_origins_and_preserves_evidence(
    session_factory, seeded_context
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    before = _origin_state(session_factory, run_id)
    chosen = (
        _condition_by_category(conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE),
        _condition_by_category(conditions, FinancialConditionCategory.MISSING_COUNTERPART),
        _condition_by_category(conditions, FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP),
    )

    results = []
    for offset, condition in enumerate(chosen):
        result = _create_exception(
            session_factory,
            condition.condition_id,
            matching_run_id=run_id,
            created_at=NOW + timedelta(minutes=offset),
        )
        results.append(result)
        assert result.reused_existing is False
        assert result.exception.matching_run_id == run_id
        assert result.exception.condition_id == condition.condition_id
        assert result.exception.boundary_outcome_id == condition.boundary_outcome_id
        assert result.exception.condition_category is condition.category
        assert result.exception.unresolved_marker == condition.unresolved_marker
        assert result.exception.created_at == NOW + timedelta(minutes=offset)
        assert result.creation_event.event_kind is ExceptionHistoryEventKind.CREATED
        assert result.creation_event.exception_id == result.exception.exception_id
        assert result.creation_event.matching_run_id == run_id
        assert result.creation_event.recorded_at == result.exception.created_at

    with session_factory() as session:
        for result in results:
            exception_row = session.get(FinancialExceptionModel, result.exception.exception_id)
            assert exception_row is not None
            outcome = session.scalars(
                select(BoundaryOutcome).where(
                    BoundaryOutcome.matching_run_id == run_id,
                    BoundaryOutcome.boundary_outcome_id == exception_row.boundary_outcome_id,
                )
            ).one()
            packet = session.scalars(
                select(EvidencePacket).where(
                    EvidencePacket.matching_run_id == run_id,
                    EvidencePacket.evidence_packet_id == exception_row.evidence_packet_id,
                )
            ).one()
            condition = session.get(FinancialDiscrepancyConditionModel, exception_row.condition_id)
            assert condition is not None
            assert condition.boundary_outcome_id == outcome.boundary_outcome_id
            assert packet.boundary_outcome_id == outcome.boundary_outcome_id

    assert _origin_state(session_factory, run_id) == before
    assert _exception_counts(session_factory, run_id=run_id) == (3, 3)

    detail = GetFinancialExceptionUseCase(session_factory=session_factory).execute(
        GetFinancialExceptionRequest(exception_id=results[0].exception.exception_id)
    )
    assert detail.exception == results[0].exception
    assert detail.history == (results[0].creation_event,)

    listed = ListFinancialExceptionsUseCase(session_factory=session_factory).execute(
        ListFinancialExceptionsRequest(matching_run_id=run_id)
    )
    assert len(listed.exceptions) == 3
    assert listed.summary == {"exceptions_total": 3}
    filtered = ListFinancialExceptionsUseCase(session_factory=session_factory).execute(
        ListFinancialExceptionsRequest(
            matching_run_id=run_id,
            condition_id=chosen[1].condition_id,
            boundary_outcome_id=chosen[1].boundary_outcome_id,
        )
    )
    assert [item.exception_id for item in filtered.exceptions] == [
        results[1].exception.exception_id
    ]
    assert (
        ListFinancialExceptionsUseCase(session_factory=session_factory)
        .execute(
            ListFinancialExceptionsRequest(
                matching_run_id=run_id,
                boundary_outcome_id=uuid.uuid4(),
            )
        )
        .exceptions
        == ()
    )

    get_missing = GetFinancialExceptionUseCase(session_factory=session_factory)
    with pytest.raises(FinancialExceptionQueryError) as not_found:
        get_missing.execute(GetFinancialExceptionRequest(exception_id=uuid.uuid4()))
    assert not_found.value.stage == "not_found"


def test_creation_is_idempotent_and_concurrent_duplicates_are_serialized(
    session_factory, seeded_context
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    amount_condition = _condition_by_category(
        conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE
    )
    first_id = uuid.uuid4()
    first = _create_exception(session_factory, amount_condition.condition_id, exception_id=first_id)
    repeat = _create_exception(
        session_factory,
        amount_condition.condition_id,
        created_at=NOW + timedelta(hours=1),
        exception_id=uuid.uuid4(),
    )
    assert first.reused_existing is False
    assert repeat.reused_existing is True
    assert repeat.exception == first.exception
    assert repeat.creation_event == first.creation_event
    assert _exception_counts(session_factory, condition_id=amount_condition.condition_id) == (
        1,
        1,
    )

    missing_condition = _condition_by_category(
        conditions, FinancialConditionCategory.MISSING_COUNTERPART
    )
    barrier = threading.Barrier(2)
    request_ids = iter((uuid.uuid4(), uuid.uuid4()))
    request_ids_lock = threading.Lock()

    def worker():
        with request_ids_lock:
            candidate_id = next(request_ids)
        barrier.wait()
        return _create_exception(
            session_factory,
            missing_condition.condition_id,
            exception_id=candidate_id,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: worker(), range(2)))

    assert sorted(outcome.reused_existing for outcome in outcomes) == [False, True]
    assert outcomes[0].exception.exception_id == outcomes[1].exception.exception_id
    assert (
        outcomes[0].creation_event.history_event_id == outcomes[1].creation_event.history_event_id
    )
    assert outcomes[0].creation_event.recorded_at == outcomes[1].creation_event.recorded_at
    assert _exception_counts(session_factory, condition_id=missing_condition.condition_id) == (
        1,
        1,
    )
    assert _exception_counts(session_factory, run_id=run_id) == (2, 2)


def test_creation_rejects_missing_unfinalized_and_mismatched_expectations(
    session_factory, seeded_context
) -> None:
    with pytest.raises(CreateFinancialExceptionError) as missing:
        _create_exception(session_factory, uuid.uuid4())
    assert missing.value.stage == "condition_state"

    running_id = _start_and_execute(session_factory, seeded_context, finalize=False)
    running_outcome = _outcome(
        session_factory,
        running_id,
        disposition="Unmatched / Exception",
        reason_code="no_exact_key_counterpart",
    )
    assert running_outcome is not None
    running_condition_id = _insert_condition(
        session_factory,
        run_id=running_id,
        boundary_outcome_id=running_outcome.boundary_outcome_id,
        category="missing_counterpart_observed",
        unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
    )
    with session_factory() as session:
        running_packet_id = session.scalar(
            select(EvidencePacket.evidence_packet_id).where(
                EvidencePacket.matching_run_id == running_id,
                EvidencePacket.boundary_outcome_id == running_outcome.boundary_outcome_id,
            )
        )
    assert running_packet_id is not None
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="finalized"):
            _raw_insert_exception(
                session,
                matching_run_id=running_id,
                condition_id=running_condition_id,
                boundary_outcome_id=running_outcome.boundary_outcome_id,
                evidence_packet_id=running_packet_id,
            )
        session.rollback()
    with pytest.raises(CreateFinancialExceptionError) as running_error:
        _create_exception(session_factory, running_condition_id)
    assert running_error.value.stage == "condition_state"
    assert _exception_counts(session_factory, run_id=running_id) == (0, 0)

    finalized_id, conditions = _analyzed_run(session_factory, seeded_context)
    condition = _condition_by_category(conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE)
    with pytest.raises(CreateFinancialExceptionError) as mismatch:
        _create_exception(
            session_factory,
            condition.condition_id,
            matching_run_id=uuid.uuid4(),
        )
    assert mismatch.value.stage == "origin_validation"
    assert _exception_counts(session_factory, run_id=finalized_id) == (0, 0)


def test_creation_rejects_ineligible_undetermined_declared_and_mismatched_outcomes(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    with session_factory() as session:
        excluded_units = list(
            session.scalars(
                select(ComparisonUnitModel).where(
                    ComparisonUnitModel.matching_run_id == run_id,
                    ComparisonUnitModel.eligibility_state.in_(("Ineligible", "Undetermined")),
                )
            ).all()
        )
    assert {unit.eligibility_state for unit in excluded_units} == {
        "Ineligible",
        "Undetermined",
    }
    for unit in excluded_units:
        packet_id = uuid.uuid4()
        with session_factory() as session:
            outcome = BoundaryOutcome(
                boundary_outcome_id=uuid.uuid4(),
                matching_run_id=run_id,
                comparison_unit_id=unit.comparison_unit_id,
                boundary=unit.boundary,
                disposition="Unmatched / Exception",
                disposition_provenance="engine_evaluated",
                reason_code="no_exact_key_counterpart",
                unresolved_marker=None,
                recorded_at=NOW,
            )
            session.add(outcome)
            session.flush()
            session.add(
                EvidencePacket(
                    evidence_packet_id=packet_id,
                    matching_run_id=run_id,
                    boundary_outcome_id=outcome.boundary_outcome_id,
                    assembled_at=NOW,
                )
            )
            session.commit()
        condition_id = _insert_condition(
            session_factory,
            run_id=run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            category="missing_counterpart_observed",
            unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
        )
        with session_factory() as session:
            with pytest.raises(DBAPIError, match="Eligible"):
                _raw_insert_exception(
                    session,
                    matching_run_id=run_id,
                    condition_id=condition_id,
                    boundary_outcome_id=outcome.boundary_outcome_id,
                    evidence_packet_id=packet_id,
                )
            session.rollback()
        with pytest.raises(CreateFinancialExceptionError) as error:
            _create_exception(session_factory, condition_id)
        assert error.value.stage == "origin_validation"
        assert "Eligible" in str(error.value)
    assert _exception_counts(session_factory, run_id=run_id) == (0, 0)

    tampered_id = _start_and_execute(session_factory, seeded_context)
    confirmed = _outcome(
        session_factory,
        tampered_id,
        disposition="Confirmed Match",
        reason_code=None,
    )
    assert confirmed is not None
    confirmed_condition_id = _insert_condition(
        session_factory,
        run_id=tampered_id,
        boundary_outcome_id=confirmed.boundary_outcome_id,
        category="amount_difference_observed",
        unresolved_marker=None,
    )
    with pytest.raises(CreateFinancialExceptionError) as alignment:
        _create_exception(session_factory, confirmed_condition_id)
    assert alignment.value.stage == "origin_validation"
    assert "amount_outside_tolerance" in str(alignment.value)

    malformed = _outcome(
        session_factory,
        tampered_id,
        disposition="Unmatched / Exception",
        reason_code="no_exact_key_counterpart",
    )
    assert malformed is not None
    malformed_condition_id = _insert_condition(
        session_factory,
        run_id=tampered_id,
        boundary_outcome_id=malformed.boundary_outcome_id,
        category="missing_counterpart_observed",
        unresolved_marker=None,
    )
    with pytest.raises(CreateFinancialExceptionError) as marker_error:
        _create_exception(session_factory, malformed_condition_id)
    assert marker_error.value.stage == "origin_validation"
    assert "marker" in str(marker_error.value)

    declared_run_id = _start_and_execute(session_factory, seeded_context)
    declared_outcome = _outcome(
        session_factory,
        declared_run_id,
        disposition="Unmatched / Exception",
        reason_code="no_exact_key_counterpart",
    )
    assert declared_outcome is not None
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE boundary_outcome SET disposition_provenance = 'caller_declared' "
                "WHERE boundary_outcome_id = :outcome_id"
            ),
            {"outcome_id": declared_outcome.boundary_outcome_id},
        )
        session.commit()
    declared_condition_id = _insert_condition(
        session_factory,
        run_id=declared_run_id,
        boundary_outcome_id=declared_outcome.boundary_outcome_id,
        category="missing_counterpart_observed",
        unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
    )
    with pytest.raises(CreateFinancialExceptionError) as declared_error:
        _create_exception(session_factory, declared_condition_id)
    assert declared_error.value.stage == "origin_validation"
    assert "engine_evaluated" in str(declared_error.value)
    assert _exception_counts(session_factory, run_id=tampered_id) == (0, 0)
    assert _exception_counts(session_factory, run_id=declared_run_id) == (0, 0)


def test_database_rejects_direct_sql_invalid_origins_and_alignment(
    session_factory, seeded_context
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    amount = _condition_by_category(conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE)
    missing = _condition_by_category(conditions, FinancialConditionCategory.MISSING_COUNTERPART)
    ambiguous = _condition_by_category(
        conditions, FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP
    )
    with session_factory() as session:
        packets = dict(
            session.execute(
                select(
                    EvidencePacket.boundary_outcome_id,
                    EvidencePacket.evidence_packet_id,
                ).where(EvidencePacket.matching_run_id == run_id)
            ).all()
        )

    with session_factory() as session:
        with pytest.raises(DBAPIError, match="boundary outcome must match"):
            _raw_insert_exception(
                session,
                matching_run_id=run_id,
                condition_id=amount.condition_id,
                boundary_outcome_id=missing.boundary_outcome_id,
                evidence_packet_id=packets[missing.boundary_outcome_id],
            )
        session.rollback()

    with session_factory() as session:
        with pytest.raises(DBAPIError, match="evidence packet must belong"):
            _raw_insert_exception(
                session,
                matching_run_id=run_id,
                condition_id=missing.condition_id,
                boundary_outcome_id=missing.boundary_outcome_id,
                evidence_packet_id=packets[ambiguous.boundary_outcome_id],
            )
        session.rollback()

    assert _exception_counts(session_factory, run_id=run_id) == (0, 0)

    tampered_id = _start_and_execute(session_factory, seeded_context)
    confirmed = _outcome(
        session_factory,
        tampered_id,
        disposition="Confirmed Match",
        reason_code=None,
    )
    assert confirmed is not None
    with session_factory() as session:
        confirmed_packet_id = session.scalar(
            select(EvidencePacket.evidence_packet_id).where(
                EvidencePacket.matching_run_id == tampered_id,
                EvidencePacket.boundary_outcome_id == confirmed.boundary_outcome_id,
            )
        )
    assert confirmed_packet_id is not None
    confirmed_condition_id = _insert_condition(
        session_factory,
        run_id=tampered_id,
        boundary_outcome_id=confirmed.boundary_outcome_id,
        category="amount_difference_observed",
        unresolved_marker=None,
    )
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="does not align with outcome"):
            _raw_insert_exception(
                session,
                matching_run_id=tampered_id,
                condition_id=confirmed_condition_id,
                boundary_outcome_id=confirmed.boundary_outcome_id,
                evidence_packet_id=confirmed_packet_id,
            )
        session.rollback()

    malformed_outcome = _outcome(
        session_factory,
        tampered_id,
        disposition="Unmatched / Exception",
        reason_code="no_exact_key_counterpart",
    )
    assert malformed_outcome is not None
    with session_factory() as session:
        malformed_packet_id = session.scalar(
            select(EvidencePacket.evidence_packet_id).where(
                EvidencePacket.matching_run_id == tampered_id,
                EvidencePacket.boundary_outcome_id == malformed_outcome.boundary_outcome_id,
            )
        )
    assert malformed_packet_id is not None
    malformed_condition_id = _insert_condition(
        session_factory,
        run_id=tampered_id,
        boundary_outcome_id=malformed_outcome.boundary_outcome_id,
        category="missing_counterpart_observed",
        unresolved_marker=None,
    )
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="not a supported pairing"):
            _raw_insert_exception(
                session,
                matching_run_id=tampered_id,
                condition_id=malformed_condition_id,
                boundary_outcome_id=malformed_outcome.boundary_outcome_id,
                evidence_packet_id=malformed_packet_id,
            )
        session.rollback()
    assert _exception_counts(session_factory, run_id=tampered_id) == (0, 0)

    declared_id = _start_and_execute(session_factory, seeded_context)
    declared_outcome = _outcome(
        session_factory,
        declared_id,
        disposition="Unmatched / Exception",
        reason_code="no_exact_key_counterpart",
    )
    assert declared_outcome is not None
    with session_factory() as session:
        declared_packet_id = session.scalar(
            select(EvidencePacket.evidence_packet_id).where(
                EvidencePacket.matching_run_id == declared_id,
                EvidencePacket.boundary_outcome_id == declared_outcome.boundary_outcome_id,
            )
        )
    assert declared_packet_id is not None
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE boundary_outcome SET disposition_provenance = 'caller_declared' "
                "WHERE boundary_outcome_id = :outcome_id"
            ),
            {"outcome_id": declared_outcome.boundary_outcome_id},
        )
        session.commit()
    declared_condition_id = _insert_condition(
        session_factory,
        run_id=declared_id,
        boundary_outcome_id=declared_outcome.boundary_outcome_id,
        category="missing_counterpart_observed",
        unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
    )
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="engine_evaluated"):
            _raw_insert_exception(
                session,
                matching_run_id=declared_id,
                condition_id=declared_condition_id,
                boundary_outcome_id=declared_outcome.boundary_outcome_id,
                evidence_packet_id=declared_packet_id,
            )
        session.rollback()
    assert _exception_counts(session_factory, run_id=declared_id) == (0, 0)


def test_failed_creation_and_history_failure_roll_back_atomically(
    session_factory, seeded_context, monkeypatch
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    first_condition = _condition_by_category(
        conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE
    )
    second_condition = _condition_by_category(
        conditions, FinancialConditionCategory.MISSING_COUNTERPART
    )
    first = _create_exception(session_factory, first_condition.condition_id)
    existing_id = first.exception.exception_id

    with pytest.raises(CreateFinancialExceptionError) as collision:
        _create_exception(
            session_factory,
            second_condition.condition_id,
            exception_id=existing_id,
        )
    assert collision.value.stage == "persistence"
    assert _exception_counts(session_factory, condition_id=second_condition.condition_id) == (
        0,
        0,
    )
    assert _exception_counts(session_factory, run_id=run_id) == (1, 1)
    assert FinancialExceptionRepository(session_factory).get_exception(existing_id) == (
        first.exception
    )

    fake_uuid = SimpleNamespace(
        UUID=uuid.UUID,
        uuid4=lambda: first.creation_event.history_event_id,
    )
    monkeypatch.setattr(
        exception_repository_module,
        "uuid",
        fake_uuid,
    )
    failed_exception_id = uuid.uuid4()
    with pytest.raises(CreateFinancialExceptionError) as history_collision:
        _create_exception(
            session_factory,
            second_condition.condition_id,
            exception_id=failed_exception_id,
        )
    assert history_collision.value.stage == "persistence"
    assert _exception_counts(session_factory, condition_id=second_condition.condition_id) == (
        0,
        0,
    )
    repository = FinancialExceptionRepository(session_factory)
    assert repository.get_exception(failed_exception_id) is None
    assert _exception_counts(session_factory, run_id=run_id) == (1, 1)


def test_database_guards_protect_origin_history_and_referential_integrity(
    session_factory, migrated_engine, seeded_context
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    condition = _condition_by_category(conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE)
    created = _create_exception(session_factory, condition.condition_id)
    exception_id = created.exception.exception_id
    before = _origin_state(session_factory, run_id)

    assert {
        column["name"] for column in inspect(migrated_engine).get_columns("financial_exception")
    } == {
        "exception_id",
        "matching_run_id",
        "condition_id",
        "boundary_outcome_id",
        "evidence_packet_id",
        "created_at",
    }
    assert {
        column["name"]
        for column in inspect(migrated_engine).get_columns("financial_exception_history_event")
    } == {
        "history_event_id",
        "matching_run_id",
        "exception_id",
        "event_kind",
        "recorded_at",
    }

    updates = (
        ("condition_id", uuid.uuid4()),
        ("boundary_outcome_id", uuid.uuid4()),
        ("evidence_packet_id", uuid.uuid4()),
        ("matching_run_id", uuid.uuid4()),
        ("created_at", NOW + timedelta(days=1)),
    )
    for column, value in updates:
        with session_factory() as session:
            with pytest.raises(DBAPIError, match="cannot be updated"):
                session.execute(
                    text(
                        f"UPDATE financial_exception SET {column} = :value WHERE exception_id = :id"
                    ),
                    {"value": value, "id": exception_id},
                )
            session.rollback()

    with session_factory() as session:
        with pytest.raises(DBAPIError, match="cannot be deleted"):
            session.execute(
                text("DELETE FROM financial_exception WHERE exception_id = :id"),
                {"id": exception_id},
            )
        session.rollback()

    history_event_id = created.creation_event.history_event_id
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="append-only"):
            session.execute(
                text(
                    "UPDATE financial_exception_history_event SET recorded_at = :recorded_at "
                    "WHERE history_event_id = :id"
                ),
                {"recorded_at": NOW + timedelta(days=1), "id": history_event_id},
            )
        session.rollback()
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="append-only"):
            session.execute(
                text("DELETE FROM financial_exception_history_event WHERE history_event_id = :id"),
                {"id": history_event_id},
            )
        session.rollback()

    with session_factory() as session:
        with pytest.raises(DBAPIError, match="cannot be truncated|append-only"):
            session.execute(text("TRUNCATE financial_exception, financial_exception_history_event"))
        session.rollback()
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="cannot be truncated|append-only"):
            session.execute(text("TRUNCATE financial_exception CASCADE"))
        session.rollback()
    with session_factory() as session:
        with pytest.raises(DBAPIError, match="append-only"):
            session.execute(text("TRUNCATE financial_exception_history_event"))
        session.rollback()
    assert _exception_counts(session_factory, run_id=run_id) == (1, 1)

    with session_factory() as session:
        with pytest.raises(DBAPIError):
            session.execute(
                text(
                    "INSERT INTO financial_exception_history_event "
                    "(history_event_id, matching_run_id, exception_id, event_kind, recorded_at) "
                    "VALUES (:history_event_id, :matching_run_id, :exception_id, "
                    "'created', :recorded_at)"
                ),
                {
                    "history_event_id": uuid.uuid4(),
                    "matching_run_id": run_id,
                    "exception_id": exception_id,
                    "recorded_at": NOW,
                },
            )
        session.rollback()

    with session_factory() as session:
        with pytest.raises(DBAPIError, match="only records creation"):
            session.execute(
                text(
                    "INSERT INTO financial_exception_history_event "
                    "(history_event_id, matching_run_id, exception_id, event_kind, recorded_at) "
                    "VALUES (:history_event_id, :matching_run_id, :exception_id, "
                    "'other_event', :recorded_at)"
                ),
                {
                    "history_event_id": uuid.uuid4(),
                    "matching_run_id": run_id,
                    "exception_id": exception_id,
                    "recorded_at": NOW,
                },
            )
        session.rollback()

    with session_factory() as session:
        with pytest.raises(DBAPIError, match="requires an existing exception"):
            session.execute(
                text(
                    "INSERT INTO financial_exception_history_event "
                    "(history_event_id, matching_run_id, exception_id, event_kind, recorded_at) "
                    "VALUES (:history_event_id, :matching_run_id, :exception_id, "
                    "'created', :recorded_at)"
                ),
                {
                    "history_event_id": uuid.uuid4(),
                    "matching_run_id": run_id,
                    "exception_id": uuid.uuid4(),
                    "recorded_at": NOW,
                },
            )
        session.rollback()

    other_condition = _condition_by_category(
        conditions, FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP
    )
    with session_factory() as session:
        packet = session.scalars(
            select(EvidencePacket).where(
                EvidencePacket.matching_run_id == run_id,
                EvidencePacket.boundary_outcome_id == other_condition.boundary_outcome_id,
            )
        ).one()
    with session_factory() as session:
        session.add(
            FinancialExceptionModel(
                exception_id=uuid.uuid4(),
                matching_run_id=run_id,
                condition_id=other_condition.condition_id,
                boundary_outcome_id=other_condition.boundary_outcome_id,
                evidence_packet_id=packet.evidence_packet_id,
                created_at=NOW,
            )
        )
        with pytest.raises(DBAPIError, match="exactly one creation history event"):
            session.commit()
        session.rollback()

    with session_factory() as session:
        with pytest.raises(DBAPIError):
            session.execute(
                text("DELETE FROM financial_discrepancy_condition WHERE condition_id = :id"),
                {"id": condition.condition_id},
            )
        session.rollback()
    with session_factory() as session:
        with pytest.raises(DBAPIError):
            session.execute(
                text("DELETE FROM boundary_outcome WHERE boundary_outcome_id = :id"),
                {"id": condition.boundary_outcome_id},
            )
        session.rollback()

    repository = FinancialExceptionRepository(session_factory)
    assert repository.get_exception(exception_id) == created.exception
    assert repository.list_history(exception_id) == (created.creation_event,)
    assert _origin_state(session_factory, run_id) == before


def test_deferred_consistency_requires_creation_history_and_commits_valid_pair(
    session_factory, seeded_context
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    condition = _condition_by_category(conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE)
    with session_factory() as session:
        packet = session.scalars(
            select(EvidencePacket).where(
                EvidencePacket.matching_run_id == run_id,
                EvidencePacket.boundary_outcome_id == condition.boundary_outcome_id,
            )
        ).one()

    missing_history_id = uuid.uuid4()
    with session_factory() as session:
        session.add(
            FinancialExceptionModel(
                exception_id=missing_history_id,
                matching_run_id=run_id,
                condition_id=condition.condition_id,
                boundary_outcome_id=condition.boundary_outcome_id,
                evidence_packet_id=packet.evidence_packet_id,
                created_at=NOW,
            )
        )
        session.flush()
        with pytest.raises(DBAPIError, match="exactly one creation history event"):
            session.commit()
        session.rollback()
    assert _exception_counts(session_factory, run_id=run_id) == (0, 0)

    direct_exception_id = uuid.uuid4()
    with session_factory() as session:
        session.add(
            FinancialExceptionModel(
                exception_id=direct_exception_id,
                matching_run_id=run_id,
                condition_id=condition.condition_id,
                boundary_outcome_id=condition.boundary_outcome_id,
                evidence_packet_id=packet.evidence_packet_id,
                created_at=NOW,
            )
        )
        session.flush()
        session.add(
            FinancialExceptionHistoryEventModel(
                history_event_id=uuid.uuid4(),
                matching_run_id=run_id,
                exception_id=direct_exception_id,
                event_kind="created",
                recorded_at=NOW,
            )
        )
        session.commit()
    assert _exception_counts(session_factory, condition_id=condition.condition_id) == (1, 1)
    detail = GetFinancialExceptionUseCase(session_factory=session_factory).execute(
        GetFinancialExceptionRequest(exception_id=direct_exception_id)
    )
    assert len(detail.history) == 1
    assert detail.history[0].event_kind is ExceptionHistoryEventKind.CREATED


def test_exception_migration_downgrade_and_upgrade_preserve_origin_data(
    migrated_engine, prepared_database, session_factory, seeded_context
) -> None:
    run_id, conditions = _analyzed_run(session_factory, seeded_context)
    condition = _condition_by_category(conditions, FinancialConditionCategory.AMOUNT_DIFFERENCE)
    created = _create_exception(session_factory, condition.condition_id)
    origin_before = _origin_state(session_factory, run_id)
    assert origin_before[-2:] == (7, 11)
    assert _exception_counts(session_factory, run_id=run_id) == (1, 1)

    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    try:
        command.downgrade(config, "20261230_0007")
        tables = set(inspect(migrated_engine).get_table_names())
        assert "financial_exception" not in tables
        assert "financial_exception_history_event" not in tables
        assert _origin_state(session_factory, run_id) == origin_before
    finally:
        command.upgrade(config, "head")

    tables = set(inspect(migrated_engine).get_table_names())
    assert "financial_exception" in tables
    assert "financial_exception_history_event" in tables
    assert _origin_state(session_factory, run_id) == origin_before
    assert _exception_counts(session_factory, run_id=run_id) == (0, 0)
    recreated = _create_exception(session_factory, condition.condition_id)
    assert recreated.reused_existing is False
    assert recreated.exception.exception_id != created.exception.exception_id
    assert recreated.exception.condition_id == condition.condition_id
    assert _origin_state(session_factory, run_id) == origin_before
    assert _exception_counts(session_factory, run_id=run_id) == (1, 1)
