"""Application use case for recording caller-declared boundary outcomes.

The use case is an internal recording path, not a user-facing interaction. The
caller supplies one or more boundary outcomes for already-recorded comparison
units of one existing matching run. Provenance is fixed to `caller_declared` by
construction: the request contracts expose no provenance input.

The use case validates the declarations against the domain contracts, persists
the outcomes and any disposition-aligned declared composition in one
transaction, and returns the recorded identities, provenance, and timestamps.
It never evaluates matching rules, generates candidates, ranks or scores,
converts an outcome, or infers provenance.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryOutcomeDraft,
    CandidateSet,
    MatchGroup,
    MatchingContractError,
    ProvenanceSource,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
    RecordedBoundaryOutcomeRecord,
)


class BoundaryOutcomeRecordingError(RuntimeError):
    """Raised when one declared boundary outcome batch cannot be recorded."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID | None = None,
        outcome_index: int | None = None,
        comparison_unit_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id
        self.outcome_index = outcome_index
        self.comparison_unit_id = comparison_unit_id


@dataclass(frozen=True)
class DeclaredBoundaryOutcomeComposition:
    """Declared composition supplied alongside a caller-declared outcome.

    `kind` keeps a declared Match Group distinguishable from a declared
    Candidate Set. Validation rejects a kind that does not align with the
    outcome disposition, so a caller cannot turn an ambiguous declaration into a
    match group or the reverse.
    """

    kind: str
    member_record_ids: tuple[uuid.UUID, ...]


@dataclass(frozen=True)
class DeclaredBoundaryOutcome:
    """One caller-declared boundary outcome.

    `disposition_provenance` is fixed to `caller_declared` and cannot be passed
    by a caller. Composition, when supplied, is the member set that the
    disposition's Match Group or Candidate Set declares.
    """

    comparison_unit_id: uuid.UUID
    disposition: BoundaryDisposition | str
    reason_code: str | None = None
    unresolved_marker: str | None = None
    composition: DeclaredBoundaryOutcomeComposition | None = None
    disposition_provenance: ProvenanceSource = field(
        default=ProvenanceSource.CALLER_DECLARED,
        init=False,
    )


@dataclass(frozen=True)
class RecordDeclaredBoundaryOutcomesRequest:
    """Declared boundary outcomes for one existing matching run."""

    matching_run_id: uuid.UUID
    outcomes: tuple[DeclaredBoundaryOutcome, ...]


@dataclass(frozen=True)
class RecordedBoundaryOutcomeComposition:
    """Reference to a composition persisted with a recorded outcome."""

    kind: str
    composition_id: uuid.UUID
    member_record_ids: tuple[uuid.UUID, ...]


@dataclass(frozen=True)
class RecordedBoundaryOutcome:
    """One boundary outcome stored by this workflow."""

    boundary_outcome_id: uuid.UUID
    comparison_unit_id: uuid.UUID
    disposition: BoundaryDisposition
    disposition_provenance: ProvenanceSource
    reason_code: str | None
    unresolved_marker: str | None
    recorded_at: datetime
    composition: RecordedBoundaryOutcomeComposition | None = None

    @property
    def match_group_id(self) -> uuid.UUID | None:
        """Return the recorded Match Group identity, when one was persisted."""
        if self.composition is None or self.composition.kind != "match_group":
            return None
        return self.composition.composition_id

    @property
    def candidate_set_id(self) -> uuid.UUID | None:
        """Return the recorded Candidate Set identity, when one was persisted."""
        if self.composition is None or self.composition.kind != "candidate_set":
            return None
        return self.composition.composition_id


@dataclass(frozen=True)
class BoundaryOutcomeRecordingResult:
    """Structured outcome of one declared boundary outcome intake."""

    matching_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    recorded_at: datetime
    outcomes: tuple[RecordedBoundaryOutcome, ...]

    @property
    def outcome_count(self) -> int:
        """Return how many boundary outcomes this request recorded."""
        return len(self.outcomes)


def _error(
    message: str,
    *,
    stage: str,
    request: RecordDeclaredBoundaryOutcomesRequest,
    outcome_index: int,
    comparison_unit_id: uuid.UUID | None = None,
) -> BoundaryOutcomeRecordingError:
    return BoundaryOutcomeRecordingError(
        message,
        stage=stage,
        matching_run_id=request.matching_run_id,
        outcome_index=outcome_index,
        comparison_unit_id=comparison_unit_id,
    )


def _normalise_disposition(
    declared: DeclaredBoundaryOutcome,
    *,
    outcome_index: int,
    request: RecordDeclaredBoundaryOutcomesRequest,
) -> BoundaryDisposition:
    try:
        return BoundaryDisposition(declared.disposition)
    except (TypeError, ValueError) as exc:
        raise _error(
            f"outcome {outcome_index}: unknown boundary disposition {declared.disposition!r}",
            stage="request_validation",
            request=request,
            outcome_index=outcome_index,
            comparison_unit_id=declared.comparison_unit_id,
        ) from exc


