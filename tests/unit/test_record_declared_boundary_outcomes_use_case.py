"""Focused unit tests for caller-declared boundary outcome intake."""

from __future__ import annotations

import dataclasses
import importlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from mizan.application.use_cases import (
    BoundaryOutcomeRecordingError,
    BoundaryOutcomeRecordingResult,
    DeclaredBoundaryOutcome,
    DeclaredBoundaryOutcomeComposition,
    RecordDeclaredBoundaryOutcomesRequest,
    RecordDeclaredBoundaryOutcomesUseCase,
    RecordedBoundaryOutcome,
    RecordedBoundaryOutcomeComposition,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    ProvenanceSource,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRunRecord,
    RecordedBoundaryOutcomeRecord,
)

pytestmark = pytest.mark.unit

use_case_module = importlib.import_module(
    "mizan.application.use_cases.record_declared_boundary_outcomes"
)

START = datetime(2026, 7, 1, tzinfo=UTC)


class _Clock:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> datetime:
        self.calls += 1
        return START + timedelta(minutes=self.calls)


class _FakeMatchingRepository:
    """Answer run reads and record provenance-bearing outcome batches."""

    def __init__(self, *, run: MatchingRunRecord | None = None, error: Exception | None = None):
        self.calls: list[dict[str, Any]] = []
        self.run = run
        self._error = error
        self.received_factory: Any = None

    def __call__(self, session_factory: Any) -> _FakeMatchingRepository:
        self.received_factory = session_factory
        return self

    def get_run(self, matching_run_id: uuid.UUID) -> MatchingRunRecord | None:
        if self.run is not None and self.run.matching_run_id == matching_run_id:
            return self.run
        return None

    def record_declared_boundary_outcomes(
        self,
        outcomes: Any,
        *,
        recorded_at: datetime,
    ) -> tuple[RecordedBoundaryOutcomeRecord, ...]:
        batch = tuple(outcomes)
        self.calls.append({"outcomes": batch, "recorded_at": recorded_at})
        if self._error is not None:
            raise self._error
        records: list[RecordedBoundaryOutcomeRecord] = []
        for draft in batch:
            match_group_id = None
            candidate_set_id = None
            composition_member_record_ids: tuple[uuid.UUID, ...] = ()
            if draft.match_group is not None:
                match_group_id = draft.match_group.match_group_id
                composition_member_record_ids = draft.match_group.member_record_ids
            elif draft.candidate_set is not None:
                candidate_set_id = draft.candidate_set.candidate_set_id
                composition_member_record_ids = draft.candidate_set.member_record_ids
            records.append(
                RecordedBoundaryOutcomeRecord(
                    boundary_outcome_id=draft.boundary_outcome_id,
                    matching_run_id=draft.run_id,
                    comparison_unit_id=draft.comparison_unit_id,
                    boundary="orders_to_payments",
                    disposition=draft.disposition.value,
                    disposition_provenance=draft.disposition_provenance.value,
                    reason_code=draft.reason_code,
                    unresolved_marker=draft.unresolved_marker,
                    recorded_at=recorded_at,
                    match_group_id=match_group_id,
                    candidate_set_id=candidate_set_id,
                    composition_member_record_ids=composition_member_record_ids,
                )
            )
        return tuple(records)


def _run(matching_run_id: uuid.UUID, *, status: str = "RUNNING") -> MatchingRunRecord:
    return MatchingRunRecord(
        matching_run_id=matching_run_id,
        snapshot_id=uuid.uuid4(),
        ingestion_run_id=uuid.uuid4(),
        canonicalization_run_id=uuid.uuid4(),
        rule_version_id=uuid.uuid4(),
        rule_version_label="matching-rules-1",
        rule_version_provisional_label=None,
        declared_boundaries=("orders_to_payments",),
        run_status=status,
        started_at=START,
        finalized_at=None if status == "RUNNING" else START,
    )


def _composition(
    kind: str = "match_group",
    members: tuple[uuid.UUID, ...] | None = None,
) -> DeclaredBoundaryOutcomeComposition:
    return DeclaredBoundaryOutcomeComposition(
        kind=kind,
        member_record_ids=members if members is not None else (uuid.uuid4(), uuid.uuid4()),
    )


