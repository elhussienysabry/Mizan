"""Financial analysis and exception API endpoints."""

# ruff: noqa: B008

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from mizan.application.use_cases.analyze_financial_discrepancies import (
    AnalyzeFinancialDiscrepanciesRequest,
    AnalyzeFinancialDiscrepanciesUseCase,
)
from mizan.application.use_cases.create_financial_exception import (
    CreateFinancialExceptionRequest,
    CreateFinancialExceptionUseCase,
)
from mizan.application.use_cases.query_financial_exceptions import (
    GetFinancialExceptionRequest,
    GetFinancialExceptionUseCase,
    ListFinancialExceptionsRequest,
    ListFinancialExceptionsUseCase,
)
from mizan.application.use_cases.query_matching_run_result import (
    GetMatchingRunResultRequest,
    GetMatchingRunResultUseCase,
)
from mizan.interfaces.api.deps import get_session_factory, require_session_factory
from mizan.interfaces.api.pagination import paginate
from mizan.interfaces.api.schemas import ExceptionCreate
from mizan.interfaces.api.serialize import (
    datetime_to_text,
    decimal_to_text,
    enum_to_text,
    json_safe,
    uuid_to_text,
)

router = APIRouter(tags=["financial"])


def _amount_payload(amount: object) -> dict[str, object]:
    return {
        "amount_id": uuid_to_text(amount.amount_id),
        "condition_id": uuid_to_text(amount.condition_id),
        "amount_role": enum_to_text(amount.amount_role),
        "component_kind": amount.component_kind,
        "amount_value": decimal_to_text(amount.amount_value),
        "currency": amount.currency,
        "availability": enum_to_text(amount.availability),
    }


def _condition_payload(condition: object) -> dict[str, object]:
    return {
        "condition_id": uuid_to_text(condition.condition_id),
        "matching_run_id": uuid_to_text(condition.matching_run_id),
        "boundary_outcome_id": uuid_to_text(condition.boundary_outcome_id),
        "category": enum_to_text(condition.category),
        "unresolved_marker": condition.unresolved_marker,
        "recorded_at": datetime_to_text(condition.recorded_at),
        "amounts": [_amount_payload(amount) for amount in condition.amounts],
    }


def _exception_payload(record: object) -> dict[str, object]:
    return {
        "exception_id": uuid_to_text(record.exception_id),
        "matching_run_id": uuid_to_text(record.matching_run_id),
        "condition_id": uuid_to_text(record.condition_id),
        "boundary_outcome_id": uuid_to_text(record.boundary_outcome_id),
        "evidence_packet_id": uuid_to_text(record.evidence_packet_id),
        "condition_category": enum_to_text(record.condition_category),
        "unresolved_marker": record.unresolved_marker,
        "created_at": datetime_to_text(record.created_at),
    }


@router.post("/matching-runs/{matching_run_id}/financial-analysis")
def analyze_financial_conditions(
    matching_run_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = AnalyzeFinancialDiscrepanciesUseCase(session_factory=session_factory).execute(
        AnalyzeFinancialDiscrepanciesRequest(matching_run_id=matching_run_id)
    )
    return {
        "matching_run_id": uuid_to_text(result.matching_run_id),
        "reused_existing": result.reused_existing,
        "conditions": [_condition_payload(item) for item in result.conditions],
        "summary": json_safe(result.summary),
    }


@router.get("/matching-runs/{matching_run_id}/financial-conditions")
def list_financial_conditions(
    matching_run_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetMatchingRunResultUseCase(session_factory=session_factory).execute(
        GetMatchingRunResultRequest(matching_run_id=matching_run_id)
    )
    page, meta = paginate(result.financial_conditions, limit=limit, offset=offset)
    return {
        "matching_run_id": uuid_to_text(matching_run_id),
        "items": [_condition_payload(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.post("/exceptions")
def create_exception(
    payload: ExceptionCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = CreateFinancialExceptionUseCase(session_factory=session_factory).execute(
        CreateFinancialExceptionRequest(
            condition_id=payload.condition_id,
            matching_run_id=payload.matching_run_id,
        )
    )
    return {
        "exception": _exception_payload(result.exception),
        "creation_event": {
            "history_event_id": uuid_to_text(result.creation_event.history_event_id),
            "matching_run_id": uuid_to_text(result.creation_event.matching_run_id),
            "exception_id": uuid_to_text(result.creation_event.exception_id),
            "event_kind": enum_to_text(result.creation_event.event_kind),
            "recorded_at": datetime_to_text(result.creation_event.recorded_at),
        },
        "reused_existing": result.reused_existing,
    }


@router.get("/exceptions")
def list_exceptions(
    matching_run_id: UUID | None = None,
    condition_id: UUID | None = None,
    boundary_outcome_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = ListFinancialExceptionsUseCase(session_factory=session_factory).execute(
        ListFinancialExceptionsRequest(
            matching_run_id=matching_run_id,
            condition_id=condition_id,
            boundary_outcome_id=boundary_outcome_id,
        )
    )
    page, meta = paginate(result.exceptions, limit=limit, offset=offset)
    return {
        "items": [_exception_payload(item) for item in page],
        "pagination": meta.model_dump(),
        "summary": result.summary,
    }


@router.get("/exceptions/{exception_id}")
def get_exception(
    exception_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetFinancialExceptionUseCase(session_factory=session_factory).execute(
        GetFinancialExceptionRequest(exception_id=exception_id)
    )
    return {
        "exception": _exception_payload(result.exception),
        "history": [
            {
                "history_event_id": uuid_to_text(event.history_event_id),
                "matching_run_id": uuid_to_text(event.matching_run_id),
                "exception_id": uuid_to_text(event.exception_id),
                "event_kind": enum_to_text(event.event_kind),
                "recorded_at": datetime_to_text(event.recorded_at),
            }
            for event in result.history
        ],
    }
