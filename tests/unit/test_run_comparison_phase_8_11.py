"""Unit tests for Phase 8.11 pure run-comparison contracts and comparator."""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime
from decimal import Decimal

import pytest

from mizan.domain.comparison import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    ComparabilityState,
    ComparableOutcome,
    ComparisonContractError,
    ComparisonInput,
    ComparisonItem,
    ComparisonMember,
    ComparisonRunSnapshot,
    CompletionState,
    ConditionComparisonStatus,
    ConditionSnapshot,
    EvidenceAvailability,
    IdentityDefinition,
    IdentityState,
    InconsistencyStatus,
    LimitationCode,
    OutcomeClassification,
    PairingResult,
    PeriodContextState,
    RefusalCondition,
    UncomparedGroupKind,
    boundary_sort_key,
    build_failed_result,
    compare_runs,
    compute_input_identity,
    compute_run_content_fingerprint,
    encode_identity_key,
)
from mizan.domain.discrepancy.contracts import (
    AmountAvailability,
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)

ORDERS = ReconciliationBoundary.ORDERS_TO_PAYMENTS
PAYMENTS = ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
SHARED_PERIOD = {"from": "2026-01-01", "to": "2026-01-31"}
_DEFAULT_PERIOD = object()
ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"


def _declaration(
    boundary: ReconciliationBoundary = ORDERS,
    *,
    side: MemberSide = MemberSide.FIRST_STAGE,
    role: str = ORDER_TYPE,
    reference_field: str | None = "order_reference",
    category: AnchorReferenceCategory = AnchorReferenceCategory.SUPPLIED_REFERENCE,
) -> BoundaryIdentityDeclaration:
    return BoundaryIdentityDeclaration(
        boundary=boundary,
        anchor_side=side,
        anchor_member_role=role,
        anchor_reference_category=category,
        anchor_reference_field=reference_field,
    )


def _definition(
    ref: str = "identity-v1",
    *,
    declarations: tuple[BoundaryIdentityDeclaration, ...] | None = None,
) -> IdentityDefinition:
    if declarations is None:
        declarations = (
            _declaration(ORDERS),
            _declaration(
                PAYMENTS,
                side=MemberSide.SECOND_STAGE,
                role="CanonicalSettlementLine",
                reference_field="gateway_reference",
            ),
        )
    return IdentityDefinition(identity_definition_ref=ref, boundaries=declarations)


def _order_member(
    record_id: uuid.UUID | None = None,
    *,
    order_reference: str | None = "REF-1",
    order_id: str = "ORDER-1",
    positional_reference: str | None = "file:1:record:1",
) -> ComparisonMember:
    references: list[tuple[str, str | None]] = [("order_id", order_id)]
    if order_reference is not None:
        references.append(("order_reference", order_reference))
    return ComparisonMember(
        canonical_record_id=record_id
        or uuid.uuid5(uuid.NAMESPACE_URL, f"mizan:order:{order_id}:{order_reference}"),
        canonical_record_type=ORDER_TYPE,
        side=MemberSide.FIRST_STAGE,
        references=tuple(references),
        positional_reference=positional_reference,
    )


def _payment_member(
    record_id: uuid.UUID | None = None,
    *,
    gateway_reference: str | None = "GW-1",
    payment_id: str = "PAY-1",
) -> ComparisonMember:
    references: list[tuple[str, str | None]] = [("payment_id", payment_id)]
    if gateway_reference is not None:
        references.append(("gateway_reference", gateway_reference))
    return ComparisonMember(
        canonical_record_id=record_id
        or uuid.uuid5(uuid.NAMESPACE_URL, f"mizan:payment:{payment_id}:{gateway_reference}"),
        canonical_record_type=PAYMENT_TYPE,
        side=MemberSide.SECOND_STAGE,
        references=tuple(references),
        positional_reference="file:1:record:2",
    )


def _amount(
    condition_id: uuid.UUID,
    role: FinancialAmountRole,
    value: str | None,
    *,
    availability: AmountAvailability = AmountAvailability.AVAILABLE,
    amount_id: uuid.UUID | None = None,
) -> FinancialConditionAmount:
    return FinancialConditionAmount(
        amount_id=amount_id or uuid.uuid4(),
        condition_id=condition_id,
        amount_role=role,
        component_kind=None,
        amount_value=Decimal(value) if value is not None else None,
        currency="EGP",
        availability=availability,
    )


def _condition(
    category: FinancialConditionCategory = FinancialConditionCategory.AMOUNT_DIFFERENCE,
    *,
    condition_id: uuid.UUID | None = None,
    first: str = "100.00",
    second: str = "90.00",
    difference: str = "10.00",
    marker: str | None = None,
) -> ConditionSnapshot:
    condition_id = condition_id or uuid.uuid4()
    if category is FinancialConditionCategory.AMOUNT_DIFFERENCE:
        amounts = (
            _amount(condition_id, FinancialAmountRole.FIRST_STAGE_AMOUNT, first),
            _amount(condition_id, FinancialAmountRole.SECOND_STAGE_AMOUNT, second),
            _amount(condition_id, FinancialAmountRole.AMOUNT_DIFFERENCE, difference),
        )
    elif category is FinancialConditionCategory.MISSING_COUNTERPART:
        amounts = (
            _amount(condition_id, FinancialAmountRole.PRESENT_RECORD_AMOUNT, first),
            _amount(
                condition_id,
                FinancialAmountRole.MISSING_COUNTERPART_AMOUNT,
                None,
                availability=AmountAvailability.MISSING,
            ),
        )
        marker = marker or "missing_counterpart_financial_conclusion_unresolved"
    else:
        amounts = ()
        marker = marker or "ambiguous_candidates_prevent_financial_comparison"
    return ConditionSnapshot(
        condition_id=condition_id,
        category=category,
        unresolved_marker=marker,
        amounts=amounts,
    )


