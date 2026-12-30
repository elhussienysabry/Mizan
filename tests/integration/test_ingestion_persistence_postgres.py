"""PostgreSQL integration tests for the approved ingestion persistence layer."""

from __future__ import annotations

import csv
import hashlib
import os
import uuid
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from mizan.infrastructure.database.engine import build_session_factory
from mizan.infrastructure.database.models.ingestion import TechnicalCondition
from mizan.infrastructure.database.repositories.ingestion import (
    EvidenceIntegrityError,
    FileValidationInput,
    IngestionPersistenceError,
    IngestionRepository,
    NewCondition,
    NewRawRecord,
    NewSourceFile,
    RecordValidationInput,
    RunStateError,
)
from mizan.infrastructure.database.settings import DatabaseSettings
from mizan.infrastructure.ingestion import (
    BANK_TRANSACTIONS,
    GATEWAY_SETTLEMENT_LINES,
    GATEWAY_SETTLEMENTS,
    ORDERS,
    PAYMENTS,
    FileStatus,
    codes,
    ingest_directory,
)
from mizan.infrastructure.ingestion.schemas import (
    INGESTION_SCHEMA_VERSION,
    SOURCE_SCHEMAS,
)
from mizan.infrastructure.persistence import (
    IngestionPersistenceAdapter,
    SnapshotMismatchError,
    build_ingestion_configuration_payload,
)

pytestmark = pytest.mark.integration

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"


class _Clock:
    """Deterministic increasing UTC clock for persistence timestamps."""

    def __init__(self) -> None:
        self._current = datetime(2026, 1, 1, tzinfo=UTC)

    def __call__(self) -> datetime:
        value = self._current
        self._current += timedelta(seconds=1)
        return value


@pytest.fixture(scope="module")
def migrated_engine(engine, prepared_database: DatabaseSettings):
    config = Config(str(ALEMBIC_INI))
    config.attributes["database_url"] = prepared_database.sqlalchemy_url()
    command.upgrade(config, "head")
    return engine


@pytest.fixture
def repository(migrated_engine, truncate_test_tables) -> IngestionRepository:
    with migrated_engine.begin() as connection:
        truncate_test_tables(
            connection,
            "technical_condition, validation_result, raw_source_record, "
            "source_file, processing_run, rule_configuration_version, input_snapshot",
            restart_identity=False,
        )
    return IngestionRepository(build_session_factory(migrated_engine))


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


def _write_source(
    path: Path,
    schema,
    rows: list[dict[str, str]],
    *,
    header: tuple[str, ...] | None = None,
) -> bytes:
    fieldnames = schema.column_names if header is None else header
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(fieldnames)
        for row in rows:
            writer.writerow([row.get(name, "") for name in fieldnames])
    return path.read_bytes()


def _write_valid_directory(root: Path) -> dict[str, bytes]:
    values = _valid_values()
    return {
        schema.file_name: _write_source(
            root / schema.file_name,
            schema,
            values[schema.file_name],
        )
        for schema in SOURCE_SCHEMAS
    }


def _create_configuration(repository: IngestionRepository, label: str = "ingestion-v1"):
    return repository.insert_rule_configuration_version(
        version_label=label,
        configuration_format_version=INGESTION_SCHEMA_VERSION,
        definition_payload=build_ingestion_configuration_payload(),
        provisional_label=INGESTION_SCHEMA_VERSION,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )


