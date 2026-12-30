"""Unit tests for Phase 8.10 status-agnostic exception contracts and validation."""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest

import mizan.application.use_cases as application_use_cases
from mizan.application.use_cases import (
    CreateFinancialExceptionError,
    CreateFinancialExceptionRequest,
    CreateFinancialExceptionUseCase,
    FinancialExceptionQueryError,
    GetFinancialExceptionRequest,
    GetFinancialExceptionUseCase,
    ListFinancialExceptionsRequest,
    ListFinancialExceptionsResult,
    ListFinancialExceptionsUseCase,
)
from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    UNRESOLVED_MISSING_COUNTERPART,
    FinancialConditionCategory,
)
from mizan.domain.exception_management import contracts as exception_contracts
from mizan.domain.exception_management.contracts import (
    EXCEPTION_HISTORY_EVENT_KINDS,
    ExceptionContractError,
    ExceptionHistoryEvent,
    ExceptionHistoryEventKind,
    ExceptionRecord,
)
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.models import exception_management as exception_models
from mizan.infrastructure.database.repositories.exception_management import (
    FinancialExceptionIntegrityError,
    FinancialExceptionRepository,
    _validate_condition_marker,
)

pytestmark = pytest.mark.unit

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


def _record(
    *,
    exception_id: uuid.UUID | None = None,
    category: FinancialConditionCategory = FinancialConditionCategory.AMOUNT_DIFFERENCE,
    unresolved_marker: str | None = None,
    created_at: datetime = NOW,
) -> ExceptionRecord:
    return ExceptionRecord(
        exception_id=exception_id or uuid.uuid4(),
        matching_run_id=uuid.uuid4(),
        condition_id=uuid.uuid4(),
        boundary_outcome_id=uuid.uuid4(),
        evidence_packet_id=uuid.uuid4(),
        condition_category=category,
        unresolved_marker=unresolved_marker,
        created_at=created_at,
    )


def _event(
    *,
    kind: ExceptionHistoryEventKind = ExceptionHistoryEventKind.CREATED,
    recorded_at: datetime = NOW,
) -> ExceptionHistoryEvent:
    return ExceptionHistoryEvent(
        history_event_id=uuid.uuid4(),
        matching_run_id=uuid.uuid4(),
        exception_id=uuid.uuid4(),
        event_kind=kind,
        recorded_at=recorded_at,
    )


def test_history_vocabulary_is_creation_only_and_workflow_is_removed() -> None:
    assert tuple(kind.value for kind in ExceptionHistoryEventKind) == ("created",)
    assert EXCEPTION_HISTORY_EVENT_KINDS == ("created",)
    with pytest.raises(ValueError):
        ExceptionHistoryEventKind("review_started")

    for removed in (
        "ExceptionLifecycleState",
        "ExceptionLifecycleEventKind",
        "EXCEPTION_LIFECYCLE_TRANSITIONS",
        "EXCEPTION_EVENT_SEQUENCES",
        "lifecycle_event_for_transition",
    ):
        assert not hasattr(exception_contracts, removed)
    for removed in (
        "TransitionFinancialExceptionError",
        "TransitionFinancialExceptionRequest",
        "TransitionFinancialExceptionResult",
        "TransitionFinancialExceptionUseCase",
        "transition_financial_exception",
    ):
        assert not hasattr(application_use_cases, removed)