def _outcome(
    *,
    order_reference: str | None = "REF-1",
    order_id: str = "ORDER-1",
    order_record_id: uuid.UUID | None = None,
    payment_record_id: uuid.UUID | None = None,
    order_members: tuple[ComparisonMember, ...] | None = None,
    payment_members: tuple[ComparisonMember, ...] | None = None,
    disposition: BoundaryDisposition = BoundaryDisposition.CONFIRMED_MATCH,
    provenance: ProvenanceSource = ProvenanceSource.ENGINE_EVALUATED,
    reason_code: str | None = "exact_key_and_amount_confirmed",
    unresolved_marker: str | None = None,
    composition: RelationshipComposition = RelationshipComposition.ONE_TO_ONE,
    members: tuple[ComparisonMember, ...] | None = None,
    evidence_available: bool = True,
    conditions: tuple[ConditionSnapshot, ...] = (),
    recorded_anchor_side: MemberSide | None = None,
    recorded_anchor_reference: str | None = None,
    outcome_id: uuid.UUID | None = None,
    unit_id: uuid.UUID | None = None,
) -> ComparableOutcome:
    if members is None:
        orders = order_members or (
            _order_member(
                order_record_id,
                order_reference=order_reference,
                order_id=order_id,
            ),
        )
        payments = payment_members or (_payment_member(payment_record_id),)
        members = orders + payments
    if reason_code is None and unresolved_marker is None:
        unresolved_marker = "provisional_reason_absent"
    packet_id = uuid.uuid4() if evidence_available else None
    return ComparableOutcome(
        boundary_outcome_id=outcome_id or uuid.uuid4(),
        comparison_unit_id=unit_id or uuid.uuid4(),
        boundary=ORDERS,
        composition=composition,
        eligibility=UnitEligibility.ELIGIBLE,
        disposition=disposition,
        disposition_provenance=provenance,
        reason_code=reason_code,
        unresolved_marker=unresolved_marker,
        members=members,
        evidence_packet_id=packet_id,
        evidence_available=evidence_available,
        conditions=conditions,
        recorded_anchor_side=recorded_anchor_side,
        recorded_anchor_reference=recorded_anchor_reference,
    )


def _snapshot(
    *,
    run_id: uuid.UUID | None = None,
    snapshot_id: uuid.UUID | None = None,
    rule_version_id: uuid.UUID | None = None,
    outcomes: tuple[ComparableOutcome, ...] = (),
    definition: IdentityDefinition | None | object = "default",
    declared_boundaries: tuple[ReconciliationBoundary, ...] = (ORDERS,),
    boundary_evaluations: tuple[BoundaryEvaluationStatus, ...] | None = None,
    period_context: object = _DEFAULT_PERIOD,
    run_status: str = "COMPLETED",
    finalized_at: datetime | None = NOW,
) -> ComparisonRunSnapshot:
    if definition == "default":
        resolved_definition = _definition()
    else:
        resolved_definition = definition  # type: ignore[assignment]
    if boundary_evaluations is None:
        boundary_evaluations = tuple(
            BoundaryEvaluationStatus(boundary=boundary, complete=True)
            for boundary in declared_boundaries
        )
    if period_context is _DEFAULT_PERIOD:
        period_context = dict(SHARED_PERIOD)
    return ComparisonRunSnapshot(
        run_id=run_id or uuid.uuid4(),
        snapshot_id=snapshot_id or uuid.uuid4(),
        rule_version_id=rule_version_id or uuid.uuid4(),
        run_status=run_status,
        finalized_at=finalized_at,
        declared_boundaries=declared_boundaries,
        period_context=period_context,
        identity_definition=resolved_definition,  # type: ignore[arg-type]
        boundary_evaluations=boundary_evaluations,
        outcomes=outcomes,
    )


def _run_pair(
    baseline_outcomes: tuple[ComparableOutcome, ...] = (),
    target_outcomes: tuple[ComparableOutcome, ...] = (),
    *,
    same_snapshot: bool = True,
    same_rule: bool = True,
    baseline_definition: IdentityDefinition | None | object = "default",
    target_definition: IdentityDefinition | None | object = "default",
    baseline_period: object = _DEFAULT_PERIOD,
    target_period: object = _DEFAULT_PERIOD,
    baseline_evaluations: tuple[BoundaryEvaluationStatus, ...] | None = None,
    target_evaluations: tuple[BoundaryEvaluationStatus, ...] | None = None,
    requested: tuple[ReconciliationBoundary, ...] = (ORDERS,),
    declared_boundaries: tuple[ReconciliationBoundary, ...] = (ORDERS,),
):
    snapshot_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    baseline = _snapshot(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        outcomes=baseline_outcomes,
        definition=baseline_definition,
        period_context=baseline_period,
        boundary_evaluations=baseline_evaluations,
        declared_boundaries=declared_boundaries,
    )
    target = _snapshot(
        snapshot_id=snapshot_id if same_snapshot else uuid.uuid4(),
        rule_version_id=rule_version_id if same_rule else uuid.uuid4(),
        outcomes=target_outcomes,
        definition=target_definition,
        period_context=target_period,
        boundary_evaluations=target_evaluations,
        declared_boundaries=declared_boundaries,
    )
    return ComparisonInput(
        baseline_run_id=baseline.run_id,
        target_run_id=target.run_id,
        requested_boundaries=requested,
        baseline_run=baseline,
        target_run=target,
    )


def _comparison_item_for(result, identity_reference: str = "REF-1") -> ComparisonItem:
    key = encode_identity_key(ORDERS, MemberSide.FIRST_STAGE, identity_reference)
    return next(item for item in result.items if item.identity_key == key)


def test_identical_runs_are_completed_with_no_inconsistency() -> None:
    baseline_outcome = _outcome()
    target_outcome = _outcome()
    comparison = _run_pair((baseline_outcome,), (target_outcome,))

    result = compare_runs(comparison)

    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.completion_state is CompletionState.COMPLETED
    assert result.inconsistency_status is InconsistencyStatus.ABSENT
    assert result.is_refused is False and result.is_failed is False
    assert result.has_differences is False
    assert result.outcome_coverage_complete is True
    assert result.outcome_coverage["complete"] is True
    assert result.evidence_coverage == {
        "complete": True,
        "referenced_packets": 2,
        "available_packets": 2,
        "unavailable_packets": 0,
        "absent_sides": 0,
    }
    assert len(result.items) == 1
    item = result.items[0]
    assert item.identity_key == encode_identity_key(ORDERS, MemberSide.FIRST_STAGE, "REF-1")
    assert item.identity_state is IdentityState.RESOLVED
    assert item.pairing_result is PairingResult.PAIRED
    assert item.classification is OutcomeClassification.UNCHANGED
    assert item.anchor_side is MemberSide.FIRST_STAGE
    assert item.anchor_reference == "REF-1"
    assert item.baseline_outcome_id == baseline_outcome.boundary_outcome_id
    assert item.target_outcome_id == target_outcome.boundary_outcome_id
    assert item.baseline_provenance is ProvenanceSource.ENGINE_EVALUATED
    assert item.target_provenance is ProvenanceSource.ENGINE_EVALUATED
    assert item.baseline_evidence_availability is EvidenceAvailability.AVAILABLE
    assert item.target_evidence_availability is EvidenceAvailability.AVAILABLE
    assert result.uncompared_groups == ()
    assert result.condition_comparisons == ()
    assert result.limitations == ()
    assert result.technical_conditions == ()
    summary = result.boundary_summaries[0]
    assert summary.boundary is ORDERS
    assert summary.evaluated is True
    assert summary.classification_counts[OutcomeClassification.UNCHANGED.value] == 1
    assert summary.classification_counts[OutcomeClassification.CHANGED.value] == 0


