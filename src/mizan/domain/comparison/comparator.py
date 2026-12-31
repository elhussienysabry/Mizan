"""Pure deterministic comparison of two recorded matching runs.

The comparator reads pure run snapshots only. It never writes a run, outcome,
composition, condition, or evidence packet. It pairs outcomes only by the
declared anchor identity, reports unidentifiable, colliding, anchor-side
mismatched, and provenance-mismatched outcomes as uncompared groups, and keeps
matching-outcome differences separate from financial-condition observations.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from collections import defaultdict
from dataclasses import dataclass, field

from mizan.domain.comparison.contracts import (
    BoundaryIdentityDeclaration,
    BoundarySummary,
    ComparabilityState,
    ComparableOutcome,
    ComparisonContractError,
    ComparisonInput,
    ComparisonItem,
    ComparisonItemKind,
    ComparisonLimitation,
    ComparisonRunSnapshot,
    ComparisonTechnicalCondition,
    CompletionState,
    ConditionComparisonStatus,
    ConditionSnapshot,
    EvidenceAvailability,
    ExcludedBoundary,
    FinancialConditionComparison,
    IdentityState,
    InconsistencyStatus,
    LimitationCode,
    OutcomeClassification,
    PairingResult,
    PeriodContextState,
    PeriodContextSummary,
    RefusalCondition,
    RunComparisonResult,
    UncomparedGroup,
    UncomparedGroupKind,
    boundary_sort_key,
    composition_payload,
    condition_payload,
    encode_identity_key,
)
from mizan.domain.discrepancy.contracts import FinancialConditionCategory
from mizan.domain.matching.contracts import (
    MemberSide,
    ReconciliationBoundary,
    UnitEligibility,
)

_ALL_CLASSIFICATIONS = tuple(OutcomeClassification)
_ALL_CONDITION_STATUSES = tuple(ConditionComparisonStatus)


def _sorted_boundaries(
    boundaries: tuple[ReconciliationBoundary, ...],
) -> tuple[ReconciliationBoundary, ...]:
    return tuple(sorted(set(boundaries), key=boundary_sort_key))


def compute_input_identity(
    *,
    baseline_run_id: uuid.UUID,
    target_run_id: uuid.UUID,
    requested_boundaries: tuple[ReconciliationBoundary, ...],
    baseline_identity_definition_ref: str | None,
    target_identity_definition_ref: str | None,
    baseline_snapshot_id: uuid.UUID | None,
    target_snapshot_id: uuid.UUID | None,
    baseline_rule_version_id: uuid.UUID | None,
    target_rule_version_id: uuid.UUID | None,
) -> str:
    """Return the deterministic immutable comparison input identity."""
    payload = {
        "baseline_identity_definition_ref": baseline_identity_definition_ref,
        "baseline_rule_version_id": (
            str(baseline_rule_version_id) if baseline_rule_version_id is not None else None
        ),
        "baseline_run_id": str(baseline_run_id),
        "baseline_snapshot_id": (
            str(baseline_snapshot_id) if baseline_snapshot_id is not None else None
        ),
        "target_identity_definition_ref": target_identity_definition_ref,
        "target_rule_version_id": (
            str(target_rule_version_id) if target_rule_version_id is not None else None
        ),
        "target_run_id": str(target_run_id),
        "target_snapshot_id": str(target_snapshot_id) if target_snapshot_id is not None else None,
        "declared_boundary_scope": sorted(boundary.value for boundary in requested_boundaries),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _fingerprint_payload(run: ComparisonRunSnapshot) -> dict[str, object]:
    def member_payload(member: object) -> dict[str, object]:
        return {
            "canonical_record_id": str(member.canonical_record_id),  # type: ignore[attr-defined]
            "canonical_record_type": member.canonical_record_type,  # type: ignore[attr-defined]
            "side": member.side.value,  # type: ignore[attr-defined]
            "references": [
                [name, value]
                for name, value in sorted(member.references)  # type: ignore[attr-defined]
            ],
            "positional_reference": member.positional_reference,  # type: ignore[attr-defined]
        }

    return {
        "run_id": str(run.run_id),
        "snapshot_id": str(run.snapshot_id),
        "rule_version_id": str(run.rule_version_id),
        "run_status": run.run_status,
        "finalized_at": run.finalized_at.isoformat() if run.finalized_at is not None else None,
        "declared_boundaries": [boundary.value for boundary in run.declared_boundaries],
        "period_context": run.period_context,
        "identity_definition": (
            run.identity_definition.to_payload() if run.identity_definition is not None else None
        ),
        "boundary_evaluations": [
            {
                "boundary": evaluation.boundary.value,
                "complete": evaluation.complete,
                "reason": evaluation.reason,
            }
            for evaluation in sorted(
                run.boundary_evaluations, key=lambda item: boundary_sort_key(item.boundary)
            )
        ],
        "outcomes": [
            {
                "boundary_outcome_id": str(outcome.boundary_outcome_id),
                "comparison_unit_id": str(outcome.comparison_unit_id),
                "boundary": outcome.boundary.value,
                "composition": outcome.composition.value,
                "eligibility": outcome.eligibility.value,
                "disposition": outcome.disposition.value,
                "disposition_provenance": outcome.disposition_provenance.value,
                "reason_code": outcome.reason_code,
                "unresolved_marker": outcome.unresolved_marker,
                "evidence_packet_id": (
                    str(outcome.evidence_packet_id)
                    if outcome.evidence_packet_id is not None
                    else None
                ),
                "evidence_available": outcome.evidence_available,
                "recorded_anchor_side": (
                    outcome.recorded_anchor_side.value
                    if outcome.recorded_anchor_side is not None
                    else None
                ),
                "recorded_anchor_reference": outcome.recorded_anchor_reference,
                "members": [
                    member_payload(member)
                    for member in sorted(
                        outcome.members,
                        key=lambda item: (
                            item.side.value,
                            item.canonical_record_type,
                            str(item.canonical_record_id),
                        ),
                    )
                ],
                "conditions": [
                    condition_payload(condition)
                    for condition in sorted(
                        outcome.conditions, key=lambda item: str(item.condition_id)
                    )
                ],
            }
            for outcome in sorted(run.outcomes, key=lambda item: str(item.boundary_outcome_id))
        ],
    }


def compute_run_content_fingerprint(run: ComparisonRunSnapshot) -> str:
    """Return a deterministic digest of one recorded run snapshot's content."""
    encoded = json.dumps(
        _fingerprint_payload(run),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        default=str,
    )
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _period_summary(
    baseline: ComparisonRunSnapshot | None,
    target: ComparisonRunSnapshot | None,
) -> PeriodContextSummary:
    baseline_period = baseline.period_context if baseline is not None else None
    target_period = target.period_context if target is not None else None
    if baseline_period is None or target_period is None:
        state = PeriodContextState.UNAVAILABLE
    elif baseline_period == target_period:
        state = PeriodContextState.SHARED
    else:
        state = PeriodContextState.MISMATCH
    return PeriodContextSummary(
        state=state,
        baseline=baseline_period,
        target=target_period,
    )


