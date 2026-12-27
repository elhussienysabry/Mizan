"""Focused unit tests for the ingestion application use case."""

from __future__ import annotations

import csv
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

import mizan.application.use_cases.ingest_directory as use_case_module
from mizan.application.use_cases import (
    INGESTION_CONFIGURATION_VERSION_LABEL,
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
    IngestionExecutionError,
)
from mizan.infrastructure.database.repositories.ingestion import (
    IngestionPersistenceError,
    ProcessingRunRecord,
    RuleConfigurationVersionRecord,
)
from mizan.infrastructure.ingestion import ingest_directory
from mizan.infrastructure.ingestion.schemas import INGESTION_SCHEMA_VERSION
from mizan.infrastructure.persistence import (
    PersistedIngestionRun,
    build_ingestion_configuration_payload,
)

pytestmark = pytest.mark.unit

FIXED_NOW = datetime(2026, 1, 1, 10, 0, tzinfo=UTC)


def _clock() -> datetime:
    return FIXED_NOW


def _write_orders_file(root: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "order_id",
        "order_reference",
        "order_created_at",
        "order_status",
        "order_amount",
        "currency",
    ]
    with (root / "orders.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _valid_order() -> dict[str, str]:
    return {
        "order_id": "ORD-1",
        "order_reference": "NS-REF-1",
        "order_created_at": "2026-01-05T10:00:00Z",
        "order_status": "confirmed",
        "order_amount": "100.00",
        "currency": "EGP",
    }


class _FakeRepository:
    def __init__(
        self,
        events: list[tuple[str, Any]],
        *,
        existing_by_label: RuleConfigurationVersionRecord | None = None,
        existing_by_id: dict[uuid.UUID, RuleConfigurationVersionRecord] | None = None,
        run_status: str = "finalized",
    ) -> None:
        self.events = events
        self.existing_by_label = existing_by_label
        self.existing_by_id = existing_by_id or {}
        self.run_status = run_status
        self.insert_calls: list[dict[str, object]] = []
        self.last_snapshot_id: uuid.UUID | None = None
        self.last_rule_version_id: uuid.UUID | None = None
        self.last_run_id: uuid.UUID | None = None
        self.last_report = None

    def get_rule_configuration_version_by_label(
        self,
        version_label: str,
    ) -> RuleConfigurationVersionRecord | None:
        self.events.append(("lookup_config", version_label))
        return self.existing_by_label

    def insert_rule_configuration_version(self, **kwargs: Any) -> uuid.UUID:
        self.events.append(("insert_config", kwargs))
        self.insert_calls.append(kwargs)
        return uuid.uuid4()

    def get_rule_configuration_version(
        self,
        rule_version_id: uuid.UUID,
    ) -> RuleConfigurationVersionRecord | None:
        self.events.append(("get_config", rule_version_id))
        return self.existing_by_id.get(rule_version_id)

    def get_run(self, run_id: uuid.UUID) -> ProcessingRunRecord | None:
        self.events.append(("get_run", run_id))
        assert self.last_snapshot_id is not None
        assert self.last_rule_version_id is not None
        finalized = self.run_status == "finalized"
        return ProcessingRunRecord(
            run_id=run_id,
            snapshot_id=self.last_snapshot_id,
            rule_version_id=self.last_rule_version_id,
            started_at=FIXED_NOW,
            run_status=self.run_status,
            finalized_at=FIXED_NOW if finalized else None,
        )


class _FakeAdapter:
    def __init__(
        self,
        repository: _FakeRepository,
        events: list[tuple[str, Any]],
        *,
        error: Exception | None = None,
    ) -> None:
        self.repository = repository
        self.events = events
        self.error = error
        self.events.append(("adapter_init",))

    def persist_report(
        self,
        report: Any,
        *,
        rule_version_id: uuid.UUID,
        snapshot_id: uuid.UUID | None = None,
        declared_at: datetime | None = None,
        period_context: dict[str, object] | None = None,
    ) -> PersistedIngestionRun:
        self.events.append(
            (
                "persist_report",
                {
                    "report": report,
                    "rule_version_id": rule_version_id,
                    "snapshot_id": snapshot_id,
                    "declared_at": declared_at,
                    "period_context": period_context,
                },
            )
        )
        if self.error is not None:
            raise self.error
        self.repository.last_report = report
        self.repository.last_snapshot_id = snapshot_id or uuid.uuid4()
        self.repository.last_rule_version_id = rule_version_id
        self.repository.last_run_id = uuid.uuid4()
        return PersistedIngestionRun(
            snapshot_id=self.repository.last_snapshot_id,
            run_id=self.repository.last_run_id,
            rule_version_id=rule_version_id,
            file_ids=(),
            snapshot_created=snapshot_id is None,
        )


def _configuration_record(
    rule_version_id: uuid.UUID,
    *,
    payload: dict[str, object] | None = None,
) -> RuleConfigurationVersionRecord:
    return RuleConfigurationVersionRecord(
        rule_version_id=rule_version_id,
        version_label=INGESTION_CONFIGURATION_VERSION_LABEL,
        configuration_format_version=INGESTION_SCHEMA_VERSION,
        definition_payload=payload
        if payload is not None
        else build_ingestion_configuration_payload(),
        provisional_label=INGESTION_SCHEMA_VERSION,
        declared_at=FIXED_NOW,
    )


def _install_fakes(
    monkeypatch: pytest.MonkeyPatch,
    repository: _FakeRepository,
    events: list[tuple[str, Any]],
    *,
    factory: object = object(),
    adapter_error: Exception | None = None,
) -> None:
    monkeypatch.setattr(
        use_case_module,
        "get_session_factory",
        lambda: events.append(("get_session_factory",)) or factory,
    )

    def repository_factory(received_factory: object) -> _FakeRepository:
        events.append(("repository_init", received_factory))
        return repository

    def adapter_factory(
        received_repository: _FakeRepository,
        *,
        clock: Any,
    ) -> _FakeAdapter:
        assert received_repository is repository
        assert clock is _clock
        return _FakeAdapter(repository, events, error=adapter_error)

    monkeypatch.setattr(use_case_module, "IngestionRepository", repository_factory)
    monkeypatch.setattr(use_case_module, "IngestionPersistenceAdapter", adapter_factory)


def test_use_case_executes_components_in_required_order(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events)
    factory = object()
    _install_fakes(monkeypatch, repository, events, factory=factory)

    def runner(path: Path, *, snapshot_reference: str | None = None):
        events.append(("ingest", path, snapshot_reference))
        return ingest_directory(path, snapshot_reference=snapshot_reference)

    use_case = IngestDirectoryUseCase(clock=_clock, ingestion_runner=runner)
    result = use_case.execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_reference="snap-1",
            period_context={"declared_period": "2026-01"},
        )
    )

    event_names = [event[0] for event in events]
    assert event_names == [
        "get_session_factory",
        "repository_init",
        "lookup_config",
        "insert_config",
        "ingest",
        "adapter_init",
        "persist_report",
        "get_run",
    ]
    assert events[0] == ("get_session_factory",)
    assert events[1] == ("repository_init", factory)
    assert events[3][1]["version_label"] == INGESTION_CONFIGURATION_VERSION_LABEL
    assert events[3][1]["configuration_format_version"] == INGESTION_SCHEMA_VERSION
    assert events[3][1]["definition_payload"] == build_ingestion_configuration_payload()
    assert events[3][1]["provisional_label"] == INGESTION_SCHEMA_VERSION
    assert events[3][1]["declared_at"] == FIXED_NOW
    assert events[4] == ("ingest", tmp_path, "snap-1")

    persisted_args = events[6][1]
    assert persisted_args["rule_version_id"] == result.rule_version_id
    assert persisted_args["snapshot_id"] is None
    assert persisted_args["declared_at"] is None
    assert persisted_args["period_context"] == {"declared_period": "2026-01"}

    assert result.snapshot_id == repository.last_snapshot_id
    assert result.run_id == repository.last_run_id
    assert result.rule_version_id == repository.last_rule_version_id
    assert result.snapshot_created is True
    assert result.run_status == "finalized"
    assert result.finalization_status == "finalized"
    assert result.finalized is True
    assert result.files_discovered == 1
    assert result.recognized_files == 1
    assert result.unsupported_files == 0
    assert result.files_passed == 1
    assert result.files_failed == 0
    assert result.raw_records_preserved == 1
    assert result.valid_records == 1
    assert result.invalid_records == 0
    assert result.rejected_records == 0
    assert result.released_records == 1
    assert result.technical_issue_count == 3
    assert result.observation_count == 0
    assert result.has_invalid_records is False


