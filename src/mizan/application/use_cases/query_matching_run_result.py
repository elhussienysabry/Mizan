"""Read-only application query for one coherent matching run result view.

The query composes existing stored records for one matching run without
changing any record and without blending result dimensions. Run status, boundary
outcomes, financial conditions, technical processing records, and financial
exceptions are returned as separate fields. The query computes no KPI, scores no
run, and makes no correctness or sufficiency claim.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.exception_management.contracts import ExceptionRecord
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryOutcome,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
)
from mizan.domain.technical_processing.contracts import (
    StageProcessingOutcome,
    TechnicalProcessingCondition,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.discrepancy import (
    FinancialDiscrepancyRepository,
    PersistedFinancialDiscrepancyCondition,
)
from mizan.infrastructure.database.repositories.exception_management import (
    FinancialExceptionRepository,
)
from mizan.infrastructure.database.repositories.matching import (
    BoundaryOutcomeRead,
    ComparisonUnitRead,
    MatchingRepository,
)
from mizan.infrastructure.database.repositories.technical_processing import (
    TechnicalProcessingRepository,
)


class MatchingRunResultQueryError(RuntimeError):
    """Raised when one matching run result view cannot be read safely."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id


@dataclass(frozen=True)
class MatchingRunResult:
    """Structured read view of one matching run without merged result dimensions."""

    matching_run_id: uuid.UUID
    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    rule_version_label: str
    declared_boundaries: tuple[ReconciliationBoundary, ...]
    run_status: str
    started_at: datetime
    finalized_at: datetime | None
    limitation_context: dict[str, object] | None
    units: tuple[ComparisonUnitRead, ...]
    outcomes: tuple[BoundaryOutcomeRead, ...]
    financial_conditions: tuple[PersistedFinancialDiscrepancyCondition, ...]
    technical_conditions: tuple[TechnicalProcessingCondition, ...]
    stage_outcomes: tuple[StageProcessingOutcome, ...]
    exceptions: tuple[ExceptionRecord, ...]

    @property
    def boundary_outcomes(self) -> tuple[BoundaryOutcome, ...]:
        """Return stored outcomes as pure domain contracts, without unit links."""
        return tuple(
            BoundaryOutcome(
                boundary_outcome_id=item.boundary_outcome_id,
                run_id=item.matching_run_id,
                boundary=item.boundary,
                disposition=item.disposition,
                disposition_provenance=item.disposition_provenance,
                reason_code=item.reason_code,
                unresolved_marker=item.unresolved_marker,
            )
            for item in self.outcomes
        )

    def units_for_boundary(
        self, boundary: ReconciliationBoundary
    ) -> tuple[ComparisonUnitRead, ...]:
        """Return the units declared at one boundary."""
        return tuple(unit for unit in self.units if unit.boundary is boundary)

    def outcomes_for_boundary(
        self, boundary: ReconciliationBoundary
    ) -> tuple[BoundaryOutcomeRead, ...]:
        """Return the boundary outcomes recorded at one boundary."""
        return tuple(item for item in self.outcomes if item.boundary is boundary)

    def unit_counts_by_boundary_eligibility(self) -> dict[str, dict[str, int]]:
        """Return per-boundary unit counts by eligibility state."""
        result: dict[str, dict[str, int]] = {}
        for boundary in self.declared_boundaries:
            counts: dict[str, int] = {}
            for unit in self.units_for_boundary(boundary):
                key = unit.eligibility.value
                counts[key] = counts.get(key, 0) + 1
            result[boundary.value] = dict(sorted(counts.items()))
        return result

    def disposition_counts_by_boundary_provenance(self) -> dict[str, dict[str, dict[str, int]]]:
        """Return per-boundary disposition counts, separated by provenance."""
        result: dict[str, dict[str, dict[str, int]]] = {}
        for boundary in self.declared_boundaries:
            provenance_counts: dict[str, dict[str, int]] = {}
            for outcome in self.outcomes_for_boundary(boundary):
                provenance = outcome.disposition_provenance.value
                disposition = outcome.disposition.value
                counts = provenance_counts.setdefault(provenance, {})
                counts[disposition] = counts.get(disposition, 0) + 1
            result[boundary.value] = {
                provenance: dict(sorted(counts.items()))
                for provenance, counts in sorted(provenance_counts.items())
            }
        return result

    @property
    def engine_evaluated_outcome_count(self) -> int:
        return sum(
            1
            for outcome in self.outcomes
            if outcome.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
        )

    @property
    def caller_declared_outcome_count(self) -> int:
        return sum(
            1
            for outcome in self.outcomes
            if outcome.disposition_provenance is ProvenanceSource.CALLER_DECLARED
        )

    @property
    def confirmed_match_count(self) -> int:
        """Count engine-evaluated Confirmed Match outcomes only.

        Caller-declared outcomes remain visible in their own provenance group
        and are excluded from this count (`ADR-011`, `VC-51`).
        """
        return sum(
            1
            for outcome in self.outcomes
            if outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH
            and outcome.disposition_provenance is ProvenanceSource.ENGINE_EVALUATED
        )

    @property
    def member_side_by_boundary(self) -> dict[str, dict[str, str]]:
        """Return the member side layout for each declared boundary."""
        return {
            boundary.value: {
                MemberSide.FIRST_STAGE.value: ", ".join(boundary.first_stage_record_types),
                MemberSide.SECOND_STAGE.value: ", ".join(boundary.second_stage_record_types),
            }
            for boundary in self.declared_boundaries
        }


