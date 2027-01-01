"""FastAPI application factory for the MIZAN Application API."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session, sessionmaker
from starlette.exceptions import HTTPException as StarletteHTTPException

from mizan.infrastructure.database.engine import get_session_factory
from mizan.infrastructure.logging import configure_logging
from mizan.interfaces.api.errors import (
    ApiError,
    api_error_handler,
    http_exception_handler,
    unhandled_error_handler,
    validation_error_handler,
)
from mizan.interfaces.api.middleware import CorrelationAndLimitMiddleware
from mizan.interfaces.api.routers import (
    comparison,
    financial,
    health,
    ingestion,
    matching,
    technical,
)
from mizan.interfaces.api.settings import ApiSettings

_UNSET = object()


def create_app(
    *,
    settings: ApiSettings | None = None,
    session_factory: sessionmaker[Session] | None | object = _UNSET,
) -> FastAPI:
    """Build the local Application API. Handlers call existing use cases only."""
    configure_logging()
    resolved = settings or ApiSettings.from_env()
    app = FastAPI(
        title="MIZAN Application API",
        version="0.1.0",
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url="/redoc",
        description=(
            "Local application API adapter. It exposes existing use cases and does not "
            "resolve OQ-006 or implement production authentication."
        ),
    )
    app.state.api_settings = resolved
    if session_factory is _UNSET:
        try:
            app.state.session_factory = get_session_factory()
        except Exception:
            app.state.session_factory = None
    else:
        app.state.session_factory = session_factory

    app.add_middleware(
        CorrelationAndLimitMiddleware,
        max_request_bytes=resolved.max_request_bytes,
    )
    if resolved.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(resolved.cors_origins),
            allow_credentials=False,
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type", "X-Request-ID"],
            expose_headers=["X-Request-ID"],
        )

    app.add_exception_handler(ApiError, api_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_exception_handler)
    app.add_exception_handler(RuntimeError, unhandled_error_handler)
    app.add_exception_handler(Exception, unhandled_error_handler)

    app.include_router(health.router)
    app.include_router(ingestion.router)
    app.include_router(matching.router)
    app.include_router(financial.router)
    app.include_router(comparison.router)
    app.include_router(technical.router)
    return app


def main() -> None:
    """Run the API on the configured local bind address."""
    import uvicorn

    settings = ApiSettings.from_env()
    uvicorn.run(
        "mizan.interfaces.api.app:create_app",
        factory=True,
        host=settings.bind_host,
        port=settings.bind_port,
    )
