"""Central database configuration for MIZAN infrastructure.

Settings come from environment variables. A local `.env` file at the repository
root is read when it exists, but real environment variables always win.
Credentials are never logged and never written in source code.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

from sqlalchemy.engine import URL, make_url

REQUIRED_VARIABLES = (
    "POSTGRES_HOST",
    "POSTGRES_PORT",
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
)

DEFAULT_CONNECT_TIMEOUT_SECONDS = 5

_ENV_FILE = Path(__file__).resolve().parents[4] / ".env"


class DatabaseConfigurationError(RuntimeError):
    """Raised when the database settings are missing or not usable."""


def _read_env_file(path: Path) -> dict[str, str]:
    """Return simple KEY=VALUE pairs from a `.env` file. Never raises."""
    values: dict[str, str] = {}
    try:
        content = path.read_text(encoding="utf-8")
    except OSError:
        return values
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip("'\"")
    return values


@dataclass(frozen=True)
class DatabaseSettings:
    """Resolved PostgreSQL connection settings."""

    host: str
    port: int
    database: str
    user: str
    password: str = field(repr=False)
    connect_timeout: int = DEFAULT_CONNECT_TIMEOUT_SECONDS
    drivername: str = "postgresql+psycopg"

    def url(self) -> URL:
        """Return the SQLAlchemy URL. Treat the result as a secret."""
        return URL.create(
            drivername=self.drivername,
            username=self.user,
            password=self.password,
            host=self.host,
            port=self.port,
            database=self.database,
        )

    def sqlalchemy_url(self) -> str:
        """Return the URL as a string, including the password."""
        return self.url().render_as_string(hide_password=False)

    @property
    def safe_target(self) -> str:
        """Return a log-safe description of the target, without credentials."""
        return f"{self.host}:{self.port}/{self.database}"

    def __post_init__(self) -> None:
        """Reject unusable numeric settings. Password presence is checked at load."""
        if not 1 <= self.port <= 65535:
            raise DatabaseConfigurationError("POSTGRES_PORT must be between 1 and 65535.")
        if self.connect_timeout < 1:
            raise DatabaseConfigurationError(
                "MIZAN_DB_CONNECT_TIMEOUT must be a positive whole number of seconds."
            )

    def with_database(self, database: str) -> DatabaseSettings:
        """Return a copy of the settings that points at another database."""
        return DatabaseSettings(
            host=self.host,
            port=self.port,
            database=database,
            user=self.user,
            password=self.password,
            connect_timeout=self.connect_timeout,
            drivername=self.drivername,
        )

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> DatabaseSettings:
        """Build settings from environment variables or a full database URL."""
        merged: dict[str, str] = {}
        if env is None:
            merged.update(_read_env_file(_ENV_FILE))
            merged.update(os.environ)
        else:
            merged.update(env)

        connect_timeout = _parse_timeout(merged.get("MIZAN_DB_CONNECT_TIMEOUT"))

        direct_url = merged.get("DATABASE_URL", "").strip()
        if direct_url:
            settings = cls._from_url(direct_url, connect_timeout)
            if settings is not None:
                return settings

        missing = [name for name in REQUIRED_VARIABLES if not merged.get(name, "").strip()]
        if missing:
            names = ", ".join(missing)
            raise DatabaseConfigurationError(
                f"Missing database configuration: {names}. "
                "Copy .env.example to .env and set local values."
            )

        password = merged["POSTGRES_PASSWORD"]
        if not password:
            raise DatabaseConfigurationError(
                "Missing database configuration: POSTGRES_PASSWORD. "
                "Copy .env.example to .env and set local values."
            )

        return cls(
            host=merged["POSTGRES_HOST"].strip(),
            port=_parse_port(merged["POSTGRES_PORT"]),
            database=merged["POSTGRES_DB"].strip(),
            user=merged["POSTGRES_USER"].strip(),
            password=password,
            connect_timeout=connect_timeout,
        )

    @classmethod
    def _from_url(cls, value: str, connect_timeout: int) -> DatabaseSettings | None:
        """Build settings from a URL. An incomplete URL gives None."""
        try:
            url = make_url(value)
        except Exception as exc:  # malformed URL text
            raise DatabaseConfigurationError("DATABASE_URL is not a valid database URL.") from exc

        if not url.host or not url.database or not url.username:
            return None

        if url.password is None or url.password == "":
            raise DatabaseConfigurationError("DATABASE_URL must include a database password.")

        drivername = url.drivername
        if drivername == "postgresql":
            drivername = "postgresql+psycopg"

        return cls(
            host=url.host,
            port=url.port or 5432,
            database=url.database,
            user=url.username,
            password=url.password,
            connect_timeout=connect_timeout,
            drivername=drivername,
        )


def _parse_port(value: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise DatabaseConfigurationError("POSTGRES_PORT must be a whole number.") from exc


def _parse_timeout(value: str | None) -> int:
    if not value:
        return DEFAULT_CONNECT_TIMEOUT_SECONDS
    try:
        return int(value)
    except ValueError as exc:
        raise DatabaseConfigurationError(
            "MIZAN_DB_CONNECT_TIMEOUT must be a whole number of seconds."
        ) from exc