def _base_metadata(
    comparison_input: ComparisonInput,
    period: PeriodContextSummary,
) -> dict[str, object]:
    baseline = comparison_input.baseline_run
    target = comparison_input.target_run
    requested = _sorted_boundaries(comparison_input.requested_boundaries)
    return {
        "comparison_id": None,
        "attempt_number": None,
        "initiation_origin": comparison_input.initiation_origin,
        "created_at": None,
        "input_identity": compute_input_identity(
            baseline_run_id=comparison_input.baseline_run_id,
            target_run_id=comparison_input.target_run_id,
            requested_boundaries=requested,
            baseline_identity_definition_ref=(
                baseline.identity_definition_ref if baseline is not None else None
            ),
            target_identity_definition_ref=(
                target.identity_definition_ref if target is not None else None
            ),
            baseline_snapshot_id=baseline.snapshot_id if baseline is not None else None,
            target_snapshot_id=target.snapshot_id if target is not None else None,
            baseline_rule_version_id=(baseline.rule_version_id if baseline is not None else None),
            target_rule_version_id=target.rule_version_id if target is not None else None,
        ),
        "baseline_run_id": comparison_input.baseline_run_id,
        "target_run_id": comparison_input.target_run_id,
        "baseline_snapshot_id": baseline.snapshot_id if baseline is not None else None,
        "target_snapshot_id": target.snapshot_id if target is not None else None,
        "baseline_rule_version_id": baseline.rule_version_id if baseline is not None else None,
        "target_rule_version_id": target.rule_version_id if target is not None else None,
        "baseline_identity_definition_ref": (
            baseline.identity_definition_ref if baseline is not None else None
        ),
        "target_identity_definition_ref": (
            target.identity_definition_ref if target is not None else None
        ),
        "requested_boundary_scope": requested,
        "period_context": period,
        "baseline_content_fingerprint": (
            compute_run_content_fingerprint(baseline) if baseline is not None else None
        ),
        "target_content_fingerprint": (
            compute_run_content_fingerprint(target) if target is not None else None
        ),
    }


def build_refusal_result(
    comparison_input: ComparisonInput,
    condition: RefusalCondition,
    detail: dict[str, object],
) -> RunComparisonResult:
    """Build a deterministic refusal result without evaluating any outcome."""
    period = _period_summary(comparison_input.baseline_run, comparison_input.target_run)
    metadata = _base_metadata(comparison_input, period)
    requested = metadata["requested_boundary_scope"]
    assert isinstance(requested, tuple)
    return RunComparisonResult(
        **metadata,  # type: ignore[arg-type]
        evaluated_boundary_scope=(),
        excluded_boundaries=(),
        comparability_state=ComparabilityState.NOT_COMPARABLE,
        completion_state=CompletionState.REFUSED,
        inconsistency_status=InconsistencyStatus.UNDETERMINED,
        refusal_condition=condition,
        refusal_detail=detail,
        limitations=(),
        items=(),
        uncompared_groups=(),
        condition_comparisons=(),
        boundary_summaries=(),
        outcome_coverage={
            "complete": False,
            "reason": "refused",
            "requested_boundaries": [boundary.value for boundary in requested],
            "evaluated_boundaries": [],
        },
        evidence_coverage={
            "complete": False,
            "referenced_packets": 0,
            "available_packets": 0,
            "unavailable_packets": 0,
            "absent_sides": 0,
        },
    )


def build_failed_result(
    comparison_input: ComparisonInput,
    *,
    error_message: str,
    partial_items: tuple[ComparisonItem, ...] = (),
) -> RunComparisonResult:
    """Build a failed result with diagnostic partial items and no classifications."""
    period = _period_summary(comparison_input.baseline_run, comparison_input.target_run)
    metadata = _base_metadata(comparison_input, period)
    baseline = comparison_input.baseline_run
    target = comparison_input.target_run
    if (
        baseline is not None
        and target is not None
        and baseline.identity_definition_ref is not None
        and baseline.identity_definition_ref == target.identity_definition_ref
    ):
        comparability_state = (
            ComparabilityState.IDENTICAL_CONDITION
            if baseline.snapshot_id == target.snapshot_id
            and baseline.rule_version_id == target.rule_version_id
            else ComparabilityState.DIFFERENT_DECLARED_CONDITION
        )
    else:
        comparability_state = ComparabilityState.NOT_COMPARABLE
    diagnostic_items = make_diagnostic_partial_items(None, partial_items)
    return RunComparisonResult(
        **metadata,  # type: ignore[arg-type]
        evaluated_boundary_scope=(),
        excluded_boundaries=(),
        comparability_state=comparability_state,
        completion_state=CompletionState.FAILED,
        inconsistency_status=InconsistencyStatus.UNDETERMINED,
        refusal_condition=None,
        refusal_detail={},
        limitations=(),
        items=(),
        uncompared_groups=(),
        condition_comparisons=(),
        boundary_summaries=(),
        outcome_coverage={
            "complete": False,
            "reason": "failed",
            "error": error_message,
            "requested_boundaries": [
                boundary.value
                for boundary in metadata["requested_boundary_scope"]  # type: ignore[union-attr]
            ],
            "evaluated_boundaries": [],
        },
        evidence_coverage={
            "complete": False,
            "referenced_packets": 0,
            "available_packets": 0,
            "unavailable_packets": 0,
            "absent_sides": 0,
        },
        diagnostic_partial_items=diagnostic_items,
    )


@dataclass(frozen=True)
class _ResolvedIdentity:
    boundary: ReconciliationBoundary
    anchor_side: MemberSide
    anchor_reference: str
    identity_key: str
    outcome: ComparableOutcome


@dataclass
class _BoundaryResolution:
    resolved: dict[str, _ResolvedIdentity] = field(default_factory=dict)
    unidentifiable: list[tuple[ComparableOutcome, MemberSide, str]] = field(default_factory=list)
    collisions: list[tuple[str, MemberSide, str, tuple[ComparableOutcome, ...]]] = field(
        default_factory=list
    )


def _resolve_boundary_identities(
    run: ComparisonRunSnapshot,
    boundary: ReconciliationBoundary,
    declaration: BoundaryIdentityDeclaration,
) -> _BoundaryResolution:
    resolution = _BoundaryResolution()
    candidates: dict[str, list[tuple[ComparableOutcome, MemberSide, str]]] = defaultdict(list)
    for outcome in sorted(
        (item for item in run.outcomes if item.boundary is boundary),
        key=lambda item: str(item.boundary_outcome_id),
    ):
        if outcome.eligibility is not UnitEligibility.ELIGIBLE:
            raise ComparisonContractError(
                "a boundary outcome must belong to an Eligible comparison unit"
            )
        if outcome.recorded_anchor_side is not None:
            anchor_side = outcome.recorded_anchor_side
            reference = outcome.recorded_anchor_reference
            if reference is None or not reference.strip():
                resolution.unidentifiable.append(
                    (outcome, anchor_side, "anchor_reference_unavailable")
                )
                continue
            key = encode_identity_key(boundary, anchor_side, reference)
            candidates[key].append((outcome, anchor_side, reference))
            continue
        anchor_members = [
            member
            for member in outcome.members
            if member.side is declaration.anchor_side
            and member.canonical_record_type == declaration.anchor_member_role
        ]
        if len(anchor_members) != 1:
            resolution.unidentifiable.append(
                (outcome, declaration.anchor_side, "anchor_not_selectable")
            )
            continue
        anchor = anchor_members[0]
        if declaration.anchor_reference_category.value == "positional_discriminator":
            reference = anchor.positional_reference
        else:
            assert declaration.anchor_reference_field is not None
            reference = anchor.reference(declaration.anchor_reference_field)
        if reference is None or not reference.strip():
            resolution.unidentifiable.append(
                (outcome, declaration.anchor_side, "anchor_reference_unavailable")
            )
            continue
        key = encode_identity_key(boundary, declaration.anchor_side, reference)
        candidates[key].append((outcome, declaration.anchor_side, reference))

    for key in sorted(candidates):
        entries = candidates[key]
        if len(entries) > 1:
            outcomes = tuple(item[0] for item in entries)
            resolution.collisions.append((key, entries[0][1], entries[0][2], outcomes))
        else:
            outcome, side, reference = entries[0]
            resolution.resolved[key] = _ResolvedIdentity(
                boundary=boundary,
                anchor_side=side,
                anchor_reference=reference,
                identity_key=key,
                outcome=outcome,
            )
    resolution.unidentifiable.sort(key=lambda item: (str(item[0].boundary_outcome_id), item[2]))
    resolution.collisions.sort(key=lambda item: item[0])
    return resolution


