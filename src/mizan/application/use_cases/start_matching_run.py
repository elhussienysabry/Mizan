"""Start one Phase 8.8 matching run with validated matching rules and scopes."""

from __future__ import annotations

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.create_matching_run import (
    CreateMatchingRunRequest,
    CreateMatchingRunUseCase,
    MatchingRunCreationError,
    MatchingRunCreationResult,
)
from mizan.domain.matching.contracts import ReconciliationBoundary
from mizan.domain.matching.rules import MatchingRuleValidationError
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.models.ingestion import utc_now
from mizan.infrastructure.database.repositories.ingestion import IngestionRepository
from mizan.infrastructure.processing.matching_rules import (
    resolve_matching_scopes,
    validate_matching_rule_payload,
)


class MatchingRunStartError(RuntimeError):
    """Raised when a run cannot start with a validated matching rule and scope."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        snapshot_id: uuid.UUID,
        rule_version_id: uuid.UUID,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.snapshot_id = snapshot_id
        self.rule_version_id = rule_version_id


@dataclass(frozen=True)
class StartMatchingRunRequest:
    """Explicit context for creating one validated matching run."""

    snapshot_id: uuid.UUID
    ingestion_run_id: uuid.UUID
    canonicalization_run_id: uuid.UUID
    rule_version_id: uuid.UUID
    boundaries: tuple[ReconciliationBoundary, ...]


class StartMatchingRunUseCase:
    """Validate the matching rule version and scope bindings, then create a run."""

    def __init__(
        self,
        *,
        session_factory: sessionmaker[Session] | None = None,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        self._session_factory = session_factory
        self._clock = clock

    def execute(self, request: StartMatchingRunRequest) -> MatchingRunCreationResult:
        if not request.boundaries:
            raise MatchingRunStartError(
                "a matching run requires at least one declared boundary",
                stage="boundary_validation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            )
        if len(request.boundaries) != len(set(request.boundaries)):
            raise MatchingRunStartError(
                "a matching run must not declare the same boundary twice",
                stage="boundary_validation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            )
        for boundary in request.boundaries:
            try:
                resolved = ReconciliationBoundary(boundary)
            except ValueError as exc:
                raise MatchingRunStartError(
                    f"unknown matching boundary: {boundary!r}",
                    stage="boundary_validation",
                    snapshot_id=request.snapshot_id,
                    rule_version_id=request.rule_version_id,
                ) from exc
            if resolved is ReconciliationBoundary.GATEWAY_SETTLEMENTS_TO_BANK_TRANSACTIONS:
                raise MatchingRunStartError(
                    "Gateway Settlements ↔ Bank Transactions is deferred and cannot be started",
                    stage="boundary_validation",
                    snapshot_id=request.snapshot_id,
                    rule_version_id=request.rule_version_id,
                )

        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise MatchingRunStartError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            ) from exc

        ingestion = IngestionRepository(session_factory)
        rule_record = ingestion.get_rule_configuration_version(request.rule_version_id)
        if rule_record is None:
            raise MatchingRunStartError(
                f"rule configuration version not found: {request.rule_version_id}",
                stage="rule_validation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            )
        try:
            rule_set = validate_matching_rule_payload(
                rule_record.definition_payload,
                configuration_format_version=rule_record.configuration_format_version,
            )
        except MatchingRuleValidationError as exc:
            raise MatchingRunStartError(
                f"matching rule version is invalid: {exc}",
                stage="rule_validation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            ) from exc

        snapshot = ingestion.get_snapshot(request.snapshot_id)
        if snapshot is None:
            raise MatchingRunStartError(
                f"input snapshot not found: {request.snapshot_id}",
                stage="scope_validation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            )
        try:
            resolve_matching_scopes(
                rule_set=rule_set,
                snapshot_files=snapshot.files,
                declared_boundaries=request.boundaries,
            )
        except MatchingRuleValidationError as exc:
            raise MatchingRunStartError(
                f"matching scope validation failed: {exc}",
                stage="scope_validation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            ) from exc

        try:
            return CreateMatchingRunUseCase(
                session_factory=session_factory,
                clock=self._clock,
            ).execute(
                CreateMatchingRunRequest(
                    snapshot_id=request.snapshot_id,
                    ingestion_run_id=request.ingestion_run_id,
                    canonicalization_run_id=request.canonicalization_run_id,
                    rule_version_id=request.rule_version_id,
                    boundaries=request.boundaries,
                )
            )
        except MatchingRunCreationError as exc:
            raise MatchingRunStartError(
                f"could not create matching run: {exc}",
                stage="run_creation",
                snapshot_id=request.snapshot_id,
                rule_version_id=request.rule_version_id,
            ) from exc


def start_matching_run(
    request: StartMatchingRunRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
    clock: Callable[[], datetime] = utc_now,
) -> MatchingRunCreationResult:
    """Execute one validated matching run start with default application wiring."""
    return StartMatchingRunUseCase(
        session_factory=session_factory,
        clock=clock,
    ).execute(request)


__all__ = [
    "MatchingRunStartError",
    "StartMatchingRunRequest",
    "StartMatchingRunUseCase",
    "start_matching_run",
]
