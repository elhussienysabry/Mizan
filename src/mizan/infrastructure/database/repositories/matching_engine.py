"""Atomic engine-result persistence for Phase 8.8 matching evaluation.

This separate repository class adds the strict engine persistence path without
changing the existing public methods of `MatchingRepository`. One call persists
all comparison units, outcomes, compositions, evidence packets, references, and
markers for a run in one transaction under the matching-run parent lock. Any
validation or database failure rolls the whole transaction back.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    EvidenceMarkerKind,
    EvidenceReference,
    EvidenceTargetKind,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.engine import (
    EngineEvaluationResult,
    EngineEvidenceRef,
    EngineUnit,
    EngineUnitResult,
)
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import session_scope
from mizan.infrastructure.database.models.canonical import CanonicalRecord
from mizan.infrastructure.database.models.ingestion import (
    RawSourceRecord,
    RuleConfigurationVersion,
    SourceFile,
)
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    CandidateSet,
    CandidateSetMember,
    ComparisonUnitMember,
    EvidenceMarker,
    MatchGroup,
    MatchGroupMember,
)
from mizan.infrastructure.database.models.matching import ComparisonUnit as ComparisonUnitModel
from mizan.infrastructure.database.models.matching import (
    EvidencePacket as EvidencePacketModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidenceReference as EvidenceReferenceModel,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRepository,
    _check_timezone,
    _get_run_for_update,
    _require,
    _require_writable,
)
from mizan.infrastructure.processing.matching_rules import (
    resolve_matching_scopes,
    validate_matching_rule_payload,
)

ALLOWED_SIDES_BY_BOUNDARY: dict[ReconciliationBoundary, tuple[tuple[str, ...], tuple[str, ...]]] = {
    ReconciliationBoundary.ORDERS_TO_PAYMENTS: (
        ("CanonicalOrder",),
        ("CanonicalPaymentEvent",),
    ),
    ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS: (
        ("CanonicalPaymentEvent",),
        ("CanonicalSettlementLine",),
    ),
}


@dataclass(frozen=True)
class PersistedEngineResult:
    """Counts returned after one atomic engine persistence call."""

    matching_run_id: uuid.UUID
    units_persisted: int
    outcomes_persisted: int
    evidence_packets_persisted: int


def _count_sides(unit: EngineUnit) -> tuple[int, int]:
    first = sum(1 for member in unit.members if member.side is MemberSide.FIRST_STAGE)
    second = sum(1 for member in unit.members if member.side is MemberSide.SECOND_STAGE)
    return first, second


def _validate_unit_shape(
    *,
    run_id: uuid.UUID,
    declared_boundaries: set[str],
    canonicalization_run_id: uuid.UUID,
    unit_result: EngineUnitResult,
    canonical_records: dict[uuid.UUID, CanonicalRecord],
) -> None:
    unit = unit_result.unit
    outcome = unit_result.outcome
    _require(unit.run_id == run_id, "engine unit belongs to another matching run")
    _require(
        unit.boundary.value in declared_boundaries,
        f"engine unit boundary {unit.boundary.value} is not declared for the matching run",
    )
    allowed_sides = ALLOWED_SIDES_BY_BOUNDARY.get(unit.boundary)
    _require(
        allowed_sides is not None,
        f"engine unit uses an unsupported or deferred boundary: {unit.boundary.value}",
    )
    assert allowed_sides is not None
    first_types, second_types = allowed_sides

    _require(bool(unit.members), "an engine comparison unit requires at least one member")
    member_ids = [member.canonical_record_id for member in unit.members]
    _require(
        len(member_ids) == len(set(member_ids)),
        "an engine comparison unit must not repeat a canonical record",
    )
    first_count = 0
    second_count = 0
    for member in unit.members:
        record = canonical_records.get(member.canonical_record_id)
        _require(record is not None, f"canonical record not found: {member.canonical_record_id}")
        assert record is not None
        _require(
            record.canonicalization_run_id == canonicalization_run_id,
            "engine unit member does not belong to the run's canonicalization context",
        )
        _require(
            record.canonical_record_type == member.canonical_record_type,
            "engine unit member record type does not match the stored canonical record",
        )
        if member.side is MemberSide.FIRST_STAGE:
            first_count += 1
            _require(
                member.canonical_record_type in first_types,
                "engine unit first-stage member has an incompatible record type",
            )
        else:
            second_count += 1
            _require(
                member.canonical_record_type in second_types,
                "engine unit second-stage member has an incompatible record type",
            )

    one_sided = first_count == 0 or second_count == 0
    if one_sided:
        _require(
            first_count + second_count == 1,
            "a one-sided engine unit must have exactly one member",
        )
        _require(
            unit.composition is RelationshipComposition.ONE_TO_ONE,
            "a one-sided engine unit must use conservative 1:1 composition",
        )
        _require(
            unit.eligibility is not UnitEligibility.ELIGIBLE or outcome is not None,
            "an eligible one-sided engine unit requires an outcome",
        )
        if outcome is not None:
            _require(
                outcome.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION,
                "a one-sided engine unit can record only Unmatched / Exception",
            )
            _require(
                not outcome.composition_member_ids,
                "a one-sided engine unit cannot carry match group or candidate set members",
            )
    else:
        if unit.composition is RelationshipComposition.ONE_TO_ONE:
            _require(
                first_count == 1 and second_count == 1,
                "a 1:1 engine unit requires one member on each side",
            )
        elif unit.composition is RelationshipComposition.ONE_TO_MANY:
            _require(
                first_count == 1 and second_count >= 2,
                "a 1:N engine unit requires one first-stage member and at least two "
                "second-stage members",
            )
        else:
            _require(
                first_count >= 2 and second_count == 1,
                "an N:1 engine unit requires at least two first-stage members and one "
                "second-stage member",
            )

    if unit.eligibility is UnitEligibility.ELIGIBLE:
        _require(outcome is not None, "an eligible engine unit requires one boundary outcome")
    else:
        _require(
            outcome is None,
            "ineligible or undetermined engine units must not receive a boundary outcome",
        )

    if outcome is not None:
        _require(
            outcome.unit.comparison_unit_id == unit.comparison_unit_id,
            "engine outcome and unit identity disagree",
        )
        _require(
            outcome.unit.members == unit.members,
            "engine outcome unit members must match the evaluated comparison unit",
        )
        _require(
            outcome.unit.eligibility is unit.eligibility,
            "engine outcome unit eligibility must match the evaluated comparison unit",
        )
        _require(
            outcome.unit.run_id == run_id,
            "engine outcome belongs to another matching run",
        )
        _require(
            outcome.unit.boundary is unit.boundary,
            "engine outcome boundary must match its unit",
        )
        _require(
            outcome.disposition
            in (
                BoundaryDisposition.CONFIRMED_MATCH,
                BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                BoundaryDisposition.UNMATCHED_EXCEPTION,
            ),
            "engine outcome disposition is unsupported",
        )
        _require(
            outcome.provenance is ProvenanceSource.ENGINE_EVALUATED,
            "engine outcomes must use engine_evaluated provenance",
        )
        _require(
            bool(outcome.reason_code.strip()),
            "engine outcomes require a reason code",
        )
        _require(
            outcome.evidence_packet_id is not None,
            "engine outcomes require an evidence packet",
        )
        if outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH:
            _require(
                outcome.match_group_id is not None and outcome.candidate_set_id is None,
                "a confirmed match requires a match group and no candidate set",
            )
            _require(
                bool(outcome.composition_member_ids),
                "a confirmed match requires match group members",
            )
        elif outcome.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
            _require(
                outcome.candidate_set_id is not None and outcome.match_group_id is None,
                "an ambiguous candidate requires a candidate set and no match group",
            )
            _require(
                bool(outcome.composition_member_ids),
                "an ambiguous candidate requires candidate set members",
            )
        else:
            _require(
                outcome.match_group_id is None and outcome.candidate_set_id is None,
                "an unmatched outcome carries no match group or candidate set",
            )
            _require(
                not outcome.composition_member_ids,
                "an unmatched outcome carries no composition members",
            )
        _require(
            set(outcome.composition_member_ids) <= set(member_ids),
            "every composition member must belong to the evaluated unit",
        )


def _insert_engine_unit(
    session: Session,
    *,
    run_id: uuid.UUID,
    canonicalization_run_id: uuid.UUID,
    unit: EngineUnit,
    recorded_at: datetime,
) -> None:
    session.add(
        ComparisonUnitModel(
            comparison_unit_id=unit.comparison_unit_id,
            matching_run_id=run_id,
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
                matching_run_id=run_id,
                canonicalization_run_id=canonicalization_run_id,
                comparison_unit_id=unit.comparison_unit_id,
                canonical_record_id=member.canonical_record_id,
            )
            for member in unit.members
        ]
    )
    session.flush()


def _insert_owner(
    session: Session,
    *,
    run_id: uuid.UUID,
    canonicalization_run_id: uuid.UUID,
    outcome_id: uuid.UUID,
    owner_id: uuid.UUID,
    member_record_ids: tuple[uuid.UUID, ...],
    is_match_group: bool,
) -> None:
    if is_match_group:
        session.add(
            MatchGroup(
                match_group_id=owner_id,
                matching_run_id=run_id,
                boundary_outcome_id=outcome_id,
            )
        )
        session.flush()
        session.add_all(
            [
                MatchGroupMember(
                    matching_run_id=run_id,
                    canonicalization_run_id=canonicalization_run_id,
                    match_group_id=owner_id,
                    canonical_record_id=record_id,
                )
                for record_id in member_record_ids
            ]
        )
    else:
        session.add(
            CandidateSet(
                candidate_set_id=owner_id,
                matching_run_id=run_id,
                boundary_outcome_id=outcome_id,
            )
        )
        session.flush()
        session.add_all(
            [
                CandidateSetMember(
                    matching_run_id=run_id,
                    canonicalization_run_id=canonicalization_run_id,
                    candidate_set_id=owner_id,
                    canonical_record_id=record_id,
                )
                for record_id in member_record_ids
            ]
        )
    session.flush()


def _to_domain_reference(ref: EngineEvidenceRef) -> EvidenceReference:
    return EvidenceReference(
        target_kind=EvidenceTargetKind(ref.target_kind),
        target_id=ref.target_id,
        cited_location=ref.cited_location,
        cited_value_context=ref.cited_value_context,
    )


class MatchingEngineRepository:
    """Persist one complete engine evaluation for a run in one transaction."""

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    def persist_evaluation_result(
        self,
        *,
        matching_run_id: uuid.UUID,
        result: EngineEvaluationResult,
        recorded_at: datetime,
    ) -> PersistedEngineResult:
        _check_timezone(recorded_at, "recorded_at")
        _require(
            result.run_id == matching_run_id,
            "engine evaluation result belongs to another matching run",
        )
        _require(
            bool(result.unit_results),
            "cannot persist an engine evaluation with zero comparison units",
        )

        unit_ids = [item.unit.comparison_unit_id for item in result.unit_results]
        _require(
            len(unit_ids) == len(set(unit_ids)),
            "engine evaluation repeats a comparison unit identity",
        )
        outcome_ids = [
            item.outcome.boundary_outcome_id
            for item in result.unit_results
            if item.outcome is not None
        ]
        _require(
            len(outcome_ids) == len(set(outcome_ids)),
            "engine evaluation repeats a boundary outcome identity",
        )
        packet_ids = [
            item.outcome.evidence_packet_id
            for item in result.unit_results
            if item.outcome is not None
        ]
        _require(
            len(packet_ids) == len(set(packet_ids)),
            "engine evaluation repeats an evidence packet identity",
        )

        with session_scope(self._session_factory) as session:
            run = _get_run_for_update(session, matching_run_id)
            _require_writable(run)
            existing_units = session.scalars(
                select(ComparisonUnitModel.comparison_unit_id).where(
                    ComparisonUnitModel.matching_run_id == run.matching_run_id
                )
            ).all()
            _require(
                not existing_units,
                "matching run already has comparison units; engine results cannot be "
                "persisted twice",
            )

            declared = set(run.declared_boundaries)
            if ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS.value in declared:
                raise MatchingRuleValidationError(
                    "Gateway Settlements ↔ Bank Transactions is deferred and cannot be persisted"
                )
            rule_version = session.get(RuleConfigurationVersion, run.rule_version_id)
            _require(
                rule_version is not None,
                f"rule configuration version not found: {run.rule_version_id}",
            )
            assert rule_version is not None
            snapshot_files = session.scalars(
                select(SourceFile).where(SourceFile.snapshot_id == run.snapshot_id)
            ).all()
            try:
                rule_set = validate_matching_rule_payload(
                    rule_version.definition_payload,
                    configuration_format_version=rule_version.configuration_format_version,
                )
                declared_boundaries = tuple(
                    ReconciliationBoundary(value) for value in run.declared_boundaries
                )
                resolved_scopes = resolve_matching_scopes(
                    rule_set=rule_set,
                    snapshot_files=snapshot_files,
                    declared_boundaries=declared_boundaries,
                )
            except MatchingRuleValidationError as exc:
                raise MatchingIntegrityError(
                    f"matching run context is not a valid Phase 8.8 matching context: {exc}"
                ) from exc
            all_record_ids = tuple(
                member.canonical_record_id
                for item in result.unit_results
                for member in item.unit.members
            )
            records = {
                record.canonical_record_id: record
                for record in session.scalars(
                    select(CanonicalRecord).where(
                        CanonicalRecord.canonical_record_id.in_(set(all_record_ids))
                    )
                ).all()
            }
            raw_record_ids = {record.source_record_id for record in records.values()}
            raw_records = {
                raw.record_id: raw
                for raw in session.scalars(
                    select(RawSourceRecord).where(RawSourceRecord.record_id.in_(raw_record_ids))
                ).all()
            }
            source_file_ids = {raw.file_id for raw in raw_records.values()}
            source_files = {
                source.file_id: source
                for source in session.scalars(
                    select(SourceFile).where(SourceFile.file_id.in_(source_file_ids))
                ).all()
            }
            for item in result.unit_results:
                _validate_unit_shape(
                    run_id=run.matching_run_id,
                    declared_boundaries=declared,
                    canonicalization_run_id=run.canonicalization_run_id,
                    unit_result=item,
                    canonical_records=records,
                )
                for member in item.unit.members:
                    record = records[member.canonical_record_id]
                    raw = raw_records.get(record.source_record_id)
                    _require(raw is not None, "engine unit member raw record is missing")
                    assert raw is not None
                    _require(
                        raw.snapshot_id == run.snapshot_id,
                        "engine unit member raw record belongs to another snapshot",
                    )
                    source_file = source_files.get(raw.file_id)
                    _require(
                        source_file is not None,
                        "engine unit member source file is missing",
                    )
                    assert source_file is not None
                    _require(
                        source_file.snapshot_id == run.snapshot_id,
                        "engine unit member source file belongs to another snapshot",
                    )
                    bound_scope = resolved_scopes.scope_by_file_id.get(source_file.file_id)
                    _require(
                        bound_scope is not None,
                        "engine unit member source file has no validated scope binding",
                    )
                    _require(
                        bound_scope == item.unit.scope_id,
                        "engine unit members must all belong to the unit's validated scope",
                    )

            outcome_count = 0
            packet_count = 0
            for item in result.unit_results:
                unit = item.unit
                _insert_engine_unit(
                    session,
                    run_id=run.matching_run_id,
                    canonicalization_run_id=run.canonicalization_run_id,
                    unit=unit,
                    recorded_at=recorded_at,
                )
                outcome = item.outcome
                if outcome is None:
                    continue
                outcome_count += 1
                session.add(
                    BoundaryOutcome(
                        boundary_outcome_id=outcome.boundary_outcome_id,
                        matching_run_id=run.matching_run_id,
                        comparison_unit_id=unit.comparison_unit_id,
                        boundary=unit.boundary.value,
                        disposition=outcome.disposition.value,
                        disposition_provenance=ProvenanceSource.ENGINE_EVALUATED.value,
                        reason_code=outcome.reason_code,
                        unresolved_marker=None,
                        recorded_at=recorded_at,
                    )
                )
                session.flush()

                if outcome.disposition is BoundaryDisposition.CONFIRMED_MATCH:
                    _insert_owner(
                        session,
                        run_id=run.matching_run_id,
                        canonicalization_run_id=run.canonicalization_run_id,
                        outcome_id=outcome.boundary_outcome_id,
                        owner_id=outcome.match_group_id,  # type: ignore[arg-type]
                        member_record_ids=outcome.composition_member_ids,
                        is_match_group=True,
                    )
                elif outcome.disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
                    _insert_owner(
                        session,
                        run_id=run.matching_run_id,
                        canonicalization_run_id=run.canonicalization_run_id,
                        outcome_id=outcome.boundary_outcome_id,
                        owner_id=outcome.candidate_set_id,  # type: ignore[arg-type]
                        member_record_ids=outcome.composition_member_ids,
                        is_match_group=False,
                    )

                assert outcome.evidence_packet_id is not None
                session.add(
                    EvidencePacketModel(
                        evidence_packet_id=outcome.evidence_packet_id,
                        matching_run_id=run.matching_run_id,
                        boundary_outcome_id=outcome.boundary_outcome_id,
                        assembled_at=recorded_at,
                    )
                )
                session.flush()
                packet_count += 1

                reference_ids: list[uuid.UUID] = []
                for raw_ref in outcome.evidence_references:
                    reference = _to_domain_reference(raw_ref)
                    target_id = uuid.uuid4()
                    target = MatchingRepository._build_target(  # noqa: SLF001
                        session,
                        run=run,
                        reference=reference,
                        target_id=target_id,
                    )
                    session.add(target)
                    session.flush()
                    reference_id = uuid.uuid4()
                    reference_ids.append(reference_id)
                    session.add(
                        EvidenceReferenceModel(
                            evidence_reference_id=reference_id,
                            matching_run_id=run.matching_run_id,
                            evidence_packet_id=outcome.evidence_packet_id,
                            target_id=target_id,
                            cited_location=reference.cited_location,
                            cited_value_context=reference.cited_value_context,
                        )
                    )
                    session.flush()

                for marker in outcome.evidence_markers:
                    related_id = (
                        None
                        if marker.related_reference_index is None
                        else reference_ids[marker.related_reference_index]
                    )
                    session.add(
                        EvidenceMarker(
                            evidence_marker_id=uuid.uuid4(),
                            matching_run_id=run.matching_run_id,
                            evidence_packet_id=outcome.evidence_packet_id,
                            marker_kind=EvidenceMarkerKind(marker.marker_kind).value,
                            marker_context=marker.marker_context,
                            related_reference_id=related_id,
                        )
                    )
                session.flush()

            return PersistedEngineResult(
                matching_run_id=run.matching_run_id,
                units_persisted=len(result.unit_results),
                outcomes_persisted=outcome_count,
                evidence_packets_persisted=packet_count,
            )


__all__ = ["MatchingEngineRepository", "PersistedEngineResult"]
