"""Pure structural contracts for the conservative matching engine.

These contracts cover boundary definitions, comparison units, boundary
dispositions, match groups, candidate sets, evidence packets, and matching run
context only. They hold no matching rules, candidate criteria, amount or date
tolerances, priorities, ranking, or scoring. `OQ-004` stays unresolved, and
every parameter that depends on it is carried as an explicit unresolved marker
instead of a guessed value.

The contracts are read-only towards canonical records and source evidence. They
describe what a matching evaluation may record; they never write to a source or
canonical record, and they never compare runs.

Canonical record identifiers, run identifiers, and rule-version identifiers
stay outside this module, matching the pure contract convention used by the
canonical transformation engine.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

# Mirrors the persisted canonical record types. This tuple is repeated locally so
# the domain contracts stay independent of SQLAlchemy; a unit test keeps both
# lists equal and reports drift.
CANONICAL_RECORD_TYPE_NAMES: tuple[str, ...] = (
    "CanonicalOrder",
    "CanonicalPaymentEvent",
    "CanonicalSettlementBatch",
    "CanonicalSettlementLine",
    "CanonicalBankTransaction",
)


class MatchingError(RuntimeError):
    """Base error for matching contract failures."""


class MatchingContractError(MatchingError):
    """Technical contract failure for structure that cannot be evaluated.

    A contract failure is not a boundary disposition. Broken references or
    inconsistent run and boundary context are rejected here and never recorded
    as `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`.
    """


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise MatchingContractError(message)


def _require_text(value: str | None, field_name: str) -> None:
    _require(value is None or bool(value.strip()), f"{field_name} must not be blank")


def _require_provenance(value: ProvenanceSource) -> None:
    _require(
        isinstance(value, ProvenanceSource),
        "disposition_provenance must be one of "
        f"{', '.join(source.value for source in ProvenanceSource)}; got {value!r}",
    )


class ReconciliationBoundary(StrEnum):
    """One of the three adjacent reconciliation boundaries."""

    ORDERS_TO_PAYMENTS = "orders_to_payments"
    PAYMENTS_TO_GATEWAY_SETTLEMENTS = "payments_to_gateway_settlements"
    GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS = "gateway_settlements_to_bank_transactions"

    @property
    def label(self) -> str:
        """Return the approved boundary wording."""
        return _BOUNDARY_LABELS[self]

    @property
    def first_stage_record_types(self) -> tuple[str, ...]:
        """Return the canonical record types allowed on the boundary's first stage."""
        return _BOUNDARY_RECORD_TYPES[self][0]

    @property
    def second_stage_record_types(self) -> tuple[str, ...]:
        """Return the canonical record types allowed on the boundary's second stage."""
        return _BOUNDARY_RECORD_TYPES[self][1]


_BOUNDARY_LABELS: dict[ReconciliationBoundary, str] = {
    ReconciliationBoundary.ORDERS_TO_PAYMENTS: "Orders ↔ Payments",
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: "Payments ↔ Gateway Settlements",
    ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS: (
        "Gateway Settlements ↔ Bank Transactions"
    ),
}

_BOUNDARY_RECORD_TYPES: dict[ReconciliationBoundary, tuple[tuple[str, ...], tuple[str, ...]]] = {
    ReconciliationBoundary.ORDERS_TO_PAYMENTS: (
        ("CanonicalOrder",),
        ("CanonicalPaymentEvent",),
    ),
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: (
        ("CanonicalPaymentEvent",),
        ("CanonicalSettlementBatch", "CanonicalSettlementLine"),
    ),
    ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS: (
        ("CanonicalSettlementBatch",),
        ("CanonicalBankTransaction",),
    ),
}


class BoundaryDisposition(StrEnum):
    """The three approved boundary-level dispositions.

    The values are the approved stored wording. Exactly one disposition applies
    to each eligible comparison unit at its declared boundary.
    """

    CONFIRMED_MATCH = "Confirmed Match"
    AMBIGUOUS_CANDIDATE = "Ambiguous Candidate"
    UNMATCHED_EXCEPTION = "Unmatched / Exception"


