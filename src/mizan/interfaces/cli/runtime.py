"""Shared CLI runtime helpers."""

from __future__ import annotations

import uuid
from collections.abc import Callable

import typer
from sqlalchemy.orm import Session, sessionmaker

from mizan.infrastructure.database.engine import dispose_engine, get_session_factory
from mizan.infrastructure.database.settings import DatabaseConfigurationError, DatabaseSettings
from mizan.shared.utilities.redaction import redact_text

SessionFactoryProvider = Callable[[], sessionmaker[Session]]


def operator_text(value: object) -> str:
    """Return operator-facing text with configured secrets removed."""
    extra_secrets: list[str] = []
    try:
        settings = DatabaseSettings.from_env()
    except DatabaseConfigurationError:
        settings = None
    if settings is not None:
        extra_secrets.extend((settings.password, settings.sqlalchemy_url()))
    return redact_text(str(value), extra_secrets=extra_secrets)


def resolve_factory(
    session_factory_provider: SessionFactoryProvider | None,
) -> sessionmaker[Session]:
    """Return the injected or process-wide session factory."""
    if session_factory_provider is not None:
        return session_factory_provider()
    return get_session_factory()


def finish_runtime(session_factory_provider: SessionFactoryProvider | None) -> None:
    """Dispose the process-wide engine after a default CLI command."""
    if session_factory_provider is None:
        dispose_engine()


def parse_uuid(value: str, field_name: str) -> uuid.UUID:
    """Parse one UUID or exit with a usage error."""
    try:
        return uuid.UUID(value)
    except ValueError as exc:
        typer.echo(f"{field_name} must be a UUID.", err=True)
        raise typer.Exit(code=2) from exc


def fail(message: str, *, code: int = 1) -> None:
    """Print a safe error and exit."""
    typer.echo(operator_text(message), err=True)
    raise typer.Exit(code=code)
