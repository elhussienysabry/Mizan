"""PostgreSQL integration tests for canonicalization persistence and orchestration."""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import re
import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker
from typer.testing import CliRunner

from mizan.application.use_cases import (
    CanonicalizationExecutionError,
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
)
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
from mizan.infrastructure.database.repositories.canonical_records import (
    CanonicalRecordRepository,
)
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationFinalizationError,
    CanonicalizationRepository,
    TransformationOutcomeIntegrityError,
)
from mizan.infrastructure.database.repositories.ingestion import (
    FileValidationInput,
    IngestionRepository,
    NewRawRecord,
    NewSourceFile,
    RecordValidationInput,
)
from mizan.infrastructure.database.repositories.mapping_configuration import (
    MappingConfigurationRepository,
    verify_mapping_configuration_row,
)
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    INGESTION_SCHEMA_VERSION,
    ORDERS,
    PAYMENTS,
    SOURCE_SCHEMAS,
    FileSchema,
)
from mizan.infrastructure.persistence import (
    build_ingestion_configuration_payload,
    build_success_bundle,
    record_result_from_eligible,
)
from mizan.infrastructure.persistence.mapping_configuration import (
    BaselineMappingResolver,
)
from mizan.infrastructure.processing import (
    MappingConfigurationConflictError,
    MappingIntegrityError,
    build_baseline_mapping_payload,
)
from mizan.infrastructure.processing.transformation import (
    CanonicalTransformationEngine,
)
from mizan.infrastructure.processing.transformation.stages import (
    FAILURE_CODE_INVALID_SOURCE_SHAPE,
)
from mizan.infrastructure.synthetic import (
    GenerationConfig,
    build_dataset,
    write_dataset,
)
from mizan.interfaces.cli.main import build_app

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"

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


