"""PostgreSQL integration tests for the Application API adapter."""

from __future__ import annotations

import csv
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import build_session_factory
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


def _valid_values() -> dict[str, list[dict[str, str]]]:
    return {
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


def _write_valid_directory(root: Path) -> None:
    values = _valid_values()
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
def api_client(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
) -> TestClient:
    settings = ApiSettings.from_env({"MIZAN_API_INGESTION_ROOT": str(tmp_path)})
    return TestClient(create_app(settings=settings, session_factory=session_factory))


def test_ingestion_through_api_reuses_application_use_case(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    source = tmp_path / "supplied"
    source.mkdir()
    _write_valid_directory(source)

    created = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "supplied", "snapshot_reference": "api-valid"},
    )
    assert created.status_code == 200, created.text
    body = created.json()
    assert body["finalized"] is True
    assert body["valid_records"] == 5
    assert "X-Request-ID" in created.headers

    run = api_client.get(f"/ingestion/runs/{body['run_id']}")
    assert run.status_code == 200
    assert run.json()["run"]["run_status"] == "finalized"

    validations = api_client.get(
        f"/ingestion/runs/{body['run_id']}/validation-results",
        params={"limit": 2, "offset": 0},
    )
    assert validations.status_code == 200
    payload = validations.json()
    assert payload["pagination"]["limit"] == 2
    assert payload["pagination"]["returned"] == 2
    assert payload["pagination"]["total"] >= 5


