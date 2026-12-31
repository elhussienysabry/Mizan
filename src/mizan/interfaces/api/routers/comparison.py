"""Run comparison API endpoints."""

# ruff: noqa: B008

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from fastapi import APIRouter, Depends, Query

from mizan.application.use_cases.get_run_comparison import (
    GetComparisonContextRequest,
    GetComparisonContextUseCase,
    GetRunComparisonRequest,
    GetRunComparisonUseCase,
    ListRunComparisonAttemptsRequest,
    ListRunComparisonAttemptsUseCase,
    ListRunComparisonsRequest,
    ListRunComparisonsUseCase,
)
from mizan.application.use_cases.record_comparison_context import (
    RecordComparisonContextRequest,
    RecordComparisonContextUseCase,
)
from mizan.application.use_cases.request_run_comparison import (
    RequestRunComparisonRequest,
    RequestRunComparisonUseCase,
)
from mizan.domain.comparison.contracts import (
    AnchorReferenceCategory,
    BoundaryEvaluationStatus,
    BoundaryIdentityDeclaration,
    ComparisonContractError,
    IdentityDefinition,
)
from mizan.domain.matching.contracts import MemberSide, ReconciliationBoundary
from mizan.interfaces.api.deps import get_session_factory, require_session_factory
from mizan.interfaces.api.errors import ApiError
from mizan.interfaces.api.pagination import paginate
from mizan.interfaces.api.schemas import ComparisonContextCreate, ComparisonCreate
from mizan.interfaces.api.serialize import datetime_to_text, json_safe, uuid_to_text

router = APIRouter(tags=["comparison"])


def _parse_boundary(value: str) -> ReconciliationBoundary:
    try:
        return ReconciliationBoundary(value)
    except ValueError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message="requested_boundaries contains an unsupported value.",
            details={"value": value},
        ) from exc


def _parse_side(value: str) -> MemberSide:
    try:
        return MemberSide(value)
    except ValueError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message="anchor_side is not a supported value.",
            details={"value": value},
        ) from exc


def _parse_anchor_category(value: str) -> AnchorReferenceCategory:
    try:
        return AnchorReferenceCategory(value)
    except ValueError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message="anchor_reference_category is not a supported value.",
            details={"value": value},
        ) from exc


def _comparison_context_payload(
    matching_run_id: UUID,
    identity_definition: IdentityDefinition,
    boundary_evaluations: Sequence[BoundaryEvaluationStatus],
    *,
    reused_existing: bool,
) -> dict[str, object]:
    return {
        "matching_run_id": uuid_to_text(matching_run_id),
        "identity_definition": json_safe(identity_definition.to_payload()),
        "boundary_evaluations": [
            {
                "boundary": item.boundary.value,
                "complete": item.complete,
                "reason": item.reason,
            }
            for item in boundary_evaluations
        ],
        "reused_existing": reused_existing,
    }


@router.get("/matching-runs/{matching_run_id}/comparison-context")
def get_comparison_context(
    matching_run_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetComparisonContextUseCase(session_factory=session_factory).execute(
        GetComparisonContextRequest(matching_run_id=matching_run_id)
    )
    return _comparison_context_payload(
        matching_run_id,
        result.identity_definition,
        result.boundary_evaluations,
        reused_existing=result.reused_existing,
    )


@router.post("/matching-runs/{matching_run_id}/comparison-context")
def record_comparison_context(
    matching_run_id: UUID,
    payload: ComparisonContextCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    try:
        identity = IdentityDefinition(
            identity_definition_ref=payload.identity_definition.identity_definition_ref,
            boundaries=tuple(
                BoundaryIdentityDeclaration(
                    boundary=_parse_boundary(item.boundary),
                    anchor_side=_parse_side(item.anchor_side),
                    anchor_member_role=item.anchor_member_role,
                    anchor_reference_category=_parse_anchor_category(
                        item.anchor_reference_category
                    ),
                    anchor_reference_field=item.anchor_reference_field,
                )
                for item in payload.identity_definition.boundaries
            ),
        )
        evaluations = tuple(
            BoundaryEvaluationStatus(
                boundary=_parse_boundary(item.boundary),
                complete=item.complete,
                reason=item.reason,
            )
            for item in payload.boundary_evaluations
        )
    except ComparisonContractError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message=str(exc),
        ) from exc

    result = RecordComparisonContextUseCase(session_factory=session_factory).execute(
        RecordComparisonContextRequest(
            matching_run_id=matching_run_id,
            identity_definition=identity,
            boundary_evaluations=evaluations,
        )
    )
    return _comparison_context_payload(
        result.matching_run_id,
        result.identity_definition,
        result.boundary_evaluations,
        reused_existing=result.reused_existing,
    )


@router.get("/comparisons")
def list_comparison_attempts(
    input_identity: str | None = Query(default=None, min_length=1),
    q: str | None = Query(default=None, max_length=200),
    completion_state: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    if input_identity is not None:
        attempts = ListRunComparisonAttemptsUseCase(session_factory=session_factory).execute(
            ListRunComparisonAttemptsRequest(input_identity=input_identity)
        )
        page, meta = paginate(attempts, limit=limit, offset=offset)
        return {
            "input_identity": input_identity,
            "items": [json_safe(item) for item in page],
            "pagination": meta.model_dump(),
        }
    headers = ListRunComparisonsUseCase(session_factory=session_factory).execute(
        ListRunComparisonsRequest(q=q, completion_state=completion_state)
    )
    page, meta = paginate(headers, limit=limit, offset=offset)
    return {
        "items": [
            {
                "comparison_id": uuid_to_text(item.comparison_id),
                "input_identity": item.input_identity,
                "attempt_number": item.attempt_number,
                "baseline_run_id": uuid_to_text(item.baseline_run_id),
                "target_run_id": uuid_to_text(item.target_run_id),
                "requested_boundary_scope": list(item.requested_boundary_scope),
                "comparability_state": item.comparability_state,
                "completion_state": item.completion_state,
                "inconsistency_status": item.inconsistency_status,
                "created_at": datetime_to_text(item.created_at),
                "failure_message": item.failure_message,
            }
            for item in page
        ],
        "pagination": meta.model_dump(),
    }


@router.post("/comparisons")
def create_comparison(
    payload: ComparisonCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = RequestRunComparisonUseCase(session_factory=session_factory).execute(
        RequestRunComparisonRequest(
            baseline_run_id=payload.baseline_run_id,
            target_run_id=payload.target_run_id,
            requested_boundaries=tuple(
                _parse_boundary(value) for value in payload.requested_boundaries
            ),
        )
    )
    body = json_safe(result.comparison)
    body["reused_existing"] = result.reused_existing
    body["has_differences"] = result.comparison.has_differences
    return body


@router.get("/comparisons/{comparison_id}")
def get_comparison(
    comparison_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetRunComparisonUseCase(session_factory=session_factory).execute(
        GetRunComparisonRequest(comparison_id=comparison_id)
    )
    body = json_safe(result)
    body["has_differences"] = result.has_differences
    return body
