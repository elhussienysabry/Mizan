"""Execute one Phase 8.8 matching run end to end."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.finalize_matching_run import (
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
    MatchingRunFinalizationError,
    MatchingRunFinalizationResult,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.domain.matching.engine import EngineEvaluationResult, evaluate_matching_run
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.canonical_read import (
    CanonicalReadError,
    CanonicalRecordReadRepository,
)
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
)
from mizan.infrastructure.database.repositories.matching_engine import (
    MatchingEngineRepository,
    PersistedEngineResult,
)
from mizan.infrastructure.processing.matching_rules import (
    resolve_matching_scopes,
    validate_matching_rule_payload,
)


class MatchingRunExecutionError(RuntimeError):
    """Raised when the engine cannot evaluate or persist one matching run."""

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
class ExecuteMatchingRunRequest:
    matching_run_id: uuid.UUID
    finalize: bool = True


@dataclass(frozen=True)
class MatchingRunExecutionResult:
    matching_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    evaluation: EngineEvaluationResult
    persisted: PersistedEngineResult | None
    finalization: MatchingRunFinalizationResult | None
    run_status: str

    @property
    def summary(self) -> dict[str, object]:
        summary = self.evaluation.summary()
        summary["run_status"] = self.run_status
        return summary


class ExecuteMatchingRunUseCase:
    """Load validated context, evaluate, persist atomically, and finalize."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(self, request: ExecuteMatchingRunRequest) -> MatchingRunExecutionResult:
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise MatchingRunExecutionError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=request.matching_run_id,
            ) from exc

        matching_repository = MatchingRepository(session_factory)
        ingestion_repository = IngestionRepository(session_factory)

        run = matching_repository.get_run(request.matching_run_id)
        if run is None:
            raise MatchingRunExecutionError(
                f"matching run not found: {request.matching_run_id}",
                stage="context_resolution",
                matching_run_id=request.matching_run_id,
            )
        if run.run_status != "RUNNING" or run.finalized_at is not None:
            raise MatchingRunExecutionError(
                f"matching run is not RUNNING: {run.run_status}",
                stage="run_state",
                matching_run_id=request.matching_run_id,
            )

        rule_record = ingestion_repository.get_rule_configuration_version(run.rule_version_id)
        if rule_record is None:
            raise MatchingRunExecutionError(
                f"rule configuration version not found: {run.rule_version_id}",
                stage="rule_validation",
                matching_run_id=request.matching_run_id,
            )
        try:
            rule_set = validate_matching_rule_payload(
                rule_record.definition_payload,
                configuration_format_version=rule_record.configuration_format_version,
            )
        except MatchingRuleValidationError as exc:
            raise MatchingRunExecutionError(
                f"matching run rule version is not a valid matching rule: {exc}",
                stage="rule_validation",
                matching_run_id=request.matching_run_id,
            ) from exc

        declared = tuple(ReconciliationBoundary(value) for value in run.declared_boundaries)
        for boundary in declared:
            if boundary is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
                raise MatchingRunExecutionError(
                    "Gateway Settlements ↔ Bank Transactions is deferred and cannot execute",
                    stage="boundary_validation",
                    matching_run_id=request.matching_run_id,
                )

        snapshot = ingestion_repository.get_snapshot(run.snapshot_id)
        if snapshot is None:
            raise MatchingRunExecutionError(
                f"input snapshot not found: {run.snapshot_id}",
                stage="scope_validation",
                matching_run_id=request.matching_run_id,
            )
        try:
            resolved_scopes = resolve_matching_scopes(
                rule_set=rule_set,
                snapshot_files=snapshot.files,
                declared_boundaries=declared,
            )
        except MatchingRuleValidationError as exc:
            raise MatchingRunExecutionError(
                f"matching scope validation failed: {exc}",
                stage="scope_validation",
                matching_run_id=request.matching_run_id,
            ) from exc

        try:
            facts = CanonicalRecordReadRepository(
                session_factory
            ).list_facts_for_canonicalization_run(run.canonicalization_run_id)
        except (CanonicalReadError, MatchingPersistenceError) as exc:
            raise MatchingRunExecutionError(
                f"could not read canonical records: {exc}",
                stage="canonical_read",
                matching_run_id=request.matching_run_id,
            ) from exc
        except Exception as exc:
            raise MatchingRunExecutionError(
                f"could not read canonical records: {exc}",
                stage="canonical_read",
                matching_run_id=request.matching_run_id,
            ) from exc

        try:
            evaluation = evaluate_matching_run(
                run_id=run.matching_run_id,
                rule_set=rule_set,
                facts=facts,
                scope_by_file_id=resolved_scopes.scope_by_file_id,
                declared_boundaries=declared,
            )
        except ValueError as exc:
            raise MatchingRunExecutionError(
                f"matching evaluation rejected its context: {exc}",
                stage="boundary_validation",
                matching_run_id=request.matching_run_id,
            ) from exc

        recorded_at = self._clock()
        if recorded_at.tzinfo is None:
            raise MatchingRunExecutionError(
                "clock must return a timezone-aware datetime",
                stage="request_validation",
                matching_run_id=request.matching_run_id,
            )

        persisted: PersistedEngineResult | None = None
        execution_failure: str | None = None
        if evaluation.unit_results:
            try:
                persisted = MatchingEngineRepository(session_factory).persist_evaluation_result(
                    matching_run_id=run.matching_run_id,
                    result=evaluation,
                    recorded_at=recorded_at,
                )
            except MatchingRuleValidationError as exc:
                raise MatchingRunExecutionError(
                    f"engine persistence rejected its context: {exc}",
                    stage="persistence",
                    matching_run_id=request.matching_run_id,
                ) from exc
            except MatchingPersistenceError as exc:
                raise MatchingRunExecutionError(
                    f"could not persist engine results atomically: {exc}",
                    stage="persistence",
                    matching_run_id=request.matching_run_id,
                ) from exc
            except Exception as exc:
                raise MatchingRunExecutionError(
                    f"could not persist engine results atomically: {exc}",
                    stage="persistence",
                    matching_run_id=request.matching_run_id,
                ) from exc
        else:
            execution_failure = "no comparison units were prepared for the declared boundaries"

        finalization: MatchingRunFinalizationResult | None = None
        if request.finalize:
            try:
                finalization = FinalizeMatchingRunUseCase(
                    session_factory=session_factory,
                    clock=self._clock,
                ).execute(
                    FinalizeMatchingRunRequest(
                        matching_run_id=run.matching_run_id,
                        execution_failure=execution_failure,
                    )
                )
            except MatchingRunFinalizationError as exc:
                raise MatchingRunExecutionError(
                    f"could not finalize matching run: {exc}",
                    stage="finalization",
                    matching_run_id=request.matching_run_id,
                ) from exc

        return MatchingRunExecutionResult(
            matching_run_id=run.matching_run_id,
            rule_version_id=run.rule_version_id,
            evaluation=evaluation,
            persisted=persisted,
            finalization=finalization,
            run_status=finalization.run_status if finalization is not None else "RUNNING",
        )


def execute_matching_run(
    request: ExecuteMatchingRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> MatchingRunExecutionResult:
    """Execute one matching run with application defaults."""
    return ExecuteMatchingRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "ExecuteMatchingRunRequest",
    "ExecuteMatchingRunUseCase",
    "MatchingRunExecutionError",
    "MatchingRunExecutionResult",
    "execute_matching_run",
]