def _normalise_composition(
    declared: DeclaredBoundaryOutcome,
    *,
    outcome_index: int,
    request: RecordDeclaredBoundaryOutcomesRequest,
) -> tuple[str, tuple[uuid.UUID, ...]] | None:
    composition = declared.composition
    if composition is None:
        return None
    if not isinstance(composition, DeclaredBoundaryOutcomeComposition):
        raise _error(
            f"outcome {outcome_index}: composition must be a " "DeclaredBoundaryOutcomeComposition",
            stage="request_validation",
            request=request,
            outcome_index=outcome_index,
            comparison_unit_id=declared.comparison_unit_id,
        )
    if composition.kind not in {"match_group", "candidate_set"}:
        raise _error(
            f"outcome {outcome_index}: unknown declared composition kind " f"{composition.kind!r}",
            stage="request_validation",
            request=request,
            outcome_index=outcome_index,
            comparison_unit_id=declared.comparison_unit_id,
        )
    try:
        return composition.kind, tuple(composition.member_record_ids)
    except TypeError as exc:
        raise _error(
            f"outcome {outcome_index}: composition member_record_ids must be a sequence",
            stage="request_validation",
            request=request,
            outcome_index=outcome_index,
            comparison_unit_id=declared.comparison_unit_id,
        ) from exc


def _build_drafts(
    request: RecordDeclaredBoundaryOutcomesRequest,
    *,
    id_factory: Callable[[], uuid.UUID],
) -> tuple[BoundaryOutcomeDraft, ...]:
    """Build provenance-bearing drafts without deciding any matching result."""
    drafts: list[BoundaryOutcomeDraft] = []
    for outcome_index, declared in enumerate(request.outcomes):
        disposition = _normalise_disposition(
            declared,
            outcome_index=outcome_index,
            request=request,
        )
        composition = _normalise_composition(
            declared,
            outcome_index=outcome_index,
            request=request,
        )

        composition_kind = composition[0] if composition is not None else None
        composition_members = composition[1] if composition is not None else None

        if disposition is BoundaryDisposition.CONFIRMED_MATCH:
            if composition_kind is None:
                raise _error(
                    f"outcome {outcome_index}: a Confirmed Match requires a match group",
                    stage="outcome_validation",
                    request=request,
                    outcome_index=outcome_index,
                    comparison_unit_id=declared.comparison_unit_id,
                )
            if composition_kind != "match_group":
                raise _error(
                    f"outcome {outcome_index}: a Confirmed Match must not carry a "
                    f"{composition_kind.replace('_', ' ')}",
                    stage="outcome_validation",
                    request=request,
                    outcome_index=outcome_index,
                    comparison_unit_id=declared.comparison_unit_id,
                )
        elif disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
            if composition_kind is None:
                raise _error(
                    f"outcome {outcome_index}: an Ambiguous Candidate requires a " "candidate set",
                    stage="outcome_validation",
                    request=request,
                    outcome_index=outcome_index,
                    comparison_unit_id=declared.comparison_unit_id,
                )
            if composition_kind != "candidate_set":
                raise _error(
                    f"outcome {outcome_index}: an Ambiguous Candidate must not carry a "
                    f"{composition_kind.replace('_', ' ')}",
                    stage="outcome_validation",
                    request=request,
                    outcome_index=outcome_index,
                    comparison_unit_id=declared.comparison_unit_id,
                )
        elif composition_kind is not None:
            raise _error(
                f"outcome {outcome_index}: an Unmatched / Exception outcome carries "
                "neither a match group nor a candidate set",
                stage="outcome_validation",
                request=request,
                outcome_index=outcome_index,
                comparison_unit_id=declared.comparison_unit_id,
            )

        boundary_outcome_id = id_factory()
        match_group: MatchGroup | None = None
        candidate_set: CandidateSet | None = None
        try:
            if (
                disposition is BoundaryDisposition.CONFIRMED_MATCH
                and composition_members is not None
            ):
                match_group = MatchGroup(
                    match_group_id=id_factory(),
                    run_id=request.matching_run_id,
                    boundary_outcome_id=boundary_outcome_id,
                    member_record_ids=composition_members,
                )
            elif (
                disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE
                and composition_members is not None
            ):
                candidate_set = CandidateSet(
                    candidate_set_id=id_factory(),
                    run_id=request.matching_run_id,
                    boundary_outcome_id=boundary_outcome_id,
                    member_record_ids=composition_members,
                )
            draft = BoundaryOutcomeDraft(
                boundary_outcome_id=boundary_outcome_id,
                run_id=request.matching_run_id,
                comparison_unit_id=declared.comparison_unit_id,
                disposition=disposition,
                disposition_provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code=declared.reason_code,
                unresolved_marker=declared.unresolved_marker,
                match_group=match_group,
                candidate_set=candidate_set,
            )
        except MatchingContractError as exc:
            raise _error(
                f"outcome {outcome_index}: {exc}",
                stage="outcome_validation",
                request=request,
                outcome_index=outcome_index,
                comparison_unit_id=declared.comparison_unit_id,
            ) from exc
        drafts.append(draft)
    return tuple(drafts)