class _Clock:
    """Deterministic increasing UTC clock for canonicalization timestamps."""

    def __init__(self) -> None:
        self._current = datetime(2026, 2, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        value = self._current
        self._current += timedelta(seconds=1)
        return value


@dataclass(frozen=True)
class _RecordSpec:
    cells: tuple[str, ...]
    outcome: str = "valid"


@dataclass(frozen=True)
class _FileSpec:
    schema: FileSchema
    records: tuple[_RecordSpec, ...]
    header: tuple[str, ...] | None = None
    source_category: str | None = None


@dataclass(frozen=True)
class _SeededIngestion:
    snapshot_id: uuid.UUID
    run_id: uuid.UUID
    rule_version_id: uuid.UUID
    raw_record_ids_by_name: dict[str, tuple[uuid.UUID, ...]]


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def session_factory(migrated_engine) -> sessionmaker[Session]:
    with migrated_engine.begin() as connection:
        connection.execute(
            text(f"TRUNCATE TABLE {', '.join(TRUNCATE_TABLES)} RESTART IDENTITY CASCADE")
        )
    return build_session_factory(migrated_engine)


@pytest.fixture
def ingestion_repository(session_factory: sessionmaker[Session]) -> IngestionRepository:
    return IngestionRepository(session_factory)


def _values() -> dict[str, dict[str, str]]:
    return {
        ORDERS.file_name: {
            "order_id": "ORD-1",
            "order_reference": "NS-REF-1",
            "order_created_at": "2026-01-05T10:00:00Z",
            "order_status": "confirmed",
            "order_amount": "100.00",
            "currency": "EGP",
        },
        PAYMENTS.file_name: {
            "payment_id": "PAY-1",
            "event_type": "capture",
            "event_status": "captured",
            "event_amount": "100.00",
            "currency": "EGP",
            "gateway_reference": "GW-1",
            "event_timestamp": "2026-01-05T10:05:00Z",
            "merchant_order_reference": "NS-REF-1",
        },
        GATEWAY_SETTLEMENTS.file_name: {
            "settlement_batch_id": "SET-1",
            "settlement_date": "2026-01-06",
            "gross_amount": "100.20",
            "documented_fee_amount": "1.50",
            "documented_adjustment_amount": "-0.20",
            "unexplained_residual_amount": "0.10",
            "net_payout": "98.60",
            "currency": "EGP",
            "line_detail_available": "true",
        },
        GATEWAY_SETTLEMENT_LINES.file_name: {
            "settlement_line_id": "LINE-1",
            "settlement_batch_id": "SET-1",
            "gateway_reference": "GW-1",
            "line_type": "capture",
            "line_amount": "100.00",
            "currency": "EGP",
        },
        BANK_TRANSACTIONS.file_name: {
            "bank_transaction_id": "BNK-1",
            "account_reference": "ACC-1",
            "posted_amount": "98.60",
            "currency": "EGP",
            "direction": "credit",
            "posting_date": "2026-01-07",
            "value_date": "2026-01-07",
            "bank_reference": "BNK-REF-1",
            "narrative": "SETTLEMENT SET-1",
        },
    }


def _cells(schema: FileSchema, values: dict[str, str] | None = None) -> tuple[str, ...]:
    source_values = _values()[schema.file_name] if values is None else values
    return tuple(source_values[field.name] for field in schema.fields)


def _order_cells(**overrides: str) -> tuple[str, ...]:
    values = dict(_values()[ORDERS.file_name])
    values.update(overrides)
    return _cells(ORDERS, values)


def _content_and_metadata(
    header: tuple[str, ...],
    cells: tuple[tuple[str, ...], ...],
) -> tuple[bytes, str]:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(header)
    for row in cells:
        writer.writerow(row)
    content = buffer.getvalue().encode("utf-8")
    return content, hashlib.sha256(content).hexdigest()


def _seed_ingestion_run(
    repository: IngestionRepository,
    file_specs: tuple[_FileSpec, ...],
    *,
    finalized: bool = True,
    configuration_payload: dict[str, object] | None = None,
) -> _SeededIngestion:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    payload = (
        copy.deepcopy(configuration_payload)
        if configuration_payload is not None
        else build_ingestion_configuration_payload()
    )
    rule_version_id = repository.insert_rule_configuration_version(
        version_label=f"ingestion-{uuid.uuid4()}",
        configuration_format_version=INGESTION_SCHEMA_VERSION,
        definition_payload=payload,
        provisional_label=INGESTION_SCHEMA_VERSION,
        declared_at=now,
    )
    files = []
    for spec in file_specs:
        header = spec.header if spec.header is not None else spec.schema.column_names
        cells = tuple(record.cells for record in spec.records)
        content, digest = _content_and_metadata(header, cells)
        category = (
            spec.schema.source_category.value
            if spec.source_category is None
            else spec.source_category
        )
        files.append(
            NewSourceFile(
                supplied_file_name=spec.schema.file_name,
                source_category=category,
                file_content=content,
                size_bytes=len(content),
                sha256=digest,
                extracted_header=header,
                records=tuple(
                    NewRawRecord(
                        record_ordinal=index + 1,
                        source_row_number=index + 2,
                        cells=record.cells,
                    )
                    for index, record in enumerate(spec.records)
                ),
            )
        )
    snapshot_id = repository.insert_snapshot(
        declared_at=now,
        supplied_reference="canonicalization-seed",
        period_context=None,
        files=tuple(files),
    )
    snapshot = repository.get_snapshot(snapshot_id)
    assert snapshot is not None
    run_id = repository.insert_run(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        started_at=now,
    )
    raw_record_ids_by_name: dict[str, tuple[uuid.UUID, ...]] = {}
    for spec, source_file in zip(file_specs, snapshot.files, strict=True):
        raw_record_ids_by_name[source_file.supplied_file_name] = tuple(
            record.record_id for record in source_file.records
        )
        repository.insert_file_validation(
            run_id=run_id,
            file_id=source_file.file_id,
            file_validation=FileValidationInput(outcome="passed"),
            record_validations=tuple(
                RecordValidationInput(
                    raw_record_id=record.record_id,
                    outcome=record_spec.outcome,
                )
                for record, record_spec in zip(source_file.records, spec.records, strict=True)
            ),
            recorded_at=now,
        )
    if finalized:
        repository.finalize_run(run_id=run_id, finalized_at=now)
    return _SeededIngestion(
        snapshot_id=snapshot_id,
        run_id=run_id,
        rule_version_id=rule_version_id,
        raw_record_ids_by_name=raw_record_ids_by_name,
    )


def _run_canonicalization(
    session_factory: sessionmaker[Session],
    ingestion_run_id: uuid.UUID,
    *,
    mapping_version_id: uuid.UUID | None = None,
):
    return CanonicalizeIngestionRunUseCase(
        session_factory=session_factory,
        clock=_Clock(),
    ).execute(
        CanonicalizeIngestionRunRequest(
            ingestion_run_id=ingestion_run_id,
            mapping_version_id=mapping_version_id,
        )
    )


def _write_directory(
    root: Path,
    values_by_file: dict[str, dict[str, str]],
) -> None:
    for schema in SOURCE_SCHEMAS:
        with (root / schema.file_name).open("w", encoding="utf-8", newline="") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(schema.column_names)
            values = values_by_file[schema.file_name]
            writer.writerow([values[field.name] for field in schema.fields])


def _swap_mapping_fields(
    payload: dict[str, object],
    *,
    file_name: str,
    first_source: str,
    second_source: str,
) -> None:
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    schema_entry = next(entry for entry in schemas if entry["file_name"] == file_name)
    fields = schema_entry["fields"]
    assert isinstance(fields, list)
    by_source = {entry["source_field"]: entry for entry in fields}
    first = by_source[first_source]
    second = by_source[second_source]
    first["target_field"], second["target_field"] = (
        second["target_field"],
        first["target_field"],
    )


def _valid_validation_ids_by_raw(
    repository: IngestionRepository,
    ingestion_run_id: uuid.UUID,
) -> dict[uuid.UUID, uuid.UUID]:
    return {
        result.raw_record_id: result.result_id
        for result in repository.list_validation_results(ingestion_run_id)
        if result.subject_kind == "record"
        and result.outcome == "valid"
        and result.raw_record_id is not None
    }


def test_full_canonicalization_from_real_ingestion_workflow(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    values = _values()
    values[PAYMENTS.file_name]["merchant_order_reference"] = "[UNAVAILABLE]"
    values[BANK_TRANSACTIONS.file_name]["value_date"] = "[UNAVAILABLE]"
    _write_directory(tmp_path, values)

    ingestion_result = IngestDirectoryUseCase(
        session_factory=session_factory,
        clock=_Clock(),
    ).execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_reference="canonicalization-e2e",
        )
    )

    result = _run_canonicalization(session_factory, ingestion_result.run_id)

    assert result.ingestion_run_id == ingestion_result.run_id
    assert result.run_status == "COMPLETED"
    assert result.finalized is True
    assert result.eligible_records == 5
    assert result.successful_records == 5
    assert result.failed_records == 0
    assert result.canonical_records == 5
    assert result.finalized_at is not None

    valid_validation_ids = _valid_validation_ids_by_raw(
        ingestion_repository, ingestion_result.run_id
    )
    with session_factory() as session:
        run = session.get(CanonicalizationRun, result.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "COMPLETED"
        assert run.finalized_at is not None
        assert run.ingestion_run_id == ingestion_result.run_id
        assert run.mapping_version_id == result.mapping_version_id

        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == result.canonicalization_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == result.canonicalization_run_id
            )
        ).all()
        order = session.scalar(select(CanonicalOrder))
        payment = session.scalar(select(CanonicalPaymentEvent))
        batch = session.scalar(select(CanonicalSettlementBatch))
        line = session.scalar(select(CanonicalSettlementLine))
        bank = session.scalar(select(CanonicalBankTransaction))

    assert len(outcomes) == 5
    assert len(roots) == 5
    assert {root.canonical_record_type for root in roots} == {
        "CanonicalOrder",
        "CanonicalPaymentEvent",
        "CanonicalSettlementBatch",
        "CanonicalSettlementLine",
        "CanonicalBankTransaction",
    }
    outcomes_by_source = {outcome.source_record_id: outcome for outcome in outcomes}
    assert set(outcomes_by_source) == set(valid_validation_ids)
    for source_record_id, validation_result_id in valid_validation_ids.items():
        outcome = outcomes_by_source[source_record_id]
        assert outcome.ingestion_validation_result_id == validation_result_id
        assert outcome.outcome == "CANONICALIZED"
        assert outcome.canonical_record_id is not None
        assert outcome.failure_stage is None
        assert outcome.failure_code is None
        assert outcome.failure_message is None
        assert outcome.failure_field_name is None
        assert outcome.failure_original_value is None

    roots_by_id = {root.canonical_record_id: root for root in roots}
    for outcome in outcomes:
        assert outcome.canonical_record_id is not None
        root = roots_by_id[outcome.canonical_record_id]
        assert root.source_record_id == outcome.source_record_id
        assert root.ingestion_validation_result_id == outcome.ingestion_validation_result_id
        assert root.canonicalization_run_id == result.canonicalization_run_id

    assert order is not None
    assert order.order_id == "ORD-1"
    assert order.order_reference == "NS-REF-1"
    assert order.order_amount == Decimal("100.00")
    assert order.currency == "EGP"

    assert payment is not None
    assert payment.payment_id == "PAY-1"
    assert payment.gateway_reference == "GW-1"
    assert payment.event_amount == Decimal("100.00")
    assert payment.merchant_order_reference is None
    assert payment.merchant_order_reference_available is False

    assert batch is not None
    assert batch.settlement_batch_id == "SET-1"
    assert batch.gross_amount == Decimal("100.20")
    assert batch.documented_fee_amount == Decimal("1.50")
    assert batch.documented_adjustment_amount == Decimal("-0.20")
    assert batch.unexplained_residual_amount == Decimal("0.10")
    assert batch.net_payout == Decimal("98.60")
    assert batch.line_detail_available is True

    assert line is not None
    assert line.settlement_line_id == "LINE-1"
    assert line.line_amount == Decimal("100.00")

    assert bank is not None
    assert bank.bank_transaction_id == "BNK-1"
    assert bank.posted_amount == Decimal("98.60")
    assert bank.value_date is None
    assert bank.value_date_available is False
    assert bank.bank_reference == "BNK-REF-1"
    assert bank.bank_reference_available is True
    assert bank.narrative == "SETTLEMENT SET-1"
    assert bank.narrative_available is True


