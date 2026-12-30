"""Pure contracts for observable financial conditions derived from matching results.

These contracts do not redefine matching dispositions, eligibility, or exclusions.
They record only observable conditions linked to engine-evaluated boundary
outcomes and preserve exact `EGP` Decimal amounts and evidence states. They make
no claim of loss, error, fraud, root cause, or automatic financial action.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    ComparisonUnitMember,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    UnitEligibility,
)


class DiscrepancyError(RuntimeError):
    """Base error for financial discrepancy contract failures."""


class DiscrepancyContractError(DiscrepancyError):
    """Raised when a financial condition or analysis context is structurally invalid."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise DiscrepancyContractError(message)


def _require_text(value: str | None, field_name: str) -> None:
    _require(value is None or bool(value.strip()), f"{field_name} must not be blank")


class FinancialConditionCategory(StrEnum):
    """Observable, neutral condition categories supported by Phase 8.9.

    These are structural observations linked to matching reasons. They are not
    approved taxonomy classifications, root causes, or loss conclusions.
    """

    AMOUNT_DIFFERENCE = "amount_difference_observed"
    MISSING_COUNTERPART = "missing_counterpart_observed"
    AMBIGUOUS_RELATIONSHIP = "ambiguous_relationship_unresolved"


class FinancialAmountRole(StrEnum):
    """Distinct roles for amounts attached to one observable condition."""

    FIRST_STAGE_AMOUNT = "first_stage_amount"
    SECOND_STAGE_AMOUNT = "second_stage_amount"
    AMOUNT_DIFFERENCE = "amount_difference"
    PRESENT_RECORD_AMOUNT = "present_record_amount"
    MISSING_COUNTERPART_AMOUNT = "missing_counterpart_amount"


class AmountAvailability(StrEnum):
    """Whether an exact amount value is available for a condition role."""

    AVAILABLE = "available"
    MISSING = "missing"
    UNAVAILABLE = "unavailable"


AMOUNT_DIFFERENCE_ROLES: tuple[FinancialAmountRole, ...] = (
    FinancialAmountRole.FIRST_STAGE_AMOUNT,
    FinancialAmountRole.SECOND_STAGE_AMOUNT,
    FinancialAmountRole.AMOUNT_DIFFERENCE,
)
MISSING_COUNTERPART_ROLES: tuple[FinancialAmountRole, ...] = (
    FinancialAmountRole.PRESENT_RECORD_AMOUNT,
    FinancialAmountRole.MISSING_COUNTERPART_AMOUNT,
)

UNRESOLVED_MISSING_COUNTERPART = "missing_counterpart_financial_conclusion_unresolved"
UNRESOLVED_AMBIGUOUS_RELATIONSHIP = "ambiguous_candidates_prevent_financial_comparison"


@dataclass(frozen=True)
class FinancialConditionAmount:
    """One typed exact-decimal amount role attached to a condition."""

    amount_id: uuid.UUID
    condition_id: uuid.UUID
    amount_role: FinancialAmountRole
    component_kind: str | None = None
    amount_value: Decimal | None = None
    currency: str = "EGP"
    availability: AmountAvailability = AmountAvailability.AVAILABLE

    def __post_init__(self) -> None:
        _require(
            isinstance(self.amount_role, FinancialAmountRole),
            f"unsupported amount role: {self.amount_role!r}",
        )
        _require(
            isinstance(self.availability, AmountAvailability),
            f"unsupported amount availability: {self.availability!r}",
        )
        _require(self.currency == "EGP", "financial condition amounts must use EGP only")
        _require_text(self.component_kind, "component_kind")
        if self.availability is AmountAvailability.AVAILABLE:
            _require(
                isinstance(self.amount_value, Decimal),
                "an available amount requires an exact Decimal value",
            )
            assert isinstance(self.amount_value, Decimal)
            _require(self.amount_value.is_finite(), "amount value must be finite")
        else:
            _require(
                self.amount_value is None,
                "missing or unavailable amounts must not carry a fabricated value",
            )


