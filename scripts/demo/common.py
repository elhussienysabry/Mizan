"""Shared helpers for the isolated MIZAN demonstration database."""

from __future__ import annotations

import os
from pathlib import Path

from sqlalchemy.engine import make_url

from mizan.infrastructure.database.settings import DatabaseSettings

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEMO_DATABASE = "mizan_demo"
PROTECTED_DATABASES = frozenset({"mizan", "mizan_test", "postgres", "template0", "template1"})
DEMO_INPUT_ROOT = PROJECT_ROOT / "data" / "demo" / "input"


def demo_settings() -> DatabaseSettings:
    """Return settings for the isolated demonstration database."""
    base = DatabaseSettings.from_env()
    override = os.environ.get("MIZAN_DEMO_DATABASE", DEMO_DATABASE).strip() or DEMO_DATABASE
    if override in PROTECTED_DATABASES or override.endswith("_test"):
        raise RuntimeError(f"refusing to use protected database {override!r} for the demonstration")
    return base.with_database(override)


def demo_database_url() -> str:
    """Return the demonstration SQLAlchemy URL, including the password."""
    return demo_settings().sqlalchemy_url()


def configured_url_for(database: str) -> str:
    """Return a connection URL for one database name on the configured server."""
    settings = DatabaseSettings.from_env()
    url = make_url(settings.sqlalchemy_url())
    return url.set(database=database).render_as_string(hide_password=False)