class ProvenanceSource(StrEnum):
    """The producing code path recorded with every boundary outcome.

    The values are fixed by `ADR-011`: `caller_declared` states an explicit
    caller-supplied disposition that implies no evaluation, while
    `engine_evaluated` states a disposition produced by matching evaluation.
    """

    CALLER_DECLARED = "caller_declared"
    ENGINE_EVALUATED = "engine_evaluated"


class RelationshipComposition(StrEnum):
    """Declared composition of a comparison unit."""

    ONE_TO_ONE = "1:1"
    ONE_TO_MANY = "1:N"
    MANY_TO_ONE = "N:1"


class MemberSide(StrEnum):
    """Which stage of the boundary a member record belongs to.

    The side names the stage order of the boundary and carries no preference,
    ranking, or selection meaning.
    """

    FIRST_STAGE = "first_stage"
    SECOND_STAGE = "second_stage"


class UnitEligibility(StrEnum):
    """Declared eligibility state of a comparison unit. No eligibility rule is encoded."""

    ELIGIBLE = "Eligible"
    INELIGIBLE = "Ineligible"
    UNDETERMINED = "Undetermined"


@dataclass(frozen=True)
class ComparisonUnitMember:
    """One canonical record taking part in a comparison unit."""

    canonical_record_id: uuid.UUID
    canonical_record_type: str
    side: MemberSide

    def __post_init__(self) -> None:
        _require(
            self.canonical_record_type in CANONICAL_RECORD_TYPE_NAMES,
            f"unsupported canonical record type: {self.canonical_record_type!r}",
        )


@dataclass(frozen=True)
class ComparisonUnit:
    """One item evaluated at one declared boundary.

    The unit preserves its member composition for `1:1`, `1:N`, and `N:1`
    shapes. It holds no expected amount, expected date, tolerance, candidate
    list, rank, or score.
    """

    comparison_unit_id: uuid.UUID
    run_id: uuid.UUID
    boundary: ReconciliationBoundary
    composition: RelationshipComposition
    eligibility: UnitEligibility
    members: tuple[ComparisonUnitMember, ...]
    eligibility_basis: str | None = None

    def __post_init__(self) -> None:
        _require_text(self.eligibility_basis, "eligibility_basis")
        _require(len(self.members) > 0, "a comparison unit requires at least one member")
        record_ids = [member.canonical_record_id for member in self.members]
        _require(
            len(record_ids) == len(set(record_ids)),
            "a comparison unit must not repeat a canonical record",
        )
        for member in self.members:
            allowed = (
                self.boundary.first_stage_record_types
                if member.side is MemberSide.FIRST_STAGE
                else self.boundary.second_stage_record_types
            )
            _require(
                member.canonical_record_type in allowed,
                f"record type {member.canonical_record_type!r} does not belong to the "
                f"{member.side.value} side of {self.boundary.label}",
            )

        first_stage = self.first_stage_members
        second_stage = self.second_stage_members
        _require(
            len(first_stage) > 0 and len(second_stage) > 0,
            "a comparison unit requires at least one member on each side of its boundary",
        )
        if self.composition is RelationshipComposition.ONE_TO_ONE:
            _require(
                len(first_stage) == 1 and len(second_stage) == 1,
                "a 1:1 comparison unit requires exactly one member on each side",
            )
        elif self.composition is RelationshipComposition.ONE_TO_MANY:
            _require(
                len(first_stage) == 1 and len(second_stage) >= 2,
                "a 1:N comparison unit requires one first-stage member and at least two "
                "second-stage members",
            )
        else:
            _require(
                len(second_stage) == 1 and len(first_stage) >= 2,
                "an N:1 comparison unit requires one second-stage member and at least two "
                "first-stage members",
            )

    @property
    def first_stage_members(self) -> tuple[ComparisonUnitMember, ...]:
        return tuple(member for member in self.members if member.side is MemberSide.FIRST_STAGE)

    @property
    def second_stage_members(self) -> tuple[ComparisonUnitMember, ...]:
        return tuple(member for member in self.members if member.side is MemberSide.SECOND_STAGE)

    @property
    def member_record_ids(self) -> frozenset[uuid.UUID]:
        return frozenset(member.canonical_record_id for member in self.members)