def _is_unidentifiable_issue(resolution: _BoundaryResolution) -> bool:
    return bool(resolution.unidentifiable or resolution.collisions)


def _outcome_signature(outcome: ComparableOutcome) -> dict[str, object]:
    return {
        "outcome_id": str(outcome.boundary_outcome_id),
        "unit_id": str(outcome.comparison_unit_id),
        "disposition": outcome.disposition.value,
        "disposition_provenance": outcome.disposition_provenance.value,
        "reason_code": outcome.reason_code,
        "unresolved_marker": outcome.unresolved_marker,
    }


def _unidentifiable_reason(
    reason_code: str,
) -> str:
    if reason_code == "anchor_not_selectable":
        return "Anchor Not Selectable"
    if reason_code == "anchor_reference_unavailable":
        return "Anchor Reference Unavailable"
    return reason_code


def _composition_differences(
    baseline: ComparableOutcome,
    target: ComparableOutcome,
) -> list[dict[str, object]]:
    differences: list[dict[str, object]] = []
    if baseline.composition is not target.composition:
        differences.append(
            {
                "attribute": "composition_arity",
                "baseline": baseline.composition.value,
                "target": target.composition.value,
            }
        )
    baseline_members = sorted(
        (str(member.canonical_record_id), member.side.value, member.canonical_record_type)
        for member in baseline.members
    )
    target_members = sorted(
        (str(member.canonical_record_id), member.side.value, member.canonical_record_type)
        for member in target.members
    )
    if baseline_members != target_members:
        differences.append(
            {
                "attribute": "composition_members",
                "baseline": [
                    {"canonical_record_id": item[0], "side": item[1], "type": item[2]}
                    for item in baseline_members
                ],
                "target": [
                    {"canonical_record_id": item[0], "side": item[1], "type": item[2]}
                    for item in target_members
                ],
            }
        )
    return differences


def _classify_paired(
    baseline: ComparableOutcome,
    target: ComparableOutcome,
) -> tuple[OutcomeClassification, list[dict[str, object]]]:
    differences: list[dict[str, object]] = []
    if baseline.disposition is not target.disposition:
        differences.append(
            {
                "attribute": "disposition",
                "baseline": baseline.disposition.value,
                "target": target.disposition.value,
            }
        )
    if baseline.reason_code != target.reason_code:
        differences.append(
            {
                "attribute": "reason_code",
                "baseline": baseline.reason_code,
                "target": target.reason_code,
            }
        )
    if baseline.unresolved_marker != target.unresolved_marker:
        differences.append(
            {
                "attribute": "unresolved_marker",
                "baseline": baseline.unresolved_marker,
                "target": target.unresolved_marker,
            }
        )
    composition_differences = _composition_differences(baseline, target)
    differences.extend(composition_differences)
    if (
        baseline.disposition is not target.disposition
        or baseline.reason_code != target.reason_code
        or baseline.unresolved_marker != target.unresolved_marker
    ):
        return OutcomeClassification.CHANGED, differences
    if composition_differences:
        return OutcomeClassification.REGROUPED, differences
    return OutcomeClassification.UNCHANGED, differences


def _comparison_item(
    *,
    boundary: ReconciliationBoundary,
    identity: _ResolvedIdentity,
    pairing: PairingResult,
    classification: OutcomeClassification,
    baseline: ComparableOutcome | None,
    target: ComparableOutcome | None,
    difference_detail: list[dict[str, object]],
) -> ComparisonItem:
    return ComparisonItem(
        boundary=boundary,
        identity_key=identity.identity_key,
        anchor_side=identity.anchor_side,
        anchor_reference=identity.anchor_reference,
        identity_state=IdentityState.RESOLVED,
        pairing_result=pairing,
        classification=classification,
        baseline_outcome_id=(baseline.boundary_outcome_id if baseline is not None else None),
        target_outcome_id=target.boundary_outcome_id if target is not None else None,
        baseline_disposition=baseline.disposition if baseline is not None else None,
        target_disposition=target.disposition if target is not None else None,
        baseline_provenance=(baseline.disposition_provenance if baseline is not None else None),
        target_provenance=(target.disposition_provenance if target is not None else None),
        baseline_composition=composition_payload(baseline) if baseline is not None else None,
        target_composition=composition_payload(target) if target is not None else None,
        difference_detail=tuple(difference_detail),
        baseline_evidence_packet_id=(baseline.evidence_packet_id if baseline is not None else None),
        target_evidence_packet_id=(target.evidence_packet_id if target is not None else None),
        baseline_evidence_availability=(
            (
                EvidenceAvailability.AVAILABLE
                if baseline.evidence_available
                else EvidenceAvailability.UNAVAILABLE
            )
            if baseline is not None
            else EvidenceAvailability.ABSENT
        ),
        target_evidence_availability=(
            (
                EvidenceAvailability.AVAILABLE
                if target.evidence_available
                else EvidenceAvailability.UNAVAILABLE
            )
            if target is not None
            else EvidenceAvailability.ABSENT
        ),
        baseline_reason_code=baseline.reason_code if baseline is not None else None,
        baseline_unresolved_marker=(baseline.unresolved_marker if baseline is not None else None),
        target_reason_code=target.reason_code if target is not None else None,
        target_unresolved_marker=(target.unresolved_marker if target is not None else None),
    )


def _condition_groups(
    outcome: ComparableOutcome | None,
) -> dict[FinancialConditionCategory, tuple[ConditionSnapshot, ...]]:
    grouped: dict[FinancialConditionCategory, list[ConditionSnapshot]] = defaultdict(list)
    if outcome is not None:
        for condition in outcome.conditions:
            grouped[condition.category].append(condition)
    return {
        category: tuple(sorted(items, key=lambda item: str(item.condition_id)))
        for category, items in grouped.items()
    }


def _condition_differences(
    baseline_conditions: tuple[ConditionSnapshot, ...],
    target_conditions: tuple[ConditionSnapshot, ...],
) -> list[dict[str, object]]:
    differences: list[dict[str, object]] = []
    if [item.comparable_key() for item in baseline_conditions] != [
        item.comparable_key() for item in target_conditions
    ]:
        differences.append(
            {
                "attribute": "financial_condition",
                "baseline": [condition_payload(item) for item in baseline_conditions],
                "target": [condition_payload(item) for item in target_conditions],
            }
        )
    return differences


