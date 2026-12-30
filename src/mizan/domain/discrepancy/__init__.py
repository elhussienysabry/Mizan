"""Pure domain contracts and analysis for observable financial conditions."""

from mizan.domain.discrepancy.analyzer import analyze_financial_discrepancies
from mizan.domain.discrepancy.contracts import (
    AMOUNT_DIFFERENCE_ROLES,
    MISSING_COUNTERPART_ROLES,
    UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    UNRESOLVED_MISSING_COUNTERPART,
    AmountAvailability,
    DiscrepancyComparison,
    DiscrepancyContractError,
    DiscrepancyError,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
    FinancialDiscrepancyAnalysisResult,
    FinancialDiscrepancyCondition,
)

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
    "analyze_financial_discrepancies",
]