def test_exception_record_accepts_supported_conditions_without_status() -> None:
    assert [field.name for field in dataclasses.fields(ExceptionRecord)] == [
        "exception_id",
        "matching_run_id",
        "condition_id",
        "boundary_outcome_id",
        "evidence_packet_id",
        "condition_category",
        "unresolved_marker",
        "created_at",
    ]
    assert _record().condition_category is FinancialConditionCategory.AMOUNT_DIFFERENCE
    assert (
        _record(
            category=FinancialConditionCategory.MISSING_COUNTERPART,
            unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
        ).unresolved_marker
        == UNRESOLVED_MISSING_COUNTERPART
    )
    assert (
        _record(
            category=FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
            unresolved_marker=UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
        ).unresolved_marker
        == UNRESOLVED_AMBIGUOUS_RELATIONSHIP
    )

    with pytest.raises(ExceptionContractError, match="unresolved classification marker"):
        _record(unresolved_marker="unexpected")
    with pytest.raises(ExceptionContractError, match="approved unresolved marker"):
        _record(category=FinancialConditionCategory.MISSING_COUNTERPART)
    with pytest.raises(ExceptionContractError, match="approved unresolved marker"):
        _record(
            category=FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
            unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
        )
    with pytest.raises(ExceptionContractError, match="time zone"):
        _record(created_at=datetime(2026, 12, 30, 12, 0))
    with pytest.raises(ExceptionContractError, match="must be a UUID"):
        ExceptionRecord(
            exception_id="not-a-uuid",  # type: ignore[arg-type]
            matching_run_id=uuid.uuid4(),
            condition_id=uuid.uuid4(),
            boundary_outcome_id=uuid.uuid4(),
            evidence_packet_id=uuid.uuid4(),
            condition_category=FinancialConditionCategory.AMOUNT_DIFFERENCE,
            unresolved_marker=None,
            created_at=NOW,
        )
    with pytest.raises(ExceptionContractError, match="unsupported condition category"):
        ExceptionRecord(
            exception_id=uuid.uuid4(),
            matching_run_id=uuid.uuid4(),
            condition_id=uuid.uuid4(),
            boundary_outcome_id=uuid.uuid4(),
            evidence_packet_id=uuid.uuid4(),
            condition_category="invented",  # type: ignore[arg-type]
            unresolved_marker=None,
            created_at=NOW,
        )


def test_exception_history_event_records_only_factual_creation() -> None:
    assert [field.name for field in dataclasses.fields(ExceptionHistoryEvent)] == [
        "history_event_id",
        "matching_run_id",
        "exception_id",
        "event_kind",
        "recorded_at",
    ]
    created = _event()
    assert created.event_kind is ExceptionHistoryEventKind.CREATED
    assert created.recorded_at == NOW

    with pytest.raises(ExceptionContractError, match="time zone"):
        _event(recorded_at=datetime(2026, 12, 30, 12, 0))
    with pytest.raises(ExceptionContractError, match="unsupported exception history event kind"):
        _event(kind="review_started")  # type: ignore[arg-type]
    with pytest.raises(ExceptionContractError, match="must be a UUID"):
        ExceptionHistoryEvent(
            history_event_id="bad",  # type: ignore[arg-type]
            matching_run_id=uuid.uuid4(),
            exception_id=uuid.uuid4(),
            event_kind=ExceptionHistoryEventKind.CREATED,
            recorded_at=NOW,
        )


def test_exception_model_vocabularies_columns_and_boundaries() -> None:
    assert exception_models.EXCEPTION_HISTORY_EVENT_KINDS == tuple(
        kind.value for kind in ExceptionHistoryEventKind
    )
    assert not hasattr(exception_models, "EXCEPTION_LIFECYCLE_STATES")
    assert set(Base.metadata.tables["financial_exception"].columns.keys()) == {
        "exception_id",
        "matching_run_id",
        "condition_id",
        "boundary_outcome_id",
        "evidence_packet_id",
        "created_at",
    }
    assert set(Base.metadata.tables["financial_exception_history_event"].columns.keys()) == {
        "history_event_id",
        "matching_run_id",
        "exception_id",
        "event_kind",
        "recorded_at",
    }
    for table_name in ("financial_exception", "financial_exception_history_event"):
        columns = set(Base.metadata.tables[table_name].columns.keys())
        for forbidden in (
            "rank",
            "score",
            "confidence",
            "severity",
            "priority",
            "weight",
            "root_cause",
            "owner",
            "assignee",
            "sla",
            "closure",
            "approved",
            "adjustment",
            "taxonomy",
            "lifecycle",
            "status",
            "state",
            "sequence",
            "review",
            "resolution",
            "actor",
            "note",
            "finding",
        ):
            assert not any(forbidden in column for column in columns), (table_name, forbidden)


