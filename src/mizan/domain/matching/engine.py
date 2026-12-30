"""Pure matching evaluation for the two Phase 8.8 boundaries.

The evaluator works only on run-scoped canonical facts and one immutable
validated matching rule set. It uses exact approved keys and exact decimal
amounts, preserves every candidate, and never ranks, scores, or selects one
candidate. It returns pure result records; persistence happens in one atomic
transaction in the infrastructure layer.
"""

from __future__ import annotations

import uuid
from collections import Counter, defaultdict
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    EvidenceMarkerKind,
    EvidenceTargetKind,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.rules import (
    ExclusionReason,
    MatchingRuleSet,
    MatchingScope,
)

# Stable reason categories used by the engine.
REASON_CONFIRMED = "exact_key_and_amount_confirmed"
REASON_AMBIGUOUS = "multiple_exact_key_candidates"
REASON_NO_COUNTERPART = "no_exact_key_counterpart"
REASON_AMOUNT_OUTSIDE_TOLERANCE = "amount_outside_tolerance"
REASON_CURRENCY_MISMATCH = "currency_mismatch"
REASON_BATCH_LINE_DETAIL_UNAVAILABLE = "settlement_line_detail_unavailable"

ELIGIBILITY_MISSING_MERCHANT_REFERENCE = "missing_merchant_order_reference"
ELIGIBILITY_MISSING_ORDER_REFERENCE = "missing_order_reference"
ELIGIBILITY_MISSING_GATEWAY_REFERENCE = "missing_gateway_reference"
ELIGIBILITY_ORDER_POSITIVE = "order_status_positive"
ELIGIBILITY_ORDER_CANCELLED = "order_status_cancelled"
ELIGIBILITY_ORDER_UNKNOWN = "order_status_missing_or_unrecognized"
ELIGIBILITY_PAYMENT_CAPTURE = "payment_capture_captured"
ELIGIBILITY_SETTLEMENT_LINE_CAPTURE = "settlement_line_capture"


@dataclass(frozen=True)
class CanonicalFactBase:
    canonical_record_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    raw_record_id: uuid.UUID
    validation_result_id: uuid.UUID
    source_file_id: uuid.UUID
    source_file_name: str
    source_category: str | None
    source_row_number: int


@dataclass(frozen=True)
class OrderFact(CanonicalFactBase):
    order_id: str = ""
    order_reference: str = ""
    order_status: str = ""
    order_amount: Decimal = Decimal("0.00")
    currency: str = ""
    order_created_at: datetime | None = None


@dataclass(frozen=True)
class PaymentFact(CanonicalFactBase):
    payment_id: str = ""
    event_type: str = ""
    event_status: str = ""
    event_amount: Decimal = Decimal("0.00")
    currency: str = ""
    gateway_reference: str = ""
    event_timestamp: datetime | None = None
    merchant_order_reference: str | None = None
    merchant_order_reference_available: bool = False


@dataclass(frozen=True)
class SettlementBatchFact(CanonicalFactBase):
    settlement_batch_id: str = ""
    settlement_date: object | None = None
    gross_amount: Decimal = Decimal("0.00")
    documented_fee_amount: Decimal = Decimal("0.00")
    documented_adjustment_amount: Decimal = Decimal("0.00")
    unexplained_residual_amount: Decimal = Decimal("0.00")
    net_payout: Decimal = Decimal("0.00")
    currency: str = ""
    line_detail_available: bool = False


@dataclass(frozen=True)
class SettlementLineFact(CanonicalFactBase):
    settlement_line_id: str = ""
    settlement_batch_id: str = ""
    gateway_reference: str = ""
    line_type: str = ""
    line_amount: Decimal = Decimal("0.00")
    currency: str = ""


@dataclass(frozen=True)
class CanonicalRecordFacts:
    """All supported canonical facts for one canonicalization run."""

    orders: tuple[OrderFact, ...]
    payments: tuple[PaymentFact, ...]
    settlement_batches: tuple[SettlementBatchFact, ...]
    settlement_lines: tuple[SettlementLineFact, ...]


@dataclass(frozen=True)
class EngineUnitMember:
    canonical_record_id: uuid.UUID
    canonical_record_type: str
    side: MemberSide


@dataclass(frozen=True)
class EngineUnit:
    comparison_unit_id: uuid.UUID
    run_id: uuid.UUID
    boundary: ReconciliationBoundary
    composition: RelationshipComposition
    eligibility: UnitEligibility
    eligibility_basis: str | None
    members: tuple[EngineUnitMember, ...]
    scope_id: str


@dataclass(frozen=True)
class EngineEvidenceRef:
    target_kind: EvidenceTargetKind
    target_id: uuid.UUID
    cited_location: str | None = None
    cited_value_context: str | None = None


@dataclass(frozen=True)
class EngineEvidenceMarker:
    marker_kind: EvidenceMarkerKind
    marker_context: str
    related_reference_index: int | None = None