def test_identical_business_content_creates_separate_canonical_records(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    identical_cells = _order_cells(order_id="ORD-SAME", order_reference="NS-REF-SAME")
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=identical_cells),
                    _RecordSpec(cells=identical_cells),
                ),
            ),
        ),
    )

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "COMPLETED"
    assert result.eligible_records == 2
    assert result.successful_records == 2
    assert result.failed_records == 0
    assert result.canonical_records == 2

    raw_record_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    assert len(raw_record_ids) == 2
    assert len(set(raw_record_ids)) == 2
    valid_ids = _valid_validation_ids_by_raw(ingestion_repository, seeded.run_id)

    with session_factory() as session:
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == result.canonicalization_run_id
            )
        ).all()
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == result.canonicalization_run_id
            )
        ).all()
        orders = session.scalars(select(CanonicalOrder)).all()

    assert len(roots) == 2
    assert len({root.canonical_record_id for root in roots}) == 2
    assert {root.source_record_id for root in roots} == set(raw_record_ids)
    for root in roots:
        assert root.canonicalization_run_id == result.canonicalization_run_id
        assert root.ingestion_validation_result_id == valid_ids[root.source_record_id]

    assert len(outcomes) == 2
    assert {outcome.source_record_id for outcome in outcomes} == set(raw_record_ids)
    assert {outcome.canonical_record_id for outcome in outcomes} == {
        root.canonical_record_id for root in roots
    }

    assert len(orders) == 2
    assert {order.order_id for order in orders} == {"ORD-SAME"}
    assert len({order.canonical_record_id for order in orders}) == 2
    assert {order.canonical_record_id for order in orders} == {
        root.canonical_record_id for root in roots
    }


def test_partial_success_keeps_successful_records_and_explicit_failure_outcome(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    malformed_cells = _order_cells()[:-1]
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-OK")),
                    _RecordSpec(cells=malformed_cells),
                ),
            ),
        ),
    )

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "PARTIALLY_COMPLETED"
    assert result.eligible_records == 2
    assert result.successful_records == 1
    assert result.failed_records == 1
    assert result.canonical_records == 1

    first_raw_id, second_raw_id = seeded.raw_record_ids_by_name[ORDERS.file_name]
    valid_ids = _valid_validation_ids_by_raw(ingestion_repository, seeded.run_id)
    with session_factory() as session:
        run = session.get(CanonicalizationRun, result.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "PARTIALLY_COMPLETED"
        assert run.finalized_at is not None
        outcomes = {
            outcome.source_record_id: outcome
            for outcome in session.scalars(
                select(TransformationOutcome).where(
                    TransformationOutcome.canonicalization_run_id == result.canonicalization_run_id
                )
            ).all()
        }
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == result.canonicalization_run_id
            )
        ).all()
        order = session.scalar(select(CanonicalOrder))

    assert set(outcomes) == {first_raw_id, second_raw_id}
    success = outcomes[first_raw_id]
    failure = outcomes[second_raw_id]
    assert success.outcome == "CANONICALIZED"
    assert success.canonical_record_id is not None
    assert success.ingestion_validation_result_id == valid_ids[first_raw_id]
    assert failure.outcome == "TRANSFORMATION_FAILED"
    assert failure.canonical_record_id is None
    assert failure.failure_stage == "parsing"
    assert failure.failure_code == FAILURE_CODE_INVALID_SOURCE_SHAPE
    assert failure.failure_message
    assert failure.ingestion_validation_result_id == valid_ids[second_raw_id]

    assert len(roots) == 1
    assert roots[0].source_record_id == first_raw_id
    assert roots[0].canonical_record_id == success.canonical_record_id
    assert order is not None
    assert order.order_id == "ORD-OK"


