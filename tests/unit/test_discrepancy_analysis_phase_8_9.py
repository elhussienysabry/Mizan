"""Unit tests for Phase 8.9 observable financial condition contracts and analysis."""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from mizan.domain.discrepancy.analyzer import analyze_financial_discrepancies
from mizan.domain.discrepancy.contracts import (
    UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
    UNRESOLVED_MISSING_COUNTERPART,
    AmountAvailability,
    DiscrepancyComparison,
    DiscrepancyContractError,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
    FinancialDiscrepancyCondition,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    ComparisonUnitMember,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    UnitEligibility,
)
from mizan.domain.matching.engine import (
    REASON_AMOUNT_OUTSIDE_TOLERANCE,
    REASON_NO_COUNTERPART,
    CanonicalRecordFacts,
    OrderFact,
    PaymentFact,
    SettlementBatchFact,
    SettlementLineFact,
)
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.models import discrepancy as discrepancy_models

NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
RUN_ID = uuid.uuid4()


def _base(record_id: uuid.UUID, file_id: uuid.UUID, name: str, category: str, row: int = 2):
    return {
        "canonical_record_id": record_id,
        "canonicalization_run_id": uuid.UUID(int=999),
        "raw_record_id": uuid.uuid4(),
        "validation_result_id": uuid.uuid4(),
        "source_file_id": file_id,
        "source_file_name": name,
        "source_category": category,
        "source_row_number": row,
    }


def _order(record_id: uuid.UUID, file_id: uuid.UUID, reference: str, amount: str) -> OrderFact:
    return OrderFact(
        **_base(record_id, file_id, "orders.csv", "Orders"),
        order_id=f"order-{record_id}",
        order_reference=reference,
        order_status="confirmed",
        order_amount=Decimal(amount),
        currency="EGP",
        order_created_at=NOW,
    )


def _payment(
    record_id: uuid.UUID,
    file_id: uuid.UUID,
    gateway_reference: str,
    merchant_reference: str | None,
    amount: str,
) -> PaymentFact:
    return PaymentFact(
        **_base(record_id, file_id, "payments.csv", "Payment Transactions"),
        payment_id=f"payment-{record_id}",
        event_type="capture",
        event_status="captured",
        event_amount=Decimal(amount),
        currency="EGP",
        gateway_reference=gateway_reference,
        event_timestamp=NOW,
        merchant_order_reference=merchant_reference,
        merchant_order_reference_available=merchant_reference is not None,
    )


def _line(record_id: uuid.UUID, file_id: uuid.UUID, gateway_reference: str, amount: str):
    return SettlementLineFact(
        **_base(record_id, file_id, "lines.csv", "Gateway Settlements"),
        settlement_line_id=f"line-{record_id}",
        settlement_batch_id="BATCH-1",
        gateway_reference=gateway_reference,
        line_type="capture",
        line_amount=Decimal(amount),
        currency="EGP",
    )


def _batch(record_id: uuid.UUID, file_id: uuid.UUID) -> SettlementBatchFact:
    return SettlementBatchFact(
        **_base(record_id, file_id, "batches.csv", "Gateway Settlements"),
        settlement_batch_id="BATCH-1",
        settlement_date=date(2026, 1, 2),
        gross_amount=Decimal("100.00"),
        documented_fee_amount=Decimal("0.00"),
        documented_adjustment_amount=Decimal("0.00"),
        unexplained_residual_amount=Decimal("0.00"),
        net_payout=Decimal("100.00"),
        currency="EGP",
        line_detail_available=True,
    )


def _members(
    boundary: ReconciliationBoundary,
    order_ids: tuple[uuid.UUID, ...] = (),
    payment_ids: tuple[uuid.UUID, ...] = (),
    line_ids: tuple[uuid.UUID, ...] = (),
) -> tuple[ComparisonUnitMember, ...]:
    return (
        tuple(
            ComparisonUnitMember(record_id, "CanonicalOrder", MemberSide.FIRST_STAGE)
            for record_id in order_ids
        )
        + tuple(
            ComparisonUnitMember(record_id, "CanonicalPaymentEvent", MemberSide.SECOND_STAGE)
            if boundary is ReconciliationBoundary.ORDERS_TO_PAYMENTS
            else ComparisonUnitMember(record_id, "CanonicalPaymentEvent", MemberSide.FIRST_STAGE)
            for record_id in payment_ids
        )
        + tuple(
            ComparisonUnitMember(record_id, "CanonicalSettlementLine", MemberSide.SECOND_STAGE)
            for record_id in line_ids
        )
    )