def _condition_comparisons_for_outcomes(
    *,
    boundary: ReconciliationBoundary,
    identity: _ResolvedIdentity,
    baseline: ComparableOutcome | None,
    target: ComparableOutcome | None,
    forced_unreliable_reason: str | None = None,
    baseline_key: str | None = None,
    target_key: str | None = None,
) -> list[FinancialConditionComparison]:
    baseline_groups = _condition_groups(baseline)
    target_groups = _condition_groups(target)
    categories = sorted(set(baseline_groups) | set(target_groups), key=lambda item: item.value)
    rows: list[FinancialConditionComparison] = []
    for category in categories:
        baseline_conditions = baseline_groups.get(category, ())
        target_conditions = target_groups.get(category, ())
        reason_code: str | None = forced_unreliable_reason
        difference_detail: tuple[dict[str, object], ...] = ()
        if forced_unreliable_reason is not None:
            status = ConditionComparisonStatus.UNRELIABLE
        elif baseline_conditions and target_conditions:
            if [item.comparable_key() for item in baseline_conditions] == [
                item.comparable_key() for item in target_conditions
            ] and baseline_key == target_key:
                status = ConditionComparisonStatus.UNCHANGED
            else:
                status = ConditionComparisonStatus.CHANGED
                difference_detail = tuple(
                    _condition_differences(baseline_conditions, target_conditions)
                )
        elif target_conditions:
            status = ConditionComparisonStatus.NEWLY_OBSERVED
        else:
            status = ConditionComparisonStatus.NO_LONGER_OBSERVED
        rows.append(
            FinancialConditionComparison(
                boundary=boundary,
                identity_key=identity.identity_key,
                anchor_side=identity.anchor_side,
                anchor_reference=identity.anchor_reference,
                category=category,
                status=status,
                reason_code=reason_code,
                baseline_outcome_id=(
                    baseline.boundary_outcome_id if baseline is not None else None
                ),
                target_outcome_id=(target.boundary_outcome_id if target is not None else None),
                baseline_conditions=baseline_conditions,
                target_conditions=target_conditions,
                difference_detail=difference_detail,
            )
        )
    return rows


def _empty_classification_counts() -> dict[str, int]:
    return {classification.value: 0 for classification in _ALL_CLASSIFICATIONS}


def _empty_condition_counts() -> dict[str, int]:
    return {status.value: 0 for status in _ALL_CONDITION_STATUSES}


