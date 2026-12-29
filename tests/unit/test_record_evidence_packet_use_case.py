"""Focused unit tests for the Evidence Packet recording use case."""

from __future__ import annotations

import dataclasses
import importlib
import uuid
from datetime import UTC, datetime
from typing import Any

import pytest

from mizan.application.use_cases import (
    EvidencePacketMarkerInput,
    EvidencePacketRecordingError,
    EvidencePacketRecordingResult,
    EvidencePacketReferenceInput,
    RecordEvidencePacketRequest,
    RecordEvidencePacketUseCase,
    record_evidence_packet,
)
from mizan.domain.matching.contracts import (
    EvidenceMarkerKind,
    EvidenceTargetKind,
    MatchingContractError,
)
from mizan.infrastructure.database.repositories.matching import (
    MatchingIntegrityError,
    MatchingRunRecord,
)

pytestmark = pytest.mark.unit

use_case_module = importlib.import_module("mizan.application.use_cases.record_evidence_packet")

NOW = datetime(2026, 8, 1, 12, 30, tzinfo=UTC)
PACKET_ID = uuid.UUID(int=100)
RUN_ID = uuid.UUID(int=200)
OUTCOME_ID = uuid.UUID(int=300)
UNIT_ID = uuid.UUID(int=400)


class _FakeMatchingRepository:
    """Capture evidence packet persistence calls and return configured run state."""

    def __init__(
        self,
        *,
        run: MatchingRunRecord | None = None,
        get_run_error: Exception | None = None,
        record_error: Exception | None = None,
    ) -> None:
        self.run = run
        self._get_run_error = get_run_error
        self._record_error = record_error
        self.received_factory: Any = None
        self.get_run_calls: list[uuid.UUID] = []
        self.packets: list[Any] = []

    def __call__(self, session_factory: Any) -> _FakeMatchingRepository:
        self.received_factory = session_factory
        return self

    def get_run(self, matching_run_id: uuid.UUID) -> MatchingRunRecord | None:
        self.get_run_calls.append(matching_run_id)
        if self._get_run_error is not None:
            raise self._get_run_error
        if self.run is not None and self.run.matching_run_id == matching_run_id:
            return self.run
        return None

    def record_evidence_packet(self, packet: Any) -> None:
        self.packets.append(packet)
        if self._record_error is not None:
            raise self._record_error


def _run(
    matching_run_id: uuid.UUID = RUN_ID,
    *,
    status: str = "RUNNING",
    finalized_at: datetime | None = None,
) -> MatchingRunRecord:
    return MatchingRunRecord(
        matching_run_id=matching_run_id,
        snapshot_id=uuid.uuid4(),
        ingestion_run_id=uuid.uuid4(),
        canonicalization_run_id=uuid.uuid4(),
        rule_version_id=uuid.uuid4(),
        rule_version_label="matching-rules-1",
        rule_version_provisional_label=None,
        declared_boundaries=("orders_to_payments",),
        run_status=status,
        started_at=NOW,
        finalized_at=finalized_at,
    )


def _install(
    monkeypatch: pytest.MonkeyPatch,
    repository: _FakeMatchingRepository,
) -> _FakeMatchingRepository:
    monkeypatch.setattr(use_case_module, "MatchingRepository", repository)
    return repository


def _reference(
    *,
    target_kind: EvidenceTargetKind | str = EvidenceTargetKind.CANONICAL_RECORD,
    target_id: uuid.UUID | None = None,
    cited_location: str | None = "Orders row 2, Order ID",
    cited_value_context: str | None = "ORD-1001",
) -> EvidencePacketReferenceInput:
    return EvidencePacketReferenceInput(
        target_kind=target_kind,
        target_id=target_id or uuid.uuid4(),
        cited_location=cited_location,
        cited_value_context=cited_value_context,
    )