@dataclass(frozen=True)
class EngineOutcome:
    boundary_outcome_id: uuid.UUID
    unit: EngineUnit
    disposition: BoundaryDisposition
    reason_code: str
    provenance: ProvenanceSource = ProvenanceSource.ENGINE_EVALUATED
    match_group_id: uuid.UUID | None = None
    candidate_set_id: uuid.UUID | None = None
    composition_member_ids: tuple[uuid.UUID, ...] = ()
    evidence_packet_id: uuid.UUID | None = None
    evidence_references: tuple[EngineEvidenceRef, ...] = ()
    evidence_markers: tuple[EngineEvidenceMarker, ...] = ()


@dataclass(frozen=True)
class EngineUnitResult:
    unit: EngineUnit
    outcome: EngineOutcome | None


@dataclass(frozen=True)
class EngineExcludedRecord:
    canonical_record_id: uuid.UUID
    scope_id: str
    reason: ExclusionReason


@dataclass(frozen=True)
class EngineEvaluationResult:
    run_id: uuid.UUID
    unit_results: tuple[EngineUnitResult, ...]
    excluded_records: tuple[EngineExcludedRecord, ...]
    scope_ids: tuple[str, ...]

    @property
    def units(self) -> tuple[EngineUnit, ...]:
        return tuple(result.unit for result in self.unit_results)

    @property
    def outcomes(self) -> tuple[EngineOutcome, ...]:
        return tuple(result.outcome for result in self.unit_results if result.outcome is not None)

    def summary(self) -> dict[str, object]:
        eligibility = Counter(result.unit.eligibility.value for result in self.unit_results)
        dispositions = Counter(
            result.outcome.disposition.value
            for result in self.unit_results
            if result.outcome is not None
        )
        excluded = Counter(reason.value for reason in (e.reason for e in self.excluded_records))
        return {
            "run_id": str(self.run_id),
            "scope_ids": list(self.scope_ids),
            "units_total": len(self.unit_results),
            "eligibility": dict(sorted(eligibility.items())),
            "outcomes_total": sum(dispositions.values()),
            "dispositions": dict(sorted(dispositions.items())),
            "excluded_total": len(self.excluded_records),
            "excluded_reasons": dict(sorted(excluded.items())),
        }


RecordFact = OrderFact | PaymentFact | SettlementBatchFact | SettlementLineFact


@dataclass
class _PreparedScope:
    scope: MatchingScope
    left_eligible: list[RecordFact] = field(default_factory=list)
    right_eligible: list[RecordFact] = field(default_factory=list)
    units: list[EngineUnitResult] = field(default_factory=list)
    excluded: list[EngineExcludedRecord] = field(default_factory=list)


def _text(value: str | None) -> str | None:
    if value is None:
        return None
    stripped = value.strip()
    return stripped or None


def _fact_sort_key(fact: CanonicalFactBase) -> tuple[str, int, str]:
    return (fact.source_file_name, fact.source_row_number, str(fact.canonical_record_id))


_RECORD_TYPE_BY_FACT_CLASS = {
    OrderFact: "CanonicalOrder",
    PaymentFact: "CanonicalPaymentEvent",
    SettlementBatchFact: "CanonicalSettlementBatch",
    SettlementLineFact: "CanonicalSettlementLine",
}


def _member(fact: RecordFact, side: MemberSide) -> EngineUnitMember:
    return EngineUnitMember(
        canonical_record_id=fact.canonical_record_id,
        canonical_record_type=_RECORD_TYPE_BY_FACT_CLASS[type(fact)],
        side=side,
    )


def _record_context(fact: RecordFact, scope_id: str) -> str:
    if isinstance(fact, OrderFact):
        detail = (
            f"order_reference={fact.order_reference}; order_status={fact.order_status}; "
            f"order_amount={fact.order_amount} {fact.currency}"
        )
    elif isinstance(fact, PaymentFact):
        merchant_ref = fact.merchant_order_reference or "<unavailable>"
        detail = (
            f"event_type={fact.event_type}; event_status={fact.event_status}; "
            f"event_amount={fact.event_amount} {fact.currency}; "
            f"gateway_reference={fact.gateway_reference}; "
            f"merchant_order_reference={merchant_ref}"
        )
    elif isinstance(fact, SettlementLineFact):
        detail = (
            f"settlement_batch_id={fact.settlement_batch_id}; line_type={fact.line_type}; "
            f"line_amount={fact.line_amount} {fact.currency}; "
            f"gateway_reference={fact.gateway_reference}"
        )
    else:
        detail = (
            f"settlement_batch_id={fact.settlement_batch_id}; "
            f"line_detail_available={fact.line_detail_available}; "
            f"net_payout={fact.net_payout} {fact.currency}"
        )
    return f"scope={scope_id}; {detail}"


@dataclass(frozen=True)
class _EvidenceSource:
    fact: RecordFact
    scope_id: str