def test_added_and_dropped_are_reported_without_fabricated_absent_side() -> None:
    shared_baseline = _outcome(order_reference="REF-1")
    dropped_baseline = _outcome(
        order_reference="REF-DROP",
        order_id="ORDER-DROP",
        conditions=(_condition(),),
    )
    shared_target = _outcome(order_reference="REF-1")
    added_target = _outcome(
        order_reference="REF-ADD",
        order_id="ORDER-ADD",
        conditions=(_condition(FinancialConditionCategory.MISSING_COUNTERPART),),
    )

    result = compare_runs(
        _run_pair(
            (shared_baseline, dropped_baseline),
            (shared_target, added_target),
        )
    )

    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.inconsistency_status is InconsistencyStatus.PRESENT
    assert result.completion_state is CompletionState.COMPLETED
    assert [technical.code for technical in result.technical_conditions] == [
        "Reprocessing Inconsistency"
    ]
    added = _comparison_item_for(result, "REF-ADD")
    assert added.classification is OutcomeClassification.ADDED
    assert added.pairing_result is PairingResult.TARGET_ONLY
    assert added.baseline_outcome_id is None
    assert added.baseline_disposition is None
    assert added.baseline_composition is None
    assert added.baseline_evidence_packet_id is None
    assert added.baseline_evidence_availability is EvidenceAvailability.ABSENT
    assert added.difference_detail[0]["baseline"] == "Absent"
    dropped = _comparison_item_for(result, "REF-DROP")
    assert dropped.classification is OutcomeClassification.DROPPED
    assert dropped.pairing_result is PairingResult.BASELINE_ONLY
    assert dropped.target_outcome_id is None
    assert dropped.target_evidence_availability is EvidenceAvailability.ABSENT
    assert dropped.difference_detail[0]["target"] == "Absent"
    # Both added and dropped can indicate a moved anchor; the limitation is explicit.
    assert LimitationCode.REGROUPING_DETECTION_LIMITED in {
        limitation.code for limitation in result.limitations
    }
    condition_rows = {(row.identity_key, row.category): row for row in result.condition_comparisons}
    dropped_condition = condition_rows[
        (
            encode_identity_key(ORDERS, MemberSide.FIRST_STAGE, "REF-DROP"),
            FinancialConditionCategory.AMOUNT_DIFFERENCE,
        )
    ]
    assert dropped_condition.status is ConditionComparisonStatus.NO_LONGER_OBSERVED
    added_condition = condition_rows[
        (
            encode_identity_key(ORDERS, MemberSide.FIRST_STAGE, "REF-ADD"),
            FinancialConditionCategory.MISSING_COUNTERPART,
        )
    ]
    assert added_condition.status is ConditionComparisonStatus.NEWLY_OBSERVED
    assert added_condition.baseline_conditions == ()
    assert len(added_condition.target_conditions) == 1


@pytest.mark.parametrize(
    ("baseline_disposition", "target_disposition"),
    [
        (BoundaryDisposition.CONFIRMED_MATCH, BoundaryDisposition.AMBIGUOUS_CANDIDATE),
        (BoundaryDisposition.AMBIGUOUS_CANDIDATE, BoundaryDisposition.CONFIRMED_MATCH),
        (BoundaryDisposition.CONFIRMED_MATCH, BoundaryDisposition.UNMATCHED_EXCEPTION),
        (BoundaryDisposition.UNMATCHED_EXCEPTION, BoundaryDisposition.CONFIRMED_MATCH),
        (BoundaryDisposition.AMBIGUOUS_CANDIDATE, BoundaryDisposition.UNMATCHED_EXCEPTION),
    ],
)
def test_disposition_changes_are_changed_both_directions(
    baseline_disposition: BoundaryDisposition,
    target_disposition: BoundaryDisposition,
) -> None:
    result = compare_runs(
        _run_pair(
            (
                _outcome(
                    disposition=baseline_disposition,
                    reason_code=None,
                    unresolved_marker="baseline_marker",
                ),
            ),
            (
                _outcome(
                    disposition=target_disposition,
                    reason_code=None,
                    unresolved_marker="target_marker",
                ),
            ),
        )
    )
    item = _comparison_item_for(result)
    assert item.classification is OutcomeClassification.CHANGED
    assert item.baseline_disposition is baseline_disposition
    assert item.target_disposition is target_disposition
    details = {detail["attribute"]: detail for detail in item.difference_detail}
    assert details["disposition"] == {
        "attribute": "disposition",
        "baseline": baseline_disposition.value,
        "target": target_disposition.value,
    }
    assert "unresolved_marker" in details
    assert result.inconsistency_status is InconsistencyStatus.PRESENT


def test_changed_reason_attributes_are_changed_without_correctness_judgement() -> None:
    result = compare_runs(
        _run_pair(
            (_outcome(reason_code="reason_a"),),
            (_outcome(reason_code="reason_b"),),
        )
    )
    item = _comparison_item_for(result)
    assert item.classification is OutcomeClassification.CHANGED
    assert item.difference_detail == (
        {"attribute": "reason_code", "baseline": "reason_a", "target": "reason_b"},
    )
    assert item.baseline_disposition is BoundaryDisposition.CONFIRMED_MATCH
    assert item.target_disposition is BoundaryDisposition.CONFIRMED_MATCH


