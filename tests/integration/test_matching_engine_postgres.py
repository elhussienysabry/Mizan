"""PostgreSQL integration tests for Phase 8.8 matching evaluation and persistence."""

from __future__ import annotations

import json
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.create_matching_run import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    MatchingRunExecutionError,
    execute_matching_run,
)
from mizan.application.use_cases.finalize_matching_run import (
    FinalizeMatchingRunRequest,
    FinalizeMatchingRunUseCase,
    MatchingRunFinalizationError,
)
from mizan.application.use_cases.start_matching_run import (
    MatchingRunStartError,
    StartMatchingRunRequest,
    start_matching_run,
)
from mizan.domain.matching.contracts import (
    BoundaryDisposition,
    BoundaryEvaluation,
    BoundaryOutcomeDraft,
    ComparisonUnit,
    ComparisonUnitMember,
    EvidenceTargetKind,
    MemberSide,
    ProvenanceSource,
    ReconciliationBoundary,
    RelationshipComposition,
    UnitEligibility,
)
from mizan.domain.matching.contracts import (
    BoundaryOutcome as DomainBoundaryOutcome,
)
from mizan.domain.matching.contracts import (
    EvidencePacket as DomainEvidencePacket,
)
from mizan.domain.matching.engine import evaluate_matching_run
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.matching import (
    BoundaryOutcome,
    EvidenceMarker,
    EvidencePacket,
    EvidenceReference,
    ReferenceTarget,
)
from mizan.infrastructure.database.models.matching import (
    ComparisonUnit as ComparisonUnitModel,
)
from mizan.infrastructure.database.repositories.canonical_read import (
    CanonicalRecordReadRepository,
)
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRepository,
)
from mizan.infrastructure.database.repositories.matching_engine import MatchingEngineRepository
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.processing.matching_rules import (
    build_matching_rule_payload,
    resolve_matching_scopes,
    validate_matching_rule_payload,
)
from mizan.infrastructure.verification.matching_local_route import (
    BOUNDARIES,
    build_local_scopes,
    run_local_matching_verification,
    seed_local_verification_context,
)

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
NOW = datetime(2026, 12, 30, 12, 0, tzinfo=UTC)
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


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture(scope="module")
def session_factory(migrated_engine) -> sessionmaker[Session]:
    return build_session_factory(migrated_engine)


@pytest.fixture(scope="module")
def seeded_context(session_factory):
    return seed_local_verification_context(session_factory)


def test_local_verification_route_passes_and_records_result(
    session_factory, tmp_path: Path
) -> None:
    result_path = tmp_path / "phase-8.8-matching-verification.json"
    result = run_local_matching_verification(session_factory, result_path=result_path)
    assert result["status"] == "passed"
    assert result["deterministic"] is True
    assert result["summary"]["units_total"] == 20
    assert result["summary"]["outcomes_total"] == 18
    assert result["summary"]["excluded_total"] == 5
    assert result_path.exists()
    assert json.loads(result_path.read_text())["status"] == "passed"