def _declared(**overrides: Any) -> DeclaredBoundaryOutcome:
    values: dict[str, Any] = {
        "comparison_unit_id": uuid.uuid4(),
        "disposition": BoundaryDisposition.CONFIRMED_MATCH,
        "reason_code": "declared by the caller",
        "unresolved_marker": None,
        "composition": _composition(),
    }
    values.update(overrides)
    return DeclaredBoundaryOutcome(**values)


def _install(
    monkeypatch: pytest.MonkeyPatch,
    repository: _FakeMatchingRepository,
) -> _FakeMatchingRepository:
    monkeypatch.setattr(use_case_module, "MatchingRepository", repository)
    return repository


def test_intake_records_every_declared_outcome_with_fixed_provenance(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))
    clock = _Clock()
    ids = iter(uuid.UUID(int=index) for index in range(1, 8))
    confirmed_members = (uuid.uuid4(), uuid.uuid4())
    ambiguous_members = (uuid.uuid4(), uuid.uuid4(), uuid.uuid4())
    first = _declared(
        comparison_unit_id=uuid.uuid4(),
        composition=_composition("match_group", confirmed_members),
    )
    second = _declared(
        comparison_unit_id=uuid.uuid4(),
        disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
        composition=_composition("candidate_set", ambiguous_members),
    )
    third = _declared(
        comparison_unit_id=uuid.uuid4(),
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=None,
        unresolved_marker="caller supplied no reason category",
        composition=None,
    )
    request = RecordDeclaredBoundaryOutcomesRequest(
        matching_run_id=run.matching_run_id,
        outcomes=(first, second, third),
    )

    result = RecordDeclaredBoundaryOutcomesUseCase(
        session_factory=object(),  # type: ignore[arg-type]
        clock=clock,
        id_factory=lambda: next(ids),
    ).execute(request)

    assert len(repository.calls) == 1
    recorded_drafts = repository.calls[0]["outcomes"]
    assert [draft.boundary_outcome_id for draft in recorded_drafts] == [
        uuid.UUID(int=1),
        uuid.UUID(int=3),
        uuid.UUID(int=5),
    ]
    assert [draft.comparison_unit_id for draft in recorded_drafts] == [
        first.comparison_unit_id,
        second.comparison_unit_id,
        third.comparison_unit_id,
    ]
    assert [draft.disposition for draft in recorded_drafts] == [
        BoundaryDisposition.CONFIRMED_MATCH,
        BoundaryDisposition.AMBIGUOUS_CANDIDATE,
        BoundaryDisposition.UNMATCHED_EXCEPTION,
    ]
    assert {draft.disposition_provenance for draft in recorded_drafts} == {
        ProvenanceSource.CALLER_DECLARED
    }
    assert recorded_drafts[0].match_group is not None
    assert recorded_drafts[0].match_group.match_group_id == uuid.UUID(int=2)
    assert recorded_drafts[0].match_group.member_record_ids == confirmed_members
    assert recorded_drafts[0].candidate_set is None
    assert recorded_drafts[1].candidate_set is not None
    assert recorded_drafts[1].candidate_set.candidate_set_id == uuid.UUID(int=4)
    assert recorded_drafts[1].candidate_set.member_record_ids == ambiguous_members
    assert recorded_drafts[1].match_group is None
    assert recorded_drafts[2].match_group is None
    assert recorded_drafts[2].candidate_set is None
    assert repository.calls[0]["recorded_at"] == START + timedelta(minutes=1)
    assert clock.calls == 1

    assert isinstance(result, BoundaryOutcomeRecordingResult)
    assert result.matching_run_id == run.matching_run_id
    assert result.canonicalization_run_id == run.canonicalization_run_id
    assert result.recorded_at == repository.calls[0]["recorded_at"]
    assert result.outcome_count == 3
    assert all(isinstance(outcome, RecordedBoundaryOutcome) for outcome in result.outcomes)
    assert [outcome.boundary_outcome_id for outcome in result.outcomes] == [
        uuid.UUID(int=1),
        uuid.UUID(int=3),
        uuid.UUID(int=5),
    ]
    assert [outcome.comparison_unit_id for outcome in result.outcomes] == [
        first.comparison_unit_id,
        second.comparison_unit_id,
        third.comparison_unit_id,
    ]
    assert [outcome.disposition for outcome in result.outcomes] == [
        BoundaryDisposition.CONFIRMED_MATCH,
        BoundaryDisposition.AMBIGUOUS_CANDIDATE,
        BoundaryDisposition.UNMATCHED_EXCEPTION,
    ]
    assert {outcome.disposition_provenance for outcome in result.outcomes} == {
        ProvenanceSource.CALLER_DECLARED
    }
    assert {outcome.recorded_at for outcome in result.outcomes} == {result.recorded_at}
    assert result.outcomes[0].match_group_id == uuid.UUID(int=2)
    assert result.outcomes[0].candidate_set_id is None
    assert result.outcomes[1].candidate_set_id == uuid.UUID(int=4)
    assert result.outcomes[1].match_group_id is None
    assert result.outcomes[2].composition is None
    assert isinstance(result.outcomes[0].composition, RecordedBoundaryOutcomeComposition)
    assert result.outcomes[0].composition.member_record_ids == confirmed_members
    assert result.outcomes[2].unresolved_marker == "caller supplied no reason category"