def compare_runs(comparison_input: ComparisonInput) -> RunComparisonResult:
    """Compare two pure run snapshots without mutating any source record."""
    if not isinstance(comparison_input, ComparisonInput):
        raise ComparisonContractError("comparison input must be a ComparisonInput")

    baseline = comparison_input.baseline_run
    target = comparison_input.target_run
    requested = _sorted_boundaries(comparison_input.requested_boundaries)
    period = _period_summary(baseline, target)

    if baseline is None or target is None:
        missing = []
        if baseline is None:
            missing.append(str(comparison_input.baseline_run_id))
        if target is None:
            missing.append(str(comparison_input.target_run_id))
        return build_refusal_result(
            comparison_input,
            RefusalCondition.RUN_UNAVAILABLE,
            {"missing_run_ids": missing},
        )

    if baseline.run_id == target.run_id:
        return build_refusal_result(
            comparison_input,
            RefusalCondition.RUN_UNAVAILABLE,
            {
                "reason": "baseline and target must be distinct runs",
                "baseline_run_id": str(comparison_input.baseline_run_id),
                "target_run_id": str(comparison_input.target_run_id),
            },
        )

    if not baseline.terminal or not target.terminal:
        runs = []
        for role, run in (("baseline", baseline), ("target", target)):
            if not run.terminal:
                runs.append(
                    {
                        "role": role,
                        "run_id": str(run.run_id),
                        "run_status": run.run_status,
                        "finalized_at": (
                            run.finalized_at.isoformat() if run.finalized_at is not None else None
                        ),
                    }
                )
        return build_refusal_result(
            comparison_input,
            RefusalCondition.RUN_NOT_TERMINAL,
            {"runs": runs},
        )

    if not requested:
        return build_refusal_result(
            comparison_input,
            RefusalCondition.SCOPE_UNDECLARED,
            {"requested_boundary_scope": []},
        )

    scope_problems: dict[str, object] = {}
    for boundary in requested:
        baseline_declares = boundary in baseline.declared_boundaries
        target_declares = boundary in target.declared_boundaries
        if not baseline_declares or not target_declares:
            scope_problems[boundary.value] = {
                "baseline_declares": baseline_declares,
                "target_declares": target_declares,
            }
    if scope_problems:
        return build_refusal_result(
            comparison_input,
            RefusalCondition.SCOPE_OUTSIDE_RUN_DECLARATION,
            {"boundaries": scope_problems},
        )

    if baseline.identity_definition is None or target.identity_definition is None:
        missing_declarations: list[str] = []
        if baseline.identity_definition is None:
            missing_declarations.append("baseline")
        if target.identity_definition is None:
            missing_declarations.append("target")
        return build_refusal_result(
            comparison_input,
            RefusalCondition.IDENTITY_DEFINITION_MISSING,
            {
                "runs_without_identity_definition": missing_declarations,
                "baseline_identity_definition_ref": baseline.identity_definition_ref,
                "target_identity_definition_ref": target.identity_definition_ref,
            },
        )

    baseline_definition = baseline.identity_definition
    target_definition = target.identity_definition
    missing_boundary_rules: dict[str, object] = {}
    for boundary in requested:
        missing: list[str] = []
        if baseline_definition.for_boundary(boundary) is None:
            missing.append("baseline")
        if target_definition.for_boundary(boundary) is None:
            missing.append("target")
        if missing:
            missing_boundary_rules[boundary.value] = missing
    if missing_boundary_rules:
        return build_refusal_result(
            comparison_input,
            RefusalCondition.IDENTITY_DEFINITION_MISSING,
            {
                "missing_boundary_rules": missing_boundary_rules,
                "baseline_identity_definition_ref": baseline_definition.identity_definition_ref,
                "target_identity_definition_ref": target_definition.identity_definition_ref,
            },
        )

    if (
        baseline_definition.identity_definition_ref != target_definition.identity_definition_ref
        or baseline_definition.to_payload() != target_definition.to_payload()
    ):
        return build_refusal_result(
            comparison_input,
            RefusalCondition.IDENTITY_DEFINITION_MISMATCH,
            {
                "baseline_identity_definition_ref": baseline_definition.identity_definition_ref,
                "target_identity_definition_ref": target_definition.identity_definition_ref,
                "q1_pending": True,
                "declared_mapping_applied": False,
            },
        )

    identity_definition = baseline_definition
    metadata = _base_metadata(comparison_input, period)
    limitations: list[ComparisonLimitation] = []
    excluded_boundaries: list[ExcludedBoundary] = []
    items: list[ComparisonItem] = []
    uncompared_groups: list[UncomparedGroup] = []
    condition_comparisons: list[FinancialConditionComparison] = []
    boundary_summaries: list[BoundarySummary] = []
    evaluated_boundaries: list[ReconciliationBoundary] = []

    if period.state is PeriodContextState.MISMATCH:
        limitations.append(
            ComparisonLimitation(
                code=LimitationCode.PERIOD_CONTEXT_MISMATCH,
                message=(
                    "baseline and target period context differ; both are recorded and "
                    "no cutoff or in-flight policy is applied"
                ),
                details={
                    "baseline": period.baseline,
                    "target": period.target,
                    "baseline_period_context": period.baseline,
                    "target_period_context": period.target,
                },
            )
        )
    elif period.state is PeriodContextState.UNAVAILABLE:
        limitations.append(
            ComparisonLimitation(
                code=LimitationCode.PERIOD_CONTEXT_UNAVAILABLE,
                message=("period context is absent on one or both runs; no period is inferred"),
                details={
                    "baseline_period_context": period.baseline,
                    "target_period_context": period.target,
                },
            )
        )

    def add_unidentifiable_groups(
        *,
        boundary: ReconciliationBoundary,
        resolution: _BoundaryResolution,
        side_label: str,
    ) -> tuple[int, int]:
        unidentifiable_count = 0
        collision_count = 0
        for outcome, anchor_side, reason_code in resolution.unidentifiable:
            unidentifiable_count += 1
            group_kind = (
                UncomparedGroupKind.UNIDENTIFIABLE_BASELINE
                if side_label == "baseline"
                else UncomparedGroupKind.UNIDENTIFIABLE_TARGET
            )
            uncompared_groups.append(
                UncomparedGroup(
                    group_kind=group_kind,
                    boundary=boundary,
                    anchor_side=anchor_side,
                    anchor_reference=None,
                    identity_key=None,
                    identity_state=IdentityState.UNIDENTIFIABLE,
                    reason_code=reason_code,
                    baseline_outcome_id=(
                        outcome.boundary_outcome_id if side_label == "baseline" else None
                    ),
                    target_outcome_id=(
                        outcome.boundary_outcome_id if side_label == "target" else None
                    ),
                    baseline_provenance=(
                        outcome.disposition_provenance if side_label == "baseline" else None
                    ),
                    target_provenance=(
                        outcome.disposition_provenance if side_label == "target" else None
                    ),
                    baseline_composition=(
                        composition_payload(outcome) if side_label == "baseline" else None
                    ),
                    target_composition=(
                        composition_payload(outcome) if side_label == "target" else None
                    ),
                    detail={
                        "reason": _unidentifiable_reason(reason_code),
                        "anchor_side": anchor_side.value,
                        "outcome": _outcome_signature(outcome),
                    },
                )
            )
        for key, anchor_side, reference, outcomes in resolution.collisions:
            for outcome in outcomes:
                collision_count += 1
                group_kind = (
                    UncomparedGroupKind.COLLISION_BASELINE
                    if side_label == "baseline"
                    else UncomparedGroupKind.COLLISION_TARGET
                )
                uncompared_groups.append(
                    UncomparedGroup(
                        group_kind=group_kind,
                        boundary=boundary,
                        anchor_side=anchor_side,
                        anchor_reference=reference,
                        identity_key=key,
                        identity_state=IdentityState.COLLISION,
                        reason_code="identity_definition_collision",
                        baseline_outcome_id=(
                            outcome.boundary_outcome_id if side_label == "baseline" else None
                        ),
                        target_outcome_id=(
                            outcome.boundary_outcome_id if side_label == "target" else None
                        ),
                        baseline_provenance=(
                            outcome.disposition_provenance if side_label == "baseline" else None
                        ),
                        target_provenance=(
                            outcome.disposition_provenance if side_label == "target" else None
                        ),
                        baseline_composition=(
                            composition_payload(outcome) if side_label == "baseline" else None
                        ),
                        target_composition=(
                            composition_payload(outcome) if side_label == "target" else None
                        ),
                        detail={
                            "reason": "Anchor reference collision",
                            "collision_count": len(outcomes),
                            "colliding_outcome_ids": [
                                str(item.boundary_outcome_id) for item in outcomes
                            ],
                            "outcome": _outcome_signature(outcome),
                        },
                    )
                )
        return unidentifiable_count, collision_count

    for boundary in requested:
        classification_counts = _empty_classification_counts()
        condition_counts = _empty_condition_counts()
        baseline_status = next(
            (status for status in baseline.boundary_evaluations if status.boundary is boundary),
            None,
        )
        target_status = next(
            (status for status in target.boundary_evaluations if status.boundary is boundary),
            None,
        )
        incomplete_sides: list[tuple[str, str]] = []
        if baseline_status is None:
            incomplete_sides.append(("baseline", "boundary_evaluation_not_recorded"))
        elif not baseline_status.complete:
            incomplete_sides.append(("baseline", baseline_status.reason or "incomplete"))
        if target_status is None:
            incomplete_sides.append(("target", "boundary_evaluation_not_recorded"))
        elif not target_status.complete:
            incomplete_sides.append(("target", target_status.reason or "incomplete"))

        if incomplete_sides:
            excluded_boundaries.append(
                ExcludedBoundary(
                    boundary=boundary,
                    reason="boundary_evaluation_incomplete",
                    detail={
                        "runs": [
                            {"role": role, "reason": reason} for role, reason in incomplete_sides
                        ]
                    },
                )
            )
            for role, reason in incomplete_sides:
                limitations.append(
                    ComparisonLimitation(
                        code=LimitationCode.BOUNDARY_EVALUATION_INCOMPLETE,
                        message=(
                            f"boundary {boundary.value} was excluded because {role} run "
                            f"boundary evaluation is incomplete: {reason}"
                        ),
                        details={
                            "boundary": boundary.value,
                            "run_id": str(baseline.run_id if role == "baseline" else target.run_id),
                            "role": role,
                            "reason": reason,
                        },
                    )
                )
            boundary_summaries.append(
                BoundarySummary(
                    boundary=boundary,
                    evaluated=False,
                    exclusion_reason="boundary_evaluation_incomplete",
                    classification_counts=classification_counts,
                    unidentifiable_baseline=0,
                    unidentifiable_target=0,
                    collision_baseline=0,
                    collision_target=0,
                    anchor_side_mismatch=0,
                    provenance_mismatch=0,
                    condition_counts=condition_counts,
                )
            )
            continue

        declaration = identity_definition.for_boundary(boundary)
        assert declaration is not None
        baseline_resolution = _resolve_boundary_identities(baseline, boundary, declaration)
        target_resolution = _resolve_boundary_identities(target, boundary, declaration)
        baseline_has_issue = _is_unidentifiable_issue(baseline_resolution)
        target_has_issue = _is_unidentifiable_issue(target_resolution)

        if baseline_has_issue or target_has_issue:
            excluded_boundaries.append(
                ExcludedBoundary(
                    boundary=boundary,
                    reason="q2_unidentifiable_outcome_policy_pending",
                    detail={
                        "baseline_unidentifiable": len(baseline_resolution.unidentifiable),
                        "baseline_collisions": len(baseline_resolution.collisions),
                        "target_unidentifiable": len(target_resolution.unidentifiable),
                        "target_collisions": len(target_resolution.collisions),
                        "q2_pending": True,
                    },
                )
            )
            baseline_unidentifiable_count, baseline_collision_count = add_unidentifiable_groups(
                boundary=boundary,
                resolution=baseline_resolution,
                side_label="baseline",
            )
            target_unidentifiable_count, target_collision_count = add_unidentifiable_groups(
                boundary=boundary,
                resolution=target_resolution,
                side_label="target",
            )
            limitations.append(
                ComparisonLimitation(
                    code=LimitationCode.UNIDENTIFIABLE_OUTCOMES_PENDING_Q2,
                    message=(
                        f"boundary {boundary.value} contains unidentifiable or colliding "
                        "outcomes; classification is withheld because Q-2 is pending"
                    ),
                    details={
                        "boundary": boundary.value,
                        "q2_pending": True,
                        "unidentifiable_baseline": baseline_unidentifiable_count,
                        "unidentifiable_target": target_unidentifiable_count,
                        "collision_baseline": baseline_collision_count,
                        "collision_target": target_collision_count,
                    },
                )
            )
            if baseline_collision_count or target_collision_count:
                limitations.append(
                    ComparisonLimitation(
                        code=LimitationCode.IDENTITY_DEFINITION_COLLISION,
                        message=(
                            f"boundary {boundary.value} has colliding anchor references; "
                            "affected outcomes are not paired or classified"
                        ),
                        details={
                            "boundary": boundary.value,
                            "collision_baseline": baseline_collision_count,
                            "collision_target": target_collision_count,
                        },
                    )
                )
            limitations.append(
                ComparisonLimitation(
                    code=LimitationCode.REGROUPING_DETECTION_LIMITED,
                    message=(
                        "regrouping detection is limited where anchor references are not "
                        "stable, selectable, and unique; no regrouping is inferred"
                    ),
                    details={"boundary": boundary.value},
                )
            )
            # Resolved identities in a Q-2-deferred boundary are not classified, but
            # condition observations are reported as unreliable while Q-2 is pending.
            for key in sorted(set(baseline_resolution.resolved) | set(target_resolution.resolved)):
                baseline_identity = baseline_resolution.resolved.get(key)
                target_identity = target_resolution.resolved.get(key)
                representative = baseline_identity or target_identity
                assert representative is not None
                rows = _condition_comparisons_for_outcomes(
                    boundary=boundary,
                    identity=representative,
                    baseline=(baseline_identity.outcome if baseline_identity is not None else None),
                    target=(target_identity.outcome if target_identity is not None else None),
                    forced_unreliable_reason="q2_unidentifiable_policy_pending",
                    baseline_key=key if baseline_identity is not None else None,
                    target_key=key if target_identity is not None else None,
                )
                for row in rows:
                    condition_comparisons.append(row)
                    condition_counts[row.status.value] += 1
            boundary_summaries.append(
                BoundarySummary(
                    boundary=boundary,
                    evaluated=False,
                    exclusion_reason="q2_unidentifiable_outcome_policy_pending",
                    classification_counts=classification_counts,
                    unidentifiable_baseline=baseline_unidentifiable_count,
                    unidentifiable_target=target_unidentifiable_count,
                    collision_baseline=baseline_collision_count,
                    collision_target=target_collision_count,
                    anchor_side_mismatch=0,
                    provenance_mismatch=0,
                    condition_counts=condition_counts,
                )
            )
            continue

        evaluated_boundaries.append(boundary)
        baseline_resolved = baseline_resolution.resolved
        target_resolved = target_resolution.resolved
        baseline_only_keys = set(baseline_resolved) - set(target_resolved)
        target_only_keys = set(target_resolved) - set(baseline_resolved)
        paired_keys = set(baseline_resolved) & set(target_resolved)

        # Detect anchor side mismatch for identities present only on one side with
        # the same boundary and anchor reference but a different anchor side.
        consumed_target_only: set[str] = set()
        anchor_side_mismatches = 0
        for baseline_key in sorted(baseline_only_keys):
            baseline_identity = baseline_resolved[baseline_key]
            match_key = next(
                (
                    target_key
                    for target_key in sorted(target_only_keys)
                    if target_key not in consumed_target_only
                    and target_resolved[target_key].anchor_reference
                    == baseline_identity.anchor_reference
                    and target_resolved[target_key].anchor_side is not baseline_identity.anchor_side
                ),
                None,
            )
            if match_key is None:
                continue
            consumed_target_only.add(match_key)
            anchor_side_mismatches += 1
            target_identity = target_resolved[match_key]
            baseline_outcome = baseline_identity.outcome
            target_outcome = target_identity.outcome
            uncompared_groups.append(
                UncomparedGroup(
                    group_kind=UncomparedGroupKind.ANCHOR_SIDE_MISMATCH,
                    boundary=boundary,
                    anchor_side=None,
                    anchor_reference=baseline_identity.anchor_reference,
                    identity_key=None,
                    identity_state=None,
                    reason_code="anchor_side_mismatch",
                    baseline_outcome_id=baseline_outcome.boundary_outcome_id,
                    target_outcome_id=target_outcome.boundary_outcome_id,
                    baseline_provenance=baseline_outcome.disposition_provenance,
                    target_provenance=target_outcome.disposition_provenance,
                    baseline_composition=composition_payload(baseline_outcome),
                    target_composition=composition_payload(target_outcome),
                    detail={
                        "reason": "Anchor Side Mismatch",
                        "anchor_reference": baseline_identity.anchor_reference,
                        "baseline_anchor_side": baseline_identity.anchor_side.value,
                        "target_anchor_side": target_identity.anchor_side.value,
                        "baseline_identity_key": baseline_identity.identity_key,
                        "target_identity_key": target_identity.identity_key,
                    },
                )
            )
        if anchor_side_mismatches:
            limitations.append(
                ComparisonLimitation(
                    code=LimitationCode.ANCHOR_SIDE_MISMATCH,
                    message=(
                        f"boundary {boundary.value} has {anchor_side_mismatches} anchor "
                        "side mismatch pair(s); neither side is classified"
                    ),
                    details={
                        "boundary": boundary.value,
                        "anchor_side_mismatch_count": anchor_side_mismatches,
                    },
                )
            )

        for key in sorted(baseline_only_keys):
            if any(
                group.group_kind is UncomparedGroupKind.ANCHOR_SIDE_MISMATCH
                and group.detail.get("baseline_identity_key") == key
                for group in uncompared_groups
            ):
                continue
            identity = baseline_resolved[key]
            classification = OutcomeClassification.DROPPED
            difference_detail = [
                {
                    "attribute": "outcome_presence",
                    "baseline": identity.outcome.disposition.value,
                    "target": "Absent",
                }
            ]
            items.append(
                _comparison_item(
                    boundary=boundary,
                    identity=identity,
                    pairing=PairingResult.BASELINE_ONLY,
                    classification=classification,
                    baseline=identity.outcome,
                    target=None,
                    difference_detail=difference_detail,
                )
            )
            classification_counts[classification.value] += 1
            rows = _condition_comparisons_for_outcomes(
                boundary=boundary,
                identity=identity,
                baseline=identity.outcome,
                target=None,
                baseline_key=key,
                target_key=None,
            )
            for row in rows:
                condition_comparisons.append(row)
                condition_counts[row.status.value] += 1

        for key in sorted(target_only_keys):
            if key in consumed_target_only:
                continue
            identity = target_resolved[key]
            classification = OutcomeClassification.ADDED
            difference_detail = [
                {
                    "attribute": "outcome_presence",
                    "baseline": "Absent",
                    "target": identity.outcome.disposition.value,
                }
            ]
            items.append(
                _comparison_item(
                    boundary=boundary,
                    identity=identity,
                    pairing=PairingResult.TARGET_ONLY,
                    classification=classification,
                    baseline=None,
                    target=identity.outcome,
                    difference_detail=difference_detail,
                )
            )
            classification_counts[classification.value] += 1
            rows = _condition_comparisons_for_outcomes(
                boundary=boundary,
                identity=identity,
                baseline=None,
                target=identity.outcome,
                baseline_key=None,
                target_key=key,
            )
            for row in rows:
                condition_comparisons.append(row)
                condition_counts[row.status.value] += 1

        provenance_mismatch_count = 0
        for key in sorted(paired_keys):
            baseline_identity = baseline_resolved[key]
            target_identity = target_resolved[key]
            baseline_outcome = baseline_identity.outcome
            target_outcome = target_identity.outcome
            if baseline_outcome.disposition_provenance is not target_outcome.disposition_provenance:
                provenance_mismatch_count += 1
                uncompared_groups.append(
                    UncomparedGroup(
                        group_kind=UncomparedGroupKind.PROVENANCE_MISMATCH,
                        boundary=boundary,
                        anchor_side=baseline_identity.anchor_side,
                        anchor_reference=baseline_identity.anchor_reference,
                        identity_key=baseline_identity.identity_key,
                        identity_state=IdentityState.RESOLVED,
                        reason_code="provenance_mismatch",
                        baseline_outcome_id=baseline_outcome.boundary_outcome_id,
                        target_outcome_id=target_outcome.boundary_outcome_id,
                        baseline_provenance=baseline_outcome.disposition_provenance,
                        target_provenance=target_outcome.disposition_provenance,
                        baseline_composition=composition_payload(baseline_outcome),
                        target_composition=composition_payload(target_outcome),
                        detail={
                            "reason": ("declared and evaluated outcomes are not compared"),
                            "baseline_provenance": (baseline_outcome.disposition_provenance.value),
                            "target_provenance": (target_outcome.disposition_provenance.value),
                            "baseline_outcome_id": str(baseline_outcome.boundary_outcome_id),
                            "target_outcome_id": str(target_outcome.boundary_outcome_id),
                            "identity_key": baseline_identity.identity_key,
                        },
                    )
                )
                rows = _condition_comparisons_for_outcomes(
                    boundary=boundary,
                    identity=baseline_identity,
                    baseline=baseline_outcome,
                    target=target_outcome,
                    forced_unreliable_reason="provenance_mismatch",
                    baseline_key=key,
                    target_key=key,
                )
                for row in rows:
                    condition_comparisons.append(row)
                    condition_counts[row.status.value] += 1
                continue

            classification, difference_detail = _classify_paired(baseline_outcome, target_outcome)
            items.append(
                _comparison_item(
                    boundary=boundary,
                    identity=baseline_identity,
                    pairing=PairingResult.PAIRED,
                    classification=classification,
                    baseline=baseline_outcome,
                    target=target_outcome,
                    difference_detail=difference_detail,
                )
            )
            classification_counts[classification.value] += 1
            rows = _condition_comparisons_for_outcomes(
                boundary=boundary,
                identity=baseline_identity,
                baseline=baseline_outcome,
                target=target_outcome,
                baseline_key=key,
                target_key=key,
            )
            for row in rows:
                condition_comparisons.append(row)
                condition_counts[row.status.value] += 1

        if provenance_mismatch_count:
            limitations.append(
                ComparisonLimitation(
                    code=LimitationCode.PROVENANCE_MISMATCH,
                    message=(
                        f"boundary {boundary.value} has {provenance_mismatch_count} "
                        "provenance-mismatched identity pair(s); declared and evaluated "
                        "outcomes are not compared"
                    ),
                    details={
                        "boundary": boundary.value,
                        "provenance_mismatch_count": provenance_mismatch_count,
                    },
                )
            )

        if (
            classification_counts[OutcomeClassification.ADDED.value] > 0
            and classification_counts[OutcomeClassification.DROPPED.value] > 0
        ):
            limitations.append(
                ComparisonLimitation(
                    code=LimitationCode.REGROUPING_DETECTION_LIMITED,
                    message=(
                        f"boundary {boundary.value} has both added and dropped outcomes; "
                        "a regrouping whose anchor changed may be present but is not "
                        "identifiable"
                    ),
                    details={
                        "boundary": boundary.value,
                        "added_outcomes": classification_counts[OutcomeClassification.ADDED.value],
                        "dropped_outcomes": classification_counts[
                            OutcomeClassification.DROPPED.value
                        ],
                    },
                )
            )

        boundary_summaries.append(
            BoundarySummary(
                boundary=boundary,
                evaluated=True,
                exclusion_reason=None,
                classification_counts=classification_counts,
                unidentifiable_baseline=0,
                unidentifiable_target=0,
                collision_baseline=0,
                collision_target=0,
                anchor_side_mismatch=anchor_side_mismatches,
                provenance_mismatch=provenance_mismatch_count,
                condition_counts=condition_counts,
            )
        )

    # Evidence availability is computed from all referenced outcomes. Missing
    # evidence never blocks classification, but adds an explicit limitation.
    baseline_outcomes_by_id = {
        outcome.boundary_outcome_id: outcome for outcome in baseline.outcomes
    }
    target_outcomes_by_id = {outcome.boundary_outcome_id: outcome for outcome in target.outcomes}
    referenced_evidence: dict[tuple[str, uuid.UUID], tuple[ComparableOutcome, str | None]] = {}
    unavailable_evidence_keys: set[tuple[str, uuid.UUID]] = set()
    absent_sides = 0
    for item in items:
        if item.baseline_outcome_id is not None:
            outcome = baseline_outcomes_by_id.get(item.baseline_outcome_id)
            if outcome is not None:
                referenced_evidence[("baseline", item.baseline_outcome_id)] = (
                    outcome,
                    item.identity_key,
                )
                if not outcome.evidence_available:
                    unavailable_evidence_keys.add(("baseline", item.baseline_outcome_id))
        else:
            absent_sides += 1
        if item.target_outcome_id is not None:
            outcome = target_outcomes_by_id.get(item.target_outcome_id)
            if outcome is not None:
                referenced_evidence[("target", item.target_outcome_id)] = (
                    outcome,
                    item.identity_key,
                )
                if not outcome.evidence_available:
                    unavailable_evidence_keys.add(("target", item.target_outcome_id))
        else:
            absent_sides += 1
    for group in uncompared_groups:
        if group.baseline_outcome_id is not None:
            outcome = baseline_outcomes_by_id.get(group.baseline_outcome_id)
            if outcome is not None:
                referenced_evidence[("baseline", group.baseline_outcome_id)] = (
                    outcome,
                    group.identity_key,
                )
                if not outcome.evidence_available:
                    unavailable_evidence_keys.add(("baseline", group.baseline_outcome_id))
        if group.target_outcome_id is not None:
            outcome = target_outcomes_by_id.get(group.target_outcome_id)
            if outcome is not None:
                referenced_evidence[("target", group.target_outcome_id)] = (
                    outcome,
                    group.identity_key,
                )
                if not outcome.evidence_available:
                    unavailable_evidence_keys.add(("target", group.target_outcome_id))

    for role, outcome_id in sorted(
        unavailable_evidence_keys,
        key=lambda value: (value[0], str(value[1])),
    ):
        outcome, identity_key = referenced_evidence[(role, outcome_id)]
        run_id = baseline.run_id if role == "baseline" else target.run_id
        limitation_details: dict[str, object] = {
            "role": role,
            "run_id": str(run_id),
            "boundary_outcome_id": str(outcome_id),
            "evidence_packet_id": (
                str(outcome.evidence_packet_id) if outcome.evidence_packet_id is not None else None
            ),
            "identity_key": identity_key,
            "side": role,
            "count": 1,
        }
        limitations.append(
            ComparisonLimitation(
                code=LimitationCode.EVIDENCE_UNAVAILABLE,
                message=(
                    f"evidence packet for {role} boundary outcome {outcome_id} in run "
                    f"{run_id} is unavailable; classification is not blocked"
                ),
                details=limitation_details,
            )
        )
    available_packets = len(referenced_evidence) - len(unavailable_evidence_keys)
    evidence_coverage = {
        "complete": not unavailable_evidence_keys,
        "referenced_packets": len(referenced_evidence),
        "available_packets": available_packets,
        "unavailable_packets": len(unavailable_evidence_keys),
        "absent_sides": absent_sides,
    }

    outcome_coverage = {
        "complete": (len(evaluated_boundaries) == len(requested) and not uncompared_groups),
        "requested_boundaries": [boundary.value for boundary in requested],
        "evaluated_boundaries": [boundary.value for boundary in evaluated_boundaries],
        "excluded_boundaries": [
            {
                "boundary": excluded.boundary.value,
                "reason": excluded.reason,
                "detail": excluded.detail,
            }
            for excluded in excluded_boundaries
        ],
        "uncompared_outcomes": len(uncompared_groups),
        "provenance_mismatch_pairs": sum(
            1
            for group in uncompared_groups
            if group.group_kind is UncomparedGroupKind.PROVENANCE_MISMATCH
        ),
        "unidentifiable_outcomes": sum(
            1
            for group in uncompared_groups
            if group.group_kind
            in (
                UncomparedGroupKind.UNIDENTIFIABLE_BASELINE,
                UncomparedGroupKind.UNIDENTIFIABLE_TARGET,
            )
        ),
        "collision_outcomes": sum(
            1
            for group in uncompared_groups
            if group.group_kind
            in (
                UncomparedGroupKind.COLLISION_BASELINE,
                UncomparedGroupKind.COLLISION_TARGET,
            )
        ),
        "anchor_side_mismatch_pairs": sum(
            1
            for group in uncompared_groups
            if group.group_kind is UncomparedGroupKind.ANCHOR_SIDE_MISMATCH
        ),
    }

    identical_condition = (
        baseline.snapshot_id == target.snapshot_id
        and baseline.rule_version_id == target.rule_version_id
        and baseline_definition.identity_definition_ref == target_definition.identity_definition_ref
    )
    comparability_state = (
        ComparabilityState.IDENTICAL_CONDITION
        if identical_condition
        else ComparabilityState.DIFFERENT_DECLARED_CONDITION
    )

    coverage_complete_for_inconsistency = bool(outcome_coverage["complete"])
    if (
        comparability_state is ComparabilityState.IDENTICAL_CONDITION
        and coverage_complete_for_inconsistency
    ):
        has_difference = any(
            item.classification
            in (
                OutcomeClassification.ADDED,
                OutcomeClassification.DROPPED,
                OutcomeClassification.CHANGED,
                OutcomeClassification.REGROUPED,
            )
            for item in items
        )
        inconsistency_status = (
            InconsistencyStatus.PRESENT if has_difference else InconsistencyStatus.ABSENT
        )
    else:
        inconsistency_status = InconsistencyStatus.UNDETERMINED

    if (
        excluded_boundaries
        or uncompared_groups
        or unavailable_evidence_keys
        or len(evaluated_boundaries) != len(requested)
    ):
        completion_state = CompletionState.COMPLETED_WITH_LIMITATIONS
    else:
        completion_state = CompletionState.COMPLETED

    items.sort(key=lambda item: (boundary_sort_key(item.boundary), item.identity_key))
    uncompared_groups.sort(
        key=lambda group: (
            boundary_sort_key(group.boundary),
            group.group_kind.value,
            group.identity_key or "",
            group.anchor_reference or "",
            str(group.baseline_outcome_id or ""),
            str(group.target_outcome_id or ""),
        )
    )
    condition_comparisons.sort(
        key=lambda row: (
            boundary_sort_key(row.boundary),
            row.identity_key,
            row.category.value,
        )
    )
    boundary_summaries.sort(key=lambda summary: boundary_sort_key(summary.boundary))
    limitations.sort(
        key=lambda limitation: (
            limitation.code.value,
            json.dumps(limitation.details, sort_keys=True, default=str),
        )
    )

    technical_conditions: list[ComparisonTechnicalCondition] = []
    if inconsistency_status is InconsistencyStatus.PRESENT:
        technical_conditions.append(
            ComparisonTechnicalCondition(
                code="Reprocessing Inconsistency",
                condition_key="run",
                message=(
                    "identical declared condition with complete outcome coverage "
                    "and a non-empty difference set"
                ),
                details={
                    "baseline_run_id": str(baseline.run_id),
                    "target_run_id": str(target.run_id),
                    "difference_items": sum(
                        1
                        for item in items
                        if item.classification
                        in (
                            OutcomeClassification.ADDED,
                            OutcomeClassification.DROPPED,
                            OutcomeClassification.CHANGED,
                            OutcomeClassification.REGROUPED,
                        )
                    ),
                    "comparability_state": comparability_state.value,
                },
            )
        )
    seen_collision_keys: set[str] = set()
    for limitation in limitations:
        if limitation.code is not LimitationCode.IDENTITY_DEFINITION_COLLISION:
            continue
        boundary = limitation.details.get("boundary")
        key = f"boundary:{boundary}" if boundary is not None else "boundary:unknown"
        if key in seen_collision_keys:
            continue
        seen_collision_keys.add(key)
        technical_conditions.append(
            ComparisonTechnicalCondition(
                code="Identity Definition Collision",
                condition_key=key,
                message=limitation.message,
                details=dict(limitation.details),
            )
        )

    return RunComparisonResult(
        **metadata,  # type: ignore[arg-type]
        evaluated_boundary_scope=tuple(evaluated_boundaries),
        excluded_boundaries=tuple(excluded_boundaries),
        comparability_state=comparability_state,
        completion_state=completion_state,
        inconsistency_status=inconsistency_status,
        refusal_condition=None,
        refusal_detail={},
        limitations=tuple(limitations),
        items=tuple(items),
        uncompared_groups=tuple(uncompared_groups),
        condition_comparisons=tuple(condition_comparisons),
        boundary_summaries=tuple(boundary_summaries),
        outcome_coverage=outcome_coverage,
        evidence_coverage=evidence_coverage,
        technical_conditions=tuple(technical_conditions),
    )


def make_diagnostic_partial_items(
    comparison_id: uuid.UUID | None,
    partial_items: tuple[ComparisonItem, ...],
) -> tuple[ComparisonItem, ...]:
    """Mark evaluator-captured records as diagnostic partial items."""
    from dataclasses import replace

    return tuple(
        replace(
            item,
            item_kind=ComparisonItemKind.DIAGNOSTIC,
            is_incomplete=True,
            classification=None,
        )
        for item in partial_items
    )


__all__ = [
    "build_failed_result",
    "build_refusal_result",
    "compare_runs",
    "compute_input_identity",
    "compute_run_content_fingerprint",
    "make_diagnostic_partial_items",
]