def test_split_and_grouped_compositions_are_regrouped_not_add_and_drop() -> None:
    order_id = uuid.uuid4()
    payment_a = uuid.uuid4()
    payment_b = uuid.uuid4()
    payment_c = uuid.uuid4()
    baseline = _outcome(
        order_record_id=order_id,
        payment_record_id=payment_a,
        composition=RelationshipComposition.ONE_TO_ONE,
    )
    target_split = _outcome(
        order_record_id=order_id,
        composition=RelationshipComposition.ONE_TO_MANY,
        members=(
            _order_member(order_id),
            _payment_member(payment_a),
            _payment_member(payment_b, gateway_reference="GW-2", payment_id="PAY-2"),
        ),
    )
    result = compare_runs(_run_pair((baseline,), (target_split,)))
    assert len(result.items) == 1
    item = result.items[0]
    assert item.classification is OutcomeClassification.REGROUPED
    assert item.pairing_result is PairingResult.PAIRED
    assert [detail["attribute"] for detail in item.difference_detail] == [
        "composition_arity",
        "composition_members",
    ]
    assert item.baseline_composition["arity"] == "1:1"
    assert item.target_composition["arity"] == "1:N"
    assert item.baseline_composition["members"] != item.target_composition["members"]

    # N:1 back to 1:1 keeps the same anchor and is Regrouped as well.
    grouped = _outcome(
        order_record_id=order_id,
        composition=RelationshipComposition.MANY_TO_ONE,
        members=(
            _order_member(order_id, order_id="ORDER-1"),
            _order_member(uuid.uuid4(), order_reference="REF-2", order_id="ORDER-2"),
            _payment_member(payment_a),
        ),
        recorded_anchor_side=MemberSide.FIRST_STAGE,
        recorded_anchor_reference="REF-1",
    )
    result_back = compare_runs(_run_pair((grouped,), (baseline,)))
    assert result_back.items[0].classification is OutcomeClassification.REGROUPED
    assert result_back.items[0].baseline_composition["arity"] == "N:1"

    # Same arity, gained member: Regrouped by member set only.
    gained = _outcome(
        order_record_id=order_id,
        composition=RelationshipComposition.ONE_TO_MANY,
        members=(
            _order_member(order_id),
            _payment_member(payment_a),
            _payment_member(payment_b, gateway_reference="GW-2", payment_id="PAY-2"),
            _payment_member(payment_c, gateway_reference="GW-3", payment_id="PAY-3"),
        ),
    )
    result_gained = compare_runs(_run_pair((target_split,), (gained,)))
    assert result_gained.items[0].classification is OutcomeClassification.REGROUPED
    assert [detail["attribute"] for detail in result_gained.items[0].difference_detail] == [
        "composition_members"
    ]


def test_changed_precedes_regrouped_and_records_both_differences() -> None:
    order_id = uuid.uuid4()
    baseline = _outcome(
        order_record_id=order_id,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        composition=RelationshipComposition.ONE_TO_ONE,
    )
    target = _outcome(
        order_record_id=order_id,
        disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
        reason_code="multiple_exact_key_candidates",
        composition=RelationshipComposition.ONE_TO_MANY,
        members=(
            _order_member(order_id),
            _payment_member(uuid.uuid4()),
            _payment_member(uuid.uuid4(), gateway_reference="GW-2", payment_id="PAY-2"),
        ),
    )
    result = compare_runs(_run_pair((baseline,), (target,)))
    item = result.items[0]
    assert item.classification is OutcomeClassification.CHANGED
    attributes = {detail["attribute"] for detail in item.difference_detail}
    assert {"disposition", "reason_code", "composition_arity", "composition_members"} <= attributes


def test_anchor_reference_unavailable_excludes_boundary_pending_q2() -> None:
    baseline_outcome = _outcome(
        conditions=(_condition(),),
    )
    target_outcome = _outcome(
        order_members=(_order_member(order_reference=None),),
    )
    result = compare_runs(_run_pair((baseline_outcome,), (target_outcome,)))

    assert result.comparability_state is ComparabilityState.IDENTICAL_CONDITION
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items == ()
    assert result.evaluated_boundary_scope == ()
    assert len(result.excluded_boundaries) == 1
    excluded = result.excluded_boundaries[0]
    assert excluded.reason == "q2_unidentifiable_outcome_policy_pending"
    assert excluded.detail["q2_pending"] is True
    assert len(result.uncompared_groups) == 1
    group = result.uncompared_groups[0]
    assert group.group_kind is UncomparedGroupKind.UNIDENTIFIABLE_TARGET
    assert group.identity_state is IdentityState.UNIDENTIFIABLE
    assert group.reason_code == "anchor_reference_unavailable"
    assert group.target_outcome_id == target_outcome.boundary_outcome_id
    assert group.baseline_outcome_id is None
    assert group.detail["reason"] == "Anchor Reference Unavailable"
    limitation_codes = {limitation.code for limitation in result.limitations}
    assert LimitationCode.UNIDENTIFIABLE_OUTCOMES_PENDING_Q2 in limitation_codes
    assert LimitationCode.REGROUPING_DETECTION_LIMITED in limitation_codes
    q2 = next(
        limitation
        for limitation in result.limitations
        if limitation.code is LimitationCode.UNIDENTIFIABLE_OUTCOMES_PENDING_Q2
    )
    assert q2.details["q2_pending"] is True
    assert q2.details["unidentifiable_target"] == 1
    # Financial conditions of resolved identities in a Q-2 boundary stay visible but unreliable.
    assert len(result.condition_comparisons) == 1
    condition_row = result.condition_comparisons[0]
    assert condition_row.status is ConditionComparisonStatus.UNRELIABLE
    assert condition_row.reason_code == "q2_unidentifiable_policy_pending"
    summary = result.boundary_summaries[0]
    assert summary.evaluated is False
    assert summary.exclusion_reason == "q2_unidentifiable_outcome_policy_pending"
    assert summary.unidentifiable_target == 1
    assert summary.condition_counts[ConditionComparisonStatus.UNRELIABLE.value] == 1


def test_anchor_role_selecting_two_members_is_unidentifiable_anchor_not_selectable() -> None:
    outcome = _outcome(
        order_members=(
            _order_member(order_id="ORDER-1"),
            _order_member(uuid.uuid4(), order_id="ORDER-2"),
        )
    )
    result = compare_runs(_run_pair((), (outcome,)))
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.items == ()
    group = result.uncompared_groups[0]
    assert group.group_kind is UncomparedGroupKind.UNIDENTIFIABLE_TARGET
    assert group.reason_code == "anchor_not_selectable"
    assert group.detail["reason"] == "Anchor Not Selectable"