def _build_evidence(
    *,
    run_id: uuid.UUID,
    unit: EngineUnit,
    disposition: BoundaryDisposition,
    reason_code: str,
    facts_by_record_id: Mapping[uuid.UUID, RecordFact],
    id_factory: Callable[[], uuid.UUID],
) -> tuple[uuid.UUID, tuple[EngineEvidenceRef, ...], tuple[EngineEvidenceMarker, ...]]:
    references: list[EngineEvidenceRef] = []
    first_reference_index: int | None = None
    for member in unit.members:
        fact = facts_by_record_id[member.canonical_record_id]
        location = f"{fact.source_file_name}:row {fact.source_row_number}"
        context = _record_context(fact, unit.scope_id)
        canonical_index = len(references)
        if first_reference_index is None:
            first_reference_index = canonical_index
        references.append(
            EngineEvidenceRef(
                target_kind=EvidenceTargetKind.CANONICAL_RECORD,
                target_id=fact.canonical_record_id,
                cited_location=location,
                cited_value_context=context,
            )
        )
        references.append(
            EngineEvidenceRef(
                target_kind=EvidenceTargetKind.RAW_SOURCE_RECORD,
                target_id=fact.raw_record_id,
                cited_location=location,
                cited_value_context=context,
            )
        )
        references.append(
            EngineEvidenceRef(
                target_kind=EvidenceTargetKind.SOURCE_FILE,
                target_id=fact.source_file_id,
                cited_location=fact.source_file_name,
                cited_value_context=(
                    f"scope={unit.scope_id}; source_category={fact.source_category}"
                ),
            )
        )
        references.append(
            EngineEvidenceRef(
                target_kind=EvidenceTargetKind.VALIDATION_RESULT,
                target_id=fact.validation_result_id,
                cited_location=location,
                cited_value_context=f"scope={unit.scope_id}; ingestion_validation_outcome=valid",
            )
        )
    references.append(
        EngineEvidenceRef(
            target_kind=EvidenceTargetKind.COMPARISON_UNIT,
            target_id=unit.comparison_unit_id,
            cited_value_context=(
                f"scope={unit.scope_id}; boundary={unit.boundary.value}; "
                f"composition={unit.composition.value}; eligibility={unit.eligibility.value}; "
                f"member_count={len(unit.members)}; "
                f"one_sided={len(unit.members) == 1}; "
                f"eligibility_basis={unit.eligibility_basis}"
            ),
        )
    )
    references.append(
        EngineEvidenceRef(
            target_kind=EvidenceTargetKind.RECONCILIATION_RUN,
            target_id=run_id,
            cited_value_context=(
                f"scope={unit.scope_id}; boundary={unit.boundary.value}; " f"reason={reason_code}"
            ),
        )
    )

    markers: list[EngineEvidenceMarker] = []
    if disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
        markers.append(
            EngineEvidenceMarker(
                marker_kind=EvidenceMarkerKind.UNRESOLVED,
                marker_context=(
                    "multiple exact-key candidates in the same scope; " "no candidate was selected"
                ),
                related_reference_index=first_reference_index,
            )
        )
    elif disposition is BoundaryDisposition.UNMATCHED_EXCEPTION:
        if reason_code == REASON_NO_COUNTERPART:
            kind = EvidenceMarkerKind.MISSING
            context = "no exact-key counterpart was found in the same scope"
        elif reason_code == REASON_AMOUNT_OUTSIDE_TOLERANCE:
            kind = EvidenceMarkerKind.CONTRADICTORY
            context = "exact decimal amount comparison failed at the approved 0.00 EGP tolerance"
        elif reason_code == REASON_CURRENCY_MISMATCH:
            kind = EvidenceMarkerKind.CONTRADICTORY
            context = "currency does not match the approved EGP scope"
        elif reason_code == REASON_BATCH_LINE_DETAIL_UNAVAILABLE:
            kind = EvidenceMarkerKind.MISSING
            context = "settlement batch line detail is unavailable for this boundary"
        else:
            kind = EvidenceMarkerKind.UNRESOLVED
            context = f"unmatched reason: {reason_code}"
        markers.append(
            EngineEvidenceMarker(
                marker_kind=kind,
                marker_context=context,
                related_reference_index=first_reference_index,
            )
        )

    return id_factory(), tuple(references), tuple(markers)


def _make_unit(
    *,
    run_id: uuid.UUID,
    boundary: ReconciliationBoundary,
    composition: RelationshipComposition,
    eligibility: UnitEligibility,
    eligibility_basis: str | None,
    members: Sequence[tuple[RecordFact, MemberSide]],
    scope_id: str,
    id_factory: Callable[[], uuid.UUID],
) -> EngineUnit:
    return EngineUnit(
        comparison_unit_id=id_factory(),
        run_id=run_id,
        boundary=boundary,
        composition=composition,
        eligibility=eligibility,
        eligibility_basis=eligibility_basis,
        members=tuple(_member(fact, side) for fact, side in members),
        scope_id=scope_id,
    )


