"""Conversion of generated records to plain text cells.

The same conversion is used by the writer and by the generator-level validation,
so the validated structure is the written structure.
"""

from __future__ import annotations

from datetime import UTC, date, datetime

from mizan.infrastructure.synthetic import schemas
from mizan.infrastructure.synthetic.models import (
    UNAVAILABLE,
    BankTransactionRecord,
    InvalidRow,
    OrderRecord,
    PaymentRecord,
    SettlementBatchRecord,
    SettlementLineRecord,
    format_amount,
)


def timestamp_text(value: datetime) -> str:
    """Return an ISO 8601 UTC timestamp in the declared text format."""
    if value.tzinfo is not None:
        value = value.astimezone(UTC)
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def date_text(value: date) -> str:
    return value.isoformat()


def order_row(record: OrderRecord) -> dict[str, str]:
    return {
        "order_id": record.order_id,
        "order_reference": record.order_reference,
        "order_created_at": timestamp_text(record.order_created_at),
        "order_status": record.order_status,
        "order_amount": format_amount(record.order_amount),
        "currency": record.currency,
    }


def payment_row(record: PaymentRecord) -> dict[str, str]:
    return {
        "payment_id": record.payment_id,
        "event_type": record.event_type,
        "event_status": record.event_status,
        "event_amount": format_amount(record.event_amount),
        "currency": record.currency,
        "gateway_reference": record.gateway_reference,
        "event_timestamp": timestamp_text(record.event_timestamp),
        "merchant_order_reference": record.merchant_order_reference or UNAVAILABLE,
    }


def settlement_batch_row(record: SettlementBatchRecord) -> dict[str, str]:
    return {
        "settlement_batch_id": record.settlement_batch_id,
        "settlement_date": date_text(record.settlement_date),
        "gross_amount": format_amount(record.gross_amount),
        "documented_fee_amount": format_amount(record.documented_fee_amount),
        "documented_adjustment_amount": format_amount(record.documented_adjustment_amount),
        "unexplained_residual_amount": format_amount(record.unexplained_residual_amount),
        "net_payout": format_amount(record.net_payout),
        "currency": record.currency,
        "line_detail_available": record.line_detail_available,
    }


def settlement_line_row(record: SettlementLineRecord) -> dict[str, str]:
    return {
        "settlement_line_id": record.settlement_line_id,
        "settlement_batch_id": record.settlement_batch_id,
        "gateway_reference": record.gateway_reference,
        "line_type": record.line_type,
        "line_amount": format_amount(record.line_amount),
        "currency": record.currency,
    }


def bank_row(record: BankTransactionRecord) -> dict[str, str]:
    return {
        "bank_transaction_id": record.bank_transaction_id,
        "account_reference": record.account_reference,
        "posted_amount": format_amount(record.posted_amount),
        "currency": record.currency,
        "direction": record.direction,
        "posting_date": date_text(record.posting_date),
        "value_date": record.value_date,
        "bank_reference": record.bank_reference,
        "narrative": record.narrative,
    }


def invalid_row_values(record: InvalidRow) -> dict[str, str]:
    """Return the declared cells of an intentionally malformed row."""
    schema = schemas.SCHEMA_BY_FILE[record.file_name]
    return {name: record.values.get(name, "") for name in schema.column_names}


__all__ = [
    "bank_row",
    "date_text",
    "invalid_row_values",
    "order_row",
    "payment_row",
    "settlement_batch_row",
    "settlement_line_row",
    "timestamp_text",
]