def _comparison(
    *,
    boundary: ReconciliationBoundary,
    disposition: BoundaryDisposition,
    reason_code: str | None,
    members: tuple[ComparisonUnitMember, ...],
    eligibility: UnitEligibility = UnitEligibility.ELIGIBLE,
    provenance: ProvenanceSource = ProvenanceSource.ENGINE_EVALUATED,
) -> DiscrepancyComparison:
    return DiscrepancyComparison(
        comparison_unit_id=uuid.uuid4(),
        boundary_outcome_id=uuid.uuid4(),
        boundary=boundary,
        eligibility=eligibility,
        disposition=disposition,
        disposition_provenance=provenance,
        reason_code=reason_code,
        unresolved_marker=None,
        members=members,
    )


def _id_factory():
    counter = iter(range(1, 1000))
    return lambda: uuid.UUID(int=next(counter))


def test_financial_condition_amount_enforces_egp_and_availability() -> None:
    condition_id = uuid.uuid4()
    valid = FinancialConditionAmount(
        amount_id=uuid.uuid4(),
        condition_id=condition_id,
        amount_role=FinancialAmountRole.AMOUNT_DIFFERENCE,
        amount_value=Decimal("50.00"),
        currency="EGP",
        availability=AmountAvailability.AVAILABLE,
    )
    assert valid.amount_value == Decimal("50.00")

    with pytest.raises(DiscrepancyContractError, match="EGP"):
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.AMOUNT_DIFFERENCE,
            amount_value=Decimal("50.00"),
            currency="USD",
        )
    with pytest.raises(DiscrepancyContractError, match="exact Decimal"):
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.AMOUNT_DIFFERENCE,
            amount_value=None,
            availability=AmountAvailability.AVAILABLE,
        )
    with pytest.raises(DiscrepancyContractError, match="fabricated"):
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.MISSING_COUNTERPART_AMOUNT,
            amount_value=Decimal("0.00"),
            availability=AmountAvailability.MISSING,
        )
    with pytest.raises(DiscrepancyContractError, match="finite"):
        FinancialConditionAmount(
            amount_id=uuid.uuid4(),
            condition_id=condition_id,
            amount_role=FinancialAmountRole.AMOUNT_DIFFERENCE,
            amount_value=Decimal("NaN"),
            availability=AmountAvailability.AVAILABLE,
        )


def test_amount_difference_condition_uses_exact_decimal_for_both_boundaries() -> None:
    orders_file, payments_file, lines_file = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    order_id, payment_id = uuid.uuid4(), uuid.uuid4()
    other_payment_id, line_id = uuid.uuid4(), uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, orders_file, "REF-1", "400.00"),),
        payments=(
            _payment(payment_id, payments_file, "GW-1", "REF-1", "350.00"),
            _payment(other_payment_id, payments_file, "GW-2", "REF-2", "100.00"),
        ),
        settlement_batches=(),
        settlement_lines=(_line(line_id, lines_file, "GW-2", "99.999"),),
    )
    op = _comparison(
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=REASON_AMOUNT_OUTSIDE_TOLERANCE,
        members=_members(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            order_ids=(order_id,),
            payment_ids=(payment_id,),
        ),
    )
    ps = _comparison(
        boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=REASON_AMOUNT_OUTSIDE_TOLERANCE,
        members=_members(
            ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
            payment_ids=(other_payment_id,),
            line_ids=(line_id,),
        ),
    )
    result = analyze_financial_discrepancies(
        run_id=RUN_ID,
        comparisons=(op, ps),
        facts=facts,
        id_factory=_id_factory(),
    )
    assert result.comparisons_analyzed == 2
    assert len(result.conditions) == 2
    op_condition, ps_condition = result.conditions
    assert op_condition.category is FinancialConditionCategory.AMOUNT_DIFFERENCE
    assert op_condition.unresolved_marker is None
    op_values = {amount.amount_role: amount.amount_value for amount in op_condition.amounts}
    assert op_values == {
        FinancialAmountRole.FIRST_STAGE_AMOUNT: Decimal("400.00"),
        FinancialAmountRole.SECOND_STAGE_AMOUNT: Decimal("350.00"),
        FinancialAmountRole.AMOUNT_DIFFERENCE: Decimal("50.00"),
    }
    assert op_condition.boundary_outcome_id == op.boundary_outcome_id
    assert ps_condition.category is FinancialConditionCategory.AMOUNT_DIFFERENCE
    ps_values = {amount.amount_role: amount.amount_value for amount in ps_condition.amounts}
    assert ps_values[FinancialAmountRole.AMOUNT_DIFFERENCE] == Decimal("0.001")
    assert all(amount.currency == "EGP" for amount in op_condition.amounts)