def test_persist_valid_report_preserves_evidence_results_and_run(
    tmp_path: Path,
    repository: IngestionRepository,
) -> None:
    original = _write_valid_directory(tmp_path)
    before = {
        path.name: (path.stat().st_mtime_ns, path.read_bytes())
        for path in sorted(tmp_path.iterdir())
    }
    report = ingest_directory(tmp_path, snapshot_reference="snap-valid")
    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())

    persisted = adapter.persist_report(
        report,
        rule_version_id=rule_version_id,
        period_context={"declared_period": "2026-01"},
    )

    assert persisted.snapshot_created is True
    assert persisted.rule_version_id == rule_version_id
    assert len(persisted.file_ids) == 5

    snapshot = repository.get_snapshot(persisted.snapshot_id)
    assert snapshot is not None
    assert snapshot.supplied_reference == "snap-valid"
    assert snapshot.period_context == {"declared_period": "2026-01"}
    assert [source_file.file_ordinal for source_file in snapshot.files] == [1, 2, 3, 4, 5]

    report_by_name = {file_result.file_name: file_result for file_result in report.files}
    for stored_file in snapshot.files:
        source_result = report_by_name[stored_file.supplied_file_name]
        expected_bytes = original[stored_file.supplied_file_name]
        assert stored_file.file_content == expected_bytes
        assert stored_file.file_content == source_result.preserved_content
        assert stored_file.size_bytes == len(expected_bytes)
        assert stored_file.sha256 == hashlib.sha256(expected_bytes).hexdigest()
        assert stored_file.source_category == source_result.source_category.value
        assert stored_file.extracted_header == source_result.header
        assert len(stored_file.records) == len(source_result.records)
        for stored_record, record_result in zip(
            stored_file.records, source_result.records, strict=True
        ):
            assert stored_record.record_ordinal == record_result.raw_record.record_number
            assert stored_record.source_row_number == record_result.raw_record.row_number
            assert stored_record.cells == record_result.raw_record.cells

    run = repository.get_run(persisted.run_id)
    assert run is not None
    assert run.snapshot_id == persisted.snapshot_id
    assert run.rule_version_id == rule_version_id
    assert run.run_status == "finalized"
    assert run.finalized_at is not None
    assert run.finalized_at >= run.started_at
    with pytest.raises(RunStateError):
        repository.finalize_run(run_id=persisted.run_id, finalized_at=datetime.now(UTC))

    configuration = repository.get_rule_configuration_version(rule_version_id)
    assert configuration is not None
    assert configuration.definition_payload == build_ingestion_configuration_payload()
    assert configuration.provisional_label == INGESTION_SCHEMA_VERSION

    results = repository.list_validation_results(persisted.run_id)
    file_results = [result for result in results if result.subject_kind == "file"]
    record_results = [result for result in results if result.subject_kind == "record"]
    assert len(file_results) == 5
    assert len(record_results) == 5
    assert all(
        result.outcome == "passed"
        and result.source_file_id is not None
        and result.raw_record_id is None
        for result in file_results
    )
    assert all(
        result.outcome == "valid"
        and result.raw_record_id is not None
        and result.source_file_id is None
        for result in record_results
    )
    assert {result.source_file_id for result in file_results} == {
        source_file.file_id for source_file in snapshot.files
    }
    assert {result.raw_record_id for result in record_results} == {
        record.record_id for source_file in snapshot.files for record in source_file.records
    }
    assert all(result.snapshot_id == persisted.snapshot_id for result in results)
    assert repository.list_technical_conditions(persisted.run_id) == ()

    after = {
        path.name: (path.stat().st_mtime_ns, path.read_bytes())
        for path in sorted(tmp_path.iterdir())
    }
    assert after == before


