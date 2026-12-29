"""Unit tests for the pure conservative matching contracts.

These tests cover structure and invariants only: boundary vocabulary,
comparison-unit composition, disposition ownership of match groups and
candidate sets, evidence markers, run isolation, and the explicit unresolved
state that `OQ-004` requires. No matching rule, tolerance, or ranking is tested
because none is approved.
"""

from __future__ import annotations

import dataclasses
import uuid
from datetime import UTC, datetime

import pytest

from mizan.domain import matching
from mizan.domain.matching import (
    CANONICAL_RECORD_TYPE_NAMES,
    UNRESOLVED_MATCHING_PARAMETERS,
    BoundaryDisposition,
    BoundaryEvaluation,
    BoundaryOutcome,
    BoundaryOutcomeDraft,
    CandidateSet,
    ComparisonUnit,
    ComparisonUnitMember,
    EvidenceMarker,
    EvidenceMarkerKind,
    EvidencePacket,
    EvidenceReference,
    EvidenceTargetKind,
    MatchGroup,
    MatchingContractError,
    MatchingRunContext,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.infrastructure.database.models.canonical import CANONICAL_RECORD_TYPES

pytestmark = pytest.mark.unit

ORDERS_TO_PAYMENTS = ReconciliationBoundary.ORDERS_TO_PAYMENTS
PAYMENTS_TO_SETTLEMENTS = ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS
SETTLEMENTS_TO_BANK = ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS

FORBIDDEN_FIELD_FRAGMENTS = (
    "rank",
    "score",
    "confidence",
    "priority",
    "weight",
    "selected",
    "tolerance",
    "expected_amount",
    "window",
)


def _order(record_id: uuid.UUID | None = None) -> ComparisonUnitMember:
    return ComparisonUnitMember(
        canonical_record_id=record_id or uuid.uuid4(),
        canonical_record_type="CanonicalOrder",
        side=MemberSide.FIRST_STAGE,
    )


def _payment(record_id: uuid.UUID | None = None) -> ComparisonUnitMember:
    return ComparisonUnitMember(
        canonical_record_id=record_id or uuid.uuid4(),
        canonical_record_type="CanonicalPaymentEvent",
        side=MemberSide.SECOND_STAGE,
    )


def _settlement(record_id: uuid.UUID | None = None) -> ComparisonUnitMember:
    return ComparisonUnitMember(
        canonical_record_id=record_id or uuid.uuid4(),
        canonical_record_type="CanonicalSettlementBatch",
        side=MemberSide.FIRST_STAGE,
    )


def _bank(record_id: uuid.UUID | None = None) -> ComparisonUnitMember:
    return ComparisonUnitMember(
        canonical_record_id=record_id or uuid.uuid4(),
        canonical_record_type="CanonicalBankTransaction",
        side=MemberSide.SECOND_STAGE,
    )


def _unit(
    *,
    quote: str = "1:1",
    members: tuple[ComparisonUnitMember, ...] | None = None,
    run_id: uuid.UUID | None = None,
    boundary: ReconciliationBoundary = ORDERS_TO_PAYMENTS,
    eligibility: UnitEligibility = UnitEligibility.ELIGIBLE,
) -> ComparisonUnit:
    return ComparisonUnit(
        comparison_unit_id=uuid.uuid4(),
        run_id=run_id or uuid.uuid4(),
        boundary=boundary,
        composition=RelationshipComposition(quote),
        eligibility=eligibility,
        members=members if members is not None else (_order(), _payment()),
    )


def _outcome(
    unit: ComparisonUnit,
    *,
    disposition: BoundaryDisposition = BoundaryDisposition.CONFIRMED_MATCH,
    disposition_provenance: ProvenanceSource = ProvenanceSource.ENGINE_EVALUATED,
    reason_code: str | None = "declared_rule_supported",
    unresolved_marker: str | None = None,
    run_id: uuid.UUID | None = None,
    boundary: ReconciliationBoundary | None = None,
) -> BoundaryOutcome:
    return BoundaryOutcome(
        boundary_outcome_id=uuid.uuid4(),
        run_id=run_id or unit.run_id,
        boundary=boundary or unit.boundary,
        disposition=disposition,
        disposition_provenance=disposition_provenance,
        reason_code=reason_code,
        unresolved_marker=unresolved_marker,
    )


def _context(
    *,
    run_id: uuid.UUID | None = None,
    boundaries: tuple[ReconciliationBoundary, ...] = (
        ORDERS_TO_PAYMENTS,
        PAYMENTS_TO_SETTLEMENTS,
        SETTLEMENTS_TO_BANK,
    ),
    unresolved_parameters: tuple = UNRESOLVED_MATCHING_PARAMETERS,
) -> MatchingRunContext:
    return MatchingRunContext(
        run_id=run_id or uuid.uuid4(),
        snapshot_id=uuid.uuid4(),
        rule_version_id=uuid.uuid4(),
        rule_version_label="matching-rules-provisional",
        boundaries=boundaries,
        unresolved_parameters=unresolved_parameters,
        provisional_label="OQ-004 unresolved",
    )


class TestBoundaryVocabulary:
    def test_three_approved_boundaries_only(self) -> None:
        assert len(ReconciliationBoundary) == 3
        assert {boundary.label for boundary in ReconciliationBoundary} == {
            "Orders ↔ Payments",
            "Payments ↔ Gateway Settlements",
            "Gateway Settlements ↔ Bank Transactions",
        }

    def test_boundary_sides_map_to_the_adjacent_stages(self) -> None:
        assert ORDERS_TO_PAYMENTS.first_stage_record_types == ("CanonicalOrder",)
        assert ORDERS_TO_PAYMENTS.second_stage_record_types == ("CanonicalPaymentEvent",)
        assert PAYMENTS_TO_SETTLEMENTS.first_stage_record_types == ("CanonicalPaymentEvent",)
        assert set(PAYMENTS_TO_SETTLEMENTS.second_stage_record_types) == {
            "CanonicalSettlementBatch",
            "CanonicalSettlementLine",
        }
        assert SETTLEMENTS_TO_BANK.first_stage_record_types == ("CanonicalSettlementBatch",)
        assert SETTLEMENTS_TO_BANK.second_stage_record_types == ("CanonicalBankTransaction",)

    def test_record_type_vocabulary_matches_the_persisted_canonical_types(self) -> None:
        assert CANONICAL_RECORD_TYPE_NAMES == CANONICAL_RECORD_TYPES

    def test_three_dispositions_use_the_approved_wording(self) -> None:
        assert [disposition.value for disposition in BoundaryDisposition] == [
            "Confirmed Match",
            "Ambiguous Candidate",
            "Unmatched / Exception",
        ]


class TestComparisonUnitComposition:
    def test_one_to_one_unit_accepts_one_member_per_side(self) -> None:
        unit = _unit()
        assert len(unit.first_stage_members) == 1
        assert len(unit.second_stage_members) == 1

    def test_one_to_many_unit_preserves_split_composition(self) -> None:
        unit = _unit(
            quote="1:N",
            boundary=SETTLEMENTS_TO_BANK,
            members=(_settlement(), _bank(), _bank()),
        )
        assert len(unit.first_stage_members) == 1
        assert len(unit.second_stage_members) == 2

    def test_many_to_one_unit_preserves_grouped_composition(self) -> None:
        unit = _unit(
            quote="N:1",
            boundary=SETTLEMENTS_TO_BANK,
            members=(_settlement(), _settlement(), _bank()),
        )
        assert len(unit.first_stage_members) == 2
        assert len(unit.second_stage_members) == 1

    def test_unit_without_members_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="at least one member"):
            _unit(members=())

    def test_unit_that_repeats_a_record_is_rejected(self) -> None:
        record_id = uuid.uuid4()
        with pytest.raises(MatchingContractError, match="must not repeat"):
            _unit(members=(_order(record_id), _payment(record_id)))

    def test_record_type_outside_the_boundary_side_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="does not belong to the"):
            _unit(members=(_order(), _bank()))

    def test_unit_with_only_one_side_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="on each side"):
            _unit(members=(_order(),))

    def test_one_to_one_with_two_counterparts_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="1:1 comparison unit"):
            _unit(quote="1:1", members=(_order(), _payment(), _payment()))

    def test_one_to_many_with_a_single_counterpart_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="1:N comparison unit"):
            _unit(
                quote="1:N",
                boundary=SETTLEMENTS_TO_BANK,
                members=(_settlement(), _bank()),
            )

    def test_many_to_one_with_a_single_first_stage_member_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="N:1 comparison unit"):
            _unit(
                quote="N:1",
                boundary=SETTLEMENTS_TO_BANK,
                members=(_settlement(), _bank()),
            )

    def test_undetermined_eligibility_is_representable(self) -> None:
        unit = _unit(eligibility=UnitEligibility.UNDETERMINED)
        assert unit.eligibility is UnitEligibility.UNDETERMINED
        assert unit.eligibility_basis is None

    def test_unit_is_immutable(self) -> None:
        unit = _unit()
        with pytest.raises(dataclasses.FrozenInstanceError):
            unit.composition = RelationshipComposition.MANY_TO_ONE  # type: ignore[misc]


