"""Focused PostgreSQL reliability tests for Phase 8.20.

These tests use the isolated integration database. They never point at the
configured development database.
"""

from __future__ import annotations

import csv
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import build_session_factory, session_scope
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    SOURCE_SCHEMAS,
)
from mizan.interfaces.api.app import create_app
from mizan.interfaces.api.settings import ApiSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"

TRUNCATE_TABLES = (
    "run_stage_outcome",
    "technical_processing_condition",
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
    "run_comparison",
    "matching_run_identity_boundary_declaration",
    "matching_run_identity_definition",
    "matching_run_boundary_evaluation",
    "financial_condition_amount",
    "financial_discrepancy_condition",
    "financial_exception_history_event",
    "financial_exception",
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


def _write_valid_directory(root: Path) -> None:
    values = {
        ORDERS.file_name: [
            {
                "order_id": "ORD-1",
                "order_reference": "NS-REF-1",
                "order_created_at": "2026-01-05T10:00:00Z",
                "order_status": "confirmed",
                "order_amount": "100.00",
                "currency": "EGP",
            }
        ],
        PAYMENTS.file_name: [
            {
                "payment_id": "PAY-1",
                "event_type": "capture",
                "event_status": "captured",
                "event_amount": "100.00",
                "currency": "EGP",
                "gateway_reference": "GW-1",
                "event_timestamp": "2026-01-05T10:05:00Z",
                "merchant_order_reference": "NS-REF-1",
            }
        ],
        GATEWAY_SETTLEMENTS.file_name: [
            {
                "settlement_batch_id": "SET-1",
                "settlement_date": "2026-01-06",
                "gross_amount": "100.00",
                "documented_fee_amount": "1.50",
                "documented_adjustment_amount": "0.00",
                "unexplained_residual_amount": "0.00",
                "net_payout": "98.50",
                "currency": "EGP",
                "line_detail_available": "true",
            }
        ],
        GATEWAY_SETTLEMENT_LINES.file_name: [
            {
                "settlement_line_id": "LINE-1",
                "settlement_batch_id": "SET-1",
                "gateway_reference": "GW-1",
                "line_type": "capture",
                "line_amount": "100.00",
                "currency": "EGP",
            }
        ],
        BANK_TRANSACTIONS.file_name: [
            {
                "bank_transaction_id": "BNK-1",
                "account_reference": "ACC-1",
                "posted_amount": "98.50",
                "currency": "EGP",
                "direction": "credit",
                "posting_date": "2026-01-07",
                "value_date": "2026-01-07",
                "bank_reference": "BNK-REF-1",
                "narrative": "SETTLEMENT SET-1",
            }
        ],
    }
    for schema in SOURCE_SCHEMAS:
        path = root / schema.file_name
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(schema.column_names)
            for row in values[schema.file_name]:
                writer.writerow([row.get(name, "") for name in schema.column_names])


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
def api_client(session_factory: sessionmaker[Session], tmp_path: Path) -> TestClient:
    settings = ApiSettings.from_env({"MIZAN_API_INGESTION_ROOT": str(tmp_path)})
    return TestClient(create_app(settings=settings, session_factory=session_factory))


def _start_open_run(api_client: TestClient, tmp_path: Path) -> str:
    source = tmp_path / "reliability"
    source.mkdir()
    _write_valid_directory(source)
    ingestion = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "reliability", "snapshot_reference": "rel-demo"},
    )
    assert ingestion.status_code == 200, ingestion.text
    canonical = api_client.post(
        "/canonicalization/runs",
        json={"ingestion_run_id": ingestion.json()["run_id"]},
    )
    assert canonical.status_code == 200, canonical.text
    rule = api_client.post(
        "/matching-rule-versions",
        json={
            "version_label": "reliability-v1",
            "scopes": [
                {
                    "scope_id": "scope-a",
                    "gateway_id": "gateway-a",
                    "bank_account_reference": "bank-account-a",
                    "source_files": [
                        {
                            "supplied_file_name": ORDERS.file_name,
                            "source_category": ORDERS.source_category.value,
                        },
                        {
                            "supplied_file_name": PAYMENTS.file_name,
                            "source_category": PAYMENTS.source_category.value,
                        },
                    ],
                }
            ],
        },
    )
    assert rule.status_code == 200, rule.text
    started = api_client.post(
        "/matching-runs",
        json={
            "snapshot_id": ingestion.json()["snapshot_id"],
            "ingestion_run_id": ingestion.json()["run_id"],
            "canonicalization_run_id": canonical.json()["canonicalization_run_id"],
            "rule_version_id": rule.json()["rule_version_id"],
            "boundaries": ["orders_to_payments"],
        },
    )
    assert started.status_code == 200, started.text
    return started.json()["matching_run_id"]


