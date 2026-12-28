"""Focused unit tests for canonicalization orchestration with in-memory fakes."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

import mizan.application.use_cases.canonicalize_ingestion_run as use_case_module
from mizan.application.use_cases import (
    CanonicalizationExecutionError,
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
)
from mizan.infrastructure.database.repositories.canonicalization import (
    CanonicalizationFinalization,
    CanonicalizationRunRecord,
    EligibleRecord,
)
from mizan.infrastructure.database.repositories.ingestion import (
    ProcessingRunRecord,
    RuleConfigurationVersionRecord,
)
from mizan.infrastructure.database.repositories.mapping_configuration import (
    MappingConfigurationVersionRecord,
)
from mizan.infrastructure.ingestion.schemas import (
    INGESTION_SCHEMA_VERSION,
    ORDERS,
)
from mizan.infrastructure.persistence import build_ingestion_configuration_payload
from mizan.infrastructure.processing import build_baseline_mapping_payload

pytestmark = pytest.mark.unit

START = datetime(2026, 2, 1, tzinfo=UTC)


class _Clock:
    def __init__(self) -> None:
        self._current = START

    def __call__(self) -> datetime:
        value = self._current
        self._current += timedelta(seconds=1)
        return value


def _order_cells(**overrides: str) -> tuple[str, ...]:
    values = {
        "order_id": "ORD-1",
        "order_reference": "NS-REF-1",
        "order_created_at": "2026-01-05T10:00:00Z",
        "order_status": "confirmed",
        "order_amount": "100.00",
        "currency": "EGP",
    }
    values.update(overrides)
    return tuple(values[field.name] for field in ORDERS.fields)


def _eligible(
    *,
    cells: tuple[str, ...] | None = None,
    header: tuple[str, ...] | None = None,
    source_category: str | None = ORDERS.source_category.value,
    file_id: uuid.UUID | None = None,
    ordinal: int = 1,
) -> EligibleRecord:
    return EligibleRecord(
        raw_record_id=uuid.uuid4(),
        validation_result_id=uuid.uuid4(),
        snapshot_id=uuid.uuid4(),
        snapshot_reference="snap-001",
        file_id=file_id or uuid.uuid4(),
        file_ordinal=1,
        file_name=ORDERS.file_name,
        source_category=source_category,
        extracted_header=ORDERS.column_names if header is None else header,
        record_ordinal=ordinal,
        source_row_number=ordinal + 1,
        cells=_order_cells() if cells is None else cells,
    )


class _FakeIngestionRepository:
    def __init__(
        self,
        events: list[tuple[str, Any]],
        *,
        payload: dict[str, object] | None = None,
    ) -> None:
        self.events = events
        self.payload = build_ingestion_configuration_payload() if payload is None else payload
        self.run_id = uuid.uuid4()
        self.snapshot_id = uuid.uuid4()
        self.rule_version_id = uuid.uuid4()

    def get_run(self, run_id: uuid.UUID) -> ProcessingRunRecord | None:
        self.events.append(("get_run", run_id))
        return ProcessingRunRecord(
            run_id=run_id,
            snapshot_id=self.snapshot_id,
            rule_version_id=self.rule_version_id,
            started_at=START,
            run_status="finalized",
            finalized_at=START,
        )

    def get_rule_configuration_version(
        self,
        rule_version_id: uuid.UUID,
    ) -> RuleConfigurationVersionRecord | None:
        self.events.append(("get_config", rule_version_id))
        return RuleConfigurationVersionRecord(
            rule_version_id=rule_version_id,
            version_label="ingestion-v1",
            configuration_format_version=INGESTION_SCHEMA_VERSION,
            definition_payload=self.payload,
            provisional_label=INGESTION_SCHEMA_VERSION,
            declared_at=START,
        )


class _FakeCanonicalizationRepository:
    def __init__(
        self,
        events: list[tuple[str, Any]],
        *,
        eligible: tuple[EligibleRecord, ...],
        mapping_version_id: uuid.UUID,
    ) -> None:
        self.events = events
        self.eligible = eligible
        self.mapping_version_id = mapping_version_id
        self.run_id = uuid.uuid4()
        self.ingestion_run_id: uuid.UUID | None = None
        self.failure_outcomes: list[Any] = []

    def create_run(
        self,
        *,
        ingestion_run_id: uuid.UUID,
        mapping_version_id: uuid.UUID,
        started_at: datetime,
    ) -> CanonicalizationRunRecord:
        self.events.append(("create_run", ingestion_run_id, mapping_version_id, started_at))
        assert mapping_version_id == self.mapping_version_id
        self.ingestion_run_id = ingestion_run_id
        return CanonicalizationRunRecord(
            canonicalization_run_id=self.run_id,
            ingestion_run_id=ingestion_run_id,
            mapping_version_id=mapping_version_id,
            started_at=started_at,
            run_status="RUNNING",
            finalized_at=None,
        )

    def list_eligible_records(
        self,
        ingestion_run_id: uuid.UUID,
    ) -> tuple[EligibleRecord, ...]:
        self.events.append(("list_eligible", ingestion_run_id))
        return self.eligible

    def insert_failed_outcome(self, *, outcome: Any) -> None:
        self.events.append(("insert_failed_outcome", outcome.source_record_id))
        self.failure_outcomes.append(outcome)

    def finalize_run(
        self,
        *,
        canonicalization_run_id: uuid.UUID,
        finalized_at: datetime,
    ) -> CanonicalizationFinalization:
        self.events.append(("finalize_run", canonicalization_run_id))
        assert canonicalization_run_id == self.run_id
        failures = len(self.failure_outcomes)
        successes = sum(1 for event in self.events if event[0] == "insert_successful_record")
        eligible = len(self.eligible)
        if eligible == 0 or failures == 0:
            status = "COMPLETED"
        elif successes > 0:
            status = "PARTIALLY_COMPLETED"
        else:
            status = "FAILED"
        return CanonicalizationFinalization(
            canonicalization_run_id=self.run_id,
            ingestion_run_id=self.ingestion_run_id
            if self.ingestion_run_id is not None
            else uuid.uuid4(),
            mapping_version_id=self.mapping_version_id,
            run_status=status,
            finalized_at=finalized_at,
            eligible_records=eligible,
            successful_records=successes,
            failed_records=failures,
            canonical_records=successes,
        )


class _FakeCanonicalRecordRepository:
    def __init__(
        self,
        events: list[tuple[str, Any]],
        *,
        fail_on_call: int | None = None,
    ) -> None:
        self.events = events
        self.fail_on_call = fail_on_call
        self.calls: list[dict[str, Any]] = []

    def insert_successful_record(
        self,
        *,
        canonical_record: Any,
        details: list[Any],
        outcome: Any,
    ) -> None:
        self.calls.append(
            {
                "canonical_record": canonical_record,
                "details": details,
                "outcome": outcome,
            }
        )
        self.events.append(("insert_successful_record", canonical_record.source_record_id))
        if self.fail_on_call is not None and len(self.calls) == self.fail_on_call:
            raise RuntimeError("simulated persistence failure")


def _install_fakes(
    monkeypatch: pytest.MonkeyPatch,
    *,
    events: list[tuple[str, Any]],
    eligible: tuple[EligibleRecord, ...],
    payload: dict[str, object] | None = None,
    fail_success_on_call: int | None = None,
):
    mapping_version_id = uuid.uuid4()
    mapping = MappingConfigurationVersionRecord(
        mapping_version_id=mapping_version_id,
        version_label="canonical-mapping-1",
        configuration_format_version="1",
        definition_payload=build_baseline_mapping_payload(),
        definition_sha256="0" * 64,
        declared_at=START,
    )
    factory = object()
    ingestion_repository = _FakeIngestionRepository(events, payload=payload)
    canonicalization_repository = _FakeCanonicalizationRepository(
        events,
        eligible=eligible,
        mapping_version_id=mapping_version_id,
    )
    record_repository = _FakeCanonicalRecordRepository(
        events,
        fail_on_call=fail_success_on_call,
    )

    class _FakeResolver:
        def __init__(self, repository: Any, *, clock: Any) -> None:
            assert repository is mapping_repository
            assert clock is not None

        def resolve(self, mapping_version_id: uuid.UUID | None = None) -> Any:
            events.append(("resolve_mapping", mapping_version_id))
            assert mapping_version_id == _install_fakes.requested_mapping_id
            return mapping

    mapping_repository = object()
    _install_fakes.requested_mapping_id = mapping_version_id

    monkeypatch.setattr(
        use_case_module,
        "get_session_factory",
        lambda: factory,
    )
    monkeypatch.setattr(
        use_case_module,
        "MappingConfigurationRepository",
        lambda received: events.append(("mapping_repository", received)) or mapping_repository,
    )
    monkeypatch.setattr(
        use_case_module,
        "BaselineMappingResolver",
        _FakeResolver,
    )
    monkeypatch.setattr(
        use_case_module,
        "IngestionRepository",
        lambda received: ingestion_repository,
    )
    monkeypatch.setattr(
        use_case_module,
        "CanonicalizationRepository",
        lambda received: canonicalization_repository,
    )
    monkeypatch.setattr(
        use_case_module,
        "CanonicalRecordRepository",
        lambda received: record_repository,
    )
    return (
        mapping_version_id,
        canonicalization_repository,
        record_repository,
        factory,
    )


def test_use_case_executes_preflight_records_and_finalization_in_order(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[tuple[str, Any]] = []
    file_id = uuid.uuid4()
    success = _eligible(file_id=file_id, ordinal=1)
    failure = _eligible(cells=_order_cells()[:-1], file_id=file_id, ordinal=2)
    mapping_version_id, run_repository, record_repository, factory = _install_fakes(
        monkeypatch,
        events=events,
        eligible=(success, failure),
    )

    use_case = CanonicalizeIngestionRunUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=_Clock(),
    )
    result = use_case.execute(
        CanonicalizeIngestionRunRequest(
            ingestion_run_id=uuid.uuid4(),
            mapping_version_id=mapping_version_id,
        )
    )

    names = [event[0] for event in events]
    assert names == [
        "mapping_repository",
        "resolve_mapping",
        "create_run",
        "get_run",
        "get_config",
        "list_eligible",
        "insert_successful_record",
        "insert_failed_outcome",
        "finalize_run",
    ]
    assert result.run_status == "PARTIALLY_COMPLETED"
    assert result.finalized is True
    assert result.canonicalization_run_id == run_repository.run_id
    assert result.eligible_records == 2
    assert result.successful_records == 1
    assert result.failed_records == 1
    assert result.canonical_records == 1

    persisted = record_repository.calls[0]
    assert persisted["canonical_record"].source_record_id == success.raw_record_id
    assert persisted["outcome"].outcome == "CANONICALIZED"
    assert (
        persisted["details"][0].canonical_record_id
        == persisted["canonical_record"].canonical_record_id
    )
    failed_outcome = run_repository.failure_outcomes[0]
    assert failed_outcome.source_record_id == failure.raw_record_id
    assert failed_outcome.outcome == "TRANSFORMATION_FAILED"
    assert failed_outcome.canonical_record_id is None
    assert failed_outcome.failure_stage == "parsing"
    assert failed_outcome.failure_code
    assert failed_outcome.failure_message


def test_use_case_preflight_failure_leaves_created_run_without_outcomes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[tuple[str, Any]] = []
    incompatible = _eligible(header=tuple(reversed(ORDERS.column_names)))
    mapping_version_id, run_repository, record_repository, factory = _install_fakes(
        monkeypatch,
        events=events,
        eligible=(incompatible,),
    )

    use_case = CanonicalizeIngestionRunUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=_Clock(),
    )
    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        use_case.execute(
            CanonicalizeIngestionRunRequest(
                ingestion_run_id=uuid.uuid4(),
                mapping_version_id=mapping_version_id,
            )
        )

    error = exc_info.value
    assert error.stage == "preflight"
    assert error.canonicalization_run_id == run_repository.run_id
    assert record_repository.calls == []
    assert run_repository.failure_outcomes == []
    assert "finalize_run" not in {event[0] for event in events}


def test_use_case_missing_explicit_schema_version_is_run_level_preflight_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[tuple[str, Any]] = []
    payload = build_ingestion_configuration_payload()
    payload.pop("ingestion_schema_version")
    mapping_version_id, run_repository, record_repository, factory = _install_fakes(
        monkeypatch,
        events=events,
        eligible=(_eligible(),),
        payload=payload,
    )

    use_case = CanonicalizeIngestionRunUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=_Clock(),
    )
    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        use_case.execute(
            CanonicalizeIngestionRunRequest(
                ingestion_run_id=uuid.uuid4(),
                mapping_version_id=mapping_version_id,
            )
        )

    assert exc_info.value.stage == "preflight"
    assert exc_info.value.canonicalization_run_id == run_repository.run_id
    assert "list_eligible" not in {event[0] for event in events}
    assert record_repository.calls == []
    assert "finalize_run" not in {event[0] for event in events}


def test_use_case_record_processing_failure_stops_loop_and_preserves_prior_commit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    events: list[tuple[str, Any]] = []
    first = _eligible(ordinal=1)
    second = _eligible(ordinal=2)
    third = _eligible(ordinal=3)
    mapping_version_id, run_repository, record_repository, factory = _install_fakes(
        monkeypatch,
        events=events,
        eligible=(first, second, third),
        fail_success_on_call=2,
    )

    use_case = CanonicalizeIngestionRunUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=_Clock(),
    )
    with pytest.raises(CanonicalizationExecutionError) as exc_info:
        use_case.execute(
            CanonicalizeIngestionRunRequest(
                ingestion_run_id=uuid.uuid4(),
                mapping_version_id=mapping_version_id,
            )
        )

    error = exc_info.value
    assert error.stage == "record_processing"
    assert error.canonicalization_run_id == run_repository.run_id
    assert "simulated persistence failure" in str(error)
    assert [call["canonical_record"].source_record_id for call in record_repository.calls] == [
        first.raw_record_id,
        second.raw_record_id,
    ]
    assert third.raw_record_id not in {
        event[1] for event in events if event[0] == "insert_successful_record"
    }
    assert run_repository.failure_outcomes == []
    assert "finalize_run" not in {event[0] for event in events}