def test_persist_mixed_report_preserves_statuses_conditions_and_observations(
    tmp_path: Path,
    repository: IngestionRepository,
) -> None:
    values = _valid_values()
    _write_source(
        tmp_path / ORDERS.file_name,
        ORDERS,
        [values[ORDERS.file_name][0], values[ORDERS.file_name][0]],
    )
    invalid_payment = dict(values[PAYMENTS.file_name][0])
    invalid_payment["event_amount"] = "12O.50"
    _write_source(tmp_path / PAYMENTS.file_name, PAYMENTS, [invalid_payment])
    _write_source(
        tmp_path / GATEWAY_SETTLEMENT_LINES.file_name,
        GATEWAY_SETTLEMENT_LINES,
        values[GATEWAY_SETTLEMENT_LINES.file_name],
    )
    bad_header = list(BANK_TRANSACTIONS.column_names)
    bad_header[1] = "bank_transaction_id"
    _write_source(
        tmp_path / BANK_TRANSACTIONS.file_name,
        BANK_TRANSACTIONS,
        values[BANK_TRANSACTIONS.file_name],
        header=tuple(bad_header),
    )
    (tmp_path / "notes.txt").write_bytes(b"not a supported source file\n")

    report = ingest_directory(tmp_path, snapshot_reference="snap-mixed")
    assert report.ok is False
    assert report.missing_expected_files == (GATEWAY_SETTLEMENTS.file_name,)

    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())
    persisted = adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)

    snapshot = repository.get_snapshot(persisted.snapshot_id)
    assert snapshot is not None
    files_by_name = {source_file.supplied_file_name: source_file for source_file in snapshot.files}
    assert set(files_by_name) == {
        ORDERS.file_name,
        PAYMENTS.file_name,
        GATEWAY_SETTLEMENT_LINES.file_name,
        BANK_TRANSACTIONS.file_name,
        "notes.txt",
    }
    assert GATEWAY_SETTLEMENTS.file_name not in files_by_name
    assert files_by_name["notes.txt"].source_category is None
    assert files_by_name["notes.txt"].file_content == b"not a supported source file\n"
    assert files_by_name["notes.txt"].records == ()
    assert files_by_name[BANK_TRANSACTIONS.file_name].extracted_header == tuple(bad_header)
    assert len(files_by_name[ORDERS.file_name].records) == 2

    run = repository.get_run(persisted.run_id)
    assert run is not None
    assert run.run_status == "finalized"

    results = repository.list_validation_results(persisted.run_id)
    file_results = {
        result.source_file_id: result for result in results if result.subject_kind == "file"
    }
    record_results = {
        result.raw_record_id: result for result in results if result.subject_kind == "record"
    }
    assert len(file_results) == 5
    assert len(record_results) == 5
    assert file_results[files_by_name[ORDERS.file_name].file_id].outcome == "passed"
    assert file_results[files_by_name[PAYMENTS.file_name].file_id].outcome == "passed"
    assert file_results[files_by_name[GATEWAY_SETTLEMENT_LINES.file_name].file_id].outcome == (
        "passed"
    )
    assert file_results[files_by_name[BANK_TRANSACTIONS.file_name].file_id].outcome == "failed"
    assert file_results[files_by_name["notes.txt"].file_id].outcome == "failed"

    orders_records = files_by_name[ORDERS.file_name].records
    assert [record_results[record.record_id].outcome for record in orders_records] == [
        "valid",
        "valid",
    ]
    payment_record = files_by_name[PAYMENTS.file_name].records[0]
    assert record_results[payment_record.record_id].outcome == "invalid"
    bank_record = files_by_name[BANK_TRANSACTIONS.file_name].records[0]
    assert record_results[bank_record.record_id].outcome == "rejected"
    lines_record = files_by_name[GATEWAY_SETTLEMENT_LINES.file_name].records[0]
    assert record_results[lines_record.record_id].outcome == "valid"

    conditions = repository.list_technical_conditions(persisted.run_id)
    bank_file_result = file_results[files_by_name[BANK_TRANSACTIONS.file_name].file_id]
    bank_file_conditions = [
        condition
        for condition in conditions
        if condition.validation_result_id == bank_file_result.result_id
    ]
    assert {condition.code for condition in bank_file_conditions} == {
        codes.CODE_HEADER_DUPLICATE_COLUMNS,
        codes.CODE_HEADER_MISSING_COLUMNS,
    }
    assert all(condition.finding_kind == "issue" for condition in bank_file_conditions)

    notes_file_result = file_results[files_by_name["notes.txt"].file_id]
    notes_conditions = [
        condition
        for condition in conditions
        if condition.validation_result_id == notes_file_result.result_id
    ]
    assert [condition.code for condition in notes_conditions] == [codes.CODE_UNSUPPORTED_FILE]

    payment_conditions = [
        condition
        for condition in conditions
        if condition.validation_result_id == record_results[payment_record.record_id].result_id
    ]
    assert len(payment_conditions) == 1
    assert payment_conditions[0].finding_kind == "issue"
    assert payment_conditions[0].code == codes.CODE_AMOUNT_INVALID
    assert payment_conditions[0].original_value == "12O.50"
    assert payment_conditions[0].source_row_number == 2

    first_order_result = record_results[orders_records[0].record_id]
    second_order_result = record_results[orders_records[1].record_id]
    first_order_conditions = [
        condition
        for condition in conditions
        if condition.validation_result_id == first_order_result.result_id
    ]
    second_order_conditions = [
        condition
        for condition in conditions
        if condition.validation_result_id == second_order_result.result_id
    ]
    assert first_order_conditions == []
    assert len(second_order_conditions) == 1
    observation = second_order_conditions[0]
    assert observation.finding_kind == "observation"
    assert observation.code == codes.CODE_DUPLICATE_ROW_OBSERVED
    assert observation.related_record_id == orders_records[0].record_id
    assert observation.related_source_row_number == orders_records[0].source_row_number

    run_conditions = [
        condition for condition in conditions if condition.validation_result_id is None
    ]
    assert len(run_conditions) == 1
    missing_condition = run_conditions[0]
    assert missing_condition.finding_kind == "issue"
    assert missing_condition.code == codes.CODE_MISSING_EXPECTED_FILE
    assert missing_condition.file_name_context == GATEWAY_SETTLEMENTS.file_name
    assert missing_condition.related_record_id is None
    assert missing_condition.related_source_row_number is None