def test_session_scope_rolls_back_a_failed_write(
    session_factory: sessionmaker[Session],
    migrated_engine,
) -> None:
    with pytest.raises(RuntimeError, match="injected failure"):
        with session_scope(session_factory) as session:
            session.execute(text("CREATE TABLE reliability_rollback_probe (id integer)"))
            raise RuntimeError("injected failure")
    with migrated_engine.connect() as connection:
        exists = connection.execute(
            text("SELECT to_regclass('reliability_rollback_probe')")
        ).scalar()
    assert exists is None


def test_open_run_stays_visible_and_repeated_execute_does_not_rewrite_results(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    matching_run_id = _start_open_run(api_client, tmp_path)

    started = api_client.get(f"/matching-runs/{matching_run_id}")
    assert started.status_code == 200, started.text
    assert started.json()["run_status"] == "RUNNING"
    assert started.json()["terminal"] is False
    assert started.json()["open_run_notice"]
    assert "X-Request-ID" in started.headers

    status = api_client.get("/system/operational-status")
    assert status.status_code == 200, status.text
    assert status.json()["open_matching_run_count"] == 1
    assert status.json()["automatic_retry"] is False
    assert status.json()["automatic_resume"] is False
    assert status.json()["interrupted_run_detection"] == "operator_inspection"

    premature = api_client.post(f"/matching-runs/{matching_run_id}/finalize", json={})
    assert premature.status_code == 409, premature.text
    assert premature.json()["error"]["code"] == "invalid_lifecycle"
    still_open = api_client.get(f"/matching-runs/{matching_run_id}")
    assert still_open.json()["run_status"] == "RUNNING"
    assert still_open.json()["finalized_at"] is None

    refused_comparison = api_client.post(
        "/comparisons",
        json={
            "baseline_run_id": matching_run_id,
            "target_run_id": matching_run_id,
            "requested_boundaries": ["orders_to_payments"],
        },
    )
    assert refused_comparison.status_code in {400, 409}

    executed = api_client.post(
        f"/matching-runs/{matching_run_id}/execute",
        json={"finalize": False},
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["run_status"] == "RUNNING"

    outcomes = api_client.get(f"/matching-runs/{matching_run_id}/outcomes")
    packets = api_client.get(f"/matching-runs/{matching_run_id}/evidence-packets")
    assert outcomes.status_code == 200, outcomes.text
    assert packets.status_code == 200, packets.text
    outcome_ids = [item["boundary_outcome_id"] for item in outcomes.json()["items"]]
    packet_ids = [item["evidence_packet_id"] for item in packets.json()["items"]]
    assert outcome_ids
    assert packet_ids

    repeated = api_client.post(
        f"/matching-runs/{matching_run_id}/execute",
        json={"finalize": False},
    )
    assert repeated.status_code == 409, repeated.text
    assert repeated.json()["error"]["code"] == "invalid_lifecycle"
    assert repeated.json()["error"]["correlation_id"]

    unchanged_outcomes = api_client.get(f"/matching-runs/{matching_run_id}/outcomes")
    unchanged_packets = api_client.get(f"/matching-runs/{matching_run_id}/evidence-packets")
    assert [
        item["boundary_outcome_id"] for item in unchanged_outcomes.json()["items"]
    ] == outcome_ids
    assert [item["evidence_packet_id"] for item in unchanged_packets.json()["items"]] == packet_ids
    open_after_repeat = api_client.get(f"/matching-runs/{matching_run_id}")
    assert open_after_repeat.json()["run_status"] == "RUNNING"
    assert open_after_repeat.json()["terminal"] is False

    finalized = api_client.post(f"/matching-runs/{matching_run_id}/finalize", json={})
    assert finalized.status_code == 200, finalized.text
    closed = api_client.get(f"/matching-runs/{matching_run_id}")
    assert closed.json()["terminal"] is True
    assert closed.json()["open_run_notice"] is None
    after = api_client.get("/system/operational-status")
    assert after.json()["open_matching_run_count"] == 0
