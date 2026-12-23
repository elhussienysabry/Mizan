"""Generator-level validation.

The checks cover output structure, required fields, identifier uniqueness,
referential consistency, monetary validity, date consistency, scenario
application, and separation of expected outcomes from source data.

Reconciliation and matching are never performed here. A check reports whether
the generated artifact is structurally sound, not whether a financial event
matches another one.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from mizan.infrastructure.synthetic import rows, schemas
from mizan.infrastructure.synthetic.models import (
    CURRENCY,
    UNAVAILABLE,
    Dataset,
    quantize_amount,
)

CODE_REQUIRED_FIELD = "required_field_missing"
CODE_ID_DUPLICATE = "identifier_duplicate"
CODE_ID_EMPTY = "identifier_empty"
CODE_REFERENCE = "reference_unresolved"
CODE_AMOUNT = "amount_invalid"
CODE_CURRENCY = "currency_invalid"
CODE_DATE = "date_invalid"
CODE_ORDER = "date_order_inconsistent"
CODE_NET = "net_payout_inconsistent"
CODE_SCENARIO = "scenario_inconsistent"
CODE_EXPECTED = "expected_outcomes_invalid"
CODE_LEAK = "expected_data_leak"

AMOUNT_COLUMNS: dict[str, tuple[str, ...]] = {
    schemas.ORDERS_FILE: ("order_amount",),
    schemas.PAYMENTS_FILE: ("event_amount",),
    schemas.SETTLEMENTS_FILE: (
        "gross_amount",
        "documented_fee_amount",
        "documented_adjustment_amount",
        "unexplained_residual_amount",
        "net_payout",
    ),
    schemas.SETTLEMENT_LINES_FILE: ("line_amount",),
    schemas.BANK_FILE: ("posted_amount",),
}

DATE_COLUMNS: dict[str, tuple[str, ...]] = {
    schemas.SETTLEMENTS_FILE: ("settlement_date",),
    schemas.BANK_FILE: ("posting_date", "value_date"),
}

TIMESTAMP_COLUMNS: dict[str, tuple[str, ...]] = {
    schemas.ORDERS_FILE: ("order_created_at",),
    schemas.PAYMENTS_FILE: ("event_timestamp",),
}

#: Substrings that must never appear in a source file cell.
FORBIDDEN_TEXT = (
    "orders-payments",
    "payments-settlements",
    "settlements-bank",
    "declared_disposition",
    "evaluation_reference",
    "provisional",
    "expected",
)


@dataclass(frozen=True)
class Issue:
    """One validation finding."""

    code: str
    file_name: str
    record_id: str
    message: str


@dataclass(frozen=True)
class ValidationReport:
    """Result of validating one generated dataset."""

    issues: tuple[Issue, ...]

    @property
    def undeclared(self) -> tuple[Issue, ...]:
        return tuple(issue for issue in self.issues if issue.code != CODE_SCENARIO)

    @property
    def ok(self) -> bool:
        return not self.issues

    def codes(self) -> tuple[str, ...]:
        return tuple(issue.code for issue in self.issues)


def validate_dataset(dataset: Dataset) -> ValidationReport:
    """Check one generated dataset. It never raises for a data problem."""
    issues: list[Issue] = []
    issues.extend(_check_typed_rows(dataset))
    issues.extend(_check_ids(dataset))
    issues.extend(_check_references(dataset))
    issues.extend(_check_net_payouts(dataset))
    issues.extend(_check_expected(dataset))
    issues.extend(_check_declared_invalid_rows(dataset))
    issues.extend(_check_duplicates(dataset))
    return ValidationReport(issues=tuple(issues))


def check_text_row(
    file_name: str,
    values: dict[str, str],
    record_id: str,
    *,
    check_net: bool = True,
) -> list[Issue]:
    """Check one row as text, as it appears in the written file."""
    issues: list[Issue] = []
    schema = schemas.SCHEMA_BY_FILE[file_name]
    for name in schema.required_columns:
        if not str(values.get(name, "")).strip():
            issues.append(
                Issue(CODE_REQUIRED_FIELD, file_name, record_id, f"required field {name} is empty")
            )
    for name in AMOUNT_COLUMNS.get(file_name, ()):
        issues.extend(_check_amount_cell(file_name, record_id, name, values.get(name, "")))
    for name in DATE_COLUMNS.get(file_name, ()):
        cell = str(values.get(name, "")).strip()
        if cell and cell != UNAVAILABLE and not _is_date(cell):
            issues.append(Issue(CODE_DATE, file_name, record_id, f"{name} is not a date: {cell}"))
    for name in TIMESTAMP_COLUMNS.get(file_name, ()):
        cell = str(values.get(name, "")).strip()
        if cell and cell != UNAVAILABLE and not _is_timestamp(cell):
            issues.append(
                Issue(CODE_DATE, file_name, record_id, f"{name} is not a timestamp: {cell}")
            )
    currency = str(values.get("currency", "")).strip()
    if currency and currency != CURRENCY:
        issues.append(
            Issue(CODE_CURRENCY, file_name, record_id, f"currency is not {CURRENCY}: {currency}")
        )
    if check_net and file_name == schemas.SETTLEMENTS_FILE:
        issues.extend(_check_settlement_cells(record_id, values))
    for name, value in values.items():
        text = str(value).lower()
        for forbidden in FORBIDDEN_TEXT:
            if forbidden in text:
                issues.append(
                    Issue(
                        CODE_LEAK,
                        file_name,
                        record_id,
                        f"cell {name} carries generator-only text {forbidden!r}",
                    )
                )
    return issues


def _check_amount_cell(file_name: str, record_id: str, name: str, cell: str) -> list[Issue]:
    text = str(cell).strip()
    if not text:
        return []
    try:
        value = Decimal(text)
    except (InvalidOperation, ValueError):
        return [Issue(CODE_AMOUNT, file_name, record_id, f"{name} is not a decimal: {text}")]
    if not value.is_finite():
        return [Issue(CODE_AMOUNT, file_name, record_id, f"{name} is not finite: {text}")]
    if value != quantize_amount(value):
        return [Issue(CODE_AMOUNT, file_name, record_id, f"{name} has more than two decimals")]
    if name in (
        "unexplained_residual_amount",
        "documented_adjustment_amount",
        "documented_fee_amount",
    ):
        if value < 0:
            return [Issue(CODE_AMOUNT, file_name, record_id, f"{name} is negative")]
    elif value <= 0:
        return [Issue(CODE_AMOUNT, file_name, record_id, f"{name} is not greater than zero")]
    return []


def _check_settlement_cells(record_id: str, values: dict[str, str]) -> list[Issue]:
    try:
        gross = Decimal(str(values["gross_amount"]))
        fee = Decimal(str(values["documented_fee_amount"]))
        adjustment = Decimal(str(values["documented_adjustment_amount"]))
        residual = Decimal(str(values["unexplained_residual_amount"]))
        net = Decimal(str(values["net_payout"]))
    except (InvalidOperation, ValueError, KeyError):
        return []
    if net > gross - fee - adjustment - residual:
        return [
            Issue(
                CODE_NET,
                schemas.SETTLEMENTS_FILE,
                record_id,
                "net payout is greater than gross minus the declared components",
            )
        ]
    return []


def _check_typed_rows(dataset: Dataset) -> list[Issue]:
    issues: list[Issue] = []
    for record in dataset.orders:
        issues.extend(check_text_row(schemas.ORDERS_FILE, rows.order_row(record), record.order_id))
    for record in dataset.payments:
        issues.extend(
            check_text_row(schemas.PAYMENTS_FILE, rows.payment_row(record), record.payment_id)
        )
    for record in dataset.settlement_batches:
        issues.extend(
            check_text_row(
                schemas.SETTLEMENTS_FILE,
                rows.settlement_batch_row(record),
                record.settlement_batch_id,
            )
        )
    for record in dataset.settlement_lines:
        issues.extend(
            check_text_row(
                schemas.SETTLEMENT_LINES_FILE,
                rows.settlement_line_row(record),
                record.settlement_line_id,
            )
        )
    for record in dataset.bank_transactions:
        issues.extend(
            check_text_row(schemas.BANK_FILE, rows.bank_row(record), record.bank_transaction_id)
        )
    return issues


def _check_ids(dataset: Dataset) -> list[Issue]:
    issues: list[Issue] = []
    groups = (
        (schemas.ORDERS_FILE, [r.order_id for r in dataset.orders]),
        (schemas.PAYMENTS_FILE, [r.payment_id for r in dataset.payments]),
        (
            schemas.SETTLEMENTS_FILE,
            [r.settlement_batch_id for r in dataset.settlement_batches],
        ),
        (schemas.SETTLEMENT_LINES_FILE, [r.settlement_line_id for r in dataset.settlement_lines]),
        (schemas.BANK_FILE, [r.bank_transaction_id for r in dataset.bank_transactions]),
    )
    for file_name, identifiers in groups:
        seen: dict[str, int] = {}
        for identifier in identifiers:
            seen[identifier] = seen.get(identifier, 0) + 1
        for identifier, count in seen.items():
            if not identifier.strip():
                issues.append(Issue(CODE_ID_EMPTY, file_name, identifier, "identifier is empty"))
            elif count > 1 and identifier not in dataset.duplicates:
                issues.append(
                    Issue(
                        CODE_ID_DUPLICATE,
                        file_name,
                        identifier,
                        f"identifier appears {count} times and no repeat is declared",
                    )
                )
    return issues


def _check_references(dataset: Dataset) -> list[Issue]:
    issues: list[Issue] = []
    order_references = {record.order_reference for record in dataset.orders}
    gateway_references = {record.gateway_reference for record in dataset.payments}
    batch_ids = {record.settlement_batch_id for record in dataset.settlement_batches}
    bank_ids = {record.bank_transaction_id for record in dataset.bank_transactions}

    for record in dataset.payments:
        reference = record.merchant_order_reference
        if reference in ("", UNAVAILABLE):
            continue
        if reference not in order_references:
            issues.append(
                Issue(
                    CODE_REFERENCE,
                    schemas.PAYMENTS_FILE,
                    record.payment_id,
                    f"merchant order reference {reference} is not in the orders file",
                )
            )
    for record in dataset.settlement_lines:
        if record.settlement_batch_id not in batch_ids:
            issues.append(
                Issue(
                    CODE_REFERENCE,
                    schemas.SETTLEMENT_LINES_FILE,
                    record.settlement_line_id,
                    f"batch {record.settlement_batch_id} is not in the settlement file",
                )
            )
        if record.gateway_reference not in gateway_references:
            issues.append(
                Issue(
                    CODE_REFERENCE,
                    schemas.SETTLEMENT_LINES_FILE,
                    record.settlement_line_id,
                    f"gateway reference {record.gateway_reference} is not in the payments file",
                )
            )
    issues.extend(_check_linkages(dataset, bank_ids))
    return issues


def _check_linkages(dataset: Dataset, bank_ids: set[str]) -> list[Issue]:
    issues: list[Issue] = []
    batches = {record.settlement_batch_id: record for record in dataset.settlement_batches}
    banks = {record.bank_transaction_id: record for record in dataset.bank_transactions}
    payments = {record.payment_id: record for record in dataset.payments}
    orders = {record.order_reference: record for record in dataset.orders}

    for linkage in dataset.linkages:
        if linkage.relationship in ("settlement_to_bank", "settlement_to_bank_split"):
            for batch_id in linkage.source_ids:
                batch = batches.get(batch_id)
                if batch is None:
                    issues.append(
                        Issue(
                            CODE_REFERENCE,
                            schemas.SETTLEMENTS_FILE,
                            batch_id,
                            "declared settlement batch does not exist",
                        )
                    )
                    continue
                total = Decimal("0.00")
                for bank_id in linkage.target_ids:
                    bank = banks.get(bank_id)
                    if bank is None or bank_id not in bank_ids:
                        issues.append(
                            Issue(
                                CODE_REFERENCE,
                                schemas.BANK_FILE,
                                bank_id,
                                "declared bank transaction does not exist",
                            )
                        )
                        continue
                    total += bank.posted_amount
                    if bank.posting_date < batch.settlement_date:
                        issues.append(
                            Issue(
                                CODE_ORDER,
                                schemas.BANK_FILE,
                                bank_id,
                                "bank posting date is before the settlement date",
                            )
                        )
                if quantize_amount(total) != batch.net_payout:
                    issues.append(
                        Issue(
                            CODE_NET,
                            schemas.BANK_FILE,
                            batch_id,
                            "bank credits do not sum to the settlement net payout",
                        )
                    )
        elif linkage.relationship in ("capture_to_settlement", "captures_to_settlement"):
            for payment_id in linkage.source_ids:
                payment = payments.get(payment_id)
                if payment is None:
                    issues.append(
                        Issue(
                            CODE_REFERENCE,
                            schemas.PAYMENTS_FILE,
                            payment_id,
                            "declared payment does not exist",
                        )
                    )
                    continue
                for batch_id in linkage.target_ids:
                    batch = batches.get(batch_id)
                    if batch is None:
                        issues.append(
                            Issue(
                                CODE_REFERENCE,
                                schemas.SETTLEMENTS_FILE,
                                batch_id,
                                "declared settlement batch does not exist",
                            )
                        )
                        continue
                    if batch.settlement_date < payment.event_timestamp.date():
                        issues.append(
                            Issue(
                                CODE_ORDER,
                                schemas.SETTLEMENTS_FILE,
                                batch_id,
                                "settlement date is before the capture date",
                            )
                        )
        elif linkage.relationship == "order_to_capture":
            for order_id in linkage.source_ids:
                for payment_id in linkage.target_ids:
                    payment = payments.get(payment_id)
                    if payment is None:
                        issues.append(
                            Issue(
                                CODE_REFERENCE,
                                schemas.PAYMENTS_FILE,
                                payment_id,
                                "declared payment does not exist",
                            )
                        )
                        continue
                    order = orders.get(payment.merchant_order_reference)
                    if order is None or order.order_id != order_id:
                        issues.append(
                            Issue(
                                CODE_REFERENCE,
                                schemas.PAYMENTS_FILE,
                                payment_id,
                                "declared order linkage does not match the supplied reference",
                            )
                        )
    return issues


def _check_net_payouts(dataset: Dataset) -> list[Issue]:
    issues: list[Issue] = []
    refunds: dict[str, Decimal] = {}
    for line in dataset.settlement_lines:
        if line.line_type == "refund":
            refunds[line.settlement_batch_id] = (
                refunds.get(line.settlement_batch_id, Decimal("0.00")) + line.line_amount
            )
    for batch in dataset.settlement_batches:
        expected_net = quantize_amount(
            batch.gross_amount
            - refunds.get(batch.settlement_batch_id, Decimal("0.00"))
            - batch.documented_fee_amount
            - batch.documented_adjustment_amount
            - batch.unexplained_residual_amount
        )
        if expected_net != batch.net_payout:
            issues.append(
                Issue(
                    CODE_NET,
                    schemas.SETTLEMENTS_FILE,
                    batch.settlement_batch_id,
                    "net payout does not equal gross minus refunds and declared components",
                )
            )
    return issues


def _check_expected(dataset: Dataset) -> list[Issue]:
    expected = dataset.expected
    if expected is None:
        return [Issue(CODE_EXPECTED, "", "", "expected outcomes are missing")]
    issues: list[Issue] = []
    seen: set[str] = set()
    for unit in expected.units:
        if unit.unit_ref in seen:
            issues.append(
                Issue(CODE_EXPECTED, "", unit.unit_ref, "expected unit reference is not unique")
            )
        seen.add(unit.unit_ref)
        if (
            unit.declared_disposition is not None
            and unit.declared_disposition not in schemas.DISPOSITIONS
        ):
            issues.append(
                Issue(
                    CODE_EXPECTED,
                    "",
                    unit.unit_ref,
                    f"disposition {unit.declared_disposition!r} is not an approved value",
                )
            )
    return issues


def _check_declared_invalid_rows(dataset: Dataset) -> list[Issue]:
    issues: list[Issue] = []
    for invalid in dataset.invalid_rows:
        found = check_text_row(
            invalid.file_name,
            rows.invalid_row_values(invalid),
            invalid.record_id,
        )
        if not found:
            issues.append(
                Issue(
                    CODE_SCENARIO,
                    invalid.file_name,
                    invalid.record_id,
                    f"declared defect {invalid.defect_kind} was not produced",
                )
            )
    if dataset.scenario.name == "invalid_input":
        files = {invalid.file_name for invalid in dataset.invalid_rows}
        for schema in (schemas.ORDERS, schemas.PAYMENTS, schemas.SETTLEMENTS, schemas.BANK):
            if schema.file_name not in files:
                issues.append(
                    Issue(
                        CODE_SCENARIO,
                        schema.file_name,
                        "",
                        "the invalid input scenario declares no invalid row for this file",
                    )
                )
    return issues


def _check_duplicates(dataset: Dataset) -> list[Issue]:
    """Check declared repeats.

    A declared repeat names one record that the writer emits twice. The dataset
    holds that record once, so the check looks for exactly one stored record.
    """
    issues: list[Issue] = []
    counts: dict[str, int] = {}
    for record in dataset.payments:
        counts[record.payment_id] = counts.get(record.payment_id, 0) + 1
    for record in dataset.bank_transactions:
        counts[record.bank_transaction_id] = counts.get(record.bank_transaction_id, 0) + 1
    for identifier in dataset.duplicates:
        if counts.get(identifier, 0) != 1:
            issues.append(
                Issue(
                    CODE_SCENARIO,
                    "",
                    identifier,
                    "a repeated row is declared but the record is not stored once",
                )
            )
    if dataset.scenario.name == "duplicates" and not dataset.duplicates:
        issues.append(
            Issue(CODE_SCENARIO, "", "", "the duplicates scenario declares no repeated row")
        )
    return issues


def _is_date(text: str) -> bool:
    try:
        date.fromisoformat(text)
    except ValueError:
        return False
    return True


def _is_timestamp(text: str) -> bool:
    candidate = text.replace("Z", "+00:00")
    try:
        datetime.fromisoformat(candidate)
    except ValueError:
        return False
    return True
