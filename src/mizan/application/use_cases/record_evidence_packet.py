"""Application use case for recording one boundary outcome evidence packet.

The use case validates and normalizes caller-supplied evidence references and
markers, constructs the existing domain Evidence Packet contract, resolves the
target matching run, and delegates persistence to the existing repository
method. It never evaluates matching, interprets evidence sufficiency, or
modifies the associated Boundary Outcome.

Evidence packets are recording artifacts only. A complete or partial packet
does not prove evidence sufficiency, matching correctness, or a financial
conclusion.
"""

from __future__ import annotations

import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.matching.contracts import (
    EvidenceMarker,
    EvidenceMarkerKind,
    EvidencePacket,
    EvidenceReference,
    EvidenceTargetKind,
    MatchingContractError,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.matching import (
    MatchingPersistenceError,
    MatchingRepository,
)


class EvidencePacketRecordingError(RuntimeError):
    """Raised when an evidence packet cannot be validated or recorded."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID | None = None,
        boundary_outcome_id: uuid.UUID | None = None,
        reference_index: int | None = None,
        marker_index: int | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id
        self.boundary_outcome_id = boundary_outcome_id
        self.reference_index = reference_index
        self.marker_index = marker_index


@dataclass(frozen=True)
class EvidencePacketReferenceInput:
    """One reference supplied for an evidence packet."""

    target_kind: EvidenceTargetKind | str
    target_id: uuid.UUID
    cited_location: str | None = None
    cited_value_context: str | None = None


@dataclass(frozen=True)
class EvidencePacketMarkerInput:
    """One explicit evidence marker supplied for an evidence packet."""

    marker_kind: EvidenceMarkerKind | str
    marker_context: str
    related_reference_index: int | None = None


@dataclass(frozen=True)
class RecordEvidencePacketRequest:
    """Evidence references and markers for one existing boundary outcome."""

    matching_run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    references: tuple[EvidencePacketReferenceInput, ...] = ()
    markers: tuple[EvidencePacketMarkerInput, ...] = ()


@dataclass(frozen=True)
class EvidencePacketRecordingResult:
    """Identity and association of one recorded evidence packet."""

    evidence_packet_id: uuid.UUID
    matching_run_id: uuid.UUID
    boundary_outcome_id: uuid.UUID
    assembled_at: datetime


def _supported_sequence(value: object) -> bool:
    """Return True for a real sequence, never a string or bytes-like value."""
    return isinstance(value, Sequence) and not isinstance(value, str | bytes | bytearray)


def _error(
    message: str,
    *,
    stage: str,
    request: object,
    reference_index: int | None = None,
    marker_index: int | None = None,
) -> EvidencePacketRecordingError:
    matching_run_id = None
    boundary_outcome_id = None
    if isinstance(request, RecordEvidencePacketRequest):
        if isinstance(request.matching_run_id, uuid.UUID):
            matching_run_id = request.matching_run_id
        if isinstance(request.boundary_outcome_id, uuid.UUID):
            boundary_outcome_id = request.boundary_outcome_id
    return EvidencePacketRecordingError(
        message,
        stage=stage,
        matching_run_id=matching_run_id,
        boundary_outcome_id=boundary_outcome_id,
        reference_index=reference_index,
        marker_index=marker_index,
    )


def _validate_request_shape(request: object) -> RecordEvidencePacketRequest:
    if not isinstance(request, RecordEvidencePacketRequest):
        raise _error(
            "request must be a RecordEvidencePacketRequest",
            stage="request_validation",
            request=request,
        )
    if not isinstance(request.matching_run_id, uuid.UUID):
        raise _error(
            "matching_run_id must be a UUID",
            stage="request_validation",
            request=request,
        )
    if not isinstance(request.boundary_outcome_id, uuid.UUID):
        raise _error(
            "boundary_outcome_id must be a UUID",
            stage="request_validation",
            request=request,
        )
    if not _supported_sequence(request.references):
        raise _error(
            "references must be a supported sequence",
            stage="request_validation",
            request=request,
        )
    if not _supported_sequence(request.markers):
        raise _error(
            "markers must be a supported sequence",
            stage="request_validation",
            request=request,
        )
    return request


def _normalise_reference_inputs(
    request: RecordEvidencePacketRequest,
) -> tuple[tuple[EvidenceTargetKind, uuid.UUID, str | None, str | None], ...]:
    normalised: list[tuple[EvidenceTargetKind, uuid.UUID, str | None, str | None]] = []
    for reference_index, reference in enumerate(request.references):
        if not isinstance(reference, EvidencePacketReferenceInput):
            raise _error(
                f"reference {reference_index}: expected EvidencePacketReferenceInput",
                stage="request_validation",
                request=request,
                reference_index=reference_index,
            )
        try:
            target_kind = EvidenceTargetKind(reference.target_kind)
        except (TypeError, ValueError) as exc:
            raise _error(
                f"reference {reference_index}: unknown evidence target kind "
                f"{reference.target_kind!r}",
                stage="request_validation",
                request=request,
                reference_index=reference_index,
            ) from exc
        if not isinstance(reference.target_id, uuid.UUID):
            raise _error(
                f"reference {reference_index}: target_id must be a UUID",
                stage="request_validation",
                request=request,
                reference_index=reference_index,
            )
        if reference.cited_location is not None and not isinstance(reference.cited_location, str):
            raise _error(
                f"reference {reference_index}: cited_location must be a string or None",
                stage="request_validation",
                request=request,
                reference_index=reference_index,
            )
        if reference.cited_value_context is not None and not isinstance(
            reference.cited_value_context, str
        ):
            raise _error(
                f"reference {reference_index}: cited_value_context must be a string or None",
                stage="request_validation",
                request=request,
                reference_index=reference_index,
            )
        normalised.append(
            (
                target_kind,
                reference.target_id,
                reference.cited_location,
                reference.cited_value_context,
            )
        )
    return tuple(normalised)


def _normalise_marker_inputs(
    request: RecordEvidencePacketRequest,
) -> tuple[tuple[EvidenceMarkerKind, str, int | None], ...]:
    normalised: list[tuple[EvidenceMarkerKind, str, int | None]] = []
    for marker_index, marker in enumerate(request.markers):
        if not isinstance(marker, EvidencePacketMarkerInput):
            raise _error(
                f"marker {marker_index}: expected EvidencePacketMarkerInput",
                stage="request_validation",
                request=request,
                marker_index=marker_index,
            )
        try:
            marker_kind = EvidenceMarkerKind(marker.marker_kind)
        except (TypeError, ValueError) as exc:
            raise _error(
                f"marker {marker_index}: unknown evidence marker kind {marker.marker_kind!r}",
                stage="request_validation",
                request=request,
                marker_index=marker_index,
            ) from exc
        if not isinstance(marker.marker_context, str):
            raise _error(
                f"marker {marker_index}: marker_context must be a string",
                stage="request_validation",
                request=request,
                marker_index=marker_index,
            )
        related_index = marker.related_reference_index
        if related_index is not None and (
            isinstance(related_index, bool) or not isinstance(related_index, int)
        ):
            raise _error(
                f"marker {marker_index}: related_reference_index must be an integer or None",
                stage="request_validation",
                request=request,
                marker_index=marker_index,
            )
        normalised.append((marker_kind, marker.marker_context, related_index))
    return tuple(normalised)


def _build_references(
    request: RecordEvidencePacketRequest,
    normalised: tuple[tuple[EvidenceTargetKind, uuid.UUID, str | None, str | None], ...],
) -> tuple[EvidenceReference, ...]:
    references: list[EvidenceReference] = []
    for reference_index, (
        target_kind,
        target_id,
        cited_location,
        cited_value_context,
    ) in enumerate(normalised):
        try:
            references.append(
                EvidenceReference(
                    target_kind=target_kind,
                    target_id=target_id,
                    cited_location=cited_location,
                    cited_value_context=cited_value_context,
                )
            )
        except MatchingContractError as exc:
            raise _error(
                f"reference {reference_index}: {exc}",
                stage="packet_validation",
                request=request,
                reference_index=reference_index,
            ) from exc
    return tuple(references)


def _build_markers(
    request: RecordEvidencePacketRequest,
    normalised: tuple[tuple[EvidenceMarkerKind, str, int | None], ...],
) -> tuple[EvidenceMarker, ...]:
    markers: list[EvidenceMarker] = []
    for marker_index, (marker_kind, marker_context, related_reference_index) in enumerate(
        normalised
    ):
        try:
            markers.append(
                EvidenceMarker(
                    marker_kind=marker_kind,
                    marker_context=marker_context,
                    related_reference_index=related_reference_index,
                )
            )
        except MatchingContractError as exc:
            raise _error(
                f"marker {marker_index}: {exc}",
                stage="packet_validation",
                request=request,
                marker_index=marker_index,
            ) from exc
    return tuple(markers)


def _invalid_marker_index(
    markers: tuple[EvidenceMarker, ...],
    references: tuple[EvidenceReference, ...],
) -> int | None:
    for marker_index, marker in enumerate(markers):
        index = marker.related_reference_index
        if index is not None and index >= len(references):
            return marker_index
    return None


class RecordEvidencePacketUseCase:
    """Record one Evidence Packet for one existing Boundary Outcome."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
        id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock
        self._id_factory = id_factory

    def execute(self, request: RecordEvidencePacketRequest) -> EvidencePacketRecordingResult:
        validated = _validate_request_shape(request)
        reference_inputs = _normalise_reference_inputs(validated)
        marker_inputs = _normalise_marker_inputs(validated)
        references = _build_references(validated, reference_inputs)
        markers = _build_markers(validated, marker_inputs)

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise EvidencePacketRecordingError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                matching_run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
            ) from exc

        repository = MatchingRepository(session_factory)
        try:
            run = repository.get_run(validated.matching_run_id)
        except Exception as exc:
            raise EvidencePacketRecordingError(
                f"could not read the matching run: {exc}",
                stage="run_resolution",
                matching_run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
            ) from exc
        if run is None:
            raise EvidencePacketRecordingError(
                f"matching run not found: {validated.matching_run_id}",
                stage="run_resolution",
                matching_run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
            )
        if run.run_status != "RUNNING" or run.finalized_at is not None:
            raise EvidencePacketRecordingError(
                f"matching run {run.matching_run_id} is {run.run_status} and accepts no "
                "new evidence packets",
                stage="run_resolution",
                matching_run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
            )

        try:
            evidence_packet_id = self._id_factory()
        except Exception as exc:
            raise _error(
                f"could not generate evidence packet identity: {exc}",
                stage="packet_validation",
                request=validated,
            ) from exc
        if not isinstance(evidence_packet_id, uuid.UUID):
            raise _error(
                "id_factory must return a UUID",
                stage="packet_validation",
                request=validated,
            )

        try:
            assembled_at = self._clock()
        except Exception as exc:
            raise _error(
                f"could not read evidence packet assembly time: {exc}",
                stage="packet_validation",
                request=validated,
            ) from exc
        if not isinstance(assembled_at, datetime):
            raise _error(
                "clock must return a datetime",
                stage="packet_validation",
                request=validated,
            )
        if assembled_at.tzinfo is None:
            raise _error(
                "assembled_at must carry a time zone",
                stage="packet_validation",
                request=validated,
            )

        try:
            packet = EvidencePacket(
                evidence_packet_id=evidence_packet_id,
                run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
                assembled_at=assembled_at,
                references=references,
                markers=markers,
            )
        except MatchingContractError as exc:
            raise _error(
                str(exc),
                stage="packet_validation",
                request=validated,
                marker_index=_invalid_marker_index(markers, references),
            ) from exc

        try:
            repository.record_evidence_packet(packet)
        except MatchingPersistenceError as exc:
            raise EvidencePacketRecordingError(
                f"evidence packet is not usable: {exc}",
                stage="persistence",
                matching_run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
            ) from exc
        except Exception as exc:
            raise EvidencePacketRecordingError(
                f"could not record evidence packet: {exc}",
                stage="persistence",
                matching_run_id=validated.matching_run_id,
                boundary_outcome_id=validated.boundary_outcome_id,
            ) from exc

        return EvidencePacketRecordingResult(
            evidence_packet_id=packet.evidence_packet_id,
            matching_run_id=packet.run_id,
            boundary_outcome_id=packet.boundary_outcome_id,
            assembled_at=packet.assembled_at,
        )


def record_evidence_packet(
    request: RecordEvidencePacketRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
    id_factory: Callable[[], uuid.UUID] = uuid.uuid4,
) -> EvidencePacketRecordingResult:
    """Execute one evidence packet recording request with application defaults."""
    return RecordEvidencePacketUseCase(
        session_factory=session_factory,
        clock=clock,
        id_factory=id_factory,
    ).execute(request)


__all__ = [
    "EvidencePacketMarkerInput",
    "EvidencePacketRecordingError",
    "EvidencePacketRecordingResult",
    "EvidencePacketReferenceInput",
    "RecordEvidencePacketRequest",
    "RecordEvidencePacketUseCase",
    "record_evidence_packet",
]