class TestBoundaryOutcome:
    def test_provenance_sources_are_exactly_caller_declared_and_engine_evaluated(self) -> None:
        assert [source.value for source in ProvenanceSource] == [
            "caller_declared",
            "engine_evaluated",
        ]
        assert len(ProvenanceSource) == 2

    @pytest.mark.parametrize(
        "provenance",
        [ProvenanceSource.CALLER_DECLARED, ProvenanceSource.ENGINE_EVALUATED],
    )
    def test_outcome_accepts_each_approved_provenance_source(
        self,
        provenance: ProvenanceSource,
    ) -> None:
        outcome = _outcome(_unit(), disposition_provenance=provenance)
        assert outcome.disposition_provenance is provenance

    def test_outcome_requires_provenance(self) -> None:
        unit = _unit()
        with pytest.raises(TypeError, match="disposition_provenance"):
            BoundaryOutcome(
                boundary_outcome_id=uuid.uuid4(),
                run_id=unit.run_id,
                boundary=unit.boundary,
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                reason_code="missing provenance",
            )

    @pytest.mark.parametrize("value", ["unsupported", "", None, "engine_evaluated", 1])
    def test_outcome_rejects_unsupported_provenance(self, value: object) -> None:
        unit = _unit()
        with pytest.raises(MatchingContractError, match="disposition_provenance"):
            BoundaryOutcome(
                boundary_outcome_id=uuid.uuid4(),
                run_id=unit.run_id,
                boundary=unit.boundary,
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                disposition_provenance=value,  # type: ignore[arg-type]
                reason_code="unsupported provenance",
            )

    def test_outcome_requires_a_reason_or_an_unresolved_marker(self) -> None:
        unit = _unit()
        with pytest.raises(MatchingContractError, match="reason_code or an unresolved_marker"):
            _outcome(unit, reason_code=None)

    def test_outcome_accepts_an_explicit_unresolved_marker(self) -> None:
        outcome = _outcome(
            _unit(),
            disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
            reason_code=None,
            unresolved_marker="OQ-004 unresolved",
        )
        assert outcome.unresolved_marker == "OQ-004 unresolved"

    def test_blank_reason_code_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="reason_code must not be blank"):
            _outcome(_unit(), reason_code="   ")

    def test_outcome_has_no_selection_or_score_field(self) -> None:
        names = {field.name for field in dataclasses.fields(BoundaryOutcome)}
        assert names == {
            "boundary_outcome_id",
            "run_id",
            "boundary",
            "disposition",
            "disposition_provenance",
            "reason_code",
            "unresolved_marker",
        }


