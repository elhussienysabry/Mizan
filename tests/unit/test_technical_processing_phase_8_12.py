"""Unit tests for technical processing contracts and phase 8.12 validation."""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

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
from mizan.domain.technical_processing.contracts import (
    STAGE_SCOPE_KINDS,
    ProcessingOutcome,
    StageName,
    StageProcessingOutcome,
    TechnicalProcessingCondition,
    TechnicalProcessingContractError,
    TechnicalScopeKind,
)
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.models import technical_processing as technical_models
from mizan.infrastructure.database.repositories.technical_processing import (
    TechnicalProcessingRepository,
)

pytestmark = pytest.mark.unit

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=UTC)


def _stage_outcome(**overrides: object) -> StageProcessingOutcome:
    values: dict[str, object] = {
        "stage_outcome_id": uuid.uuid4(),
        "matching_run_id": uuid.uuid4(),
        "stage_name": StageName.CANONICAL_PROCESSING,
        "subject_target_id": uuid.uuid4(),
        "processing_outcome": ProcessingOutcome.PROCESSED,
        "reason_code": None,
        "unresolved_marker": None,
        "recorded_at": NOW,
    }
    values.update(overrides)
    return StageProcessingOutcome(**values)  # type: ignore[arg-type]


def _condition(**overrides: object) -> TechnicalProcessingCondition:
    values: dict[str, object] = {
        "condition_id": uuid.uuid4(),
        "matching_run_id": uuid.uuid4(),
        "subject_target_id": uuid.uuid4(),
        "scope_kind": TechnicalScopeKind.CANONICAL_RECORD,
        "condition_code": "unmappable_record",
        "unresolved_marker": None,
        "recorded_at": NOW,
    }
    values.update(overrides)
    return TechnicalProcessingCondition(**values)  # type: ignore[arg-type]


def test_model_vocabularies_match_domain_contracts() -> None:
    assert technical_models.STAGE_NAMES == tuple(stage.value for stage in StageName)
    assert technical_models.PROCESSING_OUTCOMES == tuple(
        outcome.value for outcome in ProcessingOutcome
    )
    assert technical_models.TECHNICAL_SCOPE_KINDS == tuple(
        kind.value for kind in TechnicalScopeKind
    )


def test_stage_outcome_validates_outcomes_reasons_and_time() -> None:
    assert _stage_outcome().processing_outcome is ProcessingOutcome.PROCESSED
    rejected = _stage_outcome(
        processing_outcome=ProcessingOutcome.REJECTED,
        reason_code="invalid_record",
    )
    assert rejected.reason_code == "invalid_record"
    limited = _stage_outcome(
        processing_outcome=ProcessingOutcome.LIMITED_NOT_EXECUTED,
        unresolved_marker="scope_evidence_missing",
    )
    assert limited.unresolved_marker == "scope_evidence_missing"

    with pytest.raises(TechnicalProcessingContractError, match="require a reason"):
        _stage_outcome(processing_outcome=ProcessingOutcome.REJECTED)
    with pytest.raises(TechnicalProcessingContractError, match="not both"):
        _stage_outcome(
            processing_outcome=ProcessingOutcome.REJECTED,
            reason_code="x",
            unresolved_marker="y",
        )
    with pytest.raises(TechnicalProcessingContractError, match="time zone"):
        _stage_outcome(recorded_at=datetime(2026, 12, 31, 12, 0))
    with pytest.raises(TechnicalProcessingContractError, match="unsupported stage name"):
        _stage_outcome(stage_name="invented")
    with pytest.raises(TechnicalProcessingContractError, match="must be a UUID"):
        _stage_outcome(stage_outcome_id="bad")


def test_technical_condition_requires_exactly_one_code_or_marker() -> None:
    assert _condition().condition_code == "unmappable_record"
    unresolved = _condition(
        condition_code=None,
        unresolved_marker="source_contract_unavailable",
    )
    assert unresolved.condition_code is None

    with pytest.raises(TechnicalProcessingContractError, match="exactly one"):
        _condition(condition_code=None, unresolved_marker=None)
    with pytest.raises(TechnicalProcessingContractError, match="exactly one"):
        _condition(condition_code="code", unresolved_marker="marker")
    with pytest.raises(TechnicalProcessingContractError, match="must not be blank"):
        _condition(condition_code="   ")
    with pytest.raises(TechnicalProcessingContractError, match="time zone"):
        _condition(recorded_at=datetime(2026, 12, 31, 12, 0))


def test_stage_scope_compatibility_is_explicit() -> None:
    assert TechnicalScopeKind.CANONICAL_RECORD in STAGE_SCOPE_KINDS[StageName.CANONICAL_PROCESSING]
    assert TechnicalScopeKind.SOURCE_FILE not in STAGE_SCOPE_KINDS[StageName.MATCHING_EVALUATION]
    assert set(STAGE_SCOPE_KINDS[StageName.RUN_COMPLETION]) == {
        TechnicalScopeKind.RECONCILIATION_RUN
    }


