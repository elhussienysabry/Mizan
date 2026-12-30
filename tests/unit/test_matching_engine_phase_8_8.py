"""Unit tests for Phase 8.8 matching rules and pure evaluation."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from types import SimpleNamespace

import pytest

from mizan.domain.matching.contracts import MemberSide, ReconciliationBoundary, UnitEligibility
from mizan.domain.matching.engine import (
    CanonicalRecordFacts,
    OrderFact,
    PaymentFact,
    SettlementBatchFact,
    SettlementLineFact,
    evaluate_matching_run,
)
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.processing.matching_rules import (
    build_matching_rule_payload,
    resolve_matching_scopes,
    validate_matching_rule_payload,
)

NOW = datetime(2026, 1, 1, tzinfo=UTC)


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
        "raw_record_id": uuid.uuid4(),
        "validation_result_id": uuid.uuid4(),
        "source_file_id": file_id,
        "source_file_name": file_name,
        "source_category": category,
        "source_row_number": row,
    }


def _order(record_id, file_id, file_name, ref, status="confirmed", amount="100.00"):
    return OrderFact(
        **_base(record_id, file_id, file_name, "Orders"),
        order_id=f"order-{record_id}",
        order_reference=ref,
        order_status=status,
        order_amount=Decimal(amount),
        currency="EGP",
        order_created_at=NOW,
    )


def _payment(
    record_id,
    file_id,
    file_name,
    gateway_ref,
    merchant_ref,
    *,
    event_type="capture",
    event_status="captured",
    amount="100.00",
):
    return PaymentFact(
        **_base(record_id, file_id, file_name, "Payment Transactions"),
        payment_id=f"payment-{record_id}",
        event_type=event_type,
        event_status=event_status,
        event_amount=Decimal(amount),
        currency="EGP",
        gateway_reference=gateway_ref,
        event_timestamp=NOW,
        merchant_order_reference=merchant_ref,
        merchant_order_reference_available=merchant_ref is not None,
    )


def _batch(record_id, file_id, file_name, batch_id, *, detail=True, adjustment="0.00"):
    return SettlementBatchFact(
        **_base(record_id, file_id, file_name, "Gateway Settlements"),
        settlement_batch_id=batch_id,
        settlement_date=date(2026, 1, 1),
        gross_amount=Decimal("100.00"),
        documented_fee_amount=Decimal("0.00"),
        documented_adjustment_amount=Decimal(adjustment),
        unexplained_residual_amount=Decimal("0.00"),
        net_payout=Decimal("100.00"),
        currency="EGP",
        line_detail_available=detail,
    )


def _line(
    record_id,
    file_id,
    file_name,
    batch_id,
    gateway_ref,
    *,
    line_type="capture",
    amount="100.00",
):
    return SettlementLineFact(
        **_base(record_id, file_id, file_name, "Gateway Settlements"),
        settlement_line_id=f"line-{record_id}",
        settlement_batch_id=batch_id,
        gateway_reference=gateway_ref,
        line_type=line_type,
        line_amount=Decimal(amount),
        currency="EGP",
    )


def test_generic_or_relaxed_rule_configuration_is_rejected() -> None:
    with pytest.raises(MatchingRuleValidationError):
        validate_matching_rule_payload(
            {"scope": "matching", "provisional": True},
            configuration_format_version="1",
        )
    payload = build_matching_rule_payload(scopes=_scopes())
    payload["monetary_tolerance"] = "0.01"
    with pytest.raises(MatchingRuleValidationError):
        validate_matching_rule_payload(payload, configuration_format_version="1")
    payload = build_matching_rule_payload(scopes=_scopes())
    payload["scopes"][1]["source_files"][0]["supplied_file_name"] = "a-orders.csv"
    with pytest.raises(MatchingRuleValidationError):
        validate_matching_rule_payload(payload, configuration_format_version="1")


def test_scope_resolution_requires_trusted_complete_bindings() -> None:
    rule_set = _rule_set()
    files = [
        SimpleNamespace(
            file_id=uuid.uuid4(), supplied_file_name="a-orders.csv", source_category="Orders"
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="a-payments.csv",
            source_category="Payment Transactions",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="a-lines.csv",
            source_category="Gateway Settlements",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(), supplied_file_name="b-orders.csv", source_category="Orders"
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="b-payments.csv",
            source_category="Payment Transactions",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="b-lines.csv",
            source_category="Gateway Settlements",
        ),
    ]
    resolved = resolve_matching_scopes(
        rule_set=rule_set,
        snapshot_files=files,
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )
    assert set(resolved.scope_by_file_id.values()) == {"scope-a", "scope-b"}

    unbound = files + [
        SimpleNamespace(
            file_id=uuid.uuid4(), supplied_file_name="extra-orders.csv", source_category="Orders"
        )
    ]
    with pytest.raises(MatchingRuleValidationError):
        resolve_matching_scopes(
            rule_set=rule_set,
            snapshot_files=unbound,
            declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
        )


def test_engine_confirmed_unmatched_ambiguous_and_undetermined() -> None:
    rule_set = _rule_set()
    file_orders = uuid.uuid4()
    file_payments = uuid.uuid4()
    o1, p1 = uuid.uuid4(), uuid.uuid4()
    o2, p2 = uuid.uuid4(), uuid.uuid4()
    o3, p3a, p3b, p4 = (uuid.uuid4() for _ in range(4))
    facts = CanonicalRecordFacts(
        orders=(
            _order(o1, file_orders, "a-orders.csv", "REF-1"),
            _order(o2, file_orders, "a-orders.csv", "REF-2", amount="200.00"),
            _order(o3, file_orders, "a-orders.csv", "REF-3", amount="300.00"),
            _order(p4, file_orders, "a-orders.csv", "REF-4", status="cancelled", amount="400.00"),
        ),
        payments=(
            _payment(p1, file_payments, "a-payments.csv", "GW-1", "REF-1"),
            _payment(p2, file_payments, "a-payments.csv", "GW-2", None, amount="200.00"),
            _payment(p3a, file_payments, "a-payments.csv", "GW-3A", "REF-3", amount="300.00"),
            _payment(p3b, file_payments, "a-payments.csv", "GW-3B", "REF-3", amount="300.00"),
        ),
        settlement_batches=(),
        settlement_lines=(),
    )
    result = evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )
    by_members = {
        frozenset(member.canonical_record_id for member in item.unit.members): item
        for item in result.unit_results
    }
    assert by_members[frozenset({o1, p1})].unit.eligibility is UnitEligibility.ELIGIBLE
    assert by_members[frozenset({o1, p1})].outcome.disposition.value == "Confirmed Match"
    assert by_members[frozenset({o2})].outcome.disposition.value == "Unmatched / Exception"
    assert by_members[frozenset({p2})].unit.eligibility is UnitEligibility.UNDETERMINED
    assert by_members[frozenset({p2})].outcome is None
    assert by_members[frozenset({p4})].unit.eligibility is UnitEligibility.INELIGIBLE
    assert by_members[frozenset({p4})].outcome is None
    ambiguous = by_members[frozenset({o3, p3a, p3b})]
    assert ambiguous.outcome.disposition.value == "Ambiguous Candidate"
    assert set(ambiguous.outcome.composition_member_ids) == {o3, p3a, p3b}
    assert all(
        member.side in (MemberSide.FIRST_STAGE, MemberSide.SECOND_STAGE)
        for member in ambiguous.unit.members
    )


def test_engine_isolates_scopes_and_excludes_out_of_scope_rows() -> None:
    rule_set = _rule_set()
    a_o, a_p, a_l, b_o, b_p, b_l = (uuid.uuid4() for _ in range(6))
    file_a_o, file_a_p, file_a_l = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    file_b_o, file_b_p, file_b_l = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    oa, pa, oab, pb = (uuid.uuid4() for _ in range(4))
    refund_p, la, lb, refund_l, batch_a, batch_b, no_detail_batch = (uuid.uuid4() for _ in range(7))
    facts = CanonicalRecordFacts(
        orders=(
            _order(oa, file_a_o, "a-orders.csv", "SHARED-REF"),
            _order(oab, file_b_o, "b-orders.csv", "SHARED-REF"),
        ),
        payments=(
            _payment(pa, file_a_p, "a-payments.csv", "SHARED-GW", "SHARED-REF"),
            _payment(pb, file_b_p, "b-payments.csv", "SHARED-GW", "SHARED-REF"),
            _payment(
                refund_p,
                file_a_p,
                "a-payments.csv",
                "REFUND-GW",
                "SHARED-REF",
                event_type="refund",
                event_status="refunded",
            ),
        ),
        settlement_batches=(
            _batch(batch_a, file_a_l, "a-lines.csv", "BATCH-A"),
            _batch(batch_b, file_b_l, "b-lines.csv", "BATCH-B"),
            _batch(no_detail_batch, file_a_l, "a-lines.csv", "BATCH-NODETAIL", detail=False),
        ),
        settlement_lines=(
            _line(la, file_a_l, "a-lines.csv", "BATCH-A", "SHARED-GW"),
            _line(lb, file_b_l, "b-lines.csv", "BATCH-B", "SHARED-GW"),
            _line(refund_l, file_a_l, "a-lines.csv", "BATCH-A", "REFUND-GW", line_type="refund"),
        ),
    )
    result = evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id={
            file_a_o: "scope-a",
            file_a_p: "scope-a",
            file_a_l: "scope-a",
            file_b_o: "scope-b",
            file_b_p: "scope-b",
            file_b_l: "scope-b",
        },
        declared_boundaries=(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
        ),
    )
    by_members = {
        frozenset(member.canonical_record_id for member in item.unit.members): item
        for item in result.unit_results
    }
    for left, right in ((oa, pa), (oab, pb), (pa, la), (pb, lb)):
        assert by_members[frozenset({left, right})].outcome.disposition.value == "Confirmed Match"
    excluded = {item.canonical_record_id: item.reason.value for item in result.excluded_records}
    assert excluded[refund_p] == "non_capture_payment"
    assert excluded[refund_l] == "non_capture_settlement_line"
    assert excluded[no_detail_batch] == "settlement_batch_without_line_detail"


def test_engine_is_deterministic_and_rejects_deferred_boundary() -> None:
    rule_set = _rule_set()
    file_orders, file_payments = uuid.uuid4(), uuid.uuid4()
    o1, p1 = uuid.uuid4(), uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(o1, file_orders, "a-orders.csv", "REF-1"),),
        payments=(_payment(p1, file_payments, "a-payments.csv", "GW-1", "REF-1"),),
        settlement_batches=(),
        settlement_lines=(),
    )

    def run_once():
        counter = iter(range(1, 1000))

        def factory() -> uuid.UUID:
            return uuid.UUID(int=next(counter))

        return evaluate_matching_run(
            run_id=uuid.UUID(int=5000),
            rule_set=rule_set,
            facts=facts,
            scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
            declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
            id_factory=factory,
        )

    first, second = run_once(), run_once()
    assert first.unit_results == second.unit_results
    with pytest.raises(ValueError):
        evaluate_matching_run(
            run_id=uuid.uuid4(),
            rule_set=rule_set,
            facts=facts,
            scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
            declared_boundaries=(ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,),
        )


def test_duplicate_settlement_batch_id_is_not_silently_overwritten() -> None:
    rule_set = _rule_set()
    file_payments = uuid.uuid4()
    file_lines = uuid.uuid4()
    payment_id, line_id = uuid.uuid4(), uuid.uuid4()
    valid_batch, invalid_batch = uuid.uuid4(), uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(),
        payments=(
            _payment(
                payment_id,
                file_payments,
                "a-payments.csv",
                "GW-DUP",
                "REF-DUP",
            ),
        ),
        settlement_batches=(
            _batch(valid_batch, file_lines, "a-lines.csv", "BATCH-DUP", detail=True),
            _batch(invalid_batch, file_lines, "a-lines.csv", "BATCH-DUP", detail=False),
        ),
        settlement_lines=(_line(line_id, file_lines, "a-lines.csv", "BATCH-DUP", "GW-DUP"),),
    )
    result = evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id={file_payments: "scope-a", file_lines: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,),
    )
    by_members = {
        frozenset(member.canonical_record_id for member in item.unit.members): item
        for item in result.unit_results
    }
    assert frozenset({payment_id, line_id}) not in by_members
    payment_unit = by_members[frozenset({payment_id})]
    assert payment_unit.outcome is not None
    assert payment_unit.outcome.disposition.value == "Unmatched / Exception"
    excluded = {item.canonical_record_id: item.reason.value for item in result.excluded_records}
    assert excluded[line_id] == "settlement_line_for_out_of_scope_batch"
    assert excluded[invalid_batch] == "settlement_batch_without_line_detail"


def test_n_to_m_group_preserves_every_candidate_without_confirmation() -> None:
    rule_set = _rule_set()
    file_orders, file_payments = uuid.uuid4(), uuid.uuid4()
    o1, o2, p1, p2 = (uuid.uuid4() for _ in range(4))
    facts = CanonicalRecordFacts(
        orders=(
            _order(o1, file_orders, "a-orders.csv", "REF-NM"),
            _order(o2, file_orders, "a-orders.csv", "REF-NM"),
        ),
        payments=(
            _payment(p1, file_payments, "a-payments.csv", "GW-1", "REF-NM"),
            _payment(p2, file_payments, "a-payments.csv", "GW-2", "REF-NM"),
        ),
        settlement_batches=(),
        settlement_lines=(),
    )
    result = evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )
    assert len(result.unit_results) == 2
    seen_lefts: set[uuid.UUID] = set()
    seen_rights: set[uuid.UUID] = set()
    for item in result.unit_results:
        assert item.outcome is not None
        assert item.outcome.disposition.value == "Ambiguous Candidate"
        assert item.unit.composition.value == "1:N"
        left_ids = {
            member.canonical_record_id
            for member in item.unit.members
            if member.side is MemberSide.FIRST_STAGE
        }
        right_ids = {
            member.canonical_record_id
            for member in item.unit.members
            if member.side is MemberSide.SECOND_STAGE
        }
        assert len(left_ids) == 1
        assert right_ids == {p1, p2}
        assert set(item.outcome.composition_member_ids) == left_ids | right_ids
        seen_lefts.update(left_ids)
        seen_rights.update(right_ids)
    assert seen_lefts == {o1, o2}
    assert seen_rights == {p1, p2}


def test_one_sided_unit_marks_missing_counterpart_and_explicit_evidence() -> None:
    rule_set = _rule_set()
    file_orders = uuid.uuid4()
    order_id = uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, file_orders, "a-orders.csv", "REF-ONLY"),),
        payments=(),
        settlement_batches=(),
        settlement_lines=(),
    )
    result = evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id={file_orders: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )
    item = result.unit_results[0]
    assert item.unit.eligibility is UnitEligibility.ELIGIBLE
    assert item.unit.eligibility_basis == "exact_key_present_no_counterpart"
    assert item.outcome is not None
    assert item.outcome.disposition.value == "Unmatched / Exception"
    assert item.outcome.reason_code == "no_exact_key_counterpart"
    markers = item.outcome.evidence_markers
    assert any(marker.marker_kind.value == "missing" for marker in markers)
    unit_ref = next(
        ref
        for ref in item.outcome.evidence_references
        if ref.target_kind.value == "comparison_unit"
    )
    assert "one_sided=True" in (unit_ref.cited_value_context or "")
    assert "member_count=1" in (unit_ref.cited_value_context or "")


def test_exact_decimal_tolerance_is_inclusive_and_never_rounds() -> None:
    rule_set = _rule_set()
    file_orders, file_payments = uuid.uuid4(), uuid.uuid4()
    pairs = [
        ("100.00", "100.000", "Confirmed Match"),
        ("100.00", "100.01", "Unmatched / Exception"),
        ("0.00", "0.00", "Confirmed Match"),
        ("0.00", "0.001", "Unmatched / Exception"),
    ]
    orders = []
    payments = []
    for index, (left, right, _) in enumerate(pairs):
        order_id, payment_id = uuid.uuid4(), uuid.uuid4()
        orders.append(
            _order(order_id, file_orders, "a-orders.csv", f"REF-DEC-{index}", amount=left)
        )
        payments.append(
            _payment(
                payment_id,
                file_payments,
                "a-payments.csv",
                f"GW-DEC-{index}",
                f"REF-DEC-{index}",
                amount=right,
            )
        )
    facts = CanonicalRecordFacts(
        orders=tuple(orders),
        payments=tuple(payments),
        settlement_batches=(),
        settlement_lines=(),
    )
    result = evaluate_matching_run(
        run_id=uuid.uuid4(),
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id={file_orders: "scope-a", file_payments: "scope-a"},
        declared_boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )
    outcomes = {
        next(
            member.canonical_record_id
            for member in item.unit.members
            if member.side is MemberSide.FIRST_STAGE
        ): item.outcome
        for item in result.unit_results
        if any(member.side is MemberSide.FIRST_STAGE for member in item.unit.members)
    }
    for order, (_, _, expected) in zip(orders, pairs, strict=True):
        outcome = outcomes[order.canonical_record_id]
        assert outcome is not None
        assert outcome.disposition.value == expected


def test_scope_resolution_maps_present_undeclared_boundary_files() -> None:
    rule_set = _rule_set()
    order_file = uuid.uuid4()
    files = [
        SimpleNamespace(
            file_id=order_file,
            supplied_file_name="a-orders.csv",
            source_category="Orders",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="a-payments.csv",
            source_category="Payment Transactions",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="a-lines.csv",
            source_category="Gateway Settlements",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="b-orders.csv",
            source_category="Orders",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="b-payments.csv",
            source_category="Payment Transactions",
        ),
        SimpleNamespace(
            file_id=uuid.uuid4(),
            supplied_file_name="b-lines.csv",
            source_category="Gateway Settlements",
        ),
    ]
    resolved = resolve_matching_scopes(
        rule_set=rule_set,
        snapshot_files=files,
        declared_boundaries=(ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,),
    )
    assert resolved.scope_by_file_id[order_file] == "scope-a"
    assert len(resolved.scope_by_file_id) == len(files)