@dataclass(frozen=True)
class BoundaryOutcome:
    """One boundary-level disposition for one comparison unit.

    The outcome needs a mandatory provenance source and a reason category or an
    explicit unresolved marker. The contract has no rank, score, confidence,
    priority, or selected-candidate field, so arbitrary candidate selection
    cannot be recorded.
    """

    boundary_outcome_id: uuid.UUID
    run_id: uuid.UUID
    boundary: ReconciliationBoundary
    disposition: BoundaryDisposition
    disposition_provenance: ProvenanceSource
    reason_code: str | None = None
    unresolved_marker: str | None = None

    def __post_init__(self) -> None:
        _require_provenance(self.disposition_provenance)
        _require_text(self.reason_code, "reason_code")
        _require_text(self.unresolved_marker, "unresolved_marker")
        _require(
            self.reason_code is not None or self.unresolved_marker is not None,
            "a boundary outcome requires a reason_code or an unresolved_marker",
        )


def _validate_composition_members(
    *,
    owner_label: str,
    run_id: uuid.UUID,
    outcome_id: uuid.UUID,
    member_record_ids: tuple[uuid.UUID, ...],
) -> None:
    _require(
        len(member_record_ids) > 0,
        f"a {owner_label} requires at least one member canonical record",
    )
    _require(
        len(member_record_ids) == len(set(member_record_ids)),
        f"a {owner_label} must not repeat a canonical record",
    )
    _require(run_id is not None and outcome_id is not None, f"a {owner_label} requires an outcome")


@dataclass(frozen=True)
class MatchGroup:
    """Confirmed composition associated with one `Confirmed Match` outcome only."""

    match_group_id: uuid.UUID
    run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    member_record_ids: tuple[uuid.UUID, ...]

    def __post_init__(self) -> None:
        _validate_composition_members(
            owner_label="match group",
            run_id=self.run_id,
            outcome_id=self.boundary_outcome_id,
            member_record_ids=self.member_record_ids,
        )


@dataclass(frozen=True)
class CandidateSet:
    """Unresolved candidate composition associated with one `Ambiguous Candidate` outcome.

    The set preserves every plausible candidate. It has no rank, score,
    preference, or selected-candidate field, and it cannot be converted into a
    match group.
    """

    candidate_set_id: uuid.UUID
    run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    member_record_ids: tuple[uuid.UUID, ...]

    def __post_init__(self) -> None:
        _validate_composition_members(
            owner_label="candidate set",
            run_id=self.run_id,
            outcome_id=self.boundary_outcome_id,
            member_record_ids=self.member_record_ids,
        )


def _validate_disposition_composition(
    *,
    disposition: BoundaryDisposition,
    match_group: MatchGroup | None,
    candidate_set: CandidateSet | None,
) -> None:
    """Validate that composition matches the declared disposition."""
    _require(
        isinstance(disposition, BoundaryDisposition),
        f"unsupported boundary disposition: {disposition!r}",
    )
    if disposition is BoundaryDisposition.CONFIRMED_MATCH:
        _require(match_group is not None, "a Confirmed Match requires a match group")
        _require(candidate_set is None, "a Confirmed Match must not carry a candidate set")
    elif disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
        _require(candidate_set is not None, "an Ambiguous Candidate requires a candidate set")
        _require(match_group is None, "an Ambiguous Candidate must not carry a match group")
    else:
        _require(
            match_group is None and candidate_set is None,
            "an Unmatched / Exception outcome carries neither a match group nor a candidate set",
        )


@dataclass(frozen=True)
class BoundaryEvaluation:
    """One unit, its outcome, and the composition that the disposition allows.

    A `Confirmed Match` carries one match group and no candidate set. An
    `Ambiguous Candidate` carries one candidate set and no match group. An
    `Unmatched / Exception` carries neither. Composition members must belong to
    the evaluated unit.
    """

    unit: ComparisonUnit
    outcome: BoundaryOutcome
    match_group: MatchGroup | None = None
    candidate_set: CandidateSet | None = None

    def __post_init__(self) -> None:
        _require(
            self.outcome.run_id == self.unit.run_id,
            "the outcome and the comparison unit must belong to the same run",
        )
        _require(
            self.outcome.boundary is self.unit.boundary,
            "the outcome boundary must match the comparison unit boundary",
        )

        _validate_disposition_composition(
            disposition=self.outcome.disposition,
            match_group=self.match_group,
            candidate_set=self.candidate_set,
        )

        for owner_label, owner in (
            ("match group", self.match_group),
            ("candidate set", self.candidate_set),
        ):
            if owner is None:
                continue
            _require(
                owner.run_id == self.unit.run_id,
                f"the {owner_label} must belong to the comparison unit run",
            )
            _require(
                owner.boundary_outcome_id == self.outcome.boundary_outcome_id,
                f"the {owner_label} must belong to the recorded boundary outcome",
            )
            _require(
                set(owner.member_record_ids) <= self.unit.member_record_ids,
                f"every {owner_label} member must belong to the evaluated comparison unit",
            )


