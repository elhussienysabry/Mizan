"""Health, readiness, and safe system metadata endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

from mizan import __version__
from mizan.application.use_cases.query_operational_status import GetOperationalStatusUseCase
from mizan.infrastructure.database.health import check_database_health
from mizan.interfaces.api.deps import get_session_factory, require_session_factory

router = APIRouter(tags=["health"])


def _database_payload(request: Request) -> tuple[bool, dict[str, object]]:
    factory = getattr(request.app.state, "session_factory", None)
    if factory is None:
        return False, {"healthy": False}
    health = check_database_health(engine=factory.kw["bind"])
    return health.healthy, {"healthy": health.healthy}


@router.get("/health/live")
def liveness() -> dict[str, str]:
    return {"status": "live"}


@router.get("/health/ready")
def readiness(request: Request) -> JSONResponse:
    healthy, database = _database_payload(request)
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={"status": "ready" if healthy else "not_ready", "database": database},
    )


@router.get("/health/database")
def database_status(request: Request) -> dict[str, object]:
    factory = require_session_factory(get_session_factory(request))
    health = check_database_health(engine=factory.kw["bind"])
    return {"healthy": health.healthy}


@router.get("/system/metadata")
def system_metadata(request: Request) -> dict[str, object]:
    settings = request.app.state.api_settings
    return {
        "name": "MIZAN",
        "version": __version__,
        "interface": "application-api",
        "authentication": "not_implemented",
        "bind_host": settings.bind_host,
        "cors_origins_configured": bool(settings.cors_origins),
        "ingestion_root_configured": settings.ingestion_root is not None,
        "oq_006": "unresolved",
    }


@router.get("/system/operational-status")
def operational_status(request: Request) -> dict[str, object]:
    session_factory = require_session_factory(get_session_factory(request))
    result = GetOperationalStatusUseCase(session_factory=session_factory).execute()
    return {
        "database_healthy": result.database_healthy,
        "open_ingestion_run_count": result.open_ingestion_run_count,
        "open_canonicalization_run_count": result.open_canonicalization_run_count,
        "open_matching_run_count": result.open_matching_run_count,
        "automatic_retry": result.automatic_retry,
        "automatic_resume": result.automatic_resume,
        "interrupted_run_detection": result.interrupted_run_detection,
        "open_run_notice": result.open_run_notice,
    }