@dataclass(frozen=True)
class GetMatchingRunResultRequest:
    """Request to read one coherent matching run result view."""

    matching_run_id: uuid.UUID


class GetMatchingRunResultUseCase:
    """Read one matching run result view without modifying stored records."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetMatchingRunResultRequest) -> MatchingRunResult:
        if not isinstance(request, GetMatchingRunResultRequest):
            raise MatchingRunResultQueryError(
                "request must be a GetMatchingRunResultRequest",
                stage="request_validation",
            )
        if not isinstance(request.matching_run_id, uuid.UUID):
            raise MatchingRunResultQueryError(
                "matching_run_id must be a UUID",
                stage="request_validation",
            )
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=request.matching_run_id,
            ) from exc

        matching_repository = MatchingRepository(session_factory)
        try:
            run = matching_repository.get_run(request.matching_run_id)
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not read matching run: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc
        if run is None:
            raise MatchingRunResultQueryError(
                f"matching run not found: {request.matching_run_id}",
                stage="not_found",
                matching_run_id=request.matching_run_id,
            )

        try:
            units = matching_repository.list_comparison_units(request.matching_run_id)
            outcomes = matching_repository.list_boundary_outcomes(request.matching_run_id)
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not read matching results: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc

        try:
            conditions = FinancialDiscrepancyRepository(session_factory).list_conditions(
                request.matching_run_id
            )
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not read financial conditions: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc

        try:
            technical_repository = TechnicalProcessingRepository(session_factory)
            technical_conditions = technical_repository.list_technical_conditions(
                matching_run_id=request.matching_run_id
            )
            stage_outcomes = technical_repository.list_stage_outcomes(
                matching_run_id=request.matching_run_id
            )
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not read technical processing records: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc

        try:
            exceptions = FinancialExceptionRepository(session_factory).list_exceptions(
                matching_run_id=request.matching_run_id
            )
        except Exception as exc:
            raise MatchingRunResultQueryError(
                f"could not read financial exceptions: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc

        return MatchingRunResult(
            matching_run_id=run.matching_run_id,
            snapshot_id=run.snapshot_id,
            ingestion_run_id=run.ingestion_run_id,
            canonicalization_run_id=run.canonicalization_run_id,
            rule_version_id=run.rule_version_id,
            rule_version_label=run.rule_version_label,
            declared_boundaries=tuple(
                ReconciliationBoundary(value) for value in run.declared_boundaries
            ),
            run_status=run.run_status,
            started_at=run.started_at,
            finalized_at=run.finalized_at,
            limitation_context=run.limitation_context,
            units=units,
            outcomes=outcomes,
            financial_conditions=conditions,
            technical_conditions=technical_conditions,
            stage_outcomes=stage_outcomes,
            exceptions=exceptions,
        )


def get_matching_run_result(
    request: GetMatchingRunResultRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> MatchingRunResult:
    """Read one matching run result view with default application wiring."""
    return GetMatchingRunResultUseCase(session_factory=session_factory).execute(request)


__all__ = [
    "GetMatchingRunResultRequest",
    "GetMatchingRunResultUseCase",
    "MatchingRunResult",
    "MatchingRunResultQueryError",
    "get_matching_run_result",
]
