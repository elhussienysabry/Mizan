"""Focused unit tests for comparison unit intake with in-memory fakes."""

from __future__ import annotations

import importlib
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from mizan.application.use_cases import (
    ComparisonUnitRecordingError,
    DeclaredComparisonUnit,
    DeclaredComparisonUnitMember,
    RecordComparisonUnitsRequest,
    RecordComparisonUnitsUseCase,
    RecordedComparisonUnit,
)
from mizan.domain.matching.contracts import (
    MemberSide,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRunRecord,
)

pytestmark = pytest.mark.unit

use_case_module = importlib.import_module("mizan.application.use_cases.record_comparison_units")

START = datetime(2026, 5, 1, tzinfo=UTC)
ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"


class _Clock:
    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> datetime:
        self.calls += 1
        return START + timedelta(minutes=self.calls)


class _FakeMatchingRepository:
    """Answer run reads and record written unit batches."""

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

    def record_comparison_units(self, units: Any, *, recorded_at: datetime) -> None:
        self.calls.append({"units": tuple(units), "recorded_at": recorded_at})
        if self._error is not None:
            raise self._error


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


def _members(
    *,
    first_stage: int = 1,
    second_stage: int = 1,
    first_type: str = ORDER_TYPE,
    second_type: str = PAYMENT_TYPE,
) -> tuple[Any, ...]:
    members = [
        DeclaredComparisonUnitMember(
            canonical_record_id=uuid.uuid4(),
            canonical_record_type=first_type,
            side=MemberSide.FIRST_STAGE,
        )
        for _ in range(first_stage)
    ]
    members.extend(
        DeclaredComparisonUnitMember(
            canonical_record_id=uuid.uuid4(),
            canonical_record_type=second_type,
            side=MemberSide.SECOND_STAGE,
        )
        for _ in range(second_stage)
    )
    return tuple(members)


def _declared(**overrides: Any) -> DeclaredComparisonUnit:
    values: dict[str, Any] = {
        "boundary": ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        "composition": RelationshipComposition.ONE_TO_ONE,
        "eligibility": UnitEligibility.ELIGIBLE,
        "members": _members(),
        "eligibility_basis": "declared by the caller",
    }
    values.update(overrides)
    return DeclaredComparisonUnit(**values)


def _install(
    monkeypatch: pytest.MonkeyPatch,
    repository: _FakeMatchingRepository,
) -> _FakeMatchingRepository:
    monkeypatch.setattr(use_case_module, "MatchingRepository", repository)
    return repository


def test_intake_records_every_declared_unit_with_domain_objects(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))
    clock = _Clock()
    ids = iter(uuid.UUID(int=index) for index in range(1, 4))
    first = _declared()
    second = _declared(
        composition=RelationshipComposition.ONE_TO_MANY,
        eligibility=UnitEligibility.UNDETERMINED,
        eligibility_basis=None,
        members=_members(second_stage=2),
    )
    request = RecordComparisonUnitsRequest(
        matching_run_id=run.matching_run_id,
        units=(first, second),
    )

    result = RecordComparisonUnitsUseCase(
        session_factory=object(),  # type: ignore[arg-type]
        clock=clock,
        id_factory=lambda: next(ids),
    ).execute(request)

    assert len(repository.calls) == 1
    recorded_units = repository.calls[0]["units"]
    assert [unit.comparison_unit_id for unit in recorded_units] == [
        uuid.UUID(int=1),
        uuid.UUID(int=2),
    ]
    assert [unit.run_id for unit in recorded_units] == [run.matching_run_id] * 2
    assert recorded_units[0].boundary is ReconciliationBoundary.ORDERS_TO_PAYMENTS
    assert recorded_units[0].composition is RelationshipComposition.ONE_TO_ONE
    assert recorded_units[0].eligibility_basis == "declared by the caller"
    assert [member.side for member in recorded_units[1].members] == [
        MemberSide.FIRST_STAGE,
        MemberSide.SECOND_STAGE,
        MemberSide.SECOND_STAGE,
    ]
    assert [member.canonical_record_id for member in recorded_units[1].members] == [
        member.canonical_record_id for member in second.members
    ]
    assert repository.calls[0]["recorded_at"] == START + timedelta(minutes=1)
    assert clock.calls == 1

    assert result.matching_run_id == run.matching_run_id
    assert result.canonicalization_run_id == run.canonicalization_run_id
    assert result.recorded_at == repository.calls[0]["recorded_at"]
    assert result.unit_count == 2
    assert result.member_count == 5
    assert isinstance(result.units[0], RecordedComparisonUnit)
    assert result.units[0].comparison_unit_id == uuid.UUID(int=1)


def test_intake_uses_the_injected_session_factory(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))
    factory = object()

    RecordComparisonUnitsUseCase(session_factory=factory).execute(  # type: ignore[arg-type]
        RecordComparisonUnitsRequest(matching_run_id=run.matching_run_id, units=(_declared(),))
    )

    assert repository.received_factory is factory