@pytest.mark.skipif(os.geteuid() == 0, reason="root can read chmod 000 files")
def test_unreadable_file_preserves_null_content_and_explicit_failure(
    tmp_path: Path,
    repository: IngestionRepository,
) -> None:
    _write_valid_directory(tmp_path)
    target = tmp_path / ORDERS.file_name
    target.chmod(0)
    try:
        report = ingest_directory(tmp_path, snapshot_reference="snap-unreadable")
    finally:
        target.chmod(0o644)

    orders_result = next(
        file_result for file_result in report.files if file_result.file_name == ORDERS.file_name
    )
    assert orders_result.preserved_content is None
    assert orders_result.size_bytes is None
    assert orders_result.sha256 is None
    assert orders_result.status is FileStatus.FAILED
    assert any(issue.code == codes.CODE_FILE_UNREADABLE for issue in orders_result.issues)

    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())
    persisted = adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)

    snapshot = repository.get_snapshot(persisted.snapshot_id)
    assert snapshot is not None
    stored_file = next(
        source_file
        for source_file in snapshot.files
        if source_file.supplied_file_name == ORDERS.file_name
    )
    assert stored_file.file_content is None
    assert stored_file.size_bytes is None
    assert stored_file.sha256 is None
    assert stored_file.source_category == "Orders"
    assert stored_file.records == ()

    results = repository.list_validation_results(persisted.run_id)
    file_result = next(
        result
        for result in results
        if result.subject_kind == "file" and result.source_file_id == stored_file.file_id
    )
    assert file_result.outcome == "failed"
    conditions = [
        condition
        for condition in repository.list_technical_conditions(persisted.run_id)
        if condition.validation_result_id == file_result.result_id
    ]
    assert any(
        condition.finding_kind == "issue" and condition.code == codes.CODE_FILE_UNREADABLE
        for condition in conditions
    )


