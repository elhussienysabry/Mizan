"""PostgreSQL integration tests for phase 8.12 technical processing path."""

from __future__ import annotations

import threading
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    GetStageOutcomeRequest,
    GetStageOutcomeUseCase,
    GetTechnicalConditionRequest,
    GetTechnicalConditionUseCase,
    ListStageOutcomesRequest,
    ListStageOutcomesUseCase,
    ListTechnicalConditionsRequest,
    ListTechnicalConditionsUseCase,
    RecordStageOutcomeError,
    RecordStageOutcomeRequest,
    RecordStageOutcomeUseCase,
    RecordTechnicalConditionError,
    RecordTechnicalConditionRequest,
    RecordTechnicalConditionUseCase,
    TechnicalProcessingQueryError,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    execute_matching_run,
)
from mizan.application.use_cases.start_matching_run import (
    StartMatchingRunRequest,
    start_matching_run,
)
from mizan.domain.technical_processing.contracts import (
    ProcessingOutcome,
    StageName,
    TechnicalScopeKind,
)
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition,
)
from mizan.infrastructure.database.models.exception_management import FinancialException
from mizan.infrastructure.database.models.ingestion import (
    RawSourceRecord,
    SourceFile,
    ValidationResult,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    ComparisonUnit,
    EvidencePacket,
    MatchingRun,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.technical_processing import (
    RunStageOutcome,
    TechnicalProcessingCondition,
)
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.verification.matching_local_route import (
    BOUNDARIES,
    seed_local_verification_context,
)

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
NOW = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)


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


@pytest.fixture(scope="module")
def other_context(session_factory):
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


def _canonical_record_id(seeded_context) -> uuid.UUID:
    return seeded_context.record_ids_by_label["O-A1"]


def _record_outcome(
    session_factory,
    *,
    run_id: uuid.UUID,
    subject_kind: TechnicalScopeKind,
    subject_id: uuid.UUID,
    stage: StageName = StageName.CANONICAL_PROCESSING,
    outcome: ProcessingOutcome = ProcessingOutcome.PROCESSED,
    reason_code: str | None = None,
    unresolved_marker: str | None = None,
):
    return RecordStageOutcomeUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        RecordStageOutcomeRequest(
            matching_run_id=run_id,
            stage_name=stage,
            subject_kind=subject_kind,
            subject_id=subject_id,
            processing_outcome=outcome,
            reason_code=reason_code,
            unresolved_marker=unresolved_marker,
        )
    )


def _record_condition(
    session_factory,
    *,
    run_id: uuid.UUID,
    subject_kind: TechnicalScopeKind,
    subject_id: uuid.UUID,
    condition_code: str | None = None,
    unresolved_marker: str | None = None,
    condition_id: uuid.UUID | None = None,
):
    return RecordTechnicalConditionUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        RecordTechnicalConditionRequest(
            matching_run_id=run_id,
            subject_kind=subject_kind,
            subject_id=subject_id,
            condition_code=condition_code,
            unresolved_marker=unresolved_marker,
            condition_id=condition_id,
        )
    )


def _preserved_counts(session_factory, run_id: uuid.UUID) -> dict[str, int]:
    with session_factory() as session:
        return {
            "units": int(
                session.scalar(
                    select(func.count())
                    .select_from(ComparisonUnit)
                    .where(ComparisonUnit.matching_run_id == run_id)
                )
                or 0
            ),
            "outcomes": int(
                session.scalar(
                    select(func.count())
                    .select_from(BoundaryOutcome)
                    .where(BoundaryOutcome.matching_run_id == run_id)
                )
                or 0
            ),
            "packets": int(
                session.scalar(
                    select(func.count())
                    .select_from(EvidencePacket)
                    .where(EvidencePacket.matching_run_id == run_id)
                )
                or 0
            ),
            "conditions": int(
                session.scalar(
                    select(func.count())
                    .select_from(FinancialDiscrepancyCondition)
                    .where(FinancialDiscrepancyCondition.matching_run_id == run_id)
                )
                or 0
            ),
            "exceptions": int(
                session.scalar(
                    select(func.count())
                    .select_from(FinancialException)
                    .where(FinancialException.matching_run_id == run_id)
                )
                or 0
            ),
        }