def test_provenance_is_fixed_by_construction_and_not_a_request_input() -> None:
    unit_id = uuid.uuid4()
    with pytest.raises(TypeError):
        DeclaredBoundaryOutcome(
            comparison_unit_id=unit_id,
            disposition=BoundaryDisposition.CONFIRMED_MATCH,
            reason_code="declared by the caller",
            composition=_composition(),
            disposition_provenance=ProvenanceSource.CALLER_DECLARED,  # type: ignore[call-arg]
        )
    fields = {field.name: field for field in dataclasses.fields(DeclaredBoundaryOutcome)}
    assert fields["disposition_provenance"].init is False
    declared = _declared(comparison_unit_id=unit_id)
    assert declared.disposition_provenance is ProvenanceSource.CALLER_DECLARED


def test_intake_uses_the_injected_session_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))
    factory = object()

    RecordDeclaredBoundaryOutcomesUseCase(session_factory=factory).execute(  # type: ignore[arg-type]
        RecordDeclaredBoundaryOutcomesRequest(
            matching_run_id=run.matching_run_id,
            outcomes=(_declared(),),
        )
    )

    assert repository.received_factory is factory


def test_empty_intake_records_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    result = RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
        RecordDeclaredBoundaryOutcomesRequest(matching_run_id=run.matching_run_id, outcomes=())
    )

    assert len(repository.calls) == 1
    assert repository.calls[0]["outcomes"] == ()
    assert result.outcomes == ()
    assert result.outcome_count == 0


def test_unknown_matching_run_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, _FakeMatchingRepository(run=_run(uuid.uuid4())))

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=uuid.uuid4(),
                outcomes=(_declared(),),
            )
        )

    assert excinfo.value.stage == "run_resolution"
    assert excinfo.value.matching_run_id is not None


def test_finalized_matching_run_accepts_no_new_outcomes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4(), status="COMPLETED")
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=run.matching_run_id,
                outcomes=(_declared(),),
            )
        )

    assert excinfo.value.stage == "run_resolution"
    assert "COMPLETED" in str(excinfo.value)
    assert repository.calls == []


@pytest.mark.parametrize(
    ("overrides", "expected", "stage"),
    [
        (
            {"disposition": "Matched"},
            "unknown boundary disposition",
            "request_validation",
        ),
        (
            {"disposition": BoundaryDisposition.CONFIRMED_MATCH, "composition": None},
            "requires a match group",
            "outcome_validation",
        ),
        (
            {"disposition": BoundaryDisposition.AMBIGUOUS_CANDIDATE, "composition": None},
            "requires a candidate set",
            "outcome_validation",
        ),
        (
            {
                "disposition": BoundaryDisposition.CONFIRMED_MATCH,
                "composition": _composition("candidate_set"),
            },
            "must not carry a candidate set",
            "outcome_validation",
        ),
        (
            {
                "disposition": BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                "composition": _composition("match_group"),
            },
            "must not carry a match group",
            "outcome_validation",
        ),
        (
            {
                "disposition": BoundaryDisposition.UNMATCHED_EXCEPTION,
                "reason_code": "declared by the caller",
                "composition": _composition("match_group"),
            },
            "carries neither",
            "outcome_validation",
        ),
        (
            {
                "disposition": BoundaryDisposition.CONFIRMED_MATCH,
                "composition": _composition("unexpected"),
            },
            "unknown declared composition kind",
            "request_validation",
        ),
        (
            {
                "disposition": BoundaryDisposition.UNMATCHED_EXCEPTION,
                "reason_code": "   ",
                "composition": None,
            },
            "reason_code must not be blank",
            "outcome_validation",
        ),
        (
            {
                "disposition": BoundaryDisposition.UNMATCHED_EXCEPTION,
                "reason_code": None,
                "unresolved_marker": None,
                "composition": None,
            },
            "reason_code or an unresolved_marker",
            "outcome_validation",
        ),
    ],
)
def test_invalid_declarations_are_rejected_before_persistence(
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, Any],
    expected: str,
    stage: str,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=run.matching_run_id,
                outcomes=(_declared(**overrides),),
            )
        )

    assert expected in str(excinfo.value)
    assert excinfo.value.stage == stage
    assert repository.calls == []