def test_exception_repository_surface_is_explicit() -> None:
    public = {name for name in dir(FinancialExceptionRepository) if not name.startswith("_")}
    assert public == {
        "create_exception",
        "get_exception",
        "list_exceptions",
        "list_history",
    }


def test_repository_guards_reject_invalid_markers() -> None:
    _validate_condition_marker(FinancialConditionCategory.AMOUNT_DIFFERENCE, None)
    _validate_condition_marker(
        FinancialConditionCategory.MISSING_COUNTERPART, UNRESOLVED_MISSING_COUNTERPART
    )
    _validate_condition_marker(
        FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
        UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    )
    with pytest.raises(FinancialExceptionIntegrityError, match="marker"):
        _validate_condition_marker(
            FinancialConditionCategory.AMOUNT_DIFFERENCE, UNRESOLVED_MISSING_COUNTERPART
        )
    with pytest.raises(FinancialExceptionIntegrityError, match="marker"):
        _validate_condition_marker(FinancialConditionCategory.MISSING_COUNTERPART, None)


def test_create_use_case_validates_request_clock_and_identity_without_database() -> None:
    with pytest.raises(CreateFinancialExceptionError) as error:
        CreateFinancialExceptionUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"

    with pytest.raises(CreateFinancialExceptionError) as error:
        CreateFinancialExceptionUseCase().execute(
            CreateFinancialExceptionRequest(condition_id="bad")  # type: ignore[arg-type]
        )
    assert error.value.stage == "request_validation"

    with pytest.raises(CreateFinancialExceptionError) as error:
        CreateFinancialExceptionUseCase(
            session_factory=SimpleNamespace(),  # type: ignore[arg-type]
            clock=lambda: datetime(2026, 12, 30, 12, 0),
        ).execute(CreateFinancialExceptionRequest(condition_id=uuid.uuid4()))
    assert error.value.stage == "request_validation"
    assert "timezone-aware" in str(error.value)

    with pytest.raises(CreateFinancialExceptionError) as error:
        CreateFinancialExceptionUseCase(
            session_factory=SimpleNamespace(),  # type: ignore[arg-type]
            clock=lambda: NOW,
            id_factory=lambda: "bad",  # type: ignore[arg-type,return-value]
        ).execute(CreateFinancialExceptionRequest(condition_id=uuid.uuid4()))
    assert error.value.stage == "request_validation"
    assert "id_factory" in str(error.value)


def test_query_use_cases_validate_requests_without_database() -> None:
    with pytest.raises(FinancialExceptionQueryError) as error:
        GetFinancialExceptionUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    with pytest.raises(FinancialExceptionQueryError, match="exception_id must be a UUID"):
        GetFinancialExceptionUseCase().execute(
            GetFinancialExceptionRequest(exception_id="bad")  # type: ignore[arg-type]
        )

    assert [field.name for field in dataclasses.fields(ListFinancialExceptionsRequest)] == [
        "matching_run_id",
        "condition_id",
        "boundary_outcome_id",
    ]
    with pytest.raises(FinancialExceptionQueryError) as error:
        ListFinancialExceptionsUseCase().execute(object())  # type: ignore[arg-type]
    assert error.value.stage == "request_validation"
    for field_name in ("matching_run_id", "condition_id", "boundary_outcome_id"):
        with pytest.raises(FinancialExceptionQueryError, match=field_name):
            ListFinancialExceptionsUseCase().execute(
                ListFinancialExceptionsRequest(**{field_name: "bad"})  # type: ignore[arg-type]
            )
    assert ListFinancialExceptionsResult(exceptions=()).summary == {"exceptions_total": 0}
