"""Integration tests for the MIZAN database foundation.

These tests need a real PostgreSQL server. They use the isolated test database
from `conftest.py` and never point at the developer database.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from sqlalchemy import text

from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.health import check_database_health
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
BASELINE_REVISION = "20261222_0001"
INGESTION_REVISION = "20261226_0002"
CANONICAL_REVISION = "20261227_0003"
MATCHING_REVISION = "20261228_0004"
PROVENANCE_REVISION = "20261229_0005"
FINALIZATION_REVISION = "20261229_0006"
DISCREPANCY_REVISION = "20261230_0007"
EXCEPTION_REVISION = "20261230_0008"
RUN_COMPARISON_REVISION = "20261230_0009"
TECHNICAL_PROCESSING_REVISION = "20261230_0010"
HEAD_REVISION = "20261230_0010"
EXPECTED_TABLES = {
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
    "matching_run_identity_definition",
    "matching_run_identity_boundary_declaration",
    "matching_run_boundary_evaluation",
    "run_comparison",
    "run_comparison_item",
    "run_comparison_uncompared_group",
    "run_comparison_condition",
    "run_comparison_technical_condition",
    "run_stage_outcome",
    "technical_processing_condition",
}


def test_postgres_is_reachable(prepared_database: DatabaseSettings) -> None:
    """PostgreSQL accepts a direct connection on the configured port."""
    with psycopg.connect(
        host=prepared_database.host,
        port=prepared_database.port,
        dbname=prepared_database.database,
        user=prepared_database.user,
        password=prepared_database.password,
        connect_timeout=prepared_database.connect_timeout,
    ) as connection:
        version = connection.execute("SELECT version()").fetchone()[0]

    assert "PostgreSQL" in version


def test_sqlalchemy_connects(engine) -> None:
    """SQLAlchemy opens a connection and reports the PostgreSQL server version."""
    with engine.connect() as connection:
        version = connection.execute(text("SELECT version()")).scalar_one()

    assert "PostgreSQL" in version


def test_select_one_returns_expected_result(engine) -> None:
    """A simple query returns the expected value."""
    with engine.connect() as connection:
        assert connection.execute(text("SELECT 1")).scalar_one() == 1


def test_connections_are_released(engine) -> None:
    """No pooled connection stays checked out after the context manager closes."""
    assert engine.pool.checkedout() == 0

    with engine.connect() as connection:
        connection.execute(text("SELECT 1"))
        assert engine.pool.checkedout() == 1

    assert engine.pool.checkedout() == 0


def test_health_check_reports_healthy(engine, prepared_database: DatabaseSettings) -> None:
    """The health check reports a healthy database and hides credentials."""
    result = check_database_health(engine=engine)

    assert result.healthy is True
    assert bool(result) is True
    assert prepared_database.password not in result.detail
    assert prepared_database.user not in result.detail


def test_health_check_reports_unhealthy_for_unreachable_database(
    prepared_database: DatabaseSettings,
) -> None:
    """The health check reports an unhealthy database and does not raise."""
    unreachable = dataclasses.replace(prepared_database, port=1, connect_timeout=2)

    result = check_database_health(settings=unreachable)

    assert result.healthy is False
    assert bool(result) is False
    assert "unhealthy" in result.detail
    assert prepared_database.password not in result.detail


def test_alembic_loads_expected_metadata(engine, prepared_database: DatabaseSettings) -> None:
    """Alembic reads the approved metadata and applies the ordered revisions."""
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()

    script = ScriptDirectory.from_config(config)
    assert Path(script.env_py_location).is_file()
    assert script.get_current_head() == HEAD_REVISION
    assert script.get_revision(HEAD_REVISION).down_revision == RUN_COMPARISON_REVISION
    assert script.get_revision(RUN_COMPARISON_REVISION).down_revision == EXCEPTION_REVISION
    assert script.get_revision(EXCEPTION_REVISION).down_revision == DISCREPANCY_REVISION
    assert script.get_revision(DISCREPANCY_REVISION).down_revision == FINALIZATION_REVISION
    assert script.get_revision(FINALIZATION_REVISION).down_revision == PROVENANCE_REVISION
    assert script.get_revision(PROVENANCE_REVISION).down_revision == MATCHING_REVISION
    assert script.get_revision(MATCHING_REVISION).down_revision == CANONICAL_REVISION
    assert script.get_revision(CANONICAL_REVISION).down_revision == INGESTION_REVISION
    assert script.get_revision(INGESTION_REVISION).down_revision == BASELINE_REVISION

    command.upgrade(config, "head")

    with engine.connect() as connection:
        applied = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()

    assert applied == HEAD_REVISION
    assert set(Base.metadata.tables) == EXPECTED_TABLES
