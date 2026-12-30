"""Validated matching rule and scope contracts for Phase 8.8.

The rule version is immutable configuration. It declares the approved exact
keys, currency, tolerance, initial-scope filters, and the independent input
scopes. This module holds pure values only; persistence and JSON validation live
in the infrastructure layer.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
from enum import StrEnum

from mizan.domain.matching.contracts import ReconciliationBoundary


class MatchingRuleError(RuntimeError):
    """Raised when a rule version is not a valid matching rule configuration."""


class MatchingRuleValidationError(MatchingRuleError):
    """Raised when a matching rule version or scope binding is invalid."""


@dataclass(frozen=True)
class ScopeSourceFile:
    """One source file bound to a matching scope."""

    supplied_file_name: str
    source_category: str


@dataclass(frozen=True)
class MatchingScope:
    """One independent gateway and bank-account scope."""

    scope_id: str
    gateway_id: str
    bank_account_reference: str
    source_files: tuple[ScopeSourceFile, ...]


@dataclass(frozen=True)
class ExactKeyPair:
    """The approved exact equality fields for one boundary."""

    left_field: str
    right_field: str


@dataclass(frozen=True)
class OrdersToPaymentsRule:
    """Approved policy values for Orders ↔ Payments."""

    key_pair: ExactKeyPair
    order_eligible_statuses: tuple[str, ...]
    order_ineligible_statuses: tuple[str, ...]
    payment_event_type: str
    payment_event_status: str


@dataclass(frozen=True)
class PaymentsToSettlementsRule:
    """Approved policy values for Payments ↔ Gateway Settlement Lines."""

    key_pair: ExactKeyPair
    payment_event_type: str
    payment_event_status: str
    line_type: str
    require_line_detail: bool
    excluded_batch_components: tuple[str, ...]


@dataclass(frozen=True)
class MatchingRuleSet:
    """One immutable validated matching rule version."""

    contract_version: str
    currency: str
    monetary_tolerance: Decimal
    date_window_days: int
    scopes: tuple[MatchingScope, ...]
    orders_to_payments: OrdersToPaymentsRule
    payments_to_gateway_settlements: PaymentsToSettlementsRule

    @property
    def supported_boundaries(self) -> tuple[ReconciliationBoundary, ...]:
        return (
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
        )

    @property
    def scopes_by_id(self) -> dict[str, MatchingScope]:
        return {scope.scope_id: scope for scope in self.scopes}


class ExclusionReason(StrEnum):
    """Stable reasons for records kept outside the initial evaluation scope."""

    OUT_OF_SCOPE_FILE = "out_of_scope_file"
    NON_CAPTURE_PAYMENT = "non_capture_payment"
    NON_CAPTURE_SETTLEMENT_LINE = "non_capture_settlement_line"
    CURRENCY_OUT_OF_SCOPE = "currency_out_of_scope"
    SETTLEMENT_BATCH_WITHOUT_LINE_DETAIL = "settlement_batch_without_line_detail"
    SETTLEMENT_BATCH_ADJUSTMENT_OR_RESIDUAL = "settlement_batch_adjustment_or_residual"
    UNSETTLED_BATCH_LINE = "settlement_line_for_out_of_scope_batch"
    DEFERRED_BOUNDARY = "deferred_boundary"


__all__ = [
    "ExactKeyPair",
    "ExclusionReason",
    "MatchingRuleError",
    "MatchingRuleSet",
    "MatchingRuleValidationError",
    "MatchingScope",
    "OrdersToPaymentsRule",
    "PaymentsToSettlementsRule",
    "ScopeSourceFile",
]
