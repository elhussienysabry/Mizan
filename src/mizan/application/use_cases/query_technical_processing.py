"""Application queries for technical stage outcomes and technical conditions."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session, sessionmaker

from mizan.domain.technical_processing.contracts import (
    StageName,
    StageProcessingOutcome,
    TechnicalProcessingCondition,
    TechnicalScopeKind,
)
from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.database.repositories.technical_processing import (
    TechnicalProcessingPersistenceError,
    TechnicalProcessingRepository,
)


class TechnicalProcessingQueryError(RuntimeError):
    """Raised when a technical processing query cannot complete safely."""

    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


def _resolve_factory(
    session_factory: sessionmaker[Session] | None,
) -> sessionmaker[Session]:
    try:
        return session_factory if session_factory is not None else get_session_factory()
    except Exception as exc:
        raise TechnicalProcessingQueryError(
            f"could not initialize database access: {exc}",
            stage="database_initialization",
        ) from exc


@dataclass(frozen=True)
class GetStageOutcomeRequest:
    """Request to retrieve one stage outcome by identity."""

    stage_outcome_id: uuid.UUID


@dataclass(frozen=True)
class GetStageOutcomeResult:
    """One stage outcome."""

    outcome: StageProcessingOutcome


class GetStageOutcomeUseCase:
    """Retrieve one technical stage outcome."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetStageOutcomeRequest) -> GetStageOutcomeResult:
        if not isinstance(request, GetStageOutcomeRequest):
            raise TechnicalProcessingQueryError(
                "request must be a GetStageOutcomeRequest",
                stage="request_validation",
            )
        if not isinstance(request.stage_outcome_id, uuid.UUID):
            raise TechnicalProcessingQueryError(
                "stage_outcome_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory)
        repository = TechnicalProcessingRepository(session_factory)
        try:
            outcome = repository.get_stage_outcome(request.stage_outcome_id)
        except TechnicalProcessingPersistenceError as exc:
            raise TechnicalProcessingQueryError(
                f"could not read technical stage outcome: {exc}",
                stage="query",
            ) from exc
        if outcome is None:
            raise TechnicalProcessingQueryError(
                f"technical stage outcome not found: {request.stage_outcome_id}",
                stage="not_found",
            )
        return GetStageOutcomeResult(outcome=outcome)


@dataclass(frozen=True)
class ListStageOutcomesRequest:
    """Exact-equality filters for listing technical stage outcomes."""

    matching_run_id: uuid.UUID | None = None
    stage_name: StageName | str | None = None
    subject_target_id: uuid.UUID | None = None


@dataclass(frozen=True)
class ListStageOutcomesResult:
    """Filtered stage outcomes."""

    outcomes: tuple[StageProcessingOutcome, ...]


class ListStageOutcomesUseCase:
    """List technical stage outcomes without modifying them."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListStageOutcomesRequest) -> ListStageOutcomesResult:
        if not isinstance(request, ListStageOutcomesRequest):
            raise TechnicalProcessingQueryError(
                "request must be a ListStageOutcomesRequest",
                stage="request_validation",
            )
        for field_name in ("matching_run_id", "subject_target_id"):
            value = getattr(request, field_name)
            if value is not None and not isinstance(value, uuid.UUID):
                raise TechnicalProcessingQueryError(
                    f"{field_name} must be a UUID or None",
                    stage="request_validation",
                )
        if request.stage_name is not None and not isinstance(request.stage_name, StageName):
            try:
                StageName(request.stage_name)
            except (TypeError, ValueError) as exc:
                raise TechnicalProcessingQueryError(
                    f"unsupported stage_name: {request.stage_name!r}",
                    stage="request_validation",
                ) from exc
        session_factory = _resolve_factory(self._session_factory)
        repository = TechnicalProcessingRepository(session_factory)
        try:
            outcomes = repository.list_stage_outcomes(
                matching_run_id=request.matching_run_id,
                stage_name=request.stage_name,
                subject_target_id=request.subject_target_id,
            )
        except TechnicalProcessingPersistenceError as exc:
            raise TechnicalProcessingQueryError(
                f"could not list technical stage outcomes: {exc}",
                stage="query",
            ) from exc
        return ListStageOutcomesResult(outcomes=outcomes)


@dataclass(frozen=True)
class GetTechnicalConditionRequest:
    """Request to retrieve one technical condition by identity."""

    condition_id: uuid.UUID


@dataclass(frozen=True)
class GetTechnicalConditionResult:
    """One technical condition."""

    condition: TechnicalProcessingCondition


class GetTechnicalConditionUseCase:
    """Retrieve one technical processing condition."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: GetTechnicalConditionRequest) -> GetTechnicalConditionResult:
        if not isinstance(request, GetTechnicalConditionRequest):
            raise TechnicalProcessingQueryError(
                "request must be a GetTechnicalConditionRequest",
                stage="request_validation",
            )
        if not isinstance(request.condition_id, uuid.UUID):
            raise TechnicalProcessingQueryError(
                "condition_id must be a UUID",
                stage="request_validation",
            )
        session_factory = _resolve_factory(self._session_factory)
        repository = TechnicalProcessingRepository(session_factory)
        try:
            condition = repository.get_technical_condition(request.condition_id)
        except TechnicalProcessingPersistenceError as exc:
            raise TechnicalProcessingQueryError(
                f"could not read technical condition: {exc}",
                stage="query",
            ) from exc
        if condition is None:
            raise TechnicalProcessingQueryError(
                f"technical condition not found: {request.condition_id}",
                stage="not_found",
            )
        return GetTechnicalConditionResult(condition=condition)


@dataclass(frozen=True)
class ListTechnicalConditionsRequest:
    """Exact-equality filters for listing technical processing conditions."""

    matching_run_id: uuid.UUID | None = None
    subject_target_id: uuid.UUID | None = None
    scope_kind: TechnicalScopeKind | str | None = None


@dataclass(frozen=True)
class ListTechnicalConditionsResult:
    """Filtered technical conditions."""

    conditions: tuple[TechnicalProcessingCondition, ...]


class ListTechnicalConditionsUseCase:
    """List technical processing conditions without modifying them."""

    def __init__(self, *, session_factory: sessionmaker[Session] | None = None) -> None:
        self._session_factory = session_factory

    def execute(self, request: ListTechnicalConditionsRequest) -> ListTechnicalConditionsResult:
        if not isinstance(request, ListTechnicalConditionsRequest):
            raise TechnicalProcessingQueryError(
                "request must be a ListTechnicalConditionsRequest",
                stage="request_validation",
            )
        for field_name in ("matching_run_id", "subject_target_id"):
            value = getattr(request, field_name)
            if value is not None and not isinstance(value, uuid.UUID):
                raise TechnicalProcessingQueryError(
                    f"{field_name} must be a UUID or None",
                    stage="request_validation",
                )
        if request.scope_kind is not None and not isinstance(
            request.scope_kind, TechnicalScopeKind
        ):
            try:
                TechnicalScopeKind(request.scope_kind)
            except (TypeError, ValueError) as exc:
                raise TechnicalProcessingQueryError(
                    f"unsupported scope_kind: {request.scope_kind!r}",
                    stage="request_validation",
                ) from exc
        session_factory = _resolve_factory(self._session_factory)
        repository = TechnicalProcessingRepository(session_factory)
        try:
            conditions = repository.list_technical_conditions(
                matching_run_id=request.matching_run_id,
                subject_target_id=request.subject_target_id,
                scope_kind=request.scope_kind,
            )
        except TechnicalProcessingPersistenceError as exc:
            raise TechnicalProcessingQueryError(
                f"could not list technical conditions: {exc}",
                stage="query",
            ) from exc
        return ListTechnicalConditionsResult(conditions=conditions)


def get_stage_outcome(
    request: GetStageOutcomeRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> GetStageOutcomeResult:
    """Retrieve one stage outcome with default application wiring."""
    return GetStageOutcomeUseCase(session_factory=session_factory).execute(request)


def list_stage_outcomes(
    request: ListStageOutcomesRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> ListStageOutcomesResult:
    """List stage outcomes with default application wiring."""
    return ListStageOutcomesUseCase(session_factory=session_factory).execute(request)


def get_technical_condition(
    request: GetTechnicalConditionRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> GetTechnicalConditionResult:
    """Retrieve one technical condition with default application wiring."""
    return GetTechnicalConditionUseCase(session_factory=session_factory).execute(request)


def list_technical_conditions(
    request: ListTechnicalConditionsRequest,
    *,
    session_factory: sessionmaker[Session] | None = None,
) -> ListTechnicalConditionsResult:
    """List technical conditions with default application wiring."""
    return ListTechnicalConditionsUseCase(session_factory=session_factory).execute(request)


__all__ = [
    "GetStageOutcomeRequest",
    "GetStageOutcomeResult",
    "GetStageOutcomeUseCase",
    "GetTechnicalConditionRequest",
    "GetTechnicalConditionResult",
    "GetTechnicalConditionUseCase",
    "ListStageOutcomesRequest",
    "ListStageOutcomesResult",
    "ListStageOutcomesUseCase",
    "ListTechnicalConditionsRequest",
    "ListTechnicalConditionsResult",
    "ListTechnicalConditionsUseCase",
    "TechnicalProcessingQueryError",
    "get_stage_outcome",
    "get_technical_condition",
    "list_stage_outcomes",
    "list_technical_conditions",
]
