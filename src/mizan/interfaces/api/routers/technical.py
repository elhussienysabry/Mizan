"""Technical processing API endpoints."""

# ruff: noqa: B008

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from mizan.application.use_cases.query_technical_processing import (
    GetStageOutcomeRequest,
    GetStageOutcomeUseCase,
    GetTechnicalConditionRequest,
    GetTechnicalConditionUseCase,
    ListStageOutcomesRequest,
    ListStageOutcomesUseCase,
    ListTechnicalConditionsRequest,
    ListTechnicalConditionsUseCase,
)
from mizan.application.use_cases.record_stage_outcome import (
    RecordStageOutcomeRequest,
    RecordStageOutcomeUseCase,
)
from mizan.application.use_cases.record_technical_condition import (
    RecordTechnicalConditionRequest,
    RecordTechnicalConditionUseCase,
)
from mizan.interfaces.api.deps import get_session_factory, require_session_factory
from mizan.interfaces.api.pagination import paginate
from mizan.interfaces.api.schemas import StageOutcomeCreate, TechnicalConditionCreate
from mizan.interfaces.api.serialize import json_safe, uuid_to_text

router = APIRouter(tags=["technical-processing"])


@router.get("/stage-outcomes")
def list_stage_outcomes(
    matching_run_id: UUID | None = None,
    stage_name: str | None = None,
    subject_target_id: UUID | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = ListStageOutcomesUseCase(session_factory=session_factory).execute(
        ListStageOutcomesRequest(
            matching_run_id=matching_run_id,
            stage_name=stage_name,
            subject_target_id=subject_target_id,
        )
    )
    page, meta = paginate(result.outcomes, limit=limit, offset=offset)
    return {
        "items": [json_safe(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.get("/stage-outcomes/{stage_outcome_id}")
def get_stage_outcome(
    stage_outcome_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetStageOutcomeUseCase(session_factory=session_factory).execute(
        GetStageOutcomeRequest(stage_outcome_id=stage_outcome_id)
    )
    return json_safe(result.outcome)


@router.post("/stage-outcomes")
def record_stage_outcome(
    payload: StageOutcomeCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = RecordStageOutcomeUseCase(session_factory=session_factory).execute(
        RecordStageOutcomeRequest(
            matching_run_id=payload.matching_run_id,
            stage_name=payload.stage_name,
            subject_kind=payload.subject_kind,
            subject_id=payload.subject_id,
            processing_outcome=payload.processing_outcome,
            reason_code=payload.reason_code,
            unresolved_marker=payload.unresolved_marker,
        )
    )
    return {"outcome": json_safe(result.outcome), "reused_existing": result.reused_existing}


@router.get("/technical-conditions")
def list_technical_conditions(
    matching_run_id: UUID | None = None,
    subject_target_id: UUID | None = None,
    scope_kind: str | None = None,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = ListTechnicalConditionsUseCase(session_factory=session_factory).execute(
        ListTechnicalConditionsRequest(
            matching_run_id=matching_run_id,
            subject_target_id=subject_target_id,
            scope_kind=scope_kind,
        )
    )
    page, meta = paginate(result.conditions, limit=limit, offset=offset)
    return {
        "items": [json_safe(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.get("/technical-conditions/{condition_id}")
def get_technical_condition(
    condition_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetTechnicalConditionUseCase(session_factory=session_factory).execute(
        GetTechnicalConditionRequest(condition_id=condition_id)
    )
    return json_safe(result.condition)


@router.post("/technical-conditions")
def record_technical_condition(
    payload: TechnicalConditionCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = RecordTechnicalConditionUseCase(session_factory=session_factory).execute(
        RecordTechnicalConditionRequest(
            matching_run_id=payload.matching_run_id,
            subject_kind=payload.subject_kind,
            subject_id=payload.subject_id,
            condition_code=payload.condition_code,
            unresolved_marker=payload.unresolved_marker,
            condition_id=payload.condition_id,
        )
    )
    return {
        "condition": json_safe(result.condition),
        "reused_existing": result.reused_existing,
        "matching_run_id": uuid_to_text(payload.matching_run_id),
    }
