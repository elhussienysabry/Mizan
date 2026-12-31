"""Pure contracts for Phase 8.11 run comparison.

The contracts describe a comparison over two existing finalized matching runs.
They reuse the persisted matching, provenance, and financial-condition
vocabularies without changing any matching or discrepancy behavior. Comparison
never pairs outcomes by generated identifiers, amounts, dates, or composition.
Identity is derived only from a declared anchor side, declared anchor member
role, and declared anchor reference.

Q-1, Q-2, and Q-3 remain unresolved. This module keeps the unresolved policy
visible: differences in declared identity definitions are refused with an
explicit Q-1 marker, boundaries containing unidentifiable or colliding outcomes
are not classified while Q-2 is pending, and automatic initiation is represented
only as a vocabulary value that no execution path creates while Q-3 is pending.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from mizan.domain.discrepancy.contracts import (
    FinancialAmountRole,
    FinancialConditionAmount,
    FinancialConditionCategory,
)
from mizan.domain.matching.contracts import (
    CANONICAL_RECORD_TYPE_NAMES,
    BoundaryDisposition,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)


class ComparisonError(RuntimeError):
    """Base error for run comparison contract failures."""


class ComparisonContractError(ComparisonError):
    """Raised when a comparison input or derived record violates a contract."""


class ComparisonEvaluationError(ComparisonError):
    """Raised when an injected comparison evaluator fails during evaluation."""

    def __init__(
        self,
        message: str,
        *,
        partial_items: tuple[ComparisonItem, ...] = (),
    ) -> None:
        super().__init__(message)
        self.partial_items = partial_items


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ComparisonContractError(message)


def _require_text(value: str | None, field_name: str) -> None:
    _require(value is None or bool(value.strip()), f"{field_name} must not be blank")


def _require_timezone(value: datetime, field_name: str) -> None:
    _require(value.tzinfo is not None, f"{field_name} must carry a time zone")


class InitiationOrigin(StrEnum):
    """Recorded origin of a comparison attempt.

    ``Automatic`` is part of the design vocabulary only. Q-3 remains pending, so
    no application path initiates an automatic comparison.
    """

    REQUESTED = "Requested"
    AUTOMATIC = "Automatic"


class ComparabilityState(StrEnum):
    IDENTICAL_CONDITION = "Identical Condition"
    DIFFERENT_DECLARED_CONDITION = "Different Declared Condition"
    NOT_COMPARABLE = "Not Comparable"


class CompletionState(StrEnum):
    REFUSED = "Refused"
    FAILED = "Failed"
    COMPLETED_WITH_LIMITATIONS = "Completed with Limitations"
    COMPLETED = "Completed"


class InconsistencyStatus(StrEnum):
    PRESENT = "Present"
    ABSENT = "Absent"
    UNDETERMINED = "Undetermined"


class RefusalCondition(StrEnum):
    RUN_UNAVAILABLE = "Run Unavailable"
    SCOPE_UNDECLARED = "Scope Undeclared"
    SCOPE_OUTSIDE_RUN_DECLARATION = "Scope Outside Run Declaration"
    IDENTITY_DEFINITION_MISSING = "Identity Definition Missing"
    IDENTITY_DEFINITION_MISMATCH = "Identity Definition Mismatch"
    RUN_NOT_TERMINAL = "Run Not Terminal"
    COMPARISON_CONTEXT_CHANGED = "Comparison Context Changed"


class IdentityState(StrEnum):
    RESOLVED = "Resolved"
    UNIDENTIFIABLE = "Unidentifiable"
    COLLISION = "Collision"


class PairingResult(StrEnum):
    PAIRED = "Paired"
    BASELINE_ONLY = "Baseline only"
    TARGET_ONLY = "Target only"
    UNIDENTIFIABLE = "Unpaired: unidentifiable"
    ANCHOR_SIDE_MISMATCH = "Unpaired: anchor side mismatch"


class OutcomeClassification(StrEnum):
    ADDED = "Added Outcome"
    DROPPED = "Dropped Outcome"
    CHANGED = "Changed Outcome"
    REGROUPED = "Regrouped Outcome"
    UNCHANGED = "Unchanged"


class UncomparedGroupKind(StrEnum):
    UNIDENTIFIABLE_BASELINE = "Unidentifiable (baseline)"
    UNIDENTIFIABLE_TARGET = "Unidentifiable (target)"
    COLLISION_BASELINE = "Collision (baseline)"
    COLLISION_TARGET = "Collision (target)"
    ANCHOR_SIDE_MISMATCH = "Anchor Side Mismatch"
    PROVENANCE_MISMATCH = "Provenance Mismatch"


class LimitationCode(StrEnum):
    BOUNDARY_EVALUATION_INCOMPLETE = "Boundary Evaluation Incomplete"
    UNIDENTIFIABLE_OUTCOMES_PENDING_Q2 = "Unidentifiable Outcome Classification Pending Q-2"
    REGROUPING_DETECTION_LIMITED = "Regrouping Detection Limited"
    PROVENANCE_MISMATCH = "Provenance Mismatch"
    IDENTITY_DEFINITION_COLLISION = "Identity Definition Collision"
    ANCHOR_SIDE_MISMATCH = "Anchor Side Mismatch"
    EVIDENCE_UNAVAILABLE = "Evidence Unavailable"
    PERIOD_CONTEXT_MISMATCH = "Period Context Mismatch"
    PERIOD_CONTEXT_UNAVAILABLE = "Period Context Unavailable"


class PeriodContextState(StrEnum):
    SHARED = "Shared"
    MISMATCH = "Mismatch"
    UNAVAILABLE = "Unavailable"


class ConditionComparisonStatus(StrEnum):
    NEWLY_OBSERVED = "Newly Observed"
    NO_LONGER_OBSERVED = "No Longer Observed"
    UNCHANGED = "Unchanged"
    CHANGED = "Changed"
    UNRELIABLE = "Unreliable"


class EvidenceAvailability(StrEnum):
    AVAILABLE = "Available"
    UNAVAILABLE = "Unavailable"
    ABSENT = "Absent"


class ComparisonItemKind(StrEnum):
    COMPARISON = "Comparison"
    DIAGNOSTIC = "Diagnostic"


class AnchorReferenceCategory(StrEnum):
    SUPPLIED_REFERENCE = "supplied_reference"
    POSITIONAL_DISCRIMINATOR = "positional_discriminator"


ALLOWED_ANCHOR_REFERENCE_FIELDS: dict[str, frozenset[str]] = {
    "CanonicalOrder": frozenset({"order_id", "order_reference"}),
    "CanonicalPaymentEvent": frozenset(
        {"payment_id", "gateway_reference", "merchant_order_reference"}
    ),
    "CanonicalSettlementBatch": frozenset({"settlement_batch_id"}),
    "CanonicalSettlementLine": frozenset(
        {"settlement_line_id", "settlement_batch_id", "gateway_reference"}
    ),
    "CanonicalBankTransaction": frozenset(
        {"bank_transaction_id", "account_reference", "bank_reference"}
    ),
}

_ALLOWED_RECORD_TYPES_BY_SIDE: dict[ReconciliationBoundary, dict[MemberSide, frozenset[str]]] = {
    ReconciliationBoundary.ORDERS_TO_PAYMENTS: {
        MemberSide.FIRST_STAGE: frozenset({"CanonicalOrder"}),
        MemberSide.SECOND_STAGE: frozenset({"CanonicalPaymentEvent"}),
    },
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: {
        MemberSide.FIRST_STAGE: frozenset({"CanonicalPaymentEvent"}),
        MemberSide.SECOND_STAGE: frozenset({"CanonicalSettlementBatch", "CanonicalSettlementLine"}),
    },
    ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS: {
        MemberSide.FIRST_STAGE: frozenset({"CanonicalSettlementBatch"}),
        MemberSide.SECOND_STAGE: frozenset({"CanonicalBankTransaction"}),
    },
}


@dataclass(frozen=True)
class BoundaryIdentityDeclaration:
    """Declared anchor selection rule for one boundary.

    The declaration is provisional comparison-unit definition content under
    ``OQ-004``. It does not select a default rule; each run must declare one
    explicitly. ``anchor_member_role`` names the canonical record type of the
    single anchor member because the existing persisted unit member has no
    separate role column. If the declared role selects zero or more than one
    member, the outcome is unidentifiable.
    """

    boundary: ReconciliationBoundary
    anchor_side: MemberSide
    anchor_member_role: str
    anchor_reference_category: AnchorReferenceCategory = AnchorReferenceCategory.SUPPLIED_REFERENCE
    anchor_reference_field: str | None = None

    def __post_init__(self) -> None:
        _require(
            isinstance(self.boundary, ReconciliationBoundary),
            f"unsupported reconciliation boundary: {self.boundary!r}",
        )
        _require(
            isinstance(self.anchor_side, MemberSide),
            f"unsupported anchor side: {self.anchor_side!r}",
        )
        _require(
            isinstance(self.anchor_reference_category, AnchorReferenceCategory),
            "unsupported anchor reference category: " f"{self.anchor_reference_category!r}",
        )
        _require(
            self.anchor_member_role in CANONICAL_RECORD_TYPE_NAMES,
            f"unsupported anchor member role: {self.anchor_member_role!r}",
        )
        allowed_types = _ALLOWED_RECORD_TYPES_BY_SIDE[self.boundary][self.anchor_side]
        _require(
            self.anchor_member_role in allowed_types,
            f"anchor member role {self.anchor_member_role!r} is not on the "
            f"{self.anchor_side.value} side of {self.boundary.label}",
        )
        if self.anchor_reference_category is AnchorReferenceCategory.SUPPLIED_REFERENCE:
            _require(
                self.anchor_reference_field is not None
                and bool(self.anchor_reference_field.strip()),
                "supplied anchor references require a non-empty anchor_reference_field",
            )
            assert self.anchor_reference_field is not None
            allowed_fields = ALLOWED_ANCHOR_REFERENCE_FIELDS[self.anchor_member_role]
            _require(
                self.anchor_reference_field in allowed_fields,
                f"anchor reference field {self.anchor_reference_field!r} is not "
                f"supported on {self.anchor_member_role}",
            )
        else:
            _require(
                self.anchor_reference_field is None,
                "positional anchor references must not declare a reference field",
            )

    def to_payload(self) -> dict[str, object]:
        return {
            "boundary": self.boundary.value,
            "anchor_side": self.anchor_side.value,
            "anchor_member_role": self.anchor_member_role,
            "anchor_reference_category": self.anchor_reference_category.value,
            "anchor_reference_field": self.anchor_reference_field,
        }

    @classmethod
    def from_payload(cls, payload: object) -> BoundaryIdentityDeclaration:
        if not isinstance(payload, dict):
            raise ComparisonContractError("boundary identity declaration must be an object")
        expected = {
            "boundary",
            "anchor_side",
            "anchor_member_role",
            "anchor_reference_category",
            "anchor_reference_field",
        }
        if set(payload) != expected:
            raise ComparisonContractError(
                "boundary identity declaration must declare exactly "
                f"{sorted(expected)}; got {sorted(payload)}"
            )
        try:
            boundary = ReconciliationBoundary(payload["boundary"])
            side = MemberSide(payload["anchor_side"])
            category = AnchorReferenceCategory(payload["anchor_reference_category"])
        except (TypeError, ValueError) as exc:
            raise ComparisonContractError(
                f"boundary identity declaration contains an unsupported value: {exc}"
            ) from exc
        role = payload["anchor_member_role"]
        reference_field = payload["anchor_reference_field"]
        if not isinstance(role, str):
            raise ComparisonContractError("anchor_member_role must be a string")
        if reference_field is not None and not isinstance(reference_field, str):
            raise ComparisonContractError("anchor_reference_field must be a string or null")
        return cls(
            boundary=boundary,
            anchor_side=side,
            anchor_member_role=role,
            anchor_reference_category=category,
            anchor_reference_field=reference_field,
        )


@dataclass(frozen=True)
class IdentityDefinition:
    """One provisional identity definition declared for a matching run."""

    identity_definition_ref: str
    boundaries: tuple[BoundaryIdentityDeclaration, ...]

    def __post_init__(self) -> None:
        _require(
            isinstance(self.identity_definition_ref, str)
            and bool(self.identity_definition_ref.strip()),
            "identity_definition_ref must be a non-empty string",
        )
        _require(bool(self.boundaries), "an identity definition requires at least one boundary")
        seen: set[ReconciliationBoundary] = set()
        for declaration in self.boundaries:
            _require(
                isinstance(declaration, BoundaryIdentityDeclaration),
                "identity definitions contain boundary declarations only",
            )
            _require(
                declaration.boundary not in seen,
                f"boundary {declaration.boundary.value!r} is declared more than once",
            )
            seen.add(declaration.boundary)

    def for_boundary(self, boundary: ReconciliationBoundary) -> BoundaryIdentityDeclaration | None:
        for declaration in self.boundaries:
            if declaration.boundary is boundary:
                return declaration
        return None

    def to_payload(self) -> dict[str, object]:
        return {
            "identity_definition_ref": self.identity_definition_ref,
            "boundaries": {
                declaration.boundary.value: declaration.to_payload()
                for declaration in sorted(self.boundaries, key=lambda item: item.boundary.value)
            },
        }

    @classmethod
    def from_payload(cls, payload: object) -> IdentityDefinition:
        if not isinstance(payload, dict):
            raise ComparisonContractError("identity definition payload must be an object")
        expected = {"identity_definition_ref", "boundaries"}
        if set(payload) != expected:
            raise ComparisonContractError(
                f"identity definition payload must declare exactly {sorted(expected)}; "
                f"got {sorted(payload)}"
            )
        ref = payload["identity_definition_ref"]
        if not isinstance(ref, str) or not ref.strip():
            raise ComparisonContractError("identity_definition_ref must be a non-empty string")
        raw_boundaries = payload["boundaries"]
        if not isinstance(raw_boundaries, dict) or not raw_boundaries:
            raise ComparisonContractError(
                "identity definition boundaries must be a non-empty object"
            )
        declarations: list[BoundaryIdentityDeclaration] = []
        for key, raw in raw_boundaries.items():
            if not isinstance(key, str):
                raise ComparisonContractError("identity definition boundary keys must be strings")
            declaration = BoundaryIdentityDeclaration.from_payload(raw)
            if declaration.boundary.value != key:
                raise ComparisonContractError(
                    "identity definition boundary key does not match its declaration"
                )
            declarations.append(declaration)
        return cls(
            identity_definition_ref=ref,
            boundaries=tuple(sorted(declarations, key=lambda item: item.boundary.value)),
        )


@dataclass(frozen=True)
class ComparisonMember:
    """One unit member and the declared reference values available on it."""

    canonical_record_id: uuid.UUID
    canonical_record_type: str
    side: MemberSide
    references: tuple[tuple[str, str | None], ...] = ()
    positional_reference: str | None = None

    def __post_init__(self) -> None:
        _require(
            self.canonical_record_type in CANONICAL_RECORD_TYPE_NAMES,
            f"unsupported canonical record type: {self.canonical_record_type!r}",
        )
        _require(isinstance(self.side, MemberSide), "member side must be a MemberSide")
        names = [name for name, _ in self.references]
        _require(len(names) == len(set(names)), "member reference fields must be unique")
        for name, value in self.references:
            _require(bool(name.strip()), "member reference field name must not be blank")
            _require_text(value, f"member reference {name}")
        _require_text(self.positional_reference, "positional_reference")

    def reference(self, field_name: str) -> str | None:
        for name, value in self.references:
            if name == field_name:
                return value
        return None


@dataclass(frozen=True)
class ConditionSnapshot:
    """One financial condition exactly as persisted on one boundary outcome."""

    condition_id: uuid.UUID
    category: FinancialConditionCategory
    unresolved_marker: str | None
    amounts: tuple[FinancialConditionAmount, ...] = ()

    def __post_init__(self) -> None:
        _require(
            isinstance(self.category, FinancialConditionCategory),
            f"unsupported condition category: {self.category!r}",
        )
        _require_text(self.unresolved_marker, "unresolved_marker")
        roles: list[FinancialAmountRole] = []
        for amount in self.amounts:
            _require(
                amount.condition_id == self.condition_id,
                "condition snapshot amounts must belong to the condition",
            )
            roles.append(amount.amount_role)
        _require(len(roles) == len(set(roles)), "condition snapshot must not repeat an amount role")

    def comparable_key(self) -> tuple[object, ...]:
        return (
            self.category.value,
            self.unresolved_marker,
            tuple(
                (
                    amount.amount_role.value,
                    amount.component_kind,
                    str(amount.amount_value) if amount.amount_value is not None else None,
                    amount.currency,
                    amount.availability.value,
                )
                for amount in sorted(self.amounts, key=lambda item: item.amount_role.value)
            ),
        )


@dataclass(frozen=True)
class ComparableOutcome:
    """One persisted boundary outcome with unit members, evidence, and conditions."""

    boundary_outcome_id: uuid.UUID
    comparison_unit_id: uuid.UUID
    boundary: ReconciliationBoundary
    composition: RelationshipComposition
    eligibility: UnitEligibility
    disposition: BoundaryDisposition
    disposition_provenance: ProvenanceSource
    reason_code: str | None
    unresolved_marker: str | None
    members: tuple[ComparisonMember, ...]
    evidence_packet_id: uuid.UUID | None
    evidence_available: bool
    conditions: tuple[ConditionSnapshot, ...] = ()
    recorded_anchor_side: MemberSide | None = None
    recorded_anchor_reference: str | None = None

    def __post_init__(self) -> None:
        _require(
            isinstance(self.boundary, ReconciliationBoundary),
            f"unsupported boundary: {self.boundary!r}",
        )
        _require(
            isinstance(self.composition, RelationshipComposition),
            f"unsupported composition: {self.composition!r}",
        )
        _require(
            isinstance(self.eligibility, UnitEligibility),
            f"unsupported eligibility: {self.eligibility!r}",
        )
        _require(
            isinstance(self.disposition, BoundaryDisposition),
            f"unsupported disposition: {self.disposition!r}",
        )
        _require(
            isinstance(self.disposition_provenance, ProvenanceSource),
            f"unsupported provenance: {self.disposition_provenance!r}",
        )
        _require_text(self.reason_code, "reason_code")
        _require_text(self.unresolved_marker, "unresolved_marker")
        _require(
            self.reason_code is not None or self.unresolved_marker is not None,
            "a boundary outcome requires a reason or an unresolved marker",
        )
        _require(bool(self.members), "a boundary outcome requires unit members")
        ids = [member.canonical_record_id for member in self.members]
        _require(len(ids) == len(set(ids)), "unit members must not repeat a canonical record")
        if self.evidence_available:
            _require(
                self.evidence_packet_id is not None,
                "available evidence requires a packet reference",
            )
        condition_ids = [condition.condition_id for condition in self.conditions]
        _require(
            len(condition_ids) == len(set(condition_ids)),
            "an outcome must not repeat a condition",
        )
        _require(
            (self.recorded_anchor_side is None) == (self.recorded_anchor_reference is None),
            "recorded anchor side and reference must be supplied together",
        )
        if self.recorded_anchor_side is not None:
            _require(
                isinstance(self.recorded_anchor_side, MemberSide),
                "recorded anchor side must be a MemberSide",
            )
            _require(
                self.recorded_anchor_reference is not None
                and bool(self.recorded_anchor_reference.strip()),
                "recorded anchor reference must not be blank",
            )


@dataclass(frozen=True)
class BoundaryEvaluationStatus:
    """Recorded completeness of one boundary within one matching run."""

    boundary: ReconciliationBoundary
    complete: bool
    reason: str | None = None

    def __post_init__(self) -> None:
        _require(
            isinstance(self.boundary, ReconciliationBoundary),
            f"unsupported boundary: {self.boundary!r}",
        )
        if not self.complete:
            _require(
                self.reason is not None and bool(self.reason.strip()),
                "an incomplete boundary evaluation requires a reason",
            )
        else:
            _require(self.reason is None, "a complete boundary evaluation carries no reason")


@dataclass(frozen=True)
class ComparisonRunSnapshot:
    """Pure read context for one existing matching run."""

    run_id: uuid.UUID
    snapshot_id: uuid.UUID
    rule_version_id: uuid.UUID
    run_status: str
    finalized_at: datetime | None
    declared_boundaries: tuple[ReconciliationBoundary, ...]
    period_context: dict[str, object] | None
    identity_definition: IdentityDefinition | None
    boundary_evaluations: tuple[BoundaryEvaluationStatus, ...]
    outcomes: tuple[ComparableOutcome, ...]

    def __post_init__(self) -> None:
        _require(bool(self.run_status.strip()), "run_status must not be blank")
        if self.finalized_at is not None:
            _require_timezone(self.finalized_at, "finalized_at")
        _require(
            len(self.declared_boundaries) == len(set(self.declared_boundaries)),
            "declared boundaries must not repeat",
        )
        _require(
            len(self.boundary_evaluations)
            == len(set(evaluation.boundary for evaluation in self.boundary_evaluations)),
            "boundary evaluation status must not repeat a boundary",
        )
        outcome_ids = [outcome.boundary_outcome_id for outcome in self.outcomes]
        _require(len(outcome_ids) == len(set(outcome_ids)), "outcomes must not repeat")

    @property
    def terminal(self) -> bool:
        return self.run_status != "RUNNING" and self.finalized_at is not None

    @property
    def identity_definition_ref(self) -> str | None:
        if self.identity_definition is None:
            return None
        return self.identity_definition.identity_definition_ref


@dataclass(frozen=True)
class ComparisonInput:
    """All pure inputs needed for one comparison evaluation."""

    baseline_run_id: uuid.UUID
    target_run_id: uuid.UUID
    requested_boundaries: tuple[ReconciliationBoundary, ...]
    baseline_run: ComparisonRunSnapshot | None
    target_run: ComparisonRunSnapshot | None
    initiation_origin: InitiationOrigin = InitiationOrigin.REQUESTED

    def __post_init__(self) -> None:
        _require(
            isinstance(self.initiation_origin, InitiationOrigin),
            f"unsupported initiation origin: {self.initiation_origin!r}",
        )
        if self.baseline_run is not None:
            _require(
                self.baseline_run.run_id == self.baseline_run_id,
                "baseline snapshot does not match the baseline run identity",
            )
        if self.target_run is not None:
            _require(
                self.target_run.run_id == self.target_run_id,
                "target snapshot does not match the target run identity",
            )
        for boundary in self.requested_boundaries:
            _require(
                isinstance(boundary, ReconciliationBoundary),
                f"unsupported requested boundary: {boundary!r}",
            )
        _require(
            len(self.requested_boundaries) == len(set(self.requested_boundaries)),
            "requested boundary scope must not repeat a boundary",
        )


@dataclass(frozen=True)
class ComparisonLimitation:
    code: LimitationCode
    message: str
    details: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require(bool(self.message.strip()), "limitation message must not be blank")


@dataclass(frozen=True)
class ExcludedBoundary:
    boundary: ReconciliationBoundary
    reason: str
    detail: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        _require(bool(self.reason.strip()), "excluded boundary reason must not be blank")


@dataclass(frozen=True)
class PeriodContextSummary:
    state: PeriodContextState
    baseline: dict[str, object] | None
    target: dict[str, object] | None


@dataclass(frozen=True)
class ComparisonItem:
    """One classified comparison item."""

    boundary: ReconciliationBoundary
    identity_key: str
    anchor_side: MemberSide
    anchor_reference: str
    identity_state: IdentityState
    pairing_result: PairingResult
    classification: OutcomeClassification | None
    baseline_outcome_id: uuid.UUID | None
    target_outcome_id: uuid.UUID | None
    baseline_disposition: BoundaryDisposition | None
    target_disposition: BoundaryDisposition | None
    baseline_provenance: ProvenanceSource | None
    target_provenance: ProvenanceSource | None
    baseline_composition: dict[str, object] | None
    target_composition: dict[str, object] | None
    difference_detail: tuple[dict[str, object], ...]
    baseline_evidence_packet_id: uuid.UUID | None
    target_evidence_packet_id: uuid.UUID | None
    baseline_evidence_availability: EvidenceAvailability
    target_evidence_availability: EvidenceAvailability
    baseline_reason_code: str | None
    baseline_unresolved_marker: str | None
    target_reason_code: str | None
    target_unresolved_marker: str | None
    item_kind: ComparisonItemKind = ComparisonItemKind.COMPARISON
    is_incomplete: bool = False
    item_id: uuid.UUID | None = None

    def __post_init__(self) -> None:
        _require(bool(self.identity_key.strip()), "identity_key must not be blank")
        _require(bool(self.anchor_reference.strip()), "anchor_reference must not be blank")
        if self.item_kind is ComparisonItemKind.COMPARISON:
            _require(
                self.classification is not None,
                "a comparison item requires a classification",
            )
            _require(self.is_incomplete is False, "a comparison item is complete")
        else:
            _require(
                self.is_incomplete is True,
                "a diagnostic partial item is marked incomplete",
            )
            _require(
                self.classification is None,
                "a diagnostic partial item carries no classification",
            )


@dataclass(frozen=True)
class UncomparedGroup:
    group_kind: UncomparedGroupKind
    boundary: ReconciliationBoundary
    anchor_side: MemberSide | None
    anchor_reference: str | None
    identity_key: str | None
    identity_state: IdentityState | None
    reason_code: str
    baseline_outcome_id: uuid.UUID | None
    target_outcome_id: uuid.UUID | None
    baseline_provenance: ProvenanceSource | None
    target_provenance: ProvenanceSource | None
    baseline_composition: dict[str, object] | None
    target_composition: dict[str, object] | None
    detail: dict[str, object] = field(default_factory=dict)
    uncompared_id: uuid.UUID | None = None

    def __post_init__(self) -> None:
        _require(
            self.baseline_outcome_id is not None or self.target_outcome_id is not None,
            "an uncompared group entry requires at least one outcome reference",
        )


@dataclass(frozen=True)
class FinancialConditionComparison:
    boundary: ReconciliationBoundary
    identity_key: str
    anchor_side: MemberSide
    anchor_reference: str
    category: FinancialConditionCategory
    status: ConditionComparisonStatus
    reason_code: str | None
    baseline_outcome_id: uuid.UUID | None
    target_outcome_id: uuid.UUID | None
    baseline_conditions: tuple[ConditionSnapshot, ...]
    target_conditions: tuple[ConditionSnapshot, ...]
    difference_detail: tuple[dict[str, object], ...] = ()
    condition_comparison_id: uuid.UUID | None = None


@dataclass(frozen=True)
class ComparisonTechnicalCondition:
    """One comparison-scoped technical condition derived from the result."""

    code: str
    condition_key: str
    message: str
    details: dict[str, object] = field(default_factory=dict)
    technical_condition_id: uuid.UUID | None = None
    recorded_at: datetime | None = None

    def __post_init__(self) -> None:
        _require(bool(self.code.strip()), "technical condition code must not be blank")
        _require(
            bool(self.condition_key.strip()),
            "technical condition key must not be blank",
        )
        _require(bool(self.message.strip()), "technical condition message must not be blank")


@dataclass(frozen=True)
class BoundarySummary:
    boundary: ReconciliationBoundary
    evaluated: bool
    exclusion_reason: str | None
    classification_counts: dict[str, int]
    unidentifiable_baseline: int
    unidentifiable_target: int
    collision_baseline: int
    collision_target: int
    anchor_side_mismatch: int
    provenance_mismatch: int
    condition_counts: dict[str, int]


@dataclass(frozen=True)
class RunComparisonResult:
    """Complete persisted or pure comparison result."""

    comparison_id: uuid.UUID | None
    attempt_number: int | None
    initiation_origin: InitiationOrigin
    created_at: datetime | None
    input_identity: str
    baseline_run_id: uuid.UUID
    target_run_id: uuid.UUID
    baseline_snapshot_id: uuid.UUID | None
    target_snapshot_id: uuid.UUID | None
    baseline_rule_version_id: uuid.UUID | None
    target_rule_version_id: uuid.UUID | None
    baseline_identity_definition_ref: str | None
    target_identity_definition_ref: str | None
    requested_boundary_scope: tuple[ReconciliationBoundary, ...]
    evaluated_boundary_scope: tuple[ReconciliationBoundary, ...]
    excluded_boundaries: tuple[ExcludedBoundary, ...]
    period_context: PeriodContextSummary
    comparability_state: ComparabilityState
    completion_state: CompletionState
    inconsistency_status: InconsistencyStatus
    refusal_condition: RefusalCondition | None
    refusal_detail: dict[str, object]
    limitations: tuple[ComparisonLimitation, ...]
    items: tuple[ComparisonItem, ...]
    uncompared_groups: tuple[UncomparedGroup, ...]
    condition_comparisons: tuple[FinancialConditionComparison, ...]
    boundary_summaries: tuple[BoundarySummary, ...]
    outcome_coverage: dict[str, object]
    evidence_coverage: dict[str, object]
    diagnostic_partial_items: tuple[ComparisonItem, ...] = ()
    baseline_content_fingerprint: str | None = None
    target_content_fingerprint: str | None = None
    technical_conditions: tuple[ComparisonTechnicalCondition, ...] = ()

    @property
    def is_refused(self) -> bool:
        return self.completion_state is CompletionState.REFUSED

    @property
    def is_failed(self) -> bool:
        return self.completion_state is CompletionState.FAILED

    @property
    def has_differences(self) -> bool:
        return any(
            item.classification
            in (
                OutcomeClassification.ADDED,
                OutcomeClassification.DROPPED,
                OutcomeClassification.CHANGED,
                OutcomeClassification.REGROUPED,
            )
            for item in self.items
        )

    @property
    def difference_items(self) -> tuple[ComparisonItem, ...]:
        return tuple(
            item
            for item in self.items
            if item.classification
            in (
                OutcomeClassification.ADDED,
                OutcomeClassification.DROPPED,
                OutcomeClassification.CHANGED,
                OutcomeClassification.REGROUPED,
            )
        )

    @property
    def outcome_coverage_complete(self) -> bool:
        return bool(self.outcome_coverage.get("complete"))


def boundary_sort_key(boundary: ReconciliationBoundary) -> int:
    order = {
        ReconciliationBoundary.ORDERS_TO_PAYMENTS: 0,
        ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: 1,
        ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS: 2,
    }
    return order[boundary]


def encode_identity_key(
    boundary: ReconciliationBoundary,
    anchor_side: MemberSide,
    anchor_reference: str,
) -> str:
    return json.dumps(
        [boundary.value, anchor_side.value, anchor_reference],
        separators=(",", ":"),
        ensure_ascii=False,
    )


def composition_payload(outcome: ComparableOutcome) -> dict[str, object]:
    return {
        "arity": outcome.composition.value,
        "members": [
            {
                "canonical_record_id": str(member.canonical_record_id),
                "canonical_record_type": member.canonical_record_type,
                "side": member.side.value,
            }
            for member in sorted(
                outcome.members,
                key=lambda item: (
                    item.side.value,
                    item.canonical_record_type,
                    str(item.canonical_record_id),
                ),
            )
        ],
    }


def condition_payload(condition: ConditionSnapshot) -> dict[str, object]:
    return {
        "condition_id": str(condition.condition_id),
        "category": condition.category.value,
        "unresolved_marker": condition.unresolved_marker,
        "amounts": [
            {
                "amount_id": str(amount.amount_id),
                "amount_role": amount.amount_role.value,
                "component_kind": amount.component_kind,
                "amount_value": (
                    str(amount.amount_value) if amount.amount_value is not None else None
                ),
                "currency": amount.currency,
                "availability": amount.availability.value,
            }
            for amount in sorted(condition.amounts, key=lambda item: item.amount_role.value)
        ],
    }


def decimal_from_payload(value: object) -> Decimal | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ComparisonContractError("persisted decimal amount must be a string or null")
    return Decimal(value)


__all__ = [
    "ALLOWED_ANCHOR_REFERENCE_FIELDS",
    "AnchorReferenceCategory",
    "BoundaryEvaluationStatus",
    "BoundaryIdentityDeclaration",
    "BoundarySummary",
    "ComparabilityState",
    "ComparisonContractError",
    "ComparisonError",
    "ComparisonEvaluationError",
    "ComparisonInput",
    "ComparisonItem",
    "ComparisonItemKind",
    "ComparisonLimitation",
    "ComparisonMember",
    "ComparisonRunSnapshot",
    "ComparisonTechnicalCondition",
    "ComparableOutcome",
    "CompletionState",
    "ConditionComparisonStatus",
    "ConditionSnapshot",
    "EvidenceAvailability",
    "ExcludedBoundary",
    "FinancialConditionComparison",
    "IdentityDefinition",
    "IdentityState",
    "InconsistencyStatus",
    "InitiationOrigin",
    "LimitationCode",
    "OutcomeClassification",
    "PairingResult",
    "PeriodContextState",
    "PeriodContextSummary",
    "RefusalCondition",
    "RunComparisonResult",
    "UncomparedGroup",
    "UncomparedGroupKind",
    "boundary_sort_key",
    "composition_payload",
    "condition_payload",
    "decimal_from_payload",
    "encode_identity_key",
]
