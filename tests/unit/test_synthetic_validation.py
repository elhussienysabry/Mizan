"""Unit tests for generator-level validation.

The validation checks structure and consistency only. It never reconciles or
matches records.
"""

from __future__ import annotations

from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from mizan.infrastructure.synthetic import (
    GenerationConfig,
    build_dataset,
    schemas,
    validate_dataset,
)
from mizan.infrastructure.synthetic.validation import (
    CODE_AMOUNT,
    CODE_EXPECTED,
    CODE_ID_DUPLICATE,
    CODE_NET,
    CODE_REFERENCE,
    CODE_SCENARIO,
    check_text_row,
)


def config(scenario: str = "normal", **overrides: object) -> GenerationConfig:
    values: dict[str, object] = {
        "scenario": scenario,
        "seed": 11,
        "order_count": 3,
        "start_date": date(2026, 2, 2),
    }
    values.update(overrides)
    return GenerationConfig(**values)  # type: ignore[arg-type]


@pytest.mark.unit
def test_report_is_ok_for_a_generated_dataset() -> None:
    report = validate_dataset(build_dataset(config()))

    assert report.ok
    assert report.issues == ()


@pytest.mark.unit
def test_unresolved_order_reference_is_reported() -> None:
    dataset = build_dataset(config())
    broken = replace(
        dataset,
        payments=(
            replace(dataset.payments[0], merchant_order_reference="NS-REF-99999"),
            *dataset.payments[1:],
        ),
    )

    report = validate_dataset(broken)

    assert not report.ok
    assert CODE_REFERENCE in report.codes()


@pytest.mark.unit
def test_wrong_net_payout_is_reported() -> None:
    dataset = build_dataset(config("settlement_fees"))
    batch = dataset.settlement_batches[0]
    broken = replace(
        dataset,
        settlement_batches=(
            replace(batch, net_payout=batch.net_payout + Decimal("1.00")),
            *dataset.settlement_batches[1:],
        ),
    )

    report = validate_dataset(broken)

    assert not report.ok
    assert CODE_NET in report.codes()


@pytest.mark.unit
def test_bank_credit_that_does_not_match_the_payout_is_reported() -> None:
    dataset = build_dataset(config())
    credit = dataset.bank_transactions[0]
    broken = replace(
        dataset,
        bank_transactions=(
            replace(credit, posted_amount=credit.posted_amount + Decimal("5.00")),
            *dataset.bank_transactions[1:],
        ),
    )

    report = validate_dataset(broken)

    assert not report.ok
    assert CODE_NET in report.codes()


@pytest.mark.unit
def test_undeclared_duplicate_identifier_is_reported() -> None:
    dataset = build_dataset(config())
    duplicate = dataset.orders[0]
    broken = replace(dataset, orders=(*dataset.orders, duplicate))

    report = validate_dataset(broken)

    assert not report.ok
    assert CODE_ID_DUPLICATE in report.codes()


@pytest.mark.unit
def test_missing_expected_outcomes_are_reported() -> None:
    dataset = build_dataset(config())

    report = validate_dataset(replace(dataset, expected=None))

    assert not report.ok
    assert CODE_EXPECTED in report.codes()


@pytest.mark.unit
def test_declared_defect_must_actually_be_defective() -> None:
    dataset = build_dataset(config("invalid_input"))
    invalid = dataset.invalid_rows[0]
    fixed = {
        **invalid.values,
        "order_amount": "120.50",
    }
    repaired = replace(
        dataset,
        invalid_rows=(replace(invalid, values=fixed), *dataset.invalid_rows[1:]),
    )

    report = validate_dataset(repaired)

    assert not report.ok
    assert CODE_SCENARIO in report.codes()


@pytest.mark.unit
def test_declared_repeat_must_exist() -> None:
    dataset = build_dataset(config("duplicates"))

    report = validate_dataset(replace(dataset, duplicates=("PAY-99999",)))

    assert not report.ok
    assert CODE_SCENARIO in report.codes()


@pytest.mark.unit
@pytest.mark.parametrize(
    ("file_name", "values", "code"),
    (
        (
            schemas.ORDERS_FILE,
            {
                "order_id": "ORD-1",
                "order_reference": "NS-REF-1",
                "order_created_at": "2026-01-01T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "abc",
                "currency": "EGP",
            },
            CODE_AMOUNT,
        ),
        (
            schemas.ORDERS_FILE,
            {
                "order_id": "",
                "order_reference": "NS-REF-1",
                "order_created_at": "2026-01-01T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "10.00",
                "currency": "EGP",
            },
            "required_field_missing",
        ),
        (
            schemas.SETTLEMENTS_FILE,
            {
                "settlement_batch_id": "SET-BATCH-1",
                "settlement_date": "2026-01-08",
                "gross_amount": "100.00",
                "documented_fee_amount": "1.00",
                "documented_adjustment_amount": "0.00",
                "unexplained_residual_amount": "0.00",
                "net_payout": "99.00",
                "currency": "EUR",
                "line_detail_available": "false",
            },
            "currency_invalid",
        ),
        (
            schemas.BANK_FILE,
            {
                "bank_transaction_id": "BNK-1",
                "account_reference": "ACC",
                "posted_amount": "99.00",
                "currency": "EGP",
                "direction": "credit",
                "posting_date": "2026-02-30",
                "value_date": "2026-02-30",
                "bank_reference": "",
                "narrative": "",
            },
            "date_invalid",
        ),
    ),
)
def test_text_row_checks(file_name: str, values: dict[str, str], code: str) -> None:
    issues = check_text_row(file_name, values, "record-1")

    assert code in {issue.code for issue in issues}


@pytest.mark.unit
def test_expected_text_in_a_source_cell_is_reported() -> None:
    values = {
        "order_id": "ORD-1",
        "order_reference": "NS-REF-1",
        "order_created_at": "2026-01-01T10:00:00Z",
        "order_status": "confirmed",
        "order_amount": "10.00",
        "currency": "EGP",
        "note": "orders-payments expected",
    }

    issues = check_text_row(schemas.ORDERS_FILE, values, "record-1")

    assert "expected_data_leak" in {issue.code for issue in issues}