@dataclass(frozen=True)
class BoundaryOutcomeDraft:
    """One provenance-bearing outcome declaration awaiting persistence.

    The draft carries the explicit provenance source and optional
    disposition-aligned composition. It does not know the stored comparison
    unit boundary or its member set; the repository validates those against the
    stored unit before inserting the outcome.
    """

    boundary_outcome_id: uuid.UUID
    run_id: uuid.UUID
    comparison_unit_id: uuid.UUID
    disposition: BoundaryDisposition
    disposition_provenance: ProvenanceSource
    reason_code: str | None = None
    unresolved_marker: str | None = None
    match_group: MatchGroup | None = None
    candidate_set: CandidateSet | None = None

    def __post_init__(self) -> None:
        _require_provenance(self.disposition_provenance)
        _require_text(self.reason_code, "reason_code")
        _require_text(self.unresolved_marker, "unresolved_marker")
        _require(
            self.reason_code is not None or self.unresolved_marker is not None,
            "a boundary outcome requires a reason_code or an unresolved_marker",
        )
        _validate_disposition_composition(
            disposition=self.disposition,
            match_group=self.match_group,
            candidate_set=self.candidate_set,
        )
        for owner_label, owner in (
            ("match group", self.match_group),
            ("candidate set", self.candidate_set),
        ):
            if owner is None:
                continue
            _require(
                owner.run_id == self.run_id,
                f"the {owner_label} must belong to the outcome run",
            )
            _require(
                owner.boundary_outcome_id == self.boundary_outcome_id,
                f"the {owner_label} must belong to the recorded boundary outcome",
            )


class EvidenceTargetKind(StrEnum):
    """Target kinds that exist in the current persistence layer.

    The approved physical design also names financial discrepancy conditions and
    run comparisons as targets. Those structures do not exist in the code yet,
    so this vocabulary stays at the implemented targets and grows only when a
    structure is built.
    """

    SOURCE_FILE = "source_file"
    RAW_SOURCE_RECORD = "raw_source_record"
    VALIDATION_RESULT = "validation_result"
    CANONICAL_RECORD = "canonical_record"
    COMPARISON_UNIT = "comparison_unit"
    RECONCILIATION_RUN = "reconciliation_run"


class EvidenceMarkerKind(StrEnum):
    """Explicit evidence availability and consistency states."""

    AVAILABLE = "available"
    MISSING = "missing"
    UNAVAILABLE = "unavailable"
    CONTRADICTORY = "contradictory"
    UNRESOLVED = "unresolved"


@dataclass(frozen=True)
class EvidenceReference:
    """One reference from an evidence packet to one existing preserved or derived target."""

    target_kind: EvidenceTargetKind
    target_id: uuid.UUID
    cited_location: str | None = None
    cited_value_context: str | None = None

    def __post_init__(self) -> None:
        _require_text(self.cited_location, "cited_location")
        _require_text(self.cited_value_context, "cited_value_context")


@dataclass(frozen=True)
class EvidenceMarker:
    """One explicit missing, unavailable, contradictory, or unresolved evidence note.

    A missing target is recorded as a marker, never as a fabricated reference.
    """

    marker_kind: EvidenceMarkerKind
    marker_context: str
    related_reference_index: int | None = None

    def __post_init__(self) -> None:
        _require(bool(self.marker_context.strip()), "marker_context must not be blank")
        _require(
            self.related_reference_index is None or self.related_reference_index >= 0,
            "related_reference_index must not be negative",
        )