def _outcome_for_unit(
    *,
    run_id: uuid.UUID,
    unit: EngineUnit,
    disposition: BoundaryDisposition,
    reason_code: str,
    composition_member_ids: Sequence[uuid.UUID],
    facts_by_record_id: Mapping[uuid.UUID, RecordFact],
    id_factory: Callable[[], uuid.UUID],
) -> EngineOutcome:
    match_group_id: uuid.UUID | None = None
    candidate_set_id: uuid.UUID | None = None
    if disposition is BoundaryDisposition.CONFIRMED_MATCH:
        match_group_id = id_factory()
    elif disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
        candidate_set_id = id_factory()
    packet_id, references, markers = _build_evidence(
        run_id=run_id,
        unit=unit,
        disposition=disposition,
        reason_code=reason_code,
        facts_by_record_id=facts_by_record_id,
        id_factory=id_factory,
    )
    return EngineOutcome(
        boundary_outcome_id=id_factory(),
        unit=unit,
        disposition=disposition,
        reason_code=reason_code,
        match_group_id=match_group_id,
        candidate_set_id=candidate_set_id,
        composition_member_ids=tuple(composition_member_ids),
        evidence_packet_id=packet_id,
        evidence_references=references,
        evidence_markers=markers,
    )


def _one_sided_unit_and_outcome(
    *,
    run_id: uuid.UUID,
    boundary: ReconciliationBoundary,
    fact: RecordFact,
    side: MemberSide,
    scope_id: str,
    eligibility: UnitEligibility,
    eligibility_basis: str,
    outcome_reason: str | None,
    facts_by_record_id: Mapping[uuid.UUID, RecordFact],
    id_factory: Callable[[], uuid.UUID],
) -> EngineUnitResult:
    unit = _make_unit(
        run_id=run_id,
        boundary=boundary,
        composition=RelationshipComposition.ONE_TO_ONE,
        eligibility=eligibility,
        eligibility_basis=eligibility_basis,
        members=((fact, side),),
        scope_id=scope_id,
        id_factory=id_factory,
    )
    if eligibility is not UnitEligibility.ELIGIBLE:
        return EngineUnitResult(unit=unit, outcome=None)
    assert outcome_reason is not None
    outcome = _outcome_for_unit(
        run_id=run_id,
        unit=unit,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        reason_code=outcome_reason,
        composition_member_ids=(),
        facts_by_record_id=facts_by_record_id,
        id_factory=id_factory,
    )
    return EngineUnitResult(unit=unit, outcome=outcome)


