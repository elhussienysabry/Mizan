"""Create and migrate the isolated MIZAN demonstration database."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.demo.common import DEMO_INPUT_ROOT, PROJECT_ROOT, demo_settings


def main() -> int:
    settings = demo_settings()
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
            "SELECT 1 FROM pg_database WHERE datname = %s",
            (settings.database,),
        ).fetchone()
        if not exists:
            connection.execute(f'CREATE DATABASE "{settings.database}"')

    env = os.environ.copy()
    env["DATABASE_URL"] = settings.sqlalchemy_url()
    env["POSTGRES_DB"] = settings.database
    completed = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=str(PROJECT_ROOT),
        env=env,
        check=False,
    )
    if completed.returncode != 0:
        return completed.returncode

    print(f"Demonstration database ready: {settings.safe_target}")
    print(f"Ingestion root: {DEMO_INPUT_ROOT}")
    print("This setup does not modify the configured development database.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