def test_use_case_selects_existing_current_configuration_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    rule_version_id = uuid.uuid4()
    repository = _FakeRepository(
        events,
        existing_by_label=_configuration_record(rule_version_id),
    )
    _install_fakes(monkeypatch, repository, events)

    result = IngestDirectoryUseCase(clock=_clock).execute(
        IngestDirectoryRequest(source_directory=tmp_path)
    )

    assert repository.insert_calls == []
    assert result.rule_version_id == rule_version_id
    assert repository.last_rule_version_id == rule_version_id


def test_use_case_selects_explicit_rule_version_without_lookup_or_create(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    rule_version_id = uuid.uuid4()
    repository = _FakeRepository(
        events,
        existing_by_id={rule_version_id: _configuration_record(rule_version_id)},
    )
    _install_fakes(monkeypatch, repository, events)

    result = IngestDirectoryUseCase(clock=_clock).execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            rule_version_id=rule_version_id,
        )
    )

    event_names = [event[0] for event in events]
    assert "lookup_config" not in event_names
    assert "insert_config" not in event_names
    assert "get_config" in event_names
    assert result.rule_version_id == rule_version_id


def test_use_case_rejects_missing_explicit_rule_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events)
    _install_fakes(monkeypatch, repository, events)

    with pytest.raises(IngestionExecutionError) as exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(
                source_directory=tmp_path,
                rule_version_id=uuid.uuid4(),
            )
        )

    assert exc_info.value.stage == "configuration"
    assert "not found" in str(exc_info.value)
    assert all(event[0] not in {"ingest", "persist_report"} for event in events)


