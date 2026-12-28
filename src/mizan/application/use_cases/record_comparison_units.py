"""Application use case for recording caller-declared comparison units.

The use case is an intake mechanism. The caller declares every comparison unit:
its boundary, composition, eligibility state and basis, and its member canonical
records with their sides and record types. The use case validates the
declaration against the domain contracts and the stored matching run, then
persists the whole batch in one transaction.

It never decides which canonical records belong together. It performs no
grouping, pairing, candidate generation, ranking, tolerance, or evaluation, and
it writes no boundary outcome.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import (
    ComparisonUnit,
    ComparisonUnitMember,
    MatchingContractError,
    MemberSide,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
)


class ComparisonUnitRecordingError(RuntimeError):
    """Raised when one declared comparison unit batch cannot be recorded."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID | None = None,
        unit_index: int | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id
        self.unit_index = unit_index


@dataclass(frozen=True)
class DeclaredComparisonUnitMember:
    """One canonical record the caller places in a declared unit."""

    canonical_record_id: uuid.UUID
    canonical_record_type: str
    side: MemberSide


@dataclass(frozen=True)
class DeclaredComparisonUnit:
    """One comparison unit exactly as the caller declares it."""

    boundary: ReconciliationBoundary
    composition: RelationshipComposition
    eligibility: UnitEligibility
    members: tuple[DeclaredComparisonUnitMember, ...]
    eligibility_basis: str | None = None


@dataclass(frozen=True)
class RecordComparisonUnitsRequest:
    """Declared comparison units for one existing matching run."""

    matching_run_id: uuid.UUID
    units: tuple[DeclaredComparisonUnit, ...]


@dataclass(frozen=True)
class RecordedComparisonUnit:
    """One comparison unit stored by this workflow."""

    comparison_unit_id: uuid.UUID
    boundary: ReconciliationBoundary
    composition: RelationshipComposition
    eligibility: UnitEligibility
    eligibility_basis: str | None
    members: tuple[DeclaredComparisonUnitMember, ...]


@dataclass(frozen=True)
class ComparisonUnitRecordingResult:
    """Structured outcome of one comparison unit intake."""

    matching_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    recorded_at: datetime
    units: tuple[RecordedComparisonUnit, ...]

    @property
    def unit_count(self) -> int:
        """Return how many comparison units this request recorded."""
        return len(self.units)

    @property
    def member_count(self) -> int:
        """Return how many comparison unit members this request recorded."""
        return sum(len(unit.members) for unit in self.units)


def _normalise_member(value: DeclaredComparisonUnitMember, *, unit_index: int) -> None:
    try:
        MemberSide(value.side)
    except ValueError as exc:
        raise ComparisonUnitRecordingError(
            f"unit {unit_index}: unknown member side {value.side!r}",
            stage="request_validation",
            unit_index=unit_index,
        ) from exc
    if not value.canonical_record_type.strip():
        raise ComparisonUnitRecordingError(
            f"unit {unit_index}: canonical record type must not be blank",
            stage="request_validation",
            unit_index=unit_index,
        )


def _normalise_declared_unit(
    declared: DeclaredComparisonUnit,
    *,
    unit_index: int,
) -> tuple[ReconciliationBoundary, RelationshipComposition, UnitEligibility]:
    try:
        boundary = ReconciliationBoundary(declared.boundary)
    except ValueError as exc:
        raise ComparisonUnitRecordingError(
            f"unit {unit_index}: unknown matching boundary {declared.boundary!r}",
            stage="request_validation",
            unit_index=unit_index,
        ) from exc
    try:
        composition = RelationshipComposition(declared.composition)
    except ValueError as exc:
        raise ComparisonUnitRecordingError(
            f"unit {unit_index}: unknown relationship composition {declared.composition!r}",
            stage="request_validation",
            unit_index=unit_index,
        ) from exc
    try:
        eligibility = UnitEligibility(declared.eligibility)
    except ValueError as exc:
        raise ComparisonUnitRecordingError(
            f"unit {unit_index}: unknown eligibility state {declared.eligibility!r}",
            stage="request_validation",
            unit_index=unit_index,
        ) from exc
    for member in declared.members:
        _normalise_member(member, unit_index=unit_index)
    return boundary, composition, eligibility