def test_empty_intake_records_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    result = RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
        RecordComparisonUnitsRequest(matching_run_id=run.matching_run_id, units=())
    )

    assert len(repository.calls) == 1
    assert repository.calls[0]["units"] == ()
    assert result.units == ()
    assert result.unit_count == 0
    assert result.member_count == 0


def test_unknown_matching_run_is_reported(monkeypatch: pytest.MonkeyPatch) -> None:
    _install(monkeypatch, _FakeMatchingRepository(run=_run(uuid.uuid4())))

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(matching_run_id=uuid.uuid4(), units=(_declared(),))
        )

    assert excinfo.value.stage == "run_resolution"


def test_finalized_matching_run_accepts_no_new_units(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4(), status="COMPLETED")
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(matching_run_id=run.matching_run_id, units=(_declared(),))
        )

    assert excinfo.value.stage == "run_resolution"
    assert repository.calls == []


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [
        ({"boundary": "orders_to_invoices"}, "matching boundary"),
        ({"composition": "2:1"}, "relationship composition"),
        ({"eligibility": "Maybe"}, "eligibility state"),
        ({"members": ()}, "at least one member"),
    ],
)
def test_invalid_declarations_are_rejected_before_persistence(
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, Any],
    expected: str,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(
                matching_run_id=run.matching_run_id,
                units=(_declared(**overrides),),
            )
        )

    assert expected in str(excinfo.value)
    assert excinfo.value.stage in {"request_validation", "unit_validation"}
    assert repository.calls == []


def test_members_on_the_wrong_side_of_the_boundary_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))
    units = (
        _declared(
            members=(
                DeclaredComparisonUnitMember(
                    canonical_record_id=uuid.uuid4(),
                    canonical_record_type=ORDER_TYPE,
                    side=MemberSide.SECOND_STAGE,
                ),
                DeclaredComparisonUnitMember(
                    canonical_record_id=uuid.uuid4(),
                    canonical_record_type=PAYMENT_TYPE,
                    side=MemberSide.SECOND_STAGE,
                ),
            )
        ),
    )

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(matching_run_id=run.matching_run_id, units=units)
        )

    assert excinfo.value.stage == "unit_validation"
    assert "does not belong to the" in str(excinfo.value)
    assert repository.calls == []


def test_composition_that_disagrees_with_the_members_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    run = _run(uuid.uuid4())
    repository = _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(
                matching_run_id=run.matching_run_id,
                units=(_declared(members=_members(second_stage=2)),),
            )
        )

    assert excinfo.value.stage == "unit_validation"
    assert "1:1 comparison unit" in str(excinfo.value)
    assert repository.calls == []


def test_error_names_the_offending_unit(monkeypatch: pytest.MonkeyPatch) -> None:
    run = _run(uuid.uuid4())
    _install(monkeypatch, _FakeMatchingRepository(run=run))

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(
                matching_run_id=run.matching_run_id,
                units=(_declared(), _declared(boundary="orders_to_invoices")),
            )
        )

    assert excinfo.value.unit_index == 1
    assert "unit 1:" in str(excinfo.value)


@pytest.mark.parametrize(
    "error",
    [MatchingIntegrityError("the boundary is not declared"), RuntimeError("connection lost")],
)
def test_persistence_failure_is_reported_at_the_persistence_stage(
    monkeypatch: pytest.MonkeyPatch,
    error: Exception,
) -> None:
    run = _run(uuid.uuid4())
    _install(monkeypatch, _FakeMatchingRepository(run=run, error=error))

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase(session_factory=object()).execute(  # type: ignore[arg-type]
            RecordComparisonUnitsRequest(matching_run_id=run.matching_run_id, units=(_declared(),))
        )

    assert excinfo.value.stage == "persistence"
    assert excinfo.value.matching_run_id == run.matching_run_id


def test_database_initialization_failure_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def _raise() -> Any:
        raise RuntimeError("settings missing")

    monkeypatch.setattr(use_case_module, "get_session_factory", _raise)

    with pytest.raises(ComparisonUnitRecordingError) as excinfo:
        RecordComparisonUnitsUseCase().execute(
            RecordComparisonUnitsRequest(matching_run_id=uuid.uuid4(), units=(_declared(),))
        )

    assert excinfo.value.stage == "database_initialization"


def test_public_exports_are_available() -> None:
    assert ComparisonUnitRecordingError is use_case_module.ComparisonUnitRecordingError
    assert DeclaredComparisonUnit is use_case_module.DeclaredComparisonUnit
    assert DeclaredComparisonUnitMember is use_case_module.DeclaredComparisonUnitMember
    assert use_case_module.record_declared_comparison_units is not None