def test_all_record_transformation_failures_finalize_failed_without_canonical_records(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_amount="not-a-decimal")),
                    _RecordSpec(cells=_order_cells()[:-1]),
                ),
            ),
        ),
    )

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "FAILED"
    assert result.eligible_records == 2
    assert result.successful_records == 0
    assert result.failed_records == 2
    assert result.canonical_records == 0

    first_raw_id, second_raw_id = seeded.raw_record_ids_by_name[ORDERS.file_name]
    with session_factory() as session:
        run = session.get(CanonicalizationRun, result.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "FAILED"
        assert run.finalized_at is not None
        outcomes = {
            outcome.source_record_id: outcome
            for outcome in session.scalars(
                select(TransformationOutcome).where(
                    TransformationOutcome.canonicalization_run_id == result.canonicalization_run_id
                )
            ).all()
        }
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0
        assert session.scalar(select(func.count()).select_from(CanonicalOrder)) == 0

    assert set(outcomes) == {first_raw_id, second_raw_id}
    conversion = outcomes[first_raw_id]
    assert conversion.outcome == "TRANSFORMATION_FAILED"
    assert conversion.canonical_record_id is None
    assert conversion.failure_stage == "type_conversion"
    assert conversion.failure_code == "amount_invalid"
    assert "order_amount" in (conversion.failure_message or "")
    assert conversion.failure_field_name == "order_amount"
    assert conversion.failure_original_value == "not-a-decimal"

    parsing = outcomes[second_raw_id]
    assert parsing.outcome == "TRANSFORMATION_FAILED"
    assert parsing.canonical_record_id is None
    assert parsing.failure_stage == "parsing"
    assert parsing.failure_code == FAILURE_CODE_INVALID_SOURCE_SHAPE
    assert parsing.failure_field_name is None
    assert parsing.failure_original_value is None


def test_zero_eligible_records_finalize_completed_without_outcomes(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    rule_version_id = ingestion_repository.insert_rule_configuration_version(
        version_label=f"empty-{uuid.uuid4()}",
        configuration_format_version=INGESTION_SCHEMA_VERSION,
        definition_payload=build_ingestion_configuration_payload(),
        provisional_label=INGESTION_SCHEMA_VERSION,
        declared_at=now,
    )
    snapshot_id = ingestion_repository.insert_snapshot(
        declared_at=now,
        supplied_reference="empty-run",
        period_context=None,
        files=(),
    )
    run_id = ingestion_repository.insert_run(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        started_at=now,
    )
    ingestion_repository.finalize_run(run_id=run_id, finalized_at=now)

    result = _run_canonicalization(session_factory, run_id)

    assert result.run_status == "COMPLETED"
    assert result.eligible_records == 0
    assert result.successful_records == 0
    assert result.failed_records == 0
    assert result.canonical_records == 0
    with session_factory() as session:
        run = session.get(CanonicalizationRun, result.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "COMPLETED"
        assert run.finalized_at is not None
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 0
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0


def test_invalid_and_rejected_records_are_never_selected_or_given_outcomes(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-VALID"), outcome="valid"),
                    _RecordSpec(cells=_order_cells(order_id="ORD-INVALID"), outcome="invalid"),
                    _RecordSpec(cells=_order_cells(order_id="ORD-REJECTED"), outcome="rejected"),
                ),
            ),
        ),
    )

    result = _run_canonicalization(session_factory, seeded.run_id)

    valid_raw_id, invalid_raw_id, rejected_raw_id = seeded.raw_record_ids_by_name[ORDERS.file_name]
    assert result.run_status == "COMPLETED"
    assert result.eligible_records == 1
    assert result.successful_records == 1
    with session_factory() as session:
        outcomes = session.scalars(select(TransformationOutcome)).all()
        roots = session.scalars(select(CanonicalRecord)).all()
        order = session.scalar(select(CanonicalOrder))

    assert len(outcomes) == 1
    assert outcomes[0].source_record_id == valid_raw_id
    assert outcomes[0].source_record_id not in {invalid_raw_id, rejected_raw_id}
    assert len(roots) == 1
    assert roots[0].source_record_id == valid_raw_id
    assert order is not None
    assert order.order_id == "ORD-VALID"


def test_run_level_mapping_incompatibility_leaves_running_without_outcomes(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    payload = build_baseline_mapping_payload()
    _swap_mapping_fields(
        payload,
        file_name=ORDERS.file_name,
        first_source="order_amount",
        second_source="order_reference",
    )
    mapping_version_id = MappingConfigurationRepository(
        session_factory
    ).insert_mapping_configuration_version(
        version_label=f"incompatible-kind-mapping-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=payload,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=mapping_version_id,
        )

    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    with session_factory() as session:
        run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        assert run.mapping_version_id == mapping_version_id
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 0
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0


def test_file_level_source_schema_incompatibility_leaves_running_without_outcomes(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    reversed_header = tuple(reversed(ORDERS.column_names))
    reversed_cells = tuple(reversed(_order_cells()))
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (_RecordSpec(cells=reversed_cells),),
                header=reversed_header,
            ),
        ),
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    with session_factory() as session:
        run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 0
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0


