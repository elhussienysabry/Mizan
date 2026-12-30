"""Read and atomic insert-only persistence for financial discrepancy conditions.

The repository reads persisted matching units and engine-evaluated outcomes
without changing them. It persists derived observable conditions in one
transaction under the matching-run parent lock. Repeated analysis of the same
run returns the existing conditions without inserting duplicates.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.discrepancy.contracts import (
    AmountAvailability,
    DiscrepancyComparison,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
    FinancialDiscrepancyCondition,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    ComparisonUnitMember,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    UnitEligibility,
)
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import CanonicalRecord
from mizan.infrastructure.database.models.discrepancy import (
    FinancialConditionAmount as FinancialConditionAmountModel,
)
from mizan.infrastructure.database.models.discrepancy import (
    FinancialDiscrepancyCondition as FinancialDiscrepancyConditionModel,
)
from mizan.infrastructure.database.models.ingestion import RuleConfigurationVersion
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    EvidencePacket,
    MatchingRun,
)
from mizan.infrastructure.database.models.matching import ComparisonUnit as ComparisonUnitModel
from mizan.infrastructure.database.models.matching import (
    ComparisonUnitMember as ComparisonUnitMemberModel,
)
from mizan.infrastructure.processing.matching_rules import validate_matching_rule_payload


class FinancialDiscrepancyPersistenceError(RuntimeError):
    """Base error for financial condition persistence and reads."""


class FinancialDiscrepancyIntegrityError(FinancialDiscrepancyPersistenceError):
    """Raised when condition data violates a run, outcome, or context invariant."""


class FinancialDiscrepancyStateError(FinancialDiscrepancyPersistenceError):
    """Raised when the matching run is missing or is not finalized."""


@dataclass(frozen=True)
class MatchingRunAnalysisContext:
    """Persisted matching-unit and engine-evaluated outcome context for one run."""

    matching_run_id: uuid.UUID
    comparisons: tuple[DiscrepancyComparison, ...]
    total_units: int
    eligible_units: int
    ineligible_units: int
    undetermined_units: int
    engine_evaluated_outcomes: int
    caller_declared_outcomes: int


@dataclass(frozen=True)
class PersistedFinancialDiscrepancyCondition:
    """Stored condition with its resolved amount roles and recording time."""

    condition_id: uuid.UUID
    matching_run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    category: FinancialConditionCategory
    unresolved_marker: str | None
    recorded_at: datetime
    amounts: tuple[FinancialConditionAmount, ...]


@dataclass(frozen=True)
class PersistedDiscrepancyAnalysis:
    """Result of one persistence call, including idempotent reuse."""

    matching_run_id: uuid.UUID
    conditions: tuple[PersistedFinancialDiscrepancyCondition, ...]
    reused_existing: bool


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise FinancialDiscrepancyIntegrityError(message)


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(
        isinstance(value, datetime) and value.tzinfo is not None,
        f"{field_name} must carry a time zone",
    )


_ROLE_ORDER = {role.value: index for index, role in enumerate(FinancialAmountRole)}


def _require_analyzable_run(
    session: Session,
    run: MatchingRun,
) -> None:
    """Require a finalized run bound to one valid Phase 8.8 matching rule."""
    if run.run_status == "RUNNING" or run.finalized_at is None:
        raise FinancialDiscrepancyStateError(
            "matching run must be finalized before financial discrepancy analysis"
        )
    rule_version = session.get(RuleConfigurationVersion, run.rule_version_id)
    _require(
        rule_version is not None,
        f"rule configuration version not found: {run.rule_version_id}",
    )
    assert rule_version is not None
    try:
        validate_matching_rule_payload(
            rule_version.definition_payload,
            configuration_format_version=rule_version.configuration_format_version,
        )
    except MatchingRuleValidationError as exc:
        raise FinancialDiscrepancyIntegrityError(
            f"matching run context is not a valid Phase 8.8 matching context: {exc}"
        ) from exc
    if ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS.value in set(
        run.declared_boundaries
    ):
        raise FinancialDiscrepancyIntegrityError(
            "deferred Gateway Settlements ↔ Bank Transactions boundary cannot be analyzed"
        )


class FinancialDiscrepancyRepository:
    """Read matching context and persist observable financial conditions."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def load_analysis_context(self, matching_run_id: uuid.UUID) -> MatchingRunAnalysisContext:
        """Load persisted units and engine-evaluated outcomes without modification."""
        with self._session_factory() as session:
            run = session.get(MatchingRun, matching_run_id)
            if run is None:
                raise FinancialDiscrepancyStateError(f"matching run not found: {matching_run_id}")
            _require_analyzable_run(session, run)
            units = list(
                session.scalars(
                    select(ComparisonUnitModel)
                    .where(ComparisonUnitModel.matching_run_id == matching_run_id)
                    .order_by(
                        ComparisonUnitModel.boundary,
                        ComparisonUnitModel.comparison_unit_id,
                    )
                ).all()
            )
            member_rows = session.execute(
                select(
                    ComparisonUnitMemberModel.comparison_unit_id,
                    ComparisonUnitMemberModel.canonical_record_id,
                    CanonicalRecord.canonical_record_type,
                )
                .join(
                    CanonicalRecord,
                    CanonicalRecord.canonical_record_id
                    == ComparisonUnitMemberModel.canonical_record_id,
                )
                .where(ComparisonUnitMemberModel.matching_run_id == matching_run_id)
                .order_by(
                    ComparisonUnitMemberModel.comparison_unit_id,
                    ComparisonUnitMemberModel.canonical_record_id,
                )
            ).all()
            members_by_unit: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {}
            for unit_id, record_id, record_type in member_rows:
                members_by_unit.setdefault(unit_id, []).append((record_id, record_type))

            outcomes = list(
                session.scalars(
                    select(BoundaryOutcome)
                    .where(BoundaryOutcome.matching_run_id == matching_run_id)
                    .order_by(
                        BoundaryOutcome.boundary,
                        BoundaryOutcome.comparison_unit_id,
                        BoundaryOutcome.boundary_outcome_id,
                    )
                ).all()
            )
            outcome_by_unit = {outcome.comparison_unit_id: outcome for outcome in outcomes}
            packet_outcome_ids = set(
                session.scalars(
                    select(EvidencePacket.boundary_outcome_id).where(
                        EvidencePacket.matching_run_id == matching_run_id
                    )
                ).all()
            )
            for outcome in outcomes:
                _require(
                    outcome.boundary_outcome_id in packet_outcome_ids,
                    "every analyzed boundary outcome requires an evidence packet",
                )

            comparisons: list[DiscrepancyComparison] = []
            for unit in units:
                outcome = outcome_by_unit.get(unit.comparison_unit_id)
                if outcome is None:
                    continue
                _require(
                    unit.boundary == outcome.boundary,
                    "boundary outcome boundary must match its comparison unit",
                )
                boundary = ReconciliationBoundary(unit.boundary)
                if boundary is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
                    raise FinancialDiscrepancyIntegrityError("deferred boundary cannot be analyzed")
                if outcome.disposition_provenance != ProvenanceSource.ENGINE_EVALUATED.value:
                    raise FinancialDiscrepancyIntegrityError(
                        "financial discrepancy analysis only accepts engine_evaluated outcomes"
                    )
                members: list[ComparisonUnitMember] = []
                for record_id, record_type in members_by_unit.get(unit.comparison_unit_id, []):
                    if record_type in boundary.first_stage_record_types:
                        side = MemberSide.FIRST_STAGE
                    elif record_type in boundary.second_stage_record_types:
                        side = MemberSide.SECOND_STAGE
                    else:
                        raise FinancialDiscrepancyIntegrityError(
                            "comparison unit member type does not belong to its boundary side"
                        )
                    members.append(
                        ComparisonUnitMember(
                            canonical_record_id=record_id,
                            canonical_record_type=record_type,
                            side=side,
                        )
                    )
                comparisons.append(
                    DiscrepancyComparison(
                        comparison_unit_id=unit.comparison_unit_id,
                        boundary_outcome_id=outcome.boundary_outcome_id,
                        boundary=boundary,
                        eligibility=UnitEligibility(unit.eligibility_state),
                        disposition=BoundaryDisposition(outcome.disposition),
                        disposition_provenance=ProvenanceSource(outcome.disposition_provenance),
                        reason_code=outcome.reason_code,
                        unresolved_marker=outcome.unresolved_marker,
                        members=tuple(members),
                    )
                )

            eligible = sum(
                1 for unit in units if unit.eligibility_state == UnitEligibility.ELIGIBLE.value
            )
            ineligible = sum(
                1 for unit in units if unit.eligibility_state == UnitEligibility.INELIGIBLE.value
            )
            undetermined = sum(
                1 for unit in units if unit.eligibility_state == UnitEligibility.UNDETERMINED.value
            )
            engine_outcomes = sum(
                1
                for outcome in outcomes
                if outcome.disposition_provenance == ProvenanceSource.ENGINE_EVALUATED.value
            )
            return MatchingRunAnalysisContext(
                matching_run_id=matching_run_id,
                comparisons=tuple(comparisons),
                total_units=len(units),
                eligible_units=eligible,
                ineligible_units=ineligible,
                undetermined_units=undetermined,
                engine_evaluated_outcomes=engine_outcomes,
                caller_declared_outcomes=len(outcomes) - engine_outcomes,
            )

    def persist_analysis(
        self,
        *,
        matching_run_id: uuid.UUID,
        conditions: tuple[FinancialDiscrepancyCondition, ...],
        recorded_at: datetime,
    ) -> PersistedDiscrepancyAnalysis:
        """Persist one analysis atomically; return existing rows when already stored."""
        _require_timezone(recorded_at, "recorded_at")
        condition_ids = [condition.condition_id for condition in conditions]
        _require(
            len(condition_ids) == len(set(condition_ids)),
            "an analysis batch must not repeat a condition identity",
        )
        outcome_categories = [
            (condition.boundary_outcome_id, condition.category) for condition in conditions
        ]
        _require(
            len(outcome_categories) == len(set(outcome_categories)),
            "an analysis batch must not repeat an outcome category",
        )
        amount_ids = [amount.amount_id for condition in conditions for amount in condition.amounts]
        _require(
            len(amount_ids) == len(set(amount_ids)),
            "an analysis batch must not repeat an amount identity",
        )
        for condition in conditions:
            _require(
                condition.run_id == matching_run_id,
                "every condition must belong to the analyzed matching run",
            )
            _require(
                condition.boundary_outcome_id is not None,
                "every condition requires a boundary outcome",
            )

        with session_scope(self._session_factory) as session:
            run = session.scalars(
                select(MatchingRun)
                .where(MatchingRun.matching_run_id == matching_run_id)
                .with_for_update()
            ).one_or_none()
            if run is None:
                raise FinancialDiscrepancyStateError(f"matching run not found: {matching_run_id}")
            _require_analyzable_run(session, run)

            existing = self._load_conditions(session, run.matching_run_id)
            if existing:
                return PersistedDiscrepancyAnalysis(
                    matching_run_id=run.matching_run_id,
                    conditions=existing,
                    reused_existing=True,
                )

            outcome_rows = {
                row.boundary_outcome_id: row
                for row in session.scalars(
                    select(BoundaryOutcome).where(
                        BoundaryOutcome.matching_run_id == run.matching_run_id
                    )
                ).all()
            }
            unit_rows = session.execute(
                select(
                    ComparisonUnitModel.comparison_unit_id,
                    ComparisonUnitModel.eligibility_state,
                    ComparisonUnitModel.boundary,
                ).where(ComparisonUnitModel.matching_run_id == run.matching_run_id)
            ).all()
            unit_eligibility = {row[0]: (row[1], row[2]) for row in unit_rows}
            packet_outcome_ids = set(
                session.scalars(
                    select(EvidencePacket.boundary_outcome_id).where(
                        EvidencePacket.matching_run_id == run.matching_run_id
                    )
                ).all()
            )
            for condition in conditions:
                outcome = outcome_rows.get(condition.boundary_outcome_id)
                _require(
                    outcome is not None,
                    "condition must reference a boundary outcome in the same matching run",
                )
                assert outcome is not None
                _require(
                    outcome.disposition_provenance == ProvenanceSource.ENGINE_EVALUATED.value,
                    "condition must reference an engine_evaluated boundary outcome",
                )
                _require(
                    condition.boundary_outcome_id in packet_outcome_ids,
                    "condition boundary outcome requires an evidence packet",
                )
                unit_row = unit_eligibility.get(outcome.comparison_unit_id)
                _require(
                    unit_row is not None,
                    "condition boundary outcome requires its comparison unit",
                )
                assert unit_row is not None
                unit_eligibility_state, unit_boundary = unit_row
                _require(
                    unit_eligibility_state == UnitEligibility.ELIGIBLE.value,
                    "condition boundary outcome must belong to an eligible comparison unit",
                )
                _require(
                    unit_boundary == outcome.boundary,
                    "boundary outcome boundary must match its comparison unit",
                )
                if condition.category is FinancialConditionCategory.AMOUNT_DIFFERENCE:
                    _require(
                        outcome.disposition == BoundaryDisposition.UNMATCHED_EXCEPTION.value
                        and outcome.reason_code == "amount_outside_tolerance",
                        "amount-difference condition requires approved amount_outside_tolerance "
                        "unmatched outcome",
                    )
                elif condition.category is FinancialConditionCategory.MISSING_COUNTERPART:
                    _require(
                        outcome.disposition == BoundaryDisposition.UNMATCHED_EXCEPTION.value
                        and outcome.reason_code == "no_exact_key_counterpart",
                        "missing-counterpart condition requires approved "
                        "no_exact_key_counterpart unmatched outcome",
                    )
                else:
                    _require(
                        outcome.disposition == BoundaryDisposition.AMBIGUOUS_CANDIDATE.value,
                        "ambiguous-relationship condition requires an ambiguous outcome",
                    )

            for condition in conditions:
                session.add(
                    FinancialDiscrepancyConditionModel(
                        condition_id=condition.condition_id,
                        matching_run_id=run.matching_run_id,
                        boundary_outcome_id=condition.boundary_outcome_id,
                        category_code=condition.category.value,
                        unresolved_marker=condition.unresolved_marker,
                        recorded_at=recorded_at,
                    )
                )
                session.flush()
                for amount in condition.amounts:
                    session.add(
                        FinancialConditionAmountModel(
                            amount_id=amount.amount_id,
                            matching_run_id=run.matching_run_id,
                            condition_id=condition.condition_id,
                            amount_role=amount.amount_role.value,
                            component_kind=amount.component_kind,
                            amount_value=amount.amount_value,
                            currency=amount.currency,
                            availability=amount.availability.value,
                        )
                    )
            session.flush()
            persisted = self._load_conditions(session, run.matching_run_id)
            return PersistedDiscrepancyAnalysis(
                matching_run_id=run.matching_run_id,
                conditions=persisted,
                reused_existing=False,
            )

    def list_conditions(
        self, matching_run_id: uuid.UUID
    ) -> tuple[PersistedFinancialDiscrepancyCondition, ...]:
        """Read stored conditions for one matching run."""
        with self._session_factory() as session:
            return self._load_conditions(session, matching_run_id)

    def _load_conditions(
        self, session: Session, matching_run_id: uuid.UUID
    ) -> tuple[PersistedFinancialDiscrepancyCondition, ...]:
        condition_rows = list(
            session.scalars(
                select(FinancialDiscrepancyConditionModel)
                .where(FinancialDiscrepancyConditionModel.matching_run_id == matching_run_id)
                .order_by(
                    FinancialDiscrepancyConditionModel.boundary_outcome_id,
                    FinancialDiscrepancyConditionModel.category_code,
                )
            ).all()
        )
        amount_rows = list(
            session.scalars(
                select(FinancialConditionAmountModel)
                .where(FinancialConditionAmountModel.matching_run_id == matching_run_id)
                .order_by(
                    FinancialConditionAmountModel.condition_id,
                    FinancialConditionAmountModel.amount_role,
                )
            ).all()
        )
        amounts_by_condition: dict[uuid.UUID, list[FinancialConditionAmount]] = {}
        for row in amount_rows:
            amounts_by_condition.setdefault(row.condition_id, []).append(
                FinancialConditionAmount(
                    amount_id=row.amount_id,
                    condition_id=row.condition_id,
                    amount_role=FinancialAmountRole(row.amount_role),
                    component_kind=row.component_kind,
                    amount_value=row.amount_value,
                    currency=row.currency,
                    availability=AmountAvailability(row.availability),
                )
            )
        result: list[PersistedFinancialDiscrepancyCondition] = []
        for row in condition_rows:
            amounts = tuple(
                sorted(
                    amounts_by_condition.get(row.condition_id, []),
                    key=lambda amount: _ROLE_ORDER[amount.amount_role.value],
                )
            )
            result.append(
                PersistedFinancialDiscrepancyCondition(
                    condition_id=row.condition_id,
                    matching_run_id=row.matching_run_id,
                    boundary_outcome_id=row.boundary_outcome_id,
                    category=FinancialConditionCategory(row.category_code),
                    unresolved_marker=row.unresolved_marker,
                    recorded_at=row.recorded_at,
                    amounts=amounts,
                )
            )
        return tuple(result)


__all__ = [
    "FinancialDiscrepancyIntegrityError",
    "FinancialDiscrepancyPersistenceError",
    "FinancialDiscrepancyRepository",
    "FinancialDiscrepancyStateError",
    "MatchingRunAnalysisContext",
    "PersistedDiscrepancyAnalysis",
    "PersistedFinancialDiscrepancyCondition",
]