def _evaluate_key_groups(
    *,
    run_id: uuid.UUID,
    boundary: ReconciliationBoundary,
    scope_id: str,
    lefts: Sequence[tuple[RecordFact, str | None]],
    rights: Sequence[tuple[RecordFact, str | None]],
    left_key_name: str,
    right_key_name: str,
    amount_of: Callable[[RecordFact], Decimal],
    currency_of: Callable[[RecordFact], str],
    rule_set: MatchingRuleSet,
    facts_by_record_id: Mapping[uuid.UUID, RecordFact],
    id_factory: Callable[[], uuid.UUID],
) -> list[EngineUnitResult]:
    """Evaluate eligible records before key grouping, preserving missing keys."""
    results: list[EngineUnitResult] = []
    left_groups: dict[str, list[RecordFact]] = defaultdict(list)
    right_groups: dict[str, list[RecordFact]] = defaultdict(list)

    for fact, key in sorted(lefts, key=lambda item: _fact_sort_key(item[0])):
        if key is None:
            results.append(
                _one_sided_unit_and_outcome(
                    run_id=run_id,
                    boundary=boundary,
                    fact=fact,
                    side=MemberSide.FIRST_STAGE,
                    scope_id=scope_id,
                    eligibility=UnitEligibility.UNDETERMINED,
                    eligibility_basis=f"{left_key_name}_missing",
                    outcome_reason=None,
                    facts_by_record_id=facts_by_record_id,
                    id_factory=id_factory,
                )
            )
        else:
            left_groups[key].append(fact)

    for fact, key in sorted(rights, key=lambda item: _fact_sort_key(item[0])):
        if key is None:
            results.append(
                _one_sided_unit_and_outcome(
                    run_id=run_id,
                    boundary=boundary,
                    fact=fact,
                    side=MemberSide.SECOND_STAGE,
                    scope_id=scope_id,
                    eligibility=UnitEligibility.UNDETERMINED,
                    eligibility_basis=f"{right_key_name}_missing",
                    outcome_reason=None,
                    facts_by_record_id=facts_by_record_id,
                    id_factory=id_factory,
                )
            )
        else:
            right_groups[key].append(fact)

    all_keys = sorted(set(left_groups) | set(right_groups))
    for key in all_keys:
        lfacts = sorted(left_groups.get(key, []), key=_fact_sort_key)
        rfacts = sorted(right_groups.get(key, []), key=_fact_sort_key)
        if not lfacts:
            for fact in rfacts:
                results.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=boundary,
                        fact=fact,
                        side=MemberSide.SECOND_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.ELIGIBLE,
                        eligibility_basis="exact_key_present_no_counterpart",
                        outcome_reason=REASON_NO_COUNTERPART,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )
            continue
        if not rfacts:
            for fact in lfacts:
                results.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=boundary,
                        fact=fact,
                        side=MemberSide.FIRST_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.ELIGIBLE,
                        eligibility_basis="exact_key_present_no_counterpart",
                        outcome_reason=REASON_NO_COUNTERPART,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )
            continue

        if len(lfacts) == 1 and len(rfacts) == 1:
            left_fact = lfacts[0]
            right_fact = rfacts[0]
            members = (
                (left_fact, MemberSide.FIRST_STAGE),
                (right_fact, MemberSide.SECOND_STAGE),
            )
            unit = _make_unit(
                run_id=run_id,
                boundary=boundary,
                composition=RelationshipComposition.ONE_TO_ONE,
                eligibility=UnitEligibility.ELIGIBLE,
                eligibility_basis="exact_key_present",
                members=members,
                scope_id=scope_id,
                id_factory=id_factory,
            )
            if (
                currency_of(left_fact) != rule_set.currency
                or currency_of(right_fact) != rule_set.currency
            ):
                disposition = BoundaryDisposition.UNMATCHED_EXCEPTION
                reason = REASON_CURRENCY_MISMATCH
                composition_members: tuple[uuid.UUID, ...] = ()
            elif abs(amount_of(left_fact) - amount_of(right_fact)) <= rule_set.monetary_tolerance:
                disposition = BoundaryDisposition.CONFIRMED_MATCH
                reason = REASON_CONFIRMED
                composition_members = (
                    left_fact.canonical_record_id,
                    right_fact.canonical_record_id,
                )
            else:
                disposition = BoundaryDisposition.UNMATCHED_EXCEPTION
                reason = REASON_AMOUNT_OUTSIDE_TOLERANCE
                composition_members = ()
            outcome = _outcome_for_unit(
                run_id=run_id,
                unit=unit,
                disposition=disposition,
                reason_code=reason,
                composition_member_ids=composition_members,
                facts_by_record_id=facts_by_record_id,
                id_factory=id_factory,
            )
            results.append(EngineUnitResult(unit=unit, outcome=outcome))
            continue

        # Multiple candidates. Never rank or select one. Cardinality is preserved.
        if len(lfacts) == 1:
            left_fact = lfacts[0]
            members = ((left_fact, MemberSide.FIRST_STAGE),) + tuple(
                (fact, MemberSide.SECOND_STAGE) for fact in rfacts
            )
            unit = _make_unit(
                run_id=run_id,
                boundary=boundary,
                composition=RelationshipComposition.ONE_TO_MANY,
                eligibility=UnitEligibility.ELIGIBLE,
                eligibility_basis="exact_key_present",
                members=members,
                scope_id=scope_id,
                id_factory=id_factory,
            )
            member_ids = tuple(member.canonical_record_id for member in unit.members)
            outcome = _outcome_for_unit(
                run_id=run_id,
                unit=unit,
                disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                reason_code=REASON_AMBIGUOUS,
                composition_member_ids=member_ids,
                facts_by_record_id=facts_by_record_id,
                id_factory=id_factory,
            )
            results.append(EngineUnitResult(unit=unit, outcome=outcome))
        elif len(rfacts) == 1:
            right_fact = rfacts[0]
            members = tuple((fact, MemberSide.FIRST_STAGE) for fact in lfacts) + (
                (right_fact, MemberSide.SECOND_STAGE),
            )
            unit = _make_unit(
                run_id=run_id,
                boundary=boundary,
                composition=RelationshipComposition.MANY_TO_ONE,
                eligibility=UnitEligibility.ELIGIBLE,
                eligibility_basis="exact_key_present",
                members=members,
                scope_id=scope_id,
                id_factory=id_factory,
            )
            member_ids = tuple(member.canonical_record_id for member in unit.members)
            outcome = _outcome_for_unit(
                run_id=run_id,
                unit=unit,
                disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                reason_code=REASON_AMBIGUOUS,
                composition_member_ids=member_ids,
                facts_by_record_id=facts_by_record_id,
                id_factory=id_factory,
            )
            results.append(EngineUnitResult(unit=unit, outcome=outcome))
        else:
            # N:M cannot be represented by one contract composition. Preserve
            # ambiguity for each first-stage record with all second-stage
            # candidates; never drop a candidate and never confirm.
            for left_fact in lfacts:
                members = ((left_fact, MemberSide.FIRST_STAGE),) + tuple(
                    (fact, MemberSide.SECOND_STAGE) for fact in rfacts
                )
                unit = _make_unit(
                    run_id=run_id,
                    boundary=boundary,
                    composition=RelationshipComposition.ONE_TO_MANY,
                    eligibility=UnitEligibility.ELIGIBLE,
                    eligibility_basis="exact_key_present",
                    members=members,
                    scope_id=scope_id,
                    id_factory=id_factory,
                )
                member_ids = tuple(member.canonical_record_id for member in unit.members)
                outcome = _outcome_for_unit(
                    run_id=run_id,
                    unit=unit,
                    disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                    reason_code=REASON_AMBIGUOUS,
                    composition_member_ids=member_ids,
                    facts_by_record_id=facts_by_record_id,
                    id_factory=id_factory,
                )
                results.append(EngineUnitResult(unit=unit, outcome=outcome))
    return results


