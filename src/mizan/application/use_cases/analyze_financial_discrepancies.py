"""Application use case for observable financial discrepancy analysis.

The use case reads a finalized matching run, its persisted engine-evaluated
outcomes, and its canonical facts. It derives observable conditions without
recalculating or changing matching decisions, then persists them atomically.
Repeated analysis returns existing conditions without duplicates.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.discrepancy.analyzer import (
    analyze_financial_discrepancies as analyze_outcomes,
)
from mizan.domain.discrepancy.contracts import (
    DiscrepancyContractError,
    FinancialDiscrepancyAnalysisResult,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.canonical_read import (
    CanonicalReadError,
    CanonicalRecordReadRepository,
)
from mizan.infrastructure.database.repositories.discrepancy import (
    FinancialDiscrepancyPersistenceError,
    FinancialDiscrepancyRepository,
    MatchingRunAnalysisContext,
    PersistedFinancialDiscrepancyCondition,
)
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
    MatchingRunStateError,
)
from mizan.infrastructure.processing.matching_rules import validate_matching_rule_payload


class DiscrepancyAnalysisError(RuntimeError):
    """Raised when financial discrepancy analysis cannot complete safely."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id


@dataclass(frozen=True)
class AnalyzeFinancialDiscrepanciesRequest:
    """Request to analyze one finalized matching run."""

    matching_run_id: uuid.UUID


@dataclass(frozen=True)
class AnalyzeFinancialDiscrepanciesResult:
    """Persisted conditions plus separate matching-context and analysis summaries."""

    matching_run_id: uuid.UUID
    conditions: tuple[PersistedFinancialDiscrepancyCondition, ...]
    context: MatchingRunAnalysisContext
    analysis: FinancialDiscrepancyAnalysisResult
    reused_existing: bool

    @property
    def summary(self) -> dict[str, object]:
        summary = dict(self.analysis.summary)
        summary.update(
            {
                "matching_run_id": str(self.matching_run_id),
                "conditions_total": len(self.conditions),
                "condition_categories": dict(
                    sorted(
                        {
                            condition.category.value: sum(
                                1 for item in self.conditions if item.category is condition.category
                            )
                            for condition in self.conditions
                        }.items()
                    )
                ),
                "units_total": self.context.total_units,
                "eligibility": {
                    "Eligible": self.context.eligible_units,
                    "Ineligible": self.context.ineligible_units,
                    "Undetermined": self.context.undetermined_units,
                },
                "outcomes_total": self.context.engine_evaluated_outcomes,
                "caller_declared_outcomes": self.context.caller_declared_outcomes,
                "reused_existing": self.reused_existing,
            }
        )
        return summary


def _validate_request(request: object) -> AnalyzeFinancialDiscrepanciesRequest:
    if not isinstance(request, AnalyzeFinancialDiscrepanciesRequest):
        raise DiscrepancyAnalysisError(
            "request must be an AnalyzeFinancialDiscrepanciesRequest",
            stage="request_validation",
            matching_run_id=uuid.UUID(int=0),
        )
    if not isinstance(request.matching_run_id, uuid.UUID):
        raise DiscrepancyAnalysisError(
            "matching_run_id must be a UUID",
            stage="request_validation",
            matching_run_id=uuid.UUID(int=0),
        )
    return request


