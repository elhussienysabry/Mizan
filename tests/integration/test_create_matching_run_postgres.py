"""PostgreSQL integration tests for matching run creation and context resolution.

These tests cover the application use case end to end against the isolated test
database: context resolution, lineage enforcement, boundary validation, repeated
creation, retained history, and rollback of a failed creation. They never point
at the developer database.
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
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

import mizan.infrastructure.database.repositories.matching as matching_repository_module
from mizan.application.use_cases import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
    MatchingRunCreationError,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    MappingConfigurationVersion,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RuleConfigurationVersion,
)
from mizan.infrastructure.database.models.matching import MatchingRun
from mizan.infrastructure.database.repositories.matching import MatchingRepository
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"

NOW = datetime(2026, 4, 1, tzinfo=UTC)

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


@dataclass(frozen=True)
class Context:
    snapshot_id: uuid.UUID
    other_snapshot_id: uuid.UUID
    rule_version_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    other_ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    mapping_version_id: uuid.UUID


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine, truncate_test_tables) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        truncate_test_tables(connection, TRUNCATE_TABLES)
    return build_session_factory(migrated_engine)


@pytest.fixture
def context(session_factory: sessionmaker[Session]) -> Context:
    snapshot_id = uuid.uuid4()
    other_snapshot_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    other_ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()

    with session_factory() as session:
        session.add_all(
            [
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=NOW,
                    supplied_reference="matching-run-creation",
                    period_context=None,
                ),
                InputSnapshot(
                    snapshot_id=other_snapshot_id,
                    declared_at=NOW,
                    supplied_reference="matching-run-creation-other",
                    period_context=None,
                ),
                RuleConfigurationVersion(
                    rule_version_id=rule_version_id,
                    version_label="matching-rules-1",
                    configuration_format_version="1",
                    definition_payload={"scope": "matching"},
                    provisional_label="matching rules provisional under OQ-004",
                    declared_at=NOW,
                ),
                MappingConfigurationVersion(
                    mapping_version_id=mapping_version_id,
                    version_label="canonical-mapping-matching-run-1",
                    configuration_format_version="1",
                    definition_payload={
                        "scope": "canonicalization_mapping",
                        "canonical_contract_version": "1",
                        "source_schemas": [],
                    },
                    definition_sha256=hashlib.sha256(b"matching-run-creation").hexdigest(),
                    declared_at=NOW,
                ),
            ]
        )
        session.flush()
        session.add_all(
            [
                ProcessingRun(
                    run_id=ingestion_run_id,
                    snapshot_id=snapshot_id,
                    rule_version_id=rule_version_id,
                    started_at=NOW,
                    run_status="finalized",
                    finalized_at=NOW,
                ),
                ProcessingRun(
                    run_id=other_ingestion_run_id,
                    snapshot_id=other_snapshot_id,
                    rule_version_id=rule_version_id,
                    started_at=NOW,
                    run_status="finalized",
                    finalized_at=NOW,
                ),
            ]
        )
        session.flush()
        session.add(
            CanonicalizationRun(
                canonicalization_run_id=canonicalization_run_id,
                ingestion_run_id=ingestion_run_id,
                mapping_version_id=mapping_version_id,
                started_at=NOW,
                run_status="COMPLETED",
                finalized_at=NOW,
            )
        )
        session.commit()

    return Context(
        snapshot_id=snapshot_id,
        other_snapshot_id=other_snapshot_id,
        rule_version_id=rule_version_id,
        ingestion_run_id=ingestion_run_id,
        other_ingestion_run_id=other_ingestion_run_id,
        canonicalization_run_id=canonicalization_run_id,
        mapping_version_id=mapping_version_id,
    )


def _request(context: Context, **overrides: object) -> CreateMatchingRunRequest:
    values: dict[str, object] = {
        "snapshot_id": context.snapshot_id,
        "ingestion_run_id": context.ingestion_run_id,
        "canonicalization_run_id": context.canonicalization_run_id,
        "rule_version_id": context.rule_version_id,
        "boundaries": (ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    }
    values.update(overrides)
    return CreateMatchingRunRequest(**values)  # type: ignore[arg-type]


def _execute(
    session_factory: sessionmaker[Session],
    request: CreateMatchingRunRequest,
):
    return CreateMatchingRunUseCase(session_factory=session_factory, clock=lambda: NOW).execute(
        request
    )


def _run_rows(session_factory: sessionmaker[Session]) -> tuple[MatchingRun, ...]:
    with session_factory() as session:
        return tuple(session.scalars(select(MatchingRun).order_by(MatchingRun.started_at)).all())


def _count_runs(session_factory: sessionmaker[Session]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(MatchingRun)) or 0


def _add_canonicalization_run(
    session_factory: sessionmaker[Session],
    *,
    context: Context,
    run_status: str,
) -> uuid.UUID:
    canonicalization_run_id = uuid.uuid4()
    with session_factory() as session:
        session.add(
            CanonicalizationRun(
                canonicalization_run_id=canonicalization_run_id,
                ingestion_run_id=context.ingestion_run_id,
                mapping_version_id=context.mapping_version_id,
                started_at=NOW,
                run_status=run_status,
                finalized_at=None if run_status == "RUNNING" else NOW,
            )
        )
        session.commit()
    return canonicalization_run_id


def test_valid_request_creates_one_running_run_with_its_declared_context(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    request = _request(
        context,
        boundaries=(
            ReconciliationBoundary.ORDERS_TO_PAYMENTS,
            ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS,
        ),
    )

    result = _execute(session_factory, request)

    assert result.snapshot_id == context.snapshot_id
    assert result.ingestion_run_id == context.ingestion_run_id
    assert result.canonicalization_run_id == context.canonicalization_run_id
    assert result.rule_version_id == context.rule_version_id
    assert result.rule_version_label == "matching-rules-1"
    assert result.boundaries == request.boundaries
    assert result.run_status == "RUNNING"
    assert result.started_at == NOW
    assert result.finalized_at is None
    assert result.context.rule_version_label == "matching-rules-1"

    rows = _run_rows(session_factory)
    assert len(rows) == 1
    row = rows[0]
    assert row.matching_run_id == result.matching_run_id
    assert row.snapshot_id == context.snapshot_id
    assert row.ingestion_run_id == context.ingestion_run_id
    assert row.canonicalization_run_id == context.canonicalization_run_id
    assert row.rule_version_id == context.rule_version_id
    assert tuple(row.declared_boundaries) == (
        "orders_to_payments",
        "gateway_settlements_to_bank_transactions",
    )
    assert row.run_status == "RUNNING"
    assert row.finalized_at is None


def test_canonicalization_run_from_another_ingestion_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    with session_factory() as session:
        session.add(
            CanonicalizationRun(
                canonicalization_run_id=uuid.uuid4(),
                ingestion_run_id=context.other_ingestion_run_id,
                mapping_version_id=context.mapping_version_id,
                started_at=NOW,
                run_status="COMPLETED",
                finalized_at=NOW,
            )
        )
        session.commit()
        foreign_canonicalization_run_id = session.scalar(
            select(CanonicalizationRun.canonicalization_run_id).where(
                CanonicalizationRun.ingestion_run_id == context.other_ingestion_run_id
            )
        )

    with pytest.raises(MatchingRunCreationError) as excinfo:
        _execute(
            session_factory,
            _request(context, canonicalization_run_id=foreign_canonicalization_run_id),
        )

    assert excinfo.value.stage == "context_resolution"
    assert "does not belong to the declared ingestion run" in str(excinfo.value)
    assert _count_runs(session_factory) == 0


def test_snapshot_that_does_not_hold_the_ingestion_run_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    with pytest.raises(MatchingRunCreationError) as excinfo:
        _execute(session_factory, _request(context, snapshot_id=context.other_snapshot_id))

    assert excinfo.value.stage == "context_resolution"
    assert "does not belong to the declared snapshot" in str(excinfo.value)
    assert _count_runs(session_factory) == 0


@pytest.mark.parametrize(
    "field",
    ["snapshot_id", "ingestion_run_id", "canonicalization_run_id", "rule_version_id"],
)
def test_unknown_identities_are_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
    field: str,
) -> None:
    with pytest.raises(MatchingRunCreationError) as excinfo:
        _execute(session_factory, _request(context, **{field: uuid.uuid4()}))

    assert excinfo.value.stage == "context_resolution"
    assert _count_runs(session_factory) == 0


def test_running_canonicalization_context_is_rejected(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    running_run_id = _add_canonicalization_run(
        session_factory, context=context, run_status="RUNNING"
    )

    with pytest.raises(MatchingRunCreationError) as excinfo:
        _execute(session_factory, _request(context, canonicalization_run_id=running_run_id))

    assert excinfo.value.stage == "context_resolution"
    assert "RUNNING" in str(excinfo.value)
    assert _count_runs(session_factory) == 0


@pytest.mark.parametrize("run_status", ["COMPLETED", "PARTIALLY_COMPLETED", "FAILED"])
def test_settled_canonicalization_contexts_are_accepted(
    session_factory: sessionmaker[Session],
    context: Context,
    run_status: str,
) -> None:
    settled_run_id = _add_canonicalization_run(
        session_factory, context=context, run_status=run_status
    )

    result = _execute(session_factory, _request(context, canonicalization_run_id=settled_run_id))

    assert result.canonicalization_run_id == settled_run_id
    assert _count_runs(session_factory) == 1


@pytest.mark.parametrize(
    "boundaries",
    [
        (),
        (ReconciliationBoundary.ORDERS_TO_PAYMENTS, ReconciliationBoundary.ORDERS_TO_PAYMENTS),
        ("orders_to_invoices",),
    ],
)
def test_invalid_boundary_declarations_write_nothing(
    session_factory: sessionmaker[Session],
    context: Context,
    boundaries: tuple[object, ...],
) -> None:
    with pytest.raises(MatchingRunCreationError) as excinfo:
        _execute(session_factory, _request(context, boundaries=boundaries))

    assert excinfo.value.stage == "boundary_validation"
    assert _count_runs(session_factory) == 0


def test_repeated_invocation_creates_separate_runs_and_keeps_history(
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    first = _execute(session_factory, _request(context))
    second = _execute(
        session_factory,
        _request(
            context,
            boundaries=(
                ReconciliationBoundary.ORDERS_TO_PAYMENTS,
                ReconciliationBoundary.PAYMENTS_TO_GATEWAY_SETTLEMENTS,
            ),
        ),
    )

    assert first.matching_run_id != second.matching_run_id
    rows = {row.matching_run_id: row for row in _run_rows(session_factory)}
    assert set(rows) == {first.matching_run_id, second.matching_run_id}

    retained = rows[first.matching_run_id]
    assert tuple(retained.declared_boundaries) == ("orders_to_payments",)
    assert retained.canonicalization_run_id == first.canonicalization_run_id
    assert retained.run_status == "RUNNING"
    assert retained.finalized_at is None


def test_repository_exposes_no_way_to_change_a_stored_run() -> None:
    public_names = {name for name in dir(MatchingRepository) if not name.startswith("_")}

    assert "update" not in public_names
    assert "delete" not in public_names
    assert public_names == {
        "create_run",
        "create_comparison_unit",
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


def test_failed_creation_rolls_back_the_inserted_run(
    monkeypatch: pytest.MonkeyPatch,
    session_factory: sessionmaker[Session],
    context: Context,
) -> None:
    def _insert_then_fail(session: Session, **kwargs: object) -> MatchingRun:
        session.add(
            MatchingRun(
                matching_run_id=uuid.uuid4(),
                snapshot_id=context.snapshot_id,
                ingestion_run_id=context.ingestion_run_id,
                canonicalization_run_id=context.canonicalization_run_id,
                rule_version_id=context.rule_version_id,
                declared_boundaries=["orders_to_payments"],
                run_status="RUNNING",
                started_at=NOW,
                finalized_at=None,
            )
        )
        session.flush()
        raise RuntimeError("simulated failure after the row was written")

    monkeypatch.setattr(matching_repository_module, "_insert_run", _insert_then_fail)

    with pytest.raises(MatchingRunCreationError) as excinfo:
        _execute(session_factory, _request(context))

    assert excinfo.value.stage == "run_creation"
    assert _count_runs(session_factory) == 0