def test_api_rejects_path_traversal_and_missing_resources(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    outside = tmp_path.parent / "outside-ingestion"
    outside.mkdir(exist_ok=True)
    traversal = api_client.post(
        "/ingestion/runs",
        json={"source_directory": str(outside)},
    )
    assert traversal.status_code == 400
    assert traversal.json()["error"]["code"] == "invalid_request"
    assert str(outside) not in traversal.text

    missing = api_client.get(f"/ingestion/runs/{uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "missing_resource"

    invalid_id = api_client.get("/matching-runs/not-a-uuid")
    assert invalid_id.status_code == 400
    assert invalid_id.json()["error"]["code"] == "invalid_request"


def test_readiness_reports_database_without_secrets(api_client: TestClient) -> None:
    ready = api_client.get("/health/ready")
    assert ready.status_code == 200
    body = ready.json()
    assert body["database"]["healthy"] is True
    text = ready.text.lower()
    assert "password" not in text
    assert "postgresql://" not in text
    assert "55437" not in text

    metadata = api_client.get("/system/metadata")
    assert metadata.status_code == 200
    assert metadata.json()["authentication"] == "not_implemented"
    assert metadata.json()["oq_006"] == "unresolved"


def test_matching_pipeline_through_api_preserves_provenance_and_decimal_text(
    api_client: TestClient,
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    source = tmp_path / "pipeline"
    source.mkdir()
    _write_valid_directory(source)

    ingestion = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "pipeline", "snapshot_reference": "api-pipeline"},
    )
    assert ingestion.status_code == 200, ingestion.text
    ingestion_body = ingestion.json()

    canonical = api_client.post(
        "/canonicalization/runs",
        json={"ingestion_run_id": ingestion_body["run_id"]},
    )
    assert canonical.status_code == 200, canonical.text
    canonical_body = canonical.json()

    rule = api_client.post(
        "/matching-rule-versions",
        json={
            "version_label": "api-matching-v1",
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
                        {
                            "supplied_file_name": GATEWAY_SETTLEMENTS.file_name,
                            "source_category": GATEWAY_SETTLEMENTS.source_category.value,
                        },
                        {
                            "supplied_file_name": GATEWAY_SETTLEMENT_LINES.file_name,
                            "source_category": GATEWAY_SETTLEMENT_LINES.source_category.value,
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
            "snapshot_id": ingestion_body["snapshot_id"],
            "ingestion_run_id": ingestion_body["run_id"],
            "canonicalization_run_id": canonical_body["canonicalization_run_id"],
            "rule_version_id": rule.json()["rule_version_id"],
            "boundaries": ["orders_to_payments", "payments_to_gateway_settlements"],
        },
    )
    assert started.status_code == 200, started.text
    matching_run_id = started.json()["matching_run_id"]

    executed = api_client.post(
        f"/matching-runs/{matching_run_id}/execute",
        json={"finalize": True},
    )
    assert executed.status_code == 200, executed.text

    result = api_client.get(f"/matching-runs/{matching_run_id}/result")
    assert result.status_code == 200, result.text
    payload = result.json()
    confirmed = payload["run"]["confirmed_match_count"]
    evaluated = payload["run"]["engine_evaluated_outcome_count"]
    assert confirmed <= evaluated
    for outcome in payload["outcomes"]:
        assert outcome["disposition_provenance"] in {"engine_evaluated", "caller_declared"}
    for condition in payload["financial_conditions"]:
        for amount in condition["amounts"]:
            if amount["amount_value"] is not None:
                assert isinstance(amount["amount_value"], str)

    analysis = api_client.post(f"/matching-runs/{matching_run_id}/financial-analysis")
    assert analysis.status_code == 200, analysis.text
    for condition in analysis.json()["conditions"]:
        for amount in condition["amounts"]:
            if amount["amount_value"] is not None:
                assert isinstance(amount["amount_value"], str)
                assert "." in amount["amount_value"] or amount["amount_value"].isdigit()

    bind = session_factory.kw["bind"]
    assert bind.pool.checkedout() == 0


def test_lifecycle_conflict_and_unsupported_boundary_are_mapped(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    source = tmp_path / "lifecycle"
    source.mkdir()
    _write_valid_directory(source)
    ingestion = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "lifecycle", "snapshot_reference": "api-lifecycle"},
    ).json()
    canonical = api_client.post(
        "/canonicalization/runs",
        json={"ingestion_run_id": ingestion["run_id"]},
    ).json()
    rule = api_client.post(
        "/matching-rule-versions",
        json={
            "version_label": "api-lifecycle-v1",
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
            "snapshot_id": ingestion["snapshot_id"],
            "ingestion_run_id": ingestion["run_id"],
            "canonicalization_run_id": canonical["canonicalization_run_id"],
            "rule_version_id": rule.json()["rule_version_id"],
            "boundaries": ["gateway_settlements_to_bank_transactions"],
        },
    )
    assert started.status_code == 400, started.text
    assert started.json()["error"]["code"] == "invalid_request"
    assert started.json()["error"]["correlation_id"]

    runnable = api_client.post(
        "/matching-runs",
        json={
            "snapshot_id": ingestion["snapshot_id"],
            "ingestion_run_id": ingestion["run_id"],
            "canonicalization_run_id": canonical["canonicalization_run_id"],
            "rule_version_id": rule.json()["rule_version_id"],
            "boundaries": ["orders_to_payments"],
        },
    )
    assert runnable.status_code == 200, runnable.text
    matching_run_id = runnable.json()["matching_run_id"]
    first = api_client.post(
        f"/matching-runs/{matching_run_id}/execute",
        json={"finalize": True},
    )
    assert first.status_code == 200, first.text
    second = api_client.post(
        f"/matching-runs/{matching_run_id}/execute",
        json={"finalize": True},
    )
    assert second.status_code == 409
    assert second.json()["error"]["code"] == "invalid_lifecycle"

    refused = api_client.post(
        "/comparisons",
        json={
            "baseline_run_id": matching_run_id,
            "target_run_id": matching_run_id,
            "requested_boundaries": ["orders_to_payments"],
        },
    )
    assert refused.status_code == 400
    assert refused.json()["error"]["code"] == "invalid_request"


def test_operator_catalogues_list_searchable_runs_rules_and_sources(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    source = tmp_path / "catalogue"
    source.mkdir()
    _write_valid_directory(source)

    listed_sources = api_client.get("/ingestion/sources")
    assert listed_sources.status_code == 200, listed_sources.text
    relative_paths = {item["relative_path"] for item in listed_sources.json()["items"]}
    assert "catalogue" in relative_paths
    assert all(not str(path).startswith("/") for path in relative_paths)

    ingestion = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "catalogue", "snapshot_reference": "catalogue-batch"},
    )
    assert ingestion.status_code == 200, ingestion.text
    ingestion_body = ingestion.json()

    runs = api_client.get("/ingestion/runs", params={"q": "catalogue-batch"})
    assert runs.status_code == 200, runs.text
    assert runs.json()["pagination"]["total"] >= 1
    assert runs.json()["items"][0]["snapshot_reference"] == "catalogue-batch"

    canonical = api_client.post(
        "/canonicalization/runs",
        json={"ingestion_run_id": ingestion_body["run_id"]},
    )
    assert canonical.status_code == 200, canonical.text

    canon_list = api_client.get(
        "/canonicalization/runs",
        params={"ingestion_run_id": ingestion_body["run_id"]},
    )
    assert canon_list.status_code == 200, canon_list.text
    assert canon_list.json()["pagination"]["total"] >= 1

    rule = api_client.post(
        "/matching-rule-versions",
        json={
            "version_label": "catalogue-matching-v1",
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
    rule_id = rule.json()["rule_version_id"]

    rules = api_client.get("/matching-rule-versions", params={"q": "catalogue-matching"})
    assert rules.status_code == 200, rules.text
    assert rules.json()["pagination"]["total"] >= 1
    assert rules.json()["items"][0]["scopes"][0]["gateway_id"] == "gateway-a"

    rule_detail = api_client.get(f"/matching-rule-versions/{rule_id}")
    assert rule_detail.status_code == 200, rule_detail.text
    assert rule_detail.json()["version_label"] == "catalogue-matching-v1"

    started = api_client.post(
        "/matching-runs",
        json={
            "snapshot_id": ingestion_body["snapshot_id"],
            "ingestion_run_id": ingestion_body["run_id"],
            "canonicalization_run_id": canonical.json()["canonicalization_run_id"],
            "rule_version_id": rule_id,
            "boundaries": ["orders_to_payments"],
        },
    )
    assert started.status_code == 200, started.text

    matching = api_client.get("/matching-runs", params={"q": "catalogue-batch"})
    assert matching.status_code == 200, matching.text
    assert matching.json()["pagination"]["total"] >= 1
    assert matching.json()["items"][0]["rule_version_label"] == "catalogue-matching-v1"
    assert matching.json()["items"][0]["snapshot_reference"] == "catalogue-batch"

    too_long = api_client.get("/matching-runs", params={"q": "x" * 201})
    assert too_long.status_code == 400

    outside = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "../outside", "snapshot_reference": "blocked"},
    )
    assert outside.status_code == 400