class TestBoundaryOutcomeDraft:
    def test_draft_requires_explicit_provenance_and_preserves_it(self) -> None:
        unit = _unit()
        draft = BoundaryOutcomeDraft(
            boundary_outcome_id=uuid.uuid4(),
            run_id=unit.run_id,
            comparison_unit_id=unit.comparison_unit_id,
            disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
            disposition_provenance=ProvenanceSource.CALLER_DECLARED,
            reason_code="declared by caller",
        )
        assert draft.disposition_provenance is ProvenanceSource.CALLER_DECLARED

        with pytest.raises(TypeError, match="disposition_provenance"):
            BoundaryOutcomeDraft(
                boundary_outcome_id=uuid.uuid4(),
                run_id=unit.run_id,
                comparison_unit_id=unit.comparison_unit_id,
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                reason_code="missing provenance",
            )  # type: ignore[call-arg]

    @pytest.mark.parametrize("value", ["unsupported", "", None, 1])
    def test_draft_rejects_unsupported_provenance(self, value: object) -> None:
        unit = _unit()
        with pytest.raises(MatchingContractError, match="disposition_provenance"):
            BoundaryOutcomeDraft(
                boundary_outcome_id=uuid.uuid4(),
                run_id=unit.run_id,
                comparison_unit_id=unit.comparison_unit_id,
                disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
                disposition_provenance=value,  # type: ignore[arg-type]
                reason_code="declared by caller",
            )

    def test_confirmed_draft_requires_a_match_group(self) -> None:
        unit = _unit()
        with pytest.raises(MatchingContractError, match="requires a match group"):
            BoundaryOutcomeDraft(
                boundary_outcome_id=uuid.uuid4(),
                run_id=unit.run_id,
                comparison_unit_id=unit.comparison_unit_id,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                disposition_provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared by caller",
            )

    def test_ambiguous_draft_rejects_a_match_group(self) -> None:
        unit = _unit()
        outcome_id = uuid.uuid4()
        members = tuple(member.canonical_record_id for member in unit.members)
        offset = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome_id,
            member_record_ids=members,
        )
        candidate_set = CandidateSet(
            candidate_set_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome_id,
            member_record_ids=members,
        )
        with pytest.raises(MatchingContractError, match="must not carry a match group"):
            BoundaryOutcomeDraft(
                boundary_outcome_id=outcome_id,
                run_id=unit.run_id,
                comparison_unit_id=unit.comparison_unit_id,
                disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE,
                disposition_provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared by caller",
                match_group=offset,
                candidate_set=candidate_set,
            )

    def test_draft_composition_must_belong_to_its_own_outcome(self) -> None:
        unit = _unit()
        outcome_id = uuid.uuid4()
        group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=uuid.uuid4(),
            member_record_ids=tuple(member.canonical_record_id for member in unit.members),
        )
        with pytest.raises(
            MatchingContractError,
            match="must belong to the recorded boundary outcome",
        ):
            BoundaryOutcomeDraft(
                boundary_outcome_id=outcome_id,
                run_id=unit.run_id,
                comparison_unit_id=unit.comparison_unit_id,
                disposition=BoundaryDisposition.CONFIRMED_MATCH,
                disposition_provenance=ProvenanceSource.CALLER_DECLARED,
                reason_code="declared by caller",
                match_group=group,
            )


