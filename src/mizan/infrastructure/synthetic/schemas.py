"""Provisional source file layouts for the four supported sources.

No approved CSV schema exists. Source export structures, field names, and status
vocabularies remain open (`OQ-003`, `OQ-005`), so the layouts below are declared
generator conventions, not vendor formats and not approved source structures.
They carry only ordinary source evidence.

Formats:

* amounts: fixed-point text, two decimals, `EGP` only
* dates: ``YYYY-MM-DD``
* timestamps: ISO 8601 in UTC, ``YYYY-MM-DDTHH:MM:SSZ``
* unavailable values: the ``[UNAVAILABLE]`` marker, never an empty cell
"""

from __future__ import annotations

from dataclasses import dataclass

SCHEMA_VERSION = "0.1.0-provisional"

ORDERS_FILE = "orders.csv"
PAYMENTS_FILE = "payments.csv"
SETTLEMENTS_FILE = "gateway_settlements.csv"
SETTLEMENT_LINES_FILE = "gateway_settlement_lines.csv"
BANK_FILE = "bank_transactions.csv"

SETTLEMENT_LINES_OPTIONAL = True


@dataclass(frozen=True)
class Column:
    """One declared column."""

    name: str
    required: bool
    description: str


@dataclass(frozen=True)
class FileSchema:
    """Declared layout for one source file."""

    file_name: str
    source_category: str
    columns: tuple[Column, ...]

    @property
    def column_names(self) -> tuple[str, ...]:
        return tuple(column.name for column in self.columns)

    @property
    def required_columns(self) -> tuple[str, ...]:
        return tuple(column.name for column in self.columns if column.required)


ORDERS = FileSchema(
    file_name=ORDERS_FILE,
    source_category="Orders",
    columns=(
        Column("order_id", True, "Order identifier supplied by the order system"),
        Column("order_reference", True, "Commercial order reference; may repeat"),
        Column("order_created_at", True, "Order creation timestamp"),
        Column("order_status", True, "Supplied order status"),
        Column("order_amount", True, "Expected order amount in EGP"),
        Column("currency", True, "Currency code; EGP only"),
    ),
)

PAYMENTS = FileSchema(
    file_name=PAYMENTS_FILE,
    source_category="Payment Transactions",
    columns=(
        Column("payment_id", True, "Gateway event identifier"),
        Column("event_type", True, "attempt, authorization, capture, or refund"),
        Column("event_status", True, "Supplied event status"),
        Column("event_amount", True, "Event amount in EGP"),
        Column("currency", True, "Currency code; EGP only"),
        Column("gateway_reference", True, "Gateway transaction reference"),
        Column("event_timestamp", True, "Event timestamp"),
        Column(
            "merchant_order_reference",
            False,
            "Order reference echoed by the gateway; may be missing or generic",
        ),
    ),
)

SETTLEMENTS = FileSchema(
    file_name=SETTLEMENTS_FILE,
    source_category="Gateway Settlements",
    columns=(
        Column("settlement_batch_id", True, "Settlement batch identifier"),
        Column("settlement_date", True, "Settlement date supplied by the gateway"),
        Column("gross_amount", True, "Sum of settled captures and refunds"),
        Column("documented_fee_amount", True, "Documented fee component"),
        Column("documented_adjustment_amount", True, "Documented adjustment component"),
        Column("unexplained_residual_amount", True, "Unaccounted gross-to-net difference"),
        Column("net_payout", True, "Net payout amount"),
        Column("currency", True, "Currency code; EGP only"),
        Column(
            "line_detail_available",
            True,
            "Whether settlement line detail was supplied",
        ),
    ),
)

SETTLEMENT_LINES = FileSchema(
    file_name=SETTLEMENT_LINES_FILE,
    source_category="Gateway Settlements",
    columns=(
        Column("settlement_line_id", True, "Settlement line identifier"),
        Column("settlement_batch_id", True, "Batch this line belongs to"),
        Column("gateway_reference", True, "Gateway capture or refund reference"),
        Column("line_type", True, "capture or refund"),
        Column("line_amount", True, "Line amount in EGP"),
        Column("currency", True, "Currency code; EGP only"),
    ),
)

BANK = FileSchema(
    file_name=BANK_FILE,
    source_category="Bank Transactions",
    columns=(
        Column("bank_transaction_id", True, "Bank statement row identifier"),
        Column("account_reference", True, "Corporate bank account reference"),
        Column("posted_amount", True, "Posted amount in EGP"),
        Column("currency", True, "Currency code; EGP only"),
        Column("direction", True, "credit or debit"),
        Column("posting_date", True, "Posting date"),
        Column("value_date", False, "Distinct value date where supplied"),
        Column("bank_reference", False, "Bank reference where supplied"),
        Column("narrative", False, "Narrative where supplied; may be generic"),
    ),
)

SOURCE_SCHEMAS: tuple[FileSchema, ...] = (
    ORDERS,
    PAYMENTS,
    SETTLEMENTS,
    SETTLEMENT_LINES,
    BANK,
)

SCHEMA_BY_FILE = {schema.file_name: schema for schema in SOURCE_SCHEMAS}

ORDER_STATUSES = ("confirmed", "fulfilled", "cancelled")
PAYMENT_EVENT_TYPES = ("attempt", "authorization", "capture", "refund")
PAYMENT_EVENT_STATUSES = ("approved", "failed", "captured", "refunded", "declined")
SETTLEMENT_LINE_TYPES = ("capture", "refund")
BANK_DIRECTIONS = ("credit", "debit")

#: Declared provisional boundary names, from the discrepancy taxonomy.
BOUNDARY_ORDERS_PAYMENTS = "orders_payments"
BOUNDARY_PAYMENTS_SETTLEMENTS = "payments_settlements"
BOUNDARY_SETTLEMENTS_BANK = "settlements_bank"

#: The three approved boundary dispositions (BR-001).
DISPOSITION_CONFIRMED = "Confirmed Match"
DISPOSITION_AMBIGUOUS = "Ambiguous Candidate"
DISPOSITION_UNMATCHED = "Unmatched / Exception"
DISPOSITIONS = (DISPOSITION_CONFIRMED, DISPOSITION_AMBIGUOUS, DISPOSITION_UNMATCHED)