def test_collision_is_reported_as_technical_condition_and_never_picks_one_unit() -> None:
    first = _outcome(order_reference="REF-COLLIDE", order_id="ORDER-1")
    second = _outcome(order_reference="REF-COLLIDE", order_id="ORDER-2")
    result = compare_runs(_run_pair((first, second), (first, second)))

    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items == ()
    assert len(result.uncompared_groups) == 4
    assert {group.group_kind for group in result.uncompared_groups} == {
        UncomparedGroupKind.COLLISION_BASELINE,
        UncomparedGroupKind.COLLISION_TARGET,
    }
    assert all(
        group.identity_state is IdentityState.COLLISION for group in result.uncompared_groups
    )
    collision_limitations = [
        limitation
        for limitation in result.limitations
        if limitation.code is LimitationCode.IDENTITY_DEFINITION_COLLISION
    ]
    assert len(collision_limitations) == 1
    technical = [
        condition
        for condition in result.technical_conditions
        if condition.code == "Identity Definition Collision"
    ]
    assert len(technical) == 1
    assert technical[0].condition_key == f"boundary:{ORDERS.value}"
    summary = result.boundary_summaries[0]
    assert summary.collision_baseline == 2
    assert summary.collision_target == 2
    assert summary.unidentifiable_baseline == 0


def test_anchor_side_mismatch_is_unpaired_and_never_classified() -> None:
    baseline = _outcome()
    target = _outcome(
        recorded_anchor_side=MemberSide.SECOND_STAGE,
        recorded_anchor_reference="REF-1",
    )
    result = compare_runs(_run_pair((baseline,), (target,)))

    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items == ()
    assert result.boundary_summaries[0].evaluated is True
    assert result.boundary_summaries[0].anchor_side_mismatch == 1
    assert len(result.uncompared_groups) == 1
    group = result.uncompared_groups[0]
    assert group.group_kind is UncomparedGroupKind.ANCHOR_SIDE_MISMATCH
    assert group.anchor_reference == "REF-1"
    assert group.baseline_outcome_id == baseline.boundary_outcome_id
    assert group.target_outcome_id == target.boundary_outcome_id
    assert group.detail["baseline_anchor_side"] == "first_stage"
    assert group.detail["target_anchor_side"] == "second_stage"
    assert LimitationCode.ANCHOR_SIDE_MISMATCH in {
        limitation.code for limitation in result.limitations
    }
    assert result.outcome_coverage["anchor_side_mismatch_pairs"] == 1
    assert result.outcome_coverage["complete"] is False


def test_provenance_mismatch_is_reported_with_both_values_and_not_classified() -> None:
    baseline = _outcome(conditions=(_condition(),))
    target = _outcome(
        provenance=ProvenanceSource.CALLER_DECLARED,
        conditions=(_condition(),),
    )
    result = compare_runs(_run_pair((baseline,), (target,)))

    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert result.items == ()
    assert result.uncompared_groups[0].group_kind is UncomparedGroupKind.PROVENANCE_MISMATCH
    group = result.uncompared_groups[0]
    assert group.baseline_provenance is ProvenanceSource.ENGINE_EVALUATED
    assert group.target_provenance is ProvenanceSource.CALLER_DECLARED
    assert group.detail["baseline_provenance"] == "engine_evaluated"
    assert group.detail["target_provenance"] == "caller_declared"
    assert group.detail["baseline_outcome_id"] == str(baseline.boundary_outcome_id)
    assert group.detail["target_outcome_id"] == str(target.boundary_outcome_id)
    limitation = next(
        item for item in result.limitations if item.code is LimitationCode.PROVENANCE_MISMATCH
    )
    assert "declared and evaluated outcomes are not compared" in limitation.message
    assert result.boundary_summaries[0].provenance_mismatch == 1
    # Matching outcome gets no classification; financial conditions are unreliable only.
    condition_row = result.condition_comparisons[0]
    assert condition_row.status is ConditionComparisonStatus.UNRELIABLE
    assert condition_row.reason_code == "provenance_mismatch"


def test_caller_declared_pairs_are_compared_as_declared_without_engine_label() -> None:
    result = compare_runs(
        _run_pair(
            (_outcome(provenance=ProvenanceSource.CALLER_DECLARED),),
            (
                _outcome(
                    provenance=ProvenanceSource.CALLER_DECLARED,
                    disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                    reason_code="caller_declared_reason",
                ),
            ),
        )
    )
    item = _comparison_item_for(result)
    assert item.classification is OutcomeClassification.CHANGED
    assert item.baseline_provenance is ProvenanceSource.CALLER_DECLARED
    assert item.target_provenance is ProvenanceSource.CALLER_DECLARED
    assert item.baseline_disposition is BoundaryDisposition.CONFIRMED_MATCH
    assert item.target_disposition is BoundaryDisposition.UNMATCHED_EXCEPTION


def test_financial_conditions_compare_separately_with_distinct_statuses() -> None:
    baseline = _outcome(
        conditions=(
            _condition(),
            _condition(FinancialConditionCategory.MISSING_COUNTERPART),
            _condition(
                FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
            ),
        )
    )
    target = _outcome(
        conditions=(
            _condition(first="100.00", second="90.00", difference="10.00"),
            _condition(
                FinancialConditionCategory.MISSING_COUNTERPART,
                first="120.00",
            ),
            # Ambiguous condition disappears; another category appears.
            _condition(
                FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
                marker="ambiguous_candidates_prevent_financial_comparison",
            ),
        )
    )
    # Remove the ambiguous condition from target and add it to another identity.
    target = dataclasses.replace(
        target,
        conditions=tuple(
            condition
            for condition in target.conditions
            if condition.category is not FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP
        ),
    )
    result = compare_runs(_run_pair((baseline,), (target,)))

    item = _comparison_item_for(result)
    # Matching outcome attributes are unchanged; financial condition changes are separate.
    assert item.classification is OutcomeClassification.UNCHANGED
    by_category = {row.category: row for row in result.condition_comparisons}
    assert by_category[FinancialConditionCategory.AMOUNT_DIFFERENCE].status is (
        ConditionComparisonStatus.UNCHANGED
    )
    changed = by_category[FinancialConditionCategory.MISSING_COUNTERPART]
    assert changed.status is ConditionComparisonStatus.CHANGED
    assert changed.difference_detail[0]["attribute"] == "financial_condition"
    no_longer = by_category[FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP]
    assert no_longer.status is ConditionComparisonStatus.NO_LONGER_OBSERVED
    # Newly observed category on the same identity.
    missing_new = compare_runs(
        _run_pair(
            (_outcome(),),
            (
                _outcome(
                    conditions=(
                        _condition(
                            FinancialConditionCategory.AMBIGUOUS_RELATIONSHIP,
                        ),
                    )
                ),
            ),
        )
    )
    row = missing_new.condition_comparisons[0]
    assert row.status is ConditionComparisonStatus.NEWLY_OBSERVED
    assert row.baseline_conditions == ()
    assert len(row.target_conditions) == 1
    assert missing_new.items[0].classification is OutcomeClassification.UNCHANGED