@dataclass(frozen=True)
class EvidencePacket:
    """Evidence artifact assembled for one boundary outcome.

    Packet completeness proves that required elements or explicit markers are
    present. It never proves evidence sufficiency.
    """

    evidence_packet_id: uuid.UUID
    run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    assembled_at: datetime
    references: tuple[EvidenceReference, ...] = ()
    markers: tuple[EvidenceMarker, ...] = ()

    def __post_init__(self) -> None:
        _require(
            self.assembled_at.tzinfo is not None,
            "evidence packet assembly time must carry a time zone",
        )
        for marker in self.markers:
            index = marker.related_reference_index
            _require(
                index is None or index < len(self.references),
                "a marker related_reference_index must point at a reference in this packet",
            )


@dataclass(frozen=True)
class UnresolvedMatchingParameter:
    """One matching parameter that stays unresolved under the approved design."""

    name: str
    open_questions: tuple[str, ...]

    def __post_init__(self) -> None:
        _require(bool(self.name.strip()), "unresolved matching parameter name must not be blank")
        _require(
            len(self.open_questions) > 0,
            "an unresolved matching parameter must cite its governing open questions",
        )


UNRESOLVED_MATCHING_PARAMETERS: tuple[UnresolvedMatchingParameter, ...] = (
    UnresolvedMatchingParameter(name="final_matching_rules", open_questions=("OQ-004",)),
    UnresolvedMatchingParameter(name="comparison_unit_definitions", open_questions=("OQ-004",)),
    UnresolvedMatchingParameter(name="candidate_selection_criteria", open_questions=("OQ-004",)),
    UnresolvedMatchingParameter(name="ambiguity_criteria", open_questions=("OQ-004",)),
    UnresolvedMatchingParameter(
        name="amount_and_date_tolerances", open_questions=("OQ-004", "OQ-022")
    ),
    UnresolvedMatchingParameter(name="matching_priority_and_ranking", open_questions=("OQ-004",)),
)


@dataclass(frozen=True)
class MatchingRunContext:
    """Declared run context for one matching execution.

    The context binds a run to one snapshot, one rule/configuration version, and
    a declared boundary set. The unresolved parameter list is required and stays
    explicit, so a run never presents matched rules as approved.
    """

    run_id: uuid.UUID
    snapshot_id: uuid.UUID
    rule_version_id: uuid.UUID
    rule_version_label: str
    boundaries: tuple[ReconciliationBoundary, ...]
    unresolved_parameters: tuple[UnresolvedMatchingParameter, ...] = UNRESOLVED_MATCHING_PARAMETERS
    provisional_label: str | None = None

    def __post_init__(self) -> None:
        _require(bool(self.rule_version_label.strip()), "rule_version_label must not be blank")
        _require_text(self.provisional_label, "provisional_label")
        _require(len(self.boundaries) > 0, "a matching run requires at least one boundary")
        _require(
            len(self.boundaries) == len(set(self.boundaries)),
            "a matching run must not declare the same boundary twice",
        )
        _require(
            len(self.unresolved_parameters) > 0,
            "a matching run must preserve its unresolved parameters explicitly",
        )

    def validate_unit(self, unit: ComparisonUnit) -> None:
        """Reject a unit from another run or from an undeclared boundary."""
        _require(
            unit.run_id == self.run_id,
            "the comparison unit belongs to another run",
        )
        _require(
            unit.boundary in self.boundaries,
            f"the boundary {unit.boundary.label} is not declared for this run",
        )

    def validate_evaluation(self, evaluation: BoundaryEvaluation) -> None:
        """Reject an evaluation whose unit is outside this run context."""
        self.validate_unit(evaluation.unit)


__all__ = [
    "CANONICAL_RECORD_TYPE_NAMES",
    "UNRESOLVED_MATCHING_PARAMETERS",
    "BoundaryDisposition",
    "BoundaryEvaluation",
    "BoundaryOutcome",
    "BoundaryOutcomeDraft",
    "CandidateSet",
    "ComparisonUnit",
    "ComparisonUnitMember",
    "EvidenceMarker",
    "EvidenceMarkerKind",
    "EvidencePacket",
    "EvidenceReference",
    "EvidenceTargetKind",
    "MatchGroup",
    "MatchingContractError",
    "MatchingError",
    "MatchingRunContext",
    "MemberSide",
    "ProvenanceSource",
    "ReconciliationBoundary",
    "RelationshipComposition",
    "UnitEligibility",
    "UnresolvedMatchingParameter",
]
