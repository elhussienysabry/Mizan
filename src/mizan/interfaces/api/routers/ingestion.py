"""Ingestion and canonicalization API endpoints."""

# ruff: noqa: B008

from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query

from mizan.application.lifecycle import (
    canonicalization_run_is_terminal,
    ingestion_run_is_terminal,
    open_run_notice,
)
from mizan.application.use_cases.canonicalize_ingestion_run import (
    CanonicalizeIngestionRunRequest,
    CanonicalizeIngestionRunUseCase,
)
from mizan.application.use_cases.ingest_directory import (
    IngestDirectoryRequest,
    IngestDirectoryUseCase,
)
from mizan.application.use_cases.list_ingestion_sources import (
    IngestionSourceQueryError,
    list_ingestion_source_directories,
)
from mizan.application.use_cases.query_ingestion_run import (
    GetCanonicalizationRunRequest,
    GetCanonicalizationRunUseCase,
    GetIngestionRunRequest,
    GetIngestionRunUseCase,
    ListIngestionRunsForSnapshotRequest,
    ListIngestionRunsForSnapshotUseCase,
)
from mizan.application.use_cases.query_operator_catalogues import (
    ListCanonicalizationRunsRequest,
    ListCanonicalizationRunsUseCase,
    ListIngestionRunsRequest,
    ListIngestionRunsUseCase,
)
from mizan.interfaces.api.deps import (
    get_session_factory,
    get_settings,
    require_session_factory,
    resolve_ingestion_directory,
)
from mizan.interfaces.api.errors import ApiError
from mizan.interfaces.api.pagination import paginate
from mizan.interfaces.api.schemas import CanonicalizationRunCreate, IngestionRunCreate
from mizan.interfaces.api.serialize import datetime_to_text, uuid_to_text
from mizan.interfaces.api.settings import ApiSettings

router = APIRouter(tags=["ingestion"])


def _run_payload(run: object) -> dict[str, object]:
    return {
        "run_id": uuid_to_text(run.run_id),
        "snapshot_id": uuid_to_text(run.snapshot_id),
        "rule_version_id": uuid_to_text(run.rule_version_id),
        "started_at": datetime_to_text(run.started_at),
        "run_status": run.run_status,
        "finalized_at": datetime_to_text(run.finalized_at),
        "terminal": ingestion_run_is_terminal(run.run_status, run.finalized_at),
        "open_run_notice": open_run_notice(
            terminal=ingestion_run_is_terminal(run.run_status, run.finalized_at)
        ),
    }


def _validation_payload(item: object) -> dict[str, object]:
    return {
        "result_id": uuid_to_text(item.result_id),
        "run_id": uuid_to_text(item.run_id),
        "snapshot_id": uuid_to_text(item.snapshot_id),
        "subject_kind": item.subject_kind,
        "source_file_id": uuid_to_text(item.source_file_id),
        "raw_record_id": uuid_to_text(item.raw_record_id),
        "outcome": item.outcome,
        "recorded_at": datetime_to_text(item.recorded_at),
    }


def _ingestion_condition_payload(item: object) -> dict[str, object]:
    return {
        "condition_id": uuid_to_text(item.condition_id),
        "run_id": uuid_to_text(item.run_id),
        "snapshot_id": uuid_to_text(item.snapshot_id),
        "validation_result_id": uuid_to_text(item.validation_result_id),
        "finding_kind": item.finding_kind,
        "stage": item.stage,
        "code": item.code,
        "message": item.message,
        "file_name_context": item.file_name_context,
        "source_row_number": item.source_row_number,
        "source_record_number": item.source_record_number,
        "field_name": item.field_name,
        "original_value": item.original_value,
        "related_record_id": uuid_to_text(item.related_record_id),
        "related_source_row_number": item.related_source_row_number,
        "recorded_at": datetime_to_text(item.recorded_at),
    }


