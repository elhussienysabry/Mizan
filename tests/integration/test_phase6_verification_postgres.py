"""Phase 6 operational verification for ingestion and canonicalization workflows.

These PostgreSQL integration tests cover repeated execution, partial record
failure, run-level/preflight failure, interruption boundaries, lineage and
immutability invariants, and duplicate preservation. They use only the
isolated test database and never modify source CSV files.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import io
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import event, func, select, text
from sqlalchemy.orm import Session, sessionmaker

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
from mizan.infrastructure.database.models.ingestion import (
    InputSnapshot,
    ProcessingRun,
    RawSourceRecord,
    RuleConfigurationVersion,
    SourceFile,
    TechnicalCondition,
    ValidationResult,
)
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationRepository,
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
)
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion.schemas import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    INGESTION_SCHEMA_VERSION,
    ORDERS,
    PAYMENTS,
    FileSchema,
)
from mizan.infrastructure.persistence import (
    build_ingestion_configuration_payload,
)
from mizan.infrastructure.persistence.mapping_configuration import (
    BaselineMappingResolver,
)
from mizan.infrastructure.processing import (
    MAPPING_CONFIGURATION_FORMAT_VERSION,
    MappingDefinitionError,
    build_baseline_mapping_payload,
    mapping_definition_sha256,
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

DETAIL_MODELS = (
    CanonicalOrder,
    CanonicalPaymentEvent,
    CanonicalSettlementBatch,
    CanonicalSettlementLine,
    CanonicalBankTransaction,
)
DETAIL_BY_TYPE = {model.__name__: model for model in DETAIL_MODELS}


class _Clock:
    """Deterministic increasing UTC clock for workflow timestamps."""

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


def _payment_cells(**overrides: str) -> tuple[str, ...]:
    values = dict(_values()[PAYMENTS.file_name])
    values.update(overrides)
    return _cells(PAYMENTS, values)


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
        version_label=f"phase6-ingestion-{uuid.uuid4()}",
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
        supplied_reference="phase6-seed",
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


def _run_ingestion(
    session_factory: sessionmaker[Session],
    source_directory: Path,
    *,
    snapshot_reference: str | None = None,
):
    return IngestDirectoryUseCase(
        session_factory=session_factory,
        clock=_Clock(),
    ).execute(
        IngestDirectoryRequest(
            source_directory=source_directory,
            snapshot_reference=snapshot_reference,
        )
    )


def _raw_file_snapshot(root: Path) -> dict[str, tuple[int, str]]:
    return {
        path.name: (
            path.stat().st_mtime_ns,
            hashlib.sha256(path.read_bytes()).hexdigest(),
        )
        for path in sorted(root.iterdir())
        if path.is_file()
    }


def _row_signature(row: Any, model: type[Any]) -> str:
    return repr(tuple(getattr(row, column.name) for column in model.__table__.columns))


def _snapshot_rows(session: Session, model: type[Any], *criteria: Any) -> tuple[str, ...]:
    rows = session.scalars(select(model).where(*criteria)).all()
    return tuple(sorted(_row_signature(row, model) for row in rows))


def _ingestion_evidence_snapshot(
    session_factory: sessionmaker[Session],
    ingestion_run_id: uuid.UUID,
) -> dict[str, tuple[str, ...]]:
    """Capture primitive immutable ingestion evidence for exact before/after comparison."""
    with session_factory() as session:
        run = session.get(ProcessingRun, ingestion_run_id)
        assert run is not None
        snapshot = session.get(InputSnapshot, run.snapshot_id)
        configuration = session.get(RuleConfigurationVersion, run.rule_version_id)
        assert snapshot is not None
        assert configuration is not None
        return {
            "snapshot": _snapshot_rows(
                session, InputSnapshot, InputSnapshot.snapshot_id == snapshot.snapshot_id
            ),
            "configuration": _snapshot_rows(
                session,
                RuleConfigurationVersion,
                RuleConfigurationVersion.rule_version_id == configuration.rule_version_id,
            ),
            "files": _snapshot_rows(
                session, SourceFile, SourceFile.snapshot_id == snapshot.snapshot_id
            ),
            "raw_records": _snapshot_rows(
                session,
                RawSourceRecord,
                RawSourceRecord.snapshot_id == snapshot.snapshot_id,
            ),
            "validations": _snapshot_rows(
                session, ValidationResult, ValidationResult.run_id == ingestion_run_id
            ),
            "conditions": _snapshot_rows(
                session,
                TechnicalCondition,
                TechnicalCondition.run_id == ingestion_run_id,
            ),
        }


def _file_cells(schema: FileSchema, **overrides: str) -> tuple[str, ...]:
    values = dict(_values()[schema.file_name])
    values.update(overrides)
    return _cells(schema, values)


def _evidence_state(
    repository: IngestionRepository,
    ingestion_run_id: uuid.UUID,
) -> dict[str, Any]:
    run = repository.get_run(ingestion_run_id)
    assert run is not None
    return {
        "run": run,
        "snapshot": repository.get_snapshot(run.snapshot_id),
        "configuration": repository.get_rule_configuration_version(run.rule_version_id),
        "validations": repository.list_validation_results(ingestion_run_id),
        "conditions": repository.list_technical_conditions(ingestion_run_id),
    }


def _canonical_state(
    session_factory: sessionmaker[Session],
    canonicalization_run_id: uuid.UUID,
) -> dict[str, Any]:
    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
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
        root_ids = {root.canonical_record_id for root in roots}
        detail_rows: list[tuple[str, tuple[Any, ...]]] = []
        if root_ids:
            for model in DETAIL_MODELS:
                rows = session.scalars(
                    select(model).where(model.canonical_record_id.in_(root_ids))
                ).all()
                for row in rows:
                    detail_rows.append(
                        (
                            model.__name__,
                            tuple(getattr(row, column.name) for column in model.__table__.columns),
                        )
                    )
    return {
        "run": (
            run.canonicalization_run_id,
            run.ingestion_run_id,
            run.mapping_version_id,
            run.started_at,
            run.run_status,
            run.finalized_at,
        ),
        "outcomes": tuple(
            sorted(
                (
                    outcome.outcome_id,
                    outcome.canonicalization_run_id,
                    outcome.source_record_id,
                    outcome.ingestion_validation_result_id,
                    outcome.outcome,
                    outcome.canonical_record_id,
                    outcome.failure_stage,
                    outcome.failure_code,
                    outcome.failure_message,
                    outcome.failure_field_name,
                    outcome.failure_original_value,
                    outcome.recorded_at,
                )
                for outcome in outcomes
            )
        ),
        "roots": tuple(
            sorted(
                (
                    root.canonical_record_id,
                    root.canonicalization_run_id,
                    root.source_record_id,
                    root.ingestion_validation_result_id,
                    root.canonical_record_type,
                )
                for root in roots
            )
        ),
        "details": tuple(sorted(detail_rows, key=repr)),
    }


def _business_signature(
    session_factory: sessionmaker[Session],
    canonicalization_run_id: uuid.UUID,
) -> tuple[tuple[tuple[str, tuple[Any, ...]], ...], tuple[tuple[str | None, ...], ...]]:
    with session_factory() as session:
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == canonicalization_run_id
            )
        ).all()
        root_ids = {root.canonical_record_id for root in roots}
        details: list[tuple[str, tuple[Any, ...]]] = []
        if root_ids:
            for model in DETAIL_MODELS:
                rows = session.scalars(
                    select(model).where(model.canonical_record_id.in_(root_ids))
                ).all()
                for row in rows:
                    values = tuple(
                        getattr(row, column.name)
                        for column in model.__table__.columns
                        if column.name not in {"canonical_record_id", "canonical_record_type"}
                    )
                    details.append((model.__name__, values))
        failures = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == canonicalization_run_id,
                TransformationOutcome.outcome == "TRANSFORMATION_FAILED",
            )
        ).all()
        failure_signature = tuple(
            sorted(
                (
                    failure.failure_stage,
                    failure.failure_code,
                    failure.failure_message,
                    failure.failure_field_name,
                    failure.failure_original_value,
                )
                for failure in failures
            )
        )
    return tuple(sorted(details, key=repr)), failure_signature


def _assert_finalized_run_invariants(
    session_factory: sessionmaker[Session],
    *,
    ingestion_run_id: uuid.UUID,
    canonicalization_run_id: uuid.UUID,
    expected_status: str | None = None,
) -> dict[str, int]:
    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        assert run.ingestion_run_id == ingestion_run_id
        assert run.finalized_at is not None
        ingestion_run = session.get(ProcessingRun, ingestion_run_id)
        assert ingestion_run is not None
        assert ingestion_run.run_status == "finalized"
        assert ingestion_run.finalized_at is not None

        validations = session.scalars(
            select(ValidationResult).where(ValidationResult.run_id == ingestion_run_id)
        ).all()
        validation_by_id = {validation.result_id: validation for validation in validations}
        valid_by_raw = {
            validation.raw_record_id: validation
            for validation in validations
            if validation.subject_kind == "record"
            and validation.outcome == "valid"
            and validation.raw_record_id is not None
        }
        excluded_raw_ids = {
            validation.raw_record_id
            for validation in validations
            if validation.subject_kind == "record"
            and validation.outcome in {"invalid", "rejected"}
            and validation.raw_record_id is not None
        }
        assert set(valid_by_raw).isdisjoint(excluded_raw_ids)

        raw_records = {
            record.record_id: record
            for record in session.scalars(
                select(RawSourceRecord).where(
                    RawSourceRecord.snapshot_id == ingestion_run.snapshot_id
                )
            ).all()
        }
        assert set(valid_by_raw) <= set(raw_records)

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
        root_ids = {root.canonical_record_id for root in roots}
        detail_rows: dict[str, dict[uuid.UUID, Any]] = {}
        if root_ids:
            for model in DETAIL_MODELS:
                rows = session.scalars(
                    select(model).where(model.canonical_record_id.in_(root_ids))
                ).all()
                detail_rows[model.__name__] = {row.canonical_record_id: row for row in rows}
        else:
            detail_rows = {model.__name__: {} for model in DETAIL_MODELS}

        assert len(roots) == len(root_ids)
        assert len(outcomes) == len({outcome.source_record_id for outcome in outcomes})
        assert {outcome.source_record_id for outcome in outcomes} == set(valid_by_raw)
        assert {outcome.source_record_id for outcome in outcomes}.isdisjoint(excluded_raw_ids)

        successful_outcomes: list[TransformationOutcome] = []
        failed_outcomes: list[TransformationOutcome] = []
        for outcome in outcomes:
            validation = validation_by_id.get(outcome.ingestion_validation_result_id)
            assert validation is not None
            assert validation.run_id == ingestion_run_id
            assert validation.snapshot_id == ingestion_run.snapshot_id
            assert validation.subject_kind == "record"
            assert validation.outcome == "valid"
            assert validation.raw_record_id == outcome.source_record_id
            assert valid_by_raw[outcome.source_record_id].result_id == (
                outcome.ingestion_validation_result_id
            )
            raw = raw_records[outcome.source_record_id]
            assert raw.snapshot_id == ingestion_run.snapshot_id
            if outcome.outcome == "CANONICALIZED":
                assert outcome.canonical_record_id is not None
                assert (
                    outcome.failure_stage,
                    outcome.failure_code,
                    outcome.failure_message,
                    outcome.failure_field_name,
                    outcome.failure_original_value,
                ) == (None, None, None, None, None)
                successful_outcomes.append(outcome)
            else:
                assert outcome.outcome == "TRANSFORMATION_FAILED"
                assert outcome.canonical_record_id is None
                assert outcome.failure_stage in {
                    "parsing",
                    "type_conversion",
                    "field_mapping",
                    "canonical_model_construction",
                }
                assert outcome.failure_code
                assert outcome.failure_message
                failed_outcomes.append(outcome)

        roots_by_id = {root.canonical_record_id: root for root in roots}
        successful_root_ids = {
            outcome.canonical_record_id
            for outcome in successful_outcomes
            if outcome.canonical_record_id is not None
        }
        assert set(roots_by_id) == successful_root_ids
        assert len(successful_root_ids) == len(successful_outcomes)
        failed_root_sources = {
            root.source_record_id
            for root in roots
            if root.source_record_id in {outcome.source_record_id for outcome in failed_outcomes}
        }
        assert failed_root_sources == set()

        for root in roots:
            assert root.canonical_record_type in DETAIL_BY_TYPE
            assert root.source_record_id in valid_by_raw
            assert root.ingestion_validation_result_id == (
                valid_by_raw[root.source_record_id].result_id
            )
            matching_details = []
            for detail_type, rows_by_id in detail_rows.items():
                if root.canonical_record_id in rows_by_id:
                    if detail_type == root.canonical_record_type:
                        matching_details.append(rows_by_id[root.canonical_record_id])
                    else:
                        raise AssertionError("root has a mismatched typed detail")
            assert len(matching_details) == 1
            assert matching_details[0].canonical_record_type == root.canonical_record_type
            matching_outcomes = [
                outcome
                for outcome in successful_outcomes
                if outcome.canonical_record_id == root.canonical_record_id
            ]
            assert len(matching_outcomes) == 1
            outcome = matching_outcomes[0]
            assert outcome.canonicalization_run_id == canonicalization_run_id
            assert outcome.source_record_id == root.source_record_id
            assert outcome.ingestion_validation_result_id == root.ingestion_validation_result_id

        total_details = sum(len(rows) for rows in detail_rows.values())
        assert total_details == len(roots)

        eligible_count = len(valid_by_raw)
        success_count = len(successful_outcomes)
        failure_count = len(failed_outcomes)
        assert success_count + failure_count == eligible_count
        if eligible_count == 0 or failure_count == 0:
            expected = "COMPLETED"
        elif success_count > 0:
            expected = "PARTIALLY_COMPLETED"
        else:
            expected = "FAILED"
        if expected_status is not None:
            assert run.run_status == expected_status
        assert run.run_status == expected
        return {
            "eligible": eligible_count,
            "successful": success_count,
            "failed": failure_count,
            "roots": len(roots),
            "outcomes": len(outcomes),
        }


@contextmanager
def _fail_flush_when(
    predicate: Callable[[Any], bool],
    message: str = "simulated persistence failure",
) -> Iterator[None]:
    def before_flush(session: Session, flush_context: Any, instances: Any) -> None:
        for obj in list(session.new) + list(session.dirty):
            if predicate(obj):
                raise RuntimeError(message)

    event.listen(Session, "before_flush", before_flush)
    try:
        yield
    finally:
        event.remove(Session, "before_flush", before_flush)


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


def _synthetic_raw_directory(tmp_path: Path, scenario: str, *, order_count: int = 4) -> Path:
    dataset = build_dataset(
        GenerationConfig(
            scenario=scenario,
            seed=7,
            order_count=order_count,
            start_date=date(2026, 1, 5),
        )
    )
    written = write_dataset(dataset, tmp_path / scenario)
    return written.raw_files[0].parent


def test_repeated_ingestion_and_canonicalization_preserve_prior_runs_and_business_values(
    session_factory: sessionmaker[Session],
    tmp_path: Path,
) -> None:
    raw_directory = _synthetic_raw_directory(tmp_path, "normal", order_count=4)
    source_files_before = _raw_file_snapshot(raw_directory)

    first_ingestion = _run_ingestion(
        session_factory,
        raw_directory,
        snapshot_reference="phase6-repeat-1",
    )
    first_ingestion_evidence = _ingestion_evidence_snapshot(session_factory, first_ingestion.run_id)
    assert _raw_file_snapshot(raw_directory) == source_files_before

    second_ingestion = _run_ingestion(
        session_factory,
        raw_directory,
        snapshot_reference="phase6-repeat-2",
    )
    assert first_ingestion.run_id != second_ingestion.run_id
    assert first_ingestion.snapshot_id != second_ingestion.snapshot_id
    assert first_ingestion.run_status == "finalized"
    assert second_ingestion.run_status == "finalized"
    assert _raw_file_snapshot(raw_directory) == source_files_before
    assert (
        _ingestion_evidence_snapshot(session_factory, first_ingestion.run_id)
        == first_ingestion_evidence
    )
    second_ingestion_evidence = _ingestion_evidence_snapshot(
        session_factory, second_ingestion.run_id
    )

    first = _run_canonicalization(session_factory, first_ingestion.run_id)
    assert first.run_status == "COMPLETED"
    first_state = _canonical_state(session_factory, first.canonicalization_run_id)
    first_signature = _business_signature(session_factory, first.canonicalization_run_id)
    assert (
        _ingestion_evidence_snapshot(session_factory, first_ingestion.run_id)
        == first_ingestion_evidence
    )
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=first_ingestion.run_id,
        canonicalization_run_id=first.canonicalization_run_id,
        expected_status="COMPLETED",
    )

    second = _run_canonicalization(session_factory, first_ingestion.run_id)
    assert second.canonicalization_run_id != first.canonicalization_run_id
    assert second.mapping_version_id == first.mapping_version_id
    assert second.run_status == "COMPLETED"
    assert _canonical_state(session_factory, first.canonicalization_run_id) == first_state
    assert _business_signature(session_factory, second.canonicalization_run_id) == first_signature
    second_state = _canonical_state(session_factory, second.canonicalization_run_id)
    assert second_state != first_state
    assert (
        _ingestion_evidence_snapshot(session_factory, first_ingestion.run_id)
        == first_ingestion_evidence
    )
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=first_ingestion.run_id,
        canonicalization_run_id=second.canonicalization_run_id,
        expected_status="COMPLETED",
    )

    third = _run_canonicalization(session_factory, second_ingestion.run_id)
    assert third.canonicalization_run_id not in {
        first.canonicalization_run_id,
        second.canonicalization_run_id,
    }
    assert third.mapping_version_id == first.mapping_version_id
    assert third.run_status == "COMPLETED"
    assert _business_signature(session_factory, third.canonicalization_run_id) == first_signature
    assert _canonical_state(session_factory, first.canonicalization_run_id) == first_state
    assert _canonical_state(session_factory, second.canonicalization_run_id) == second_state
    assert (
        _ingestion_evidence_snapshot(session_factory, second_ingestion.run_id)
        == second_ingestion_evidence
    )
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=second_ingestion.run_id,
        canonicalization_run_id=third.canonicalization_run_id,
        expected_status="COMPLETED",
    )

    mapping_repository = MappingConfigurationRepository(session_factory)
    equivalent_payload = copy.deepcopy(build_baseline_mapping_payload())
    equivalent_mapping_id = mapping_repository.insert_mapping_configuration_version(
        version_label=f"phase6-equivalent-mapping-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=equivalent_payload,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    fourth = _run_canonicalization(
        session_factory,
        first_ingestion.run_id,
        mapping_version_id=equivalent_mapping_id,
    )
    assert fourth.mapping_version_id == equivalent_mapping_id
    assert fourth.mapping_version_id != first.mapping_version_id
    assert fourth.run_status == "COMPLETED"
    assert _business_signature(session_factory, fourth.canonicalization_run_id) == first_signature
    assert _canonical_state(session_factory, first.canonicalization_run_id) == first_state
    assert _canonical_state(session_factory, second.canonicalization_run_id) == second_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=first_ingestion.run_id,
        canonicalization_run_id=fourth.canonicalization_run_id,
        expected_status="COMPLETED",
    )

    resolved_baseline = mapping_repository.get_mapping_configuration_version(
        first.mapping_version_id
    )
    resolved_equivalent = mapping_repository.get_mapping_configuration_version(
        equivalent_mapping_id
    )
    assert resolved_baseline is not None
    assert resolved_equivalent is not None
    assert resolved_baseline.definition_payload == build_baseline_mapping_payload()
    assert resolved_equivalent.definition_payload == build_baseline_mapping_payload()
    assert (
        _ingestion_evidence_snapshot(session_factory, first_ingestion.run_id)
        == first_ingestion_evidence
    )
    assert _raw_file_snapshot(raw_directory) == source_files_before


def test_partial_failure_across_all_source_types_preserves_successes_and_failure_lineage(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(_file_cells(ORDERS, order_id="ORD-OK")),
                    _RecordSpec(_file_cells(ORDERS, order_id="ORD-BAD-AMOUNT", order_amount="bad")),
                    _RecordSpec(_file_cells(ORDERS, order_id="ORD-INVALID"), outcome="invalid"),
                ),
            ),
            _FileSpec(
                PAYMENTS,
                (
                    _RecordSpec(_file_cells(PAYMENTS, payment_id="PAY-OK")),
                    _RecordSpec(
                        _file_cells(PAYMENTS, payment_id="PAY-BAD-AMOUNT", event_amount="bad")
                    ),
                    _RecordSpec(
                        _file_cells(PAYMENTS, payment_id="PAY-REJECTED"), outcome="rejected"
                    ),
                ),
            ),
            _FileSpec(
                GATEWAY_SETTLEMENTS,
                (
                    _RecordSpec(_file_cells(GATEWAY_SETTLEMENTS, settlement_batch_id="SET-OK")),
                    _RecordSpec(
                        _file_cells(
                            GATEWAY_SETTLEMENTS,
                            settlement_batch_id="SET-BAD-SHAPE",
                        )[:-1]
                    ),
                ),
            ),
            _FileSpec(
                GATEWAY_SETTLEMENT_LINES,
                (
                    _RecordSpec(
                        _file_cells(GATEWAY_SETTLEMENT_LINES, settlement_line_id="LINE-OK")
                    ),
                    _RecordSpec(
                        _file_cells(
                            GATEWAY_SETTLEMENT_LINES,
                            settlement_line_id="LINE-BAD-TYPE",
                            line_type="bogus",
                        )
                    ),
                ),
            ),
            _FileSpec(
                BANK_TRANSACTIONS,
                (
                    _RecordSpec(_file_cells(BANK_TRANSACTIONS, bank_transaction_id="BNK-OK")),
                    _RecordSpec(
                        _file_cells(
                            BANK_TRANSACTIONS,
                            bank_transaction_id="BNK-BAD-DATE",
                            posting_date="not-a-date",
                        )
                    ),
                ),
            ),
        ),
    )

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "PARTIALLY_COMPLETED"
    assert result.eligible_records == 10
    assert result.successful_records == 5
    assert result.failed_records == 5
    assert result.canonical_records == 5
    counts = _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=result.canonicalization_run_id,
        expected_status="PARTIALLY_COMPLETED",
    )
    assert counts == {"eligible": 10, "successful": 5, "failed": 5, "roots": 5, "outcomes": 10}

    raw_ids_by_file = seeded.raw_record_ids_by_name
    order_valid, order_failed, order_invalid = raw_ids_by_file[ORDERS.file_name]
    payment_valid, payment_failed, payment_rejected = raw_ids_by_file[PAYMENTS.file_name]
    settlement_valid, settlement_failed = raw_ids_by_file[GATEWAY_SETTLEMENTS.file_name]
    line_valid, line_failed = raw_ids_by_file[GATEWAY_SETTLEMENT_LINES.file_name]
    bank_valid, bank_failed = raw_ids_by_file[BANK_TRANSACTIONS.file_name]

    with session_factory() as session:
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
        root_types = {root.canonical_record_type for root in roots}
        detail_counts = {
            model.__name__: session.scalar(
                select(func.count())
                .select_from(model)
                .where(model.canonical_record_id.in_({root.canonical_record_id for root in roots}))
            )
            for model in DETAIL_MODELS
        }

    assert root_types == set(DETAIL_BY_TYPE)
    assert all(detail_counts[model.__name__] == 1 for model in DETAIL_MODELS)
    assert order_invalid not in outcomes
    assert payment_rejected not in outcomes
    valid_sources = {
        order_valid,
        payment_valid,
        settlement_valid,
        line_valid,
        bank_valid,
    }
    failed_sources = {order_failed, payment_failed, settlement_failed, line_failed, bank_failed}
    assert {
        source for source, outcome in outcomes.items() if outcome.outcome == "CANONICALIZED"
    } == (valid_sources)
    assert {
        source for source, outcome in outcomes.items() if outcome.outcome != "CANONICALIZED"
    } == (failed_sources)
    for source in valid_sources:
        assert outcomes[source].canonical_record_id is not None
        assert outcomes[source].failure_code is None
    for source in failed_sources:
        outcome = outcomes[source]
        assert outcome.outcome == "TRANSFORMATION_FAILED"
        assert outcome.canonical_record_id is None
        assert outcome.failure_stage in {"parsing", "type_conversion"}
        assert outcome.failure_code
        assert outcome.failure_message

    assert outcomes[order_failed].failure_original_value == "bad"
    assert outcomes[order_failed].failure_field_name == "order_amount"
    assert outcomes[payment_failed].failure_original_value == "bad"
    assert outcomes[payment_failed].failure_field_name == "event_amount"
    assert outcomes[settlement_failed].failure_stage == "parsing"
    assert outcomes[settlement_failed].failure_code == FAILURE_CODE_INVALID_SOURCE_SHAPE
    assert outcomes[line_failed].failure_original_value == "bogus"
    assert outcomes[line_failed].failure_field_name == "line_type"
    assert outcomes[bank_failed].failure_original_value == "not-a-date"
    assert outcomes[bank_failed].failure_field_name == "posting_date"


def test_invalid_stored_mapping_definition_is_rejected_without_creating_run(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    baseline = _run_canonicalization(session_factory, seeded.run_id)
    baseline_state = _canonical_state(session_factory, baseline.canonicalization_run_id)
    evidence_before = _ingestion_evidence_snapshot(session_factory, seeded.run_id)

    invalid_payload = copy.deepcopy(build_baseline_mapping_payload())
    source_schemas = invalid_payload["source_schemas"]
    assert isinstance(source_schemas, list)
    invalid_payload["source_schemas"] = source_schemas[:-1]
    with session_factory() as session:
        mapping_row = session.get(MappingConfigurationVersion, baseline.mapping_version_id)
        assert mapping_row is not None
        mapping_row.definition_payload = invalid_payload
        mapping_row.definition_sha256 = mapping_definition_sha256(invalid_payload)
        session.commit()

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=baseline.mapping_version_id,
        )
    assert exc_info.value.stage == "mapping_resolution"
    assert exc_info.value.canonicalization_run_id is None
    with session_factory() as session:
        runs = session.scalars(select(CanonicalizationRun)).all()
        assert [run.canonicalization_run_id for run in runs] == [baseline.canonicalization_run_id]
    assert _canonical_state(session_factory, baseline.canonicalization_run_id) == baseline_state
    assert _ingestion_evidence_snapshot(session_factory, seeded.run_id) == evidence_before


def test_mapping_hash_mismatch_is_rejected_without_creating_run(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    baseline = _run_canonicalization(session_factory, seeded.run_id)
    baseline_state = _canonical_state(session_factory, baseline.canonicalization_run_id)
    evidence_before = _ingestion_evidence_snapshot(session_factory, seeded.run_id)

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
    assert exc_info.value.canonicalization_run_id is None
    with session_factory() as session:
        runs = session.scalars(select(CanonicalizationRun)).all()
        assert [run.canonicalization_run_id for run in runs] == [baseline.canonicalization_run_id]
    assert _canonical_state(session_factory, baseline.canonicalization_run_id) == baseline_state
    assert _ingestion_evidence_snapshot(session_factory, seeded.run_id) == evidence_before


def test_mapping_contract_incompatibility_leaves_new_run_unfinalized_and_preserves_prior_run(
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
    baseline = _run_canonicalization(session_factory, seeded.run_id)
    baseline_state = _canonical_state(session_factory, baseline.canonicalization_run_id)

    incompatible_payload = copy.deepcopy(build_baseline_mapping_payload())
    _swap_mapping_fields(
        incompatible_payload,
        file_name=ORDERS.file_name,
        first_source="order_amount",
        second_source="order_reference",
    )
    incompatible_mapping_id = MappingConfigurationRepository(
        session_factory
    ).insert_mapping_configuration_version(
        version_label=f"phase6-incompatible-mapping-{uuid.uuid4()}",
        configuration_format_version="1",
        definition_payload=incompatible_payload,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=incompatible_mapping_id,
        )
    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    assert error.canonicalization_run_id != baseline.canonicalization_run_id

    with session_factory() as session:
        failed_run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert failed_run is not None
        assert failed_run.run_status == "RUNNING"
        assert failed_run.finalized_at is None
        assert failed_run.mapping_version_id == incompatible_mapping_id
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == error.canonicalization_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == error.canonicalization_run_id
            )
        ).all()
    assert outcomes == []
    assert roots == []
    assert _canonical_state(session_factory, baseline.canonicalization_run_id) == baseline_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=baseline.canonicalization_run_id,
        expected_status="COMPLETED",
    )


def test_file_header_mismatch_preflight_leaves_new_run_unfinalized_and_preserves_prior_run(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    valid_seed = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    baseline = _run_canonicalization(session_factory, valid_seed.run_id)
    baseline_state = _canonical_state(session_factory, baseline.canonicalization_run_id)

    reversed_header = tuple(reversed(ORDERS.column_names))
    reversed_cells = tuple(reversed(_order_cells()))
    mismatched_seed = _seed_ingestion_run(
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
        _run_canonicalization(session_factory, mismatched_seed.run_id)
    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    with session_factory() as session:
        run = session.get(CanonicalizationRun, error.canonicalization_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        assert (
            session.scalar(
                select(func.count())
                .select_from(TransformationOutcome)
                .where(
                    TransformationOutcome.canonicalization_run_id == error.canonicalization_run_id
                )
            )
            == 0
        )
        assert (
            session.scalar(
                select(func.count())
                .select_from(CanonicalRecord)
                .where(CanonicalRecord.canonicalization_run_id == error.canonicalization_run_id)
            )
            == 0
        )
    assert _canonical_state(session_factory, baseline.canonicalization_run_id) == baseline_state


@pytest.mark.parametrize("category", [None, "Payment Transactions"])
def test_file_source_category_preflight_failure_leaves_run_unfinalized_without_outcomes(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
    category: str | None,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    with session_factory() as session:
        session.execute(
            text(
                "UPDATE source_file SET source_category = :category "
                "WHERE snapshot_id = :snapshot_id AND supplied_file_name = :file_name"
            ),
            {
                "category": category,
                "snapshot_id": seeded.snapshot_id,
                "file_name": ORDERS.file_name,
            },
        )
        session.commit()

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
    assert _canonical_state(session_factory, error.canonicalization_run_id)["outcomes"] == ()
    assert _canonical_state(session_factory, error.canonicalization_run_id)["roots"] == ()


def test_successful_record_persistence_failure_is_atomic_and_retry_creates_new_run(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-3")),
                ),
            ),
        ),
    )
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    evidence_before = _ingestion_evidence_snapshot(session_factory, seeded.run_id)

    with _fail_flush_when(
        lambda obj: (
            isinstance(obj, TransformationOutcome)
            and obj.source_record_id == raw_ids[1]
            and obj.outcome == "CANONICALIZED"
        ),
        "simulated successful-record outcome persistence failure",
    ):
        with pytest.raises(CanonicalizationExecutionError) as exc_info:
            _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    interrupted_run_id = error.canonicalization_run_id
    with session_factory() as session:
        run = session.get(CanonicalizationRun, interrupted_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        detail_count = session.scalar(select(func.count()).select_from(CanonicalOrder))
    assert [outcome.source_record_id for outcome in outcomes] == [raw_ids[0]]
    assert [root.source_record_id for root in roots] == [raw_ids[0]]
    assert outcomes[0].canonical_record_id == roots[0].canonical_record_id
    assert detail_count == 1
    for unattempted in raw_ids[1:]:
        assert unattempted not in {outcome.source_record_id for outcome in outcomes}
        assert unattempted not in {root.source_record_id for root in roots}
    assert _ingestion_evidence_snapshot(session_factory, seeded.run_id) == evidence_before
    interrupted_state = _canonical_state(session_factory, interrupted_run_id)

    retry = _run_canonicalization(session_factory, seeded.run_id)
    assert retry.canonicalization_run_id != interrupted_run_id
    assert retry.run_status == "COMPLETED"
    assert retry.canonical_records == 3
    assert _canonical_state(session_factory, interrupted_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=retry.canonicalization_run_id,
        expected_status="COMPLETED",
    )
    with session_factory() as session:
        interrupted_outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        interrupted_root = session.scalar(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == interrupted_run_id
            )
        )
    assert len(interrupted_outcomes) == 1
    assert interrupted_root is not None
    assert _ingestion_evidence_snapshot(session_factory, seeded.run_id) == evidence_before


def test_failed_outcome_persistence_failure_rolls_back_and_retry_creates_new_run(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-FAIL", order_amount="bad")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-LATER")),
                ),
            ),
        ),
    )
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    evidence_before = _ingestion_evidence_snapshot(session_factory, seeded.run_id)

    with _fail_flush_when(
        lambda obj: (
            isinstance(obj, TransformationOutcome)
            and obj.source_record_id == raw_ids[1]
            and obj.outcome == "TRANSFORMATION_FAILED"
        ),
        "simulated failed-outcome persistence failure",
    ):
        with pytest.raises(CanonicalizationExecutionError) as exc_info:
            _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    interrupted_run_id = error.canonicalization_run_id
    with session_factory() as session:
        run = session.get(CanonicalizationRun, interrupted_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        order = session.get(CanonicalOrder, roots[0].canonical_record_id) if roots else None
    assert [outcome.source_record_id for outcome in outcomes] == [raw_ids[0]]
    assert outcomes[0].outcome == "CANONICALIZED"
    assert [root.source_record_id for root in roots] == [raw_ids[0]]
    assert order is not None
    assert order.order_id == "ORD-OK"
    assert {raw_ids[1], raw_ids[2]}.isdisjoint({outcome.source_record_id for outcome in outcomes})
    interrupted_state = _canonical_state(session_factory, interrupted_run_id)

    retry = _run_canonicalization(session_factory, seeded.run_id)
    assert retry.canonicalization_run_id != interrupted_run_id
    assert retry.run_status == "PARTIALLY_COMPLETED"
    assert retry.successful_records == 2
    assert retry.failed_records == 1
    assert _canonical_state(session_factory, interrupted_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=retry.canonicalization_run_id,
        expected_status="PARTIALLY_COMPLETED",
    )
    assert _ingestion_evidence_snapshot(session_factory, seeded.run_id) == evidence_before


def test_interruption_between_records_preserves_prior_commits_and_retry_creates_new_run(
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
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    original_transform = CanonicalTransformationEngine.transform
    calls = 0

    def failing_transform(self, record):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("simulated interruption between records")
        return original_transform(self, record)

    monkeypatch.setattr(CanonicalTransformationEngine, "transform", failing_transform)

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)
    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    interrupted_run_id = error.canonicalization_run_id

    with session_factory() as session:
        run = session.get(CanonicalizationRun, interrupted_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == interrupted_run_id
            )
        ).all()
    assert [outcome.source_record_id for outcome in outcomes] == [raw_ids[0]]
    assert [root.source_record_id for root in roots] == [raw_ids[0]]
    interrupted_state = _canonical_state(session_factory, interrupted_run_id)

    monkeypatch.setattr(CanonicalTransformationEngine, "transform", original_transform)
    retry = _run_canonicalization(session_factory, seeded.run_id)
    assert retry.canonicalization_run_id != interrupted_run_id
    assert retry.run_status == "COMPLETED"
    assert retry.canonical_records == 3
    assert _canonical_state(session_factory, interrupted_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=retry.canonicalization_run_id,
        expected_status="COMPLETED",
    )


def test_finalization_failure_rolls_back_run_state_and_retry_creates_new_run(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-FAIL", order_amount="bad")),
                ),
            ),
        ),
    )
    evidence_before = _ingestion_evidence_snapshot(session_factory, seeded.run_id)

    with _fail_flush_when(
        lambda obj: isinstance(obj, CanonicalizationRun) and obj.run_status != "RUNNING",
        "simulated finalization failure",
    ):
        with pytest.raises(CanonicalizationExecutionError) as exc_info:
            _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "finalization"
    assert error.canonicalization_run_id is not None
    interrupted_run_id = error.canonicalization_run_id
    with session_factory() as session:
        run = session.get(CanonicalizationRun, interrupted_run_id)
        assert run is not None
        assert run.run_status == "RUNNING"
        assert run.finalized_at is None
        outcomes = session.scalars(
            select(TransformationOutcome).where(
                TransformationOutcome.canonicalization_run_id == interrupted_run_id
            )
        ).all()
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == interrupted_run_id
            )
        ).all()
    assert len(outcomes) == 2
    assert len(roots) == 1
    assert {outcome.outcome for outcome in outcomes} == {"CANONICALIZED", "TRANSFORMATION_FAILED"}
    interrupted_state = _canonical_state(session_factory, interrupted_run_id)

    retry = _run_canonicalization(session_factory, seeded.run_id)
    assert retry.canonicalization_run_id != interrupted_run_id
    assert retry.run_status == "PARTIALLY_COMPLETED"
    assert retry.successful_records == 1
    assert retry.failed_records == 1
    assert _canonical_state(session_factory, interrupted_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=retry.canonicalization_run_id,
        expected_status="PARTIALLY_COMPLETED",
    )
    assert _ingestion_evidence_snapshot(session_factory, seeded.run_id) == evidence_before


def test_duplicate_source_records_are_preserved_as_independent_canonical_lineage(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    duplicate_order = _order_cells(order_id="ORD-DUP")
    duplicate_payment = _payment_cells(payment_id="PAY-DUP")
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=duplicate_order),
                    _RecordSpec(cells=duplicate_order),
                ),
            ),
            _FileSpec(
                PAYMENTS,
                (
                    _RecordSpec(cells=duplicate_payment),
                    _RecordSpec(cells=duplicate_payment),
                ),
            ),
        ),
    )
    order_raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    payment_raw_ids = seeded.raw_record_ids_by_name[PAYMENTS.file_name]
    assert len(set(order_raw_ids)) == 2
    assert len(set(payment_raw_ids)) == 2

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "COMPLETED"
    assert result.eligible_records == 4
    assert result.successful_records == 4
    assert result.canonical_records == 4
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=result.canonicalization_run_id,
        expected_status="COMPLETED",
    )
    with session_factory() as session:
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
        orders = session.scalars(select(CanonicalOrder)).all()
        payments = session.scalars(select(CanonicalPaymentEvent)).all()
    assert len(outcomes) == 4
    assert len({outcome.outcome_id for outcome in outcomes}) == 4
    assert {outcome.source_record_id for outcome in outcomes} == {
        *order_raw_ids,
        *payment_raw_ids,
    }
    assert len(roots) == 4
    assert len({root.canonical_record_id for root in roots}) == 4
    assert {root.source_record_id for root in roots} == {*order_raw_ids, *payment_raw_ids}
    assert len({outcome.canonical_record_id for outcome in outcomes}) == 4
    assert len(orders) == 2
    assert len({order.canonical_record_id for order in orders}) == 2
    assert {order.order_id for order in orders} == {"ORD-DUP"}
    assert len(payments) == 2
    assert len({payment.canonical_record_id for payment in payments}) == 2
    assert {payment.payment_id for payment in payments} == {"PAY-DUP"}
    assert len({root.ingestion_validation_result_id for root in roots}) == 4
    assert {root.canonical_record_id for root in roots} == {
        outcome.canonical_record_id for outcome in outcomes
    }


def _outcomes_for_run(
    session_factory: sessionmaker[Session],
    canonicalization_run_id: uuid.UUID,
) -> tuple[TransformationOutcome, ...]:
    with session_factory() as session:
        return tuple(
            session.scalars(
                select(TransformationOutcome).where(
                    TransformationOutcome.canonicalization_run_id == canonicalization_run_id
                )
            ).all()
        )


def _canonicalization_run_row(
    session_factory: sessionmaker[Session],
    canonicalization_run_id: uuid.UUID,
) -> CanonicalizationRun:
    with session_factory() as session:
        run = session.get(CanonicalizationRun, canonicalization_run_id)
        assert run is not None
        return run


def _canonical_counts(session_factory: sessionmaker[Session]) -> dict[str, int]:
    with session_factory() as session:
        return {
            "outcomes": session.scalar(select(func.count()).select_from(TransformationOutcome))
            or 0,
            "roots": session.scalar(select(func.count()).select_from(CanonicalRecord)) or 0,
            "orders": session.scalar(select(func.count()).select_from(CanonicalOrder)) or 0,
        }


# ---------------------------------------------------------------------------
# A. Repeated execution verification
# ---------------------------------------------------------------------------


def test_repeated_ingestion_creates_new_runs_and_preserves_prior_evidence(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    directory = _synthetic_raw_directory(tmp_path, "normal", order_count=3)
    files_before = _raw_file_snapshot(directory)

    first = _run_ingestion(session_factory, directory, snapshot_reference="phase6-repeat")
    first_evidence = _evidence_state(ingestion_repository, first.run_id)

    second = _run_ingestion(session_factory, directory, snapshot_reference="phase6-repeat")

    assert first.run_id != second.run_id
    assert first.snapshot_id != second.snapshot_id
    assert first.run_status == "finalized"
    assert second.run_status == "finalized"
    assert first.finalized is True
    assert second.finalized is True
    assert second.raw_records_preserved == first.raw_records_preserved
    assert second.valid_records == first.valid_records
    assert second.invalid_records == first.invalid_records
    assert second.rejected_records == first.rejected_records

    # The first run and its evidence are identical before and after the repeat.
    assert _evidence_state(ingestion_repository, first.run_id) == first_evidence

    # The raw source files on disk are never modified by ingestion.
    assert _raw_file_snapshot(directory) == files_before

    # Each run preserves the same source bytes under its own snapshot identity.
    first_snapshot = ingestion_repository.get_snapshot(first.snapshot_id)
    second_snapshot = ingestion_repository.get_snapshot(second.snapshot_id)
    assert first_snapshot is not None
    assert second_snapshot is not None
    assert [file.sha256 for file in first_snapshot.files] == [
        file.sha256 for file in second_snapshot.files
    ]
    assert [file.file_content for file in first_snapshot.files] == [
        file.file_content for file in second_snapshot.files
    ]


def test_reprocessing_one_finalized_ingestion_run_does_not_overwrite_prior_results(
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
            _FileSpec(PAYMENTS, (_RecordSpec(cells=_payment_cells()),)),
        ),
    )

    first = _run_canonicalization(session_factory, seeded.run_id)
    first_state = _canonical_state(session_factory, first.canonicalization_run_id)
    first_counts = _canonical_counts(session_factory)

    second = _run_canonicalization(session_factory, seeded.run_id)

    assert first.canonicalization_run_id != second.canonicalization_run_id
    assert first.run_status == second.run_status == "COMPLETED"
    assert _canonical_state(session_factory, first.canonicalization_run_id) == first_state

    repository = CanonicalizationRepository(session_factory)
    runs = repository.list_runs_for_ingestion_run(seeded.run_id)
    assert {run.canonicalization_run_id for run in runs} == {
        first.canonicalization_run_id,
        second.canonicalization_run_id,
    }

    # Both runs are stored side by side; nothing was replaced.
    second_counts = _canonical_counts(session_factory)
    assert second_counts["outcomes"] == first_counts["outcomes"] * 2
    assert second_counts["roots"] == first_counts["roots"] * 2
    assert second_counts["orders"] == first_counts["orders"] * 2


def test_equivalent_mapping_versions_yield_equivalent_values_in_distinct_runs(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-2", order_amount="250.75")),
                ),
            ),
            _FileSpec(PAYMENTS, (_RecordSpec(cells=_payment_cells()),)),
        ),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    equivalent_version_id = mapping_repository.insert_mapping_configuration_version(
        version_label=f"phase6-equivalent-mapping-{uuid.uuid4()}",
        configuration_format_version=MAPPING_CONFIGURATION_FORMAT_VERSION,
        definition_payload=build_baseline_mapping_payload(),
        declared_at=datetime(2026, 2, 1, tzinfo=UTC),
    )
    assert equivalent_version_id != baseline.mapping_version_id

    first = _run_canonicalization(
        session_factory,
        seeded.run_id,
        mapping_version_id=baseline.mapping_version_id,
    )
    second = _run_canonicalization(
        session_factory,
        seeded.run_id,
        mapping_version_id=equivalent_version_id,
    )

    assert first.canonicalization_run_id != second.canonicalization_run_id
    assert first.mapping_version_id == baseline.mapping_version_id
    assert second.mapping_version_id == equivalent_version_id
    assert first.run_status == second.run_status == "COMPLETED"
    assert _business_signature(session_factory, first.canonicalization_run_id) == (
        _business_signature(session_factory, second.canonicalization_run_id)
    )

    # Every run states its own mapping version, so both stay traceable.
    first_row = _canonicalization_run_row(session_factory, first.canonicalization_run_id)
    second_row = _canonicalization_run_row(session_factory, second.canonicalization_run_id)
    assert first_row.mapping_version_id == baseline.mapping_version_id
    assert second_row.mapping_version_id == equivalent_version_id

    repository = CanonicalizationRepository(session_factory)
    versions = {
        run.canonicalization_run_id: run.mapping_version_id
        for run in repository.list_runs_for_ingestion_run(seeded.run_id)
    }
    assert versions == {
        first.canonicalization_run_id: baseline.mapping_version_id,
        second.canonicalization_run_id: equivalent_version_id,
    }


# ---------------------------------------------------------------------------
# B. Partial transformation failure verification
# ---------------------------------------------------------------------------


def test_partial_transformation_failure_keeps_successes_and_explicit_failures(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-2", order_amount="not-a-number")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-3")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-4"), outcome="invalid"),
                ),
            ),
            _FileSpec(
                PAYMENTS,
                (
                    _RecordSpec(cells=_payment_cells(payment_id="PAY-1")),
                    _RecordSpec(cells=_payment_cells(payment_id="PAY-2", event_amount="bad")),
                ),
            ),
        ),
    )

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "PARTIALLY_COMPLETED"
    assert result.finalized is True
    assert result.finalized_at is not None
    assert result.eligible_records == 5
    assert result.successful_records == 3
    assert result.failed_records == 2
    assert result.canonical_records == 3

    counts = _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=result.canonicalization_run_id,
        expected_status="PARTIALLY_COMPLETED",
    )
    assert counts == {
        "eligible": 5,
        "successful": 3,
        "failed": 2,
        "roots": 3,
        "outcomes": 5,
    }

    outcomes = _outcomes_for_run(session_factory, result.canonicalization_run_id)
    failed = [outcome for outcome in outcomes if outcome.outcome == "TRANSFORMATION_FAILED"]
    successful = [outcome for outcome in outcomes if outcome.outcome == "CANONICALIZED"]
    assert len(failed) == 2
    assert len(successful) == 3
    for outcome in failed:
        assert outcome.canonical_record_id is None
        assert outcome.failure_stage is not None
        assert outcome.failure_code is not None
        assert outcome.failure_message is not None
        assert outcome.failure_field_name is not None
        assert outcome.failure_original_value is not None
        assert outcome.source_record_id is not None
        assert outcome.ingestion_validation_result_id is not None

    # The canonical records belong only to the successful source records.
    failed_sources = {outcome.source_record_id for outcome in failed}
    successful_sources = {outcome.source_record_id for outcome in successful}
    assert failed_sources.isdisjoint(successful_sources)
    assert set(seeded.raw_record_ids_by_name[ORDERS.file_name][3:4]).isdisjoint(
        {outcome.source_record_id for outcome in outcomes}
    )
    with session_factory() as session:
        roots = session.scalars(
            select(CanonicalRecord).where(
                CanonicalRecord.canonicalization_run_id == result.canonicalization_run_id
            )
        ).all()
    assert {root.source_record_id for root in roots} == successful_sources

    # Failure details keep the original source value for traceability.
    original_values = {outcome.failure_original_value for outcome in failed}
    assert "not-a-number" in original_values
    assert "bad" in original_values


# ---------------------------------------------------------------------------
# C. Run-level failure verification
# ---------------------------------------------------------------------------


def _invalid_mapping_payload() -> dict[str, object]:
    payload = build_baseline_mapping_payload()
    schemas = payload["source_schemas"]
    assert isinstance(schemas, list)
    orders_schema = next(entry for entry in schemas if entry["file_name"] == ORDERS.file_name)
    fields = orders_schema["fields"]
    assert isinstance(fields, list)
    fields[0]["target_field"] = "not_a_target_field"
    return payload


def _tamper_mapping_row(
    session_factory: sessionmaker[Session],
    mapping_version_id: uuid.UUID,
    payload: dict[str, object],
    *,
    recompute_hash: bool,
) -> None:
    with session_factory() as session:
        row = session.get(MappingConfigurationVersion, mapping_version_id)
        assert row is not None
        row.definition_payload = payload
        if recompute_hash:
            row.definition_sha256 = mapping_definition_sha256(payload)
        session.commit()


def test_invalid_mapping_definition_is_rejected_before_any_run(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)

    with pytest.raises(MappingDefinitionError):
        mapping_repository.insert_mapping_configuration_version(
            version_label=f"phase6-invalid-mapping-{uuid.uuid4()}",
            configuration_format_version=MAPPING_CONFIGURATION_FORMAT_VERSION,
            definition_payload=_invalid_mapping_payload(),
            declared_at=datetime(2026, 2, 1, tzinfo=UTC),
        )

    assert (
        CanonicalizationRepository(session_factory).list_runs_for_ingestion_run(seeded.run_id) == ()
    )
    assert _canonical_counts(session_factory) == {"outcomes": 0, "roots": 0, "orders": 0}


def test_stored_invalid_mapping_definition_is_rejected_before_run_creation(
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
    _tamper_mapping_row(
        session_factory,
        baseline.mapping_version_id,
        _invalid_mapping_payload(),
        recompute_hash=True,
    )
    ingestion_before = _evidence_state(ingestion_repository, seeded.run_id)

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=baseline.mapping_version_id,
        )

    error = exc_info.value
    # The definition is rejected while the mapping version is resolved, so no
    # canonicalization run is created and no record-level failure is invented.
    assert error.stage == "mapping_resolution"
    assert error.canonicalization_run_id is None
    assert (
        CanonicalizationRepository(session_factory).list_runs_for_ingestion_run(seeded.run_id) == ()
    )
    assert _canonical_counts(session_factory) == {"outcomes": 0, "roots": 0, "orders": 0}
    assert _evidence_state(ingestion_repository, seeded.run_id) == ingestion_before


def test_mapping_integrity_mismatch_fails_before_run_creation(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    payload = build_baseline_mapping_payload()
    _swap_mapping_fields(
        payload,
        file_name=ORDERS.file_name,
        first_source="order_id",
        second_source="order_reference",
    )
    _tamper_mapping_row(
        session_factory,
        baseline.mapping_version_id,
        payload,
        recompute_hash=False,
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "mapping_resolution"
    assert error.canonicalization_run_id is None
    assert (
        CanonicalizationRepository(session_factory).list_runs_for_ingestion_run(seeded.run_id) == ()
    )
    assert _canonical_counts(session_factory) == {"outcomes": 0, "roots": 0, "orders": 0}


def test_file_header_mismatch_fails_preflight_without_record_failures(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    header = tuple(reversed(ORDERS.column_names))
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-1")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-2")),
                ),
                header=header,
            ),
        ),
    )
    ingestion_before = _evidence_state(ingestion_repository, seeded.run_id)

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    run = _canonicalization_run_row(session_factory, error.canonicalization_run_id)
    assert run.run_status == "RUNNING"
    assert run.finalized_at is None
    assert _canonical_counts(session_factory) == {"outcomes": 0, "roots": 0, "orders": 0}
    assert _evidence_state(ingestion_repository, seeded.run_id) == ingestion_before


def test_file_source_category_mismatch_fails_preflight_without_record_failures(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (_RecordSpec(cells=_order_cells()),),
                source_category=PAYMENTS.source_category.value,
            ),
        ),
    )

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id is not None
    run = _canonicalization_run_row(session_factory, error.canonicalization_run_id)
    assert run.run_status == "RUNNING"
    assert run.finalized_at is None
    assert _canonical_counts(session_factory) == {"outcomes": 0, "roots": 0, "orders": 0}


def test_run_level_failure_preserves_results_of_an_earlier_completed_run(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (_FileSpec(ORDERS, (_RecordSpec(cells=_order_cells()),)),),
    )
    completed = _run_canonicalization(session_factory, seeded.run_id)
    completed_state = _canonical_state(session_factory, completed.canonicalization_run_id)
    mapping_repository = MappingConfigurationRepository(session_factory)
    baseline = BaselineMappingResolver(mapping_repository).resolve()
    _tamper_mapping_row(
        session_factory,
        baseline.mapping_version_id,
        _invalid_mapping_payload(),
        recompute_hash=True,
    )

    with pytest.raises(CanonicalizationExecutionError):
        _run_canonicalization(
            session_factory,
            seeded.run_id,
            mapping_version_id=baseline.mapping_version_id,
        )

    assert _canonical_state(session_factory, completed.canonicalization_run_id) == completed_state


# ---------------------------------------------------------------------------
# D. Interrupted execution and transaction boundaries
# ---------------------------------------------------------------------------


def test_interrupted_successful_record_persistence_rolls_back_and_keeps_prior_record(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-3")),
                ),
            ),
        ),
    )
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    seen: list[int] = []

    def fail_on_second_success(obj: Any) -> bool:
        if not isinstance(obj, CanonicalRecord):
            return False
        seen.append(1)
        return len(seen) == 2

    with _fail_flush_when(fail_on_second_success, "simulated success persistence failure"):
        with pytest.raises(CanonicalizationExecutionError) as exc_info:
            _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    run = _canonicalization_run_row(session_factory, error.canonicalization_run_id)
    assert run.run_status == "RUNNING"
    assert run.finalized_at is None

    # The first record stays committed. The second record rolled back fully:
    # no root, no detail, and no outcome row.
    outcomes = _outcomes_for_run(session_factory, error.canonicalization_run_id)
    assert [outcome.source_record_id for outcome in outcomes] == [raw_ids[0]]
    with session_factory() as session:
        roots = session.scalars(select(CanonicalRecord)).all()
        orders = session.scalars(select(CanonicalOrder)).all()
    assert [root.source_record_id for root in roots] == [raw_ids[0]]
    assert [order.order_id for order in orders] == ["ORD-1"]
    assert raw_ids[1] not in {outcome.source_record_id for outcome in outcomes}
    assert raw_ids[2] not in {outcome.source_record_id for outcome in outcomes}

    # A later execution creates a new run and leaves the interrupted run untouched.
    interrupted_state = _canonical_state(session_factory, error.canonicalization_run_id)
    rerun = _run_canonicalization(session_factory, seeded.run_id)
    assert rerun.canonicalization_run_id != error.canonicalization_run_id
    assert rerun.run_status == "COMPLETED"
    assert _canonical_state(session_factory, error.canonicalization_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=rerun.canonicalization_run_id,
        expected_status="COMPLETED",
    )


def test_interrupted_failed_outcome_persistence_leaves_no_fabricated_outcome(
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
                    _RecordSpec(cells=_order_cells(order_id="ORD-2", order_amount="not-a-number")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-3")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-4")),
                ),
            ),
        ),
    )
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]

    def fail_on_failed_outcome(obj: Any) -> bool:
        return isinstance(obj, TransformationOutcome) and obj.outcome == "TRANSFORMATION_FAILED"

    with _fail_flush_when(fail_on_failed_outcome, "simulated failed-outcome persistence failure"):
        with pytest.raises(CanonicalizationExecutionError) as exc_info:
            _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    run = _canonicalization_run_row(session_factory, error.canonicalization_run_id)
    assert run.run_status == "RUNNING"
    assert run.finalized_at is None

    outcomes = _outcomes_for_run(session_factory, error.canonicalization_run_id)
    assert len(outcomes) == 1
    assert outcomes[0].outcome == "CANONICALIZED"
    assert outcomes[0].source_record_id == raw_ids[0]
    assert raw_ids[1] not in {outcome.source_record_id for outcome in outcomes}
    assert raw_ids[2] not in {outcome.source_record_id for outcome in outcomes}
    assert raw_ids[3] not in {outcome.source_record_id for outcome in outcomes}
    with session_factory() as session:
        roots = session.scalars(select(CanonicalRecord)).all()
    assert [root.source_record_id for root in roots] == [raw_ids[0]]

    # A new run processes all eligible records without touching the interrupted one.
    interrupted_state = _canonical_state(session_factory, error.canonicalization_run_id)
    rerun = _run_canonicalization(session_factory, seeded.run_id)
    assert rerun.canonicalization_run_id != error.canonicalization_run_id
    assert rerun.run_status == "PARTIALLY_COMPLETED"
    assert rerun.successful_records == 3
    assert rerun.failed_records == 1
    assert _canonical_state(session_factory, error.canonicalization_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=rerun.canonicalization_run_id,
        expected_status="PARTIALLY_COMPLETED",
    )


def test_interruption_between_records_leaves_unattempted_records_without_outcomes(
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
    raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    original_transform = CanonicalTransformationEngine.transform
    calls = 0

    def failing_transform(self, record):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("simulated interruption between records")
        return original_transform(self, record)

    monkeypatch.setattr(CanonicalTransformationEngine, "transform", failing_transform)

    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id is not None
    run = _canonicalization_run_row(session_factory, error.canonicalization_run_id)
    assert run.run_status == "RUNNING"
    assert run.finalized_at is None
    outcomes = _outcomes_for_run(session_factory, error.canonicalization_run_id)
    assert [outcome.source_record_id for outcome in outcomes] == [raw_ids[0]]
    assert raw_ids[2] not in {outcome.source_record_id for outcome in outcomes}
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(CanonicalOrder)) == 1

    monkeypatch.setattr(CanonicalTransformationEngine, "transform", original_transform)
    rerun = _run_canonicalization(session_factory, seeded.run_id)
    assert rerun.canonicalization_run_id != error.canonicalization_run_id
    assert rerun.run_status == "COMPLETED"
    assert rerun.successful_records == 3
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=rerun.canonicalization_run_id,
        expected_status="COMPLETED",
    )


def test_interrupted_finalization_keeps_committed_results_and_leaves_run_running(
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

    def fail_on_finalization(obj: Any) -> bool:
        return isinstance(obj, CanonicalizationRun) and obj.finalized_at is not None

    with _fail_flush_when(fail_on_finalization, "simulated finalization failure"):
        with pytest.raises(CanonicalizationExecutionError) as exc_info:
            _run_canonicalization(session_factory, seeded.run_id)

    error = exc_info.value
    assert error.stage == "finalization"
    assert error.canonicalization_run_id is not None
    run = _canonicalization_run_row(session_factory, error.canonicalization_run_id)
    assert run.run_status == "RUNNING"
    assert run.finalized_at is None

    # All per-record commits survive the failed finalization transaction.
    assert len(_outcomes_for_run(session_factory, error.canonicalization_run_id)) == 2
    with session_factory() as session:
        assert session.scalar(select(func.count()).select_from(CanonicalRecord)) == 2
        assert session.scalar(select(func.count()).select_from(CanonicalOrder)) == 2

    interrupted_state = _canonical_state(session_factory, error.canonicalization_run_id)
    rerun = _run_canonicalization(session_factory, seeded.run_id)
    assert rerun.canonicalization_run_id != error.canonicalization_run_id
    assert rerun.run_status == "COMPLETED"
    assert _canonical_state(session_factory, error.canonicalization_run_id) == interrupted_state
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=rerun.canonicalization_run_id,
        expected_status="COMPLETED",
    )


# ---------------------------------------------------------------------------
# E. Data integrity and lineage
# ---------------------------------------------------------------------------


def test_lineage_invariants_hold_for_duplicate_and_excluded_records(
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    values = _values()
    seeded = _seed_ingestion_run(
        ingestion_repository,
        (
            _FileSpec(
                ORDERS,
                (
                    _RecordSpec(cells=_order_cells(order_id="ORD-1")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-1")),
                    _RecordSpec(cells=_order_cells(order_id="ORD-9"), outcome="invalid"),
                ),
            ),
            _FileSpec(
                PAYMENTS,
                (
                    _RecordSpec(cells=_payment_cells()),
                    _RecordSpec(cells=_payment_cells(payment_id="PAY-9"), outcome="rejected"),
                ),
            ),
            _FileSpec(
                GATEWAY_SETTLEMENTS,
                (
                    _RecordSpec(
                        cells=_cells(GATEWAY_SETTLEMENTS, values[GATEWAY_SETTLEMENTS.file_name])
                    ),
                ),
            ),
            _FileSpec(
                GATEWAY_SETTLEMENT_LINES,
                (
                    _RecordSpec(
                        cells=_cells(
                            GATEWAY_SETTLEMENT_LINES,
                            values[GATEWAY_SETTLEMENT_LINES.file_name],
                        )
                    ),
                ),
            ),
            _FileSpec(
                BANK_TRANSACTIONS,
                (
                    _RecordSpec(
                        cells=_cells(BANK_TRANSACTIONS, values[BANK_TRANSACTIONS.file_name])
                    ),
                ),
            ),
        ),
    )
    ingestion_before = _evidence_state(ingestion_repository, seeded.run_id)

    result = _run_canonicalization(session_factory, seeded.run_id)

    assert result.run_status == "COMPLETED"
    counts = _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=seeded.run_id,
        canonicalization_run_id=result.canonicalization_run_id,
        expected_status="COMPLETED",
    )
    assert counts == {
        "eligible": 6,
        "successful": 6,
        "failed": 0,
        "roots": 6,
        "outcomes": 6,
    }

    order_raw_ids = seeded.raw_record_ids_by_name[ORDERS.file_name]
    payment_raw_ids = seeded.raw_record_ids_by_name[PAYMENTS.file_name]
    excluded_ids = {order_raw_ids[2], payment_raw_ids[1]}
    outcomes = _outcomes_for_run(session_factory, result.canonicalization_run_id)
    with session_factory() as session:
        roots = session.scalars(select(CanonicalRecord)).all()
        orders = session.scalars(select(CanonicalOrder)).all()
    assert {outcome.source_record_id for outcome in outcomes}.isdisjoint(excluded_ids)
    assert {root.source_record_id for root in roots}.isdisjoint(excluded_ids)

    # Two identical source records stay independent: two raw records, two
    # canonical records, and two canonical orders with the same business value.
    duplicate_roots = [root for root in roots if root.source_record_id in set(order_raw_ids[:2])]
    assert len(duplicate_roots) == 2
    assert len({root.canonical_record_id for root in duplicate_roots}) == 2
    assert {root.source_record_id for root in duplicate_roots} == set(order_raw_ids[:2])
    duplicate_root_ids = {root.canonical_record_id for root in duplicate_roots}
    duplicate_orders = [
        order for order in orders if order.canonical_record_id in duplicate_root_ids
    ]
    assert len(duplicate_orders) == 2
    assert [order.order_id for order in duplicate_orders] == ["ORD-1", "ORD-1"]

    # Raw preserved evidence is unchanged by canonicalization.
    assert _evidence_state(ingestion_repository, seeded.run_id) == ingestion_before


def test_raw_source_files_stay_unchanged_across_repeated_processing(
    tmp_path: Path,
    session_factory: sessionmaker[Session],
    ingestion_repository: IngestionRepository,
) -> None:
    directory = _synthetic_raw_directory(tmp_path, "normal", order_count=3)
    files_before = _raw_file_snapshot(directory)
    ingestion = _run_ingestion(session_factory, directory, snapshot_reference="phase6-evidence")
    evidence_before = _evidence_state(ingestion_repository, ingestion.run_id)

    first = _run_canonicalization(session_factory, ingestion.run_id)
    second = _run_canonicalization(session_factory, ingestion.run_id)

    assert first.canonicalization_run_id != second.canonicalization_run_id
    assert first.run_status == second.run_status == "COMPLETED"
    assert _raw_file_snapshot(directory) == files_before
    assert _evidence_state(ingestion_repository, ingestion.run_id) == evidence_before
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=ingestion.run_id,
        canonicalization_run_id=first.canonicalization_run_id,
        expected_status="COMPLETED",
    )
    _assert_finalized_run_invariants(
        session_factory,
        ingestion_run_id=ingestion.run_id,
        canonicalization_run_id=second.canonicalization_run_id,
        expected_status="COMPLETED",
    )
