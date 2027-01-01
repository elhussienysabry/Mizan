"""Unit tests for the matching persistence models and their guards.

These tests need no database. They keep the stored vocabularies equal to the
domain contracts, check the declared table and column set, check the append-only
repository surface, and check the member-side and composition guards directly.
"""

from __future__ import annotations

import uuid

import pytest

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
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.models import matching as matching_models
from mizan.infrastructure.database.models.canonical import CanonicalRecord
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRepository,
    _check_composition_counts,
    _check_member_sides,
)

pytestmark = pytest.mark.unit

EXPECTED_MATCHING_TABLES = {
    "matching_run",
    "comparison_unit",
    "comparison_unit_member",
    "boundary_outcome",
    "match_group",
    "match_group_member",
    "candidate_set",
    "candidate_set_member",
    "evidence_packet",
    "evidence_reference",
    "evidence_marker",
    "reference_target",
}

EXPECTED_MATCHING_COLUMNS = {
    "matching_run": {
        "matching_run_id",
        "snapshot_id",
        "ingestion_run_id",
        "canonicalization_run_id",
        "rule_version_id",
        "declared_boundaries",
        "run_status",
        "started_at",
        "finalized_at",
        "limitation_context",
    },
    "comparison_unit": {
        "comparison_unit_id",
        "matching_run_id",
        "boundary",
        "composition",
        "eligibility_state",
        "eligibility_basis",
        "recorded_at",
    },
    "comparison_unit_member": {
        "matching_run_id",
        "canonicalization_run_id",
        "comparison_unit_id",
        "canonical_record_id",
    },
    "boundary_outcome": {
        "boundary_outcome_id",
        "matching_run_id",
        "comparison_unit_id",
        "boundary",
        "disposition",
        "disposition_provenance",
        "reason_code",
        "unresolved_marker",
        "recorded_at",
    },
    "match_group": {"match_group_id", "matching_run_id", "boundary_outcome_id"},
    "match_group_member": {
        "matching_run_id",
        "canonicalization_run_id",
        "match_group_id",
        "canonical_record_id",
    },
    "candidate_set": {"candidate_set_id", "matching_run_id", "boundary_outcome_id"},
    "candidate_set_member": {
        "matching_run_id",
        "canonicalization_run_id",
        "candidate_set_id",
        "canonical_record_id",
    },
    "evidence_packet": {
        "evidence_packet_id",
        "matching_run_id",
        "boundary_outcome_id",
        "assembled_at",
    },
    "reference_target": {
        "target_id",
        "target_kind",
        "source_file_id",
        "raw_source_record_id",
        "validation_result_id",
        "canonical_record_id",
        "comparison_unit_id",
        "matching_run_id",
    },
    "evidence_reference": {
        "evidence_reference_id",
        "matching_run_id",
        "evidence_packet_id",
        "target_id",
        "cited_location",
        "cited_value_context",
    },
    "evidence_marker": {
        "evidence_marker_id",
        "matching_run_id",
        "evidence_packet_id",
        "marker_kind",
        "marker_context",
        "related_reference_id",
    },
}


def test_stored_vocabularies_match_the_domain_contracts() -> None:
    assert matching_models.BOUNDARY_VALUES == tuple(
        boundary.value for boundary in ReconciliationBoundary
    )
    assert matching_models.DISPOSITION_VALUES == tuple(
        disposition.value for disposition in BoundaryDisposition
    )
    assert matching_models.PROVENANCE_SOURCES == tuple(source.value for source in ProvenanceSource)
    assert matching_models.COMPOSITION_VALUES == tuple(
        composition.value for composition in RelationshipComposition
    )
    assert matching_models.ELIGIBILITY_STATES == tuple(state.value for state in UnitEligibility)
    assert matching_models.EVIDENCE_MARKER_KINDS == tuple(kind.value for kind in EvidenceMarkerKind)
    assert matching_models.EVIDENCE_TARGET_KINDS == tuple(kind.value for kind in EvidenceTargetKind)


