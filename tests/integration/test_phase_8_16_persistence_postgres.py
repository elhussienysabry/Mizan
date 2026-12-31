"""Isolated PostgreSQL checks for remaining Phase 8.16 persistence cases."""

from __future__ import annotations

import csv
import hashlib
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select
from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases import (
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    MatchingRunCreationError,
)
from mizan.application.use_cases.execute_matching_run import (
    ExecuteMatchingRunRequest,
    MatchingRunExecutionError,
    execute_matching_run,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalizationRun,
    CanonicalOrder,
    MappingConfigurationVersion,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RuleConfigurationVersion,
)
from mizan.infrastructure.database.models.matching import MatchingRun
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.schemas import SOURCE_SCHEMAS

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
_P02_AMOUNTS = (
    "0",
    "0.00",
    "-1.50",
    "1.10",
    "0.1",
    "0.2",
    "999999999999.12345678",
)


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


def _seed_matching_context(session_factory: sessionmaker[Session]) -> dict[str, uuid.UUID]:
    snapshot_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()
    with session_factory() as session:
        session.add_all(
            [
                InputSnapshot(
                    snapshot_id=snapshot_id,
                    declared_at=NOW,
                    supplied_reference="phase-8-16",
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
                    version_label="canonical-mapping-phase-8-16",
                    configuration_format_version="1",
                    definition_payload={
                        "scope": "canonicalization_mapping",
                        "canonical_contract_version": "1",
                        "source_schemas": [],
                    },
                    definition_sha256=hashlib.sha256(b"phase-8-16").hexdigest(),
                    declared_at=NOW,
                ),
            ]
        )
        session.flush()
        session.add(
            ProcessingRun(
                run_id=ingestion_run_id,
                snapshot_id=snapshot_id,
                rule_version_id=rule_version_id,
                started_at=NOW,
                run_status="finalized",
                finalized_at=NOW,
            )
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
    return {
        "snapshot_id": snapshot_id,
        "rule_version_id": rule_version_id,
        "ingestion_run_id": ingestion_run_id,
        "canonicalization_run_id": canonicalization_run_id,
    }


def _count_matching_runs(session_factory: sessionmaker[Session]) -> int:
    with session_factory() as session:
        return session.scalar(select(func.count()).select_from(MatchingRun)) or 0


def _write_source_directory(root: Path, order_amount: str) -> None:
    rows = {
        "orders.csv": {
            "order_id": "ORD-1",
            "order_reference": "NS-REF-1",
            "order_created_at": "2026-01-05T10:00:00Z",
            "order_status": "confirmed",
            "order_amount": order_amount,
            "currency": "EGP",
        },
        "payments.csv": {
            "payment_id": "PAY-1",
            "event_type": "capture",
            "event_status": "captured",
            "event_amount": order_amount,
            "currency": "EGP",
            "gateway_reference": "GW-1",
            "event_timestamp": "2026-01-05T10:05:00Z",
            "merchant_order_reference": "NS-REF-1",
        },
        "gateway_settlements.csv": {
            "settlement_batch_id": "SET-1",
            "settlement_date": "2026-01-06",
            "gross_amount": "100.00",
            "documented_fee_amount": "1.50",
            "documented_adjustment_amount": "0.00",
            "unexplained_residual_amount": "0.00",
            "net_payout": "98.50",
            "currency": "EGP",
            "line_detail_available": "true",
        },
        "gateway_settlement_lines.csv": {
            "settlement_line_id": "LINE-1",
            "settlement_batch_id": "SET-1",
            "gateway_reference": "GW-1",
            "line_type": "capture",
            "line_amount": "100.00",
            "currency": "EGP",
        },
        "bank_transactions.csv": {
            "bank_transaction_id": "BNK-1",
            "account_reference": "ACC-1",
            "posted_amount": "98.50",
            "currency": "EGP",
            "direction": "credit",
            "posting_date": "2026-01-07",
            "value_date": "2026-01-07",
            "bank_reference": "BNK-REF-1",
            "narrative": "SETTLEMENT SET-1",
        },
    }
    for schema in SOURCE_SCHEMAS:
        with (root / schema.file_name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(schema.column_names)
            values = rows[schema.file_name]
            writer.writerow([values[field.name] for field in schema.fields])


def test_missing_rule_version_writes_no_matching_run(
    session_factory: sessionmaker[Session],
) -> None:
    context = _seed_matching_context(session_factory)
    request = CreateMatchingRunRequest(
        snapshot_id=context["snapshot_id"],
        ingestion_run_id=context["ingestion_run_id"],
        canonicalization_run_id=context["canonicalization_run_id"],
        rule_version_id=None,  # type: ignore[arg-type]
        boundaries=(ReconciliationBoundary.ORDERS_TO_PAYMENTS,),
    )

    with pytest.raises(MatchingRunCreationError) as excinfo:
        CreateMatchingRunUseCase(session_factory=session_factory, clock=lambda: NOW).execute(
            request
        )

    assert "rule" in str(excinfo.value).lower()
    assert _count_matching_runs(session_factory) == 0


def test_execution_without_a_declared_run_creates_no_matching_state(
    session_factory: sessionmaker[Session],
) -> None:
    missing_run_id = uuid.uuid4()

    with pytest.raises(MatchingRunExecutionError) as excinfo:
        execute_matching_run(
            ExecuteMatchingRunRequest(matching_run_id=missing_run_id),
            session_factory=session_factory,
            clock=lambda: NOW,
        )

    assert excinfo.value.stage == "context_resolution"
    assert "not found" in str(excinfo.value)
    assert _count_matching_runs(session_factory) == 0


@pytest.mark.parametrize("amount", _P02_AMOUNTS)
def test_canonical_order_amount_survives_postgresql_round_trip(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    amount: str,
) -> None:
    _write_source_directory(tmp_path, amount)
    ingestion = IngestDirectoryUseCase(session_factory=session_factory, clock=lambda: NOW).execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_reference=f"p-02-{amount}",
        )
    )
    canonicalization = CanonicalizeIngestionRunUseCase(
        session_factory=session_factory,
        clock=lambda: NOW,
    ).execute(CanonicalizeIngestionRunRequest(ingestion_run_id=ingestion.run_id))

    assert canonicalization.run_status == "COMPLETED"
    with session_factory() as session:
        stored = session.scalars(select(CanonicalOrder)).one()
        expected = Decimal(amount)
        assert isinstance(stored.order_amount, Decimal)
        assert stored.order_amount == expected
