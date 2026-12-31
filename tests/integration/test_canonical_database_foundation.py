"""PostgreSQL integration tests for the canonical persistence database foundation.

These tests verify the additive canonical migration, its constraints and types,
and the principal relationship and outcome-consistency rules. They use the
isolated test database from `conftest.py` and never point at the developer
database.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import inspect, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database import models as _models  # noqa: F401
from mizan.infrastructure.database.base import Base
from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.canonical import (
    CanonicalBankTransaction,
    CanonicalizationRun,
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalRecord,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    MappingConfigurationVersion,
    TransformationOutcome,
)
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RawSourceRecord,
    RuleConfigurationVersion,
    SourceFile,
    ValidationResult,
)
from mizan.infrastructure.database.repositories.canonical_records import (
    CanonicalRecordIntegrityError,
    CanonicalRecordRepository,
)
from mizan.infrastructure.database.settings import DatabaseSettings

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
INGESTION_REVISION = "20261226_0002"
HEAD_REVISION = "20261230_0010"

INGESTION_TABLES = {
    "input_snapshot",
    "source_file",
    "raw_source_record",
    "rule_configuration_version",
    "processing_run",
    "validation_result",
    "technical_condition",
}

CANONICAL_TABLES = {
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

# The matching persistence revision adds these relations on top of the canonical
# tables. This module still verifies only its own tables' columns and constraints.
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

TECHNICAL_TABLES = {
    "run_stage_outcome",
    "technical_processing_condition",
}

ALL_TABLES = (
    INGESTION_TABLES | CANONICAL_TABLES | MATCHING_TABLES | COMPARISON_TABLES | TECHNICAL_TABLES
)

EXPECTED_CANONICAL_CONSTRAINTS = {
    "mapping_configuration_version": {
        "pk_mapping_configuration_version",
        "uq_mapping_configuration_version_label",
        "ck_mapping_configuration_version_version_label_non_empty",
        "ck_mapping_configuration_version_format_version_non_empty",
        "ck_mapping_configuration_version_definition_payload_object",
        "ck_mapping_configuration_version_definition_sha256_hex",
    },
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
    "transformation_outcome": {
        "pk_transformation_outcome",
        "fk_transformation_outcome_run",
        "fk_transformation_outcome_source_record_id_raw_source_record",
        "fk_transformation_outcome_validation_result",
        "fk_transformation_outcome_canonical_record_link",
        "uq_transformation_outcome_run_source_record",
        "uq_transformation_outcome_canonical_record_id",
        "ck_transformation_outcome_outcome_allowed",
        "ck_transformation_outcome_failure_stage_allowed",
        "ck_transformation_outcome_failure_code_non_empty",
        "ck_transformation_outcome_failure_message_non_empty",
        "ck_transformation_outcome_outcome_consistency",
    },
    "canonical_order": {
        "pk_canonical_order",
        "fk_canonical_order_record",
        "ck_canonical_order_canonical_record_type_matches",
    },
    "canonical_payment_event": {
        "pk_canonical_payment_event",
        "fk_canonical_payment_event_record",
        "ck_canonical_payment_event_canonical_record_type_matches",
        "ck_canonical_payment_event_merchant_order_reference_pairing",
    },
    "canonical_settlement_batch": {
        "pk_canonical_settlement_batch",
        "fk_canonical_settlement_batch_record",
        "ck_canonical_settlement_batch_canonical_record_type_matches",
    },
    "canonical_settlement_line": {
        "pk_canonical_settlement_line",
        "fk_canonical_settlement_line_record",
        "ck_canonical_settlement_line_canonical_record_type_matches",
    },
    "canonical_bank_transaction": {
        "pk_canonical_bank_transaction",
        "fk_canonical_bank_transaction_record",
        "ck_canonical_bank_transaction_canonical_record_type_matches",
        "ck_canonical_bank_transaction_value_date_availability",
        "ck_canonical_bank_transaction_bank_reference_availability",
        "ck_canonical_bank_transaction_narrative_availability",
    },
}

EXPECTED_MONETARY_COLUMNS = {
    "canonical_order": {"order_amount"},
    "canonical_payment_event": {"event_amount"},
    "canonical_settlement_batch": {
        "gross_amount",
        "documented_fee_amount",
        "documented_adjustment_amount",
        "unexplained_residual_amount",
        "net_payout",
    },
    "canonical_settlement_line": {"line_amount"},
    "canonical_bank_transaction": {"posted_amount"},
    "financial_condition_amount": {"amount_value"},
}

INSERT_ORDER = {
    "input_snapshot": 0,
    "rule_configuration_version": 1,
    "source_file": 2,
    "processing_run": 3,
    "raw_source_record": 4,
    "validation_result": 5,
    "mapping_configuration_version": 6,
    "canonicalization_run": 7,
    "canonical_record": 8,
    "canonical_order": 9,
    "canonical_payment_event": 10,
    "canonical_settlement_batch": 11,
    "canonical_settlement_line": 12,
    "canonical_bank_transaction": 13,
    "transformation_outcome": 14,
    "technical_condition": 15,
}

TRUNCATE_TABLES = (
    "canonical_bank_transaction",
    "canonical_settlement_line",
    "canonical_settlement_batch",
    "canonical_payment_event",
    "canonical_order",
    "transformation_outcome",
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
class ParentIds:
    snapshot_id: uuid.UUID
    file_id: uuid.UUID
    rule_version_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    mapping_version_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    record_ids: tuple[uuid.UUID, ...]
    validation_result_ids: tuple[uuid.UUID, ...]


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
def parents(session_factory: sessionmaker[Session]) -> ParentIds:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    snapshot_id = uuid.uuid4()
    file_id = uuid.uuid4()
    rule_version_id = uuid.uuid4()
    ingestion_run_id = uuid.uuid4()
    mapping_version_id = uuid.uuid4()
    canonicalization_run_id = uuid.uuid4()

    mapping_payload: dict[str, object] = {
        "scope": "canonicalization_mapping",
        "canonical_contract_version": "1",
        "source_schemas": [],
    }
    mapping_hash = hashlib.sha256(
        b'{"canonical_contract_version":"1","scope":"canonicalization_mapping","source_schemas":[]}'
    ).hexdigest()

    record_ids = tuple(uuid.uuid4() for _ in range(8))
    validation_result_ids = tuple(uuid.uuid4() for _ in range(8))

    records = [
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
            recorded_at=now,
        )
        for result_id, record_id in zip(validation_result_ids, record_ids, strict=True)
    ]

    _commit(
        session_factory,
        InputSnapshot(
            snapshot_id=snapshot_id,
            declared_at=now,
            supplied_reference="canonical-foundation",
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
            version_label="ingestion-v1",
            configuration_format_version="1",
            definition_payload={"scope": "ingestion_validation"},
            provisional_label=None,
            declared_at=now,
        ),
        ProcessingRun(
            run_id=ingestion_run_id,
            snapshot_id=snapshot_id,
            rule_version_id=rule_version_id,
            started_at=now,
            run_status="finalized",
            finalized_at=now,
        ),
        *records,
        *validation_results,
        MappingConfigurationVersion(
            mapping_version_id=mapping_version_id,
            version_label="canonical-mapping-1",
            configuration_format_version="1",
            definition_payload=mapping_payload,
            definition_sha256=mapping_hash,
            declared_at=now,
        ),
        CanonicalizationRun(
            canonicalization_run_id=canonicalization_run_id,
            ingestion_run_id=ingestion_run_id,
            mapping_version_id=mapping_version_id,
            started_at=now,
            run_status="RUNNING",
            finalized_at=None,
        ),
    )

    return ParentIds(
        snapshot_id=snapshot_id,
        file_id=file_id,
        rule_version_id=rule_version_id,
        ingestion_run_id=ingestion_run_id,
        mapping_version_id=mapping_version_id,
        canonicalization_run_id=canonicalization_run_id,
        record_ids=record_ids,
        validation_result_ids=validation_result_ids,
    )


def _root(
    parents: ParentIds,
    index: int,
    canonical_record_type: str,
    *,
    canonical_record_id: uuid.UUID | None = None,
) -> CanonicalRecord:
    return CanonicalRecord(
        canonical_record_id=canonical_record_id or uuid.uuid4(),
        canonicalization_run_id=parents.canonicalization_run_id,
        source_record_id=parents.record_ids[index],
        ingestion_validation_result_id=parents.validation_result_ids[index],
        canonical_record_type=canonical_record_type,
    )


def _success_outcome(
    parents: ParentIds,
    index: int,
    canonical_record_id: uuid.UUID,
) -> TransformationOutcome:
    return TransformationOutcome(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=parents.canonicalization_run_id,
        source_record_id=parents.record_ids[index],
        ingestion_validation_result_id=parents.validation_result_ids[index],
        outcome="CANONICALIZED",
        canonical_record_id=canonical_record_id,
        failure_stage=None,
        failure_code=None,
        failure_message=None,
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def _failure_outcome(
    parents: ParentIds,
    index: int,
    **overrides: object,
) -> TransformationOutcome:
    values: dict[str, object] = {
        "outcome_id": uuid.uuid4(),
        "canonicalization_run_id": parents.canonicalization_run_id,
        "source_record_id": parents.record_ids[index],
        "ingestion_validation_result_id": parents.validation_result_ids[index],
        "outcome": "TRANSFORMATION_FAILED",
        "canonical_record_id": None,
        "failure_stage": "parsing",
        "failure_code": "invalid_value",
        "failure_message": "value could not be parsed",
        "failure_field_name": "order_amount",
        "failure_original_value": "bad",
        "recorded_at": datetime(2026, 1, 1, tzinfo=UTC),
    }
    values.update(overrides)
    return TransformationOutcome(**values)


def _order_detail(
    root_id: uuid.UUID,
    *,
    canonical_record_type: str = "CanonicalOrder",
) -> CanonicalOrder:
    return CanonicalOrder(
        canonical_record_id=root_id,
        canonical_record_type=canonical_record_type,
        order_id="ORD-1",
        order_reference="NS-REF-1",
        order_created_at=datetime(2026, 1, 5, 10, 0, tzinfo=UTC),
        order_status="confirmed",
        order_amount=Decimal("100.00"),
        currency="EGP",
    )


def _payment_detail(
    root_id: uuid.UUID,
    *,
    reference: str | None = "NS-REF-1",
    available: bool = True,
) -> CanonicalPaymentEvent:
    return CanonicalPaymentEvent(
        canonical_record_id=root_id,
        canonical_record_type="CanonicalPaymentEvent",
        payment_id="PAY-1",
        event_type="capture",
        event_status="captured",
        event_amount=Decimal("100.00"),
        currency="EGP",
        gateway_reference="GW-1",
        event_timestamp=datetime(2026, 1, 5, 10, 5, tzinfo=UTC),
        merchant_order_reference=reference,
        merchant_order_reference_available=available,
    )


def _bank_detail(
    root_id: uuid.UUID,
    *,
    value_date: date | None = date(2026, 1, 7),
    value_date_available: bool = True,
    bank_reference: str | None = "BNK-REF-1",
    bank_reference_available: bool = True,
    narrative: str | None = "SETTLEMENT SET-1",
    narrative_available: bool = True,
) -> CanonicalBankTransaction:
    return CanonicalBankTransaction(
        canonical_record_id=root_id,
        canonical_record_type="CanonicalBankTransaction",
        bank_transaction_id="BNK-1",
        account_reference="ACC-1",
        posted_amount=Decimal("98.50"),
        currency="EGP",
        direction="credit",
        posting_date=date(2026, 1, 7),
        value_date=value_date,
        value_date_available=value_date_available,
        bank_reference=bank_reference,
        bank_reference_available=bank_reference_available,
        narrative=narrative,
        narrative_available=narrative_available,
    )


def _expect_integrity_error(
    session_factory: sessionmaker[Session],
    *objects: object,
) -> None:
    with pytest.raises(IntegrityError):
        with session_factory() as session:
            session.add_all(objects)
            session.flush()


def test_all_tables_columns_and_existing_ingestion_tables_are_present(
    migrated_engine,
) -> None:
    inspector = inspect(migrated_engine)
    database_tables = set(inspector.get_table_names()) - {"alembic_version"}

    assert database_tables == ALL_TABLES
    for table_name in INGESTION_TABLES | CANONICAL_TABLES:
        database_columns = {column["name"] for column in inspector.get_columns(table_name)}
        metadata_columns = set(Base.metadata.tables[table_name].columns.keys())
        assert database_columns == metadata_columns


def test_canonical_constraints_foreign_keys_and_indexes_are_created(
    migrated_engine,
) -> None:
    with migrated_engine.connect() as connection:
        rows = (
            connection.execute(
                text(
                    "SELECT rel.relname AS table_name, con.conname, con.contype, "
                    "con.confdeltype, con.confupdtype, con.confrelid <> 0 AS is_foreign_key "
                    "FROM pg_constraint con "
                    "JOIN pg_class rel ON rel.oid = con.conrelid "
                    "JOIN pg_namespace ns ON ns.oid = rel.relnamespace "
                    "WHERE ns.nspname = 'public' "
                    "AND con.contype IN ('p', 'u', 'c', 'f')"
                )
            )
            .mappings()
            .all()
        )
        indexes = {
            row[0]
            for row in connection.execute(
                text(
                    "SELECT indexname FROM pg_indexes "
                    "WHERE schemaname = 'public' "
                    "AND tablename = 'canonicalization_run'"
                )
            )
        }

    constraints_by_table: dict[str, set[str]] = {}
    foreign_keys = []
    for row in rows:
        constraints_by_table.setdefault(row["table_name"], set()).add(row["conname"])
        if row["is_foreign_key"]:
            foreign_keys.append(row)

    for table_name, expected_names in EXPECTED_CANONICAL_CONSTRAINTS.items():
        assert constraints_by_table[table_name] == expected_names

    canonical_foreign_keys = [row for row in foreign_keys if row["table_name"] in CANONICAL_TABLES]
    assert len(canonical_foreign_keys) == 14
    for row in canonical_foreign_keys:
        assert row["confdeltype"] == "r"
        assert row["confupdtype"] == "r"

    assert {
        "ix_canonicalization_run_ingestion_run_id",
        "ix_canonicalization_run_mapping_version_id",
    } <= indexes


def test_monetary_columns_use_unconstrained_postgresql_numeric(migrated_engine) -> None:
    with migrated_engine.connect() as connection:
        rows = (
            connection.execute(
                text(
                    "SELECT table_name, column_name, numeric_precision, numeric_scale "
                    "FROM information_schema.columns "
                    "WHERE table_schema = 'public' AND data_type = 'numeric'"
                )
            )
            .mappings()
            .all()
        )

    actual: dict[str, set[str]] = {}
    for row in rows:
        actual.setdefault(row["table_name"], set()).add(row["column_name"])
        assert row["numeric_precision"] is None
        assert row["numeric_scale"] is None

    assert actual == EXPECTED_MONETARY_COLUMNS


def test_valid_canonical_records_and_outcomes_preserve_exact_decimals(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    order_root = _root(parents, 0, "CanonicalOrder")
    payment_root = _root(parents, 1, "CanonicalPaymentEvent")
    batch_root = _root(parents, 2, "CanonicalSettlementBatch")
    line_root = _root(parents, 3, "CanonicalSettlementLine")
    bank_root = _root(parents, 4, "CanonicalBankTransaction")
    unavailable_bank_root = _root(parents, 6, "CanonicalBankTransaction")
    unavailable_payment_root = _root(parents, 7, "CanonicalPaymentEvent")

    roots = [
        order_root,
        payment_root,
        batch_root,
        line_root,
        bank_root,
        unavailable_bank_root,
        unavailable_payment_root,
    ]
    details = [
        _order_detail(order_root.canonical_record_id),
        _payment_detail(payment_root.canonical_record_id),
        CanonicalSettlementBatch(
            canonical_record_id=batch_root.canonical_record_id,
            canonical_record_type="CanonicalSettlementBatch",
            settlement_batch_id="SET-1",
            settlement_date=date(2026, 1, 6),
            gross_amount=Decimal("100.00"),
            documented_fee_amount=Decimal("1.50"),
            documented_adjustment_amount=Decimal("0.00"),
            unexplained_residual_amount=Decimal("0.00"),
            net_payout=Decimal("98.50"),
            currency="EGP",
            line_detail_available=True,
        ),
        CanonicalSettlementLine(
            canonical_record_id=line_root.canonical_record_id,
            canonical_record_type="CanonicalSettlementLine",
            settlement_line_id="LINE-1",
            settlement_batch_id="SET-1",
            gateway_reference="GW-1",
            line_type="capture",
            line_amount=Decimal("100.00"),
            currency="EGP",
        ),
        _bank_detail(bank_root.canonical_record_id),
        _bank_detail(
            unavailable_bank_root.canonical_record_id,
            value_date=None,
            value_date_available=False,
            bank_reference=None,
            bank_reference_available=False,
            narrative=None,
            narrative_available=False,
        ),
        _payment_detail(
            unavailable_payment_root.canonical_record_id,
            reference=None,
            available=False,
        ),
    ]
    outcomes = [
        _success_outcome(parents, 0, order_root.canonical_record_id),
        _success_outcome(parents, 1, payment_root.canonical_record_id),
        _success_outcome(parents, 2, batch_root.canonical_record_id),
        _success_outcome(parents, 3, line_root.canonical_record_id),
        _success_outcome(parents, 4, bank_root.canonical_record_id),
        _success_outcome(parents, 6, unavailable_bank_root.canonical_record_id),
        _success_outcome(parents, 7, unavailable_payment_root.canonical_record_id),
    ]

    _commit(session_factory, *roots, *details, *outcomes)

    with session_factory() as session:
        stored_order = session.scalar(
            select(CanonicalOrder).where(
                CanonicalOrder.canonical_record_id == order_root.canonical_record_id
            )
        )
        stored_payment = session.scalar(
            select(CanonicalPaymentEvent).where(
                CanonicalPaymentEvent.canonical_record_id == payment_root.canonical_record_id
            )
        )
        stored_batch = session.scalar(
            select(CanonicalSettlementBatch).where(
                CanonicalSettlementBatch.canonical_record_id == batch_root.canonical_record_id
            )
        )
        stored_line = session.scalar(
            select(CanonicalSettlementLine).where(
                CanonicalSettlementLine.canonical_record_id == line_root.canonical_record_id
            )
        )
        stored_bank = session.scalar(
            select(CanonicalBankTransaction).where(
                CanonicalBankTransaction.canonical_record_id == bank_root.canonical_record_id
            )
        )
        stored_unavailable_bank = session.scalar(
            select(CanonicalBankTransaction).where(
                CanonicalBankTransaction.canonical_record_id
                == unavailable_bank_root.canonical_record_id
            )
        )
        stored_unavailable_payment = session.scalar(
            select(CanonicalPaymentEvent).where(
                CanonicalPaymentEvent.canonical_record_id
                == unavailable_payment_root.canonical_record_id
            )
        )
        outcome_count = len(session.scalars(select(TransformationOutcome)).all())

    assert stored_order is not None and isinstance(stored_order.order_amount, Decimal)
    assert stored_order.order_amount == Decimal("100.00")
    assert stored_payment is not None and isinstance(stored_payment.event_amount, Decimal)
    assert stored_payment.event_amount == Decimal("100.00")
    assert stored_batch is not None
    assert isinstance(stored_batch.gross_amount, Decimal)
    assert stored_batch.gross_amount == Decimal("100.00")
    assert stored_batch.documented_fee_amount == Decimal("1.50")
    assert stored_batch.documented_adjustment_amount == Decimal("0.00")
    assert stored_batch.unexplained_residual_amount == Decimal("0.00")
    assert stored_batch.net_payout == Decimal("98.50")
    assert stored_line is not None and isinstance(stored_line.line_amount, Decimal)
    assert stored_line.line_amount == Decimal("100.00")
    assert stored_bank is not None and isinstance(stored_bank.posted_amount, Decimal)
    assert stored_bank.posted_amount == Decimal("98.50")
    assert stored_unavailable_bank is not None
    assert stored_unavailable_bank.value_date is None
    assert stored_unavailable_bank.value_date_available is False
    assert stored_unavailable_bank.bank_reference is None
    assert stored_unavailable_bank.bank_reference_available is False
    assert stored_unavailable_bank.narrative is None
    assert stored_unavailable_bank.narrative_available is False
    assert stored_unavailable_payment is not None
    assert stored_unavailable_payment.merchant_order_reference is None
    assert stored_unavailable_payment.merchant_order_reference_available is False
    assert outcome_count == 7


def test_failure_outcomes_have_no_canonical_record_and_allow_null_link(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    first = _failure_outcome(parents, 5)
    second = _failure_outcome(parents, 6)
    _commit(session_factory, first, second)

    with session_factory() as session:
        outcomes = session.scalars(select(TransformationOutcome)).all()
        canonical_count = len(session.scalars(select(CanonicalRecord)).all())

    assert len(outcomes) == 2
    assert all(outcome.outcome == "TRANSFORMATION_FAILED" for outcome in outcomes)
    assert all(outcome.canonical_record_id is None for outcome in outcomes)
    assert canonical_count == 0


def test_mapping_version_constraints_reject_invalid_definitions(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    now = datetime(2026, 1, 2, tzinfo=UTC)
    valid_hash = "a" * 64

    _expect_integrity_error(
        session_factory,
        MappingConfigurationVersion(
            mapping_version_id=uuid.uuid4(),
            version_label="canonical-mapping-1",
            configuration_format_version="1",
            definition_payload={"scope": "canonicalization_mapping"},
            definition_sha256=valid_hash,
            declared_at=now,
        ),
    )
    _expect_integrity_error(
        session_factory,
        MappingConfigurationVersion(
            mapping_version_id=uuid.uuid4(),
            version_label="bad-hash",
            configuration_format_version="1",
            definition_payload={"scope": "canonicalization_mapping"},
            definition_sha256="not-a-sha256",
            declared_at=now,
        ),
    )
    _expect_integrity_error(
        session_factory,
        MappingConfigurationVersion(
            mapping_version_id=uuid.uuid4(),
            version_label="array-payload",
            configuration_format_version="1",
            definition_payload=["not", "an", "object"],  # type: ignore[arg-type]
            definition_sha256=valid_hash,
            declared_at=now,
        ),
    )
    _expect_integrity_error(
        session_factory,
        MappingConfigurationVersion(
            mapping_version_id=uuid.uuid4(),
            version_label="",
            configuration_format_version="1",
            definition_payload={"scope": "canonicalization_mapping"},
            definition_sha256=valid_hash,
            declared_at=now,
        ),
    )
    _expect_integrity_error(
        session_factory,
        MappingConfigurationVersion(
            mapping_version_id=uuid.uuid4(),
            version_label="empty-format",
            configuration_format_version="",
            definition_payload={"scope": "canonicalization_mapping"},
            definition_sha256=valid_hash,
            declared_at=now,
        ),
    )


def test_canonicalization_run_statuses_reexecution_and_relationships(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    valid_runs = [
        CanonicalizationRun(
            canonicalization_run_id=uuid.uuid4(),
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=parents.mapping_version_id,
            started_at=now,
            run_status=status,
            finalized_at=None if status == "RUNNING" else now,
        )
        for status in ("RUNNING", "COMPLETED", "PARTIALLY_COMPLETED", "FAILED")
    ]
    _commit(session_factory, *valid_runs)

    with session_factory() as session:
        run_count = len(
            session.scalars(
                select(CanonicalizationRun).where(
                    CanonicalizationRun.ingestion_run_id == parents.ingestion_run_id,
                    CanonicalizationRun.mapping_version_id == parents.mapping_version_id,
                )
            ).all()
        )
    assert run_count == 5

    _expect_integrity_error(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=uuid.uuid4(),
            ingestion_run_id=uuid.uuid4(),
            mapping_version_id=parents.mapping_version_id,
            started_at=now,
            run_status="RUNNING",
            finalized_at=None,
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=uuid.uuid4(),
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=uuid.uuid4(),
            started_at=now,
            run_status="RUNNING",
            finalized_at=None,
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=uuid.uuid4(),
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=parents.mapping_version_id,
            started_at=now,
            run_status="OPEN",
            finalized_at=None,
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=uuid.uuid4(),
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=parents.mapping_version_id,
            started_at=now,
            run_status="RUNNING",
            finalized_at=now,
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalizationRun(
            canonicalization_run_id=uuid.uuid4(),
            ingestion_run_id=parents.ingestion_run_id,
            mapping_version_id=parents.mapping_version_id,
            started_at=now,
            run_status="COMPLETED",
            finalized_at=None,
        ),
    )


def test_canonical_record_roots_and_outcome_links_enforce_lineage_constraints(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    root = _root(parents, 0, "CanonicalOrder")
    _commit(session_factory, root)

    _expect_integrity_error(session_factory, _root(parents, 0, "CanonicalOrder"))
    _expect_integrity_error(
        session_factory,
        CanonicalRecord(
            canonical_record_id=uuid.uuid4(),
            canonicalization_run_id=uuid.uuid4(),
            source_record_id=parents.record_ids[1],
            ingestion_validation_result_id=parents.validation_result_ids[1],
            canonical_record_type="CanonicalOrder",
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalRecord(
            canonical_record_id=uuid.uuid4(),
            canonicalization_run_id=parents.canonicalization_run_id,
            source_record_id=uuid.uuid4(),
            ingestion_validation_result_id=parents.validation_result_ids[1],
            canonical_record_type="CanonicalOrder",
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalRecord(
            canonical_record_id=uuid.uuid4(),
            canonicalization_run_id=parents.canonicalization_run_id,
            source_record_id=parents.record_ids[1],
            ingestion_validation_result_id=uuid.uuid4(),
            canonical_record_type="CanonicalOrder",
        ),
    )
    _expect_integrity_error(
        session_factory,
        CanonicalRecord(
            canonical_record_id=uuid.uuid4(),
            canonicalization_run_id=parents.canonicalization_run_id,
            source_record_id=parents.record_ids[1],
            ingestion_validation_result_id=parents.validation_result_ids[1],
            canonical_record_type="CanonicalInvoice",
        ),
    )

    # A success outcome must link to the canonical record of the same run,
    # raw record, and validation result; a different source record is rejected.
    _expect_integrity_error(
        session_factory,
        _success_outcome(parents, 1, root.canonical_record_id),
    )

    _commit(session_factory, _success_outcome(parents, 0, root.canonical_record_id))
    _expect_integrity_error(session_factory, _failure_outcome(parents, 0))
    _expect_integrity_error(
        session_factory,
        TransformationOutcome(
            outcome_id=uuid.uuid4(),
            canonicalization_run_id=uuid.uuid4(),
            source_record_id=parents.record_ids[1],
            ingestion_validation_result_id=parents.validation_result_ids[1],
            outcome="TRANSFORMATION_FAILED",
            canonical_record_id=None,
            failure_stage="parsing",
            failure_code="invalid",
            failure_message="invalid",
            failure_field_name=None,
            failure_original_value=None,
            recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )
    _expect_integrity_error(
        session_factory,
        TransformationOutcome(
            outcome_id=uuid.uuid4(),
            canonicalization_run_id=parents.canonicalization_run_id,
            source_record_id=parents.record_ids[1],
            ingestion_validation_result_id=uuid.uuid4(),
            outcome="TRANSFORMATION_FAILED",
            canonical_record_id=None,
            failure_stage="parsing",
            failure_code="invalid",
            failure_message="invalid",
            failure_field_name=None,
            failure_original_value=None,
            recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
    )


def test_transformation_outcome_consistency_rejects_invalid_states(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    root = _root(parents, 0, "CanonicalOrder")
    _commit(session_factory, root)

    invalid_outcomes = [
        _success_outcome(parents, 1, None),  # type: ignore[arg-type]
        TransformationOutcome(
            outcome_id=uuid.uuid4(),
            canonicalization_run_id=parents.canonicalization_run_id,
            source_record_id=parents.record_ids[1],
            ingestion_validation_result_id=parents.validation_result_ids[1],
            outcome="CANONICALIZED",
            canonical_record_id=root.canonical_record_id,
            failure_stage="parsing",
            failure_code="code",
            failure_message="message",
            failure_field_name="field",
            failure_original_value="value",
            recorded_at=datetime(2026, 1, 1, tzinfo=UTC),
        ),
        _failure_outcome(parents, 1, canonical_record_id=root.canonical_record_id),
        _failure_outcome(parents, 1, failure_stage=None),
        _failure_outcome(parents, 1, failure_stage="unknown_stage"),
        _failure_outcome(parents, 1, failure_code=""),
        _failure_outcome(parents, 1, failure_message=""),
        _failure_outcome(parents, 1, outcome="IGNORED"),
    ]
    for invalid in invalid_outcomes:
        _expect_integrity_error(session_factory, invalid)


def test_detail_tables_require_matching_record_type_and_valid_availability(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    order_root = _root(parents, 0, "CanonicalOrder")
    payment_root = _root(parents, 1, "CanonicalPaymentEvent")
    bank_root = _root(parents, 4, "CanonicalBankTransaction")
    _commit(session_factory, order_root, payment_root, bank_root)

    _expect_integrity_error(
        session_factory,
        _order_detail(payment_root.canonical_record_id),
    )
    _expect_integrity_error(
        session_factory,
        _order_detail(
            payment_root.canonical_record_id,
            canonical_record_type="CanonicalPaymentEvent",
        ),
    )
    _expect_integrity_error(
        session_factory,
        _order_detail(uuid.uuid4()),
    )

    _expect_integrity_error(
        session_factory,
        _payment_detail(
            payment_root.canonical_record_id,
            reference=None,
            available=True,
        ),
    )
    _expect_integrity_error(
        session_factory,
        _payment_detail(
            payment_root.canonical_record_id,
            reference="NS-REF-1",
            available=False,
        ),
    )
    _expect_integrity_error(
        session_factory,
        _bank_detail(
            bank_root.canonical_record_id,
            value_date=None,
            value_date_available=True,
            bank_reference=None,
            bank_reference_available=False,
            narrative=None,
            narrative_available=False,
        ),
    )
    _expect_integrity_error(
        session_factory,
        _bank_detail(
            bank_root.canonical_record_id,
            value_date=date(2026, 1, 7),
            value_date_available=True,
            bank_reference="BNK-REF-1",
            bank_reference_available=False,
            narrative=None,
            narrative_available=False,
        ),
    )
    _expect_integrity_error(
        session_factory,
        _bank_detail(
            bank_root.canonical_record_id,
            value_date=date(2026, 1, 7),
            value_date_available=True,
            bank_reference=None,
            bank_reference_available=False,
            narrative=None,
            narrative_available=True,
        ),
    )


def test_success_outcome_without_existing_canonical_record_is_rejected(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    missing_canonical_record_id = uuid.uuid4()
    _expect_integrity_error(
        session_factory,
        _success_outcome(parents, 0, missing_canonical_record_id),
    )

    with session_factory() as session:
        assert session.scalars(select(TransformationOutcome)).all() == []
        assert session.scalars(select(CanonicalRecord)).all() == []


def test_canonical_record_cannot_have_multiple_detail_types_or_duplicate_detail(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    root = _root(parents, 0, "CanonicalOrder")
    _commit(session_factory, root)
    _commit(session_factory, _order_detail(root.canonical_record_id))

    _expect_integrity_error(
        session_factory,
        _payment_detail(root.canonical_record_id),
    )
    _expect_integrity_error(
        session_factory,
        _order_detail(root.canonical_record_id),
    )

    with session_factory() as session:
        assert len(session.scalars(select(CanonicalOrder)).all()) == 1
        assert session.scalars(select(CanonicalPaymentEvent)).all() == []


def test_canonical_record_has_at_most_one_successful_outcome(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    root = _root(parents, 0, "CanonicalOrder")
    _commit(session_factory, root)
    _commit(session_factory, _success_outcome(parents, 0, root.canonical_record_id))

    _expect_integrity_error(
        session_factory,
        _success_outcome(parents, 0, root.canonical_record_id),
    )


def test_canonical_record_bundle_repository_enforces_completeness(
    session_factory: sessionmaker[Session],
    parents: ParentIds,
) -> None:
    repository = CanonicalRecordRepository(session_factory)
    valid_root = _root(parents, 5, "CanonicalOrder")
    valid_detail = _order_detail(valid_root.canonical_record_id)
    valid_outcome = _success_outcome(parents, 5, valid_root.canonical_record_id)

    repository.insert_successful_record(
        canonical_record=valid_root,
        details=[valid_detail],
        outcome=valid_outcome,
    )

    with session_factory() as session:
        assert len(session.scalars(select(CanonicalRecord)).all()) == 1
        assert len(session.scalars(select(CanonicalOrder)).all()) == 1
        assert len(session.scalars(select(TransformationOutcome)).all()) == 1

    incomplete_root = _root(parents, 6, "CanonicalOrder")
    incomplete_detail = _order_detail(incomplete_root.canonical_record_id)
    incomplete_outcome = _success_outcome(parents, 6, incomplete_root.canonical_record_id)

    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=incomplete_root,
            details=[incomplete_detail],
            outcome=None,
        )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=incomplete_root,
            details=[],
            outcome=incomplete_outcome,
        )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=incomplete_root,
            details=[incomplete_detail, _payment_detail(incomplete_root.canonical_record_id)],
            outcome=incomplete_outcome,
        )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=incomplete_root,
            details=[_payment_detail(incomplete_root.canonical_record_id)],
            outcome=incomplete_outcome,
        )
    with pytest.raises(CanonicalRecordIntegrityError):
        repository.insert_successful_record(
            canonical_record=incomplete_root,
            details=[incomplete_detail],
            outcome=_failure_outcome(parents, 6),
        )

    with session_factory() as session:
        assert len(session.scalars(select(CanonicalRecord)).all()) == 1
        assert len(session.scalars(select(CanonicalOrder)).all()) == 1
        assert len(session.scalars(select(TransformationOutcome)).all()) == 1


def test_canonical_migration_downgrade_and_upgrade_are_additive(
    migrated_engine,
    prepared_database: DatabaseSettings,
) -> None:
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()

    try:
        command.downgrade(config, INGESTION_REVISION)
        with migrated_engine.connect() as connection:
            applied = connection.execute(
                text("SELECT version_num FROM alembic_version")
            ).scalar_one()
        tables_after_downgrade = set(inspect(migrated_engine).get_table_names()) - {
            "alembic_version"
        }

        assert applied == INGESTION_REVISION
        assert tables_after_downgrade == INGESTION_TABLES
    finally:
        command.upgrade(config, "head")

    with migrated_engine.connect() as connection:
        applied = connection.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
    tables_after_upgrade = set(inspect(migrated_engine).get_table_names()) - {"alembic_version"}

    assert applied == HEAD_REVISION
    assert tables_after_upgrade == ALL_TABLES