def test_explicit_snapshot_creation_and_intentional_reprocessing_keep_history(
    tmp_path: Path,
    repository: IngestionRepository,
) -> None:
    _write_valid_directory(tmp_path)
    report = ingest_directory(tmp_path, snapshot_reference="snap-history")
    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())

    first = adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)
    second = adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)

    assert first.snapshot_id != second.snapshot_id
    assert first.run_id != second.run_id
    assert set(first.file_ids).isdisjoint(second.file_ids)
    first_snapshot = repository.get_snapshot(first.snapshot_id)
    second_snapshot = repository.get_snapshot(second.snapshot_id)
    assert first_snapshot is not None and second_snapshot is not None
    assert first_snapshot.files[0].file_id != second_snapshot.files[0].file_id
    assert (
        first_snapshot.files[0].records[0].record_id
        != second_snapshot.files[0].records[0].record_id
    )
    assert first_snapshot.files[0].sha256 == second_snapshot.files[0].sha256

    reprocessed = adapter.persist_existing_snapshot(
        report,
        snapshot_id=first.snapshot_id,
        rule_version_id=rule_version_id,
    )
    assert reprocessed.snapshot_id == first.snapshot_id
    assert reprocessed.snapshot_created is False
    assert reprocessed.run_id not in {first.run_id, second.run_id}
    assert reprocessed.rule_version_id == rule_version_id

    runs = repository.list_runs_for_snapshot(first.snapshot_id)
    assert {run.run_id for run in runs} == {first.run_id, reprocessed.run_id}
    assert all(run.run_status == "finalized" for run in runs)

    first_results = repository.list_validation_results(first.run_id)
    reprocessed_results = repository.list_validation_results(reprocessed.run_id)
    assert len(first_results) == 10
    assert len(reprocessed_results) == 10
    assert {result.result_id for result in first_results}.isdisjoint(
        {result.result_id for result in reprocessed_results}
    )
    assert repository.get_snapshot(first.snapshot_id) == first_snapshot

    values = _valid_values()
    _write_source(
        tmp_path / ORDERS.file_name,
        ORDERS,
        [values[ORDERS.file_name][0], values[ORDERS.file_name][0]],
    )
    changed_report = ingest_directory(tmp_path, snapshot_reference="snap-history")
    with pytest.raises(SnapshotMismatchError):
        adapter.persist_existing_snapshot(
            changed_report,
            snapshot_id=first.snapshot_id,
            rule_version_id=rule_version_id,
        )
    assert len(repository.list_runs_for_snapshot(first.snapshot_id)) == 2
    assert len(repository.list_validation_results(first.run_id)) == 10

    with pytest.raises(SnapshotMismatchError):
        adapter.persist_existing_snapshot(
            report,
            snapshot_id=uuid.uuid4(),
            rule_version_id=rule_version_id,
        )


def test_file_persistence_failure_keeps_earlier_results_and_unfinalized_run(
    tmp_path: Path,
    repository: IngestionRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_valid_directory(tmp_path)
    report = ingest_directory(tmp_path)
    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())

    created_snapshots: list[uuid.UUID] = []
    original_insert_snapshot = repository.insert_snapshot

    def capturing_insert_snapshot(**kwargs):
        snapshot_id = original_insert_snapshot(**kwargs)
        created_snapshots.append(snapshot_id)
        return snapshot_id

    original_insert_file_validation = repository.insert_file_validation
    calls = {"count": 0}

    def failing_insert_file_validation(**kwargs):
        calls["count"] += 1
        if calls["count"] == 2:
            raise RuntimeError("simulated persistence failure")
        return original_insert_file_validation(**kwargs)

    monkeypatch.setattr(repository, "insert_snapshot", capturing_insert_snapshot)
    monkeypatch.setattr(repository, "insert_file_validation", failing_insert_file_validation)

    with pytest.raises(RuntimeError, match="simulated persistence failure"):
        adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)

    assert len(created_snapshots) == 1
    snapshot_id = created_snapshots[0]
    snapshot = repository.get_snapshot(snapshot_id)
    assert snapshot is not None
    assert len(snapshot.files) == 5
    assert sum(len(source_file.records) for source_file in snapshot.files) == 5

    runs = repository.list_runs_for_snapshot(snapshot_id)
    assert len(runs) == 1
    run = runs[0]
    assert run.run_status == "open"
    assert run.finalized_at is None

    results = repository.list_validation_results(run.run_id)
    assert len(results) == 2
    first_file = snapshot.files[0]
    assert {result.source_file_id for result in results if result.subject_kind == "file"} == {
        first_file.file_id
    }
    assert {result.raw_record_id for result in results if result.subject_kind == "record"} == {
        first_file.records[0].record_id
    }
    assert all(result.snapshot_id == snapshot_id for result in results)
    assert repository.list_technical_conditions(run.run_id) == ()

    with pytest.raises(RunStateError):
        repository.finalize_run(run_id=run.run_id, finalized_at=datetime.now(UTC))
    assert repository.get_run(run.run_id).run_status == "open"