class TestBoundaryEvaluationAlignment:
    def test_confirmed_match_requires_a_match_group(self) -> None:
        unit = _unit()
        with pytest.raises(MatchingContractError, match="requires a match group"):
            BoundaryEvaluation(unit=unit, outcome=_outcome(unit))

    def test_confirmed_match_accepts_a_match_group(self) -> None:
        unit = _unit()
        outcome = _outcome(unit)
        group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=tuple(member.canonical_record_id for member in unit.members),
        )
        evaluation = BoundaryEvaluation(unit=unit, outcome=outcome, match_group=group)
        assert evaluation.match_group is group

    def test_confirmed_match_with_a_candidate_set_is_rejected(self) -> None:
        unit = _unit()
        outcome = _outcome(unit)
        group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=(unit.members[0].canonical_record_id,),
        )
        candidate_set = CandidateSet(
            candidate_set_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=(unit.members[1].canonical_record_id,),
        )
        with pytest.raises(MatchingContractError, match="must not carry a candidate set"):
            BoundaryEvaluation(
                unit=unit,
                outcome=outcome,
                match_group=group,
                candidate_set=candidate_set,
            )

    def test_ambiguous_candidate_requires_a_candidate_set(self) -> None:
        unit = _unit()
        with pytest.raises(MatchingContractError, match="requires a candidate set"):
            BoundaryEvaluation(
                unit=unit,
                outcome=_outcome(unit, disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE),
            )

    def test_ambiguous_candidate_cannot_become_a_match_group(self) -> None:
        unit = _unit()
        outcome = _outcome(unit, disposition=BoundaryDisposition.AMBIGUOUS_CANDIDATE)
        group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=(unit.members[0].canonical_record_id,),
        )
        candidate_set = CandidateSet(
            candidate_set_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=(unit.members[1].canonical_record_id,),
        )
        with pytest.raises(MatchingContractError, match="must not carry a match group"):
            BoundaryEvaluation(
                unit=unit,
                outcome=outcome,
                match_group=group,
                candidate_set=candidate_set,
            )

    def test_unmatched_exception_carries_no_composition(self) -> None:
        unit = _unit()
        outcome = _outcome(unit, disposition=BoundaryDisposition.UNMATCHED_EXCEPTION)
        evaluation = BoundaryEvaluation(unit=unit, outcome=outcome)
        assert evaluation.match_group is None
        assert evaluation.candidate_set is None

    def test_unmatched_exception_with_a_candidate_set_is_rejected(self) -> None:
        unit = _unit()
        outcome = _outcome(unit, disposition=BoundaryDisposition.UNMATCHED_EXCEPTION)
        candidate_set = CandidateSet(
            candidate_set_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=(unit.members[0].canonical_record_id,),
        )
        with pytest.raises(MatchingContractError, match="carries neither"):
            BoundaryEvaluation(unit=unit, outcome=outcome, candidate_set=candidate_set)

    def test_composition_member_outside_the_unit_is_rejected(self) -> None:
        unit = _unit()
        outcome = _outcome(unit)
        group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=unit.run_id,
            boundary_outcome_id=outcome.boundary_outcome_id,
            member_record_ids=(uuid.uuid4(),),
        )
        with pytest.raises(MatchingContractError, match="must belong to the evaluated"):
            BoundaryEvaluation(unit=unit, outcome=outcome, match_group=group)

    def test_outcome_from_another_run_is_rejected(self) -> None:
        unit = _unit()
        outcome = _outcome(
            unit,
            disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
            run_id=uuid.uuid4(),
        )
        with pytest.raises(MatchingContractError, match="same run"):
            BoundaryEvaluation(unit=unit, outcome=outcome)

    def test_outcome_on_another_boundary_is_rejected(self) -> None:
        unit = _unit()
        outcome = _outcome(
            unit,
            disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
            boundary=SETTLEMENTS_TO_BANK,
        )
        with pytest.raises(MatchingContractError, match="boundary must match"):
            BoundaryEvaluation(unit=unit, outcome=outcome)

    def test_empty_match_group_is_rejected(self) -> None:
        unit = _unit()
        outcome = _outcome(unit)
        with pytest.raises(MatchingContractError, match="at least one member canonical record"):
            MatchGroup(
                match_group_id=uuid.uuid4(),
                run_id=unit.run_id,
                boundary_outcome_id=outcome.boundary_outcome_id,
                member_record_ids=(),
            )