def test_period_context_is_reported_never_normalised() -> None:
    baseline_period = {"from": "2026-01-01", "to": "2026-01-31"}
    target_period = {"from": "2026-02-01", "to": "2026-02-28"}
    mismatch = compare_runs(
        _run_pair(
            (_outcome(),),
            (_outcome(),),
            baseline_period=baseline_period,
            target_period=target_period,
        )
    )
    assert mismatch.period_context.state is PeriodContextState.MISMATCH
    assert mismatch.period_context.baseline == baseline_period
    assert mismatch.period_context.target == target_period
    limitation = next(
        item for item in mismatch.limitations if item.code is LimitationCode.PERIOD_CONTEXT_MISMATCH
    )
    assert limitation.details["baseline"] == baseline_period
    assert limitation.details["target"] == target_period
    assert "no cutoff" in limitation.message.lower()
    assert mismatch.items[0].classification is OutcomeClassification.UNCHANGED

    unavailable = compare_runs(
        _run_pair((_outcome(),), (_outcome(),), baseline_period=baseline_period, target_period=None)
    )
    assert unavailable.period_context.state is PeriodContextState.UNAVAILABLE
    assert unavailable.period_context.baseline == baseline_period
    assert unavailable.period_context.target is None
    assert LimitationCode.PERIOD_CONTEXT_UNAVAILABLE in {
        limitation.code for limitation in unavailable.limitations
    }

    shared = compare_runs(
        _run_pair(
            (_outcome(),),
            (_outcome(),),
            baseline_period=baseline_period,
            target_period=baseline_period,
        )
    )
    assert shared.period_context.state is PeriodContextState.SHARED
    assert not {
        LimitationCode.PERIOD_CONTEXT_MISMATCH,
        LimitationCode.PERIOD_CONTEXT_UNAVAILABLE,
    } & {limitation.code for limitation in shared.limitations}


def test_missing_evidence_does_not_block_classification_or_inconsistency() -> None:
    baseline_outcome = _outcome(evidence_available=False)
    target_outcome = _outcome()
    result = compare_runs(_run_pair((baseline_outcome,), (target_outcome,)))

    item = _comparison_item_for(result)
    assert item.classification is OutcomeClassification.UNCHANGED
    assert item.baseline_evidence_packet_id is None
    assert item.baseline_evidence_availability is EvidenceAvailability.UNAVAILABLE
    assert item.target_evidence_availability is EvidenceAvailability.AVAILABLE
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.outcome_coverage["complete"] is True
    assert result.inconsistency_status is InconsistencyStatus.ABSENT
    limitation = next(
        item for item in result.limitations if item.code is LimitationCode.EVIDENCE_UNAVAILABLE
    )
    assert limitation.details["role"] == "baseline"
    assert limitation.details["boundary_outcome_id"] == str(baseline_outcome.boundary_outcome_id)
    assert limitation.details["identity_key"] == item.identity_key
    assert result.evidence_coverage["complete"] is False
    assert result.evidence_coverage["unavailable_packets"] == 1

    changed = compare_runs(
        _run_pair(
            (_outcome(evidence_available=False),),
            (
                _outcome(
                    disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                    reason_code="unmatched_for_test",
                ),
            ),
        )
    )
    assert changed.items[0].classification is OutcomeClassification.CHANGED
    assert changed.inconsistency_status is InconsistencyStatus.PRESENT
    assert changed.evidence_coverage["complete"] is False


def test_different_snapshot_or_rule_is_different_declared_condition_without_inconsistency() -> None:
    for same_snapshot, same_rule in ((False, True), (True, False), (False, False)):
        result = compare_runs(
            _run_pair(
                (_outcome(),),
                (_outcome(),),
                same_snapshot=same_snapshot,
                same_rule=same_rule,
            )
        )
        assert result.comparability_state is ComparabilityState.DIFFERENT_DECLARED_CONDITION
        assert result.completion_state is CompletionState.COMPLETED
        assert result.items[0].classification is OutcomeClassification.UNCHANGED
        assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
        assert result.inconsistency_status is not InconsistencyStatus.ABSENT
        assert result.inconsistency_status is not InconsistencyStatus.PRESENT
        assert result.technical_conditions == ()


def test_boundary_with_missing_evaluation_is_excluded_while_other_boundary_proceeds() -> None:
    baseline = _snapshot(
        outcomes=(_outcome(),),
        boundary_evaluations=(
            BoundaryEvaluationStatus(boundary=ORDERS, complete=True),
            BoundaryEvaluationStatus(
                boundary=PAYMENTS,
                complete=False,
                reason="untested_boundary",
            ),
        ),
        declared_boundaries=(ORDERS, PAYMENTS),
    )
    target = _snapshot(
        outcomes=(_outcome(),),
        boundary_evaluations=(
            BoundaryEvaluationStatus(boundary=ORDERS, complete=True),
            BoundaryEvaluationStatus(
                boundary=PAYMENTS,
                complete=False,
                reason="target_untested_boundary",
            ),
        ),
        declared_boundaries=(ORDERS, PAYMENTS),
    )
    result = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(ORDERS, PAYMENTS),
            baseline_run=baseline,
            target_run=target,
        )
    )
    assert result.evaluated_boundary_scope == (ORDERS,)
    assert [boundary.boundary for boundary in result.excluded_boundaries] == [PAYMENTS]
    assert result.items[0].classification is OutcomeClassification.UNCHANGED
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED
    incomplete = [
        limitation
        for limitation in result.limitations
        if limitation.code is LimitationCode.BOUNDARY_EVALUATION_INCOMPLETE
    ]
    assert len(incomplete) == 2
    assert {item.details["role"] for item in incomplete} == {"baseline", "target"}
    summaries = {summary.boundary: summary for summary in result.boundary_summaries}
    assert summaries[PAYMENTS].evaluated is False
    assert summaries[PAYMENTS].exclusion_reason == "boundary_evaluation_incomplete"
    assert summaries[ORDERS].evaluated is True