def _marker(
    *,
    marker_kind: EvidenceMarkerKind | str = EvidenceMarkerKind.UNAVAILABLE,
    marker_context: str = "bank reference was not supplied",
    related_reference_index: int | None = 0,
) -> EvidencePacketMarkerInput:
    return EvidencePacketMarkerInput(
        marker_kind=marker_kind,
        marker_context=marker_context,
        related_reference_index=related_reference_index,
    )


def _request(
    *,
    matching_run_id: uuid.UUID = RUN_ID,
    boundary_outcome_id: uuid.UUID = OUTCOME_ID,
    references: tuple[EvidencePacketReferenceInput, ...] = (),
    markers: tuple[EvidencePacketMarkerInput, ...] = (),
) -> RecordEvidencePacketRequest:
    return RecordEvidencePacketRequest(
        matching_run_id=matching_run_id,
        boundary_outcome_id=boundary_outcome_id,
        references=references,
        markers=markers,
    )


def test_valid_packet_with_references_and_markers_is_recorded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    factory = object()
    clock_calls = 0

    def clock() -> datetime:
        nonlocal clock_calls
        clock_calls += 1
        return NOW

    first_target = uuid.uuid4()
    second_target = uuid.uuid4()
    request = _request(
        references=(
            _reference(
                target_kind="canonical_record",
                target_id=first_target,
                cited_location="Orders row 2",
                cited_value_context="ORD-1001",
            ),
            _reference(
                target_kind=EvidenceTargetKind.RAW_SOURCE_RECORD,
                target_id=second_target,
                cited_location=None,
                cited_value_context=None,
            ),
        ),
        markers=(
            _marker(
                marker_kind="unavailable",
                marker_context="bank reference was not supplied",
                related_reference_index=1,
            ),
            _marker(
                marker_kind=EvidenceMarkerKind.MISSING,
                marker_context="no settlement line detail",
                related_reference_index=None,
            ),
        ),
    )

    result = RecordEvidencePacketUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=clock,
        id_factory=lambda: PACKET_ID,
    ).execute(request)

    assert repository.received_factory is factory
    assert repository.get_run_calls == [RUN_ID]
    assert len(repository.packets) == 1
    packet = repository.packets[0]
    assert packet.evidence_packet_id == PACKET_ID
    assert packet.run_id == RUN_ID
    assert packet.boundary_outcome_id == OUTCOME_ID
    assert packet.assembled_at == NOW
    assert [reference.target_kind for reference in packet.references] == [
        EvidenceTargetKind.CANONICAL_RECORD,
        EvidenceTargetKind.RAW_SOURCE_RECORD,
    ]
    assert [reference.target_id for reference in packet.references] == [first_target, second_target]
    assert packet.references[0].cited_location == "Orders row 2"
    assert packet.references[0].cited_value_context == "ORD-1001"
    assert packet.references[1].cited_location is None
    assert packet.references[1].cited_value_context is None
    assert [marker.marker_kind for marker in packet.markers] == [
        EvidenceMarkerKind.UNAVAILABLE,
        EvidenceMarkerKind.MISSING,
    ]
    assert [marker.related_reference_index for marker in packet.markers] == [1, None]
    assert clock_calls == 1
    assert result == EvidencePacketRecordingResult(
        evidence_packet_id=PACKET_ID,
        matching_run_id=RUN_ID,
        boundary_outcome_id=OUTCOME_ID,
        assembled_at=NOW,
    )