def test_open_matching_run_can_record_and_read_evidence_and_comparison_context(
    api_client: TestClient,
    tmp_path: Path,
) -> None:
    source = tmp_path / "evidence"
    source.mkdir()
    _write_valid_directory(source)

    ingestion = api_client.post(
        "/ingestion/runs",
        json={"source_directory": "evidence", "snapshot_reference": "api-evidence"},
    )
    assert ingestion.status_code == 200, ingestion.text
    canonical = api_client.post(
        "/canonicalization/runs",
        json={"ingestion_run_id": ingestion.json()["run_id"]},
    )
    assert canonical.status_code == 200, canonical.text
    stored_canonical = api_client.get(
        f"/canonicalization/runs/{canonical.json()['canonicalization_run_id']}"
    )
    assert stored_canonical.status_code == 200, stored_canonical.text
    assert stored_canonical.json()["successful_records"] == canonical.json()["successful_records"]
    assert stored_canonical.json()["failed_records"] == canonical.json()["failed_records"]
    assert stored_canonical.json()["run_status"] in {
        "COMPLETED",
        "PARTIALLY_COMPLETED",
        "FAILED",
    }

    rule = api_client.post(
        "/matching-rule-versions",
        json={
            "version_label": "api-evidence-v1",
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
    matching_run_id = started.json()["matching_run_id"]

    executed = api_client.post(
        f"/matching-runs/{matching_run_id}/execute",
        json={"finalize": False},
    )
    assert executed.status_code == 200, executed.text
    assert executed.json()["run_status"] == "RUNNING"

    outcomes = api_client.get(f"/matching-runs/{matching_run_id}/outcomes")
    assert outcomes.status_code == 200, outcomes.text
    assert outcomes.json()["items"]
    outcome_id = outcomes.json()["items"][0]["boundary_outcome_id"]

    listed = api_client.get(f"/matching-runs/{matching_run_id}/evidence-packets")
    assert listed.status_code == 200, listed.text
    assert listed.json()["pagination"]["total"] >= 1
    packet_id = listed.json()["items"][0]["evidence_packet_id"]
    detail = api_client.get(f"/matching-runs/{matching_run_id}/evidence-packets/{packet_id}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["matching_run_id"] == matching_run_id

    recorded = api_client.post(
        f"/matching-runs/{matching_run_id}/evidence-packets",
        json={"boundary_outcome_id": outcome_id, "references": [], "markers": []},
    )
    assert recorded.status_code == 409, recorded.text
    assert recorded.json()["error"]["code"] == "invalid_lifecycle"

    missing_context = api_client.get(f"/matching-runs/{matching_run_id}/comparison-context")
    assert missing_context.status_code == 404
    recorded_context = api_client.post(
        f"/matching-runs/{matching_run_id}/comparison-context",
        json={
            "identity_definition": {
                "identity_definition_ref": "api-identity-v1",
                "boundaries": [
                    {
                        "boundary": "orders_to_payments",
                        "anchor_side": "first_stage",
                        "anchor_member_role": "CanonicalOrder",
                        "anchor_reference_category": "supplied_reference",
                        "anchor_reference_field": "order_reference",
                    }
                ],
            },
            "boundary_evaluations": [
                {"boundary": "orders_to_payments", "complete": True},
            ],
        },
    )
    assert recorded_context.status_code == 200, recorded_context.text
    stored_context = api_client.get(f"/matching-runs/{matching_run_id}/comparison-context")
    assert stored_context.status_code == 200, stored_context.text
    identity = stored_context.json()["identity_definition"]
    assert identity["identity_definition_ref"] == "api-identity-v1"

    invalid_filter = api_client.get("/comparisons", params={"completion_state": "unknown"})
    assert invalid_filter.status_code == 400
    assert invalid_filter.json()["error"]["code"] == "invalid_request"