def test_generic_rule_and_invalid_scope_are_rejected_at_start(
    session_factory, seeded_context
) -> None:
    ingestion = IngestionRepository(session_factory)
    generic_id = ingestion.insert_rule_configuration_version(
        version_label=f"generic-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload={"scope": "matching", "provisional": True},
        provisional_label=None,
        declared_at=NOW,
    )
    with pytest.raises(MatchingRunStartError) as generic_error:
        start_matching_run(
            StartMatchingRunRequest(
                snapshot_id=seeded_context.snapshot_id,
                ingestion_run_id=seeded_context.ingestion_run_id,
                canonicalization_run_id=seeded_context.canonicalization_run_id,
                rule_version_id=generic_id,
                boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
            ),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert generic_error.value.stage == "rule_validation"

    payload = build_matching_rule_payload(scopes=build_local_scopes())
    payload["scopes"][0]["source_files"][0]["supplied_file_name"] = "missing-orders.csv"
    invalid_scope_id = ingestion.insert_rule_configuration_version(
        version_label=f"bad-scope-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=payload,
        provisional_label=None,
        declared_at=NOW,
    )
    with pytest.raises(MatchingRunStartError) as scope_error:
        start_matching_run(
            StartMatchingRunRequest(
                snapshot_id=seeded_context.snapshot_id,
                ingestion_run_id=seeded_context.ingestion_run_id,
                canonicalization_run_id=seeded_context.canonicalization_run_id,
                rule_version_id=invalid_scope_id,
                boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
            ),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert scope_error.value.stage == "scope_validation"


def test_deferred_boundary_and_generic_run_execution_are_rejected(
    session_factory, seeded_context
) -> None:
    with pytest.raises(MatchingRunStartError) as deferred_start:
        start_matching_run(
            StartMatchingRunRequest(
                snapshot_id=seeded_context.snapshot_id,
                ingestion_run_id=seeded_context.ingestion_run_id,
                canonicalization_run_id=seeded_context.canonicalization_run_id,
                rule_version_id=seeded_context.rule_version_id,
                boundaries=(ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,),
            ),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert deferred_start.value.stage == "boundary_validation"

    ingestion = IngestionRepository(session_factory)
    generic_id = ingestion.insert_rule_configuration_version(
        version_label=f"generic-run-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload={"scope": "matching"},
        provisional_label=None,
        declared_at=NOW,
    )
    generic_run = CreateMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        CreateMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=generic_id,
            boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
        )
    )
    with pytest.raises(MatchingRunExecutionError) as generic_execute:
        execute_matching_run(
            ExecuteMatchingRunRequest(matching_run_id=generic_run.matching_run_id),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert generic_execute.value.stage == "rule_validation"

    deferred_run = CreateMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        CreateMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=(ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,),
        )
    )
    with pytest.raises(MatchingRunExecutionError) as deferred_execute:
        execute_matching_run(
            ExecuteMatchingRunRequest(matching_run_id=deferred_run.matching_run_id),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert deferred_execute.value.stage == "boundary_validation"


def test_persistence_failure_rolls_back_all_units_outcomes_and_evidence(
    session_factory, seeded_context
) -> None:
    started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    run_id = started.matching_run_id
    ingestion = IngestionRepository(session_factory)
    rule_record = ingestion.get_rule_configuration_version(seeded_context.rule_version_id)
    assert rule_record is not None
    rule_set = validate_matching_rule_payload(
        rule_record.definition_payload,
        configuration_format_version=rule_record.configuration_format_version,
    )
    snapshot = ingestion.get_snapshot(seeded_context.snapshot_id)
    assert snapshot is not None
    resolved = resolve_matching_scopes(
        rule_set=rule_set,
        snapshot_files=snapshot.files,
        declared_boundaries=BOUNDARIES,
    )
    facts = CanonicalRecordReadRepository(session_factory).list_facts_for_canonicalization_run(
        seeded_context.canonicalization_run_id
    )
    evaluation = evaluate_matching_run(
        run_id=run_id,
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id=resolved.scope_by_file_id,
        declared_boundaries=BOUNDARIES,
    )
    outcome_indexes = [
        index for index, item in enumerate(evaluation.unit_results) if item.outcome is not None
    ]
    assert len(outcome_indexes) >= 2
    target_index = outcome_indexes[1]
    target_result = evaluation.unit_results[target_index]
    assert target_result.outcome is not None
    broken_references = (
        replace(
            target_result.outcome.evidence_references[0],
            target_kind=EvidenceTargetKind.CANONICAL_RECORD,
            target_id=uuid.uuid4(),
        ),
        *target_result.outcome.evidence_references[1:],
    )
    broken_outcome = replace(target_result.outcome, evidence_references=broken_references)
    broken_results = list(evaluation.unit_results)
    broken_results[target_index] = replace(target_result, outcome=broken_outcome)
    broken_evaluation = replace(evaluation, unit_results=tuple(broken_results))

    with pytest.raises(MatchingIntegrityError):
        MatchingEngineRepository(session_factory).persist_evaluation_result(
            matching_run_id=run_id,
            result=broken_evaluation,
            recorded_at=NOW,
        )

    with session_factory() as session:
        assert (
            session.scalars(
                select(ComparisonUnitModel).where(ComparisonUnitModel.matching_run_id == run_id)
            ).all()
            == []
        )
        assert (
            session.scalars(
                select(BoundaryOutcome).where(BoundaryOutcome.matching_run_id == run_id)
            ).all()
            == []
        )
        assert (
            session.scalars(
                select(EvidencePacket).where(EvidencePacket.matching_run_id == run_id)
            ).all()
            == []
        )
        assert (
            session.scalars(
                select(EvidenceReference).where(EvidenceReference.matching_run_id == run_id)
            ).all()
            == []
        )
        assert (
            session.scalars(
                select(EvidenceMarker).where(EvidenceMarker.matching_run_id == run_id)
            ).all()
            == []
        )
        assert (
            session.scalars(
                select(ReferenceTarget).where(ReferenceTarget.matching_run_id == run_id)
            ).all()
            == []
        )


def _run_counts(session_factory, run_id: uuid.UUID) -> tuple[int, int, int]:
    with session_factory() as session:
        units = len(
            session.scalars(
                select(ComparisonUnitModel).where(ComparisonUnitModel.matching_run_id == run_id)
            ).all()
        )
        outcomes = len(
            session.scalars(
                select(BoundaryOutcome).where(BoundaryOutcome.matching_run_id == run_id)
            ).all()
        )
        packets = len(
            session.scalars(
                select(EvidencePacket).where(EvidencePacket.matching_run_id == run_id)
            ).all()
        )
    return units, outcomes, packets


def _evaluation_for_run(session_factory, seeded_context, run_id: uuid.UUID):
    ingestion = IngestionRepository(session_factory)
    rule_record = ingestion.get_rule_configuration_version(seeded_context.rule_version_id)
    assert rule_record is not None
    rule_set = validate_matching_rule_payload(
        rule_record.definition_payload,
        configuration_format_version=rule_record.configuration_format_version,
    )
    snapshot = ingestion.get_snapshot(seeded_context.snapshot_id)
    assert snapshot is not None
    resolved = resolve_matching_scopes(
        rule_set=rule_set,
        snapshot_files=snapshot.files,
        declared_boundaries=BOUNDARIES,
    )
    facts = CanonicalRecordReadRepository(session_factory).list_facts_for_canonicalization_run(
        seeded_context.canonicalization_run_id
    )
    return evaluate_matching_run(
        run_id=run_id,
        rule_set=rule_set,
        facts=facts,
        scope_by_file_id=resolved.scope_by_file_id,
        declared_boundaries=BOUNDARIES,
    )


def _retarget_evaluation(evaluation, run_id: uuid.UUID):
    unit_results = []
    for item in evaluation.unit_results:
        new_unit = replace(item.unit, run_id=run_id)
        new_outcome = None if item.outcome is None else replace(item.outcome, unit=new_unit)
        unit_results.append(replace(item, unit=new_unit, outcome=new_outcome))
    return replace(evaluation, run_id=run_id, unit_results=tuple(unit_results))


def test_legacy_recording_paths_reject_validated_matching_rule_runs(
    session_factory, seeded_context
) -> None:
    started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    run_id = started.matching_run_id
    repository = MatchingRepository(session_factory)
    order_id = seeded_context.record_ids_by_label["O-A1"]
    payment_id = seeded_context.record_ids_by_label["P-A1"]
    unit = ComparisonUnit(
        comparison_unit_id=uuid.uuid4(),
        run_id=run_id,
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        composition=RelationshipComposition.ONE_TO_ONE,
        eligibility=UnitEligibility.ELIGIBLE,
        eligibility_basis="declared",
        members=(
            ComparisonUnitMember(order_id, "CanonicalOrder", MemberSide.FIRST_STAGE),
            ComparisonUnitMember(payment_id, "CanonicalPaymentEvent", MemberSide.SECOND_STAGE),
        ),
    )
    with pytest.raises(MatchingIntegrityError, match="validated Phase 8.8"):
        repository.create_comparison_unit(unit, recorded_at=NOW)

    outcome_id = uuid.uuid4()
    draft = BoundaryOutcomeDraft(
        boundary_outcome_id=outcome_id,
        run_id=run_id,
        comparison_unit_id=unit.comparison_unit_id,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        disposition_provenance=ProvenanceSource.CALLER_DECLARED,
        reason_code="declared",
    )
    with pytest.raises(MatchingIntegrityError, match="validated Phase 8.8"):
        repository.record_declared_boundary_outcomes((draft,), recorded_at=NOW)

    outcome = DomainBoundaryOutcome(
        boundary_outcome_id=outcome_id,
        run_id=run_id,
        boundary=ReconciliationBoundary.ORDERS_TO_PAYMENTS,
        disposition=BoundaryDisposition.UNMATCHED_EXCEPTION,
        disposition_provenance=ProvenanceSource.ENGINE_EVALUATED,
        reason_code="declared",
    )
    evaluation = BoundaryEvaluation(unit=unit, outcome=outcome)
    with pytest.raises(MatchingIntegrityError, match="validated Phase 8.8"):
        repository.record_boundary_evaluation(evaluation, recorded_at=NOW)

    packet = DomainEvidencePacket(
        evidence_packet_id=uuid.uuid4(),
        run_id=run_id,
        boundary_outcome_id=outcome_id,
        assembled_at=NOW,
    )
    with pytest.raises(MatchingIntegrityError, match="validated Phase 8.8"):
        repository.record_evidence_packet(packet)

    assert _run_counts(session_factory, run_id) == (0, 0, 0)


def test_engine_persistence_rejects_scope_mismatch_and_one_sided_confirmation(
    session_factory, seeded_context
) -> None:
    started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    run_id = started.matching_run_id
    evaluation = _evaluation_for_run(session_factory, seeded_context, run_id)
    target_index = next(
        index
        for index, item in enumerate(evaluation.unit_results)
        if any(
            seeded_context.label_by_record_id[member.canonical_record_id].startswith(("O-A", "P-A"))
            for member in item.unit.members
        )
    )
    target = evaluation.unit_results[target_index]
    wrong_scope_unit = replace(target.unit, scope_id="scope-b")
    tampered_results = list(evaluation.unit_results)
    tampered_results[target_index] = replace(target, unit=wrong_scope_unit)
    with pytest.raises(MatchingIntegrityError, match="validated scope"):
        MatchingEngineRepository(session_factory).persist_evaluation_result(
            matching_run_id=run_id,
            result=replace(evaluation, unit_results=tuple(tampered_results)),
            recorded_at=NOW,
        )
    assert _run_counts(session_factory, run_id) == (0, 0, 0)

    started_two = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    run_two = started_two.matching_run_id
    evaluation_two = _evaluation_for_run(session_factory, seeded_context, run_two)
    one_sided_index = next(
        index
        for index, item in enumerate(evaluation_two.unit_results)
        if len(item.unit.members) == 1
        and item.outcome is not None
        and item.outcome.disposition is BoundaryDisposition.UNMATCHED_EXCEPTION
    )
    one_sided = evaluation_two.unit_results[one_sided_index]
    assert one_sided.outcome is not None
    bad_outcome = replace(
        one_sided.outcome,
        disposition=BoundaryDisposition.CONFIRMED_MATCH,
        reason_code="exact_key_and_amount_confirmed",
        match_group_id=uuid.uuid4(),
        candidate_set_id=None,
        composition_member_ids=(one_sided.unit.members[0].canonical_record_id,),
    )
    tampered_two = list(evaluation_two.unit_results)
    tampered_two[one_sided_index] = replace(one_sided, outcome=bad_outcome)
    with pytest.raises(MatchingIntegrityError, match="one-sided"):
        MatchingEngineRepository(session_factory).persist_evaluation_result(
            matching_run_id=run_two,
            result=replace(evaluation_two, unit_results=tuple(tampered_two)),
            recorded_at=NOW,
        )
    assert _run_counts(session_factory, run_two) == (0, 0, 0)


def test_engine_persistence_rejects_generic_rule_context_directly(
    session_factory, seeded_context
) -> None:
    ingestion = IngestionRepository(session_factory)
    generic_id = ingestion.insert_rule_configuration_version(
        version_label=f"engine-direct-generic-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload={"scope": "matching"},
        provisional_label=None,
        declared_at=NOW,
    )
    generic_run = CreateMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(
        CreateMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=generic_id,
            boundaries=BOUNDARIES,
        )
    )
    run_id = generic_run.matching_run_id
    valid_started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    evaluation = _evaluation_for_run(session_factory, seeded_context, valid_started.matching_run_id)
    retargeted = _retarget_evaluation(evaluation, run_id)
    with pytest.raises(MatchingIntegrityError, match="valid Phase 8.8"):
        MatchingEngineRepository(session_factory).persist_evaluation_result(
            matching_run_id=run_id,
            result=retargeted,
            recorded_at=NOW,
        )
    assert _run_counts(session_factory, run_id) == (0, 0, 0)