def test_preflight_uses_explicit_ingestion_schema_version_from_configuration(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    payload = build_ingestion_configuration_payload()
    payload["ingestion_schema_version"] = "9.9.9-incompatible"
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
        configuration_payload=payload,
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    with session_factory() as session:
        run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 0


def test_run_level_technical_failure_preserves_prior_commits_and_unattempted_records(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-1")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-2")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-3")),
                ),
            ),
        ),
    )
    original_insert = CanonicalRecordRepository.insert_successful_record
    calls = 0

    def failing_insert(self, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("simulated persistence outage")
        return original_insert(self, **kwargs)

    monkeypatch.setattr(
        CanonicalRecordRepository,
        "insert_successful_record",
        failing_insert,
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    assert "simulated persistence outage" in str(error)
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    with session_factory() as session:
        run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        outcomes = session.scalars(select(TransformationOutcome)).all()
        roots = session.scalars(select(CanonicalRecord)).all()
        order = session.scalar(select(CanonicalOrder))

    assert len(outcomes) == 1
    assert outcomes[0].source_record_id == raw_ids[0]
    assert len(roots) == 1
    assert roots[0].source_record_id == raw_ids[0]
    assert order is not None
    assert order.order_id == "ORD-1"
    persisted_sources = {outcome.source_record_id for outcome in outcomes}
    assert raw_ids[1] not in persisted_sources
    assert raw_ids[2] not in persisted_sources


def test_finalization_failure_preserves_committed_outcomes_and_leaves_running(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )

    def failing_finalize(self, **kwargs):
        raise RuntimeError("simulated finalization outage")

    monkeypatch.setattr(
        CanonicalizationRepository,
        "finalize_run",
        failing_finalize,
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "finalization"
    assert error.canonicalization_run_id is not None
    with session_factory() as session:
        run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 1
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 1


def test_duplicate_execution_creates_new_run_and_preserves_previous_results(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )

    first = _run_canonicalization(session_factory, seeded.run_id)
    second = _run_canonicalization(session_factory, seeded.run_id)

    assert first.canonicalization_run_id != second.canonicalization_run_id
    assert first.run_status == "COMPLETED"
    assert second.run_status == "COMPLETED"
    assert first.mapping_version_id == second.mapping_version_id
    with session_factory() as session:
        runs = session.scalars(
            select(CanonicalizationRun).order_by(CanonicalizationRun.started_at)
        ).all()
        outcomes = session.scalars(select(TransformationOutcome)).all()
        roots = session.scalars(select(CanonicalRecord)).all()

    assert len(runs) == 2
    assert {run.canonicalization_run_id for run in runs} == {
        first.canonicalization_run_id,
        second.canonicalization_run_id,
    }
    assert all(run.run_status == "COMPLETED" for run in runs)
    assert len(outcomes) == 2
    assert len(roots) == 2
    assert len({outcome.outcome_id for outcome in outcomes}) == 2
    assert len({root.canonical_record_id for root in roots}) == 2
    assert {outcome.canonicalization_run_id for outcome in outcomes} == {
        first.canonicalization_run_id,
        second.canonicalization_run_id,
    }
    assert {root.canonicalization_run_id for root in roots} == {
        first.canonicalization_run_id,
        second.canonicalization_run_id,
    }


def test_mapping_version_exact_historical_resolution_and_immutability(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    reassigned_payload = build_baseline_mapping_payload()
    _swap_mapping_fields(
        reassigned_payload,
        file_name=ORDERS.file_name,
        first_source="order_id",
        second_source="order_reference",
    )
    reassigned_mapping_id = mapping_repository.insert_mapping_configuration_version(
        version_label=f"reassigned-order-mapping-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=reassigned_payload,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    first = _run_canonicalization(
        session_factory,
        seeded.run_id,
        mapping_version_id=baseline.mapping_version_id,
    )
    second = _run_canonicalization(
        session_factory,
        seeded.run_id,
        mapping_version_id=reassigned_mapping_id,
    )

    assert first.mapping_version_id == baseline.mapping_version_id
    assert second.mapping_version_id == reassigned_mapping_id
    assert first.mapping_version_id != second.mapping_version_id
    with session_factory() as session:
        first_root = session.scalar(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == first.canonicalization_run_id
            )
        )
        second_root = session.scalar(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == second.canonicalization_run_id
            )
        )
        assert first_root is not None and second_root is not None
        first_order = session.get(CanonicalOrder, first_root.canonical_record_id)
        second_order = session.get(CanonicalOrder, second_root.canonical_record_id)

    assert first_order is not None and first_order.order_id == "ORD-1"
    assert first_order.order_reference == "NS-REF-1"
    assert second_order is not None and second_order.order_id == "NS-REF-1"
    assert second_order.order_reference == "ORD-1"

    historical = mapping_repository.get_mapping_configuration_version(baseline.mapping_version_id)
    assert historical is not None
    assert historical.definition_payload == build_baseline_mapping_payload()
    with pytest.raises(MappingConfigurationConflictError):
        mapping_repository.insert_mapping_configuration_version(
            version_label=baseline.version_label,
            configuration_format_version="1",
            definition_payload=reassigned_payload,
            declared_at=datetime(2026, 1, 1, tzinfo=UTC),
        )


def test_run_creation_rejects_missing_or_open_ingestion_run_and_missing_mapping(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
        finalized=False,
    )

    with pytest.raises(CanonicalizationExecutionError) as open_error:
        _run_canonicalization(session_factory, seeded.run_id)
    assert open_error.value.stage == "run_creation"

    with pytest.raises(CanonicalizationExecutionError) as missing_run_error:
        _run_canonicalization(session_factory, uuid.uuid4())
    assert missing_run_error.value.stage == "run_creation"

    with pytest.raises(CanonicalizationExecutionError) as missing_mapping_error:
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=uuid.uuid4(),
        )
    assert missing_mapping_error.value.stage == "mapping_resolution"

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(CanonicalizationRun)) == 0


def test_tampered_mapping_integrity_rejects_canonicalization_without_run(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE mapping_configuration_version "
                "SET definition_sha256 = :digest "
                "WHERE mapping_version_id = :version_id"
            ),
            {"digest": "0" * 64, "version_id": baseline.mapping_version_id},
        )
        session.commit()

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=baseline.mapping_version_id,
        )
    assert exc_info.value.stage == "mapping_resolution"
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(CanonicalizationRun)) == 0


