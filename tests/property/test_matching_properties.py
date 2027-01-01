"""Property checks for Conservative Matching and boundary-outcome invariants."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.engine import (
    CanonicalRecordFacts,
    OrderFact,
    PaymentFact,
    evaluate_matching_run,
)
from mizan.infrastructure.processing.matching_rules import (
    build_matching_rule_payload,
    validate_matching_rule_payload,
)

pytestmark = pytest.mark.property

NOW = datetime(2026, 1, 5, 10, 0, tzinfo=UTC)
_AMOUNT = st.decimals(
    min_value=Decimal("0.01"),
    max_value=Decimal("9999.99"),
    places=2,
    allow_nan=False,
    allow_infinity=False,
)
_DAY_DELTA = st.integers(min_value=-7, max_value=7)
_DISPOSITIONS = {
    BoundaryDisposition.CONFIRMED_MATCH,
    BoundaryDisposition.AMBIGUOUS_CANDIDATE,
    BoundaryDisposition.UNMATCHED_EXCEPTION,
}
_FORBIDDEN_STATEMENTS = ("unpaid", "received", "settled money", "money was captured")


def _scopes() -> list[dict[str, object]]:
    return [
        {
            "scope_id": "scope-a",
            "gateway_id": "gateway-a",
            "bank_account_reference": "account-a",
            "source_files": [
                {"supplied_file_name": "a-orders.csv", "source_category": "Orders"},
                {
                    "supplied_file_name": "a-payments.csv",
                    "source_category": "Payment Transactions",
                },
                {
                    "supplied_file_name": "a-lines.csv",
                    "source_category": "Gateway Settlements",
                },
            ],
        },
        {
            "scope_id": "scope-b",
            "gateway_id": "gateway-b",
            "bank_account_reference": "account-b",
            "source_files": [
                {"supplied_file_name": "b-orders.csv", "source_category": "Orders"},
                {
                    "supplied_file_name": "b-payments.csv",
                    "source_category": "Payment Transactions",
                },
                {
                    "supplied_file_name": "b-lines.csv",
                    "source_category": "Gateway Settlements",
                },
            ],
        },
    ]


def _rule_set():
    payload = build_matching_rule_payload(scopes=_scopes())
    return validate_matching_rule_payload(payload, configuration_format_version="1")


def _base(record_id: uuid.UUID, file_id: uuid.UUID, file_name: str, category: str, row: int = 2):
    return {
        "canonical_record_id": record_id,
        "canonicalization_run_id": uuid.UUID(int=999),
        "raw_record_id": uuid.uuid5(uuid.NAMESPACE_URL, f"raw:{record_id}"),
        "validation_result_id": uuid.uuid5(uuid.NAMESPACE_URL, f"validation:{record_id}"),
        "source_file_id": file_id,
        "source_file_name": file_name,
        "source_category": category,
        "source_row_number": row,
    }


def _order(
    record_id: uuid.UUID,
    file_id: uuid.UUID,
    ref: str,
    *,
    amount: Decimal,
    created_at: datetime,
    status: str = "confirmed",
) -> OrderFact:
    return OrderFact(
        **_base(record_id, file_id, "a-orders.csv", "Orders"),
        order_id=f"order-{record_id}",
        order_reference=ref,
        order_status=status,
        order_amount=amount,
        currency="EGP",
        order_created_at=created_at,
    )


def _payment(
    record_id: uuid.UUID,
    file_id: uuid.UUID,
    gateway_ref: str,
    merchant_ref: str | None,
    *,
    amount: Decimal,
    timestamp: datetime,
    event_type: str = "capture",
    event_status: str = "captured",
) -> PaymentFact:
    return PaymentFact(
        **_base(record_id, file_id, "a-payments.csv", "Payment Transactions"),
        payment_id=f"payment-{record_id}",
        event_type=event_type,
        event_status=event_status,
        event_amount=amount,
        currency="EGP",
        gateway_reference=gateway_ref,
        event_timestamp=timestamp,
        merchant_order_reference=merchant_ref,
        merchant_order_reference_available=merchant_ref is not None,
    )


def _evaluate(orders: tuple[OrderFact, ...], payments: tuple[PaymentFact, ...]):
    file_orders = orders[0].source_file_id if orders else uuid.UUID(int=1)
    file_payments = payments[0].source_file_id if payments else uuid.UUID(int=2)
    return evaluate_matching_run(
        run_id=uuid.UUID(int=5000),
        rule_set=_rule_set(),
        facts=CanonicalRecordFacts(
            orders=orders,
            payments=payments,
            settlement_batches=(),
            settlement_lines=(),
        ),
        scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )


def _member_ids(item) -> frozenset[uuid.UUID]:
    return frozenset(member.canonical_record_id for member in item.unit.members)


def _statement_text(result) -> str:
    parts: list[str] = []
    for item in result.unit_results:
        if item.outcome is None:
            continue
        parts.append(item.outcome.reason_code)
        parts.append(item.outcome.disposition.value)
        for marker in item.outcome.evidence_markers:
            parts.append(marker.marker_context)
        for reference in item.outcome.evidence_references:
            if reference.cited_value_context:
                parts.append(reference.cited_value_context)
    return " ".join(parts).lower()


@given(amount=_AMOUNT, day_delta=_DAY_DELTA)
def test_amount_and_date_alone_never_confirm_a_match(amount: Decimal, day_delta: int) -> None:
    file_orders, file_payments = uuid.UUID(int=11), uuid.UUID(int=12)
    order_id, payment_id = uuid.UUID(int=101), uuid.UUID(int=102)
    result = _evaluate(
        (
            _order(
                order_id,
                file_orders,
                "ORDER-REF",
                amount=amount,
                created_at=NOW,
            ),
        ),
        (
            _payment(
                payment_id,
                file_payments,
                "GW-1",
                "PAYMENT-REF",
                amount=amount,
                timestamp=NOW + timedelta(days=day_delta),
            ),
        ),
    )

    assert all(
        outcome.disposition is not BoundaryDisposition.CONFIRMED_MATCH
        for outcome in result.outcomes
    )
    assert all(
        item.outcome is None or item.outcome.disposition is not BoundaryDisposition.CONFIRMED_MATCH
        for item in result.unit_results
    )
    by_members = {_member_ids(item): item for item in result.unit_results}
    assert frozenset({order_id, payment_id}) not in by_members
    assert by_members[frozenset({order_id})].outcome is not None
    assert (
        by_members[frozenset({order_id})].outcome.disposition
        is BoundaryDisposition.UNMATCHED_EXCEPTION
    )


@given(candidate_count=st.integers(min_value=2, max_value=5), amount=_AMOUNT)
def test_ambiguous_units_keep_a_complete_candidate_set_without_selection(
    candidate_count: int,
    amount: Decimal,
) -> None:
    file_orders, file_payments = uuid.UUID(int=21), uuid.UUID(int=22)
    order_id = uuid.UUID(int=201)
    payment_ids = tuple(uuid.UUID(int=210 + index) for index in range(candidate_count))
    result = _evaluate(
        (_order(order_id, file_orders, "SHARED-REF", amount=amount, created_at=NOW),),
        tuple(
            _payment(
                payment_id,
                file_payments,
                f"GW-{index}",
                "SHARED-REF",
                amount=amount,
                timestamp=NOW,
            )
            for index, payment_id in enumerate(payment_ids, start=1)
        ),
    )

    ambiguous = [
        item
        for item in result.unit_results
        if item.outcome is not None
        and item.outcome.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE
    ]
    assert len(ambiguous) == 1
    unit_result = ambiguous[0]
    outcome = unit_result.outcome
    assert outcome is not None
    expected_members = {order_id, *payment_ids}
    assert set(outcome.composition_member_ids) == expected_members
    assert {member.canonical_record_id for member in unit_result.unit.members} == expected_members
    assert unit_result.unit.composition is RelationshipComposition.ONE_TO_MANY
    assert outcome.candidate_set_id is not None
    assert outcome.match_group_id is None
    for attribute in ("rank", "score", "selected_candidate_id", "selected_candidate"):
        assert not hasattr(outcome, attribute)
    summary = result.summary()
    dispositions = summary["dispositions"]
    assert isinstance(dispositions, dict)
    assert dispositions.get("Confirmed Match", 0) == 0


@given(
    confirmed_count=st.integers(min_value=0, max_value=3),
    unmatched_count=st.integers(min_value=0, max_value=3),
    ambiguous=st.booleans(),
    undetermined=st.booleans(),
    amount=_AMOUNT,
)
def test_confirmed_count_equals_confirmed_dispositions_and_excludes_ambiguous(
    confirmed_count: int,
    unmatched_count: int,
    ambiguous: bool,
    undetermined: bool,
    amount: Decimal,
) -> None:
    file_orders, file_payments = uuid.UUID(int=31), uuid.UUID(int=32)
    orders: list[OrderFact] = []
    payments: list[PaymentFact] = []
    next_id = 300

    for index in range(confirmed_count):
        order_id = uuid.UUID(int=next_id)
        payment_id = uuid.UUID(int=next_id + 1)
        next_id += 2
        ref = f"CONF-{index}"
        orders.append(_order(order_id, file_orders, ref, amount=amount, created_at=NOW))
        payments.append(
            _payment(
                payment_id,
                file_payments,
                f"GW-C-{index}",
                ref,
                amount=amount,
                timestamp=NOW,
            )
        )

    for index in range(unmatched_count):
        order_id = uuid.UUID(int=next_id)
        next_id += 1
        orders.append(
            _order(order_id, file_orders, f"UNMATCH-{index}", amount=amount, created_at=NOW)
        )

    if ambiguous:
        order_id = uuid.UUID(int=next_id)
        next_id += 1
        orders.append(_order(order_id, file_orders, "AMB-REF", amount=amount, created_at=NOW))
        for index in range(2):
            payment_id = uuid.UUID(int=next_id)
            next_id += 1
            payments.append(
                _payment(
                    payment_id,
                    file_payments,
                    f"GW-A-{index}",
                    "AMB-REF",
                    amount=amount,
                    timestamp=NOW,
                )
            )

    if undetermined:
        payment_id = uuid.UUID(int=next_id)
        payments.append(
            _payment(
                payment_id,
                file_payments,
                "GW-U",
                None,
                amount=amount,
                timestamp=NOW,
            )
        )

    if not orders and not payments:
        orders.append(
            _order(uuid.UUID(int=399), file_orders, "ONLY-ORDER", amount=amount, created_at=NOW)
        )

    result = _evaluate(tuple(orders), tuple(payments))
    confirmed = [
        outcome
        for outcome in result.outcomes
        if outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH
    ]
    summary = result.summary()
    dispositions = summary["dispositions"]
    assert isinstance(dispositions, dict)
    assert dispositions.get("Confirmed Match", 0) == len(confirmed)
    assert dispositions.get("Confirmed Match", 0) == confirmed_count
    if ambiguous:
        assert dispositions.get("Ambiguous Candidate", 0) >= 1
        assert dispositions.get("Confirmed Match", 0) == confirmed_count


@given(
    extra_candidates=st.integers(min_value=0, max_value=3),
    include_unmatched=st.booleans(),
    amount=_AMOUNT,
)
def test_unit_members_are_retained_once_and_match_the_recorded_composition(
    extra_candidates: int,
    include_unmatched: bool,
    amount: Decimal,
) -> None:
    file_orders, file_payments = uuid.UUID(int=41), uuid.UUID(int=42)
    order_id = uuid.UUID(int=401)
    payment_ids = tuple(uuid.UUID(int=410 + index) for index in range(extra_candidates + 1))
    orders = [_order(order_id, file_orders, "MEM-REF", amount=amount, created_at=NOW)]
    payments = [
        _payment(
            payment_id,
            file_payments,
            f"GW-M-{index}",
            "MEM-REF",
            amount=amount,
            timestamp=NOW,
        )
        for index, payment_id in enumerate(payment_ids, start=1)
    ]
    unmatched_id = uuid.UUID(int=499)
    if include_unmatched:
        orders.append(
            _order(unmatched_id, file_orders, "MEM-UNMATCH", amount=amount, created_at=NOW)
        )

    result = _evaluate(tuple(orders), tuple(payments))
    supplied_ids = {order.canonical_record_id for order in orders} | {
        payment.canonical_record_id for payment in payments
    }
    recorded_ids = [
        member.canonical_record_id for item in result.unit_results for member in item.unit.members
    ]

    assert set(recorded_ids) == supplied_ids
    assert len(recorded_ids) == len(set(recorded_ids))
    if include_unmatched:
        assert unmatched_id in recorded_ids

    for item in result.unit_results:
        member_ids = [member.canonical_record_id for member in item.unit.members]
        assert member_ids
        assert len(member_ids) == len(set(member_ids))
        if item.outcome is not None and item.outcome.composition_member_ids:
            assert set(item.outcome.composition_member_ids) == set(member_ids)

    target = next(item for item in result.unit_results if order_id in _member_ids(item))
    assert order_id in _member_ids(target)
    assert set(payment_ids).issubset(_member_ids(target))
    if extra_candidates == 0:
        assert target.unit.composition is RelationshipComposition.ONE_TO_ONE
        assert target.outcome is not None
        assert target.outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH
    else:
        assert target.unit.composition is RelationshipComposition.ONE_TO_MANY
        assert target.outcome is not None
        assert target.outcome.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE


@given(
    amount=_AMOUNT,
    event_status=st.sampled_from(("authorized", "approved", "captured")),
)
def test_authorization_without_capture_asserts_neither_capture_nor_unpaid(
    amount: Decimal,
    event_status: str,
) -> None:
    file_orders, file_payments = uuid.UUID(int=51), uuid.UUID(int=52)
    order_id, payment_id = uuid.UUID(int=501), uuid.UUID(int=502)
    result = _evaluate(
        (_order(order_id, file_orders, "AUTH-REF", amount=amount, created_at=NOW),),
        (
            _payment(
                payment_id,
                file_payments,
                "GW-AUTH",
                "AUTH-REF",
                amount=amount,
                timestamp=NOW,
                event_type="authorization",
                event_status=event_status,
            ),
        ),
    )

    excluded = {item.canonical_record_id: item.reason.value for item in result.excluded_records}
    assert excluded[payment_id] == "non_capture_payment"
    assert all(
        outcome.disposition is not BoundaryDisposition.CONFIRMED_MATCH
        for outcome in result.outcomes
    )
    statements = _statement_text(result)
    for forbidden in _FORBIDDEN_STATEMENTS:
        assert forbidden not in statements
    order_unit = next(item for item in result.unit_results if order_id in _member_ids(item))
    assert order_unit.outcome is not None
    assert order_unit.outcome.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION
    assert order_unit.outcome.reason_code == "no_exact_key_counterpart"


@given(
    confirmed_count=st.integers(min_value=0, max_value=2),
    unmatched_count=st.integers(min_value=0, max_value=2),
    cancelled=st.booleans(),
    missing_reference=st.booleans(),
    amount=_AMOUNT,
)
def test_evaluated_units_have_one_disposition_and_unevaluated_units_have_none(
    confirmed_count: int,
    unmatched_count: int,
    cancelled: bool,
    missing_reference: bool,
    amount: Decimal,
) -> None:
    file_orders, file_payments = uuid.UUID(int=61), uuid.UUID(int=62)
    orders: list[OrderFact] = []
    payments: list[PaymentFact] = []
    next_id = 600

    for index in range(confirmed_count):
        order_id = uuid.UUID(int=next_id)
        payment_id = uuid.UUID(int=next_id + 1)
        next_id += 2
        ref = f"EVAL-{index}"
        orders.append(_order(order_id, file_orders, ref, amount=amount, created_at=NOW))
        payments.append(
            _payment(
                payment_id,
                file_payments,
                f"GW-E-{index}",
                ref,
                amount=amount,
                timestamp=NOW,
            )
        )

    for index in range(unmatched_count):
        order_id = uuid.UUID(int=next_id)
        next_id += 1
        orders.append(_order(order_id, file_orders, f"OPEN-{index}", amount=amount, created_at=NOW))

    if cancelled:
        orders.append(
            _order(
                uuid.UUID(int=next_id),
                file_orders,
                "CANCELLED-REF",
                amount=amount,
                created_at=NOW,
                status="cancelled",
            )
        )
        next_id += 1

    if missing_reference:
        payments.append(
            _payment(
                uuid.UUID(int=next_id),
                file_payments,
                "GW-MISS",
                None,
                amount=amount,
                timestamp=NOW,
            )
        )

    if not orders and not payments:
        orders.append(
            _order(uuid.UUID(int=699), file_orders, "FALLBACK", amount=amount, created_at=NOW)
        )

    result = _evaluate(tuple(orders), tuple(payments))
    eligible = [
        item for item in result.unit_results if item.unit.eligibility is UnitEligibility.ELIGIBLE
    ]
    unevaluated = [
        item
        for item in result.unit_results
        if item.unit.eligibility is not UnitEligibility.ELIGIBLE
    ]

    if not eligible:
        assert result.outcomes == ()
        assert all(item.outcome is None for item in result.unit_results)
        return

    for item in eligible:
        assert item.outcome is not None
        assert item.outcome.disposition in _DISPOSITIONS
    for item in unevaluated:
        assert item.outcome is None
        assert item.unit.eligibility in {UnitEligibility.INELIGIBLE, UnitEligibility.UNDETERMINED}

    summary = result.summary()
    assert summary["outcomes_total"] == len(eligible)
    assert summary["outcomes_total"] != len(result.unit_results) or not unevaluated
    unmatched_count_recorded = summary["dispositions"].get("Unmatched / Exception", 0)  # type: ignore[union-attr]
    assert unmatched_count_recorded == sum(
        1
        for item in eligible
        if item.outcome is not None
        and item.outcome.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION
    )
    assert all(item.outcome is None for item in unevaluated)


@given(
    shape=st.sampled_from(("confirmed", "ambiguous", "unmatched")),
    amount=_AMOUNT,
)
def test_disposition_and_evidence_shape_agree(shape: str, amount: Decimal) -> None:
    file_orders, file_payments = uuid.UUID(int=71), uuid.UUID(int=72)
    order_id = uuid.UUID(int=701)
    orders = (_order(order_id, file_orders, "SHAPE-REF", amount=amount, created_at=NOW),)
    if shape == "confirmed":
        payments = (
            _payment(
                uuid.UUID(int=702),
                file_payments,
                "GW-S-1",
                "SHAPE-REF",
                amount=amount,
                timestamp=NOW,
            ),
        )
    elif shape == "ambiguous":
        payments = (
            _payment(
                uuid.UUID(int=702),
                file_payments,
                "GW-S-1",
                "SHAPE-REF",
                amount=amount,
                timestamp=NOW,
            ),
            _payment(
                uuid.UUID(int=703),
                file_payments,
                "GW-S-2",
                "SHAPE-REF",
                amount=amount,
                timestamp=NOW,
            ),
        )
    else:
        payments = (
            _payment(
                uuid.UUID(int=702),
                file_payments,
                "GW-S-1",
                "OTHER-REF",
                amount=amount,
                timestamp=NOW,
            ),
        )

    result = _evaluate(orders, payments)
    expected = {
        "confirmed": BoundaryDisposition.CONFIRMED_MATCH,
        "ambiguous": BoundaryDisposition.AMBIGUOUS_CANDIDATE,
        "unmatched": BoundaryDisposition.UNMATCHED_EXCEPTION,
    }[shape]
    assert result.outcomes
    assert any(outcome.disposition is expected for outcome in result.outcomes)
    for outcome in result.outcomes:
        if outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH:
            assert outcome.match_group_id is not None
            assert outcome.candidate_set_id is None
        elif outcome.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
            assert outcome.candidate_set_id is not None
            assert outcome.match_group_id is None
        else:
            assert outcome.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION
            assert outcome.match_group_id is None
            assert outcome.candidate_set_id is None
