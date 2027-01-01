"""Property checks for run-comparison identity and classification invariants."""

from __future__ import annotations

import uuid
from collections import Counter
from datetime import UTC, datetime

import pytest
from hypothesis import given
from hypothesis import strategies as st

from mizan.domain.comparison import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    ComparableOutcome,
    ComparisonInput,
    ComparisonMember,
    ComparisonRunSnapshot,
    IdentityDefinition,
    OutcomeClassification,
    compare_runs,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)

pytestmark = pytest.mark.property

ORDERS = ReconciliationBoundary.ORDERS_TO_PAYMENTS
ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
SHARED_PERIOD = {"from": "2026-01-01", "to": "2026-01-31"}


def _definition() -> IdentityDefinition:
    return IdentityDefinition(
        identity_definition_ref="identity-v1",
        boundaries=(
            BoundaryIdentityDeclaration(
                boundary=ORDERS,
                anchor_side=MemberSide.FIRST_STAGE,
                anchor_member_role=ORDER_TYPE,
                anchor_reference_category=AnchorReferenceCategory.SUPPLIED_REFERENCE,
                anchor_reference_field="order_reference",
            ),
        ),
    )


def _order_member(record_id: uuid.UUID, order_reference: str, order_id: str) -> ComparisonMember:
    return ComparisonMember(
        canonical_record_id=record_id,
        canonical_record_type=ORDER_TYPE,
        side=MemberSide.FIRST_STAGE,
        references=(("order_id", order_id), ("order_reference", order_reference)),
        positional_reference=f"file:1:record:{order_id}",
    )


def _payment_member(
    record_id: uuid.UUID, payment_id: str, gateway_reference: str
) -> ComparisonMember:
    return ComparisonMember(
        canonical_record_id=record_id,
        canonical_record_type=PAYMENT_TYPE,
        side=MemberSide.SECOND_STAGE,
        references=(("payment_id", payment_id), ("gateway_reference", gateway_reference)),
        positional_reference=f"file:1:record:{payment_id}",
    )


def _outcome(
    *,
    order_reference: str,
    payment_ids: tuple[str, ...],
    order_record_id: uuid.UUID | None = None,
) -> ComparableOutcome:
    order_id = f"ORDER-{order_reference}"
    order_record_id = order_record_id or uuid.uuid5(
        uuid.NAMESPACE_URL, f"mizan:order:{order_id}:{order_reference}"
    )
    payments = tuple(
        _payment_member(
            uuid.uuid5(uuid.NAMESPACE_URL, f"mizan:payment:{payment_id}:{order_reference}"),
            payment_id,
            f"GW-{payment_id}",
        )
        for payment_id in payment_ids
    )
    composition = (
        RelationshipComposition.ONE_TO_ONE
        if len(payment_ids) == 1
        else RelationshipComposition.ONE_TO_MANY
    )
    return ComparableOutcome(
        boundary_outcome_id=uuid.uuid4(),
        comparison_unit_id=uuid.uuid4(),
        boundary=ORDERS,
        composition=composition,
        eligibility=UnitEligibility.ELIGIBLE,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        disposition_provenance=ProvenanceSource.ENGINE_EVALUATED,
        reason_code="exact_key_and_amount_confirmed",
        unresolved_marker=None,
        members=(_order_member(order_record_id, order_reference, order_id),) + payments,
        evidence_packet_id=uuid.uuid4(),
        evidence_available=True,
        conditions=(),
        recorded_anchor_side=None,
        recorded_anchor_reference=None,
    )


def _snapshot(
    outcomes: tuple[ComparableOutcome, ...],
    *,
    snapshot_id: uuid.UUID,
    rule_version_id: uuid.UUID,
) -> ComparisonRunSnapshot:
    return ComparisonRunSnapshot(
        run_id=uuid.uuid4(),
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        run_status="COMPLETED",
        finalized_at=NOW,
        declared_boundaries=(ORDERS,),
        period_context=dict(SHARED_PERIOD),
        identity_definition=_definition(),
        boundary_evaluations=(BoundaryEvaluationStatus(boundary=ORDERS, complete=True),),
        outcomes=outcomes,
    )


def _compare(
    baseline_outcomes: tuple[ComparableOutcome, ...],
    target_outcomes: tuple[ComparableOutcome, ...],
):
    snapshot_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    baseline = _snapshot(
        baseline_outcomes, snapshot_id=snapshot_id, rule_version_id=rule_version_id
    )
    target = _snapshot(target_outcomes, snapshot_id=snapshot_id, rule_version_id=rule_version_id)
    return compare_runs(
        ComparisonInput(
            baseline_run_id=baseline.run_id,
            target_run_id=target.run_id,
            requested_boundaries=(ORDERS,),
            baseline_run=baseline,
            target_run=target,
        )
    )


