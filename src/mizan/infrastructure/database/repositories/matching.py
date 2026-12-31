"""Insert-only persistence for declared matching structure.

This module stores declared structural facts: one matching run, comparison units
and their members, boundary outcomes, match groups, candidate sets, and evidence
packets with their shared reference targets. It applies no matching rule, no
candidate generation, no ranking, no tolerance, and no eligibility rule, and it
never writes to a source or canonical record.

Database constraints enforce the same-run, one-only, and target-integrity rules
that plain columns can express. The rules that need more than one table are
enforced here, inside one transaction, before any row is written:

* a unit has at least one member and every member sits on a boundary-compatible
  side of the unit;
* the declared composition agrees with the real member counts;
* an outcome exists only for an eligible unit, with one boundary per unit;
* a match group exists only for `Confirmed Match`, a candidate set only for
  `Ambiguous Candidate`, they never share an outcome, and their members belong to
  the evaluated unit;
* an evidence packet belongs to exactly one outcome, and each reference resolves
  to exactly one existing target inside the run context.

The only update path is matching run finalization. It changes `run_status`,
`finalized_at`, and `limitation_context` on the parent run and nothing else. No
other update or delete operation is exposed for any structure here.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryEvaluation,
    BoundaryOutcomeDraft,
    ComparisonUnit,
    EvidencePacket,
    EvidenceReference,
    EvidenceTargetKind,
    MatchingContractError,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.contracts import (
    ComparisonUnitMember as ComparisonUnitMemberContract,
)
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalRecord,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RawSourceRecord,
    RuleConfigurationVersion,
    SourceFile,
    ValidationResult,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    CandidateSet,
    CandidateSetMember,
    ComparisonUnitMember,
    EvidenceMarker,
    MatchGroup,
    MatchGroupMember,
    MatchingRun,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.matching import ComparisonUnit as ComparisonUnitModel
from mizan.infrastructure.database.models.matching import EvidencePacket as EvidencePacketModel
from mizan.infrastructure.database.models.matching import (
    EvidenceReference as EvidenceReferenceModel,
)
from mizan.infrastructure.processing.matching_rules import validate_matching_rule_payload


class MatchingPersistenceError(RuntimeError):
    """Base error for matching persistence operations."""


class MatchingIntegrityError(MatchingPersistenceError):
    """Raised when declared matching structure violates a persistence invariant."""


class MatchingRunStateError(MatchingPersistenceError):
    """Raised when a matching run is missing or is no longer writable."""


@dataclass(frozen=True)
class NewMatchingRun:
    """One matching execution to register against a canonical context."""

    matching_run_id: uuid.UUID
    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    boundaries: tuple[ReconciliationBoundary, ...]
    started_at: datetime


@dataclass(frozen=True)
class MatchingRunRecord:
    """Read view of one stored matching run and its resolved context."""

    matching_run_id: uuid.UUID
    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    rule_version_label: str
    rule_version_provisional_label: str | None
    declared_boundaries: tuple[str, ...]
    run_status: str
    started_at: datetime
    finalized_at: datetime | None
    limitation_context: dict[str, object] | None = None


@dataclass(frozen=True)
class MatchingRunListRecord:
    """Operator catalogue view of one matching run and its readable labels."""

    matching_run_id: uuid.UUID
    snapshot_id: uuid.UUID
    snapshot_reference: str | None
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    rule_version_label: str
    rule_version_provisional_label: str | None
    declared_boundaries: tuple[str, ...]
    run_status: str
    started_at: datetime
    finalized_at: datetime | None


@dataclass(frozen=True)
class FinalizedMatchingRunRecord:
    """Identity, terminal status, limitation context, and coverage after finalization."""

    matching_run_id: uuid.UUID
    run_status: str
    finalized_at: datetime
    limitation_context: dict[str, object] | None
    outcome_ids: tuple[uuid.UUID, ...]
    total_units: int
    eligible_units: int
    undetermined_units: int
    engine_evaluated_eligible_units: int
    caller_declared_outcomes: int


@dataclass(frozen=True)
class RecordedBoundaryOutcomeRecord:
    """Identity, explicit provenance, and timestamp returned after outcome insertion."""

    boundary_outcome_id: uuid.UUID
    matching_run_id: uuid.UUID
    comparison_unit_id: uuid.UUID
    boundary: str
    disposition: str
    disposition_provenance: str
    reason_code: str | None
    unresolved_marker: str | None
    recorded_at: datetime
    match_group_id: uuid.UUID | None = None
    candidate_set_id: uuid.UUID | None = None
    composition_member_record_ids: tuple[uuid.UUID, ...] = ()


@dataclass(frozen=True)
class ComparisonUnitRead:
    """Read view of one stored comparison unit, including one-sided units."""

    comparison_unit_id: uuid.UUID
    matching_run_id: uuid.UUID
    boundary: ReconciliationBoundary
    composition: RelationshipComposition
    eligibility: UnitEligibility
    eligibility_basis: str | None
    recorded_at: datetime
    members: tuple[ComparisonUnitMemberContract, ...]


@dataclass(frozen=True)
class BoundaryOutcomeRead:
    """Read view of one stored boundary outcome with its comparison unit link."""

    boundary_outcome_id: uuid.UUID
    matching_run_id: uuid.UUID
    comparison_unit_id: uuid.UUID
    boundary: ReconciliationBoundary
    disposition: BoundaryDisposition
    disposition_provenance: ProvenanceSource
    reason_code: str | None
    unresolved_marker: str | None
    recorded_at: datetime
    evidence_packet_id: uuid.UUID | None = None


@dataclass(frozen=True)
class EvidenceReferenceRead:
    """Read view of one stored evidence reference and its resolved target."""

    evidence_reference_id: uuid.UUID
    target_kind: str
    target_id: uuid.UUID
    cited_location: str | None
    cited_value_context: str | None


@dataclass(frozen=True)
class EvidenceMarkerRead:
    """Read view of one stored evidence marker."""

    evidence_marker_id: uuid.UUID
    marker_kind: str
    marker_context: str | None
    related_reference_id: uuid.UUID | None


@dataclass(frozen=True)
class EvidencePacketRead:
    """Read view of one stored evidence packet and its references and markers."""

    evidence_packet_id: uuid.UUID
    matching_run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    assembled_at: datetime
    references: tuple[EvidenceReferenceRead, ...]
    markers: tuple[EvidenceMarkerRead, ...]


@dataclass(frozen=True)
class ResolvedMatchingContext:
    """Validated immutable context that one matching run executes against."""

    ingestion_run: ProcessingRun
    canonicalization_run: CanonicalizationRun


def _to_run_record(row: MatchingRun, rule_version: RuleConfigurationVersion) -> MatchingRunRecord:
    return MatchingRunRecord(
        matching_run_id=row.matching_run_id,
        snapshot_id=row.snapshot_id,
        ingestion_run_id=row.ingestion_run_id,
        canonicalization_run_id=row.canonicalization_run_id,
        rule_version_id=row.rule_version_id,
        rule_version_label=rule_version.version_label,
        rule_version_provisional_label=rule_version.provisional_label,
        declared_boundaries=tuple(row.declared_boundaries),
        run_status=row.run_status,
        started_at=row.started_at,
        finalized_at=row.finalized_at,
        limitation_context=row.limitation_context,
    )


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise MatchingIntegrityError(message)


def _require_settled_canonicalization_run(canonicalization_run: CanonicalizationRun) -> None:
    """Reject a canonicalization context that is still being written."""
    if canonicalization_run.run_status == "RUNNING":
        raise MatchingRunStateError(
            f"canonicalization run {canonicalization_run.canonicalization_run_id} "
            "is still RUNNING and holds no settled canonical context"
        )


def _resolve_context(
    session: Session,
    *,
    snapshot_id: uuid.UUID,
    ingestion_run_id: uuid.UUID,
    canonicalization_run_id: uuid.UUID,
) -> ResolvedMatchingContext:
    """Verify the declared ingestion run, snapshot, and canonicalization context."""
    canonicalization_run = session.get(CanonicalizationRun, canonicalization_run_id)
    if canonicalization_run is None:
        raise MatchingRunStateError(f"canonicalization run not found: {canonicalization_run_id}")
    if canonicalization_run.ingestion_run_id != ingestion_run_id:
        raise MatchingIntegrityError(
            "the canonicalization run does not belong to the declared ingestion run"
        )
    _require_settled_canonicalization_run(canonicalization_run)

    ingestion_run = session.get(ProcessingRun, ingestion_run_id)
    if ingestion_run is None:
        raise MatchingRunStateError(f"ingestion run not found: {ingestion_run_id}")
    if ingestion_run.snapshot_id != snapshot_id:
        raise MatchingIntegrityError("the ingestion run does not belong to the declared snapshot")

    return ResolvedMatchingContext(
        ingestion_run=ingestion_run,
        canonicalization_run=canonicalization_run,
    )


def _insert_run(
    session: Session,
    *,
    matching_run_id: uuid.UUID,
    snapshot_id: uuid.UUID,
    context: ResolvedMatchingContext,
    rule_version_id: uuid.UUID,
    boundaries: tuple[ReconciliationBoundary, ...],
    started_at: datetime,
) -> MatchingRun:
    row = MatchingRun(
        matching_run_id=matching_run_id,
        snapshot_id=snapshot_id,
        ingestion_run_id=context.ingestion_run.run_id,
        canonicalization_run_id=context.canonicalization_run.canonicalization_run_id,
        rule_version_id=rule_version_id,
        declared_boundaries=[boundary.value for boundary in boundaries],
        run_status="RUNNING",
        started_at=started_at,
        finalized_at=None,
    )
    session.add(row)
    session.flush()
    return row


def _insert_unit(
    session: Session,
    *,
    run: MatchingRun,
    unit: ComparisonUnit,
    recorded_at: datetime,
) -> None:
    session.add(
        ComparisonUnitModel(
            comparison_unit_id=unit.comparison_unit_id,
            matching_run_id=run.matching_run_id,
            boundary=unit.boundary.value,
            composition=unit.composition.value,
            eligibility_state=unit.eligibility.value,
            eligibility_basis=unit.eligibility_basis,
            recorded_at=recorded_at,
        )
    )
    session.flush()
    session.add_all(
        [
            ComparisonUnitMember(
                matching_run_id=run.matching_run_id,
                canonicalization_run_id=run.canonicalization_run_id,
                comparison_unit_id=unit.comparison_unit_id,
                canonical_record_id=member.canonical_record_id,
            )
            for member in unit.members
        ]
    )
    session.flush()


def _get_run_for_update(session: Session, matching_run_id: uuid.UUID) -> MatchingRun:
    """Lock the parent matching run row before any writability check or child write."""
    run = session.scalars(
        select(MatchingRun).where(MatchingRun.matching_run_id == matching_run_id).with_for_update()
    ).one_or_none()
    if run is None:
        raise MatchingRunStateError(f"matching run not found: {matching_run_id}")
    return run


def _require_writable(run: MatchingRun) -> None:
    if run.run_status != "RUNNING" or run.finalized_at is not None:
        raise MatchingRunStateError(
            f"matching run {run.matching_run_id} is not RUNNING and accepts no new results"
        )


def _reject_legacy_writes_for_validated_matching_rule(
    session: Session,
    run: MatchingRun,
) -> None:
    """Block legacy recording paths on runs bound to a validated Phase 8.8 rule."""
    rule_version = session.get(RuleConfigurationVersion, run.rule_version_id)
    if rule_version is None:
        raise MatchingRunStateError(f"rule configuration version not found: {run.rule_version_id}")
    try:
        validate_matching_rule_payload(
            rule_version.definition_payload,
            configuration_format_version=rule_version.configuration_format_version,
        )
    except MatchingRuleValidationError:
        return
    raise MatchingIntegrityError(
        f"matching run {run.matching_run_id} uses a validated Phase 8.8 matching rule; "
        "comparison units, outcomes, and evidence must be recorded through the engine "
        "persistence path"
    )


def _as_side(side: object) -> MemberSide:
    """Return the declared member side, or reject a value that is not one."""
    _require(isinstance(side, MemberSide), f"unknown comparison unit member side: {side!r}")
    return side  # type: ignore[return-value]


def _load_canonical_records(
    session: Session,
    canonical_record_ids: tuple[uuid.UUID, ...],
) -> dict[uuid.UUID, CanonicalRecord]:
    records = session.scalars(
        select(CanonicalRecord).where(CanonicalRecord.canonical_record_id.in_(canonical_record_ids))
    ).all()
    return {record.canonical_record_id: record for record in records}


def _check_member_sides(
    *,
    boundary: ReconciliationBoundary,
    members: tuple[tuple[uuid.UUID, str, MemberSide], ...],
    canonicalization_run_id: uuid.UUID,
    records: dict[uuid.UUID, CanonicalRecord],
) -> None:
    """Reject a missing record, a foreign-run record, or a wrong-side member."""
    for canonical_record_id, declared_type, declared_side in members:
        side = _as_side(declared_side)
        record = records.get(canonical_record_id)
        _require(record is not None, f"canonical record not found: {canonical_record_id}")
        assert record is not None  # narrowed by the check above
        _require(
            record.canonicalization_run_id == canonicalization_run_id,
            f"canonical record {canonical_record_id} does not belong to the matching "
            "run's canonicalization context",
        )
        _require(
            record.canonical_record_type == declared_type,
            f"canonical record {canonical_record_id} has type "
            f"{record.canonical_record_type!r}, not {declared_type!r}",
        )
        allowed = (
            boundary.first_stage_record_types
            if side is MemberSide.FIRST_STAGE
            else boundary.second_stage_record_types
        )
        _require(
            record.canonical_record_type in allowed,
            f"canonical record type {record.canonical_record_type!r} does not belong to the "
            f"{side.value} side of {boundary.label}",
        )


def _check_composition_counts(
    *,
    boundary: ReconciliationBoundary,
    composition: RelationshipComposition,
    members: tuple[tuple[uuid.UUID, str, MemberSide], ...],
) -> None:
    """Reject a composition that disagrees with the real member counts per side."""
    record_ids = [member[0] for member in members]
    _require(len(record_ids) > 0, "a comparison unit requires at least one member")
    _require(
        len(record_ids) == len(set(record_ids)),
        "a comparison unit must not repeat a canonical record",
    )
    sides = [_as_side(member[2]) for member in members]
    first_stage = sum(1 for side in sides if side is MemberSide.FIRST_STAGE)
    second_stage = len(sides) - first_stage
    _require(
        first_stage > 0 and second_stage > 0,
        f"a comparison unit requires at least one member on each side of {boundary.label}",
    )
    if composition is RelationshipComposition.ONE_TO_ONE:
        _require(
            first_stage == 1 and second_stage == 1,
            "a 1:1 comparison unit requires exactly one member on each side",
        )
    elif composition is RelationshipComposition.ONE_TO_MANY:
        _require(
            first_stage == 1 and second_stage >= 2,
            "a 1:N comparison unit requires one first-stage member and at least two "
            "second-stage members",
        )
    else:
        _require(
            second_stage == 1 and first_stage >= 2,
            "an N:1 comparison unit requires one second-stage member and at least two "
            "first-stage members",
        )


def _check_timezone(value: datetime, field_name: str) -> None:
    _require(value.tzinfo is not None, f"{field_name} must carry a time zone")


def _finalization_coverage(
    units: tuple[ComparisonUnitModel, ...],
    outcomes: tuple[BoundaryOutcome, ...],
) -> dict[str, object]:
    """Summarize declared structure only; caller-declared never counts as evaluation."""
    eligible = [unit for unit in units if unit.eligibility_state == UnitEligibility.ELIGIBLE.value]
    undetermined = [
        unit for unit in units if unit.eligibility_state == UnitEligibility.UNDETERMINED.value
    ]
    engine_evaluated_unit_ids = {
        outcome.comparison_unit_id
        for outcome in outcomes
        if outcome.disposition_provenance == ProvenanceSource.ENGINE_EVALUATED.value
    }
    engine_evaluated_eligible = [
        unit for unit in eligible if unit.comparison_unit_id in engine_evaluated_unit_ids
    ]
    caller_declared = sum(
        1
        for outcome in outcomes
        if outcome.disposition_provenance == ProvenanceSource.CALLER_DECLARED.value
    )
    return {
        "total_units": len(units),
        "eligible_units": len(eligible),
        "undetermined_units": len(undetermined),
        "engine_evaluated_eligible_units": len(engine_evaluated_eligible),
        "caller_declared_outcomes": caller_declared,
    }


def _derive_final_status(
    *,
    units: tuple[ComparisonUnitModel, ...],
    outcomes: tuple[BoundaryOutcome, ...],
    execution_failure: str | None,
) -> tuple[str, dict[str, object] | None]:
    """Derive the approved terminal status and its structural limitation context."""
    coverage = _finalization_coverage(units, outcomes)

    if execution_failure is not None:
        return "FAILED", {
            "status": "FAILED",
            "structural_reasons": [{"code": "explicit_execution_failure"}],
            "execution_failure": {"message": execution_failure},
            "coverage": coverage,
        }

    undetermined_units = [
        unit for unit in units if unit.eligibility_state == UnitEligibility.UNDETERMINED.value
    ]
    eligible_units = [
        unit for unit in units if unit.eligibility_state == UnitEligibility.ELIGIBLE.value
    ]
    engine_evaluated_unit_ids = {
        outcome.comparison_unit_id
        for outcome in outcomes
        if outcome.disposition_provenance == ProvenanceSource.ENGINE_EVALUATED.value
    }
    unevaluated_eligible_units = [
        unit for unit in eligible_units if unit.comparison_unit_id not in engine_evaluated_unit_ids
    ]

    structural_reasons: list[dict[str, object]] = []
    if undetermined_units:
        structural_reasons.append(
            {
                "code": "undetermined_units_present",
                "unit_ids": [str(unit.comparison_unit_id) for unit in undetermined_units],
            }
        )
    if unevaluated_eligible_units:
        structural_reasons.append(
            {
                "code": "eligible_units_without_engine_evaluated_outcome",
                "unit_ids": [str(unit.comparison_unit_id) for unit in unevaluated_eligible_units],
            }
        )

    if structural_reasons:
        return "PARTIALLY_COMPLETED", {
            "status": "PARTIALLY_COMPLETED",
            "structural_reasons": structural_reasons,
            "coverage": coverage,
        }
    return "COMPLETED", None


def _read_unit_member(
    boundary: ReconciliationBoundary,
    canonical_record_id: uuid.UUID,
    canonical_record_type: str,
) -> ComparisonUnitMemberContract:
    if canonical_record_type in boundary.first_stage_record_types:
        side = MemberSide.FIRST_STAGE
    elif canonical_record_type in boundary.second_stage_record_types:
        side = MemberSide.SECOND_STAGE
    else:
        raise MatchingIntegrityError(
            f"member record type {canonical_record_type!r} does not belong to boundary "
            f"{boundary.value!r}"
        )
    return ComparisonUnitMemberContract(
        canonical_record_id=canonical_record_id,
        canonical_record_type=canonical_record_type,
        side=side,
    )


def _resolved_target_id(target: ReferenceTarget) -> uuid.UUID:
    """Return the single resolved identifier stored on one reference target."""
    for value in (
        target.source_file_id,
        target.raw_source_record_id,
        target.validation_result_id,
        target.canonical_record_id,
        target.comparison_unit_id,
        target.matching_run_id,
    ):
        if value is not None:
            return value
    raise MatchingIntegrityError(f"reference target {target.target_id} has no resolved identifier")


def _read_evidence_packet(session: Session, row: EvidencePacketModel) -> EvidencePacketRead:
    """Assemble one stored evidence packet with its references and markers."""
    reference_rows = list(
        session.scalars(
            select(EvidenceReferenceModel)
            .where(
                EvidenceReferenceModel.matching_run_id == row.matching_run_id,
                EvidenceReferenceModel.evidence_packet_id == row.evidence_packet_id,
            )
            .order_by(EvidenceReferenceModel.evidence_reference_id)
        ).all()
    )
    target_ids = tuple(reference.target_id for reference in reference_rows)
    targets = (
        {
            target.target_id: target
            for target in session.scalars(
                select(ReferenceTarget).where(ReferenceTarget.target_id.in_(target_ids))
            ).all()
        }
        if target_ids
        else {}
    )
    references: list[EvidenceReferenceRead] = []
    for reference in reference_rows:
        target = targets.get(reference.target_id)
        if target is None:
            raise MatchingIntegrityError(
                f"evidence reference {reference.evidence_reference_id} has no stored target"
            )
        references.append(
            EvidenceReferenceRead(
                evidence_reference_id=reference.evidence_reference_id,
                target_kind=target.target_kind,
                target_id=_resolved_target_id(target),
                cited_location=reference.cited_location,
                cited_value_context=reference.cited_value_context,
            )
        )
    marker_rows = list(
        session.scalars(
            select(EvidenceMarker)
            .where(
                EvidenceMarker.matching_run_id == row.matching_run_id,
                EvidenceMarker.evidence_packet_id == row.evidence_packet_id,
            )
            .order_by(EvidenceMarker.evidence_marker_id)
        ).all()
    )
    return EvidencePacketRead(
        evidence_packet_id=row.evidence_packet_id,
        matching_run_id=row.matching_run_id,
        boundary_outcome_id=row.boundary_outcome_id,
        assembled_at=row.assembled_at,
        references=tuple(references),
        markers=tuple(
            EvidenceMarkerRead(
                evidence_marker_id=marker.evidence_marker_id,
                marker_kind=marker.marker_kind,
                marker_context=marker.marker_context,
                related_reference_id=marker.related_reference_id,
            )
            for marker in marker_rows
        ),
    )


def _owns_outcome(session: Session, model: type[object], boundary_outcome_id: uuid.UUID) -> bool:
    """Return True when the composition table already owns the given outcome."""
    rows = session.scalars(
        select(model).where(  # type: ignore[arg-type]
            model.boundary_outcome_id == boundary_outcome_id  # type: ignore[attr-defined]
        )
    ).all()
    return bool(rows)


class MatchingRepository:
    """Persist declared matching structure atomically. Insert, read, and finalize."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def register_run(self, run: NewMatchingRun) -> None:
        """Register one matching run bound to a canonical context and rule version."""
        _check_timezone(run.started_at, "started_at")
        _require(len(run.boundaries) > 0, "a matching run requires at least one boundary")
        _require(
            len(run.boundaries) == len(set(run.boundaries)),
            "a matching run must not declare the same boundary twice",
        )

        with session_scope(self._session_factory) as session:
            context = _resolve_context(
                session,
                snapshot_id=run.snapshot_id,
                ingestion_run_id=run.ingestion_run_id,
                canonicalization_run_id=run.canonicalization_run_id,
            )
            _insert_run(
                session,
                matching_run_id=run.matching_run_id,
                snapshot_id=run.snapshot_id,
                context=context,
                rule_version_id=run.rule_version_id,
                boundaries=run.boundaries,
                started_at=run.started_at,
            )

    def create_run(
        self,
        *,
        snapshot_id: uuid.UUID,
        ingestion_run_id: uuid.UUID,
        canonicalization_run_id: uuid.UUID,
        rule_version_id: uuid.UUID,
        boundaries: tuple[ReconciliationBoundary, ...],
        started_at: datetime,
    ) -> MatchingRunRecord:
        """Resolve the context and insert one new RUNNING matching run atomically."""
        _check_timezone(started_at, "started_at")
        _require(len(boundaries) > 0, "a matching run requires at least one boundary")
        _require(
            len(boundaries) == len(set(boundaries)),
            "a matching run must not declare the same boundary twice",
        )

        with session_scope(self._session_factory) as session:
            context = _resolve_context(
                session,
                snapshot_id=snapshot_id,
                ingestion_run_id=ingestion_run_id,
                canonicalization_run_id=canonicalization_run_id,
            )
            rule_version = session.get(RuleConfigurationVersion, rule_version_id)
            if rule_version is None:
                raise MatchingRunStateError(
                    f"rule configuration version not found: {rule_version_id}"
                )
            row = _insert_run(
                session,
                matching_run_id=uuid.uuid4(),
                snapshot_id=snapshot_id,
                context=context,
                rule_version_id=rule_version_id,
                boundaries=boundaries,
                started_at=started_at,
            )
            return _to_run_record(row, rule_version)

    def get_run(self, matching_run_id: uuid.UUID) -> MatchingRunRecord | None:
        """Read one stored matching run with its resolved context."""
        with self._session_factory() as session:
            row = session.get(MatchingRun, matching_run_id)
            if row is None:
                return None
            rule_version = session.get(RuleConfigurationVersion, row.rule_version_id)
            if rule_version is None:
                raise MatchingRunStateError(
                    f"rule configuration version not found: {row.rule_version_id}"
                )
            return _to_run_record(row, rule_version)

    def list_runs(self) -> tuple[MatchingRunListRecord, ...]:
        """Return every stored matching run, newest first, with readable labels."""
        with self._session_factory() as session:
            rows = session.execute(
                select(MatchingRun, RuleConfigurationVersion, InputSnapshot)
                .join(
                    RuleConfigurationVersion,
                    MatchingRun.rule_version_id == RuleConfigurationVersion.rule_version_id,
                )
                .outerjoin(InputSnapshot, MatchingRun.snapshot_id == InputSnapshot.snapshot_id)
                .order_by(MatchingRun.started_at.desc(), MatchingRun.matching_run_id.desc())
            ).all()
            records: list[MatchingRunListRecord] = []
            for run, rule_version, snapshot in rows:
                records.append(
                    MatchingRunListRecord(
                        matching_run_id=run.matching_run_id,
                        snapshot_id=run.snapshot_id,
                        snapshot_reference=(
                            snapshot.supplied_reference if snapshot is not None else None
                        ),
                        ingestion_run_id=run.ingestion_run_id,
                        canonicalization_run_id=run.canonicalization_run_id,
                        rule_version_id=run.rule_version_id,
                        rule_version_label=rule_version.version_label,
                        rule_version_provisional_label=rule_version.provisional_label,
                        declared_boundaries=tuple(run.declared_boundaries),
                        run_status=run.run_status,
                        started_at=run.started_at,
                        finalized_at=run.finalized_at,
                    )
                )
            return tuple(records)

    def list_comparison_units(self, matching_run_id: uuid.UUID) -> tuple[ComparisonUnitRead, ...]:
        """Read all comparison units and members of one run in deterministic order."""
        with self._session_factory() as session:
            unit_rows = list(
                session.scalars(
                    select(ComparisonUnitModel)
                    .where(ComparisonUnitModel.matching_run_id == matching_run_id)
                    .order_by(ComparisonUnitModel.boundary, ComparisonUnitModel.comparison_unit_id)
                ).all()
            )
            if not unit_rows:
                return ()
            member_rows = list(
                session.scalars(
                    select(ComparisonUnitMember)
                    .where(ComparisonUnitMember.matching_run_id == matching_run_id)
                    .order_by(
                        ComparisonUnitMember.comparison_unit_id,
                        ComparisonUnitMember.canonical_record_id,
                    )
                ).all()
            )
            record_ids = tuple({row.canonical_record_id for row in member_rows})
            record_types = {
                record_id: record_type
                for record_id, record_type in session.execute(
                    select(
                        CanonicalRecord.canonical_record_id,
                        CanonicalRecord.canonical_record_type,
                    ).where(CanonicalRecord.canonical_record_id.in_(record_ids))
                ).all()
            }
            members_by_unit: dict[uuid.UUID, list[tuple[uuid.UUID, str]]] = {}
            for row in member_rows:
                record_type = record_types.get(row.canonical_record_id)
                if record_type is None:
                    raise MatchingIntegrityError(
                        "comparison unit member references a missing canonical record: "
                        f"{row.canonical_record_id}"
                    )
                members_by_unit.setdefault(row.comparison_unit_id, []).append(
                    (row.canonical_record_id, record_type)
                )

            units: list[ComparisonUnitRead] = []
            for row in unit_rows:
                try:
                    boundary = ReconciliationBoundary(row.boundary)
                    members = tuple(
                        _read_unit_member(boundary, record_id, record_type)
                        for record_id, record_type in members_by_unit.get(
                            row.comparison_unit_id, []
                        )
                    )
                    units.append(
                        ComparisonUnitRead(
                            comparison_unit_id=row.comparison_unit_id,
                            matching_run_id=row.matching_run_id,
                            boundary=boundary,
                            composition=RelationshipComposition(row.composition),
                            eligibility=UnitEligibility(row.eligibility_state),
                            eligibility_basis=row.eligibility_basis,
                            recorded_at=row.recorded_at,
                            members=members,
                        )
                    )
                except (ValueError, MatchingContractError) as exc:
                    raise MatchingIntegrityError(
                        f"stored comparison unit {row.comparison_unit_id} is invalid: {exc}"
                    ) from exc
            return tuple(units)

    def list_boundary_outcomes(self, matching_run_id: uuid.UUID) -> tuple[BoundaryOutcomeRead, ...]:
        """Read all boundary outcomes of one run in deterministic order."""
        with self._session_factory() as session:
            outcome_rows = list(
                session.scalars(
                    select(BoundaryOutcome)
                    .where(BoundaryOutcome.matching_run_id == matching_run_id)
                    .order_by(
                        BoundaryOutcome.boundary,
                        BoundaryOutcome.comparison_unit_id,
                        BoundaryOutcome.boundary_outcome_id,
                    )
                ).all()
            )
            packet_rows = list(
                session.scalars(
                    select(EvidencePacketModel).where(
                        EvidencePacketModel.matching_run_id == matching_run_id
                    )
                ).all()
            )
        packet_by_outcome = {row.boundary_outcome_id: row.evidence_packet_id for row in packet_rows}
        outcomes: list[BoundaryOutcomeRead] = []
        for row in outcome_rows:
            try:
                outcomes.append(
                    BoundaryOutcomeRead(
                        boundary_outcome_id=row.boundary_outcome_id,
                        matching_run_id=row.matching_run_id,
                        comparison_unit_id=row.comparison_unit_id,
                        boundary=ReconciliationBoundary(row.boundary),
                        disposition=BoundaryDisposition(row.disposition),
                        disposition_provenance=ProvenanceSource(row.disposition_provenance),
                        reason_code=row.reason_code,
                        unresolved_marker=row.unresolved_marker,
                        recorded_at=row.recorded_at,
                        evidence_packet_id=packet_by_outcome.get(row.boundary_outcome_id),
                    )
                )
            except ValueError as exc:
                raise MatchingIntegrityError(
                    f"stored boundary outcome {row.boundary_outcome_id} is invalid: {exc}"
                ) from exc
        return tuple(outcomes)

    def list_evidence_packets(self, matching_run_id: uuid.UUID) -> tuple[EvidencePacketRead, ...]:
        """Read all evidence packets of one run in deterministic order."""
        with self._session_factory() as session:
            packet_rows = list(
                session.scalars(
                    select(EvidencePacketModel)
                    .where(EvidencePacketModel.matching_run_id == matching_run_id)
                    .order_by(
                        EvidencePacketModel.assembled_at,
                        EvidencePacketModel.evidence_packet_id,
                    )
                ).all()
            )
            return tuple(_read_evidence_packet(session, row) for row in packet_rows)

    def get_evidence_packet(
        self,
        matching_run_id: uuid.UUID,
        evidence_packet_id: uuid.UUID,
    ) -> EvidencePacketRead | None:
        """Read one evidence packet that belongs to the given matching run."""
        with self._session_factory() as session:
            row = session.get(EvidencePacketModel, evidence_packet_id)
            if row is None or row.matching_run_id != matching_run_id:
                return None
            return _read_evidence_packet(session, row)

    def create_comparison_unit(self, unit: ComparisonUnit, *, recorded_at: datetime) -> None:
        """Insert one comparison unit with its members in one transaction."""
        self.record_comparison_units((unit,), recorded_at=recorded_at)

    def record_comparison_units(
        self,
        units: Sequence[ComparisonUnit],
        *,
        recorded_at: datetime,
    ) -> None:
        """Insert declared comparison units with their members in one transaction."""
        _check_timezone(recorded_at, "recorded_at")
        batch = tuple(units)
        if not batch:
            return

        run_ids = {unit.run_id for unit in batch}
        _require(
            len(run_ids) == 1,
            "every comparison unit in one batch must belong to the same matching run",
        )
        unit_ids = [unit.comparison_unit_id for unit in batch]
        _require(
            len(unit_ids) == len(set(unit_ids)),
            "a comparison unit batch must not repeat a comparison unit identity",
        )

        members_by_unit = {}
        for unit in batch:
            members = tuple(
                (member.canonical_record_id, member.canonical_record_type, member.side)
                for member in unit.members
            )
            _check_composition_counts(
                boundary=unit.boundary,
                composition=unit.composition,
                members=members,
            )
            members_by_unit[unit.comparison_unit_id] = members

        with session_scope(self._session_factory) as session:
            run = _get_run_for_update(session, next(iter(run_ids)))
            _require_writable(run)
            _reject_legacy_writes_for_validated_matching_rule(session, run)

            records = _load_canonical_records(
                session,
                tuple(
                    canonical_record_id
                    for members in members_by_unit.values()
                    for canonical_record_id, _, _ in members
                ),
            )
            for unit in batch:
                _require(
                    unit.boundary.value in run.declared_boundaries,
                    f"the boundary {unit.boundary.label} is not declared for this matching run",
                )
                _check_member_sides(
                    boundary=unit.boundary,
                    members=members_by_unit[unit.comparison_unit_id],
                    canonicalization_run_id=run.canonicalization_run_id,
                    records=records,
                )
            for unit in batch:
                _insert_unit(session, run=run, unit=unit, recorded_at=recorded_at)

    def record_declared_boundary_outcomes(
        self,
        outcomes: Sequence[BoundaryOutcomeDraft],
        *,
        recorded_at: datetime,
    ) -> tuple[RecordedBoundaryOutcomeRecord, ...]:
        """Persist explicit provenance-bearing declared outcomes in one transaction.

        Each draft already carries its mandatory provenance source and any
        disposition-aligned composition. The repository validates the stored
        comparison unit, eligibility, unit membership of composition members,
        and one-outcome-per-unit before writing. It never infers or defaults
        provenance.
        """
        _check_timezone(recorded_at, "recorded_at")
        batch = tuple(outcomes)
        if not batch:
            return ()

        run_ids = {draft.run_id for draft in batch}
        _require(
            len(run_ids) == 1,
            "every declared boundary outcome in one batch must belong to the same " "matching run",
        )
        unit_ids = [draft.comparison_unit_id for draft in batch]
        _require(
            len(unit_ids) == len(set(unit_ids)),
            "a declared outcome batch must not repeat a comparison unit",
        )
        outcome_ids = [draft.boundary_outcome_id for draft in batch]
        _require(
            len(outcome_ids) == len(set(outcome_ids)),
            "a declared outcome batch must not repeat a boundary outcome identity",
        )
        _require(
            all(
                draft.disposition_provenance is ProvenanceSource.CALLER_DECLARED for draft in batch
            ),
            "the caller-declared recording path accepts only caller_declared provenance",
        )

        with session_scope(self._session_factory) as session:
            run = _get_run_for_update(session, next(iter(run_ids)))
            _require_writable(run)
            _reject_legacy_writes_for_validated_matching_rule(session, run)

            stored_units = {
                stored.comparison_unit_id: stored
                for stored in session.scalars(
                    select(ComparisonUnitModel).where(
                        ComparisonUnitModel.comparison_unit_id.in_(tuple(unit_ids))
                    )
                ).all()
            }
            existing_unit_ids = set(
                session.scalars(
                    select(BoundaryOutcome.comparison_unit_id).where(
                        BoundaryOutcome.matching_run_id == run.matching_run_id,
                        BoundaryOutcome.comparison_unit_id.in_(tuple(unit_ids)),
                    )
                ).all()
            )
            unit_members: dict[uuid.UUID, set[uuid.UUID]] = {}
            for unit_id in unit_ids:
                unit_members[unit_id] = set(
                    session.scalars(
                        select(ComparisonUnitMember.canonical_record_id).where(
                            ComparisonUnitMember.comparison_unit_id == unit_id
                        )
                    ).all()
                )

            for draft in batch:
                stored_unit = stored_units.get(draft.comparison_unit_id)
                if stored_unit is None:
                    raise MatchingIntegrityError(
                        f"comparison unit not found: {draft.comparison_unit_id}"
                    )
                _require(
                    stored_unit.matching_run_id == run.matching_run_id,
                    "the comparison unit belongs to another matching run",
                )
                _require(
                    stored_unit.eligibility_state == UnitEligibility.ELIGIBLE.value,
                    "a boundary outcome is recorded only for an eligible comparison unit",
                )
                _require(
                    draft.comparison_unit_id not in existing_unit_ids,
                    f"comparison unit {draft.comparison_unit_id} already holds a "
                    "boundary outcome",
                )
                _require(
                    not _owns_outcome(session, MatchGroup, draft.boundary_outcome_id)
                    and not _owns_outcome(session, CandidateSet, draft.boundary_outcome_id),
                    "a match group and a candidate set cannot both own the same outcome",
                )

                unit_member_ids = unit_members[draft.comparison_unit_id]
                _require(bool(unit_member_ids), "a stored comparison unit requires members")
                for owner_label, owner in (
                    ("match group", draft.match_group),
                    ("candidate set", draft.candidate_set),
                ):
                    if owner is None:
                        continue
                    _require(
                        set(owner.member_record_ids) <= unit_member_ids,
                        f"every {owner_label} member must belong to the evaluated unit",
                    )

            recorded: list[RecordedBoundaryOutcomeRecord] = []
            for draft in batch:
                stored_unit = stored_units[draft.comparison_unit_id]
                session.add(
                    BoundaryOutcome(
                        boundary_outcome_id=draft.boundary_outcome_id,
                        matching_run_id=run.matching_run_id,
                        comparison_unit_id=draft.comparison_unit_id,
                        boundary=stored_unit.boundary,
                        disposition=draft.disposition.value,
                        disposition_provenance=draft.disposition_provenance.value,
                        reason_code=draft.reason_code,
                        unresolved_marker=draft.unresolved_marker,
                        recorded_at=recorded_at,
                    )
                )
                session.flush()

                unit_member_ids = unit_members[draft.comparison_unit_id]
                match_group_id: uuid.UUID | None = None
                candidate_set_id: uuid.UUID | None = None
                composition_member_record_ids: tuple[uuid.UUID, ...] = ()
                if draft.disposition is BoundaryDisposition.CONFIRMED_MATCH:
                    assert draft.match_group is not None  # validated by the domain draft
                    match_group_id = draft.match_group.match_group_id
                    composition_member_record_ids = draft.match_group.member_record_ids
                    self._insert_owner(
                        session,
                        run=run,
                        outcome_id=draft.boundary_outcome_id,
                        owner_id=match_group_id,
                        member_record_ids=composition_member_record_ids,
                        unit_member_ids=unit_member_ids,
                        is_match_group=True,
                    )
                elif draft.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
                    assert draft.candidate_set is not None  # validated by the domain draft
                    candidate_set_id = draft.candidate_set.candidate_set_id
                    composition_member_record_ids = draft.candidate_set.member_record_ids
                    self._insert_owner(
                        session,
                        run=run,
                        outcome_id=draft.boundary_outcome_id,
                        owner_id=candidate_set_id,
                        member_record_ids=composition_member_record_ids,
                        unit_member_ids=unit_member_ids,
                        is_match_group=False,
                    )

                recorded.append(
                    RecordedBoundaryOutcomeRecord(
                        boundary_outcome_id=draft.boundary_outcome_id,
                        matching_run_id=run.matching_run_id,
                        comparison_unit_id=draft.comparison_unit_id,
                        boundary=stored_unit.boundary,
                        disposition=draft.disposition.value,
                        disposition_provenance=draft.disposition_provenance.value,
                        reason_code=draft.reason_code,
                        unresolved_marker=draft.unresolved_marker,
                        recorded_at=recorded_at,
                        match_group_id=match_group_id,
                        candidate_set_id=candidate_set_id,
                        composition_member_record_ids=composition_member_record_ids,
                    )
                )
            return tuple(recorded)

    def record_boundary_evaluation(
        self,
        evaluation: BoundaryEvaluation,
        *,
        recorded_at: datetime,
    ) -> None:
        """Insert one outcome and the composition its disposition allows."""
        _check_timezone(recorded_at, "recorded_at")
        unit = evaluation.unit
        outcome = evaluation.outcome

        _require(
            evaluation.match_group is None or evaluation.candidate_set is None,
            "a match group and a candidate set cannot both own the same outcome",
        )

        with session_scope(self._session_factory) as session:
            run = _get_run_for_update(session, unit.run_id)
            _require_writable(run)
            _reject_legacy_writes_for_validated_matching_rule(session, run)

            stored_unit = session.get(ComparisonUnitModel, unit.comparison_unit_id)
            if stored_unit is None:
                raise MatchingIntegrityError(
                    f"comparison unit not found: {unit.comparison_unit_id}"
                )
            _require(
                stored_unit.matching_run_id == run.matching_run_id,
                "the comparison unit belongs to another matching run",
            )
            _require(
                stored_unit.boundary == outcome.boundary.value,
                "the outcome boundary must match the stored comparison unit boundary",
            )
            _require(
                stored_unit.eligibility_state == UnitEligibility.ELIGIBLE.value,
                "a boundary outcome is recorded only for an eligible comparison unit",
            )

            existing_outcome = session.scalars(
                select(BoundaryOutcome).where(
                    BoundaryOutcome.matching_run_id == run.matching_run_id,
                    BoundaryOutcome.comparison_unit_id == unit.comparison_unit_id,
                )
            ).all()
            _require(
                not existing_outcome,
                f"comparison unit {unit.comparison_unit_id} already holds a boundary outcome",
            )

            unit_member_ids = set(
                session.scalars(
                    select(ComparisonUnitMember.canonical_record_id).where(
                        ComparisonUnitMember.comparison_unit_id == unit.comparison_unit_id
                    )
                ).all()
            )
            _require(bool(unit_member_ids), "a stored comparison unit requires members")

            _require(
                not _owns_outcome(session, MatchGroup, outcome.boundary_outcome_id)
                and not _owns_outcome(session, CandidateSet, outcome.boundary_outcome_id),
                "a match group and a candidate set cannot both own the same outcome",
            )

            session.add(
                BoundaryOutcome(
                    boundary_outcome_id=outcome.boundary_outcome_id,
                    matching_run_id=run.matching_run_id,
                    comparison_unit_id=unit.comparison_unit_id,
                    boundary=outcome.boundary.value,
                    disposition=outcome.disposition.value,
                    disposition_provenance=outcome.disposition_provenance.value,
                    reason_code=outcome.reason_code,
                    unresolved_marker=outcome.unresolved_marker,
                    recorded_at=recorded_at,
                )
            )
            session.flush()

            if outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH:
                self._insert_owner(
                    session,
                    run=run,
                    outcome_id=outcome.boundary_outcome_id,
                    owner_id=evaluation.match_group.match_group_id,  # type: ignore[union-attr]
                    member_record_ids=evaluation.match_group.member_record_ids,  # type: ignore[union-attr]
                    unit_member_ids=unit_member_ids,
                    is_match_group=True,
                )
            elif outcome.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
                self._insert_owner(
                    session,
                    run=run,
                    outcome_id=outcome.boundary_outcome_id,
                    owner_id=evaluation.candidate_set.candidate_set_id,  # type: ignore[union-attr]
                    member_record_ids=evaluation.candidate_set.member_record_ids,  # type: ignore[union-attr]
                    unit_member_ids=unit_member_ids,
                    is_match_group=False,
                )

    @staticmethod
    def _insert_owner(
        session: Session,
        *,
        run: MatchingRun,
        outcome_id: uuid.UUID,
        owner_id: uuid.UUID,
        member_record_ids: tuple[uuid.UUID, ...],
        unit_member_ids: set[uuid.UUID],
        is_match_group: bool,
    ) -> None:
        _require(
            len(member_record_ids) > 0,
            "a match group or candidate set requires at least one member",
        )
        _require(
            set(member_record_ids) <= unit_member_ids,
            "every match group or candidate set member must belong to the evaluated unit",
        )

        if is_match_group:
            session.add(
                MatchGroup(
                    match_group_id=owner_id,
                    matching_run_id=run.matching_run_id,
                    boundary_outcome_id=outcome_id,
                )
            )
            session.flush()
            session.add_all(
                [
                    MatchGroupMember(
                        matching_run_id=run.matching_run_id,
                        canonicalization_run_id=run.canonicalization_run_id,
                        match_group_id=owner_id,
                        canonical_record_id=canonical_record_id,
                    )
                    for canonical_record_id in member_record_ids
                ]
            )
        else:
            session.add(
                CandidateSet(
                    candidate_set_id=owner_id,
                    matching_run_id=run.matching_run_id,
                    boundary_outcome_id=outcome_id,
                )
            )
            session.flush()
            session.add_all(
                [
                    CandidateSetMember(
                        matching_run_id=run.matching_run_id,
                        canonicalization_run_id=run.canonicalization_run_id,
                        candidate_set_id=owner_id,
                        canonical_record_id=canonical_record_id,
                    )
                    for canonical_record_id in member_record_ids
                ]
            )
        session.flush()

    def finalize_run(
        self,
        matching_run_id: uuid.UUID,
        *,
        finalized_at: datetime,
        execution_failure: str | None = None,
    ) -> FinalizedMatchingRunRecord:
        """Finalize one RUNNING matching run atomically under its parent-row lock.

        The approved status matrix decides the terminal status. Every recorded
        outcome, including a caller-declared outcome, needs an evidence packet
        row before the transition. An empty packet counts as present. Missing
        packets reject the attempt and leave the run RUNNING.
        """
        _check_timezone(finalized_at, "finalized_at")
        if execution_failure is not None:
            _require(
                bool(execution_failure.strip()),
                "execution_failure must not be blank",
            )

        with session_scope(self._session_factory) as session:
            run = _get_run_for_update(session, matching_run_id)
            _require_writable(run)

            units = tuple(
                session.scalars(
                    select(ComparisonUnitModel).where(
                        ComparisonUnitModel.matching_run_id == run.matching_run_id
                    )
                ).all()
            )
            outcomes = tuple(
                session.scalars(
                    select(BoundaryOutcome).where(
                        BoundaryOutcome.matching_run_id == run.matching_run_id
                    )
                ).all()
            )

            packet_outcome_ids = set(
                session.scalars(
                    select(EvidencePacketModel.boundary_outcome_id).where(
                        EvidencePacketModel.matching_run_id == run.matching_run_id
                    )
                ).all()
            )
            missing_packet_outcome_ids = [
                outcome.boundary_outcome_id
                for outcome in outcomes
                if outcome.boundary_outcome_id not in packet_outcome_ids
            ]
            _require(
                not missing_packet_outcome_ids,
                "every recorded boundary outcome requires an evidence packet before "
                "finalization; outcome ids without a packet: "
                f"{[str(value) for value in missing_packet_outcome_ids]}",
            )

            if not units and execution_failure is None:
                raise MatchingRunStateError(
                    f"matching run {run.matching_run_id} has zero comparison units and "
                    "no explicit execution failure; finalization is rejected"
                )

            status, limitation_context = _derive_final_status(
                units=units,
                outcomes=outcomes,
                execution_failure=execution_failure,
            )

            run.run_status = status
            run.finalized_at = finalized_at
            run.limitation_context = limitation_context
            session.flush()

            return FinalizedMatchingRunRecord(
                matching_run_id=run.matching_run_id,
                run_status=status,
                finalized_at=finalized_at,
                limitation_context=limitation_context,
                outcome_ids=tuple(outcome.boundary_outcome_id for outcome in outcomes),
                total_units=len(units),
                eligible_units=sum(
                    1 for unit in units if unit.eligibility_state == UnitEligibility.ELIGIBLE.value
                ),
                undetermined_units=sum(
                    1
                    for unit in units
                    if unit.eligibility_state == UnitEligibility.UNDETERMINED.value
                ),
                engine_evaluated_eligible_units=sum(
                    1
                    for unit in units
                    if unit.eligibility_state == UnitEligibility.ELIGIBLE.value
                    and unit.comparison_unit_id
                    in {
                        outcome.comparison_unit_id
                        for outcome in outcomes
                        if outcome.disposition_provenance == ProvenanceSource.ENGINE_EVALUATED.value
                    }
                ),
                caller_declared_outcomes=sum(
                    1
                    for outcome in outcomes
                    if outcome.disposition_provenance == ProvenanceSource.CALLER_DECLARED.value
                ),
            )

    def record_evidence_packet(self, packet: EvidencePacket) -> None:
        """Insert one evidence packet with its references, targets, and markers."""
        _check_timezone(packet.assembled_at, "assembled_at")

        with session_scope(self._session_factory) as session:
            run = _get_run_for_update(session, packet.run_id)
            _require_writable(run)
            _reject_legacy_writes_for_validated_matching_rule(session, run)

            outcome = session.get(BoundaryOutcome, packet.boundary_outcome_id)
            if outcome is None:
                raise MatchingIntegrityError(
                    f"boundary outcome not found: {packet.boundary_outcome_id}"
                )
            _require(
                outcome.matching_run_id == run.matching_run_id,
                "the boundary outcome belongs to another matching run",
            )

            existing_packet = session.scalars(
                select(EvidencePacketModel).where(
                    EvidencePacketModel.matching_run_id == run.matching_run_id,
                    EvidencePacketModel.boundary_outcome_id == packet.boundary_outcome_id,
                )
            ).all()
            _require(
                not existing_packet,
                f"boundary outcome {packet.boundary_outcome_id} already holds an evidence packet",
            )

            session.add(
                EvidencePacketModel(
                    evidence_packet_id=packet.evidence_packet_id,
                    matching_run_id=run.matching_run_id,
                    boundary_outcome_id=packet.boundary_outcome_id,
                    assembled_at=packet.assembled_at,
                )
            )
            session.flush()

            reference_ids = tuple(uuid.uuid4() for _ in range(len(packet.references)))
            for reference, reference_id in zip(packet.references, reference_ids, strict=True):
                target_id = uuid.uuid4()
                session.add(
                    self._build_target(session, run=run, reference=reference, target_id=target_id)
                )
                session.flush()
                session.add(
                    EvidenceReferenceModel(
                        evidence_reference_id=reference_id,
                        matching_run_id=run.matching_run_id,
                        evidence_packet_id=packet.evidence_packet_id,
                        target_id=target_id,
                        cited_location=reference.cited_location,
                        cited_value_context=reference.cited_value_context,
                    )
                )
                session.flush()

            for marker in packet.markers:
                related_reference_id = (
                    None
                    if marker.related_reference_index is None
                    else reference_ids[marker.related_reference_index]
                )
                session.add(
                    EvidenceMarker(
                        evidence_marker_id=uuid.uuid4(),
                        matching_run_id=run.matching_run_id,
                        evidence_packet_id=packet.evidence_packet_id,
                        marker_kind=marker.marker_kind.value,
                        marker_context=marker.marker_context,
                        related_reference_id=related_reference_id,
                    )
                )
            session.flush()

    @staticmethod
    def _build_target(
        session: Session,
        *,
        run: MatchingRun,
        reference: EvidenceReference,
        target_id: uuid.UUID,
    ) -> ReferenceTarget:
        """Resolve one reference to one existing target inside the run context."""
        kind = reference.target_kind
        target_value = reference.target_id
        target = ReferenceTarget(target_id=target_id, target_kind=kind.value)

        if kind is EvidenceTargetKind.SOURCE_FILE:
            source_file = session.get(SourceFile, target_value)
            _require(source_file is not None, f"source file not found: {target_value}")
            assert source_file is not None
            _require(
                source_file.snapshot_id == run.snapshot_id,
                "an evidence source file must belong to the matching run snapshot",
            )
            target.source_file_id = target_value
        elif kind is EvidenceTargetKind.RAW_SOURCE_RECORD:
            raw_record = session.get(RawSourceRecord, target_value)
            _require(raw_record is not None, f"raw source record not found: {target_value}")
            assert raw_record is not None
            _require(
                raw_record.snapshot_id == run.snapshot_id,
                "an evidence raw record must belong to the matching run snapshot",
            )
            target.raw_source_record_id = target_value
        elif kind is EvidenceTargetKind.VALIDATION_RESULT:
            validation = session.get(ValidationResult, target_value)
            _require(validation is not None, f"validation result not found: {target_value}")
            assert validation is not None
            _require(
                validation.run_id == run.ingestion_run_id,
                "an evidence validation result must belong to the matching run's ingestion run",
            )
            target.validation_result_id = target_value
        elif kind is EvidenceTargetKind.CANONICAL_RECORD:
            record = session.get(CanonicalRecord, target_value)
            _require(record is not None, f"canonical record not found: {target_value}")
            assert record is not None
            _require(
                record.canonicalization_run_id == run.canonicalization_run_id,
                "an evidence canonical record must belong to the matching run's "
                "canonicalization context",
            )
            target.canonical_record_id = target_value
        elif kind is EvidenceTargetKind.COMPARISON_UNIT:
            unit = session.get(ComparisonUnitModel, target_value)
            _require(unit is not None, f"comparison unit not found: {target_value}")
            assert unit is not None
            _require(
                unit.matching_run_id == run.matching_run_id,
                "an evidence comparison unit must belong to the matching run",
            )
            target.comparison_unit_id = target_value
        else:
            _require(
                target_value == run.matching_run_id,
                "an evidence run target must be the matching run itself",
            )
            target.matching_run_id = target_value

        return target


__all__ = [
    "BoundaryOutcomeRead",
    "ComparisonUnitRead",
    "EvidenceMarkerRead",
    "EvidencePacketRead",
    "EvidenceReferenceRead",
    "FinalizedMatchingRunRecord",
    "MatchingIntegrityError",
    "MatchingPersistenceError",
    "MatchingRepository",
    "MatchingRunListRecord",
    "MatchingRunStateError",
    "NewMatchingRun",
    "RecordedBoundaryOutcomeRecord",
]
