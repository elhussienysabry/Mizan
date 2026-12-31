"""PostgreSQL integration tests for the matching persistence foundation.

These tests cover the additive matching migration, its same-run and one-only
constraints, the shared reference-target integrity, the transactional invariants
of the matching repository, and the unchanged ingestion and canonicalization
persistence. They use the isolated test database from `conftest.py` and never
point at the developer database.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import (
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
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalRecord,
    MappingConfigurationVersion,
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
    BoundaryOutcome as BoundaryOutcomeModel,
)
from mizan.infrastructure.database.models.matching import (
    CandidateSet as CandidateSetModel,
)
from mizan.infrastructure.database.models.matching import (
    CandidateSetMember,
    MatchGroupMember,
    MatchingRun,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.matching import ComparisonUnit as ComparisonUnitModel
from mizan.infrastructure.database.models.matching import (
    ComparisonUnitMember as ComparisonUnitMemberModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidenceMarker as EvidenceMarkerModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidencePacket as EvidencePacketModel,
)
from mizan.infrastructure.database.models.matching import (
    EvidenceReference as EvidenceReferenceModel,
)
from mizan.infrastructure.database.models.matching import (
    MatchGroup as MatchGroupModel,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRepository,
    MatchingRunStateError,
    NewMatchingRun,
)
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
CANONICAL_REVISION = "20261227_0003"
MATCHING_REVISION = "20261228_0004"
PROVENANCE_REVISION = "20261229_0005"
HEAD_REVISION = "20261230_0010"

EXISTING_TABLES = {
    "input_snapshot",
    "source_file",
    "raw_source_record",
    "rule_configuration_version",
    "processing_run",
    "validation_result",
    "technical_condition",
    "mapping_configuration_version",
    "canonicalization_run",
    "transformation_outcome",
    "canonical_record",
    "canonical_order",
    "canonical_payment_event",
    "canonical_settlement_batch",
    "canonical_settlement_line",
    "canonical_bank_transaction",
}

MATCHING_TABLES = {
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
    "financial_discrepancy_condition",
    "financial_condition_amount",
    "financial_exception",
    "financial_exception_history_event",
    "run_stage_outcome",
    "technical_processing_condition",
}

COMPARISON_TABLES = {
    "matching_run_identity_definition",
    "matching_run_identity_boundary_declaration",
    "matching_run_boundary_evaluation",
    "run_comparison",
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
}

ALL_TABLES = EXISTING_TABLES | MATCHING_TABLES | COMPARISON_TABLES

# Constraint sets of the two canonicalization relations that the new unique
# indexes touch. They must stay exactly as the canonical persistence revision
# created them.
EXPECTED_EXISTING_CONSTRAINTS = {
    "canonicalization_run": {
        "pk_canonicalization_run",
        "fk_canonicalization_run_ingestion_run_id_processing_run",
        "fk_canonicalization_run_mapping_version",
        "ck_canonicalization_run_run_status_allowed",
        "ck_canonicalization_run_run_status_finalized_pairing",
    },
    "canonical_record": {
        "pk_canonical_record",
        "fk_canonical_record_run",
        "fk_canonical_record_source_record_id_raw_source_record",
        "fk_canonical_record_validation_result",
        "uq_canonical_record_run_source_record",
        "uq_canonical_record_id_type",
        "uq_canonical_record_outcome_link",
        "ck_canonical_record_canonical_record_type_allowed",
    },
}

INSERT_ORDER = {
    "input_snapshot": 0,
    "rule_configuration_version": 0,
    "mapping_configuration_version": 0,
    "source_file": 1,
    "processing_run": 1,
    "raw_source_record": 2,
    "validation_result": 3,
    "canonicalization_run": 4,
    "canonical_record": 5,
    "matching_run": 6,
    "comparison_unit": 7,
    "comparison_unit_member": 8,
    "boundary_outcome": 9,
    "match_group": 10,
    "candidate_set": 10,
    "match_group_member": 11,
    "candidate_set_member": 11,
    "evidence_packet": 12,
    "reference_target": 13,
    "evidence_reference": 14,
    "evidence_marker": 15,
}

TRUNCATE_TABLES = (
    "evidence_marker",
    "evidence_reference",
    "reference_target",
    "evidence_packet",
    "candidate_set_member",
    "candidate_set",
    "match_group_member",
    "match_group",
    "boundary_outcome",
    "comparison_unit_member",
    "comparison_unit",
    "matching_run",
    "transformation_outcome",
    "canonical_bank_transaction",
    "canonical_settlement_line",
    "canonical_settlement_batch",
    "canonical_payment_event",
    "canonical_order",
    "canonical_record",
    "canonicalization_run",
    "mapping_configuration_version",
    "technical_condition",
    "validation_result",
    "raw_source_record",
    "source_file",
    "processing_run",
    "rule_configuration_version",
    "input_snapshot",
)

ORDER_TYPE = "CanonicalOrder"
PAYMENT_TYPE = "CanonicalPaymentEvent"
NOW = datetime(2026, 1, 1, tzinfo=UTC)


@dataclass(frozen=True)
class Parents:
    snapshot_id: uuid.UUID
    file_id: uuid.UUID
    rule_version_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    mapping_version_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    order_ids: tuple[uuid.UUID, ...]
    payment_ids: tuple[uuid.UUID, ...]
    record_ids: tuple[uuid.UUID, ...]
    validation_result_ids: tuple[uuid.UUID, ...]

    @property
    def canonical_record_ids(self) -> tuple[uuid.UUID, ...]:
        return self.order_ids + self.payment_ids


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


def _commit(session_factory: sessionmaker[Session], *objects: object) -> None:
    groups: dict[int, list[object]] = {}
    for obj in objects:
        table_name = obj.__table__.name  # type: ignore[attr-defined]
        groups.setdefault(INSERT_ORDER[table_name], []).append(obj)
    with session_factory() as session:
        for rank in sorted(groups):
            session.add_all(groups[rank])
            session.flush()
        session.commit()


@pytest.fixture
def session_factory(migrated_engine, truncate_test_tables) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        truncate_test_tables(connection, TRUNCATE_TABLES)
    return build_session_factory(migrated_engine)


@pytest.fixture
def parents(session_factory: sessionmaker[Session]) -> Parents:
    snapshot_id = uuid.uuid4()
    file_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()

    record_ids = tuple(uuid.uuid4() for _ in range(10))
    validation_result_ids = tuple(uuid.uuid4() for _ in range(10))
    raw_records = [
        RawSourceRecord(
            record_id=record_id,
            snapshot_id=snapshot_id,
            file_id=file_id,
            record_ordinal=index + 1,
            source_row_number=index + 2,
            cells=["value"],
        )
        for index, record_id in enumerate(record_ids)
    ]
    validation_results = [
        ValidationResult(
            result_id=result_id,
            run_id=ingestion_run_id,
            snapshot_id=snapshot_id,
            subject_kind="record",
            source_file_id=None,
            raw_record_id=record_id,
            outcome="valid",
            recorded_at=NOW,
        )
        for result_id, record_id in zip(validation_result_ids, record_ids, strict=True)
    ]

    canonical_types = (
        ORDER_TYPE,
        ORDER_TYPE,
        ORDER_TYPE,
        ORDER_TYPE,
        PAYMENT_TYPE,
        PAYMENT_TYPE,
        PAYMENT_TYPE,
        PAYMENT_TYPE,
        PAYMENT_TYPE,
        PAYMENT_TYPE,
    )
    canonical_records = [
        CanonicalRecord(
            canonical_record_id=uuid.uuid4(),
            canonicalization_run_id=canonicalization_run_id,
            source_record_id=record_id,
            ingestion_validation_result_id=result_id,
            canonical_record_type=record_type,
        )
        for record_id, result_id, record_type in zip(
            record_ids, validation_result_ids, canonical_types, strict=True
        )
    ]

    _commit(
        session_factory,
        InputSnapshot(
            snapshot_id=snapshot_id,
            declared_at=NOW,
            supplied_reference="matching-foundation",
            period_context=None,
        ),
        SourceFile(
            file_id=file_id,
            snapshot_id=snapshot_id,
            file_ordinal=1,
            supplied_file_name="orders.csv",
            source_category="Orders",
            file_content=None,
            size_bytes=None,
            sha256=None,
            extracted_header=None,
        ),
        RuleConfigurationVersion(
            rule_version_id=rule_version_id,
            version_label="matching-rules-1",
            configuration_format_version="1",
            definition_payload={"scope": "matching", "provisional": True},
            provisional_label="matching rules provisional under OQ-004",
            declared_at=NOW,
        ),
        ProcessingRun(
            run_id=ingestion_run_id,
            snapshot_id=snapshot_id,
            rule_version_id=rule_version_id,
            started_at=NOW,
            run_status="finalized",
            finalized_at=NOW,
        ),
        MappingConfigurationVersion(
            mapping_version_id=mapping_version_id,
            version_label="canonical-mapping-matching-1",
            configuration_format_version="1",
            definition_payload={
                "scope": "canonicalization_mapping",
                "canonical_contract_version": "1",
                "source_schemas": [],
            },
            definition_sha256=hashlib.sha256(b"matching-foundation").hexdigest(),
            declared_at=NOW,
        ),
        CanonicalizationRun(
            canonicalization_run_id=canonicalization_run_id,
            ingestion_run_id=ingestion_run_id,
            mapping_version_id=mapping_version_id,
            started_at=NOW,
            run_status="COMPLETED",
            finalized_at=NOW,
        ),
        *raw_records,
        *validation_results,
        *canonical_records,
    )

    order_ids = tuple(
        record.canonical_record_id
        for record in canonical_records
        if record.canonical_record_type == ORDER_TYPE
    )
    payment_ids = tuple(
        record.canonical_record_id
        for record in canonical_records
        if record.canonical_record_type == PAYMENT_TYPE
    )

    return Parents(
        snapshot_id=snapshot_id,
        file_id=file_id,
        rule_version_id=rule_version_id,
        ingestion_run_id=ingestion_run_id,
        mapping_version_id=mapping_version_id,
        canonicalization_run_id=canonicalization_run_id,
        order_ids=order_ids,
        payment_ids=payment_ids,
        record_ids=record_ids,
        validation_result_ids=validation_result_ids,
    )


def _new_run(parents: Parents, **overrides: object) -> NewMatchingRun:
    values: dict[str, object] = {
        "matching_run_id": uuid.uuid4(),
        "snapshot_id": parents.snapshot_id,
        "ingestion_run_id": parents.ingestion_run_id,
        "canonicalization_run_id": parents.canonicalization_run_id,
        "rule_version_id": parents.rule_version_id,
        "boundaries": (ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
        "started_at": NOW,
    }
    values.update(overrides)
    return NewMatchingRun(**values)  # type: ignore[arg-type]


def _unit(
    run_id: uuid.UUID,
    *,
    order_ids: tuple[uuid.UUID, ...] = (),
    payment_ids: tuple[uuid.UUID, ...] = (),
    composition: RelationshipComposition = RelationshipComposition.ONE_TO_ONE,
    eligibility: UnitEligibility = UnitEligibility.ELIGIBLE,
    unit_id: uuid.UUID | None = None,
) -> ComparisonUnit:
    members = tuple(
        ComparisonUnitMember(
            canonical_record_id=order_id,
            canonical_record_type=ORDER_TYPE,
            side=MemberSide.FIRST_STAGE,
        )
        for order_id in order_ids
    ) + tuple(
        ComparisonUnitMember(
            canonical_record_id=payment_id,
            canonical_record_type=PAYMENT_TYPE,
            side=MemberSide.SECOND_STAGE,
        )
        for payment_id in payment_ids
    )
    return ComparisonUnit(
        comparison_unit_id=unit_id or uuid.uuid4(),
        run_id=run_id,
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        composition=composition,
        eligibility=eligibility,
        members=members,
    )


def _evaluation(
    unit: ComparisonUnit,
    disposition: BoundaryDisposition,
    *,
    members: tuple[uuid.UUID, ...] = (),
    provenance: ProvenanceSource = ProvenanceSource.ENGINE_EVALUATED,
) -> BoundaryEvaluation:
    outcome = BoundaryOutcome(
        boundary_outcome_id=uuid.uuid4(),
        run_id=unit.run_id,
        boundary=unit.boundary,
        disposition=disposition,
        disposition_provenance=provenance,
        reason_code=None,
        unresolved_marker="OQ-004 rules remain unresolved",
    )
    if disposition is BoundaryDisposition.CONFIRMED_MATCH:
        return BoundaryEvaluation(
            unit=unit,
            outcome=outcome,
            match_group=MatchGroup(
                match_group_id=uuid.uuid4(),
                run_id=unit.run_id,
                boundary_outcome_id=outcome.boundary_outcome_id,
                member_record_ids=members or unit.member_record_ids,
            ),
        )
    if disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
        return BoundaryEvaluation(
            unit=unit,
            outcome=outcome,
            candidate_set=CandidateSet(
                candidate_set_id=uuid.uuid4(),
                run_id=unit.run_id,
                boundary_outcome_id=outcome.boundary_outcome_id,
                member_record_ids=members or unit.member_record_ids,
            ),
        )
    return BoundaryEvaluation(unit=unit, outcome=outcome)


def _declared_draft(
    run_id: uuid.UUID,
    unit: ComparisonUnit,
    disposition: BoundaryDisposition,
    *,
    provenance: ProvenanceSource = ProvenanceSource.CALLER_DECLARED,
    members: tuple[uuid.UUID, ...] = (),
    reason_code: str | None = "declared by the caller",
    unresolved_marker: str | None = None,
) -> BoundaryOutcomeDraft:
    outcome_id = uuid.uuid4()
    composition_members = members or unit.member_record_ids
    match_group: MatchGroup | None = None
    candidate_set: CandidateSet | None = None
    if disposition is BoundaryDisposition.CONFIRMED_MATCH:
        match_group = MatchGroup(
            match_group_id=uuid.uuid4(),
            run_id=run_id,
            boundary_outcome_id=outcome_id,
            member_record_ids=composition_members,
        )
    elif disposition is BoundaryDisposition.AMBIGUOUS_CANDIDATE:
        candidate_set = CandidateSet(
            candidate_set_id=uuid.uuid4(),
            run_id=run_id,
            boundary_outcome_id=outcome_id,
            member_record_ids=composition_members,
        )
    return BoundaryOutcomeDraft(
        boundary_outcome_id=outcome_id,
        run_id=run_id,
        comparison_unit_id=unit.comparison_unit_id,
        disposition=disposition,
        disposition_provenance=provenance,
        reason_code=reason_code,
        unresolved_marker=unresolved_marker,
        match_group=match_group,
        candidate_set=candidate_set,
    )


def _expect_integrity_error(
    session_factory: sessionmaker[Session],
    *objects: object,
) -> None:
    with pytest.raises(IntegrityError):
        with session_factory() as session:
            session.add_all(objects)
            session.flush()


def test_all_tables_and_columns_match_declared_metadata(migrated_engine) -> None:
    from mizan.infrastructure.database.base import Base

    inspector = inspect(migrated_engine)
    database_tables = set(inspector.get_table_names()) - {"alembic_version"}

    assert database_tables == ALL_TABLES
    for table_name in ALL_TABLES:
        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        metadata_columns = set(Base.metadata.tables[table_name].columns.keys())
        assert database_columns == metadata_columns, table_name


def test_existing_canonicalization_constraints_are_unchanged(migrated_engine) -> None:
    with migrated_engine.connect() as connection:
        rows = (
            connection.execute(
                text(
                    "SELECT rel.relname AS table_name, con.conname, con.contype, "
                    "con.confdeltype, con.confupdtype "
                    "FROM pg_constraint con "
                    "JOIN pg_class rel ON rel.oid = con.conrelid "
                    "JOIN pg_namespace ns ON ns.oid = rel.relnamespace "
                    "WHERE ns.nspname = 'public' AND con.contype IN ('p', 'u', 'c', 'f')"
                )
            )
            .mappings()
            .all()
        )
        indexes = {
            row[0]
            for row in connection.execute(
                text(
                    "SELECT indexname FROM pg_indexes WHERE schemaname = 'public' "
                    "AND tablename IN ('canonicalization_run', 'canonical_record')"
                )
            )
        }

    constraints_by_table: dict[str, set[str]] = {}
    for row in rows:
        constraints_by_table.setdefault(row["table_name"], set()).add(row["conname"])

    for table_name, expected in EXPECTED_EXISTING_CONSTRAINTS.items():
        assert constraints_by_table[table_name] == expected

    # The two additive unique indexes are the only change to existing relations.
    assert {
        "uq_canonicalization_run_id_ingestion_run",
        "uq_canonical_record_run_record",
    } <= indexes
    assert "ix_canonicalization_run_ingestion_run_id" in indexes
    assert "ix_canonicalization_run_mapping_version_id" in indexes

    matching_foreign_keys = [
        row for row in rows if row["table_name"] in MATCHING_TABLES and row["contype"] == "f"
    ]
    assert matching_foreign_keys
    for row in matching_foreign_keys:
        assert row["confdeltype"] == "r"
        assert row["confupdtype"] == "r"


def test_matching_run_registration_enforces_lineage(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)

    with session_factory() as session:
        stored = session.get(MatchingRun, run.matching_run_id)
        assert stored is not None
        assert stored.run_status == "RUNNING"
        assert stored.canonicalization_run_id == parents.canonicalization_run_id
        assert stored.declared_boundaries == ["orders_to_payments"]

    other_snapshot = uuid.uuid4()
    _commit(
        session_factory,
        InputSnapshot(
            snapshot_id=other_snapshot,
            declared_at=NOW,
            supplied_reference=None,
            period_context=None,
        ),
    )

    with pytest.raises(MatchingIntegrityError):
        repository.register_run(_new_run(parents, snapshot_id=other_snapshot))
    with pytest.raises(MatchingIntegrityError):
        repository.register_run(_new_run(parents, ingestion_run_id=uuid.uuid4()))
    with pytest.raises(IntegrityError):
        repository.register_run(_new_run(parents, rule_version_id=uuid.uuid4()))
    with pytest.raises(MatchingIntegrityError):
        repository.register_run(_new_run(parents, boundaries=()))


def test_matching_run_requires_a_settled_canonicalization_run(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    running_canonicalization_run_id = uuid.uuid4()
    _commit(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=running_canonicalization_run_id,
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=parents.mapping_version_id,
            started_at=NOW,
            run_status="RUNNING",
            finalized_at=None,
        ),
    )

    repository = MatchingRepository(session_factory)
    with pytest.raises(MatchingRunStateError):
        repository.register_run(
            _new_run(parents, canonicalization_run_id=running_canonicalization_run_id)
        )


def test_comparison_unit_members_are_same_run_and_unique(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)

    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)

    with session_factory() as session:
        members = session.scalars(select(ComparisonUnitMemberModel)).all()
        assert {(member.comparison_unit_id, member.canonical_record_id) for member in members} == {
            (unit.comparison_unit_id, parents.order_ids[0]),
            (unit.comparison_unit_id, parents.payment_ids[0]),
        }
        assert all(member.matching_run_id == run.matching_run_id for member in members)

    # A duplicate member row is rejected by the composite primary key.
    _expect_integrity_error(
        session_factory,
        ComparisonUnitMemberModel(
            matching_run_id=run.matching_run_id,
            canonicalization_run_id=parents.canonicalization_run_id,
            comparison_unit_id=unit.comparison_unit_id,
            canonical_record_id=parents.order_ids[0],
        ),
    )

    # A member that points at another run is rejected by the same-run key.
    other_run = _new_run(parents)
    _commit(
        session_factory,
        MatchingRun(
            matching_run_id=other_run.matching_run_id,
            snapshot_id=other_run.snapshot_id,
            ingestion_run_id=other_run.ingestion_run_id,
            canonicalization_run_id=other_run.canonicalization_run_id,
            rule_version_id=other_run.rule_version_id,
            declared_boundaries=["orders_to_payments"],
            run_status="RUNNING",
            started_at=NOW,
            finalized_at=None,
        ),
    )
    _expect_integrity_error(
        session_factory,
        ComparisonUnitMemberModel(
            matching_run_id=run.matching_run_id,
            canonicalization_run_id=parents.canonicalization_run_id,
            comparison_unit_id=uuid.uuid4(),
            canonical_record_id=parents.order_ids[0],
        ),
    )
    _expect_integrity_error(
        session_factory,
        ComparisonUnitModel(
            comparison_unit_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            boundary="orders_to_payments",
            composition="2:1",
            eligibility_state="Eligible",
            eligibility_basis=None,
            recorded_at=NOW,
        ),
    )


def test_members_from_another_canonicalization_run_are_rejected(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    foreign_canonicalization_run_id = uuid.uuid4()
    foreign_record_id = uuid.uuid4()
    _commit(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=foreign_canonicalization_run_id,
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=parents.mapping_version_id,
            started_at=NOW,
            run_status="COMPLETED",
            finalized_at=NOW,
        ),
        CanonicalRecord(
            canonical_record_id=foreign_record_id,
            canonicalization_run_id=foreign_canonicalization_run_id,
            source_record_id=parents.record_ids[0],
            ingestion_validation_result_id=parents.validation_result_ids[0],
            canonical_record_type=ORDER_TYPE,
        ),
    )

    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)

    unit = _unit(
        run.matching_run_id,
        order_ids=(foreign_record_id,),
        payment_ids=parents.payment_ids[:1],
    )
    with pytest.raises(MatchingIntegrityError):
        repository.create_comparison_unit(unit, recorded_at=NOW)

    _expect_integrity_error(
        session_factory,
        ComparisonUnitModel(
            comparison_unit_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            boundary="orders_to_payments",
            composition="1:1",
            eligibility_state="Eligible",
            eligibility_basis=None,
            recorded_at=NOW,
        ),
        ComparisonUnitMemberModel(
            matching_run_id=run.matching_run_id,
            canonicalization_run_id=foreign_canonicalization_run_id,
            comparison_unit_id=uuid.uuid4(),
            canonical_record_id=foreign_record_id,
        ),
    )


def test_at_most_one_boundary_outcome_per_unit(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)

    evaluation = _evaluation(unit, BoundaryDisposition.CONFIRMED_MATCH)
    repository.record_boundary_evaluation(evaluation, recorded_at=NOW)

    with pytest.raises(MatchingIntegrityError):
        repository.record_boundary_evaluation(
            _evaluation(unit, BoundaryDisposition.UNMATCHED_EXCEPTION), recorded_at=NOW
        )

    _expect_integrity_error(
        session_factory,
        BoundaryOutcomeModel(
            boundary_outcome_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            comparison_unit_id=unit.comparison_unit_id,
            boundary="orders_to_payments",
            disposition="Unmatched / Exception",
            disposition_provenance="engine_evaluated",
            reason_code=None,
            unresolved_marker="second outcome",
            recorded_at=NOW,
        ),
    )


def test_outcomes_require_an_eligible_unit_and_a_reason_or_marker(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)

    ineligible = _unit(
        run.matching_run_id,
        order_ids=parents.order_ids[:1],
        payment_ids=parents.payment_ids[:1],
        eligibility=UnitEligibility.INELIGIBLE,
    )
    repository.create_comparison_unit(ineligible, recorded_at=NOW)
    with pytest.raises(MatchingIntegrityError):
        repository.record_boundary_evaluation(
            _evaluation(ineligible, BoundaryDisposition.UNMATCHED_EXCEPTION),
            recorded_at=NOW,
        )

    undetermined = _unit(
        run.matching_run_id,
        order_ids=parents.order_ids[1:2],
        payment_ids=parents.payment_ids[1:2],
        eligibility=UnitEligibility.UNDETERMINED,
    )
    repository.create_comparison_unit(undetermined, recorded_at=NOW)
    with pytest.raises(MatchingIntegrityError):
        repository.record_boundary_evaluation(
            _evaluation(undetermined, BoundaryDisposition.UNMATCHED_EXCEPTION),
            recorded_at=NOW,
        )

    _expect_integrity_error(
        session_factory,
        BoundaryOutcomeModel(
            boundary_outcome_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            comparison_unit_id=ineligible.comparison_unit_id,
            boundary="orders_to_payments",
            disposition="Unmatched / Exception",
            disposition_provenance="engine_evaluated",
            reason_code=None,
            unresolved_marker=None,
            recorded_at=NOW,
        ),
    )
    _expect_integrity_error(
        session_factory,
        BoundaryOutcomeModel(
            boundary_outcome_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            comparison_unit_id=ineligible.comparison_unit_id,
            boundary="orders_to_payments",
            disposition="Matched",
            disposition_provenance="engine_evaluated",
            reason_code="code",
            unresolved_marker=None,
            recorded_at=NOW,
        ),
    )


def test_disposition_composition_alignment(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)

    confirmed = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    ambiguous = _unit(
        run.matching_run_id,
        order_ids=parents.order_ids[1:2],
        payment_ids=parents.payment_ids[1:3],
        composition=RelationshipComposition.ONE_TO_MANY,
    )
    unmatched = _unit(
        run.matching_run_id, order_ids=parents.order_ids[2:3], payment_ids=parents.payment_ids[3:4]
    )

    repository.create_comparison_unit(confirmed, recorded_at=NOW)
    repository.create_comparison_unit(ambiguous, recorded_at=NOW)
    repository.create_comparison_unit(unmatched, recorded_at=NOW)

    confirmed_evaluation = _evaluation(confirmed, BoundaryDisposition.CONFIRMED_MATCH)
    ambiguous_evaluation = _evaluation(ambiguous, BoundaryDisposition.AMBIGUOUS_CANDIDATE)
    unmatched_evaluation = _evaluation(unmatched, BoundaryDisposition.UNMATCHED_EXCEPTION)

    repository.record_boundary_evaluation(confirmed_evaluation, recorded_at=NOW)
    repository.record_boundary_evaluation(ambiguous_evaluation, recorded_at=NOW)
    repository.record_boundary_evaluation(unmatched_evaluation, recorded_at=NOW)

    with session_factory() as session:
        groups = session.scalars(select(MatchGroupModel)).all()
        sets = session.scalars(select(CandidateSetModel)).all()
        group_members = session.scalars(select(MatchGroupMember)).all()
        set_members = session.scalars(select(CandidateSetMember)).all()
        unmatched_outcome = session.get(
            BoundaryOutcomeModel, unmatched_evaluation.outcome.boundary_outcome_id
        )

    assert [(group.boundary_outcome_id) for group in groups] == [
        confirmed_evaluation.outcome.boundary_outcome_id
    ]
    assert [owner.boundary_outcome_id for owner in sets] == [
        ambiguous_evaluation.outcome.boundary_outcome_id
    ]
    assert len(group_members) == 2
    assert len(set_members) == 3
    assert unmatched_outcome is not None
    assert unmatched_outcome.disposition == "Unmatched / Exception"

    # One owner per outcome per kind.
    _expect_integrity_error(
        session_factory,
        MatchGroupModel(
            match_group_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            boundary_outcome_id=confirmed_evaluation.outcome.boundary_outcome_id,
        ),
    )
    _expect_integrity_error(
        session_factory,
        CandidateSetModel(
            candidate_set_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            boundary_outcome_id=ambiguous_evaluation.outcome.boundary_outcome_id,
        ),
    )

    # A composition member must be a member of the evaluated unit.
    with pytest.raises(MatchingContractError):
        _evaluation(
            confirmed,
            BoundaryDisposition.CONFIRMED_MATCH,
            members=(parents.payment_ids[2],),
        )


def test_evidence_packet_ownership_and_reference_integrity(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)
    evaluation = _evaluation(unit, BoundaryDisposition.CONFIRMED_MATCH)
    repository.record_boundary_evaluation(evaluation, recorded_at=NOW)
    outcome_id = evaluation.outcome.boundary_outcome_id

    packet = EvidencePacket(
        evidence_packet_id=uuid.uuid4(),
        run_id=run.matching_run_id,
        boundary_outcome_id=outcome_id,
        assembled_at=NOW,
        references=(
            EvidenceReference(
                target_kind=EvidenceTargetKind.CANONICAL_RECORD,
                target_id=parents.order_ids[0],
                cited_location="Order ID",
            ),
            EvidenceReference(
                target_kind=EvidenceTargetKind.RAW_SOURCE_RECORD,
                target_id=parents.record_ids[0],
            ),
            EvidenceReference(
                target_kind=EvidenceTargetKind.SOURCE_FILE,
                target_id=parents.file_id,
            ),
            EvidenceReference(
                target_kind=EvidenceTargetKind.VALIDATION_RESULT,
                target_id=parents.validation_result_ids[0],
            ),
            EvidenceReference(
                target_kind=EvidenceTargetKind.COMPARISON_UNIT,
                target_id=unit.comparison_unit_id,
            ),
            EvidenceReference(
                target_kind=EvidenceTargetKind.RECONCILIATION_RUN,
                target_id=run.matching_run_id,
            ),
        ),
        markers=(
            EvidenceMarker(
                marker_kind=EvidenceMarkerKind.UNAVAILABLE,
                marker_context="bank reference was not supplied",
            ),
        ),
    )
    repository.record_evidence_packet(packet)

    with session_factory() as session:
        targets = session.scalars(select(ReferenceTarget)).all()
        references = session.scalars(select(EvidenceReferenceModel)).all()
        stored_markers = session.scalars(select(EvidenceMarkerModel)).all()

    assert len(targets) == 6
    assert len(references) == 6
    for target in targets:
        non_null = [
            target.source_file_id,
            target.raw_source_record_id,
            target.validation_result_id,
            target.canonical_record_id,
            target.comparison_unit_id,
            target.matching_run_id,
        ]
        assert sum(value is not None for value in non_null) == 1
    assert len(stored_markers) == 1
    assert stored_markers[0].marker_kind == "unavailable"
    assert stored_markers[0].related_reference_id is None

    # One packet per outcome.
    with pytest.raises(MatchingIntegrityError):
        repository.record_evidence_packet(
            EvidencePacket(
                evidence_packet_id=uuid.uuid4(),
                run_id=run.matching_run_id,
                boundary_outcome_id=outcome_id,
                assembled_at=NOW,
            )
        )

    # A reference to a missing target is rejected, and the packet is not written.
    second_unit = _unit(
        run.matching_run_id,
        order_ids=parents.order_ids[1:2],
        payment_ids=parents.payment_ids[1:2],
    )
    repository.create_comparison_unit(second_unit, recorded_at=NOW)
    second_evaluation = _evaluation(second_unit, BoundaryDisposition.CONFIRMED_MATCH)
    repository.record_boundary_evaluation(second_evaluation, recorded_at=NOW)
    missing_packet_id = uuid.uuid4()
    with pytest.raises(MatchingIntegrityError):
        repository.record_evidence_packet(
            EvidencePacket(
                evidence_packet_id=missing_packet_id,
                run_id=run.matching_run_id,
                boundary_outcome_id=second_evaluation.outcome.boundary_outcome_id,
                assembled_at=NOW,
                references=(
                    EvidenceReference(
                        target_kind=EvidenceTargetKind.CANONICAL_RECORD,
                        target_id=uuid.uuid4(),
                    ),
                ),
            )
        )

    with session_factory() as session:
        assert session.get(EvidencePacketModel, missing_packet_id) is None
        assert len(session.scalars(select(EvidencePacketModel)).all()) == 1

    # Reference-target shape: exactly one real target, and the kind must match.
    _expect_integrity_error(
        session_factory,
        ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind="canonical_record",
            canonical_record_id=parents.order_ids[0],
            source_file_id=parents.file_id,
        ),
    )
    _expect_integrity_error(
        session_factory,
        ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind="source_file",
            canonical_record_id=parents.order_ids[0],
        ),
    )
    _expect_integrity_error(
        session_factory,
        ReferenceTarget(
            target_id=uuid.uuid4(),
            target_kind="canonical_record",
            canonical_record_id=uuid.uuid4(),
        ),
    )
    _expect_integrity_error(
        session_factory,
        ReferenceTarget(target_id=uuid.uuid4(), target_kind="bank_transaction"),
    )


def test_markers_belong_to_their_packet_and_run(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)
    first = _evaluation(unit, BoundaryDisposition.UNMATCHED_EXCEPTION)
    repository.record_boundary_evaluation(first, recorded_at=NOW)

    second_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[1:2], payment_ids=parents.payment_ids[1:2]
    )
    repository.create_comparison_unit(second_unit, recorded_at=NOW)
    second = _evaluation(second_unit, BoundaryDisposition.UNMATCHED_EXCEPTION)
    repository.record_boundary_evaluation(second, recorded_at=NOW)

    stored_reference_id = uuid.uuid4()
    first_packet = EvidencePacket(
        evidence_packet_id=uuid.uuid4(),
        run_id=run.matching_run_id,
        boundary_outcome_id=first.outcome.boundary_outcome_id,
        assembled_at=NOW,
        references=(
            EvidenceReference(
                target_kind=EvidenceTargetKind.CANONICAL_RECORD,
                target_id=parents.order_ids[0],
            ),
        ),
        markers=(
            EvidenceMarker(
                marker_kind=EvidenceMarkerKind.CONTRADICTORY,
                marker_context="supplied reference conflicts with the amount",
                related_reference_index=0,
            ),
        ),
    )
    repository.record_evidence_packet(first_packet)

    with session_factory() as session:
        stored_reference_id = session.scalars(
            select(EvidenceReferenceModel.evidence_reference_id)
        ).one()
        markers = session.scalars(select(EvidenceMarkerModel)).all()
    assert markers[0].related_reference_id == stored_reference_id

    # An unrelated marker kind is rejected.
    _expect_integrity_error(
        session_factory,
        EvidenceMarkerModel(
            evidence_marker_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            evidence_packet_id=first_packet.evidence_packet_id,
            marker_kind="assumed",
            marker_context=None,
            related_reference_id=None,
        ),
    )

    # A marker cannot relate to a reference of another packet.
    second_packet = EvidencePacket(
        evidence_packet_id=uuid.uuid4(),
        run_id=run.matching_run_id,
        boundary_outcome_id=second.outcome.boundary_outcome_id,
        assembled_at=NOW,
    )
    repository.record_evidence_packet(second_packet)
    _expect_integrity_error(
        session_factory,
        EvidenceMarkerModel(
            evidence_marker_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            evidence_packet_id=second_packet.evidence_packet_id,
            marker_kind="missing",
            marker_context="cross-packet marker",
            related_reference_id=stored_reference_id,
        ),
    )


def test_append_only_history_is_protected_by_restrict_foreign_keys(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)
    evaluation = _evaluation(unit, BoundaryDisposition.CONFIRMED_MATCH)
    repository.record_boundary_evaluation(evaluation, recorded_at=NOW)

    with session_factory() as session:
        with pytest.raises(IntegrityError):
            session.execute(
                text("DELETE FROM matching_run WHERE matching_run_id = :run_id"),
                {"run_id": run.matching_run_id},
            )
            session.flush()
        session.rollback()

    with session_factory() as session:
        with pytest.raises(IntegrityError):
            session.execute(
                text("DELETE FROM canonical_record WHERE canonical_record_id = :record_id"),
                {"record_id": parents.order_ids[0]},
            )
            session.flush()
        session.rollback()

    with session_factory() as session:
        assert session.get(MatchingRun, run.matching_run_id) is not None
        assert len(session.scalars(select(MatchGroupMember)).all()) == 2
        assert len(session.scalars(select(CandidateSetMember)).all()) == 0
        assert len(session.scalars(select(CanonicalRecord)).all()) == 10


def test_record_boundary_evaluation_persists_the_explicit_outcome_provenance(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    evaluated_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    declared_provenance_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[1:2], payment_ids=parents.payment_ids[1:2]
    )
    repository.create_comparison_unit(evaluated_unit, recorded_at=NOW)
    repository.create_comparison_unit(declared_provenance_unit, recorded_at=NOW)

    evaluated = _evaluation(evaluated_unit, BoundaryDisposition.UNMATCHED_EXCEPTION)
    explicitly_declared = _evaluation(
        declared_provenance_unit,
        BoundaryDisposition.UNMATCHED_EXCEPTION,
        provenance=ProvenanceSource.CALLER_DECLARED,
    )
    repository.record_boundary_evaluation(evaluated, recorded_at=NOW)
    repository.record_boundary_evaluation(explicitly_declared, recorded_at=NOW)

    with session_factory() as session:
        stored = {
            row.boundary_outcome_id: row
            for row in session.scalars(select(BoundaryOutcomeModel)).all()
        }
    assert (
        stored[evaluated.outcome.boundary_outcome_id].disposition_provenance == "engine_evaluated"
    )
    assert (
        stored[explicitly_declared.outcome.boundary_outcome_id].disposition_provenance
        == "caller_declared"
    )


def test_record_declared_boundary_outcomes_persists_provenance_and_composition(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    confirmed = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    ambiguous = _unit(
        run.matching_run_id,
        order_ids=parents.order_ids[1:2],
        payment_ids=parents.payment_ids[1:3],
        composition=RelationshipComposition.ONE_TO_MANY,
    )
    unmatched = _unit(
        run.matching_run_id, order_ids=parents.order_ids[2:3], payment_ids=parents.payment_ids[3:4]
    )
    for unit in (confirmed, ambiguous, unmatched):
        repository.create_comparison_unit(unit, recorded_at=NOW)

    drafts = (
        _declared_draft(run.matching_run_id, confirmed, BoundaryDisposition.CONFIRMED_MATCH),
        _declared_draft(run.matching_run_id, ambiguous, BoundaryDisposition.AMBIGUOUS_CANDIDATE),
        _declared_draft(
            run.matching_run_id,
            unmatched,
            BoundaryDisposition.UNMATCHED_EXCEPTION,
            reason_code=None,
            unresolved_marker="caller supplied no reason category",
        ),
    )

    recorded = repository.record_declared_boundary_outcomes(drafts, recorded_at=NOW)

    assert len(recorded) == 3
    assert [record.boundary_outcome_id for record in recorded] == [
        draft.boundary_outcome_id for draft in drafts
    ]
    assert [record.comparison_unit_id for record in recorded] == [
        draft.comparison_unit_id for draft in drafts
    ]
    assert {record.disposition_provenance for record in recorded} == {"caller_declared"}
    assert {record.recorded_at for record in recorded} == {NOW}
    assert recorded[0].match_group_id == drafts[0].match_group.match_group_id  # type: ignore[union-attr]
    assert recorded[1].candidate_set_id == drafts[1].candidate_set.candidate_set_id  # type: ignore[union-attr]
    assert recorded[2].match_group_id is None
    assert recorded[2].candidate_set_id is None

    with session_factory() as session:
        outcomes = {
            row.boundary_outcome_id: row
            for row in session.scalars(select(BoundaryOutcomeModel)).all()
        }
        groups = session.scalars(select(MatchGroupModel)).all()
        candidate_sets = session.scalars(select(CandidateSetModel)).all()
        group_members = session.scalars(select(MatchGroupMember)).all()
        candidate_members = session.scalars(select(CandidateSetMember)).all()

    assert set(outcomes) == {draft.boundary_outcome_id for draft in drafts}
    for draft in drafts:
        row = outcomes[draft.boundary_outcome_id]
        assert row.matching_run_id == run.matching_run_id
        assert row.comparison_unit_id == draft.comparison_unit_id
        assert row.boundary == "orders_to_payments"
        assert row.disposition == draft.disposition.value
        assert row.disposition_provenance == "caller_declared"
        assert row.reason_code == draft.reason_code
        assert row.unresolved_marker == draft.unresolved_marker
        assert row.recorded_at == NOW
    assert [group.boundary_outcome_id for group in groups] == [drafts[0].boundary_outcome_id]
    assert [candidate_set.boundary_outcome_id for candidate_set in candidate_sets] == [
        drafts[1].boundary_outcome_id
    ]
    assert {member.canonical_record_id for member in group_members} == confirmed.member_record_ids
    assert {member.canonical_record_id for member in candidate_members} == (
        ambiguous.member_record_ids
    )


def test_declared_and_evaluated_outcomes_coexist_in_one_run(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    declared_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    evaluated_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[1:2], payment_ids=parents.payment_ids[1:2]
    )
    repository.create_comparison_unit(declared_unit, recorded_at=NOW)
    repository.create_comparison_unit(evaluated_unit, recorded_at=NOW)

    repository.record_declared_boundary_outcomes(
        (
            _declared_draft(
                run.matching_run_id, declared_unit, BoundaryDisposition.UNMATCHED_EXCEPTION
            ),
        ),
        recorded_at=NOW,
    )
    repository.record_boundary_evaluation(
        _evaluation(evaluated_unit, BoundaryDisposition.UNMATCHED_EXCEPTION),
        recorded_at=NOW,
    )

    with session_factory() as session:
        outcomes = session.scalars(
            select(BoundaryOutcomeModel).where(
                BoundaryOutcomeModel.matching_run_id == run.matching_run_id
            )
        ).all()
    assert {
        (outcome.comparison_unit_id, outcome.disposition_provenance) for outcome in outcomes
    } == {
        (declared_unit.comparison_unit_id, "caller_declared"),
        (evaluated_unit.comparison_unit_id, "engine_evaluated"),
    }


def test_declared_path_rejects_non_caller_provenance_and_foreign_unit_members(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)

    with pytest.raises(MatchingIntegrityError, match="caller_declared"):
        repository.record_declared_boundary_outcomes(
            (
                _declared_draft(
                    run.matching_run_id,
                    unit,
                    BoundaryDisposition.UNMATCHED_EXCEPTION,
                    provenance=ProvenanceSource.ENGINE_EVALUATED,
                ),
            ),
            recorded_at=NOW,
        )

    with pytest.raises(MatchingIntegrityError, match="belong to the evaluated unit"):
        repository.record_declared_boundary_outcomes(
            (
                _declared_draft(
                    run.matching_run_id,
                    unit,
                    BoundaryDisposition.CONFIRMED_MATCH,
                    members=(parents.order_ids[1],),
                ),
            ),
            recorded_at=NOW,
        )

    with session_factory() as session:
        assert len(session.scalars(select(BoundaryOutcomeModel)).all()) == 0
        assert len(session.scalars(select(MatchGroupModel)).all()) == 0


def test_declared_outcome_rejects_duplicate_unit_and_other_run_membership(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    first_run = _new_run(parents)
    second_run = _new_run(parents)
    repository.register_run(first_run)
    repository.register_run(second_run)
    first_unit = _unit(
        first_run.matching_run_id,
        order_ids=parents.order_ids[:1],
        payment_ids=parents.payment_ids[:1],
    )
    second_unit = _unit(
        second_run.matching_run_id,
        order_ids=parents.order_ids[1:2],
        payment_ids=parents.payment_ids[1:2],
    )
    repository.create_comparison_unit(first_unit, recorded_at=NOW)
    repository.create_comparison_unit(second_unit, recorded_at=NOW)

    repository.record_declared_boundary_outcomes(
        (
            _declared_draft(
                first_run.matching_run_id, first_unit, BoundaryDisposition.UNMATCHED_EXCEPTION
            ),
        ),
        recorded_at=NOW,
    )

    with pytest.raises(MatchingIntegrityError, match="already holds a boundary outcome"):
        repository.record_declared_boundary_outcomes(
            (
                _declared_draft(
                    first_run.matching_run_id,
                    first_unit,
                    BoundaryDisposition.UNMATCHED_EXCEPTION,
                ),
            ),
            recorded_at=NOW,
        )
    with pytest.raises(MatchingIntegrityError, match="another matching run"):
        repository.record_declared_boundary_outcomes(
            (
                _declared_draft(
                    first_run.matching_run_id,
                    second_unit,
                    BoundaryDisposition.UNMATCHED_EXCEPTION,
                ),
            ),
            recorded_at=NOW,
        )

    with session_factory() as session:
        outcomes = session.scalars(select(BoundaryOutcomeModel)).all()
    assert len(outcomes) == 1
    assert outcomes[0].matching_run_id == first_run.matching_run_id
    assert outcomes[0].comparison_unit_id == first_unit.comparison_unit_id
    assert outcomes[0].disposition_provenance == "caller_declared"


def test_declared_outcome_batch_rolls_back_on_later_write_failure(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    import mizan.infrastructure.database.repositories.matching as matching_repository_module

    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    first_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    second_unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[1:2], payment_ids=parents.payment_ids[1:2]
    )
    repository.create_comparison_unit(first_unit, recorded_at=NOW)
    repository.create_comparison_unit(second_unit, recorded_at=NOW)
    original = matching_repository_module.MatchingRepository._insert_owner
    calls: list[int] = []

    def _fail_on_second(session: Session, **kwargs: object) -> None:
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("simulated failure while writing the second outcome")
        original(session, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(
        matching_repository_module.MatchingRepository,
        "_insert_owner",
        staticmethod(_fail_on_second),
    )

    with pytest.raises(RuntimeError, match="simulated failure"):
        repository.record_declared_boundary_outcomes(
            (
                _declared_draft(
                    run.matching_run_id, first_unit, BoundaryDisposition.CONFIRMED_MATCH
                ),
                _declared_draft(
                    run.matching_run_id, second_unit, BoundaryDisposition.AMBIGUOUS_CANDIDATE
                ),
            ),
            recorded_at=NOW,
        )

    assert len(calls) == 2
    with session_factory() as session:
        assert len(session.scalars(select(BoundaryOutcomeModel)).all()) == 0
        assert len(session.scalars(select(MatchGroupModel)).all()) == 0
        assert len(session.scalars(select(CandidateSetModel)).all()) == 0


def test_boundary_outcome_database_rejects_unknown_provenance(
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)

    _expect_integrity_error(
        session_factory,
        BoundaryOutcomeModel(
            boundary_outcome_id=uuid.uuid4(),
            matching_run_id=run.matching_run_id,
            comparison_unit_id=unit.comparison_unit_id,
            boundary="orders_to_payments",
            disposition="Unmatched / Exception",
            disposition_provenance="assumed",
            reason_code=None,
            unresolved_marker="invalid provenance",
            recorded_at=NOW,
        ),
    )


def test_provenance_migration_adds_not_null_defaultless_checked_column(
    migrated_engine,
) -> None:
    inspector = inspect(migrated_engine)
    columns = {column["name"]: column for column in inspector.get_columns("boundary_outcome")}
    column = columns["disposition_provenance"]
    assert column["nullable"] is False
    assert column["default"] is None

    checks = {check["name"]: check for check in inspector.get_check_constraints("boundary_outcome")}
    check_sql = checks["ck_boundary_outcome_disposition_provenance_allowed"]["sqltext"]
    assert "caller_declared" in check_sql
    assert "engine_evaluated" in check_sql


def test_provenance_migration_downgrade_removes_column_and_check(
    migrated_engine,
    prepared_database: DatabaseSettings,
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()

    try:
        command.downgrade(config, MATCHING_REVISION)
        with migrated_engine.connect() as connection:
            applied = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        inspector = inspect(migrated_engine)
        columns = {column["name"] for column in inspector.get_columns("boundary_outcome")}
        checks = {check["name"] for check in inspector.get_check_constraints("boundary_outcome")}
        assert applied == MATCHING_REVISION
        assert "disposition_provenance" not in columns
        assert "ck_boundary_outcome_disposition_provenance_allowed" not in checks
        assert "boundary_outcome" in set(inspector.get_table_names())
    finally:
        command.upgrade(config, "head")


def test_provenance_migration_stops_on_historical_outcome_rows(
    migrated_engine,
    prepared_database: DatabaseSettings,
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)
    unit = _unit(
        run.matching_run_id, order_ids=parents.order_ids[:1], payment_ids=parents.payment_ids[:1]
    )
    repository.create_comparison_unit(unit, recorded_at=NOW)
    legacy_outcome_id = uuid.uuid4()

    try:
        command.downgrade(config, MATCHING_REVISION)
        with migrated_engine.begin() as connection:
            connection.execute(
                text(
                    "INSERT INTO boundary_outcome ("
                    "boundary_outcome_id, matching_run_id, comparison_unit_id, boundary, "
                    "disposition, reason_code, unresolved_marker, recorded_at"
                    ") VALUES (:outcome_id, :run_id, :unit_id, 'orders_to_payments', "
                    "'Unmatched / Exception', 'historical outcome', NULL, :recorded_at)"
                ),
                {
                    "outcome_id": legacy_outcome_id,
                    "run_id": run.matching_run_id,
                    "unit_id": unit.comparison_unit_id,
                    "recorded_at": NOW,
                },
            )

        with pytest.raises(RuntimeError) as excinfo:
            command.upgrade(config, "head")

        message = str(excinfo.value)
        assert "found_set" in message
        assert "found_set_ids" in message
        assert str(legacy_outcome_id) in message
        with migrated_engine.connect() as connection:
            applied = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        columns = {
            column["name"] for column in inspect(migrated_engine).get_columns("boundary_outcome")
        }
        assert applied == MATCHING_REVISION
        assert "disposition_provenance" not in columns
    finally:
        with migrated_engine.begin() as connection:
            connection.execute(
                text("DELETE FROM boundary_outcome WHERE boundary_outcome_id = :outcome_id"),
                {"outcome_id": legacy_outcome_id},
            )
        command.upgrade(config, "head")

    with migrated_engine.connect() as connection:
        applied = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert applied == HEAD_REVISION


def test_matching_migration_downgrade_and_reupgrade_are_additive(
    migrated_engine,
    prepared_database: DatabaseSettings,
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()

    try:
        command.downgrade(config, CANONICAL_REVISION)
        tables_after_downgrade = set(inspect(migrated_engine).get_table_names()) - {
            "alembic_version"
        }
        assert tables_after_downgrade == EXISTING_TABLES
        with migrated_engine.connect() as connection:
            applied = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        assert applied == CANONICAL_REVISION
    finally:
        command.upgrade(config, "head")

    tables_after_upgrade = set(inspect(migrated_engine).get_table_names()) - {"alembic_version"}
    with migrated_engine.connect() as connection:
        applied = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()

    assert applied == HEAD_REVISION
    assert tables_after_upgrade == ALL_TABLES


def test_finalization_migration_adds_nullable_limitation_context(migrated_engine) -> None:
    inspector = inspect(migrated_engine)
    columns = {column["name"]: column for column in inspector.get_columns("matching_run")}

    column = columns["limitation_context"]
    assert column["nullable"] is True
    assert column["default"] is None
    assert "JSONB" in str(column["type"]).upper()
    assert "run_stage_outcome" in set(inspector.get_table_names())
    assert "technical_processing_condition" in set(inspector.get_table_names())


def test_finalization_migration_downgrade_removes_column_and_reupgrade_restores(
    migrated_engine,
    prepared_database: DatabaseSettings,
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()

    try:
        command.downgrade(config, PROVENANCE_REVISION)
        with migrated_engine.connect() as connection:
            applied = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        columns = {
            column["name"] for column in inspect(migrated_engine).get_columns("matching_run")
        }
        assert applied == PROVENANCE_REVISION
        assert "limitation_context" not in columns
    finally:
        command.upgrade(config, "head")

    with migrated_engine.connect() as connection:
        applied = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    columns = {column["name"] for column in inspect(migrated_engine).get_columns("matching_run")}
    assert applied == HEAD_REVISION
    assert "limitation_context" in columns


def test_finalization_migration_stops_on_historical_limited_run(
    migrated_engine,
    prepared_database: DatabaseSettings,
    session_factory: sessionmaker[Session],
    parents: Parents,
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    repository = MatchingRepository(session_factory)
    run = _new_run(parents)
    repository.register_run(run)

    try:
        command.downgrade(config, PROVENANCE_REVISION)
        with migrated_engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE matching_run SET run_status = 'PARTIALLY_COMPLETED', "
                    "finalized_at = :finalized_at WHERE matching_run_id = :run_id"
                ),
                {"finalized_at": NOW, "run_id": run.matching_run_id},
            )

        with pytest.raises(RuntimeError) as excinfo:
            command.upgrade(config, "head")

        message = str(excinfo.value)
        assert "found_set" in message
        assert "found_set_ids" in message
        assert str(run.matching_run_id) in message
        with migrated_engine.connect() as connection:
            applied = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        columns = {
            column["name"] for column in inspect(migrated_engine).get_columns("matching_run")
        }
        assert applied == PROVENANCE_REVISION
        assert "limitation_context" not in columns
    finally:
        with migrated_engine.begin() as connection:
            connection.execute(
                text(
                    "UPDATE matching_run SET run_status = 'RUNNING', finalized_at = NULL "
                    "WHERE matching_run_id = :run_id"
                ),
                {"run_id": run.matching_run_id},
            )
        command.upgrade(config, "head")

    with migrated_engine.connect() as connection:
        applied = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    assert applied == HEAD_REVISION
