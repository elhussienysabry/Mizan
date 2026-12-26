"""Declared structural expectations for the current synthetic CSV inputs.

No final vendor CSV schema is approved (`OQ-003`, `OQ-005`). These declarations
describe only the current synthetic input files so ingestion can validate their
structure without importing the synthetic generator. They are provisional and
must not be treated as final vendor formats.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

INGESTION_SCHEMA_VERSION = "0.1.0-provisional"

ORDERS_FILE = "orders.csv"
PAYMENTS_FILE = "payments.csv"
GATEWAY_SETTLEMENTS_FILE = "gateway_settlements.csv"
GATEWAY_SETTLEMENT_LINES_FILE = "gateway_settlement_lines.csv"
BANK_TRANSACTIONS_FILE = "bank_transactions.csv"

CURRENCY = "EGP"
UNAVAILABLE_MARKER = "[UNAVAILABLE]"


class SourceCategory(StrEnum):
    """The supported source categories."""

    ORDERS = "Orders"
    PAYMENT_TRANSACTIONS = "Payment Transactions"
    GATEWAY_SETTLEMENTS = "Gateway Settlements"
    BANK_TRANSACTIONS = "Bank Transactions"


class FieldKind(StrEnum):
    """Declared value type or format for one source field."""

    TEXT = "text"
    DECIMAL = "decimal"
    CURRENCY = "currency"
    DATE = "date"
    TIMESTAMP = "timestamp"
    BOOLEAN = "boolean"
    ENUM = "enum"


@dataclass(frozen=True)
class FieldSpec:
    """One declared source field."""

    name: str
    kind: FieldKind
    required: bool = True
    choices: tuple[str, ...] = ()
    description: str = ""


@dataclass(frozen=True)
class FileSchema:
    """Declared structural expectation for one source file."""

    file_name: str
    source_category: SourceCategory
    identifier_field: str
    fields: tuple[FieldSpec, ...]
    optional_file: bool = False

    @property
    def column_names(self) -> tuple[str, ...]:
        return tuple(field.name for field in self.fields)

    @property
    def required_columns(self) -> tuple[str, ...]:
        return tuple(field.name for field in self.fields if field.required)

    def field(self, name: str) -> FieldSpec:
        for field in self.fields:
            if field.name == name:
                return field
        raise KeyError(name)


ORDERS = FileSchema(
    file_name=ORDERS_FILE,
    source_category=SourceCategory.ORDERS,
    identifier_field="order_id",
    fields=(
        FieldSpec("order_id", FieldKind.TEXT, description="Supplied order identifier"),
        FieldSpec("order_reference", FieldKind.TEXT, description="Supplied order reference"),
        FieldSpec("order_created_at", FieldKind.TIMESTAMP, description="Order creation timestamp"),
        FieldSpec(
            "order_status",
            FieldKind.ENUM,
            choices=("confirmed", "fulfilled", "cancelled"),
            description="Supplied order status",
        ),
        FieldSpec("order_amount", FieldKind.DECIMAL, description="Order amount in EGP"),
        FieldSpec("currency", FieldKind.CURRENCY, description="Currency code; EGP only"),
    ),
)

PAYMENTS = FileSchema(
    file_name=PAYMENTS_FILE,
    source_category=SourceCategory.PAYMENT_TRANSACTIONS,
    identifier_field="payment_id",
    fields=(
        FieldSpec("payment_id", FieldKind.TEXT, description="Supplied payment identifier"),
        FieldSpec(
            "event_type",
            FieldKind.ENUM,
            choices=("attempt", "authorization", "capture", "refund"),
            description="Supplied payment event type",
        ),
        FieldSpec(
            "event_status",
            FieldKind.ENUM,
            choices=("approved", "failed", "captured", "refunded", "declined"),
            description="Supplied payment event status",
        ),
        FieldSpec("event_amount", FieldKind.DECIMAL, description="Event amount in EGP"),
        FieldSpec("currency", FieldKind.CURRENCY, description="Currency code; EGP only"),
        FieldSpec("gateway_reference", FieldKind.TEXT, description="Supplied gateway reference"),
        FieldSpec("event_timestamp", FieldKind.TIMESTAMP, description="Event timestamp"),
        FieldSpec(
            "merchant_order_reference",
            FieldKind.TEXT,
            required=False,
            description="Merchant order reference echoed by the gateway",
        ),
    ),
)

GATEWAY_SETTLEMENTS = FileSchema(
    file_name=GATEWAY_SETTLEMENTS_FILE,
    source_category=SourceCategory.GATEWAY_SETTLEMENTS,
    identifier_field="settlement_batch_id",
    fields=(
        FieldSpec(
            "settlement_batch_id",
            FieldKind.TEXT,
            description="Supplied settlement batch identifier",
        ),
        FieldSpec("settlement_date", FieldKind.DATE, description="Supplied settlement date"),
        FieldSpec("gross_amount", FieldKind.DECIMAL, description="Supplied gross amount"),
        FieldSpec(
            "documented_fee_amount",
            FieldKind.DECIMAL,
            description="Supplied documented fee component",
        ),
        FieldSpec(
            "documented_adjustment_amount",
            FieldKind.DECIMAL,
            description="Supplied documented adjustment component",
        ),
        FieldSpec(
            "unexplained_residual_amount",
            FieldKind.DECIMAL,
            description="Supplied unexplained residual component",
        ),
        FieldSpec("net_payout", FieldKind.DECIMAL, description="Supplied net payout amount"),
        FieldSpec("currency", FieldKind.CURRENCY, description="Currency code; EGP only"),
        FieldSpec(
            "line_detail_available",
            FieldKind.BOOLEAN,
            description="Whether settlement line detail was supplied",
        ),
    ),
)

GATEWAY_SETTLEMENT_LINES = FileSchema(
    file_name=GATEWAY_SETTLEMENT_LINES_FILE,
    source_category=SourceCategory.GATEWAY_SETTLEMENTS,
    identifier_field="settlement_line_id",
    optional_file=True,
    fields=(
        FieldSpec(
            "settlement_line_id",
            FieldKind.TEXT,
            description="Supplied settlement line identifier",
        ),
        FieldSpec(
            "settlement_batch_id",
            FieldKind.TEXT,
            description="Supplied settlement batch reference",
        ),
        FieldSpec("gateway_reference", FieldKind.TEXT, description="Supplied gateway reference"),
        FieldSpec(
            "line_type",
            FieldKind.ENUM,
            choices=("capture", "refund"),
            description="Supplied settlement line type",
        ),
        FieldSpec("line_amount", FieldKind.DECIMAL, description="Line amount in EGP"),
        FieldSpec("currency", FieldKind.CURRENCY, description="Currency code; EGP only"),
    ),
)

BANK_TRANSACTIONS = FileSchema(
    file_name=BANK_TRANSACTIONS_FILE,
    source_category=SourceCategory.BANK_TRANSACTIONS,
    identifier_field="bank_transaction_id",
    fields=(
        FieldSpec(
            "bank_transaction_id",
            FieldKind.TEXT,
            description="Supplied bank transaction identifier",
        ),
        FieldSpec(
            "account_reference", FieldKind.TEXT, description="Supplied bank account reference"
        ),
        FieldSpec("posted_amount", FieldKind.DECIMAL, description="Posted amount in EGP"),
        FieldSpec("currency", FieldKind.CURRENCY, description="Currency code; EGP only"),
        FieldSpec(
            "direction",
            FieldKind.ENUM,
            choices=("credit", "debit"),
            description="Supplied bank transaction direction",
        ),
        FieldSpec("posting_date", FieldKind.DATE, description="Supplied posting date"),
        FieldSpec(
            "value_date",
            FieldKind.DATE,
            required=False,
            description="Supplied value date where available",
        ),
        FieldSpec(
            "bank_reference",
            FieldKind.TEXT,
            required=False,
            description="Supplied bank reference where available",
        ),
        FieldSpec(
            "narrative",
            FieldKind.TEXT,
            required=False,
            description="Supplied bank narrative where available",
        ),
    ),
)

SOURCE_SCHEMAS: tuple[FileSchema, ...] = (
    ORDERS,
    PAYMENTS,
    GATEWAY_SETTLEMENTS,
    GATEWAY_SETTLEMENT_LINES,
    BANK_TRANSACTIONS,
)

SCHEMA_BY_FILE: dict[str, FileSchema] = {schema.file_name: schema for schema in SOURCE_SCHEMAS}

REQUIRED_SOURCE_FILES: tuple[str, ...] = tuple(
    schema.file_name for schema in SOURCE_SCHEMAS if not schema.optional_file
)

__all__ = [
    "BANK_TRANSACTIONS",
    "BANK_TRANSACTIONS_FILE",
    "CURRENCY",
    "GATEWAY_SETTLEMENTS",
    "GATEWAY_SETTLEMENTS_FILE",
    "GATEWAY_SETTLEMENT_LINES",
    "GATEWAY_SETTLEMENT_LINES_FILE",
    "INGESTION_SCHEMA_VERSION",
    "ORDERS",
    "ORDERS_FILE",
    "PAYMENTS",
    "PAYMENTS_FILE",
    "REQUIRED_SOURCE_FILES",
    "SCHEMA_BY_FILE",
    "SOURCE_SCHEMAS",
    "UNAVAILABLE_MARKER",
    "FieldKind",
    "FieldSpec",
    "FileSchema",
    "SourceCategory",
]