def evaluate_matching_run(
    *,
    run_id: uuid.UUID,
    rule_set: MatchingRuleSet,
    facts: CanonicalRecordFacts,
    scope_by_file_id: Mapping[uuid.UUID, str],
    declared_boundaries: Sequence[ReconciliationBoundary],
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> EngineEvaluationResult:
    """Evaluate declared supported boundaries deterministically from canonical facts."""
    declared = tuple(declared_boundaries)
    for boundary in declared:
        if boundary is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
            raise ValueError("the Gateway Settlements ↔ Bank Transactions boundary is deferred")
        if boundary not in rule_set.supported_boundaries:
            raise ValueError(f"unsupported matching boundary: {boundary.value}")

    facts_by_record_id: dict[uuid.UUID, RecordFact] = {}
    for collection in (
        facts.orders,
        facts.payments,
        facts.settlement_batches,
        facts.settlement_lines,
    ):
        for fact in collection:
            facts_by_record_id[fact.canonical_record_id] = fact

    scope_results: dict[str, _PreparedScope] = {
        scope.scope_id: _PreparedScope(scope=scope) for scope in rule_set.scopes
    }

    def scope_for(fact: CanonicalFactBase) -> str | None:
        return scope_by_file_id.get(fact.source_file_id)

    # Exclude unbound facts deterministically and keep them preserved.
    for fact in sorted(facts_by_record_id.values(), key=_fact_sort_key):
        scope_id = scope_for(fact)
        if scope_id is None or scope_id not in scope_results:
            continue

    # Orders ↔ Payments preparation.
    if ReconciliationBoundary.ORDERS_TO_PAYMENTS in declared:
        rule = rule_set.orders_to_payments
        for fact in sorted(facts.orders, key=_fact_sort_key):
            scope_id = scope_for(fact)
            if scope_id is None or scope_id not in scope_results:
                continue
            prepared = scope_results[scope_id]
            status = _text(fact.order_status)
            reference = _text(fact.order_reference)
            if status in rule.order_eligible_statuses and reference is not None:
                if fact.currency != rule_set.currency:
                    prepared.excluded.append(
                        EngineExcludedRecord(
                            fact.canonical_record_id,
                            scope_id,
                            ExclusionReason.CURRENCY_OUT_OF_SCOPE,
                        )
                    )
                    continue
                prepared.left_eligible.append(fact)
            elif status in rule.order_ineligible_statuses:
                prepared.units.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                        fact=fact,
                        side=MemberSide.FIRST_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.INELIGIBLE,
                        eligibility_basis=ELIGIBILITY_ORDER_CANCELLED,
                        outcome_reason=None,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )
            else:
                prepared.units.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                        fact=fact,
                        side=MemberSide.FIRST_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.UNDETERMINED,
                        eligibility_basis=(
                            ELIGIBILITY_ORDER_UNKNOWN
                            if status not in rule.order_eligible_statuses
                            else ELIGIBILITY_MISSING_ORDER_REFERENCE
                        ),
                        outcome_reason=None,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )

        for fact in sorted(facts.payments, key=_fact_sort_key):
            scope_id = scope_for(fact)
            if scope_id is None or scope_id not in scope_results:
                continue
            prepared = scope_results[scope_id]
            if (
                fact.event_type != rule.payment_event_type
                or fact.event_status != rule.payment_event_status
            ):
                prepared.excluded.append(
                    EngineExcludedRecord(
                        fact.canonical_record_id,
                        scope_id,
                        ExclusionReason.NON_CAPTURE_PAYMENT,
                    )
                )
                continue
            if fact.currency != rule_set.currency:
                prepared.excluded.append(
                    EngineExcludedRecord(
                        fact.canonical_record_id,
                        scope_id,
                        ExclusionReason.CURRENCY_OUT_OF_SCOPE,
                    )
                )
                continue
            merchant_ref = _text(
                fact.merchant_order_reference if fact.merchant_order_reference_available else None
            )
            if merchant_ref is None:
                prepared.units.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                        fact=fact,
                        side=MemberSide.SECOND_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.UNDETERMINED,
                        eligibility_basis=ELIGIBILITY_MISSING_MERCHANT_REFERENCE,
                        outcome_reason=None,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )
            else:
                # Exact key is checked by the grouping helper.
                prepared.right_eligible.append(fact)

        for scope_id, prepared in sorted(scope_results.items()):
            if not prepared.left_eligible and not prepared.right_eligible:
                continue
            lefts = [
                (fact, _text(fact.order_reference))  # type: ignore[union-attr]
                for fact in prepared.left_eligible
            ]
            rights = [
                (
                    fact,
                    _text(
                        fact.merchant_order_reference
                        if fact.merchant_order_reference_available
                        else None
                    ),  # type: ignore[union-attr]
                )
                for fact in prepared.right_eligible
            ]
            prepared.units.extend(
                _evaluate_key_groups(
                    run_id=run_id,
                    boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                    scope_id=scope_id,
                    lefts=lefts,
                    rights=rights,
                    left_key_name="order_reference",
                    right_key_name="merchant_order_reference",
                    amount_of=lambda fact: (
                        fact.order_amount if isinstance(fact, OrderFact) else fact.event_amount
                    ),
                    currency_of=lambda fact: fact.currency,
                    rule_set=rule_set,
                    facts_by_record_id=facts_by_record_id,
                    id_factory=id_factory,
                )
            )
            prepared.left_eligible.clear()
            prepared.right_eligible.clear()

    # Payments ↔ Gateway Settlement Lines preparation.
    if ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS in declared:
        rule = rule_set.payments_to_gateway_settlements
        # A settlement_batch_id is not declared unique. Keep every batch state so
        # repeated identifiers are never silently overwritten by one record.
        batch_states: dict[tuple[str, str], list[ExclusionReason | None]] = defaultdict(list)
        for fact in sorted(facts.settlement_batches, key=_fact_sort_key):
            scope_id = scope_for(fact)
            if scope_id is None or scope_id not in scope_results:
                continue
            prepared = scope_results[scope_id]
            batch_reason: ExclusionReason | None = None
            if fact.currency != rule_set.currency:
                batch_reason = ExclusionReason.CURRENCY_OUT_OF_SCOPE
            elif rule.require_line_detail and not fact.line_detail_available:
                batch_reason = ExclusionReason.SETTLEMENT_BATCH_WITHOUT_LINE_DETAIL
            elif fact.documented_adjustment_amount != Decimal(
                "0.00"
            ) or fact.unexplained_residual_amount != Decimal("0.00"):
                batch_reason = ExclusionReason.SETTLEMENT_BATCH_ADJUSTMENT_OR_RESIDUAL
            batch_states[(scope_id, fact.settlement_batch_id)].append(batch_reason)
            if batch_reason is not None:
                prepared.excluded.append(
                    EngineExcludedRecord(fact.canonical_record_id, scope_id, batch_reason)
                )

        # Payments are prepared for this boundary separately from Orders ↔ Payments.
        payments_for_settlement: dict[str, list[PaymentFact]] = defaultdict(list)
        for fact in sorted(facts.payments, key=_fact_sort_key):
            scope_id = scope_for(fact)
            if scope_id is None or scope_id not in scope_results:
                continue
            prepared = scope_results[scope_id]
            if (
                fact.event_type != rule.payment_event_type
                or fact.event_status != rule.payment_event_status
            ):
                # Avoid duplicate exclusion counts when both boundaries are active.
                if ReconciliationBoundary.ORDERS_TO_PAYMENTS not in declared:
                    prepared.excluded.append(
                        EngineExcludedRecord(
                            fact.canonical_record_id,
                            scope_id,
                            ExclusionReason.NON_CAPTURE_PAYMENT,
                        )
                    )
                continue
            if fact.currency != rule_set.currency:
                if ReconciliationBoundary.ORDERS_TO_PAYMENTS not in declared:
                    prepared.excluded.append(
                        EngineExcludedRecord(
                            fact.canonical_record_id,
                            scope_id,
                            ExclusionReason.CURRENCY_OUT_OF_SCOPE,
                        )
                    )
                continue
            gateway_ref = _text(fact.gateway_reference)
            if gateway_ref is None:
                prepared.units.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
                        fact=fact,
                        side=MemberSide.FIRST_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.UNDETERMINED,
                        eligibility_basis=ELIGIBILITY_MISSING_GATEWAY_REFERENCE,
                        outcome_reason=None,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )
            else:
                payments_for_settlement[scope_id].append(fact)

        for fact in sorted(facts.settlement_lines, key=_fact_sort_key):
            scope_id = scope_for(fact)
            if scope_id is None or scope_id not in scope_results:
                continue
            prepared = scope_results[scope_id]
            if fact.line_type != rule.line_type:
                prepared.excluded.append(
                    EngineExcludedRecord(
                        fact.canonical_record_id,
                        scope_id,
                        ExclusionReason.NON_CAPTURE_SETTLEMENT_LINE,
                    )
                )
                continue
            if fact.currency != rule_set.currency:
                prepared.excluded.append(
                    EngineExcludedRecord(
                        fact.canonical_record_id,
                        scope_id,
                        ExclusionReason.CURRENCY_OUT_OF_SCOPE,
                    )
                )
                continue
            states = batch_states.get((scope_id, fact.settlement_batch_id))
            if not states or any(state is not None for state in states):
                # The batch is missing, out of scope, or repeated with at least
                # one out-of-scope occurrence. Never pick one batch arbitrarily.
                prepared.excluded.append(
                    EngineExcludedRecord(
                        fact.canonical_record_id,
                        scope_id,
                        ExclusionReason.UNSETTLED_BATCH_LINE,
                    )
                )
                continue
            if _text(fact.gateway_reference) is None:
                prepared.units.append(
                    _one_sided_unit_and_outcome(
                        run_id=run_id,
                        boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
                        fact=fact,
                        side=MemberSide.SECOND_STAGE,
                        scope_id=scope_id,
                        eligibility=UnitEligibility.UNDETERMINED,
                        eligibility_basis=ELIGIBILITY_MISSING_GATEWAY_REFERENCE,
                        outcome_reason=None,
                        facts_by_record_id=facts_by_record_id,
                        id_factory=id_factory,
                    )
                )
            else:
                prepared.right_eligible.append(fact)

        # The batches excluded above count as one excluded record each; lines
        # whose batch is out of scope are excluded separately and not evaluated.
        for scope_id, prepared in sorted(scope_results.items()):
            payments = payments_for_settlement.get(scope_id, [])
            if not payments and not prepared.right_eligible:
                continue
            lefts = [(fact, _text(fact.gateway_reference)) for fact in payments]
            rights = [
                (fact, _text(fact.gateway_reference))  # type: ignore[union-attr]
                for fact in prepared.right_eligible
            ]
            prepared.units.extend(
                _evaluate_key_groups(
                    run_id=run_id,
                    boundary=ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
                    scope_id=scope_id,
                    lefts=lefts,
                    rights=rights,
                    left_key_name="gateway_reference",
                    right_key_name="gateway_reference",
                    amount_of=lambda fact: (
                        fact.event_amount if isinstance(fact, PaymentFact) else fact.line_amount
                    ),
                    currency_of=lambda fact: fact.currency,
                    rule_set=rule_set,
                    facts_by_record_id=facts_by_record_id,
                    id_factory=id_factory,
                )
            )
            prepared.right_eligible.clear()

    # Flatten deterministically by scope order, then boundary order, then unit id.
    unit_results: list[EngineUnitResult] = []
    excluded_records: list[EngineExcludedRecord] = []
    boundary_order = {
        ReconciliationBoundary.ORDERS_TO_PAYMENTS: 0,
        ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: 1,
    }
    for scope in rule_set.scopes:
        prepared = scope_results[scope.scope_id]
        prepared.units.sort(
            key=lambda result: (
                boundary_order[result.unit.boundary],
                tuple(
                    (str(member.canonical_record_id), member.side.value)
                    for member in result.unit.members
                ),
                result.unit.eligibility.value,
                result.unit.eligibility_basis or "",
            )
        )
        unit_results.extend(prepared.units)
        excluded_records.extend(
            sorted(
                prepared.excluded,
                key=lambda excluded: (
                    str(excluded.canonical_record_id),
                    excluded.reason.value,
                ),
            )
        )

    # Add excluded records from snapshot files that have no scope binding only
    # once, using a deterministic reason. Callers normally reject unbound files
    # before evaluation; this is a defensive fallback.
    bound_file_ids = set(scope_by_file_id)
    for fact in sorted(facts_by_record_id.values(), key=_fact_sort_key):
        if fact.source_file_id not in bound_file_ids:
            excluded_records.append(
                EngineExcludedRecord(
                    canonical_record_id=fact.canonical_record_id,
                    scope_id="",
                    reason=ExclusionReason.OUT_OF_SCOPE_FILE,
                )
            )

    return EngineEvaluationResult(
        run_id=run_id,
        unit_results=tuple(unit_results),
        excluded_records=tuple(excluded_records),
        scope_ids=tuple(scope.scope_id for scope in rule_set.scopes),
    )


__all__ = [
    "CanonicalFactBase",
    "CanonicalRecordFacts",
    "ELIGIBILITY_MISSING_MERCHANT_REFERENCE",
    "EngineEvaluationResult",
    "EngineEvidenceMarker",
    "EngineEvidenceRef",
    "EngineExcludedRecord",
    "EngineOutcome",
    "EngineUnit",
    "EngineUnitMember",
    "EngineUnitResult",
    "OrderFact",
    "PaymentFact",
    "REASON_AMBIGUOUS",
    "REASON_AMOUNT_OUTSIDE_TOLERANCE",
    "REASON_BATCH_LINE_DETAIL_UNAVAILABLE",
    "REASON_CONFIRMED",
    "REASON_CURRENCY_MISMATCH",
    "REASON_NO_COUNTERPART",
    "SettlementBatchFact",
    "SettlementLineFact",
    "evaluate_matching_run",
]