def test_precondition_refusals_produce_no_items() -> None:
    baseline = _snapshot(outcomes=(_outcome(),))
    target = _snapshot(outcomes=(_outcome(),))

    unavailable = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=None,
            target_run=target,
        )
    )
    assert unavailable.completion_state is CompletionState.REFUSED
    assert unavailable.comparability_state is ComparabilityState.NOT_COMPARABLE
    assert unavailable.refusal_condition is RefusalCondition.RUN_UNAVAILABLE
    assert unavailable.items == ()
    assert unavailable.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert unavailable.refusal_detail["missing_run_ids"] == [str(baseline.run_id)]

    same_run = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=baseline.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline,
            target_run=baseline,
        )
    )
    assert same_run.refusal_condition is RefusalCondition.RUN_UNAVAILABLE
    assert same_run.refusal_detail["reason"] == "baseline and target must be distinct runs"

    running = _snapshot(outcomes=(_outcome(),), run_status="RUNNING", finalized_at=None)
    not_terminal = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=running.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline,
            target_run=running,
        )
    )
    assert not_terminal.refusal_condition is RefusalCondition.RUN_NOT_TERMINAL
    assert not_terminal.refusal_detail["runs"] == [
        {
            "role": "target",
            "run_id": str(running.run_id),
            "run_status": "RUNNING",
            "finalized_at": None,
        }
    ]

    empty_scope = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(),
            baseline_run=baseline,
            target_run=target,
        )
    )
    assert empty_scope.refusal_condition is RefusalCondition.SCOPE_UNDECLARED
    assert empty_scope.items == ()

    outside = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(PAYMENTS,),
            baseline_run=baseline,
            target_run=target,
        )
    )
    assert outside.refusal_condition is RefusalCondition.SCOPE_OUTSIDE_RUN_DECLARATION
    assert outside.refusal_detail["boundaries"] == {
        PAYMENTS.value: {"baseline_declares": False, "target_declares": False}
    }


def test_identity_definition_missing_mismatch_and_q1_isolation() -> None:
    baseline = _snapshot(outcomes=(_outcome(),), definition=None)
    target = _snapshot(outcomes=(_outcome(),))
    missing = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline,
            target_run=target,
        )
    )
    assert missing.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISSING
    assert missing.refusal_detail["runs_without_identity_definition"] == ["baseline"]
    assert missing.items == ()

    missing_rule_definition = _definition(
        declarations=(_declaration(ORDERS),),
    )
    base_orders = _snapshot(
        outcomes=(_outcome(),),
        definition=missing_rule_definition,
        declared_boundaries=(ORDERS, PAYMENTS),
    )
    target_orders = _snapshot(
        outcomes=(_outcome(),),
        definition=missing_rule_definition,
        declared_boundaries=(ORDERS, PAYMENTS),
    )
    missing_rule = compare_runs(
        ComparisonInput(
            baseline_run_id=base_orders.run_id,
            target_run_id=target_orders.run_id,
            requested_boundaries=(ORDERS, PAYMENTS),
            baseline_run=base_orders,
            target_run=target_orders,
        )
    )
    assert missing_rule.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISSING
    assert missing_rule.refusal_detail["missing_boundary_rules"] == {
        PAYMENTS.value: ["baseline", "target"]
    }

    baseline_v1 = _snapshot(outcomes=(_outcome(),), definition=_definition("identity-v1"))
    target_v2 = _snapshot(outcomes=(_outcome(),), definition=_definition("identity-v2"))
    mismatch = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline_v1.run_id,
            target_run_id=target_v2.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline_v1,
            target_run=target_v2,
        )
    )
    assert mismatch.completion_state is CompletionState.REFUSED
    assert mismatch.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISMATCH
    assert mismatch.refusal_detail["q1_pending"] is True
    assert mismatch.refusal_detail["declared_mapping_applied"] is False
    assert mismatch.refusal_detail["baseline_identity_definition_ref"] == "identity-v1"
    assert mismatch.refusal_detail["target_identity_definition_ref"] == "identity-v2"
    assert mismatch.items == ()

    # Same reference but different declaration payload is also refused, not silently mapped.
    changed_payload = _definition(
        "identity-v1",
        declarations=(
            _declaration(ORDERS, reference_field="order_id"),
            _declaration(
                PAYMENTS,
                side=MemberSide.SECOND_STAGE,
                role="CanonicalSettlementLine",
                reference_field="gateway_reference",
            ),
        ),
    )
    target_changed = _snapshot(outcomes=(_outcome(),), definition=changed_payload)
    changed = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline_v1.run_id,
            target_run_id=target_changed.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline_v1,
            target_run=target_changed,
        )
    )
    assert changed.refusal_condition is RefusalCondition.IDENTITY_DEFINITION_MISMATCH
    assert changed.refusal_detail["q1_pending"] is True


def test_all_boundaries_excluded_is_completed_with_limitations_not_refused() -> None:
    baseline = _snapshot(
        outcomes=(_outcome(),),
        boundary_evaluations=(
            BoundaryEvaluationStatus(
                boundary=ORDERS,
                complete=False,
                reason="untested",
            ),
        ),
    )
    target = _snapshot(
        outcomes=(_outcome(),),
        boundary_evaluations=(
            BoundaryEvaluationStatus(
                boundary=ORDERS,
                complete=False,
                reason="untested",
            ),
        ),
    )
    result = compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline,
            target_run=target,
        )
    )
    assert result.completion_state is CompletionState.COMPLETED_WITH_LIMITATIONS
    assert result.refusal_condition is None
    assert result.items == ()
    assert result.evaluated_boundary_scope == ()
    assert len(result.excluded_boundaries) == 1
    assert result.excluded_boundaries[0].boundary is ORDERS
    assert result.excluded_boundaries[0].reason == "boundary_evaluation_incomplete"
    assert result.outcome_coverage["complete"] is False
    assert result.inconsistency_status is InconsistencyStatus.UNDETERMINED