def test_finalize_failure_keeps_completed_results_and_run_open(
    tmp_path: Path,
    repository: IngestionRepository,
    migrated_engine,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_valid_directory(tmp_path)
    report = ingest_directory(tmp_path)
    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())

    def failing_finalize_run(**kwargs):
        raise RuntimeError("simulated finalization failure")

    monkeypatch.setattr(repository, "finalize_run", failing_finalize_run)

    with pytest.raises(RuntimeError, match="simulated finalization failure"):
        adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)

    with migrated_engine.connect() as connection:
        run_rows = (
            connection.execute(
                text("SELECT run_id, snapshot_id, run_status, finalized_at FROM processing_run")
            )
            .mappings()
            .all()
        )
    assert len(run_rows) == 1
    run = repository.get_run(run_rows[0]["run_id"])
    assert run is not None
    assert run.snapshot_id == run_rows[0]["snapshot_id"]
    assert run.run_status == "open"
    assert run.finalized_at is None
    assert len(repository.list_validation_results(run.run_id)) == 10
    assert repository.list_technical_conditions(run.run_id) == ()


def test_snapshot_declaration_rolls_back_all_rows_on_failure(
    repository: IngestionRepository,
    migrated_engine,
) -> None:
    content = b"a"
    good = NewSourceFile(
        supplied_file_name="good.csv",
        source_category="Orders",
        file_content=content,
        size_bytes=1,
        sha256=hashlib.sha256(content).hexdigest(),
        extracted_header=("order_id",),
        records=(NewRawRecord(record_ordinal=1, source_row_number=2, cells=("ORD-1",)),),
    )
    bad = NewSourceFile(
        supplied_file_name="bad.csv",
        source_category="NotAllowed",
        file_content=content,
        size_bytes=1,
        sha256=hashlib.sha256(content).hexdigest(),
        extracted_header=("order_id",),
        records=(NewRawRecord(record_ordinal=1, source_row_number=2, cells=("ORD-2",)),),
    )

    with pytest.raises(IntegrityError):
        repository.insert_snapshot(
            declared_at=datetime.now(UTC),
            supplied_reference="rollback",
            period_context=None,
            files=(good, bad),
        )

    with migrated_engine.connect() as connection:
        for table in ("input_snapshot", "source_file", "raw_source_record"):
            count = connection.execute(text(f"SELECT count(*) FROM {table}")).scalar_one()
            assert count == 0


def test_snapshot_preserves_repeated_file_occurrences_without_deduplication(
    repository: IngestionRepository,
) -> None:
    content = b"order_id,order_amount\nORD-1,100.00\n"
    repeated_file = NewSourceFile(
        supplied_file_name="orders.csv",
        source_category="Orders",
        file_content=content,
        size_bytes=len(content),
        sha256=hashlib.sha256(content).hexdigest(),
        extracted_header=("order_id", "order_amount"),
        records=(
            NewRawRecord(
                record_ordinal=1,
                source_row_number=2,
                cells=("ORD-1", "100.00"),
            ),
        ),
    )

    snapshot_id = repository.insert_snapshot(
        declared_at=datetime.now(UTC),
        supplied_reference="same-input",
        period_context=None,
        files=(repeated_file, repeated_file),
    )

    snapshot = repository.get_snapshot(snapshot_id)
    assert snapshot is not None
    assert len(snapshot.files) == 2
    first_file, second_file = snapshot.files
    assert [first_file.file_ordinal, second_file.file_ordinal] == [1, 2]
    assert first_file.file_id != second_file.file_id
    assert first_file.supplied_file_name == second_file.supplied_file_name == "orders.csv"
    assert first_file.sha256 == second_file.sha256
    assert first_file.file_content == second_file.file_content == content
    assert len(first_file.records) == len(second_file.records) == 1
    assert first_file.records[0].record_id != second_file.records[0].record_id
    assert first_file.records[0].cells == second_file.records[0].cells == ("ORD-1", "100.00")


