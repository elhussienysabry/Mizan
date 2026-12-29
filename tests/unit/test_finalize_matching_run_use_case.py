"""Focused unit tests for the matching run finalization use case."""

from __future__ import annotations

import dataclasses
import importlib
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from mizan.application.use_cases import (
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
    MatchingRunFinalizationError,
    MatchingRunFinalizationResult,
    finalize_matching_run,
)
from mizan.infrastructure.database.repositories.matching import (
    FinalizedMatchingRunRecord,
    MatchingIntegrityError,
    MatchingRunStateError,
)

pytestmark = pytest.mark.unit

use_case_module = importlib.import_module("mizan.application.use_cases.finalize_matching_run")

NOW = datetime(2026, 8, 1, 12, 30, tzinfo=UTC)
RUN_ID = uuid.UUID(int=200)
OUTCOME_ID = uuid.UUID(int=300)


class _FakeMatchingRepository:
    """Capture finalization calls and return one configured record."""

    def __init__(
        self,
        *,
        record: FinalizedMatchingRunRecord | None = None,
        finalize_error: Exception | None = None,
    ) -> None:
        self.record = record
        self._finalize_error = finalize_error
        self.received_factory: Any = None
        self.calls: list[tuple[uuid.UUID, datetime, str | None]] = []

    def __call__(self, session_factory: Any) -> _FakeMatchingRepository:
        self.received_factory = session_factory
        return self

    def finalize_run(
        self,
        matching_run_id: uuid.UUID,
        *,
        finalized_at: datetime,
        execution_failure: str | None = None,
    ) -> FinalizedMatchingRunRecord:
        self.calls.append((matching_run_id, finalized_at, execution_failure))
        if self._finalize_error is not None:
            raise self._finalize_error
        assert self.record is not None
        return self.record


def _record(*, run_status: str = "COMPLETED") -> FinalizedMatchingRunRecord:
    return FinalizedMatchingRunRecord(
        matching_run_id=RUN_ID,
        run_status=run_status,
        finalized_at=NOW,
        limitation_context=None,
        outcome_ids=(OUTCOME_ID,),
        total_units=1,
        eligible_units=1,
        undetermined_units=0,
        engine_evaluated_eligible_units=1,
        caller_declared_outcomes=0,
    )


def _install(
    monkeypatch: pytest.MonkeyPatch,
    repository: _FakeMatchingRepository,
) -> _FakeMatchingRepository:
    monkeypatch.setattr(use_case_module, "MatchingRepository", repository)
    return repository


def test_valid_request_returns_stored_finalization_facts(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))
    factory = object()

    result = FinalizeMatchingRunUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=lambda: NOW,
    ).execute(FinalizeMatchingRunRequest(matching_run_id=RUN_ID))

    assert repository.received_factory is factory
    assert repository.calls == [(RUN_ID, NOW, None)]
    assert result == MatchingRunFinalizationResult(
        matching_run_id=RUN_ID,
        run_status="COMPLETED",
        finalized_at=NOW,
        limitation_context=None,
        outcome_ids=(OUTCOME_ID,),
        total_units=1,
        eligible_units=1,
        undetermined_units=0,
        engine_evaluated_eligible_units=1,
        caller_declared_outcomes=0,
    )
    assert result.evaluated_coverage_complete is True


def test_execution_failure_is_passed_to_persistence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(
        monkeypatch,
        _FakeMatchingRepository(record=_record(run_status="FAILED")),
    )

    FinalizeMatchingRunUseCase(
        session_factory=object(),  # type: ignore[arg-type]
        clock=lambda: NOW,
    ).execute(
        FinalizeMatchingRunRequest(
            matching_run_id=RUN_ID,
            execution_failure="unit preparation failed",
        )
    )

    assert repository.calls == [(RUN_ID, NOW, "unit preparation failed")]


def test_request_contract_has_only_run_and_failure_fields() -> None:
    fields = {field.name for field in dataclasses.fields(FinalizeMatchingRunRequest)}
    assert fields == {"matching_run_id", "execution_failure"}
    assert "run_status" not in fields
    assert "limitation_context" not in fields
    result_fields = {field.name for field in dataclasses.fields(MatchingRunFinalizationResult)}
    assert result_fields == {
        "matching_run_id",
        "run_status",
        "finalized_at",
        "limitation_context",
        "outcome_ids",
        "total_units",
        "eligible_units",
        "undetermined_units",
        "engine_evaluated_eligible_units",
        "caller_declared_outcomes",
    }


def test_wrong_request_type_is_rejected_before_database_access(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(session_factory=object()).execute(object())  # type: ignore[arg-type]

    assert excinfo.value.stage == "request_validation"
    assert repository.calls == []


@pytest.mark.parametrize("bad_value", ["not-a-uuid", 123, None])
def test_invalid_matching_run_id_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    bad_value: object,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))
    request = FinalizeMatchingRunRequest(matching_run_id=RUN_ID)
    object.__setattr__(request, "matching_run_id", bad_value)

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert repository.calls == []


@pytest.mark.parametrize("bad_value", [123, b"bytes", ["failure"]])
def test_invalid_execution_failure_type_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    bad_value: object,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))
    request = FinalizeMatchingRunRequest(matching_run_id=RUN_ID)
    object.__setattr__(request, "execution_failure", bad_value)

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.matching_run_id == RUN_ID
    assert repository.calls == []


def test_blank_execution_failure_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(session_factory=object()).execute(
            FinalizeMatchingRunRequest(matching_run_id=RUN_ID, execution_failure="   ")
        )

    assert excinfo.value.stage == "request_validation"
    assert repository.calls == []


def test_clock_returning_naive_datetime_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: datetime(2026, 8, 1),
        ).execute(FinalizeMatchingRunRequest(matching_run_id=RUN_ID))

    assert excinfo.value.stage == "request_validation"
    assert repository.calls == []


def test_clock_returning_non_datetime_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: "2026-08-01",  # type: ignore[return-value]
        ).execute(FinalizeMatchingRunRequest(matching_run_id=RUN_ID))

    assert excinfo.value.stage == "request_validation"
    assert repository.calls == []


def test_run_state_error_is_reported_as_run_state_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(
        monkeypatch,
        _FakeMatchingRepository(
            finalize_error=MatchingRunStateError("matching run is not RUNNING")
        ),
    )

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: NOW,
        ).execute(FinalizeMatchingRunRequest(matching_run_id=RUN_ID))

    assert excinfo.value.stage == "run_state"
    assert "not RUNNING" in str(excinfo.value)
    assert isinstance(excinfo.value.__cause__, MatchingRunStateError)


def test_integrity_error_is_reported_as_finalization_stage(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(
        monkeypatch,
        _FakeMatchingRepository(finalize_error=MatchingIntegrityError("missing evidence packet")),
    )

    with pytest.raises(MatchingRunFinalizationError) as excinfo:
        FinalizeMatchingRunUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: NOW,
        ).execute(FinalizeMatchingRunRequest(matching_run_id=RUN_ID))

    assert excinfo.value.stage == "finalization"
    assert "missing evidence packet" in str(excinfo.value)


def test_wrapper_uses_application_defaults(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(record=_record()))

    result = finalize_matching_run(
        FinalizeMatchingRunRequest(matching_run_id=RUN_ID),
        session_factory=object(),  # type: ignore[arg-type]
        clock=lambda: NOW,
    )

    assert repository.calls == [(RUN_ID, NOW, None)]
    assert result.matching_run_id == RUN_ID