def test_empty_packet_is_accepted(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    result = RecordEvidencePacketUseCase(
        session_factory=object(),  # type: ignore[arg-type]
        clock=lambda: NOW,
        id_factory=lambda: PACKET_ID,
    ).execute(_request())

    assert len(repository.packets) == 1
    assert repository.packets[0].references == ()
    assert repository.packets[0].markers == ()
    assert result.evidence_packet_id == PACKET_ID


def test_request_contract_has_no_outcome_or_generation_fields() -> None:
    fields = {field.name for field in dataclasses.fields(RecordEvidencePacketRequest)}
    assert fields == {"matching_run_id", "boundary_outcome_id", "references", "markers"}
    assert "disposition" not in fields
    assert "disposition_provenance" not in fields
    assert "evidence_packet_id" not in fields
    assert "assembled_at" not in fields
    result_fields = {field.name for field in dataclasses.fields(EvidencePacketRecordingResult)}
    assert result_fields == {
        "evidence_packet_id",
        "matching_run_id",
        "boundary_outcome_id",
        "assembled_at",
    }


def test_wrong_request_type_is_rejected_before_database_access(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(object())  # type: ignore[arg-type]

    assert excinfo.value.stage == "request_validation"
    assert repository.get_run_calls == []
    assert repository.packets == []


@pytest.mark.parametrize("field_name", ["matching_run_id", "boundary_outcome_id"])
@pytest.mark.parametrize("bad_value", ["not-a-uuid", 123, None])
def test_invalid_request_identifiers_are_rejected(
    monkeypatch: pytest.MonkeyPatch,
    field_name: str,
    bad_value: object,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    values: dict[str, Any] = {
        "matching_run_id": RUN_ID,
        "boundary_outcome_id": OUTCOME_ID,
    }
    values[field_name] = bad_value
    request = RecordEvidencePacketRequest(**values)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert repository.get_run_calls == []


@pytest.mark.parametrize(
    "bad_sequence",
    ["not-a-sequence", b"bytes", bytearray(b"bytes"), 123, None],
)
@pytest.mark.parametrize("field_name", ["references", "markers"])
def test_references_and_markers_must_be_supported_sequences(
    monkeypatch: pytest.MonkeyPatch,
    field_name: str,
    bad_sequence: object,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request()
    object.__setattr__(request, field_name, bad_sequence)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.matching_run_id == RUN_ID
    assert excinfo.value.boundary_outcome_id == OUTCOME_ID
    assert repository.get_run_calls == []


def test_invalid_reference_element_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(references=("not-an-input",))  # type: ignore[arg-type]

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.reference_index == 0
    assert repository.get_run_calls == []


def test_invalid_marker_element_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(markers=("not-an-input",))  # type: ignore[arg-type]

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.marker_index == 0
    assert repository.get_run_calls == []


@pytest.mark.parametrize(
    ("overrides", "expected_reference_index"),
    [
        ({"target_id": "not-a-uuid"}, 0),
        ({"cited_location": 123}, 0),
        ({"cited_value_context": ["value"]}, 0),
    ],
)
def test_invalid_reference_fields_are_rejected_at_request_validation(
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, Any],
    expected_reference_index: int,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    valid = _reference()
    values = dataclasses.asdict(valid)
    values.update(overrides)
    bad_reference = EvidencePacketReferenceInput(**values)
    request = _request(references=(bad_reference,))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.reference_index == expected_reference_index
    assert repository.get_run_calls == []


@pytest.mark.parametrize(
    ("overrides", "expected_marker_index"),
    [
        ({"marker_context": None}, 0),
        ({"marker_context": 123}, 0),
        ({"related_reference_index": "0"}, 0),
        ({"related_reference_index": 1.5}, 0),
        ({"related_reference_index": True}, 0),
        ({"related_reference_index": False}, 0),
    ],
)
def test_invalid_marker_fields_are_rejected_at_request_validation(
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, Any],
    expected_marker_index: int,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    valid = _marker()
    values = dataclasses.asdict(valid)
    values.update(overrides)
    bad_marker = EvidencePacketMarkerInput(**values)
    request = _request(references=(_reference(),), markers=(bad_marker,))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.marker_index == expected_marker_index
    assert repository.get_run_calls == []


def test_unknown_target_kind_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(references=(_reference(target_kind="bank_transaction"),))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.reference_index == 0
    assert "bank_transaction" in str(excinfo.value)
    assert repository.get_run_calls == []


def test_unknown_marker_kind_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(markers=(_marker(marker_kind="assumed"),))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "request_validation"
    assert excinfo.value.marker_index == 0
    assert "assumed" in str(excinfo.value)
    assert repository.get_run_calls == []


def test_blank_marker_context_is_translated_to_packet_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(markers=(_marker(marker_context="   "),))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "packet_validation"
    assert excinfo.value.marker_index == 0
    assert repository.get_run_calls == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"cited_location": "   "},
        {"cited_value_context": "   "},
    ],
)
def test_blank_cited_fields_are_translated_to_packet_validation(
    monkeypatch: pytest.MonkeyPatch,
    overrides: dict[str, Any],
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    values = dataclasses.asdict(_reference())
    values.update(overrides)
    request = _request(references=(EvidencePacketReferenceInput(**values),))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "packet_validation"
    assert excinfo.value.reference_index == 0
    assert repository.get_run_calls == []


def test_negative_marker_reference_index_is_translated_to_packet_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(
        references=(_reference(),),
        markers=(_marker(related_reference_index=-1),),
    )

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "packet_validation"
    assert excinfo.value.marker_index == 0
    assert repository.get_run_calls == []


def test_out_of_range_marker_reference_index_is_translated_to_packet_validation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    request = _request(
        references=(_reference(),),
        markers=(
            _marker(related_reference_index=0),
            _marker(related_reference_index=1),
        ),
    )

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(request)

    assert excinfo.value.stage == "packet_validation"
    assert excinfo.value.marker_index == 1
    assert "related_reference_index" in str(excinfo.value)
    assert repository.get_run_calls == [RUN_ID]
    assert repository.packets == []


def test_invalid_injected_packet_id_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: NOW,
            id_factory=lambda: "not-a-uuid",  # type: ignore[return-value,arg-type]
        ).execute(_request())

    assert excinfo.value.stage == "packet_validation"
    assert "id_factory" in str(excinfo.value)
    assert repository.packets == []


def test_invalid_injected_timestamp_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: "not-a-datetime",  # type: ignore[return-value,arg-type]
            id_factory=lambda: PACKET_ID,
        ).execute(_request())

    assert excinfo.value.stage == "packet_validation"
    assert "datetime" in str(excinfo.value)
    assert repository.packets == []