def _recorded_from_records(
    records: tuple[RecordedBoundaryOutcomeRecord, ...],
) -> tuple[RecordedBoundaryOutcome, ...]:
    recorded: list[RecordedBoundaryOutcome] = []
    for record in records:
        composition: RecordedBoundaryOutcomeComposition | None = None
        if record.match_group_id is not None:
            composition = RecordedBoundaryOutcomeComposition(
                kind="match_group",
                composition_id=record.match_group_id,
                member_record_ids=tuple(record.composition_member_record_ids),
            )
        elif record.candidate_set_id is not None:
            composition = RecordedBoundaryOutcomeComposition(
                kind="candidate_set",
                composition_id=record.candidate_set_id,
                member_record_ids=tuple(record.composition_member_record_ids),
            )
        recorded.append(
            RecordedBoundaryOutcome(
                boundary_outcome_id=record.boundary_outcome_id,
                comparison_unit_id=record.comparison_unit_id,
                disposition=BoundaryDisposition(record.disposition),
                disposition_provenance=ProvenanceSource(record.disposition_provenance),
                reason_code=record.reason_code,
                unresolved_marker=record.unresolved_marker,
                recorded_at=record.recorded_at,
                composition=composition,
            )
        )
    return tuple(recorded)


class RecordDeclaredBoundaryOutcomesUseCase:
    """Record caller-declared boundary outcomes for one existing matching run."""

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
        request: RecordDeclaredBoundaryOutcomesRequest,
    ) -> BoundaryOutcomeRecordingResult:
        drafts = _build_drafts(request, id_factory=self._id_factory)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise BoundaryOutcomeRecordingError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=request.matching_run_id,
            ) from exc

        repository = MatchingRepository(session_factory)
        try:
            run = repository.get_run(request.matching_run_id)
        except Exception as exc:
            raise BoundaryOutcomeRecordingError(
                f"could not read the matching run: {exc}",
                stage="run_resolution",
                matching_run_id=request.matching_run_id,
            ) from exc
        if run is None:
            raise BoundaryOutcomeRecordingError(
                f"matching run not found: {request.matching_run_id}",
                stage="run_resolution",
                matching_run_id=request.matching_run_id,
            )
        if run.run_status != "RUNNING" or run.finalized_at is not None:
            raise BoundaryOutcomeRecordingError(
                f"matching run {run.matching_run_id} is {run.run_status} and accepts no "
                "new outcomes",
                stage="run_resolution",
                matching_run_id=request.matching_run_id,
            )

        recorded_at = self._clock()
        try:
            records = repository.record_declared_boundary_outcomes(
                drafts,
                recorded_at=recorded_at,
            )
        except MatchingPersistenceError as exc:
            raise BoundaryOutcomeRecordingError(
                f"declared boundary outcomes are not usable: {exc}",
                stage="persistence",
                matching_run_id=request.matching_run_id,
            ) from exc
        except Exception as exc:
            raise BoundaryOutcomeRecordingError(
                f"could not record declared boundary outcomes: {exc}",
                stage="persistence",
                matching_run_id=request.matching_run_id,
            ) from exc

        recorded = _recorded_from_records(records)
        return BoundaryOutcomeRecordingResult(
            matching_run_id=run.matching_run_id,
            canonicalization_run_id=run.canonicalization_run_id,
            recorded_at=recorded_at,
            outcomes=recorded,
        )


def record_declared_boundary_outcomes(
    request: RecordDeclaredBoundaryOutcomesRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> BoundaryOutcomeRecordingResult:
    """Execute one declared boundary outcome intake with application defaults."""
    return RecordDeclaredBoundaryOutcomesUseCase(
        session_factory=session_factory,
        clock=clock,
        id_factory=id_factory,
    ).execute(request)


__all__ = [
    "BoundaryOutcomeRecordingError",
    "BoundaryOutcomeRecordingResult",
    "DeclaredBoundaryOutcome",
    "DeclaredBoundaryOutcomeComposition",
    "RecordDeclaredBoundaryOutcomesRequest",
    "RecordDeclaredBoundaryOutcomesUseCase",
    "RecordedBoundaryOutcome",
    "RecordedBoundaryOutcomeComposition",
    "record_declared_boundary_outcomes",
]
