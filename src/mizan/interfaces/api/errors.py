"""Map application failures onto stable HTTP error responses."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from mizan.shared.utilities.redaction import redact_text

logger = logging.getLogger(__name__)

_STAGE_STATUS = {
    "request_validation": (400, "invalid_request"),
    "input_validation": (400, "invalid_request"),
    "boundary_validation": (400, "invalid_request"),
    "scope_validation": (400, "invalid_request"),
    "rule_validation": (400, "invalid_request"),
    "configuration": (400, "invalid_request"),
    "mapping_resolution": (400, "invalid_request"),
    "ingestion": (400, "invalid_request"),
    "preflight": (400, "invalid_request"),
    "not_found": (404, "missing_resource"),
    "query": (500, "internal_failure"),
    "read": (500, "internal_failure"),
    "database_initialization": (503, "database_unavailable"),
    "persistence": (503, "database_unavailable"),
    "run_state": (409, "invalid_lifecycle"),
    "lifecycle": (409, "invalid_lifecycle"),
    "finalization": (409, "invalid_lifecycle"),
    "run_creation": (409, "invalid_lifecycle"),
    "record_processing": (409, "invalid_lifecycle"),
    "context_resolution": (409, "invalid_lifecycle"),
    "integrity": (409, "invalid_lifecycle"),
    "subject_state": (409, "invalid_lifecycle"),
    "comparison": (409, "incompatible_comparison"),
    "evidence": (409, "missing_evidence"),
    "unsupported": (422, "unsupported_operation"),
}


class ApiError(Exception):
    """HTTP-facing error raised by the API adapter only."""

    def __init__(
        self,
        *,
        status_code: int,
        code: str,
        message: str,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}


def error_body(
    *,
    code: str,
    message: str,
    correlation_id: str,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return the stable error envelope."""
    payload: dict[str, Any] = {
        "error": {
            "code": code,
            "message": message,
            "correlation_id": correlation_id,
        }
    }
    if details:
        payload["error"]["details"] = details
    return payload


def _correlation_id(request: Request) -> str:
    return str(getattr(request.state, "correlation_id", "") or "")


def _safe_message(message: str) -> str:
    return redact_text(message)


def map_application_error(exc: Exception) -> tuple[int, str, str]:
    """Map an application error to status, code, and a safe message."""
    stage = str(getattr(exc, "stage", "") or "")
    message = _safe_message(str(exc))
    lowered = message.lower()

    if "not found" in lowered:
        return 404, "missing_resource", message
    if stage == "persistence" and any(
        token in lowered
        for token in (
            "not usable",
            "integrity",
            "validated",
            "already",
            "not running",
            "finalized",
            "lifecycle",
            "belongs to another",
        )
    ):
        return 409, "invalid_lifecycle", message
    if stage in _STAGE_STATUS:
        status_code, code = _STAGE_STATUS[stage]
        if status_code >= 500:
            return status_code, code, _public_failure_message(code)
        return status_code, code, message
    if "database" in lowered and ("unavailable" in lowered or "initialize" in lowered):
        return 503, "database_unavailable", "The database is unavailable."
    if any(token in lowered for token in ("already", "not running", "lifecycle", "finalized")):
        return 409, "invalid_lifecycle", message
    if "evidence" in lowered and "missing" in lowered:
        return 409, "missing_evidence", message
    return 400, "invalid_request", message


def _public_failure_message(code: str) -> str:
    if code == "database_unavailable":
        return "The database is unavailable."
    return "The request could not be completed."


async def api_error_handler(request: Request, exc: ApiError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(
            code=exc.code,
            message=_safe_message(exc.message),
            correlation_id=_correlation_id(request),
            details=exc.details,
        ),
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content=error_body(
            code="invalid_request",
            message="The request is invalid.",
            correlation_id=_correlation_id(request),
            details={"fields": json_safe_errors(exc.errors())},
        ),
    )


def json_safe_errors(errors: list[dict[str, Any]]) -> list[dict[str, Any]]:
    safe: list[dict[str, Any]] = []
    for item in errors:
        safe.append(
            {
                "loc": [str(part) for part in item.get("loc", ())],
                "msg": str(item.get("msg", "invalid value")),
                "type": str(item.get("type", "value_error")),
            }
        )
    return safe


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    code = "invalid_request"
    if exc.status_code == 404:
        code = "missing_resource"
    elif exc.status_code == 405:
        code = "unsupported_operation"
    elif exc.status_code == 413:
        code = "request_too_large"
    message = (
        _safe_message(str(exc.detail)) if exc.detail else "The request could not be completed."
    )
    return JSONResponse(
        status_code=exc.status_code,
        content=error_body(
            code=code,
            message=message,
            correlation_id=_correlation_id(request),
        ),
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    correlation_id = _correlation_id(request)
    if hasattr(exc, "stage"):
        status_code, code, message = map_application_error(exc)
        if status_code >= 500:
            logger.exception("API request failed [%s]", correlation_id)
        return JSONResponse(
            status_code=status_code,
            content=error_body(
                code=code,
                message=message,
                correlation_id=correlation_id,
            ),
        )

    logger.exception("Unexpected API failure [%s]", correlation_id)
    return JSONResponse(
        status_code=500,
        content=error_body(
            code="internal_failure",
            message="The request could not be completed.",
            correlation_id=correlation_id,
        ),
    )
