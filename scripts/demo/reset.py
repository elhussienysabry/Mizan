"""Drop only the isolated MIZAN demonstration database."""

from __future__ import annotations

import sys
from pathlib import Path

import psycopg

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scripts.demo.common import PROTECTED_DATABASES, demo_settings


def main() -> int:
    settings = demo_settings()
    if settings.database in PROTECTED_DATABASES:
        raise RuntimeError(f"refusing to drop protected database {settings.database}")

    with psycopg.connect(
        host=settings.host,
        port=settings.port,
        dbname="postgres",
        user=settings.user,
        password=settings.password,
        connect_timeout=settings.connect_timeout,
        autocommit=True,
    ) as connection:
        connection.execute(
            """
            SELECT pg_terminate_backend(pid)
            FROM pg_stat_activity
            WHERE datname = %s AND pid <> pg_backend_pid()
            """,
            (settings.database,),
        )
        connection.execute(f'DROP DATABASE IF EXISTS "{settings.database}"')

    print(f"Dropped demonstration database {settings.database}.")
    print("The configured development database and test database were not changed.")
    print("Demo CSV files under data/demo/input were not deleted.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