def test_timezone_naive_injected_timestamp_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: datetime(2026, 8, 1, 12, 30),
            id_factory=lambda: PACKET_ID,
        ).execute(_request())

    assert excinfo.value.stage == "packet_validation"
    assert "time zone" in str(excinfo.value)
    assert repository.packets == []


def test_missing_run_is_reported_at_run_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run(uuid.uuid4())))

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(_request())

    assert excinfo.value.stage == "run_resolution"
    assert excinfo.value.matching_run_id == RUN_ID
    assert excinfo.value.boundary_outcome_id == OUTCOME_ID
    assert "not found" in str(excinfo.value)
    assert repository.packets == []


def test_run_lookup_failure_is_reported_at_run_resolution(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(
        monkeypatch,
        _FakeMatchingRepository(get_run_error=MatchingIntegrityError("lookup failed")),
    )

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(_request())

    assert excinfo.value.stage == "run_resolution"
    assert "lookup failed" in str(excinfo.value)
    assert repository.packets == []


@pytest.mark.parametrize(
    ("status", "finalized_at"),
    [
        ("COMPLETED", NOW),
        ("PARTIALLY_COMPLETED", NOW),
        ("FAILED", NOW),
        ("RUNNING", NOW),
    ],
)
def test_non_running_or_finalized_run_is_rejected(
    monkeypatch: pytest.MonkeyPatch,
    status: str,
    finalized_at: datetime,
) -> None:
    repository = _install(
        monkeypatch,
        _FakeMatchingRepository(run=_run(status=status, finalized_at=finalized_at)),
    )

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(session_factory=object()).execute(_request())

    assert excinfo.value.stage == "run_resolution"
    assert status in str(excinfo.value)
    assert repository.packets == []


def test_persistence_error_is_translated(monkeypatch: pytest.MonkeyPatch) -> None:
    repository = _install(
        monkeypatch,
        _FakeMatchingRepository(
            run=_run(),
            record_error=MatchingIntegrityError("boundary outcome not found"),
        ),
    )

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: NOW,
            id_factory=lambda: PACKET_ID,
        ).execute(_request())

    assert excinfo.value.stage == "persistence"
    assert excinfo.value.matching_run_id == RUN_ID
    assert excinfo.value.boundary_outcome_id == OUTCOME_ID
    assert "boundary outcome not found" in str(excinfo.value)
    assert len(repository.packets) == 1
    assert repository.packets[0].evidence_packet_id == PACKET_ID