def test_finalization_requires_complete_coverage_and_is_terminal(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-1")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-2")),
                ),
            ),
        ),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    run_repository = CanonicalizationRepository(session_factory)
    record_repository = CanonicalRecordRepository(session_factory)
    clock = _Clock()
    run = run_repository.create_run(
        ingestion_run_id=seeded.run_id,
        mapping_version_id=baseline.mapping_version_id,
        started_at=clock(),
    )
    eligible = run_repository.list_eligible_records(seeded.run_id)
    assert len(eligible) == 2
    engine = CanonicalTransformationEngine(baseline)
    first = engine.transform(record_result_from_eligible(eligible[0]))
    root, detail, success_outcome = build_success_bundle(
        canonicalization_run_id=run.canonicalization_run_id,
        eligible=eligible[0],
        result=first,
        recorded_at=clock(),
    )
    record_repository.insert_successful_record(
        canonical_record=root,
        details=[detail],
        outcome=success_outcome,
    )

    with pytest.raises(CanonicalizationFinalizationError):
        run_repository.finalize_run(
            canonicalization_run_id=run.canonicalization_run_id,
            finalized_at=clock(),
        )
    still_running = run_repository.get_run(run.canonicalization_run_id)
    assert still_running is not None
    assert still_running.run_status == "RUNNING"
    assert still_running.finalized_at is None

    second = engine.transform(record_result_from_eligible(eligible[1]))
    root2, detail2, success_outcome2 = build_success_bundle(
        canonicalization_run_id=run.canonicalization_run_id,
        eligible=eligible[1],
        result=second,
        recorded_at=clock(),
    )
    record_repository.insert_successful_record(
        canonical_record=root2,
        details=[detail2],
        outcome=success_outcome2,
    )
    finalization = run_repository.finalize_run(
        canonicalization_run_id=run.canonicalization_run_id,
        finalized_at=clock(),
    )

    assert finalization.run_status == "COMPLETED"
    assert finalization.eligible_records == 2
    assert finalization.successful_records == 2
    assert finalization.failed_records == 0
    assert finalization.canonical_records == 2
    with pytest.raises(CanonicalizationFinalizationError):
        run_repository.finalize_run(
            canonicalization_run_id=run.canonicalization_run_id,
            finalized_at=clock(),
        )


