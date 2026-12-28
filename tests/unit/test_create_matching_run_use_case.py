"""Focused unit tests for matching run creation with in-memory fakes."""

from __future__ import annotations

import importlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from mizan.application.use_cases import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
    MatchingRunCreationError,
)
from mizan.domain.matching.contracts import MatchingRunContext, ReconciliationBoundary
from mizan.infrastructure.database.repositories.matching import (
    MatchingRunRecord,
    MatchingRunStateError,
)

pytestmark = pytest.mark.unit

use_case_module = importlib.import_module("mizan.application.use_cases.create_matching_run")

START = datetime(2026, 3, 1, tzinfo=UTC)


class _Clock:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> datetime:
        self.calls += 1
        return START + timedelta(minutes=self.calls)


class _FakeMatchingRepository:
    """Record create_run calls and answer with a stored-run view."""

    def __init__(self, *, error: Exception | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._error = error

    def create_run(self, **kwargs: Any) -> MatchingRunRecord:
        self.calls.append(kwargs)
        if self._error is not None:
            raise self._error
        return MatchingRunRecord(
            matching_run_id=uuid.uuid4(),
            snapshot_id=kwargs["snapshot_id"],
            ingestion_run_id=kwargs["ingestion_run_id"],
            canonicalization_run_id=kwargs["canonicalization_run_id"],
            rule_version_id=kwargs["rule_version_id"],
            rule_version_label="matching-rules-1",
            rule_version_provisional_label="matching rules provisional under OQ-004",
            declared_boundaries=tuple(boundary.value for boundary in kwargs["boundaries"]),
            run_status="RUNNING",
            started_at=kwargs["started_at"],
            finalized_at=None,
        )


def _request(**overrides: Any) -> CreateMatchingRunRequest:
    values: dict[str, Any] = {
        "snapshot_id": uuid.uuid4(),
        "ingestion_run_id": uuid.uuid4(),
        "canonicalization_run_id": uuid.uuid4(),
        "rule_version_id": uuid.uuid4(),
        "boundaries": (ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    }
    values.update(overrides)
    return CreateMatchingRunRequest(**values)


def _install(monkeypatch: pytest.MonkeyPatch, repository: _FakeMatchingRepository) -> None:
    monkeypatch.setattr(use_case_module, "MatchingRepository", lambda received: repository)


def test_use_case_creates_one_running_run_from_the_declared_context(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _FakeMatchingRepository()
    _install(monkeypatch, repository)
    clock = _Clock()
    request = _request(
        boundaries=(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
        )
    )

    result = CreateMatchingRunUseCase(session_factory=object(), clock=clock).execute(request)  # type: ignore[arg-type]

    assert len(repository.calls) == 1
    call = repository.calls[0]
    assert call["snapshot_id"] == request.snapshot_id
    assert call["ingestion_run_id"] == request.ingestion_run_id
    assert call["canonicalization_run_id"] == request.canonicalization_run_id
    assert call["rule_version_id"] == request.rule_version_id
    assert call["boundaries"] == request.boundaries
    assert call["started_at"] == START + timedelta(minutes=1)
    assert clock.calls == 1

    assert result.run_status == "RUNNING"
    assert result.finalized_at is None
    assert result.boundaries == request.boundaries
    assert result.rule_version_label == "matching-rules-1"
    assert result.canonicalization_run_id == request.canonicalization_run_id
    assert result.ingestion_run_id == request.ingestion_run_id
    assert result.snapshot_id == request.snapshot_id


def test_result_context_is_a_domain_matching_run_context(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, _FakeMatchingRepository())

    result = CreateMatchingRunUseCase(session_factory=object()).execute(_request())  # type: ignore[arg-type]

    context = result.context
    assert isinstance(context, MatchingRunContext)
    assert context.run_id == result.matching_run_id
    assert context.snapshot_id == result.snapshot_id
    assert context.rule_version_id == result.rule_version_id
    assert context.boundaries == result.boundaries
    assert context.unresolved_parameters


def test_repeated_execution_creates_separate_runs(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _FakeMatchingRepository()
    _install(monkeypatch, repository)
    use_case = CreateMatchingRunUseCase(session_factory=object())  # type: ignore[arg-type]
    request = _request()

    first = use_case.execute(request)
    second = use_case.execute(request)

    assert len(repository.calls) == 2
    assert first.matching_run_id != second.matching_run_id
    assert first.started_at != second.started_at


@pytest.mark.parametrize(
    "boundaries",
    [
        (),
        (ReconciliationBoundary.ORDERS_TO_PAYMENTS, ReconciliationBoundary.ORDERS_TO_PAYMENTS),
        ("orders_to_invoices",),
    ],
)
def test_invalid_boundary_declarations_are_rejected_before_persistence(
    monkeypatch: pytest.MonkeyPatch,
    boundaries: tuple[Any, ...],
) -> None:
    repository = _FakeMatchingRepository()
    _install(monkeypatch, repository)

    with pytest.raises(MatchingRunCreationError) as excinfo:
        CreateMatchingRunUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            _request(boundaries=boundaries)
        )

    assert excinfo.value.stage == "boundary_validation"
    assert repository.calls == []


def test_boundary_strings_are_normalized_to_domain_values(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _FakeMatchingRepository()
    _install(monkeypatch, repository)

    result = CreateMatchingRunUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
        _request(boundaries=("gateway_settlements_to_bank_transactions",))
    )

    assert result.boundaries == (ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,)
    assert repository.calls[0]["boundaries"] == result.boundaries


def test_unusable_context_is_reported_at_context_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(
        monkeypatch,
        _FakeMatchingRepository(error=MatchingRunStateError("canonicalization run is RUNNING")),
    )

    with pytest.raises(MatchingRunCreationError) as excinfo:
        CreateMatchingRunUseCase(session_factory=object()).execute(_request())  # type: ignore[arg-type]

    assert excinfo.value.stage == "context_resolution"
    assert "RUNNING" in str(excinfo.value)


def test_unexpected_storage_failure_is_reported_at_run_creation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _install(monkeypatch, _FakeMatchingRepository(error=RuntimeError("connection lost")))

    with pytest.raises(MatchingRunCreationError) as excinfo:
        CreateMatchingRunUseCase(session_factory=object()).execute(_request())  # type: ignore[arg-type]

    assert excinfo.value.stage == "run_creation"


def test_database_initialization_failure_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    def _raise() -> Any:
        raise RuntimeError("settings missing")

    monkeypatch.setattr(use_case_module, "get_session_factory", _raise)

    with pytest.raises(MatchingRunCreationError) as excinfo:
        CreateMatchingRunUseCase().execute(_request())

    assert excinfo.value.stage == "database_initialization"