class TestEvidencePacket:
    def test_packet_records_references_and_explicit_markers(self) -> None:
        packet = EvidencePacket(
            evidence_packet_id=uuid.uuid4(),
            run_id=uuid.uuid4(),
            boundary_outcome_id=uuid.uuid4(),
            assembled_at=datetime.now(UTC),
            references=(
                EvidenceReference(
                    target_kind=EvidenceTargetKind.CANONICAL_RECORD,
                    target_id=uuid.uuid4(),
                ),
            ),
            markers=(
                EvidenceMarker(
                    marker_kind=EvidenceMarkerKind.UNAVAILABLE,
                    marker_context="bank_reference unavailable in the supplied export",
                    related_reference_index=0,
                ),
            ),
        )
        assert len(packet.references) == 1
        assert packet.markers[0].marker_kind is EvidenceMarkerKind.UNAVAILABLE

    def test_marker_must_point_at_a_reference_in_the_packet(self) -> None:
        with pytest.raises(MatchingContractError, match="related_reference_index"):
            EvidencePacket(
                evidence_packet_id=uuid.uuid4(),
                run_id=uuid.uuid4(),
                boundary_outcome_id=uuid.uuid4(),
                assembled_at=datetime.now(UTC),
                references=(),
                markers=(
                    EvidenceMarker(
                        marker_kind=EvidenceMarkerKind.MISSING,
                        marker_context="missing settlement line detail",
                        related_reference_index=0,
                    ),
                ),
            )

    def test_marker_without_a_reference_is_allowed(self) -> None:
        packet = EvidencePacket(
            evidence_packet_id=uuid.uuid4(),
            run_id=uuid.uuid4(),
            boundary_outcome_id=uuid.uuid4(),
            assembled_at=datetime.now(UTC),
            markers=(
                EvidenceMarker(
                    marker_kind=EvidenceMarkerKind.MISSING,
                    marker_context="no bank reference supplied",
                ),
            ),
        )
        assert packet.references == ()

    def test_blank_marker_context_is_rejected(self) -> None:
        with pytest.raises(MatchingContractError, match="marker_context must not be blank"):
            EvidenceMarker(marker_kind=EvidenceMarkerKind.UNRESOLVED, marker_context=" ")

    def test_packet_requires_a_time_zone(self) -> None:
        with pytest.raises(MatchingContractError, match="time zone"):
            EvidencePacket(
                evidence_packet_id=uuid.uuid4(),
                run_id=uuid.uuid4(),
                boundary_outcome_id=uuid.uuid4(),
                assembled_at=datetime(2026, 12, 28, 12, 0, 0),
            )

    def test_target_vocabulary_covers_only_implemented_targets(self) -> None:
        assert {kind.value for kind in EvidenceTargetKind} == {
            "source_file",
            "raw_source_record",
            "validation_result",
            "canonical_record",
            "comparison_unit",
            "reconciliation_run",
        }