def test_successful_record_transaction_rolls_back_root_and_detail_on_outcome_conflict(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    run_repository = CanonicalizationRepository(session_factory)
    record_repository = CanonicalRecordRepository(session_factory)
    clock = _Clock()
    run = run_repository.create_run(
        ingestion_run_id=seeded.run_id,
        mapping_version_id=baseline.mapping_version_id,
        started_at=clock(),
    )
    eligible = run_repository.list_eligible_records(seeded.run_id)[0]

    failure_outcome = TransformationOutcome(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=run.canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        outcome="TRANSFORMATION_FAILED",
        canonical_record_id=None,
        failure_stage="parsing",
        failure_code="invalid_source_shape",
        failure_message="source record shape is invalid",
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=clock(),
    )
    run_repository.insert_failed_outcome(outcome=failure_outcome)

    transformation = CanonicalTransformationEngine(baseline).transform(
        record_result_from_eligible(eligible)
    )
    root, detail, outcome = build_success_bundle(
        canonicalization_run_id=run.canonicalization_run_id,
        eligible=eligible,
        result=transformation,
        recorded_at=clock(),
    )
    with pytest.raises(IntegrityError):
        record_repository.insert_successful_record(
            canonical_record=root,
            details=[detail],
            outcome=outcome,
        )

    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0
        assert session.scalar(select(func.count()).select_from(CanonicalOrder)) == 0
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 1
        stored_outcome = session.scalar(select(TransformationOutcome))
        assert stored_outcome is not None
        assert stored_outcome.outcome == "TRANSFORMATION_FAILED"


def test_failed_outcome_persistence_is_atomic_and_rejects_duplicates(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    run_repository = CanonicalizationRepository(session_factory)
    clock = _Clock()
    run = run_repository.create_run(
        ingestion_run_id=seeded.run_id,
        mapping_version_id=baseline.mapping_version_id,
        started_at=clock(),
    )
    eligible = run_repository.list_eligible_records(seeded.run_id)[0]

    invalid_outcome = TransformationOutcome(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=run.canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        outcome="TRANSFORMATION_FAILED",
        canonical_record_id=uuid.uuid4(),
        failure_stage="parsing",
        failure_code="invalid_source_shape",
        failure_message="bad shape",
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=clock(),
    )
    with pytest.raises(TransformationOutcomeIntegrityError):
        run_repository.insert_failed_outcome(outcome=invalid_outcome)
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 0

    first = TransformationOutcome(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=run.canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        outcome="TRANSFORMATION_FAILED",
        canonical_record_id=None,
        failure_stage="type_conversion",
        failure_code="amount_invalid",
        failure_message="invalid amount",
        failure_field_name="order_amount",
        failure_original_value="bad",
        recorded_at=clock(),
    )
    run_repository.insert_failed_outcome(outcome=first)

    duplicate = TransformationOutcome(
        outcome_id=uuid.uuid4(),
        canonicalization_run_id=run.canonicalization_run_id,
        source_record_id=eligible.raw_record_id,
        ingestion_validation_result_id=eligible.validation_result_id,
        outcome="TRANSFORMATION_FAILED",
        canonical_record_id=None,
        failure_stage="parsing",
        failure_code="invalid_source_shape",
        failure_message="duplicate outcome",
        failure_field_name=None,
        failure_original_value=None,
        recorded_at=clock(),
    )
    with pytest.raises(IntegrityError):
        run_repository.insert_failed_outcome(outcome=duplicate)

    with session_factory() as session:
        outcomes = session.scalars(select(TransformationOutcome)).all()
        assert len(outcomes) == 1
        assert outcomes[0].outcome_id == first.outcome_id
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0


def test_mapping_repository_verified_read_rejects_tampered_row(
    session_factory: sessionmaker[Session],
) -> None:
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    with session_factory() as session:
        row = session.get(MappingConfigurationVersion, baseline.mapping_version_id)
        assert row is not None
        row.definition_sha256 = "a" * 64
        session.commit()
        tampered_row = session.get(MappingConfigurationVersion, baseline.mapping_version_id)

    assert tampered_row is not None
    with pytest.raises(MappingIntegrityError):
        verify_mapping_configuration_row(tampered_row)


def _extract_uuid(output: str, label: str) -> uuid.UUID:
    match = re.search(rf"{re.escape(label)}: ([0-9a-f-]+)", output)
    assert match is not None, output
    return uuid.UUID(match.group(1))


def _raw_file_snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {
        path.name: (
            path.stat().st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in sorted(root.iterdir())
        if path.is_file()
    }


def _cli_app(session_factory: sessionmaker[Session]):
    return build_app(session_factory_provider=lambda: session_factory)


def _generate_synthetic_dataset(tmp_path: Path, scenario: str):
    dataset = build_dataset(
        GenerationConfig(
            scenario=scenario,
            seed=7,
            order_count=4,
            start_date=date(2026, 1, 5),
        )
    )
    written = write_dataset(dataset, tmp_path / scenario)
    return dataset, written.raw_files[0].parent


def test_canonicalize_cli_runs_end_to_end_on_normal_synthetic_dataset(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    _, raw_dir = _generate_synthetic_dataset(tmp_path, "normal")
    before = _raw_file_snapshot(raw_dir)
    app = _cli_app(session_factory)
    runner = CliRunner()

    ingestion_result = runner.invoke(
        app,
        [
            "ingest",
            str(raw_dir),
            "--snapshot-reference",
            "e2e-normal",
        ],
    )
    assert ingestion_result.exit_code == 0, ingestion_result.output
    ingestion_run_id = _extract_uuid(ingestion_result.output, "Run ID")

    canonicalization_result = runner.invoke(
        app,
        ["canonicalize", "--ingestion-run-id", str(ingestion_run_id)],
    )

    assert canonicalization_result.exit_code == 0, canonicalization_result.output
    output = canonicalization_result.output
    canonicalization_run_id = _extract_uuid(output, "Canonicalization run ID")
    assert _extract_uuid(output, "Ingestion run ID") == ingestion_run_id
    mapping_version_id = _extract_uuid(output, "Mapping version ID")
    assert "Canonicalization run finalized" in output
    assert "Final status: COMPLETED" in output
    assert "Eligible records: 20" in output
    assert "Successfully canonicalized: 20" in output
    assert "Transformation failures: 0" in output
    assert "Canonical records persisted: 20" in output
    assert _raw_file_snapshot(raw_dir) == before

    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    assert mapping_version_id == baseline.mapping_version_id

    ingestion_repository = IngestionRepository(session_factory)
    valid_validation_ids = _valid_validation_ids_by_raw(
        ingestion_repository,
        ingestion_run_id,
    )
    assert len(valid_validation_ids) == 20

    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        assert run.ingestion_run_id == ingestion_run_id
        assert run.mapping_version_id == mapping_version_id
        assert run.run_status == "COMPLETED"
        assert run.finalized_at is not None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == canonicalization_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == canonicalization_run_id
            )
        ).all()
        detail_counts = {
            model.__name__: session.scalar(select(func.count()).select_from(model))
            for model in (
                CanonicalOrder,
                CanonicalPaymentEvent,
                CanonicalSettlementBatch,
                CanonicalSettlementLine,
                CanonicalBankTransaction,
            )
        }

    assert len(outcomes) == 20
    assert len(roots) == 20
    assert detail_counts == {
        "CanonicalOrder": 4,
        "CanonicalPaymentEvent": 4,
        "CanonicalSettlementBatch": 4,
        "CanonicalSettlementLine": 4,
        "CanonicalBankTransaction": 4,
    }
    assert {root.canonical_record_type for root in roots} == {
        "CanonicalOrder",
        "CanonicalPaymentEvent",
        "CanonicalSettlementBatch",
        "CanonicalSettlementLine",
        "CanonicalBankTransaction",
    }
    roots_by_id = {root.canonical_record_id: root for root in roots}
    assert {outcome.source_record_id for outcome in outcomes} == set(valid_validation_ids)
    for outcome in outcomes:
        assert outcome.outcome == "CANONICALIZED"
        assert outcome.canonical_record_id is not None
        assert outcome.failure_stage is None
        assert outcome.failure_code is None
        assert outcome.failure_message is None
        assert (
            outcome.ingestion_validation_result_id == valid_validation_ids[outcome.source_record_id]
        )
        root = roots_by_id[outcome.canonical_record_id]
        assert root.canonicalization_run_id == canonicalization_run_id
        assert root.source_record_id == outcome.source_record_id
        assert root.ingestion_validation_result_id == outcome.ingestion_validation_result_id


def test_canonicalize_cli_excludes_invalid_records_from_invalid_input_synthetic_dataset(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
) -> None:
    _, raw_dir = _generate_synthetic_dataset(tmp_path, "invalid_input")
    before = _raw_file_snapshot(raw_dir)
    app = _cli_app(session_factory)
    runner = CliRunner()

    ingestion_result = runner.invoke(
        app,
        [
            "ingest",
            str(raw_dir),
            "--snapshot-reference",
            "e2e-invalid-input",
        ],
    )
    assert ingestion_result.exit_code == 0, ingestion_result.output
    ingestion_run_id = _extract_uuid(ingestion_result.output, "Run ID")
    assert "Records: 25 preserved" in ingestion_result.output
    assert "valid: 20, invalid: 5, rejected: 0" in ingestion_result.output

    canonicalization_result = runner.invoke(
        app,
        ["canonicalize", "--ingestion-run-id", str(ingestion_run_id)],
    )

    assert canonicalization_result.exit_code == 0, canonicalization_result.output
    output = canonicalization_result.output
    canonicalization_run_id = _extract_uuid(output, "Canonicalization run ID")
    assert "Final status: COMPLETED" in output
    assert "Eligible records: 20" in output
    assert "Successfully canonicalized: 20" in output
    assert "Transformation failures: 0" in output
    assert "Canonical records persisted: 20" in output
    assert _raw_file_snapshot(raw_dir) == before

    ingestion_repository = IngestionRepository(session_factory)
    results = ingestion_repository.list_validation_results(ingestion_run_id)
    record_results = [result for result in results if result.subject_kind == "record"]
    valid_ids = {
        result.raw_record_id: result.result_id
        for result in record_results
        if result.outcome == "valid" and result.raw_record_id is not None
    }
    invalid_ids = {
        result.raw_record_id
        for result in record_results
        if result.outcome == "invalid" and result.raw_record_id is not None
    }
    assert len(record_results) == 25
    assert len(valid_ids) == 20
    assert len(invalid_ids) == 5
    assert set(valid_ids).isdisjoint(invalid_ids)

    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        assert run.ingestion_run_id == ingestion_run_id
        assert run.run_status == "COMPLETED"
        assert run.finalized_at is not None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == canonicalization_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == canonicalization_run_id
            )
        ).all()

    assert {outcome.source_record_id for outcome in outcomes} == set(valid_ids)
    assert {root.source_record_id for root in roots} == set(valid_ids)
    assert {outcome.source_record_id for outcome in outcomes}.isdisjoint(invalid_ids)
    assert all(outcome.outcome == "CANONICALIZED" for outcome in outcomes)
    assert all(outcome.canonical_record_id is not None for outcome in outcomes)
    assert all(
        outcome.ingestion_validation_result_id == valid_ids[outcome.source_record_id]
        for outcome in outcomes
    )