def test_missing_counterpart_keeps_present_amount_and_marks_absent_unavailable() -> None:
    orders_file = uuid.uuid4()
    order_id = uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, orders_file, "REF-ONLY", "200.00"),),
        payments=(),
        settlement_batches=(),
        settlement_lines=(),
    )
    comparison = _comparison(
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=REASON_NO_COUNTERPART,
        members=_members(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            order_ids=(order_id,),
        ),
    )
    result = analyze_financial_discrepancies(
        run_id=RUN_ID,
        comparisons=(comparison,),
        facts=facts,
        id_factory=_id_factory(),
    )
    condition = result.conditions[0]
    assert condition.category is FinancialConditionCategory.MISSING_COUNTERPART
    assert condition.unresolved_marker == UNRESOLVED_MISSING_COUNTERPART
    by_role = {amount.amount_role: amount for amount in condition.amounts}
    present = by_role[FinancialAmountRole.PRESENT_RECORD_AMOUNT]
    missing = by_role[FinancialAmountRole.MISSING_COUNTERPART_AMOUNT]
    assert present.amount_value == Decimal("200.00")
    assert present.availability is AmountAvailability.AVAILABLE
    assert missing.amount_value is None
    assert missing.availability is AmountAvailability.MISSING
    assert "loss" not in (condition.unresolved_marker or "")


def test_ambiguous_relationship_has_no_amount_comparison() -> None:
    orders_file, payments_file = uuid.uuid4(), uuid.uuid4()
    order_id, p1, p2 = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, orders_file, "REF-AMB", "300.00"),),
        payments=(
            _payment(p1, payments_file, "GW-A", "REF-AMB", "300.00"),
            _payment(p2, payments_file, "GW-B", "REF-AMB", "300.00"),
        ),
        settlement_batches=(),
        settlement_lines=(),
    )
    comparison = _comparison(
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
        reason_code="multiple_exact_key_candidates",
        members=_members(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            order_ids=(order_id,),
            payment_ids=(p1, p2),
        ),
    )
    result = analyze_financial_discrepancies(
        run_id=RUN_ID,
        comparisons=(comparison,),
        facts=facts,
        id_factory=_id_factory(),
    )
    condition = result.conditions[0]
    assert condition.category is FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP
    assert condition.unresolved_marker == UNRESOLVED_AMBIGUOUS_RELATIONSHIP
    assert condition.amounts == ()


def test_confirmed_and_unsupported_outcomes_do_not_create_conditions() -> None:
    orders_file, payments_file, lines_file = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    order_id, payment_id = uuid.uuid4(), uuid.uuid4()
    other_order_id, other_payment_id = uuid.uuid4(), uuid.uuid4()
    line_id = uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(
            _order(order_id, orders_file, "REF-OK", "100.00"),
            _order(other_order_id, orders_file, "REF-EQ", "100.00"),
        ),
        payments=(
            _payment(payment_id, payments_file, "GW-OK", "REF-OK", "100.00"),
            _payment(other_payment_id, payments_file, "GW-EQ", "REF-EQ", "100.00"),
        ),
        settlement_batches=(_batch(uuid.uuid4(), lines_file),),
        settlement_lines=(_line(line_id, lines_file, "GW-EQ", "100.00"),),
    )
    comparisons = (
        _comparison(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            disposition=BoundaryDisposition.CONFIRMED_MATCH,
            reason_code="exact_key_and_amount_confirmed",
            members=_members(
                ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                order_ids=(order_id,),
                payment_ids=(payment_id,),
            ),
        ),
        # Inconsistent outcome/amount pair: analysis must not recompute a decision.
        _comparison(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
            reason_code=REASON_AMOUNT_OUTSIDE_TOLERANCE,
            members=_members(
                ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                order_ids=(other_order_id,),
                payment_ids=(other_payment_id,),
            ),
        ),
        _comparison(
            boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
            disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
            reason_code="currency_mismatch",
            members=_members(
                ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
                payment_ids=(other_payment_id,),
                line_ids=(line_id,),
            ),
        ),
    )
    result = analyze_financial_discrepancies(
        run_id=RUN_ID,
        comparisons=comparisons,
        facts=facts,
        id_factory=_id_factory(),
    )
    assert result.conditions == ()
    assert result.comparisons_analyzed == 3