class TestMatchingRunContext:
    def test_context_requires_at_least_one_boundary(self) -> None:
        with pytest.raises(MatchingContractError, match="at least one boundary"):
            _context(boundaries=())

    def test_context_rejects_a_repeated_boundary(self) -> None:
        with pytest.raises(MatchingContractError, match="same boundary twice"):
            _context(boundaries=(ORDERS_TO_PAYMENTS, ORDERS_TO_PAYMENTS))

    def test_context_requires_the_unresolved_parameters_to_stay_explicit(self) -> None:
        with pytest.raises(MatchingContractError, match="unresolved parameters"):
            _context(unresolved_parameters=())

    def test_default_unresolved_parameters_cite_oq_004(self) -> None:
        context = MatchingRunContext(
            run_id=uuid.uuid4(),
            snapshot_id=uuid.uuid4(),
            rule_version_id=uuid.uuid4(),
            rule_version_label="matching-rules-provisional",
            boundaries=(ORDERS_TO_PAYMENTS,),
        )
        assert len(context.unresolved_parameters) == len(UNRESOLVED_MATCHING_PARAMETERS)
        assert all(
            "OQ-004" in parameter.open_questions for parameter in context.unresolved_parameters
        )

    def test_context_rejects_a_unit_from_another_run(self) -> None:
        context = _context()
        with pytest.raises(MatchingContractError, match="belongs to another run"):
            context.validate_unit(_unit(run_id=uuid.uuid4()))

    def test_context_rejects_a_boundary_it_does_not_declare(self) -> None:
        run_id = uuid.uuid4()
        context = _context(run_id=run_id, boundaries=(ORDERS_TO_PAYMENTS,))
        unit = _unit(
            run_id=run_id,
            boundary=SETTLEMENTS_TO_BANK,
            members=(_settlement(), _bank()),
        )
        with pytest.raises(MatchingContractError, match="not declared for this run"):
            context.validate_unit(unit)

    def test_context_accepts_a_declared_unit(self) -> None:
        run_id = uuid.uuid4()
        context = _context(run_id=run_id)
        context.validate_unit(_unit(run_id=run_id))

    def test_context_validates_an_evaluation_through_its_unit(self) -> None:
        context = _context()
        unit = _unit(run_id=uuid.uuid4())
        evaluation = BoundaryEvaluation(
            unit=unit,
            outcome=_outcome(unit, disposition=BoundaryDisposition.UNMATCHED_EXCEPTION),
        )
        with pytest.raises(MatchingContractError, match="belongs to another run"):
            context.validate_evaluation(evaluation)


class TestNoRankingOrScoring:
    def test_no_contract_exposes_rank_score_or_selection_fields(self) -> None:
        for name in matching.__all__:
            candidate = getattr(matching, name)
            if not dataclasses.is_dataclass(candidate):
                continue
            for field in dataclasses.fields(candidate):
                lowered = field.name.lower()
                for fragment in FORBIDDEN_FIELD_FRAGMENTS:
                    assert fragment not in lowered, (
                        f"{name}.{field.name} exposes {fragment!r}, which Conservative "
                        "Matching must not record"
                    )
