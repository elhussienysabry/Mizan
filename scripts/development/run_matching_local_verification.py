"""Run the local-only Phase 8.8 matching verification route.

Usage:
    python scripts/development/run_matching_local_verification.py

The route uses an isolated local verification/test database, never the
developer database. It seeds controlled synthetic fixtures, executes both
supported boundaries across two scopes twice, verifies results, and writes a
local JSON result under ``artifacts/local-verification/``.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from sqlalchemy.engine import make_url

PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT / "src") not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT / "src"))

from mizan.infrastructure.database.engine import (  # noqa: E402
    build_session_factory,
    create_engine_from_settings,
)
from mizan.infrastructure.database.settings import DatabaseSettings  # noqa: E402
from mizan.infrastructure.verification.matching_local_route import (  # noqa: E402
    run_local_matching_verification,
)

ALEMBIC_INI = PROJECT_ROOT / "alembic.ini"
DEFAULT_RESULT = (
    PROJECT_ROOT / "artifacts" / "local-verification" / "phase-8.8-matching-verification.json"
)


def _settings_from_url(value: str) -> DatabaseSettings:
    url = make_url(value)
    drivername = "postgresql+psycopg" if url.drivername == "postgresql" else url.drivername
    return DatabaseSettings(
        host=url.host or "localhost",
        port=url.port or 5432,
        database=url.database or "mizan_test",
        user=url.username or "",
        password=url.password or "",
        connect_timeout=5,
        drivername=drivername,
    )


def _resolve_url(explicit: str | None) -> str:
    if explicit:
        return explicit
    for name in ("MIZAN_LOCAL_VERIFICATION_DATABASE_URL", "MIZAN_TEST_DATABASE_URL"):
        value = os.environ.get(name, "").strip()
        if value:
            return value
    base = DatabaseSettings.from_env()
    if not base.database.endswith("_test"):
        return base.with_database(f"{base.database}_test").sqlalchemy_url()
    return base.sqlalchemy_url()


def _ensure_database(settings: DatabaseSettings) -> None:
    if not settings.database:
        raise RuntimeError("verification database name is empty")
    with psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname="postgres",
        user=settings.user,
        password=settings.password,
        connect_timeout=settings.connect_timeout,
        autocommit=True,
    ) as connection:
        exists = connection.execute(
            "SELECT 1 FROM pg_database WHERE datname = %s", (settings.database,)
        ).fetchone()
        if not exists:
            connection.execute(f'CREATE DATABASE "{settings.database}"')


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database-url", default=None)
    parser.add_argument("--result-path", type=Path, default=DEFAULT_RESULT)
    args = parser.parse_args()

    url = _resolve_url(args.database_url)
    settings = _settings_from_url(url)
    if settings.database == DatabaseSettings.from_env().database:
        raise SystemExit(
            "refusing to run local verification against the developer database; "
            "use a separate verification/test database"
        )
    _ensure_database(settings)

    alembic_config = Config(str(ALEMBIC_INI))
    alembic_config.set_main_option("sqlalchemy.url", settings.sqlalchemy_url())
    command.upgrade(alembic_config, "head")

    engine = create_engine_from_settings(settings)
    try:
        session_factory = build_session_factory(engine)
        result = run_local_matching_verification(
            session_factory,
            result_path=args.result_path,
        )
    finally:
        engine.dispose()

    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