def test_file_validation_transaction_rolls_back_on_invalid_record_outcome(
    repository: IngestionRepository,
) -> None:
    content = b"order_id,order_amount\nORD-1,100.00\n"
    snapshot_id = repository.insert_snapshot(
        declared_at=datetime.now(UTC),
        supplied_reference="rollback-file",
        period_context=None,
        files=(
            NewSourceFile(
                supplied_file_name="orders.csv",
                source_category="Orders",
                file_content=content,
                size_bytes=len(content),
                sha256=hashlib.sha256(content).hexdigest(),
                extracted_header=("order_id", "order_amount"),
                records=(
                    NewRawRecord(
                        record_ordinal=1,
                        source_row_number=2,
                        cells=("ORD-1", "100.00"),
                    ),
                ),
            ),
        ),
    )
    rule_version_id = _create_configuration(repository)
    run_id = repository.insert_run(
        snapshot_id=snapshot_id,
        rule_version_id=rule_version_id,
        started_at=datetime.now(UTC),
    )
    snapshot = repository.get_snapshot(snapshot_id)
    assert snapshot is not None
    source_file = snapshot.files[0]
    record = source_file.records[0]

    with pytest.raises(IntegrityError):
        repository.insert_file_validation(
            run_id=run_id,
            file_id=source_file.file_id,
            file_validation=FileValidationInput(
                outcome="passed",
                conditions=(
                    NewCondition(
                        finding_kind="issue",
                        stage="file_validation",
                        code="test_condition",
                        message="must roll back with the file transaction",
                    ),
                ),
            ),
            record_validations=(
                RecordValidationInput(raw_record_id=record.record_id, outcome="bogus"),
            ),
            recorded_at=datetime.now(UTC),
        )

    assert repository.list_validation_results(run_id) == ()
    assert repository.list_technical_conditions(run_id) == ()


def test_evidence_integrity_is_verified_on_read_and_tampering_is_detected(
    tmp_path: Path,
    repository: IngestionRepository,
    migrated_engine,
) -> None:
    _write_valid_directory(tmp_path)
    report = ingest_directory(tmp_path)
    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())
    persisted = adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)

    snapshot = repository.get_snapshot(persisted.snapshot_id)
    assert snapshot is not None
    target = snapshot.files[0]
    assert target.file_content is not None
    tampered = bytearray(target.file_content)
    tampered[-1] ^= 0x01

    with migrated_engine.begin() as connection:
        connection.execute(
            text("UPDATE source_file SET file_content = :content WHERE file_id = :file_id"),
            {"content": bytes(tampered), "file_id": target.file_id},
        )

    with pytest.raises(EvidenceIntegrityError):
        repository.get_source_file(target.file_id)
    with pytest.raises(EvidenceIntegrityError):
        repository.get_snapshot(persisted.snapshot_id)