@given(extra_payments=st.integers(min_value=1, max_value=3))
def test_unchanged_anchor_with_changed_composition_is_regrouped(extra_payments: int) -> None:
    order_record_id = uuid.uuid4()
    baseline = _outcome(
        order_reference="REF-KEEP",
        payment_ids=("PAY-1",),
        order_record_id=order_record_id,
    )
    target = _outcome(
        order_reference="REF-KEEP",
        payment_ids=tuple(f"PAY-{index}" for index in range(1, extra_payments + 2)),
        order_record_id=order_record_id,
    )

    result = _compare((baseline,), (target,))

    assert len(result.items) == 1
    item = result.items[0]
    assert item.classification is OutcomeClassification.REGROUPED
    assert item.classification is not OutcomeClassification.ADDED
    assert item.classification is not OutcomeClassification.DROPPED
    assert item.baseline_outcome_id == baseline.boundary_outcome_id
    assert item.target_outcome_id == target.boundary_outcome_id


@given(
    shared=st.integers(min_value=0, max_value=3),
    added=st.integers(min_value=0, max_value=3),
    dropped=st.integers(min_value=0, max_value=3),
)
def test_each_identity_receives_one_classification_and_counts_match_items(
    shared: int,
    added: int,
    dropped: int,
) -> None:
    baseline_outcomes = [
        _outcome(order_reference=f"SHARED-{index}", payment_ids=(f"PAY-S-{index}",))
        for index in range(shared)
    ]
    baseline_outcomes.extend(
        _outcome(order_reference=f"DROP-{index}", payment_ids=(f"PAY-D-{index}",))
        for index in range(dropped)
    )
    target_outcomes = [
        _outcome(order_reference=f"SHARED-{index}", payment_ids=(f"PAY-S-{index}",))
        for index in range(shared)
    ]
    target_outcomes.extend(
        _outcome(order_reference=f"ADD-{index}", payment_ids=(f"PAY-A-{index}",))
        for index in range(added)
    )
    if not baseline_outcomes and not target_outcomes:
        baseline_outcomes.append(_outcome(order_reference="ONLY-BASE", payment_ids=("PAY-ONLY",)))

    result = _compare(tuple(baseline_outcomes), tuple(target_outcomes))
    identity_keys = [item.identity_key for item in result.items]
    expected_references = {f"SHARED-{index}" for index in range(shared)}
    expected_references.update(f"DROP-{index}" for index in range(dropped))
    expected_references.update(f"ADD-{index}" for index in range(added))
    if not expected_references:
        expected_references.add("ONLY-BASE")

    assert result.items
    assert {item.anchor_reference for item in result.items} == expected_references
    assert len(identity_keys) == len(set(identity_keys))
    assert all(item.classification is not None for item in result.items)
    assert sum(
        1 for item in result.items if item.classification is OutcomeClassification.ADDED
    ) == (added if expected_references != {"ONLY-BASE"} else 0)
    assert sum(
        1 for item in result.items if item.classification is OutcomeClassification.DROPPED
    ) == (dropped if expected_references != {"ONLY-BASE"} else 1)
    summary = next(item for item in result.boundary_summaries if item.boundary is ORDERS)
    counted = Counter(item.classification.value for item in result.items if item.classification)
    observed_counts = {
        name: count for name, count in summary.classification_counts.items() if count
    }
    assert sum(summary.classification_counts.values()) == len(result.items)
    assert dict(sorted(observed_counts.items())) == dict(sorted(counted.items()))


@given(
    added=st.integers(min_value=1, max_value=3),
    dropped=st.integers(min_value=1, max_value=3),
)
def test_reversing_the_ordered_pair_mirrors_added_and_dropped(added: int, dropped: int) -> None:
    baseline_outcomes = tuple(
        _outcome(order_reference=f"DROP-{index}", payment_ids=(f"PAY-D-{index}",))
        for index in range(dropped)
    )
    target_outcomes = tuple(
        _outcome(order_reference=f"ADD-{index}", payment_ids=(f"PAY-A-{index}",))
        for index in range(added)
    )

    forward = _compare(baseline_outcomes, target_outcomes)
    reverse = _compare(target_outcomes, baseline_outcomes)

    forward_added = {
        item.anchor_reference
        for item in forward.items
        if item.classification is OutcomeClassification.ADDED
    }
    forward_dropped = {
        item.anchor_reference
        for item in forward.items
        if item.classification is OutcomeClassification.DROPPED
    }
    reverse_added = {
        item.anchor_reference
        for item in reverse.items
        if item.classification is OutcomeClassification.ADDED
    }
    reverse_dropped = {
        item.anchor_reference
        for item in reverse.items
        if item.classification is OutcomeClassification.DROPPED
    }

    assert forward_added == {f"ADD-{index}" for index in range(added)}
    assert forward_dropped == {f"DROP-{index}" for index in range(dropped)}
    assert reverse_added == forward_dropped
    assert reverse_dropped == forward_added