def test_finalization_failure_leaves_complete_results_and_retry_cannot_duplicate(
    session_factory, seeded_context, monkeypatch: pytest.MonkeyPatch
) -> None:
    started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    run_id = started.matching_run_id
    original_execute = FinalizeMatchingRunUseCase.execute

    def fail_finalize(self, request):
        raise MatchingRunFinalizationError(
            "simulated finalization failure",
            stage="finalization",
            matching_run_id=request.matching_run_id,
        )

    monkeypatch.setattr(FinalizeMatchingRunUseCase, "execute", fail_finalize)
    with pytest.raises(MatchingRunExecutionError) as failed:
        execute_matching_run(
            ExecuteMatchingRunRequest(matching_run_id=run_id),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert failed.value.stage == "finalization"
    counts = _run_counts(session_factory, run_id)
    assert counts == (20, 18, 18)
    assert MatchingRepository(session_factory).get_run(run_id).run_status == "RUNNING"

    with pytest.raises(MatchingRunExecutionError) as retry:
        execute_matching_run(
            ExecuteMatchingRunRequest(matching_run_id=run_id),
            session_factory=session_factory,
            clock=lambda: NOW,
        )
    assert retry.value.stage == "persistence"
    assert _run_counts(session_factory, run_id) == counts

    monkeypatch.setattr(FinalizeMatchingRunUseCase, "execute", original_execute)
    finalized = FinalizeMatchingRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(FinalizeMatchingRunRequest(matching_run_id=run_id))
    assert finalized.run_status == "PARTIALLY_COMPLETED"
    assert _run_counts(session_factory, run_id) == counts


def test_concurrent_execution_persists_only_one_result_set(session_factory, seeded_context) -> None:
    started = start_matching_run(
        StartMatchingRunRequest(
            snapshot_id=seeded_context.snapshot_id,
            ingestion_run_id=seeded_context.ingestion_run_id,
            canonicalization_run_id=seeded_context.canonicalization_run_id,
            rule_version_id=seeded_context.rule_version_id,
            boundaries=BOUNDARIES,
        ),
        session_factory=session_factory,
        clock=lambda: NOW,
    )
    run_id = started.matching_run_id

    def worker():
        try:
            return execute_matching_run(
                ExecuteMatchingRunRequest(matching_run_id=run_id),
                session_factory=session_factory,
                clock=lambda: NOW,
            )
        except MatchingRunExecutionError as exc:
            return exc

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: worker(), range(2)))
    successes = [item for item in results if not isinstance(item, MatchingRunExecutionError)]
    errors = [item for item in results if isinstance(item, MatchingRunExecutionError)]
    assert len(successes) == 1
    assert len(errors) == 1
    assert errors[0].stage in {"run_state", "persistence"}
    assert _run_counts(session_factory, run_id) == (20, 18, 18)
    assert MatchingRepository(session_factory).get_run(run_id).run_status == "PARTIALLY_COMPLETED"
