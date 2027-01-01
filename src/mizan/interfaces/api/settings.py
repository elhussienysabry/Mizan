"""API process settings loaded from the environment.

Secrets stay outside source code. The API binds to loopback by default and
does not enable CORS unless origins are listed explicitly.
"""

from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

_ENV_FILE = Path(__file__).resolve().parents[4] / ".env"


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


DEFAULT_BIND_HOST = "127.0.0.1"
DEFAULT_BIND_PORT = 8000
DEFAULT_REQUEST_SIZE_BYTES = 1_048_576
DEFAULT_PAGE_LIMIT = 50
MAX_PAGE_LIMIT = 200


class ApiConfigurationError(RuntimeError):
    """Raised when API settings are missing or not usable."""


@dataclass(frozen=True)
class ApiSettings:
    """Resolved local API settings."""

    bind_host: str
    bind_port: int
    cors_origins: tuple[str, ...]
    max_request_bytes: int
    ingestion_root: Path | None
    default_page_limit: int = DEFAULT_PAGE_LIMIT
    max_page_limit: int = MAX_PAGE_LIMIT

    def __post_init__(self) -> None:
        if not self.bind_host.strip():
            raise ApiConfigurationError("MIZAN_API_HOST must not be blank.")
        if not 1 <= self.bind_port <= 65535:
            raise ApiConfigurationError("MIZAN_API_PORT must be between 1 and 65535.")
        if self.max_request_bytes < 1:
            raise ApiConfigurationError("MIZAN_API_MAX_REQUEST_BYTES must be positive.")
        if any(origin.strip() == "*" for origin in self.cors_origins):
            raise ApiConfigurationError(
                "MIZAN_API_CORS_ORIGINS must not include a wildcard origin."
            )

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> ApiSettings:
        """Build API settings from environment variables or a local `.env` file."""
        merged: dict[str, str] = {}
        if env is None:
            merged.update(_read_env_file(_ENV_FILE))
            merged.update(os.environ)
        else:
            merged.update(env)

        ingestion_root_value = merged.get("MIZAN_API_INGESTION_ROOT", "").strip()
        ingestion_root = Path(ingestion_root_value) if ingestion_root_value else None
        origins = tuple(
            origin.strip()
            for origin in merged.get("MIZAN_API_CORS_ORIGINS", "").split(",")
            if origin.strip()
        )
        return cls(
            bind_host=merged.get("MIZAN_API_HOST", DEFAULT_BIND_HOST).strip() or DEFAULT_BIND_HOST,
            bind_port=_parse_int(merged.get("MIZAN_API_PORT"), DEFAULT_BIND_PORT, "MIZAN_API_PORT"),
            cors_origins=origins,
            max_request_bytes=_parse_int(
                merged.get("MIZAN_API_MAX_REQUEST_BYTES"),
                DEFAULT_REQUEST_SIZE_BYTES,
                "MIZAN_API_MAX_REQUEST_BYTES",
            ),
            ingestion_root=ingestion_root,
        )


def _parse_int(value: str | None, default: int, name: str) -> int:
    if value is None or not str(value).strip():
        return default
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise ApiConfigurationError(f"{name} must be a whole number.") from exc