@router.get("/ingestion/sources")
def list_ingestion_sources(
    settings: ApiSettings = Depends(get_settings),
) -> dict[str, object]:
    if settings.ingestion_root is None:
        raise ApiError(
            status_code=422,
            code="unsupported_operation",
            message="Ingestion through the API requires MIZAN_API_INGESTION_ROOT.",
        )
    try:
        sources = list_ingestion_source_directories(settings.ingestion_root)
    except IngestionSourceQueryError as exc:
        raise ApiError(
            status_code=400 if exc.stage != "query" else 500,
            code="invalid_request" if exc.stage != "query" else "internal_failure",
            message=str(exc),
        ) from exc
    return {
        "items": [
            {
                "relative_path": item.relative_path,
                "file_count": item.file_count,
                "file_names": list(item.file_names),
            }
            for item in sources
        ]
    }


@router.get("/ingestion/runs")
def list_all_ingestion_runs(
    q: str | None = Query(default=None, max_length=200),
    run_status: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    records = ListIngestionRunsUseCase(session_factory=session_factory).execute(
        ListIngestionRunsRequest(q=q, run_status=run_status)
    )
    page, meta = paginate(records, limit=limit, offset=offset)
    return {
        "items": [
            {
                **_run_payload(run),
                "snapshot_reference": run.snapshot_reference,
                "rule_version_label": run.rule_version_label,
            }
            for run in page
        ],
        "pagination": meta.model_dump(),
    }


@router.post("/ingestion/runs")
def create_ingestion_run(
    payload: IngestionRunCreate,
    session_factory=Depends(get_session_factory),
    settings: ApiSettings = Depends(get_settings),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    source_directory = resolve_ingestion_directory(settings, payload.source_directory)
    result = IngestDirectoryUseCase(session_factory=session_factory).execute(
        IngestDirectoryRequest(
            source_directory=source_directory,
            snapshot_reference=payload.snapshot_reference,
            period_context=payload.period_context,
            snapshot_id=payload.snapshot_id,
            rule_version_id=payload.rule_version_id,
        )
    )
    return {
        "run_id": uuid_to_text(result.run_id),
        "snapshot_id": uuid_to_text(result.snapshot_id),
        "rule_version_id": uuid_to_text(result.rule_version_id),
        "snapshot_created": result.snapshot_created,
        "run_status": result.run_status,
        "finalized": result.finalized,
        "files_discovered": result.files_discovered,
        "recognized_files": result.recognized_files,
        "unsupported_files": result.unsupported_files,
        "files_passed": result.files_passed,
        "files_failed": result.files_failed,
        "raw_records_preserved": result.raw_records_preserved,
        "valid_records": result.valid_records,
        "invalid_records": result.invalid_records,
        "rejected_records": result.rejected_records,
        "released_records": result.released_records,
        "technical_issue_count": result.technical_issue_count,
        "observation_count": result.observation_count,
    }


@router.get("/ingestion/runs/{run_id}")
def get_ingestion_run(
    run_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetIngestionRunUseCase(session_factory=session_factory).execute(
        GetIngestionRunRequest(run_id=run_id)
    )
    return {
        "run": _run_payload(result.run),
        "validation_result_count": len(result.validation_results),
        "technical_condition_count": len(result.technical_conditions),
    }


@router.get("/ingestion/snapshots/{snapshot_id}/runs")
def list_ingestion_runs(
    snapshot_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = ListIngestionRunsForSnapshotUseCase(session_factory=session_factory).execute(
        ListIngestionRunsForSnapshotRequest(snapshot_id=snapshot_id)
    )
    page, meta = paginate(result.runs, limit=limit, offset=offset)
    return {
        "snapshot_id": uuid_to_text(snapshot_id),
        "items": [_run_payload(run) for run in page],
        "pagination": meta.model_dump(),
    }


@router.get("/ingestion/runs/{run_id}/validation-results")
def list_validation_results(
    run_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetIngestionRunUseCase(session_factory=session_factory).execute(
        GetIngestionRunRequest(run_id=run_id)
    )
    page, meta = paginate(result.validation_results, limit=limit, offset=offset)
    return {
        "run_id": uuid_to_text(run_id),
        "items": [_validation_payload(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.get("/ingestion/runs/{run_id}/technical-conditions")
def list_ingestion_technical_conditions(
    run_id: UUID,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetIngestionRunUseCase(session_factory=session_factory).execute(
        GetIngestionRunRequest(run_id=run_id)
    )
    page, meta = paginate(result.technical_conditions, limit=limit, offset=offset)
    return {
        "run_id": uuid_to_text(run_id),
        "items": [_ingestion_condition_payload(item) for item in page],
        "pagination": meta.model_dump(),
    }


@router.post("/canonicalization/runs")
def create_canonicalization_run(
    payload: CanonicalizationRunCreate,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = CanonicalizeIngestionRunUseCase(session_factory=session_factory).execute(
        CanonicalizeIngestionRunRequest(
            ingestion_run_id=payload.ingestion_run_id,
            mapping_version_id=payload.mapping_version_id,
        )
    )
    return {
        "canonicalization_run_id": uuid_to_text(result.canonicalization_run_id),
        "ingestion_run_id": uuid_to_text(result.ingestion_run_id),
        "mapping_version_id": uuid_to_text(result.mapping_version_id),
        "run_status": result.run_status,
        "finalized": result.finalized,
        "eligible_records": result.eligible_records,
        "successful_records": result.successful_records,
        "failed_records": result.failed_records,
        "canonical_records": result.canonical_records,
        "started_at": datetime_to_text(result.started_at),
        "finalized_at": datetime_to_text(result.finalized_at),
    }


@router.get("/canonicalization/runs")
def list_canonicalization_runs(
    q: str | None = Query(default=None, max_length=200),
    run_status: str | None = Query(default=None),
    ingestion_run_id: UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    records = ListCanonicalizationRunsUseCase(session_factory=session_factory).execute(
        ListCanonicalizationRunsRequest(
            q=q,
            run_status=run_status,
            ingestion_run_id=ingestion_run_id,
        )
    )
    page, meta = paginate(records, limit=limit, offset=offset)
    return {
        "items": [
            {
                "canonicalization_run_id": uuid_to_text(run.canonicalization_run_id),
                "ingestion_run_id": uuid_to_text(run.ingestion_run_id),
                "mapping_version_id": uuid_to_text(run.mapping_version_id),
                "started_at": datetime_to_text(run.started_at),
                "run_status": run.run_status,
                "finalized_at": datetime_to_text(run.finalized_at),
            }
            for run in page
        ],
        "pagination": meta.model_dump(),
    }


@router.get("/canonicalization/runs/{canonicalization_run_id}")
def get_canonicalization_run(
    canonicalization_run_id: UUID,
    session_factory=Depends(get_session_factory),
) -> dict[str, object]:
    session_factory = require_session_factory(session_factory)
    result = GetCanonicalizationRunUseCase(session_factory=session_factory).execute(
        GetCanonicalizationRunRequest(canonicalization_run_id=canonicalization_run_id)
    )
    run = result.run
    return {
        "canonicalization_run_id": uuid_to_text(run.canonicalization_run_id),
        "ingestion_run_id": uuid_to_text(run.ingestion_run_id),
        "mapping_version_id": uuid_to_text(run.mapping_version_id),
        "started_at": datetime_to_text(run.started_at),
        "run_status": run.run_status,
        "finalized_at": datetime_to_text(run.finalized_at),
        "terminal": canonicalization_run_is_terminal(run.run_status, run.finalized_at),
        "open_run_notice": open_run_notice(
            terminal=canonicalization_run_is_terminal(run.run_status, run.finalized_at)
        ),
        "eligible_records": result.counts.eligible_records,
        "successful_records": result.counts.successful_records,
        "failed_records": result.counts.failed_records,
        "canonical_records": result.counts.canonical_records,
    }