def test_non_eligible_units_do_not_create_conditions_even_with_an_outcome() -> None:
    orders_file = uuid.uuid4()
    order_id = uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, orders_file, "REF-UNDETERMINED", "100.00"),),
        payments=(),
        settlement_batches=(),
        settlement_lines=(),
    )
    comparison = _comparison(
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=REASON_NO_COUNTERPART,
        members=_members(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            order_ids=(order_id,),
        ),
        eligibility=UnitEligibility.UNDETERMINED,
    )
    result = analyze_financial_discrepancies(
        run_id=RUN_ID,
        comparisons=(comparison,),
        facts=facts,
        id_factory=_id_factory(),
    )
    assert result.conditions == ()
    assert result.comparisons_analyzed == 1


def test_declared_provenance_and_deferred_boundary_are_rejected() -> None:
    orders_file = uuid.uuid4()
    order_id = uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, orders_file, "REF-1", "100.00"),),
        payments=(),
        settlement_batches=(),
        settlement_lines=(),
    )
    declared = _comparison(
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=REASON_NO_COUNTERPART,
        members=_members(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            order_ids=(order_id,),
        ),
        provenance=ProvenanceSource.CALLER_DECLARED,
    )
    with pytest.raises(DiscrepancyContractError, match="engine_evaluated"):
        analyze_financial_discrepancies(
            run_id=RUN_ID,
            comparisons=(declared,),
            facts=facts,
        )
    deferred = _comparison(
        boundary=ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=REASON_NO_COUNTERPART,
        members=(
            ComparisonUnitMember(
                uuid.uuid4(),
                "CanonicalSettlementBatch",
                MemberSide.FIRST_STAGE,
            ),
        ),
    )
    with pytest.raises(DiscrepancyContractError, match="deferred"):
        analyze_financial_discrepancies(
            run_id=RUN_ID,
            comparisons=(deferred,),
            facts=facts,
        )


def test_comparison_contract_rejects_member_on_wrong_boundary_side() -> None:
    order_id = uuid.uuid4()
    payment_id = uuid.uuid4()
    with pytest.raises(DiscrepancyContractError, match="does not belong"):
        _comparison(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            disposition=BoundaryDisposition.CONFIRMED_MATCH,
            reason_code=None,
            members=(
                ComparisonUnitMember(order_id, "CanonicalOrder", MemberSide.SECOND_STAGE),
                ComparisonUnitMember(
                    payment_id,
                    "CanonicalPaymentEvent",
                    MemberSide.FIRST_STAGE,
                ),
            ),
        )


def test_amount_difference_sign_is_first_stage_minus_second_stage() -> None:
    orders_file = uuid.uuid4()
    payments_file = uuid.uuid4()
    order_id = uuid.uuid4()
    payment_id = uuid.uuid4()
    facts = CanonicalRecordFacts(
        orders=(_order(order_id, orders_file, "REF-NEGATIVE", "100.00"),),
        payments=(_payment(payment_id, payments_file, "GW-NEGATIVE", "REF-NEGATIVE", "125.50"),),
        settlement_batches=(),
        settlement_lines=(),
    )
    result = analyze_financial_discrepancies(
        run_id=RUN_ID,
        comparisons=(
            _comparison(
                boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                reason_code=REASON_AMOUNT_OUTSIDE_TOLERANCE,
                members=_members(
                    ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                    order_ids=(order_id,),
                    payment_ids=(payment_id,),
                ),
            ),
        ),
        facts=facts,
        id_factory=_id_factory(),
    )
    assert len(result.conditions) == 1
    amounts = {amount.amount_role: amount.amount_value for amount in result.conditions[0].amounts}
    assert amounts == {
        FinancialAmountRole.FIRST_STAGE_AMOUNT: Decimal("100.00"),
        FinancialAmountRole.SECOND_STAGE_AMOUNT: Decimal("125.50"),
        FinancialAmountRole.AMOUNT_DIFFERENCE: Decimal("-25.50"),
    }


