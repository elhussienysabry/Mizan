"""Record and dataset models for the synthetic data generator.

The generator is independent of the database, of ingestion, and of matching.
Every monetary value is a :class:`decimal.Decimal`. No floating-point value is
ever used for money.

These records model the *supplied source evidence* only. Generator-side linkage
and expected outcomes live outside the source records, on :class:`Dataset`.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

CURRENCY = "EGP"

#: Marker for a field the source does not supply. It is never an empty string
#: and never a zero value, because unavailable evidence must stay visible.
UNAVAILABLE = "[UNAVAILABLE]"

#: Two decimal places. Amount precision and scale remain pending approval, so
#: this value is a declared placeholder, not an approved rule.
AMOUNT_SCALE = Decimal("0.01")


class SyntheticDataError(ValueError):
    """Base error for the synthetic data generator."""


class AmountError(SyntheticDataError):
    """A monetary value is not a valid exact decimal amount."""


def quantize_amount(value: Decimal | int | str) -> Decimal:
    """Return ``value`` as an exact decimal amount with two decimal places.

    A float is refused: money must never pass through binary floating point.
    """
    if isinstance(value, float):  # pragma: no cover - guard, not a used path
        raise AmountError("float amounts are not allowed; use Decimal")
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError) as exc:
        raise AmountError(f"invalid amount: {value!r}") from exc
    if not amount.is_finite():
        raise AmountError(f"invalid amount: {value!r}")
    return amount.quantize(AMOUNT_SCALE, rounding=ROUND_HALF_UP)


def format_amount(amount: Decimal) -> str:
    """Return the amount as fixed-point text with two decimal places."""
    return format(quantize_amount(amount), "f")


@dataclass(frozen=True)
class OrderRecord:
    """One supplied order export row."""

    order_id: str
    order_reference: str
    order_created_at: datetime
    order_status: str
    order_amount: Decimal
    currency: str = CURRENCY


@dataclass(frozen=True)
class PaymentRecord:
    """One supplied payment transaction row.

    ``merchant_order_reference`` is supplied by the gateway. It may be missing,
    generic, or non-unique; it is never fabricated.
    """

    payment_id: str
    event_type: str
    event_status: str
    event_amount: Decimal
    currency: str
    gateway_reference: str
    event_timestamp: datetime
    merchant_order_reference: str


@dataclass(frozen=True)
class SettlementBatchRecord:
    """One supplied gateway settlement batch row."""

    settlement_batch_id: str
    settlement_date: date
    gross_amount: Decimal
    documented_fee_amount: Decimal
    documented_adjustment_amount: Decimal
    unexplained_residual_amount: Decimal
    net_payout: Decimal
    currency: str
    line_detail_available: str


@dataclass(frozen=True)
class SettlementLineRecord:
    """One supplied gateway settlement line row."""

    settlement_line_id: str
    settlement_batch_id: str
    gateway_reference: str
    line_type: str
    line_amount: Decimal
    currency: str


@dataclass(frozen=True)
class BankTransactionRecord:
    """One supplied bank transaction row."""

    bank_transaction_id: str
    account_reference: str
    posted_amount: Decimal
    currency: str
    direction: str
    posting_date: date
    value_date: str
    bank_reference: str
    narrative: str


@dataclass(frozen=True)
class LinkageEntry:
    """Generator-side linkage. It never appears in a source CSV file."""

    relationship: str
    source_ids: tuple[str, ...]
    target_ids: tuple[str, ...]
    note: str = ""


@dataclass(frozen=True)
class InvalidRow:
    """A raw row the scenario intends to be invalid or malformed.

    The values are untyped text so a malformed amount, date, or missing value can
    be supplied exactly as a broken export would contain it.
    """

    file_name: str
    record_id: str
    values: dict[str, str]
    defect_kind: str
    description: str


@dataclass(frozen=True)
class ExpectedUnitOutcome:
    """Declared expectation for one boundary unit.

    ``structural_expectation`` states what the source data structurally shows.
    ``declared_disposition`` is only set where a disposition is declared, and
    ``provisional`` marks a rule-dependent expectation that no Open Question has
    settled yet.
    """

    unit_ref: str
    boundary: str
    structural_expectation: str
    declared_disposition: str | None
    provisional: bool
    open_questions: tuple[str, ...] = ()
    note: str = ""


@dataclass(frozen=True)
class ExpectedOutcomes:
    """The independent evaluation reference. It is never supplied to MIZAN."""

    scenario: str
    scenario_version: str
    generator_version: str
    seed: int
    units: tuple[ExpectedUnitOutcome, ...]
    limitations: tuple[str, ...]
    open_questions: tuple[str, ...]


@dataclass(frozen=True)
class Dataset:
    """One generated scenario: source records plus separate metadata."""

    config: object
    scenario: object
    orders: tuple[OrderRecord, ...] = ()
    payments: tuple[PaymentRecord, ...] = ()
    settlement_batches: tuple[SettlementBatchRecord, ...] = ()
    settlement_lines: tuple[SettlementLineRecord, ...] = ()
    bank_transactions: tuple[BankTransactionRecord, ...] = ()
    linkages: tuple[LinkageEntry, ...] = ()
    invalid_rows: tuple[InvalidRow, ...] = ()
    #: Record identifiers that the scenario writes twice on purpose.
    duplicates: tuple[str, ...] = ()
    expected: ExpectedOutcomes | None = None
    notes: tuple[str, ...] = field(default_factory=tuple)