def test_input_identity_and_content_fingerprint_are_stable_and_sensitive() -> None:
    baseline = _snapshot(outcomes=(_outcome(),))
    target = _snapshot(outcomes=(_outcome(),))
    common = {
        "baseline_run_id": baseline.run_id,
        "target_run_id": target.run_id,
        "requested_boundaries": (ORDERS, PAYMENTS),
        "baseline_identity_definition_ref": "identity-v1",
        "target_identity_definition_ref": "identity-v1",
        "baseline_snapshot_id": baseline.snapshot_id,
        "target_snapshot_id": target.snapshot_id,
        "baseline_rule_version_id": baseline.rule_version_id,
        "target_rule_version_id": target.rule_version_id,
    }
    identity = compute_input_identity(**common)
    assert len(identity) == 64
    assert (
        compute_input_identity(**{**common, "requested_boundaries": (PAYMENTS, ORDERS)}) == identity
    )
    assert compute_input_identity(**{**common, "requested_boundaries": (ORDERS,)}) != identity
    assert (
        compute_input_identity(
            **{**common, "baseline_run_id": target.run_id, "target_run_id": baseline.run_id}
        )
        != identity
    )
    assert (
        compute_input_identity(**{**common, "baseline_rule_version_id": uuid.uuid4()}) != identity
    )
    assert (
        compute_input_identity(**{**common, "target_identity_definition_ref": "identity-v2"})
        != identity
    )

    first_fingerprint = compute_run_content_fingerprint(baseline)
    assert compute_run_content_fingerprint(baseline) == first_fingerprint
    changed_outcome = dataclasses.replace(
        baseline.outcomes[0],
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
    )
    changed = dataclasses.replace(baseline, outcomes=(changed_outcome,))
    assert compute_run_content_fingerprint(changed) != first_fingerprint
    # Period context is reported, not part of input identity; snapshots are unchanged here.
    with_period = dataclasses.replace(baseline, period_context={"from": "2026-01-01"})
    assert compute_run_content_fingerprint(with_period) != first_fingerprint

    # Initiation vocabulary exists for the pending Q-3 question, but no automatic path is run.
    comparison_input = _run_pair((_outcome(),), (_outcome(),))
    result = compare_runs(comparison_input)
    assert result.initiation_origin.value == "Requested"
    assert result.input_identity == compute_input_identity(
        baseline_run_id=comparison_input.baseline_run_id,
        target_run_id=comparison_input.target_run_id,
        requested_boundaries=(ORDERS,),
        baseline_identity_definition_ref="identity-v1",
        target_identity_definition_ref="identity-v1",
        baseline_snapshot_id=comparison_input.baseline_run.snapshot_id,
        target_snapshot_id=comparison_input.target_run.snapshot_id,
        baseline_rule_version_id=comparison_input.baseline_run.rule_version_id,
        target_rule_version_id=comparison_input.target_run.rule_version_id,
    )
    # Reversing the pair mirrors the classification without mutating either snapshot.
    reversed_result = compare_runs(
        ComparisonInput(
            baseline_run_id=comparison_input.target_run_id,
            target_run_id=comparison_input.baseline_run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=comparison_input.target_run,
            target_run=comparison_input.baseline_run,
        )
    )
    assert reversed_result.input_identity != result.input_identity
    assert reversed_result.items[0].classification is OutcomeClassification.UNCHANGED


def test_failed_result_keeps_diagnostic_partial_items_separate_and_unclassified() -> None:
    comparison_input = _run_pair((_outcome(),), (_outcome(),))
    partial = _comparison_item_for(compare_runs(comparison_input))
    failed = build_failed_result(
        comparison_input,
        error_message="simulated evaluation failure",
        partial_items=(partial,),
    )
    assert failed.completion_state is CompletionState.FAILED
    assert failed.is_failed is True
    assert failed.items == ()
    assert failed.inconsistency_status is InconsistencyStatus.UNDETERMINED
    assert failed.outcome_coverage["reason"] == "failed"
    assert failed.outcome_coverage["error"] == "simulated evaluation failure"
    assert len(failed.diagnostic_partial_items) == 1
    diagnostic = failed.diagnostic_partial_items[0]
    assert diagnostic.item_kind.value == "Diagnostic"
    assert diagnostic.is_incomplete is True
    assert diagnostic.classification is None
    assert failed.boundary_summaries == ()
    assert failed.uncompared_groups == ()
    assert failed.technical_conditions == ()


def test_pure_contract_validation_rejects_invalid_structure() -> None:
    with pytest.raises(ComparisonContractError):
        _declaration(
            ORDERS,
            role="CanonicalSettlementLine",
            reference_field="gateway_reference",
        )
    with pytest.raises(ComparisonContractError):
        _declaration(
            ORDERS,
            reference_field="not_supported",
        )
    with pytest.raises(ComparisonContractError):
        BoundaryIdentityDeclaration(
            boundary=ORDERS,
            anchor_side=MemberSide.FIRST_STAGE,
            anchor_member_role=ORDER_TYPE,
            anchor_reference_category=AnchorReferenceCategory.POSITIONAL_DISCRIMINATOR,
            anchor_reference_field="order_reference",
        )
    with pytest.raises(ComparisonContractError):
        IdentityDefinition(
            identity_definition_ref="duplicate",
            boundaries=(_declaration(ORDERS), _declaration(ORDERS)),
        )
    with pytest.raises(ComparisonContractError):
        ComparisonInput(
            baseline_run_id=uuid.uuid4(),
            target_run_id=uuid.uuid4(),
            requested_boundaries=(ORDERS, ORDERS),
            baseline_run=None,
            target_run=None,
        )
    with pytest.raises(ComparisonContractError):
        ComparableOutcome(
            boundary_outcome_id=uuid.uuid4(),
            comparison_unit_id=uuid.uuid4(),
            boundary=ORDERS,
            composition=RelationshipComposition.ONE_TO_ONE,
            eligibility=UnitEligibility.ELIGIBLE,
            disposition=BoundaryDisposition.CONFIRMED_MATCH,
            disposition_provenance=ProvenanceSource.ENGINE_EVALUATED,
            reason_code="reason",
            unresolved_marker=None,
            members=(_order_member(),),
            evidence_packet_id=None,
            evidence_available=True,
        )
    # The boundary ordering helper is deterministic and complete for all three boundaries.
    all_boundaries = (
        PAYMENTS,
        ORDERS,
        ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,
    )
    assert sorted(all_boundaries, key=boundary_sort_key) == [
        ORDERS,
        PAYMENTS,
        ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,
    ]