def test_validation_and_condition_constraints_enforce_subject_and_run_scope(
    tmp_path: Path,
    repository: IngestionRepository,
    migrated_engine,
) -> None:
    _write_valid_directory(tmp_path)
    report = ingest_directory(tmp_path)
    rule_version_id = _create_configuration(repository)
    adapter = IngestionPersistenceAdapter(repository, clock=_Clock())
    first = adapter.persist_new_snapshot(report, rule_version_id=rule_version_id)
    second = adapter.persist_existing_snapshot(
        report,
        snapshot_id=first.snapshot_id,
        rule_version_id=rule_version_id,
    )
    snapshot = repository.get_snapshot(first.snapshot_id)
    assert snapshot is not None
    first_file = snapshot.files[0]
    other_file = snapshot.files[1]
    first_results = repository.list_validation_results(first.run_id)
    first_file_result = next(
        result
        for result in first_results
        if result.subject_kind == "file" and result.source_file_id == first_file.file_id
    )

    open_run_id = repository.insert_run(
        snapshot_id=first.snapshot_id,
        rule_version_id=rule_version_id,
        started_at=datetime.now(UTC),
    )
    repository.insert_file_validation(
        run_id=open_run_id,
        file_id=first_file.file_id,
        file_validation=FileValidationInput(outcome="passed"),
        record_validations=(),
        recorded_at=datetime.now(UTC),
    )
    with pytest.raises(IntegrityError):
        repository.insert_file_validation(
            run_id=open_run_id,
            file_id=first_file.file_id,
            file_validation=FileValidationInput(outcome="passed"),
            record_validations=(),
            recorded_at=datetime.now(UTC),
        )
    assert len(repository.list_validation_results(open_run_id)) == 1

    with pytest.raises(IngestionPersistenceError):
        repository.insert_file_validation(
            run_id=open_run_id,
            file_id=other_file.file_id,
            file_validation=FileValidationInput(outcome="passed"),
            record_validations=(
                RecordValidationInput(
                    raw_record_id=first_file.records[0].record_id,
                    outcome="valid",
                ),
            ),
            recorded_at=datetime.now(UTC),
        )
    assert len(repository.list_validation_results(open_run_id)) == 1

    with pytest.raises(RunStateError):
        repository.insert_file_validation(
            run_id=first.run_id,
            file_id=first_file.file_id,
            file_validation=FileValidationInput(outcome="passed"),
            record_validations=(),
            recorded_at=datetime.now(UTC),
        )

    with pytest.raises(IntegrityError):
        repository.insert_run_conditions(
            run_id=open_run_id,
            conditions=(
                NewCondition(
                    finding_kind="issue",
                    stage="input_handling",
                    code="run_level_record_link",
                    message="run-level conditions must not fabricate record references",
                    related_record_id=first_file.records[0].record_id,
                ),
            ),
            recorded_at=datetime.now(UTC),
        )

    session_factory = build_session_factory(migrated_engine)
    with pytest.raises(IntegrityError):
        with session_factory() as session:
            session.add(
                TechnicalCondition(
                    condition_id=uuid.uuid4(),
                    run_id=second.run_id,
                    snapshot_id=first.snapshot_id,
                    validation_result_id=first_file_result.result_id,
                    finding_kind="issue",
                    stage="file_validation",
                    code="cross_run",
                    message="linked result belongs to another run",
                    recorded_at=datetime.now(UTC),
                )
            )
            session.flush()

    with pytest.raises(RunStateError):
        repository.insert_run_conditions(
            run_id=first.run_id,
            conditions=(
                NewCondition(
                    finding_kind="issue",
                    stage="input_handling",
                    code="late_condition",
                    message="cannot append to a finalized run",
                ),
            ),
            recorded_at=datetime.now(UTC),
        )


def test_configuration_version_is_explicit_immutable_and_separate(
    repository: IngestionRepository,
) -> None:
    payload = build_ingestion_configuration_payload()
    rule_version_id = repository.insert_rule_configuration_version(
        version_label="ingestion-v1",
        configuration_format_version=INGESTION_SCHEMA_VERSION,
        definition_payload=payload,
        provisional_label=INGESTION_SCHEMA_VERSION,
        declared_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    stored = repository.get_rule_configuration_version(rule_version_id)
    assert stored is not None
    assert stored.version_label == "ingestion-v1"
    assert stored.configuration_format_version == INGESTION_SCHEMA_VERSION
    assert stored.definition_payload == payload
    assert stored.provisional_label == INGESTION_SCHEMA_VERSION

    with pytest.raises(IntegrityError):
        repository.insert_rule_configuration_version(
            version_label="ingestion-v1",
            configuration_format_version=INGESTION_SCHEMA_VERSION,
            definition_payload={"scope": "ingestion_validation", "changed": True},
            provisional_label=INGESTION_SCHEMA_VERSION,
            declared_at=datetime(2026, 1, 2, tzinfo=UTC),
        )
    unchanged = repository.get_rule_configuration_version(rule_version_id)
    assert unchanged is not None
    assert unchanged.definition_payload == payload