def test_contract_rejects_inconsistent_condition_amounts() -> None:
    condition_id = uuid.uuid4()
    first = FinancialConditionAmount(
        amount_id=uuid.uuid4(),
        condition_id=condition_id,
        amount_role=FinancialAmountRole.FIRST_STAGE_AMOUNT,
        amount_value=Decimal("100.00"),
    )
    second = FinancialConditionAmount(
        amount_id=uuid.uuid4(),
        condition_id=condition_id,
        amount_role=FinancialAmountRole.SECOND_STAGE_AMOUNT,
        amount_value=Decimal("90.00"),
    )
    bad_difference = FinancialConditionAmount(
        amount_id=uuid.uuid4(),
        condition_id=condition_id,
        amount_role=FinancialAmountRole.AMOUNT_DIFFERENCE,
        amount_value=Decimal("9.00"),
    )
    with pytest.raises(DiscrepancyContractError, match="difference"):
        FinancialDiscrepancyCondition(
            condition_id=condition_id,
            run_id=RUN_ID,
            boundary_outcome_id=uuid.uuid4(),
            category=FinancialConditionCategory.AMOUNT_DIFFERENCE,
            amounts=(first, second, bad_difference),
        )
    with pytest.raises(DiscrepancyContractError, match="ambiguous"):
        FinancialDiscrepancyCondition(
            condition_id=condition_id,
            run_id=RUN_ID,
            boundary_outcome_id=uuid.uuid4(),
            category=FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
            unresolved_marker=UNRESOLVED_AMBIGUOUS_RELATIONSHIP,
            amounts=(first,),
        )
    missing_present = FinancialConditionAmount(
        amount_id=uuid.uuid4(),
        condition_id=condition_id,
        amount_role=FinancialAmountRole.PRESENT_RECORD_AMOUNT,
        amount_value=Decimal("100.00"),
    )
    missing_absent = FinancialConditionAmount(
        amount_id=uuid.uuid4(),
        condition_id=condition_id,
        amount_role=FinancialAmountRole.MISSING_COUNTERPART_AMOUNT,
        availability=AmountAvailability.MISSING,
    )
    with pytest.raises(DiscrepancyContractError, match="approved unresolved marker"):
        FinancialDiscrepancyCondition(
            condition_id=condition_id,
            run_id=RUN_ID,
            boundary_outcome_id=uuid.uuid4(),
            category=FinancialConditionCategory.MISSING_COUNTERPART,
            unresolved_marker="arbitrary_marker",
            amounts=(missing_present, missing_absent),
        )


def test_persistence_model_vocabularies_match_domain_contracts() -> None:
    assert discrepancy_models.CONDITION_CATEGORIES == tuple(
        category.value for category in FinancialConditionCategory
    )
    assert discrepancy_models.AMOUNT_ROLES == tuple(role.value for role in FinancialAmountRole)
    assert discrepancy_models.AMOUNT_AVAILABILITIES == tuple(
        state.value for state in AmountAvailability
    )
    assert set(Base.metadata.tables["financial_discrepancy_condition"].columns.keys()) == {
        "condition_id",
        "matching_run_id",
        "boundary_outcome_id",
        "category_code",
        "unresolved_marker",
        "recorded_at",
    }
    assert set(Base.metadata.tables["financial_condition_amount"].columns.keys()) == {
        "amount_id",
        "matching_run_id",
        "condition_id",
        "amount_role",
        "component_kind",
        "amount_value",
        "currency",
        "availability",
    }
    for table_name in ("financial_discrepancy_condition", "financial_condition_amount"):
        columns = set(Base.metadata.tables[table_name].columns.keys())
        for forbidden in (
            "rank",
            "score",
            "confidence",
            "priority",
            "weight",
            "selected",
            "tolerance",
        ):
            assert not any(forbidden in column for column in columns)