def test_unexpected_persistence_exception_is_translated(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(
        monkeypatch,
        _FakeMatchingRepository(run=_run(), record_error=RuntimeError("database exploded")),
    )

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase(
            session_factory=object(),  # type: ignore[arg-type]
            clock=lambda: NOW,
            id_factory=lambda: PACKET_ID,
        ).execute(_request())

    assert excinfo.value.stage == "persistence"
    assert "database exploded" in str(excinfo.value)
    assert len(repository.packets) == 1


def test_database_initialization_failure_is_reported(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    def fail_factory() -> Any:
        raise MatchingContractError("no database settings")

    monkeypatch.setattr(use_case_module, "get_session_factory", fail_factory)

    with pytest.raises(EvidencePacketRecordingError) as excinfo:
        RecordEvidencePacketUseCase().execute(_request())

    assert excinfo.value.stage == "database_initialization"
    assert excinfo.value.matching_run_id == RUN_ID
    assert excinfo.value.boundary_outcome_id == OUTCOME_ID
    assert repository.get_run_calls == []


def test_injected_session_factory_clock_and_id_factory_are_used(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))
    factory = object()
    clock = lambda: NOW  # noqa: E731
    id_factory = lambda: PACKET_ID  # noqa: E731

    result = RecordEvidencePacketUseCase(
        session_factory=factory,  # type: ignore[arg-type]
        clock=clock,
        id_factory=id_factory,
    ).execute(_request())

    assert repository.received_factory is factory
    assert repository.packets[0].assembled_at == NOW
    assert repository.packets[0].evidence_packet_id == PACKET_ID
    assert result.assembled_at == NOW


def test_default_dependencies_generate_uuid_and_timezone_aware_timestamp(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    result = RecordEvidencePacketUseCase(
        session_factory=object(),  # type: ignore[arg-type]
    ).execute(_request())

    assert isinstance(result.evidence_packet_id, uuid.UUID)
    assert result.assembled_at.tzinfo is not None
    assert repository.packets[0].evidence_packet_id == result.evidence_packet_id
    assert repository.packets[0].assembled_at == result.assembled_at


def test_convenience_function_uses_injected_dependencies(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = _install(monkeypatch, _FakeMatchingRepository(run=_run()))

    result = record_evidence_packet(
        _request(references=(_reference(),)),
        session_factory=object(),  # type: ignore[arg-type]
        clock=lambda: NOW,
        id_factory=lambda: PACKET_ID,
    )

    assert result.evidence_packet_id == PACKET_ID
    assert result.matching_run_id == RUN_ID
    assert result.boundary_outcome_id == OUTCOME_ID
    assert len(repository.packets) == 1


def test_public_exports_are_available() -> None:
    import mizan.application.use_cases as use_cases

    for name in (
        "EvidencePacketReferenceInput",
        "EvidencePacketMarkerInput",
        "RecordEvidencePacketRequest",
        "EvidencePacketRecordingResult",
        "EvidencePacketRecordingError",
        "RecordEvidencePacketUseCase",
        "record_evidence_packet",
    ):
        assert name in use_cases.__all__
        assert getattr(use_cases, name) is not None
