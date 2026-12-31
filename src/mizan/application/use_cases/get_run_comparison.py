"""Read application use cases for stored Phase 8.11 comparison results."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.application.use_cases.catalogue_search import (
    matches_catalogue_search,
    normalize_catalogue_search,
)
from mizan.domain.comparison.contracts import RunComparisonResult
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.run_comparison import (
    RunComparisonHeaderRecord,
    RunComparisonRepository,
)


class RunComparisonQueryError(RuntimeError):
    """Raised when a stored comparison cannot be read."""

    def __init__(
        self,
        message: str,
        *,
        stage: str,
        comparison_id: uuid.UUID | None = None,
    ) -> None:
        super().__init__(message)
        self.stage = stage
        self.comparison_id = comparison_id


@dataclass(frozen=True)
class GetRunComparisonRequest:
    comparison_id: uuid.UUID


@dataclass(frozen=True)
class ListRunComparisonAttemptsRequest:
    input_identity: str


@dataclass(frozen=True)
class ListRunComparisonsRequest:
    q: str | None = None
    completion_state: str | None = None


class GetRunComparisonUseCase:
    """Read one stored comparison by its identifier."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetRunComparisonRequest) -> RunComparisonResult:
        if not isinstance(request, GetRunComparisonRequest):
            raise RunComparisonQueryError(
                "request must be a GetRunComparisonRequest",
                stage="request_validation",
            )
        if not isinstance(request.comparison_id, uuid.UUID):
            raise RunComparisonQueryError(
                "comparison_id must be a UUID",
                stage="request_validation",
            )
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RunComparisonQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
                comparison_id=request.comparison_id,
            ) from exc
        repository = RunComparisonRepository(session_factory)
        try:
            result = repository.get_comparison(request.comparison_id)
        except Exception as exc:
            raise RunComparisonQueryError(
                f"could not read stored comparison: {exc}",
                stage="read",
                comparison_id=request.comparison_id,
            ) from exc
        if result is None:
            raise RunComparisonQueryError(
                f"comparison not found: {request.comparison_id}",
                stage="read",
                comparison_id=request.comparison_id,
            )
        return result


class ListRunComparisonAttemptsUseCase:
    """Read all stored attempts for one immutable comparison input identity."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListRunComparisonAttemptsRequest) -> tuple[RunComparisonResult, ...]:
        if not isinstance(request, ListRunComparisonAttemptsRequest):
            raise RunComparisonQueryError(
                "request must be a ListRunComparisonAttemptsRequest",
                stage="request_validation",
            )
        if not isinstance(request.input_identity, str) or not request.input_identity.strip():
            raise RunComparisonQueryError(
                "input_identity must be a non-empty string",
                stage="request_validation",
            )
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RunComparisonQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc
        repository = RunComparisonRepository(session_factory)
        try:
            return repository.list_attempts_for_input_identity(request.input_identity)
        except Exception as exc:
            raise RunComparisonQueryError(
                f"could not read comparison attempts: {exc}",
                stage="read",
            ) from exc


class ListRunComparisonsUseCase:
    """Read stored comparison headers for operator selection."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListRunComparisonsRequest) -> tuple[RunComparisonHeaderRecord, ...]:
        if not isinstance(request, ListRunComparisonsRequest):
            raise RunComparisonQueryError(
                "request must be a ListRunComparisonsRequest",
                stage="request_validation",
            )
        try:
            query = normalize_catalogue_search(request.q)
        except ValueError as exc:
            raise RunComparisonQueryError(str(exc), stage="request_validation") from exc
        try:
            session_factory = (
                self._session_factory
                if self._session_factory is not None
                else get_session_factory()
            )
        except Exception as exc:
            raise RunComparisonQueryError(
                f"could not initialize database access: {exc}",
                stage="database_initialization",
            ) from exc
        repository = RunComparisonRepository(session_factory)
        try:
            records = repository.list_headers()
        except Exception as exc:
            raise RunComparisonQueryError(
                f"could not list comparisons: {exc}",
                stage="read",
            ) from exc
        filtered: list[RunComparisonHeaderRecord] = []
        for record in records:
            if (
                request.completion_state is not None
                and record.completion_state != request.completion_state
            ):
                continue
            if not matches_catalogue_search(
                query,
                record.comparison_id,
                record.baseline_run_id,
                record.target_run_id,
                record.completion_state,
                record.comparability_state,
                record.created_at,
            ):
                continue
            filtered.append(record)
        return tuple(filtered)


def get_run_comparison(
    request: GetRunComparisonRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> RunComparisonResult:
    """Read one stored comparison with default application wiring."""
    return GetRunComparisonUseCase(session_factory=session_factory).execute(request)


def list_run_comparison_attempts(
    request: ListRunComparisonAttemptsRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> tuple[RunComparisonResult, ...]:
    """Read stored comparison attempts with default application wiring."""
    return ListRunComparisonAttemptsUseCase(session_factory=session_factory).execute(request)


__all__ = [
    "GetRunComparisonRequest",
    "GetRunComparisonUseCase",
    "ListRunComparisonAttemptsRequest",
    "ListRunComparisonAttemptsUseCase",
    "ListRunComparisonsRequest",
    "ListRunComparisonsUseCase",
    "RunComparisonQueryError",
    "get_run_comparison",
    "list_run_comparison_attempts",
]