def test_duplicate_composition_member_is_rejected_before_persistence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))
    member_id = uuid.uuid4()

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=run.matching_run_id,
                outcomes=(
                    _declared(
                        composition=_composition("match_group", (member_id, member_id)),
                    ),
                ),
            )
        )

    assert "must not repeat" in str(excinfo.value)
    assert excinfo.value.stage == "outcome_validation"
    assert repository.calls == []


def test_error_names_the_offending_outcome(monkeypatch: pytest.MonkeyPatch) -> None:
    run = _run(uuid.uuid4())
    _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=run.matching_run_id,
                outcomes=(
                    _declared(),
                    _declared(
                        disposition="Matched",
                        comparison_unit_id=uuid.uuid4(),
                    ),
                ),
            )
        )

    assert excinfo.value.outcome_index == 1
    assert excinfo.value.comparison_unit_id is not None
    assert "outcome 1:" in str(excinfo.value)


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (
            MatchingIntegrityError("comparison unit not found"),
            "declared boundary outcomes are not usable",
        ),
        (
            MatchingIntegrityError("comparison unit already holds a boundary outcome"),
            "already holds a boundary outcome",
        ),
        (
            MatchingIntegrityError("the comparison unit belongs to another matching run"),
            "another matching run",
        ),
        (
            MatchingIntegrityError("a declared outcome batch must not repeat a comparison unit"),
            "must not repeat a comparison unit",
        ),
        (
            MatchingIntegrityError(
                "a boundary outcome is recorded only for an eligible comparison unit"
            ),
            "eligible comparison unit",
        ),
        (RuntimeError("connection lost"), "could not record declared boundary outcomes"),
    ],
)
def test_persistence_failure_is_reported_at_the_persistence_stage(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
    expected: str,
) -> None:
    run = _run(uuid.uuid4())
    _install(monkeypatch, _FakeMatchingRepository(run=run, error=error))

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=run.matching_run_id,
                outcomes=(_declared(),),
            )
        )

    assert excinfo.value.stage == "persistence"
    assert expected in str(excinfo.value)
    assert excinfo.value.matching_run_id == run.matching_run_id


def test_database_initialization_failure_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise() -> Any:
        raise RuntimeError("settings missing")

    monkeypatch.setattr(use_case_module, "get_session_factory", _raise)

    with pytest.raises(BoundaryOutcomeRecordingError) as excinfo:
        RecordDeclaredBoundaryOutcomesUseCase().execute(
            RecordDeclaredBoundaryOutcomesRequest(
                matching_run_id=uuid.uuid4(),
                outcomes=(_declared(),),
            )
        )

    assert excinfo.value.stage == "database_initialization"


def test_public_exports_are_available() -> None:
    assert BoundaryOutcomeRecordingError is use_case_module.BoundaryOutcomeRecordingError
    assert BoundaryOutcomeRecordingResult is use_case_module.BoundaryOutcomeRecordingResult
    assert DeclaredBoundaryOutcome is use_case_module.DeclaredBoundaryOutcome
    assert DeclaredBoundaryOutcomeComposition is use_case_module.DeclaredBoundaryOutcomeComposition
    assert (
        RecordDeclaredBoundaryOutcomesRequest
        is use_case_module.RecordDeclaredBoundaryOutcomesRequest
    )
    assert (
        RecordDeclaredBoundaryOutcomesUseCase
        is use_case_module.RecordDeclaredBoundaryOutcomesUseCase
    )
    assert use_case_module.record_declared_boundary_outcomes is not None