def test_stage_outcome_and_technical_condition_preserve_context_and_are_idempotent(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    before = _preserved_counts(session_factory, run_id)
    canonical_id = _canonical_record_id(seeded_context)

    first = _record_outcome(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
    )
    assert first.reused_existing is False
    assert first.outcome.stage_name is StageName.CANONICAL_PROCESSING
    assert first.outcome.processing_outcome is ProcessingOutcome.PROCESSED
    assert first.outcome.matching_run_id == run_id

    repeated = _record_outcome(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
    )
    assert repeated.reused_existing is True
    assert repeated.outcome == first.outcome

    with session_factory() as session:
        target = session.get(ReferenceTarget, first.outcome.subject_target_id)
        assert target is not None
        assert target.target_kind == "canonical_record"
        assert target.canonical_record_id == canonical_id
        outcome_count = session.scalar(
            select(func.count())
            .select_from(RunStageOutcome)
            .where(RunStageOutcome.matching_run_id == run_id)
        )
    assert outcome_count == 1

    stored = GetStageOutcomeUseCase(session_factory=session_factory).execute(
        GetStageOutcomeRequest(stage_outcome_id=first.outcome.stage_outcome_id)
    )
    assert stored.outcome == first.outcome

    listed = ListStageOutcomesUseCase(session_factory=session_factory).execute(
        ListStageOutcomesRequest(
            matching_run_id=run_id,
            stage_name=StageName.CANONICAL_PROCESSING,
        )
    )
    assert listed.outcomes == (first.outcome,)

    condition = _record_condition(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
        condition_code="unmappable_record",
    )
    assert condition.reused_existing is False
    assert condition.condition.condition_code == "unmappable_record"
    assert condition.condition.scope_kind is TechnicalScopeKind.CANONICAL_RECORD

    repeated_condition = _record_condition(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
        condition_code="unmappable_record",
        condition_id=condition.condition.condition_id,
    )
    assert repeated_condition.reused_existing is True
    assert repeated_condition.condition == condition.condition

    # A second distinct condition for the same subject is allowed and preserved.
    second_condition = _record_condition(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
        unresolved_marker="source_contract_unavailable",
    )
    assert second_condition.condition.condition_id != condition.condition.condition_id

    stored_condition = GetTechnicalConditionUseCase(session_factory=session_factory).execute(
        GetTechnicalConditionRequest(condition_id=condition.condition.condition_id)
    )
    assert stored_condition.condition == condition.condition
    listed_conditions = ListTechnicalConditionsUseCase(session_factory=session_factory).execute(
        ListTechnicalConditionsRequest(
            matching_run_id=run_id,
            scope_kind=TechnicalScopeKind.CANONICAL_RECORD,
        )
    )
    assert len(listed_conditions.conditions) == 2
    assert {item.subject_target_id for item in listed_conditions.conditions} == {
        first.outcome.subject_target_id
    }

    with pytest.raises(TechnicalProcessingQueryError) as missing_outcome:
        GetStageOutcomeUseCase(session_factory=session_factory).execute(
            GetStageOutcomeRequest(stage_outcome_id=uuid.uuid4())
        )
    assert missing_outcome.value.stage == "not_found"

    assert _preserved_counts(session_factory, run_id) == before


def test_stage_outcome_recordings_cover_file_record_validation_unit_and_run(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    with session_factory() as session:
        source_file = session.scalars(
            select(SourceFile).where(SourceFile.snapshot_id == seeded_context.snapshot_id).limit(1)
        ).one()
        raw_record = session.scalars(
            select(RawSourceRecord)
            .where(RawSourceRecord.snapshot_id == seeded_context.snapshot_id)
            .limit(1)
        ).one()
        validation = session.scalars(
            select(ValidationResult)
            .where(
                ValidationResult.run_id == seeded_context.ingestion_run_id,
                ValidationResult.snapshot_id == seeded_context.snapshot_id,
            )
            .limit(1)
        ).one()
        unit = session.scalars(
            select(ComparisonUnit).where(ComparisonUnit.matching_run_id == run_id).limit(1)
        ).one()
        run = session.get(MatchingRun, run_id)
        assert run is not None
        file_id = source_file.file_id
        raw_id = raw_record.record_id
        validation_id = validation.result_id
        unit_id = unit.comparison_unit_id

    cases = (
        (StageName.INGESTION_AND_VALIDATION, TechnicalScopeKind.SOURCE_FILE, file_id),
        (StageName.INGESTION_AND_VALIDATION, TechnicalScopeKind.RAW_SOURCE_RECORD, raw_id),
        (
            StageName.CANONICAL_PROCESSING,
            TechnicalScopeKind.VALIDATION_RESULT,
            validation_id,
        ),
        (
            StageName.COMPARISON_UNIT_PREPARATION,
            TechnicalScopeKind.COMPARISON_UNIT,
            unit_id,
        ),
        (StageName.MATCHING_EVALUATION, TechnicalScopeKind.COMPARISON_UNIT, unit_id),
        (StageName.RUN_COMPLETION, TechnicalScopeKind.RECONCILIATION_RUN, run_id),
    )
    recorded_ids = set()
    for stage, subject_kind, subject_id in cases:
        recorded = _record_outcome(
            session_factory,
            run_id=run_id,
            stage=stage,
            subject_kind=subject_kind,
            subject_id=subject_id,
        )
        recorded_ids.add(recorded.outcome.stage_outcome_id)

    assert len(recorded_ids) == len(cases)
    with session_factory() as session:
        stored = list(
            session.scalars(
                select(RunStageOutcome).where(RunStageOutcome.matching_run_id == run_id)
            ).all()
        )
        target_ids = {row.subject_target_id for row in stored}
        target_kinds = set(
            session.scalars(
                select(ReferenceTarget.target_kind).where(ReferenceTarget.target_id.in_(target_ids))
            ).all()
        )
    assert target_kinds == {
        "source_file",
        "raw_source_record",
        "validation_result",
        "comparison_unit",
        "reconciliation_run",
    }


def test_invalid_stage_scope_and_cross_run_subject_are_rejected(
    session_factory, seeded_context, other_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    with session_factory() as session:
        source_file = session.scalars(
            select(SourceFile).where(SourceFile.snapshot_id == seeded_context.snapshot_id).limit(1)
        ).one()
        source_file_id = source_file.file_id
        source_file_run = session.get(MatchingRun, run_id)
        assert source_file_run is not None

    with pytest.raises(RecordStageOutcomeError) as incompatible:
        _record_outcome(
            session_factory,
            run_id=run_id,
            stage=StageName.MATCHING_EVALUATION,
            subject_kind=TechnicalScopeKind.SOURCE_FILE,
            subject_id=source_file_id,
        )
    assert incompatible.value.stage == "integrity"

    with pytest.raises(RecordTechnicalConditionError) as cross_run:
        _record_condition(
            session_factory,
            run_id=run_id,
            subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
            subject_id=_canonical_record_id(other_context),
            condition_code="cross_run",
        )
    assert cross_run.value.stage == "integrity"

    with pytest.raises(RecordStageOutcomeError) as missing_run:
        _record_outcome(
            session_factory,
            run_id=uuid.uuid4(),
            stage=StageName.RUN_COMPLETION,
            subject_kind=TechnicalScopeKind.RECONCILIATION_RUN,
            subject_id=uuid.uuid4(),
        )
    assert missing_run.value.stage == "subject_state"

    with pytest.raises(RecordTechnicalConditionError) as invalid_pairing:
        _record_condition(
            session_factory,
            run_id=run_id,
            subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
            subject_id=_canonical_record_id(seeded_context),
            condition_code="code",
            unresolved_marker="marker",
        )
    assert invalid_pairing.value.stage == "integrity"


def test_concurrent_recording_serializes_the_same_run_and_subject(
    session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    canonical_id = _canonical_record_id(seeded_context)
    barrier = threading.Barrier(2)

    def outcome_worker(_):
        barrier.wait()
        return _record_outcome(
            session_factory,
            run_id=run_id,
            subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
            subject_id=canonical_id,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(outcome_worker, range(2)))
    assert sorted(result.reused_existing for result in results) == [False, True]
    assert results[0].outcome.stage_outcome_id == results[1].outcome.stage_outcome_id

    condition_id = uuid.uuid4()
    barrier = threading.Barrier(2)

    def condition_worker(_):
        barrier.wait()
        return _record_condition(
            session_factory,
            run_id=run_id,
            subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
            subject_id=canonical_id,
            condition_code="unmappable_record",
            condition_id=condition_id,
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        condition_results = list(pool.map(condition_worker, range(2)))
    assert sorted(result.reused_existing for result in condition_results) == [False, True]
    assert (
        condition_results[0].condition.condition_id
        == condition_results[1].condition.condition_id
        == condition_id
    )
    with session_factory() as session:
        outcome_count = session.scalar(
            select(func.count())
            .select_from(RunStageOutcome)
            .where(RunStageOutcome.matching_run_id == run_id)
        )
        condition_count = session.scalar(
            select(func.count())
            .select_from(TechnicalProcessingCondition)
            .where(
                TechnicalProcessingCondition.matching_run_id == run_id,
                TechnicalProcessingCondition.condition_id == condition_id,
            )
        )
    assert outcome_count == 1
    assert condition_count == 1


def test_database_guards_reject_update_delete_and_truncate(
    migrated_engine, session_factory, seeded_context
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    canonical_id = _canonical_record_id(seeded_context)
    stage_outcome = _record_outcome(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
    ).outcome
    condition = _record_condition(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
        condition_code="unmappable_record",
    ).condition

    def _rejected(statement: str, params: dict[str, object] | None = None) -> None:
        with pytest.raises(DBAPIError, match="append-only|cannot be"):
            with migrated_engine.begin() as connection:
                connection.execute(text(statement), params or {})

    _rejected(
        "UPDATE run_stage_outcome SET processing_outcome = 'rejected' "
        "WHERE stage_outcome_id = :id",
        {"id": stage_outcome.stage_outcome_id},
    )
    _rejected(
        "DELETE FROM run_stage_outcome WHERE stage_outcome_id = :id",
        {"id": stage_outcome.stage_outcome_id},
    )
    _rejected("TRUNCATE TABLE run_stage_outcome CASCADE")
    _rejected(
        "UPDATE technical_processing_condition SET condition_code = 'changed' "
        "WHERE condition_id = :id",
        {"id": condition.condition_id},
    )
    _rejected(
        "DELETE FROM technical_processing_condition WHERE condition_id = :id",
        {"id": condition.condition_id},
    )
    _rejected("TRUNCATE TABLE technical_processing_condition CASCADE")
    _rejected("TRUNCATE TABLE run_stage_outcome, technical_processing_condition CASCADE")

    with session_factory() as session:
        assert session.get(RunStageOutcome, stage_outcome.stage_outcome_id) is not None
        assert session.get(TechnicalProcessingCondition, condition.condition_id) is not None


def test_downgrade_reupgrade_preserves_existing_records(
    migrated_engine,
    prepared_database: DatabaseSettings,
    session_factory,
    seeded_context,
) -> None:
    run_id = _start_and_execute(session_factory, seeded_context)
    canonical_id = _canonical_record_id(seeded_context)
    _record_outcome(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
    )
    _record_condition(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
        condition_code="unmappable_record",
    )
    before = _preserved_counts(session_factory, run_id)

    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    try:
        command.downgrade(config, "20261230_0009")
        tables = set(inspect(migrated_engine).get_table_names())
        assert "run_stage_outcome" not in tables
        assert "technical_processing_condition" not in tables
        assert _preserved_counts(session_factory, run_id) == before
    finally:
        command.upgrade(config, "head")

    tables = set(inspect(migrated_engine).get_table_names())
    assert "run_stage_outcome" in tables
    assert "technical_processing_condition" in tables
    assert _preserved_counts(session_factory, run_id) == before
    with session_factory() as session:
        assert (
            session.scalar(
                select(func.count())
                .select_from(RunStageOutcome)
                .where(RunStageOutcome.matching_run_id == run_id)
            )
            == 0
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(TechnicalProcessingCondition)
                .where(TechnicalProcessingCondition.matching_run_id == run_id)
            )
            == 0
        )
    rerun = _record_outcome(
        session_factory,
        run_id=run_id,
        subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
        subject_id=canonical_id,
    )
    assert rerun.reused_existing is False