def _build_units(
    request: RecordComparisonUnitsRequest,
    *,
    id_factory: Callable[[], uuid.UUID],
) -> tuple[ComparisonUnit, ...]:
    """Build domain units from the declaration without choosing any membership."""
    units: list[ComparisonUnit] = []
    for unit_index, declared in enumerate(request.units):
        boundary, composition, eligibility = _normalise_declared_unit(
            declared,
            unit_index=unit_index,
        )
        try:
            units.append(
                ComparisonUnit(
                    comparison_unit_id=id_factory(),
                    run_id=request.matching_run_id,
                    boundary=boundary,
                    composition=composition,
                    eligibility=eligibility,
                    members=tuple(
                        ComparisonUnitMember(
                            canonical_record_id=member.canonical_record_id,
                            canonical_record_type=member.canonical_record_type,
                            side=MemberSide(member.side),
                        )
                        for member in declared.members
                    ),
                    eligibility_basis=declared.eligibility_basis,
                )
            )
        except MatchingContractError as exc:
            raise ComparisonUnitRecordingError(
                f"unit {unit_index}: {exc}",
                stage="unit_validation",
                matching_run_id=request.matching_run_id,
                unit_index=unit_index,
            ) from exc
    return tuple(units)


class RecordComparisonUnitsUseCase:
    """Record caller-declared comparison units for one existing matching run."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
        id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._id_factory = id_factory

    def execute(
        self,
        request: RecordComparisonUnitsRequest,
    ) -> ComparisonUnitRecordingResult:
        units = _build_units(request, id_factory=self._id_factory)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise ComparisonUnitRecordingError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=request.matching_run_id,
            ) from exc

        repository = MatchingRepository(session_factory)
        try:
            run = repository.get_run(request.matching_run_id)
        except Exception as exc:
            raise ComparisonUnitRecordingError(
                f"could not read the matching run: {exc}",
                stage="run_resolution",
                matching_run_id=request.matching_run_id,
            ) from exc
        if run is None:
            raise ComparisonUnitRecordingError(
                f"matching run not found: {request.matching_run_id}",
                stage="run_resolution",
                matching_run_id=request.matching_run_id,
            )
        if run.run_status != "RUNNING" or run.finalized_at is not None:
            raise ComparisonUnitRecordingError(
                f"matching run {run.matching_run_id} is {run.run_status} and accepts no new units",
                stage="run_resolution",
                matching_run_id=request.matching_run_id,
            )

        recorded_at = self._clock()
        try:
            repository.record_comparison_units(units, recorded_at=recorded_at)
        except MatchingPersistenceError as exc:
            raise ComparisonUnitRecordingError(
                f"declared comparison units are not usable: {exc}",
                stage="persistence",
                matching_run_id=request.matching_run_id,
            ) from exc
        except Exception as exc:
            raise ComparisonUnitRecordingError(
                f"could not record comparison units: {exc}",
                stage="persistence",
                matching_run_id=request.matching_run_id,
            ) from exc

        return ComparisonUnitRecordingResult(
            matching_run_id=run.matching_run_id,
            canonicalization_run_id=run.canonicalization_run_id,
            recorded_at=recorded_at,
            units=_recorded_units(request, units),
        )


def _recorded_units(
    request: RecordComparisonUnitsRequest,
    units: Sequence[ComparisonUnit],
) -> tuple[RecordedComparisonUnit, ...]:
    recorded: list[RecordedComparisonUnit] = []
    for unit in units:
        recorded.append(
            RecordedComparisonUnit(
                comparison_unit_id=unit.comparison_unit_id,
                boundary=unit.boundary,
                composition=unit.composition,
                eligibility=unit.eligibility,
                eligibility_basis=unit.eligibility_basis,
                members=tuple(
                    DeclaredComparisonUnitMember(
                        canonical_record_id=member.canonical_record_id,
                        canonical_record_type=member.canonical_record_type,
                        side=member.side,
                    )
                    for member in unit.members
                ),
            )
        )
    return tuple(recorded)


def record_declared_comparison_units(
    request: RecordComparisonUnitsRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> ComparisonUnitRecordingResult:
    """Execute one comparison unit intake with the configured application defaults."""
    return RecordComparisonUnitsUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "ComparisonUnitRecordingError",
    "ComparisonUnitRecordingResult",
    "DeclaredComparisonUnit",
    "DeclaredComparisonUnitMember",
    "RecordComparisonUnitsRequest",
    "RecordComparisonUnitsUseCase",
    "RecordedComparisonUnit",
    "record_declared_comparison_units",
]