@dataclass(frozen=True)
class FinancialDiscrepancyCondition:
    """One observable financial condition linked to one boundary outcome.

    The condition never replaces the matching disposition. It carries no root
    cause, severity, loss value, or automatic adjustment.
    """

    condition_id: uuid.UUID
    run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    category: FinancialConditionCategory
    unresolved_marker: str | None = None
    amounts: tuple[FinancialConditionAmount, ...] = ()

    def __post_init__(self) -> None:
        _require(
            isinstance(self.category, FinancialConditionCategory),
            f"unsupported condition category: {self.category!r}",
        )
        _require_text(self.unresolved_marker, "unresolved_marker")
        for amount in self.amounts:
            _require(
                amount.condition_id == self.condition_id,
                "every condition amount must belong to its condition",
            )
        roles = [amount.amount_role for amount in self.amounts]
        _require(len(roles) == len(set(roles)), "a condition must not repeat an amount role")

        if self.category is FinancialConditionCategory.AMOUNT_DIFFERENCE:
            _require(
                self.unresolved_marker is None,
                "an observed amount difference carries no unresolved classification marker",
            )
            _require(
                set(roles) == set(AMOUNT_DIFFERENCE_ROLES),
                "an observed amount difference requires both compared amounts and the "
                "exact difference",
            )
            _require(
                all(amount.availability is AmountAvailability.AVAILABLE for amount in self.amounts),
                "every amount-difference amount must be available",
            )
            values = {amount.amount_role: amount.amount_value for amount in self.amounts}
            first = values[FinancialAmountRole.FIRST_STAGE_AMOUNT]
            second = values[FinancialAmountRole.SECOND_STAGE_AMOUNT]
            difference = values[FinancialAmountRole.AMOUNT_DIFFERENCE]
            assert first is not None and second is not None and difference is not None
            _require(
                difference == first - second,
                "the exact amount difference must equal first-stage minus second-stage amount",
            )
            _require(difference != Decimal("0"), "an observed amount difference must be non-zero")
        elif self.category is FinancialConditionCategory.MISSING_COUNTERPART:
            _require(
                self.unresolved_marker == UNRESOLVED_MISSING_COUNTERPART,
                "a missing-counterpart condition requires the approved unresolved marker",
            )
            _require(
                set(roles) == set(MISSING_COUNTERPART_ROLES),
                "a missing-counterpart condition requires the present amount and "
                "missing counterpart role",
            )
            by_role = {amount.amount_role: amount for amount in self.amounts}
            _require(
                by_role[FinancialAmountRole.PRESENT_RECORD_AMOUNT].availability
                is AmountAvailability.AVAILABLE,
                "the present record amount must be available",
            )
            _require(
                by_role[FinancialAmountRole.MISSING_COUNTERPART_AMOUNT].availability
                in (AmountAvailability.MISSING, AmountAvailability.UNAVAILABLE),
                "the missing counterpart amount must not be marked available",
            )
        else:
            _require(
                self.unresolved_marker == UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
                "an ambiguous-relationship condition requires the approved unresolved marker",
            )
            _require(
                not self.amounts,
                "an ambiguous relationship carries no financial amount comparison",
            )


@dataclass(frozen=True)
class DiscrepancyComparison:
    """One persisted engine-evaluated outcome and its comparison-unit context."""

    comparison_unit_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    boundary: ReconciliationBoundary
    eligibility: UnitEligibility
    disposition: BoundaryDisposition
    disposition_provenance: ProvenanceSource
    reason_code: str | None
    unresolved_marker: str | None
    members: tuple[ComparisonUnitMember, ...]

    def __post_init__(self) -> None:
        _require(
            isinstance(self.boundary, ReconciliationBoundary),
            f"unsupported boundary: {self.boundary!r}",
        )
        _require(
            isinstance(self.eligibility, UnitEligibility),
            f"unsupported eligibility: {self.eligibility!r}",
        )
        _require(
            isinstance(self.disposition, BoundaryDisposition),
            f"unsupported disposition: {self.disposition!r}",
        )
        _require(
            isinstance(self.disposition_provenance, ProvenanceSource),
            f"unsupported disposition provenance: {self.disposition_provenance!r}",
        )
        _require_text(self.reason_code, "reason_code")
        _require_text(self.unresolved_marker, "unresolved_marker")
        _require(bool(self.members), "a discrepancy comparison requires unit members")
        record_ids = [member.canonical_record_id for member in self.members]
        _require(
            len(record_ids) == len(set(record_ids)),
            "a discrepancy comparison must not repeat a canonical record",
        )
        for member in self.members:
            allowed_types = (
                self.boundary.first_stage_record_types
                if member.side is MemberSide.FIRST_STAGE
                else self.boundary.second_stage_record_types
            )
            _require(
                member.canonical_record_type in allowed_types,
                f"member type {member.canonical_record_type!r} does not belong to "
                f"the {member.side.value} side of {self.boundary.label}",
            )


@dataclass(frozen=True)
class FinancialDiscrepancyAnalysisResult:
    """Pure analysis result containing derived observable conditions only."""

    run_id: uuid.UUID
    conditions: tuple[FinancialDiscrepancyCondition, ...]
    comparisons_analyzed: int

    @property
    def summary(self) -> dict[str, object]:
        category_counts: dict[str, int] = {}
        for condition in self.conditions:
            key = condition.category.value
            category_counts[key] = category_counts.get(key, 0) + 1
        return {
            "matching_run_id": str(self.run_id),
            "comparisons_analyzed": self.comparisons_analyzed,
            "conditions_total": len(self.conditions),
            "condition_categories": dict(sorted(category_counts.items())),
        }


__all__ = [
    "AMOUNT_DIFFERENCE_ROLES",
    "MISSING_COUNTERPART_ROLES",
    "UNRESOLVED_AMBIGUOUS_RELATIONSHIP",
    "UNRESOLVED_MISSING_COUNTERPART",
    "AmountAvailability",
    "DiscrepancyComparison",
    "DiscrepancyContractError",
    "DiscrepancyError",
    "FinancialAmountRole",
    "FinancialConditionAmount",
    "FinancialConditionCategory",
    "FinancialDiscrepancyAnalysisResult",
    "FinancialDiscrepancyCondition",
]
