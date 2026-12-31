"""Read-only application queries for stored matching evidence packets.

These queries reuse existing repository reads. They do not assemble packets,
evaluate matching, or infer evidence sufficiency.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.matching import (
    EvidencePacketRead,
    MatchingPersistenceError,
    MatchingRepository,
)


class EvidencePacketQueryError(RuntimeError):
    """Raised when a stored evidence packet cannot be read safely."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        matching_run_id: uuid.UUID | None = None,
        evidence_packet_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.matching_run_id = matching_run_id
        self.evidence_packet_id = evidence_packet_id


@dataclass(frozen=True)
class ListEvidencePacketsRequest:
    matching_run_id: uuid.UUID


@dataclass(frozen=True)
class GetEvidencePacketRequest:
    matching_run_id: uuid.UUID
    evidence_packet_id: uuid.UUID


def _resolve_factory(
    session_factory: sessionmaker[Session] | None,
    *,
    matching_run_id: uuid.UUID,
) -> sessionmaker[Session]:
    try:
        return session_factory if session_factory is not None else get_session_factory()
    except Exception as exc:
        raise EvidencePacketQueryError(
            f"could not initialize database access: {exc}",
            stage="database_initialization",
            matching_run_id=matching_run_id,
        ) from exc


class ListEvidencePacketsUseCase:
    """List stored evidence packets for one matching run."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListEvidencePacketsRequest) -> tuple[EvidencePacketRead, ...]:
        if not isinstance(request, ListEvidencePacketsRequest):
            raise EvidencePacketQueryError(
                "request must be a ListEvidencePacketsRequest",
                stage="request_validation",
            )
        if not isinstance(request.matching_run_id, uuid.UUID):
            raise EvidencePacketQueryError(
                "matching_run_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(
            self._session_factory,
            matching_run_id=request.matching_run_id,
        )
        repository = MatchingRepository(session_factory)
        try:
            run = repository.get_run(request.matching_run_id)
        except MatchingPersistenceError as exc:
            raise EvidencePacketQueryError(
                f"could not read matching run: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc
        except Exception as exc:
            raise EvidencePacketQueryError(
                f"could not read matching run: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc
        if run is None:
            raise EvidencePacketQueryError(
                f"matching run not found: {request.matching_run_id}",
                stage="not_found",
                matching_run_id=request.matching_run_id,
            )
        try:
            return repository.list_evidence_packets(request.matching_run_id)
        except MatchingPersistenceError as exc:
            raise EvidencePacketQueryError(
                f"could not list evidence packets: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc
        except Exception as exc:
            raise EvidencePacketQueryError(
                f"could not list evidence packets: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
            ) from exc


class GetEvidencePacketUseCase:
    """Read one stored evidence packet that belongs to a matching run."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetEvidencePacketRequest) -> EvidencePacketRead:
        if not isinstance(request, GetEvidencePacketRequest):
            raise EvidencePacketQueryError(
                "request must be a GetEvidencePacketRequest",
                stage="request_validation",
            )
        if not isinstance(request.matching_run_id, uuid.UUID):
            raise EvidencePacketQueryError(
                "matching_run_id must be a UUID",
                stage="request_validation",
            )
        if not isinstance(request.evidence_packet_id, uuid.UUID):
            raise EvidencePacketQueryError(
                "evidence_packet_id must be a UUID",
                stage="request_validation",
                matching_run_id=(
                    request.matching_run_id
                    if isinstance(request.matching_run_id, uuid.UUID)
                    else None
                ),
            )
        session_factory = _resolve_factory(
            self._session_factory,
            matching_run_id=request.matching_run_id,
        )
        repository = MatchingRepository(session_factory)
        try:
            run = repository.get_run(request.matching_run_id)
        except Exception as exc:
            raise EvidencePacketQueryError(
                f"could not read matching run: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
                evidence_packet_id=request.evidence_packet_id,
            ) from exc
        if run is None:
            raise EvidencePacketQueryError(
                f"matching run not found: {request.matching_run_id}",
                stage="not_found",
                matching_run_id=request.matching_run_id,
                evidence_packet_id=request.evidence_packet_id,
            )
        try:
            packet = repository.get_evidence_packet(
                request.matching_run_id,
                request.evidence_packet_id,
            )
        except MatchingPersistenceError as exc:
            raise EvidencePacketQueryError(
                f"could not read evidence packet: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
                evidence_packet_id=request.evidence_packet_id,
            ) from exc
        except Exception as exc:
            raise EvidencePacketQueryError(
                f"could not read evidence packet: {exc}",
                stage="query",
                matching_run_id=request.matching_run_id,
                evidence_packet_id=request.evidence_packet_id,
            ) from exc
        if packet is None:
            raise EvidencePacketQueryError(
                f"evidence packet not found: {request.evidence_packet_id}",
                stage="not_found",
                matching_run_id=request.matching_run_id,
                evidence_packet_id=request.evidence_packet_id,
            )
        return packet


def list_evidence_packets(
    request: ListEvidencePacketsRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> tuple[EvidencePacketRead, ...]:
    """List stored evidence packets with default application wiring."""
    return ListEvidencePacketsUseCase(session_factory=session_factory).execute(request)


def get_evidence_packet(
    request: GetEvidencePacketRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> EvidencePacketRead:
    """Read one stored evidence packet with default application wiring."""
    return GetEvidencePacketUseCase(session_factory=session_factory).execute(request)


__all__ = [
    "EvidencePacketQueryError",
    "GetEvidencePacketRequest",
    "GetEvidencePacketUseCase",
    "ListEvidencePacketsRequest",
    "ListEvidencePacketsUseCase",
    "get_evidence_packet",
    "list_evidence_packets",
]
