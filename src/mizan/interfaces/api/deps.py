"""Request-scoped API dependencies."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker

from mizan.interfaces.api.errors import ApiError
from mizan.interfaces.api.settings import ApiSettings


class SessionFactoryHandle:
    """Defer a missing-database failure until a handler actually needs the factory.

    FastAPI resolves dependencies before request-body validation. Raising here would
    turn invalid requests into HTTP 503 whenever the database is unavailable.
    """

    def __init__(self, factory: sessionmaker[Session] | None) -> None:
        self._factory = factory

    def _require(self) -> sessionmaker[Session]:
        if self._factory is None:
            raise ApiError(
                status_code=503,
                code="database_unavailable",
                message="The database is unavailable.",
            )
        return self._factory

    def __call__(self, *args: Any, **kwargs: Any) -> Session:
        return self._require()(*args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._require(), name)


def get_settings(request: Request) -> ApiSettings:
    return request.app.state.api_settings


def get_session_factory(request: Request) -> SessionFactoryHandle:
    return SessionFactoryHandle(getattr(request.app.state, "session_factory", None))


def require_session_factory(handle: SessionFactoryHandle) -> sessionmaker[Session]:
    """Return the real session factory after request validation has succeeded."""
    return handle._require()


def resolve_ingestion_directory(settings: ApiSettings, source_directory: str) -> Path:
    """Resolve a declared local directory inside the configured ingestion root."""
    if settings.ingestion_root is None:
        raise ApiError(
            status_code=422,
            code="unsupported_operation",
            message="Ingestion through the API requires MIZAN_API_INGESTION_ROOT.",
        )
    root = settings.ingestion_root.expanduser().resolve()
    requested = Path(source_directory)
    candidate = requested if requested.is_absolute() else root / requested
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as exc:
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message="The source directory is outside the configured ingestion root.",
        ) from exc
    if not resolved.is_dir():
        raise ApiError(
            status_code=400,
            code="invalid_request",
            message="The source directory does not exist.",
        )
    return resolved