def test_model_columns_keep_technical_path_separate() -> None:
    assert [field.name for field in dataclasses.fields(StageProcessingOutcome)] == [
        "stage_outcome_id",
        "matching_run_id",
        "stage_name",
        "subject_target_id",
        "processing_outcome",
        "reason_code",
        "unresolved_marker",
        "recorded_at",
    ]
    assert [field.name for field in dataclasses.fields(TechnicalProcessingCondition)] == [
        "condition_id",
        "matching_run_id",
        "subject_target_id",
        "scope_kind",
        "condition_code",
        "unresolved_marker",
        "recorded_at",
    ]
    assert set(Base.metadata.tables["run_stage_outcome"].columns.keys()) == {
        "stage_outcome_id",
        "matching_run_id",
        "stage_name",
        "subject_target_id",
        "processing_outcome",
        "reason_code",
        "unresolved_marker",
        "recorded_at",
    }
    assert set(Base.metadata.tables["technical_processing_condition"].columns.keys()) == {
        "condition_id",
        "matching_run_id",
        "subject_target_id",
        "scope_kind",
        "condition_code",
        "unresolved_marker",
        "recorded_at",
    }
    for table_name in ("run_stage_outcome", "technical_processing_condition"):
        columns = set(Base.metadata.tables[table_name].columns.keys())
        for forbidden in (
            "boundary",
            "disposition",
            "financial",
            "exception",
            "severity",
            "priority",
            "root_cause",
            "owner",
            "assignee",
            "sla",
            "closure",
            "adjustment",
            "loss",
        ):
            assert not any(forbidden in column for column in columns), (table_name, forbidden)


def test_repository_surface_is_append_only() -> None:
    public = {name for name in dir(TechnicalProcessingRepository) if not name.startswith("_")}
    assert public == {
        "record_stage_outcome",
        "record_technical_condition",
        "get_stage_outcome",
        "list_stage_outcomes",
        "get_technical_condition",
        "list_technical_conditions",
    }


def test_record_stage_outcome_use_case_validates_request_without_database() -> None:
    with pytest.raises(RecordStageOutcomeError) as error:
        RecordStageOutcomeUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(RecordStageOutcomeError) as error:
        RecordStageOutcomeUseCase().execute(
            RecordStageOutcomeRequest(
                matching_run_id="bad",  # type: ignore[arg-type]
                stage_name=StageName.RUN_COMPLETION,
                subject_kind=TechnicalScopeKind.RECONCILIATION_RUN,
                subject_id=uuid.uuid4(),
                processing_outcome=ProcessingOutcome.PROCESSED,
            )
        )
    assert error.value.stage == "request_validation"
    with pytest.raises(RecordStageOutcomeError) as error:
        RecordStageOutcomeUseCase(
            session_factory=SimpleNamespace(),  # type: ignore[arg-type]
            clock=lambda: datetime(2026, 12, 31, 12, 0),
        ).execute(
            RecordStageOutcomeRequest(
                matching_run_id=uuid.uuid4(),
                stage_name=StageName.RUN_COMPLETION,
                subject_kind=TechnicalScopeKind.RECONCILIATION_RUN,
                subject_id=uuid.uuid4(),
                processing_outcome=ProcessingOutcome.PROCESSED,
            )
        )
    assert error.value.stage == "request_validation"
    assert "timezone-aware" in str(error.value)


def test_record_technical_condition_use_case_validates_request_without_database() -> None:
    with pytest.raises(RecordTechnicalConditionError) as error:
        RecordTechnicalConditionUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(RecordTechnicalConditionError) as error:
        RecordTechnicalConditionUseCase().execute(
            RecordTechnicalConditionRequest(
                matching_run_id=uuid.uuid4(),
                subject_kind="invented",  # type: ignore[arg-type]
                subject_id=uuid.uuid4(),
                condition_code="x",
            )
        )
    assert error.value.stage == "request_validation"
    with pytest.raises(RecordTechnicalConditionError) as error:
        RecordTechnicalConditionUseCase(
            session_factory=SimpleNamespace(),  # type: ignore[arg-type]
            clock=lambda: NOW,
            id_factory=lambda: "bad",  # type: ignore[arg-type,return-value]
        ).execute(
            RecordTechnicalConditionRequest(
                matching_run_id=uuid.uuid4(),
                subject_kind=TechnicalScopeKind.CANONICAL_RECORD,
                subject_id=uuid.uuid4(),
                condition_code="x",
            )
        )
    assert error.value.stage == "request_validation"
    assert "id_factory" in str(error.value)


def test_query_use_cases_validate_requests_without_database() -> None:
    with pytest.raises(TechnicalProcessingQueryError) as error:
        GetStageOutcomeUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(TechnicalProcessingQueryError, match="stage_outcome_id"):
        GetStageOutcomeUseCase().execute(
            GetStageOutcomeRequest(stage_outcome_id="bad")  # type: ignore[arg-type]
        )
    with pytest.raises(TechnicalProcessingQueryError) as error:
        GetTechnicalConditionUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(TechnicalProcessingQueryError, match="condition_id"):
        GetTechnicalConditionUseCase().execute(
            GetTechnicalConditionRequest(condition_id="bad")  # type: ignore[arg-type]
        )
    with pytest.raises(TechnicalProcessingQueryError) as error:
        ListStageOutcomesUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(TechnicalProcessingQueryError, match="matching_run_id"):
        ListStageOutcomesUseCase().execute(
            ListStageOutcomesRequest(matching_run_id="bad")  # type: ignore[arg-type]
        )
    with pytest.raises(TechnicalProcessingQueryError) as error:
        ListTechnicalConditionsUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(TechnicalProcessingQueryError, match="scope_kind"):
        ListTechnicalConditionsUseCase().execute(
            ListTechnicalConditionsRequest(scope_kind="invented")  # type: ignore[arg-type]
        )