def test_use_case_refuses_mismatched_existing_configuration_version(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(
        events,
        existing_by_label=_configuration_record(
            uuid.uuid4(),
            payload={"scope": "ingestion_validation", "changed": True},
        ),
    )
    _install_fakes(monkeypatch, repository, events)

    with pytest.raises(IngestionExecutionError) as exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(source_directory=tmp_path)
        )

    assert exc_info.value.stage == "configuration"
    assert repository.insert_calls == []
    assert all(event[0] not in {"ingest", "persist_report"} for event in events)


def test_use_case_reprocesses_explicit_existing_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    existing_snapshot_id = uuid.uuid4()
    repository = _FakeRepository(events)
    _install_fakes(monkeypatch, repository, events)

    result = IngestDirectoryUseCase(clock=_clock).execute(
        IngestDirectoryRequest(
            source_directory=tmp_path,
            snapshot_id=existing_snapshot_id,
        )
    )

    persisted_args = next(event[1] for event in events if event[0] == "persist_report")
    assert persisted_args["snapshot_id"] == existing_snapshot_id
    assert result.snapshot_id == existing_snapshot_id
    assert result.snapshot_created is False


def test_use_case_validates_input_before_initializing_database(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events)
    _install_fakes(monkeypatch, repository, events)

    with pytest.raises(IngestionExecutionError) as exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(source_directory=tmp_path / "missing")
        )

    assert exc_info.value.stage == "input_validation"
    assert events == []

    file_path = tmp_path / "not-a-directory.txt"
    file_path.write_text("x", encoding="utf-8")
    with pytest.raises(IngestionExecutionError) as file_exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(source_directory=file_path)
        )
    assert file_exc_info.value.stage == "input_validation"

    with pytest.raises(IngestionExecutionError) as blank_exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(source_directory=tmp_path, snapshot_reference="  ")
        )
    assert blank_exc_info.value.stage == "input_validation"

    with pytest.raises(IngestionExecutionError) as conflict_exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(
                source_directory=tmp_path,
                snapshot_id=uuid.uuid4(),
                snapshot_reference="cannot-combine",
            )
        )
    assert conflict_exc_info.value.stage == "input_validation"
    assert events == []


def test_use_case_wraps_ingestion_failure_and_does_not_persist(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events)
    _install_fakes(monkeypatch, repository, events)

    def failing_runner(path: Path, *, snapshot_reference: str | None = None):
        events.append(("ingest", path, snapshot_reference))
        raise RuntimeError("reader exploded")

    with pytest.raises(IngestionExecutionError) as exc_info:
        IngestDirectoryUseCase(
            clock=_clock,
            ingestion_runner=failing_runner,
        ).execute(IngestDirectoryRequest(source_directory=tmp_path))

    assert exc_info.value.stage == "ingestion"
    assert "reader exploded" in str(exc_info.value)
    assert isinstance(exc_info.value.__cause__, RuntimeError)
    event_names = [event[0] for event in events]
    assert "insert_config" in event_names
    assert "ingest" in event_names
    assert "persist_report" not in event_names
    assert "get_run" not in event_names


def test_use_case_wraps_persistence_failure_and_does_not_report_success(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events)
    persistence_error = IngestionPersistenceError("write failed")
    _install_fakes(
        monkeypatch,
        repository,
        events,
        adapter_error=persistence_error,
    )

    with pytest.raises(IngestionExecutionError) as exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(source_directory=tmp_path)
        )

    assert exc_info.value.stage == "persistence"
    assert "write failed" in str(exc_info.value)
    assert exc_info.value.__cause__ is persistence_error
    event_names = [event[0] for event in events]
    assert "persist_report" in event_names
    assert "get_run" not in event_names


def test_use_case_requires_verified_finalized_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _write_orders_file(tmp_path, [_valid_order()])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events, run_status="open")
    _install_fakes(monkeypatch, repository, events)

    with pytest.raises(IngestionExecutionError) as exc_info:
        IngestDirectoryUseCase(clock=_clock).execute(
            IngestDirectoryRequest(source_directory=tmp_path)
        )

    assert exc_info.value.stage == "persistence"
    assert "was not finalized" in str(exc_info.value)


def test_use_case_finalizes_run_containing_invalid_records(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    invalid_order = _valid_order()
    invalid_order["order_id"] = "ORD-2"
    invalid_order["order_amount"] = "12O.50"
    _write_orders_file(tmp_path, [_valid_order(), invalid_order])
    events: list[tuple[str, Any]] = []
    repository = _FakeRepository(events)
    _install_fakes(monkeypatch, repository, events)

    result = IngestDirectoryUseCase(clock=_clock).execute(
        IngestDirectoryRequest(source_directory=tmp_path)
    )

    assert result.finalized is True
    assert result.run_status == "finalized"
    assert result.invalid_records == 1
    assert result.valid_records == 1
    assert result.has_invalid_records is True
    assert result.technical_issue_count > 0