class AnalyzeFinancialDiscrepanciesUseCase:
    """Derive and persist observable financial conditions for one finalized run."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(
        self, request: AnalyzeFinancialDiscrepanciesRequest
    ) -> AnalyzeFinancialDiscrepanciesResult:
        validated = _validate_request(request)
        run_id = validated.matching_run_id

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise DiscrepancyAnalysisError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=run_id,
            ) from exc

        matching_repository = MatchingRepository(session_factory)
        ingestion_repository = IngestionRepository(session_factory)
        try:
            run = matching_repository.get_run(run_id)
        except MatchingRunStateError as exc:
            raise DiscrepancyAnalysisError(
                f"could not read matching run: {exc}",
                stage="run_state",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise DiscrepancyAnalysisError(
                f"could not read matching run: {exc}",
                stage="run_state",
                matching_run_id=run_id,
            ) from exc
        if run is None:
            raise DiscrepancyAnalysisError(
                f"matching run not found: {run_id}",
                stage="run_state",
                matching_run_id=run_id,
            )
        if run.run_status == "RUNNING" or run.finalized_at is None:
            raise DiscrepancyAnalysisError(
                f"matching run is not finalized: {run.run_status}",
                stage="run_state",
                matching_run_id=run_id,
            )

        rule_record = ingestion_repository.get_rule_configuration_version(run.rule_version_id)
        if rule_record is None:
            raise DiscrepancyAnalysisError(
                f"rule configuration version not found: {run.rule_version_id}",
                stage="rule_validation",
                matching_run_id=run_id,
            )
        try:
            validate_matching_rule_payload(
                rule_record.definition_payload,
                configuration_format_version=rule_record.configuration_format_version,
            )
        except MatchingRuleValidationError as exc:
            raise DiscrepancyAnalysisError(
                f"matching run rule version is not a valid matching rule: {exc}",
                stage="rule_validation",
                matching_run_id=run_id,
            ) from exc
        if (
            ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS.value
            in run.declared_boundaries
        ):
            raise DiscrepancyAnalysisError(
                "Gateway Settlements ↔ Bank Transactions is deferred and cannot be analyzed",
                stage="boundary_validation",
                matching_run_id=run_id,
            )

        repository = FinancialDiscrepancyRepository(session_factory)
        try:
            context = repository.load_analysis_context(run_id)
        except FinancialDiscrepancyPersistenceError as exc:
            raise DiscrepancyAnalysisError(
                f"could not read persisted matching outcomes: {exc}",
                stage="context_read",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise DiscrepancyAnalysisError(
                f"could not read persisted matching outcomes: {exc}",
                stage="context_read",
                matching_run_id=run_id,
            ) from exc

        try:
            facts = CanonicalRecordReadRepository(
                session_factory
            ).list_facts_for_canonicalization_run(run.canonicalization_run_id)
        except (CanonicalReadError, MatchingPersistenceError) as exc:
            raise DiscrepancyAnalysisError(
                f"could not read canonical records: {exc}",
                stage="canonical_read",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise DiscrepancyAnalysisError(
                f"could not read canonical records: {exc}",
                stage="canonical_read",
                matching_run_id=run_id,
            ) from exc

        try:
            analysis = analyze_outcomes(
                run_id=run_id,
                comparisons=context.comparisons,
                facts=facts,
            )
        except DiscrepancyContractError as exc:
            raise DiscrepancyAnalysisError(
                f"financial discrepancy analysis rejected its input: {exc}",
                stage="analysis",
                matching_run_id=run_id,
            ) from exc

        try:
            recorded_at = self._clock()
        except Exception as exc:
            raise DiscrepancyAnalysisError(
                f"could not read analysis time: {exc}",
                stage="request_validation",
                matching_run_id=run_id,
            ) from exc
        if not isinstance(recorded_at, datetime) or recorded_at.tzinfo is None:
            raise DiscrepancyAnalysisError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                matching_run_id=run_id,
            )

        try:
            persisted = repository.persist_analysis(
                matching_run_id=run_id,
                conditions=analysis.conditions,
                recorded_at=recorded_at,
            )
        except FinancialDiscrepancyPersistenceError as exc:
            raise DiscrepancyAnalysisError(
                f"could not persist financial conditions atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc
        except Exception as exc:
            raise DiscrepancyAnalysisError(
                f"could not persist financial conditions atomically: {exc}",
                stage="persistence",
                matching_run_id=run_id,
            ) from exc

        return AnalyzeFinancialDiscrepanciesResult(
            matching_run_id=run_id,
            conditions=persisted.conditions,
            context=context,
            analysis=analysis,
            reused_existing=persisted.reused_existing,
        )


def analyze_financial_discrepancies(
    request: AnalyzeFinancialDiscrepanciesRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> AnalyzeFinancialDiscrepanciesResult:
    """Run one discrepancy analysis with default application wiring."""
    return AnalyzeFinancialDiscrepanciesUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "AnalyzeFinancialDiscrepanciesRequest",
    "AnalyzeFinancialDiscrepanciesResult",
    "AnalyzeFinancialDiscrepanciesUseCase",
    "DiscrepancyAnalysisError",
    "analyze_financial_discrepancies",
]
