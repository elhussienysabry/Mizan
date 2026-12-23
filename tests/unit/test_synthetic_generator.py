"""Unit tests for the synthetic data generator.

These tests need no database and no external service.
"""

from __future__ import annotations

import csv
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from mizan.infrastructure.synthetic import (
    SCENARIOS,
    ConfigurationError,
    GenerationConfig,
    build_dataset,
    schemas,
    validate_dataset,
    write_dataset,
)
from mizan.infrastructure.synthetic.models import CURRENCY, UNAVAILABLE
from mizan.infrastructure.synthetic.writer import expected_mapping

SCENARIO_NAMES = tuple(definition.name for definition in SCENARIOS)
AMOUNT_TEXT = re.compile(r"^-?\d+\.\d{2}$")


def config(scenario: str = "normal", **overrides: object) -> GenerationConfig:
    values: dict[str, object] = {
        "scenario": scenario,
        "seed": 7,
        "order_count": 4,
        "start_date": date(2026, 1, 5),
    }
    values.update(overrides)
    return GenerationConfig(**values)  # type: ignore[arg-type]


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def read_bytes(root: Path) -> dict[str, bytes]:
    return {
        str(path.relative_to(root)): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


@pytest.mark.unit
def test_same_inputs_produce_identical_files(tmp_path: Path) -> None:
    first = write_dataset(build_dataset(config()), tmp_path / "first")
    second = write_dataset(build_dataset(config()), tmp_path / "second")

    assert read_bytes(first.root) == read_bytes(second.root)
    assert len(first.raw_files) == 5


@pytest.mark.unit
def test_different_seed_changes_amounts_and_dates(tmp_path: Path) -> None:
    base = build_dataset(config(seed=7))
    other = build_dataset(config(seed=8))

    assert [record.order_amount for record in base.orders] != [
        record.order_amount for record in other.orders
    ]
    assert [record.event_timestamp for record in base.payments] != [
        record.event_timestamp for record in other.payments
    ]


@pytest.mark.unit
def test_different_order_count_changes_dataset() -> None:
    small = build_dataset(config(order_count=2))
    large = build_dataset(config(order_count=5))

    assert len(small.orders) == 2
    assert len(large.orders) == 5


@pytest.mark.unit
@pytest.mark.parametrize("scenario", SCENARIO_NAMES)
def test_every_declared_scenario_validates(scenario: str) -> None:
    dataset = build_dataset(config(scenario))

    report = validate_dataset(dataset)

    assert report.ok, report.issues
    assert dataset.expected is not None
    assert dataset.expected.units
    assert dataset.scenario.name == scenario


@pytest.mark.unit
def test_relationships_are_consistent_across_sources() -> None:
    dataset = build_dataset(config("normal"))

    payments_by_reference = {record.gateway_reference: record for record in dataset.payments}
    batches = {record.settlement_batch_id: record for record in dataset.settlement_batches}
    banks = {record.bank_transaction_id: record for record in dataset.bank_transactions}
    orders = {record.order_reference: record for record in dataset.orders}

    for payment in dataset.payments:
        order = orders[payment.merchant_order_reference]
        assert payment.event_amount == order.order_amount
        assert payment.event_timestamp.date() >= order.order_created_at.date()

    for line in dataset.settlement_lines:
        assert line.gateway_reference in payments_by_reference
        assert line.settlement_batch_id in batches
        assert line.line_amount == payments_by_reference[line.gateway_reference].event_amount

    for linkage in dataset.linkages:
        if linkage.relationship == "settlement_to_bank":
            batch = batches[linkage.source_ids[0]]
            bank = banks[linkage.target_ids[0]]
            assert bank.posted_amount == batch.net_payout


@pytest.mark.unit
def test_net_payout_and_bank_credit_follow_the_batch() -> None:
    dataset = build_dataset(config("settlement_fees"))
    batches = {record.settlement_batch_id: record for record in dataset.settlement_batches}
    banks = {record.bank_transaction_id: record for record in dataset.bank_transactions}

    for linkage in dataset.linkages:
        if linkage.relationship != "settlement_to_bank":
            continue
        batch = batches[linkage.source_ids[0]]
        expected_net = (
            batch.gross_amount
            - batch.documented_fee_amount
            - batch.documented_adjustment_amount
            - batch.unexplained_residual_amount
        )
        assert batch.net_payout == expected_net
        assert banks[linkage.target_ids[0]].posted_amount == batch.net_payout


@pytest.mark.unit
def test_monetary_values_use_exact_decimals() -> None:
    dataset = build_dataset(config("normal"))

    for amount in (
        *(record.order_amount for record in dataset.orders),
        *(record.event_amount for record in dataset.payments),
        *(record.gross_amount for record in dataset.settlement_batches),
        *(record.net_payout for record in dataset.settlement_batches),
        *(record.posted_amount for record in dataset.bank_transactions),
    ):
        assert isinstance(amount, Decimal)
        assert amount == amount.quantize(Decimal("0.01"))
        assert amount > 0

    total = sum(record.order_amount for record in dataset.orders)
    assert total == sum(record.order_amount for record in dataset.orders)


@pytest.mark.unit
def test_amounts_are_written_as_fixed_point_text(tmp_path: Path) -> None:
    written = write_dataset(build_dataset(config()), tmp_path)

    for path in written.raw_files:
        for row in read_rows(path):
            for name, value in row.items():
                if "amount" in name or name in ("net_payout",):
                    assert AMOUNT_TEXT.match(value), f"{path.name}:{name}={value!r}"


@pytest.mark.unit
def test_written_files_match_the_declared_schema(tmp_path: Path) -> None:
    written = write_dataset(build_dataset(config()), tmp_path)

    for path in written.raw_files:
        schema = schemas.SCHEMA_BY_FILE[path.name]
        with path.open(encoding="utf-8", newline="") as handle:
            header = next(csv.reader(handle))
        assert tuple(header) == schema.column_names
        for row in read_rows(path):
            assert tuple(row) == schema.column_names


@pytest.mark.unit
def test_expected_outcomes_stay_out_of_the_source_files(tmp_path: Path) -> None:
    written = write_dataset(build_dataset(config("normal")), tmp_path)

    raw_text = "\n".join(path.read_text(encoding="utf-8") for path in written.raw_files)
    assert "declared_disposition" not in raw_text
    assert "evaluation_reference" not in raw_text
    assert "orders-payments" not in raw_text
    assert written.expected_outcomes.parent.name == "expected"
    assert written.expected_outcomes.read_text(encoding="utf-8").count('"not_for_mizan": true') == 1
    assert all(path.parent.name == "raw" for path in written.raw_files)


@pytest.mark.unit
def test_settlement_lines_can_be_declared_unavailable(tmp_path: Path) -> None:
    dataset = build_dataset(config("normal", include_settlement_lines=False))
    written = write_dataset(dataset, tmp_path)

    assert dataset.settlement_lines == ()
    assert validate_dataset(dataset).ok
    assert all(batch.line_detail_available == "false" for batch in dataset.settlement_batches)
    lines = read_rows(tmp_path / "raw" / schemas.SETTLEMENT_LINES_FILE)
    assert lines == []
    assert len(written.raw_files) == 5


@pytest.mark.unit
def test_expected_outcomes_are_reproducible() -> None:
    first = expected_mapping(build_dataset(config("missing_counterparts")).expected)
    second = expected_mapping(build_dataset(config("missing_counterparts")).expected)

    assert first == second


@pytest.mark.unit
def test_one_to_many_splits_one_payout_across_bank_credits() -> None:
    dataset = build_dataset(config("one_to_many", order_count=2))

    batch = dataset.settlement_batches[0]
    split = [
        linkage
        for linkage in dataset.linkages
        if linkage.relationship == "settlement_to_bank_split"
    ]
    assert len(split) == 1
    credits = [
        record
        for record in dataset.bank_transactions
        if record.bank_transaction_id in split[0].target_ids
    ]
    assert len(credits) == 3
    assert sum(record.posted_amount for record in credits) == batch.net_payout


@pytest.mark.unit
def test_many_to_one_aggregates_captures_into_one_batch() -> None:
    dataset = build_dataset(config("many_to_one", order_count=3))

    assert len(dataset.settlement_batches) == 1
    assert len(dataset.settlement_lines) == 3
    assert len(dataset.bank_transactions) == 1
    batch = dataset.settlement_batches[0]
    assert batch.gross_amount == sum(record.order_amount for record in dataset.orders)


@pytest.mark.unit
def test_missing_counterparts_declare_gaps_without_loss() -> None:
    dataset = build_dataset(config("missing_counterparts", order_count=3))

    order_without_capture = dataset.orders[0]
    captures = [
        record
        for record in dataset.payments
        if record.merchant_order_reference == order_without_capture.order_reference
    ]
    assert [record.event_type for record in captures] == ["authorization"]
    assert len(dataset.settlement_batches) == 1
    assert dataset.bank_transactions == ()

    expectations = {unit.unit_ref: unit for unit in dataset.expected.units}
    no_capture = expectations[f"{order_without_capture.order_id}-orders-payments"]
    assert no_capture.declared_disposition is None
    assert "loss" not in no_capture.structural_expectation.lower()


@pytest.mark.unit
def test_duplicates_repeat_the_declared_rows(tmp_path: Path) -> None:
    dataset = build_dataset(config("duplicates", order_count=2))
    written = write_dataset(dataset, tmp_path)

    assert dataset.duplicates
    payments = read_rows(tmp_path / "raw" / schemas.PAYMENTS_FILE)
    repeated_id = dataset.duplicates[0]
    assert sum(1 for row in payments if row["payment_id"] == repeated_id) == 2
    assert written.expected_outcomes.exists()


@pytest.mark.unit
def test_ambiguous_candidates_are_not_confirmed() -> None:
    dataset = build_dataset(config("ambiguous_candidates", order_count=2))

    first, second = dataset.payments
    assert first.merchant_order_reference == UNAVAILABLE
    assert second.merchant_order_reference == UNAVAILABLE
    assert first.event_amount == second.event_amount

    ambiguous = [
        unit
        for unit in dataset.expected.units
        if unit.declared_disposition == schemas.DISPOSITION_AMBIGUOUS
    ]
    assert len(ambiguous) == 2
    assert all(unit.provisional for unit in ambiguous)
    assert not any(
        unit.declared_disposition == schemas.DISPOSITION_CONFIRMED
        and unit.unit_ref.endswith("orders-payments")
        for unit in dataset.expected.units
    )


@pytest.mark.unit
def test_partial_captures_and_refunds_are_declared_provisional() -> None:
    dataset = build_dataset(config("partial_captures", order_count=3))

    order_amounts = {record.order_reference: record.order_amount for record in dataset.orders}
    first_order = dataset.orders[0]
    captures = [
        record
        for record in dataset.payments
        if record.merchant_order_reference == first_order.order_reference
    ]
    assert len(captures) == 2
    assert (
        sum(record.event_amount for record in captures)
        == order_amounts[first_order.order_reference]
    )
    refunds = [record for record in dataset.payments if record.event_type == "refund"]
    assert len(refunds) == 1
    assert any(
        unit.declared_disposition is None and "OQ-012" in unit.open_questions
        for unit in dataset.expected.units
    )


@pytest.mark.unit
def test_settlement_fees_separate_components_from_residuals() -> None:
    dataset = build_dataset(config("settlement_fees", order_count=3))

    documented_only, with_residual, undocumented = dataset.settlement_batches
    assert documented_only.unexplained_residual_amount == Decimal("0.00")
    assert with_residual.documented_fee_amount > 0
    assert with_residual.unexplained_residual_amount > 0
    assert undocumented.documented_fee_amount == Decimal("0.00")
    assert undocumented.net_payout < undocumented.gross_amount


@pytest.mark.unit
def test_delayed_settlement_records_the_declared_gaps() -> None:
    dataset = build_dataset(config("delayed_settlement", order_count=2))

    late_settlement = dataset.settlement_batches[0]
    capture = dataset.payments[0]
    assert (late_settlement.settlement_date - capture.event_timestamp.date()).days == 9

    late_credit = dataset.bank_transactions[1]
    second_batch = dataset.settlement_batches[1]
    assert (late_credit.posting_date - second_batch.settlement_date).days == 7
    assert any("no delay breach is classified" in unit.note for unit in dataset.expected.units)


@pytest.mark.unit
def test_invalid_input_declares_one_bad_row_per_file(tmp_path: Path) -> None:
    dataset = build_dataset(config("invalid_input", order_count=2))
    written = write_dataset(dataset, tmp_path)

    declared = {row.file_name for row in dataset.invalid_rows}
    assert declared == {
        schemas.ORDERS_FILE,
        schemas.PAYMENTS_FILE,
        schemas.SETTLEMENTS_FILE,
        schemas.SETTLEMENT_LINES_FILE,
        schemas.BANK_FILE,
    }
    settlements = read_rows(tmp_path / "raw" / schemas.SETTLEMENTS_FILE)
    assert settlements[-1]["currency"] == "USD"
    assert len(written.raw_files) == 5


@pytest.mark.unit
@pytest.mark.parametrize(
    ("scenario", "options", "message"),
    (
        ("normal", {"order_count": 0}, "between"),
        ("normal", {"order_count": 501}, "between"),
        ("normal", {"seed": "7"}, "seed"),
        ("normal", {"currency": "USD"}, "EGP"),
        ("normal", {"start_date": "2026-01-05"}, "date"),
        ("normal", {"extra": {"fee_rate": 1}}, "not supported"),
        ("", {}, "non-empty"),
    ),
)
def test_invalid_configurations_are_refused(
    scenario: str, options: dict[str, object], message: str
) -> None:
    values: dict[str, object] = {
        "scenario": scenario,
        "seed": 7,
        "order_count": 4,
        "start_date": date(2026, 1, 5),
    }
    values.update(options)
    with pytest.raises(ConfigurationError, match=message):
        GenerationConfig(**values)  # type: ignore[arg-type]


@pytest.mark.unit
@pytest.mark.parametrize(
    ("scenario", "order_count", "message"),
    (
        ("nope", 3, "unknown scenario"),
        ("many_to_one", 2, "at least"),
        ("settlement_fees", 2, "at least"),
    ),
)
def test_build_dataset_refuses_an_undeclared_or_unsized_scenario(
    scenario: str, order_count: int, message: str
) -> None:
    with pytest.raises(ConfigurationError, match=message):
        build_dataset(
            GenerationConfig(
                scenario=scenario,
                seed=1,
                order_count=order_count,
                start_date=date(2026, 1, 5),
            )
        )


@pytest.mark.unit
def test_every_currency_is_egp() -> None:
    dataset = build_dataset(config("normal"))

    assert {record.currency for record in dataset.orders} == {CURRENCY}
    assert {record.currency for record in dataset.payments} == {CURRENCY}
    assert {record.currency for record in dataset.settlement_batches} == {CURRENCY}
    assert {record.currency for record in dataset.bank_transactions} == {CURRENCY}