def test_canonicalize_cli_selects_explicit_historical_mapping_version(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    reassigned_payload = build_baseline_mapping_payload()
    _swap_mapping_fields(
        reassigned_payload,
        file_name=ORDERS.file_name,
        first_source="order_id",
        second_source="order_reference",
    )
    explicit_mapping_id = mapping_repository.insert_mapping_configuration_version(
        version_label=f"cli-reassigned-order-mapping-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=reassigned_payload,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    runner = CliRunner()

    result = runner.invoke(
        _cli_app(session_factory),
        [
            "canonicalize",
            "--ingestion-run-id",
            str(seeded.run_id),
            "--mapping-version-id",
            str(explicit_mapping_id),
        ],
    )

    assert result.exit_code == 0, result.output
    assert _extract_uuid(result.output, "Mapping version ID") == explicit_mapping_id
    assert "Final status: COMPLETED" in result.output
    canonicalization_run_id = _extract_uuid(
        result.output,
        "Canonicalization run ID",
    )
    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        assert run.mapping_version_id == explicit_mapping_id
        assert run.mapping_version_id != baseline.mapping_version_id
        root = session.scalar(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == canonicalization_run_id
            )
        )
        assert root is not None
        order = session.get(CanonicalOrder, root.canonical_record_id)

    assert order is not None
    assert order.order_id == "NS-REF-1"
    assert order.order_reference == "ORD-1"
    historical = mapping_repository.get_mapping_configuration_version(baseline.mapping_version_id)
    assert historical is not None
    assert historical.definition_payload == build_baseline_mapping_payload()


def test_canonicalize_cli_partial_success_exits_zero_and_reports_counts(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-OK")),
                    _RecordSpec(cells=_order_cells()[:-1]),
                ),
            ),
        ),
    )

    result = CliRunner().invoke(
        _cli_app(session_factory),
        ["canonicalize", "--ingestion-run-id", str(seeded.run_id)],
    )

    assert result.exit_code == 0, result.output
    assert "Canonicalization run finalized" in result.output
    assert "Final status: PARTIALLY_COMPLETED" in result.output
    assert "Eligible records: 2" in result.output
    assert "Successfully canonicalized: 1" in result.output
    assert "Transformation failures: 1" in result.output
    assert "Canonical records persisted: 1" in result.output
    canonicalization_run_id = _extract_uuid(
        result.output,
        "Canonicalization run ID",
    )
    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        assert run.run_status == "PARTIALLY_COMPLETED"
        assert run.finalized_at is not None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == canonicalization_run_id
            )
        ).all()
        assert sorted(outcome.outcome for outcome in outcomes) == [
            "CANONICALIZED",
            "TRANSFORMATION_FAILED",
        ]
        assert session.scalar(select(func.count()).select_from(CanonicalOrder)) == 1


def test_canonicalize_cli_rejects_missing_and_nonfinalized_ingestion_runs(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    open_seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
        finalized=False,
    )
    app = _cli_app(session_factory)
    runner = CliRunner()

    open_result = runner.invoke(
        app,
        ["canonicalize", "--ingestion-run-id", str(open_seeded.run_id)],
    )
    missing_result = runner.invoke(
        app,
        ["canonicalize", "--ingestion-run-id", str(uuid.uuid4())],
    )

    assert open_result.exit_code == 2
    assert "Canonicalization failed [run_creation]" in open_result.output
    assert "not finalized" in open_result.output
    assert "Canonicalization run ID: not created" in open_result.output
    assert missing_result.exit_code == 2
    assert "Canonicalization failed [run_creation]" in missing_result.output
    assert "ingestion run not found" in missing_result.output
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(CanonicalizationRun)) == 0


def test_canonicalize_cli_reports_run_level_preflight_failure_with_exit_one(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    reversed_header = tuple(reversed(ORDERS.column_names))
    reversed_cells = tuple(reversed(_order_cells()))
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (_RecordSpec(cells=reversed_cells),),
                header=reversed_header,
            ),
        ),
    )

    result = CliRunner().invoke(
        _cli_app(session_factory),
        ["canonicalize", "--ingestion-run-id", str(seeded.run_id)],
    )

    assert result.exit_code == 1
    assert "Canonicalization failed [preflight]" in result.output
    assert "Execution state: RUNNING (not finalized)" in result.output
    assert "Traceback" not in result.output
    canonicalization_run_id = _extract_uuid(
        result.output,
        "Canonicalization run ID",
    )
    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        assert session.scalar(select(func.count()).select_from(TransformationOutcome)) == 0
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 0
