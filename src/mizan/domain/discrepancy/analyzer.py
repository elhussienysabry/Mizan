"""Pure discrepancy-condition analysis over existing matching outcomes.

The analyzer reads engine-evaluated outcomes and canonical facts. It never
recomputes a matching decision, alters an outcome, or writes to source data. It
emits only observable conditions supported by approved matching rules:

* exact-key `amount_outside_tolerance` pairs become exact EGP amount differences;
* eligible one-sided `no_exact_key_counterpart` outcomes become missing-counterpart
  observations with the absent amount explicitly unavailable;
* `Ambiguous Candidate` outcomes become unresolved relationship observations with
  no amount comparison.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    UNRESOLVED_MISSING_COUNTERPART,
    AmountAvailability,
    DiscrepancyComparison,
    DiscrepancyContractError,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
    FinancialDiscrepancyAnalysisResult,
    FinancialDiscrepancyCondition,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    UnitEligibility,
)
from mizan.domain.matching.engine import (
    REASON_AMOUNT_OUTSIDE_TOLERANCE,
    REASON_NO_COUNTERPART,
    CanonicalRecordFacts,
    OrderFact,
    PaymentFact,
    RecordFact,
    SettlementBatchFact,
    SettlementLineFact,
)


@dataclass(frozen=True)
class _FactAmount:
    amount: Decimal
    currency: str


def _facts_by_record_id(facts: CanonicalRecordFacts) -> dict[uuid.UUID, RecordFact]:
    mapping: dict[uuid.UUID, RecordFact] = {}
    for collection in (
        facts.orders,
        facts.payments,
        facts.settlement_batches,
        facts.settlement_lines,
    ):
        for fact in collection:
            mapping[fact.canonical_record_id] = fact
    return mapping


def _amount_of(fact: RecordFact) -> _FactAmount:
    if isinstance(fact, OrderFact):
        return _FactAmount(fact.order_amount, fact.currency)
    if isinstance(fact, PaymentFact):
        return _FactAmount(fact.event_amount, fact.currency)
    if isinstance(fact, SettlementLineFact):
        return _FactAmount(fact.line_amount, fact.currency)
    if isinstance(fact, SettlementBatchFact):
        return _FactAmount(fact.net_payout, fact.currency)
    raise DiscrepancyContractError(f"unsupported canonical fact type: {type(fact).__name__}")


def _require_egp(amount: _FactAmount) -> bool:
    return amount.currency == "EGP" and amount.amount.is_finite()


def _new_amount(
    *,
    condition_id: uuid.UUID,
    role: FinancialAmountRole,
    value: Decimal | None,
    availability: AmountAvailability,
    id_factory: Callable[[], uuid.UUID],
) -> FinancialConditionAmount:
    return FinancialConditionAmount(
        amount_id=id_factory(),
        condition_id=condition_id,
        amount_role=role,
        amount_value=value,
        currency="EGP",
        availability=availability,
    )


def _condition_for_amount_difference(
    *,
    run_id: uuid.UUID,
    comparison: DiscrepancyComparison,
    facts: Mapping[uuid.UUID, RecordFact],
    id_factory: Callable[[], uuid.UUID],
) -> FinancialDiscrepancyCondition | None:
    first_members = [
        member for member in comparison.members if member.side is MemberSide.FIRST_STAGE
    ]
    second_members = [
        member for member in comparison.members if member.side is MemberSide.SECOND_STAGE
    ]
    if len(first_members) != 1 or len(second_members) != 1:
        return None
    first_fact = facts.get(first_members[0].canonical_record_id)
    second_fact = facts.get(second_members[0].canonical_record_id)
    if first_fact is None or second_fact is None:
        raise DiscrepancyContractError(
            "comparison outcome references a canonical record missing from the run facts"
        )
    first_amount = _amount_of(first_fact)
    second_amount = _amount_of(second_fact)
    if not (_require_egp(first_amount) and _require_egp(second_amount)):
        return None
    if first_amount.currency != second_amount.currency:
        return None
    # Sign convention: first_stage_amount minus second_stage_amount.
    difference = first_amount.amount - second_amount.amount
    if difference == Decimal("0"):
        return None

    condition_id = id_factory()
    amounts = (
        _new_amount(
            condition_id=condition_id,
            role=FinancialAmountRole.FIRST_STAGE_AMOUNT,
            value=first_amount.amount,
            availability=AmountAvailability.AVAILABLE,
            id_factory=id_factory,
        ),
        _new_amount(
            condition_id=condition_id,
            role=FinancialAmountRole.SECOND_STAGE_AMOUNT,
            value=second_amount.amount,
            availability=AmountAvailability.AVAILABLE,
            id_factory=id_factory,
        ),
        _new_amount(
            condition_id=condition_id,
            role=FinancialAmountRole.AMOUNT_DIFFERENCE,
            value=difference,
            availability=AmountAvailability.AVAILABLE,
            id_factory=id_factory,
        ),
    )
    return FinancialDiscrepancyCondition(
        condition_id=condition_id,
        run_id=run_id,
        boundary_outcome_id=comparison.boundary_outcome_id,
        category=FinancialConditionCategory.AMOUNT_DIFFERENCE,
        unresolved_marker=None,
        amounts=amounts,
    )


def _condition_for_missing_counterpart(
    *,
    run_id: uuid.UUID,
    comparison: DiscrepancyComparison,
    facts: Mapping[uuid.UUID, RecordFact],
    id_factory: Callable[[], uuid.UUID],
) -> FinancialDiscrepancyCondition | None:
    if len(comparison.members) != 1:
        return None
    member = comparison.members[0]
    fact = facts.get(member.canonical_record_id)
    if fact is None:
        raise DiscrepancyContractError(
            "comparison outcome references a canonical record missing from the run facts"
        )
    present_amount = _amount_of(fact)
    if not _require_egp(present_amount):
        return None

    condition_id = id_factory()
    amounts = (
        _new_amount(
            condition_id=condition_id,
            role=FinancialAmountRole.PRESENT_RECORD_AMOUNT,
            value=present_amount.amount,
            availability=AmountAvailability.AVAILABLE,
            id_factory=id_factory,
        ),
        _new_amount(
            condition_id=condition_id,
            role=FinancialAmountRole.MISSING_COUNTERPART_AMOUNT,
            value=None,
            availability=AmountAvailability.MISSING,
            id_factory=id_factory,
        ),
    )
    return FinancialDiscrepancyCondition(
        condition_id=condition_id,
        run_id=run_id,
        boundary_outcome_id=comparison.boundary_outcome_id,
        category=FinancialConditionCategory.MISSING_COUNTERPART,
        unresolved_marker=UNRESOLVED_MISSING_COUNTERPART,
        amounts=amounts,
    )


def _condition_for_ambiguous_relationship(
    *,
    run_id: uuid.UUID,
    comparison: DiscrepancyComparison,
    id_factory: Callable[[], uuid.UUID],
) -> FinancialDiscrepancyCondition:
    return FinancialDiscrepancyCondition(
        condition_id=id_factory(),
        run_id=run_id,
        boundary_outcome_id=comparison.boundary_outcome_id,
        category=FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
        unresolved_marker=UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
        amounts=(),
    )


def analyze_financial_discrepancies(
    *,
    run_id: uuid.UUID,
    comparisons: Sequence[DiscrepancyComparison],
    facts: CanonicalRecordFacts,
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> FinancialDiscrepancyAnalysisResult:
    """Derive observable conditions without recalculating matching decisions."""
    facts_by_id = _facts_by_record_id(facts)
    ordered = sorted(
        comparisons,
        key=lambda item: (
            item.boundary.value,
            str(item.comparison_unit_id),
            str(item.boundary_outcome_id),
        ),
    )
    conditions: list[FinancialDiscrepancyCondition] = []
    seen_outcomes: set[uuid.UUID] = set()

    for comparison in ordered:
        if comparison.boundary is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
            raise DiscrepancyContractError(
                "Gateway Settlements ↔ Bank Transactions is deferred and cannot be analyzed"
            )
        if comparison.disposition_provenance is not ProvenanceSource.ENGINE_EVALUATED:
            raise DiscrepancyContractError(
                "financial discrepancy analysis only reads engine_evaluated boundary outcomes"
            )
        if comparison.boundary_outcome_id in seen_outcomes:
            raise DiscrepancyContractError("analysis input repeats a boundary outcome")
        seen_outcomes.add(comparison.boundary_outcome_id)
        if comparison.eligibility is not UnitEligibility.ELIGIBLE:
            # A condition never upgrades ineligible or undetermined eligibility.
            continue

        condition: FinancialDiscrepancyCondition | None = None
        if comparison.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
            condition = _condition_for_ambiguous_relationship(
                run_id=run_id,
                comparison=comparison,
                id_factory=id_factory,
            )
        elif comparison.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION:
            if comparison.reason_code == REASON_AMOUNT_OUTSIDE_TOLERANCE:
                condition = _condition_for_amount_difference(
                    run_id=run_id,
                    comparison=comparison,
                    facts=facts_by_id,
                    id_factory=id_factory,
                )
            elif comparison.reason_code == REASON_NO_COUNTERPART:
                condition = _condition_for_missing_counterpart(
                    run_id=run_id,
                    comparison=comparison,
                    facts=facts_by_id,
                    id_factory=id_factory,
                )
        if condition is not None:
            conditions.append(condition)

    return FinancialDiscrepancyAnalysisResult(
        run_id=run_id,
        conditions=tuple(conditions),
        comparisons_analyzed=len(ordered),
    )


__all__ = ["analyze_financial_discrepancies"]