def test_matching_tables_and_their_columns_are_declared() -> None:
    declared = set(Base.metadata.tables)
    assert EXPECTED_MATCHING_TABLES <= declared

    for table_name, expected_columns in EXPECTED_MATCHING_COLUMNS.items():
        actual = set(Base.metadata.tables[table_name].columns.keys())
        assert actual == expected_columns, table_name


def test_matching_structures_carry_no_rank_score_or_selection_column() -> None:
    forbidden = ("rank", "score", "confidence", "priority", "weight", "selected", "tolerance")
    for table_name in EXPECTED_MATCHING_TABLES:
        columns = set(Base.metadata.tables[table_name].columns.keys())
        for word in forbidden:
            assert not any(word in column for column in columns), (table_name, word)


def test_repository_exposes_no_update_or_delete_operation() -> None:
    public = {name for name in dir(MatchingRepository) if not name.startswith("_")}
    assert public == {
        "create_comparison_unit",
        "create_run",
        "finalize_run",
        "get_evidence_packet",
        "get_run",
        "list_boundary_outcomes",
        "list_comparison_units",
        "list_evidence_packets",
        "list_runs",
        "record_boundary_evaluation",
        "record_comparison_units",
        "record_declared_boundary_outcomes",
        "record_evidence_packet",
        "register_run",
    }


def _record(canonical_record_type: str, canonicalization_run_id: uuid.UUID) -> CanonicalRecord:
    return CanonicalRecord(
        canonical_record_id=uuid.uuid4(),
        canonicalization_run_id=canonicalization_run_id,
        source_record_id=uuid.uuid4(),
        ingestion_validation_result_id=uuid.uuid4(),
        canonical_record_type=canonical_record_type,
    )


def test_composition_guard_rejects_member_count_mismatch() -> None:
    order = _record("CanonicalOrder", uuid.uuid4())
    payments = [_record("CanonicalPaymentEvent", order.canonicalization_run_id) for _ in range(2)]

    with pytest.raises(MatchingIntegrityError):
        _check_composition_counts(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            members=(
                (order.canonical_record_id, "CanonicalOrder", MemberSide.FIRST_STAGE),
                (payments[0].canonical_record_id, "CanonicalPaymentEvent", MemberSide.SECOND_STAGE),
                (payments[1].canonical_record_id, "CanonicalPaymentEvent", MemberSide.SECOND_STAGE),
            ),
        )

    with pytest.raises(MatchingIntegrityError):
        _check_composition_counts(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            composition=RelationshipComposition.ONE_TO_MANY,
            members=((order.canonical_record_id, "CanonicalOrder", MemberSide.FIRST_STAGE),),
        )

    with pytest.raises(MatchingIntegrityError):
        _check_composition_counts(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            composition=RelationshipComposition.ONE_TO_ONE,
            members=(
                (order.canonical_record_id, "CanonicalOrder", MemberSide.FIRST_STAGE),
                (order.canonical_record_id, "CanonicalOrder", MemberSide.FIRST_STAGE),
            ),
        )


def test_member_side_guard_rejects_wrong_side_and_foreign_run() -> None:
    run_id = uuid.uuid4()
    order = _record("CanonicalOrder", run_id)
    payment = _record("CanonicalPaymentEvent", run_id)

    with pytest.raises(MatchingIntegrityError):
        _check_member_sides(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            members=((order.canonical_record_id, "CanonicalOrder", MemberSide.SECOND_STAGE),),
            canonicalization_run_id=run_id,
            records={order.canonical_record_id: order},
        )

    with pytest.raises(MatchingIntegrityError):
        _check_member_sides(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            members=((order.canonical_record_id, "CanonicalOrder", MemberSide.FIRST_STAGE),),
            canonicalization_run_id=uuid.uuid4(),
            records={order.canonical_record_id: order},
        )

    with pytest.raises(MatchingIntegrityError):
        _check_member_sides(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            members=((uuid.uuid4(), "CanonicalOrder", MemberSide.FIRST_STAGE),),
            canonicalization_run_id=run_id,
            records={},
        )

    with pytest.raises(MatchingIntegrityError):
        _check_member_sides(
            boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            members=((payment.canonical_record_id, "CanonicalOrder", MemberSide.FIRST_STAGE),),
            canonicalization_run_id=run_id,
            records={payment.canonical_record_id: payment},
        )
