"""Redact secrets from operator-facing text.

Logs and CLI errors may be copied or shared. They must not carry database
passwords, full connection strings, or other configured secret values.
"""

from __future__ import annotations

import os
import re
from collections.abc import Iterable, Mapping
from pathlib import Path

_URL_PASSWORD = re.compile(
    r"((?:postgresql(?:\+[\w]+)?|postgres)://[^:/?#]+:)([^@/?#]+)(@)",
    re.IGNORECASE,
)
_SECRET_ENV_NAMES = (
    "POSTGRES_PASSWORD",
    "DATABASE_URL",
    "MIZAN_TEST_DATABASE_URL",
)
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


def _url_password(value: str) -> str | None:
    match = _URL_PASSWORD.search(value)
    if match is None:
        return None
    return match.group(2)


def collect_configured_secrets(
    env: Mapping[str, str] | None = None,
    *,
    env_file: Path | None = None,
) -> tuple[str, ...]:
    """Return secret values from the process environment and the local `.env` file."""
    merged: dict[str, str] = {}
    if env is None:
        merged.update(_read_env_file(_ENV_FILE if env_file is None else env_file))
        merged.update(os.environ)
    else:
        merged.update(env)

    secrets: list[str] = []
    for name in _SECRET_ENV_NAMES:
        value = merged.get(name, "")
        if value:
            secrets.append(value)
            url_password = _url_password(value)
            if url_password:
                secrets.append(url_password)
    return tuple(secrets)


def redact_text(value: str, extra_secrets: Iterable[str] = ()) -> str:
    """Return ``value`` with URL passwords and known secret strings replaced."""
    redacted = _URL_PASSWORD.sub(r"\1***\3", value)
    secrets = sorted(
        {secret for secret in (*collect_configured_secrets(), *extra_secrets) if secret},
        key=len,
        reverse=True,
    )
    for secret in secrets:
        redacted = redacted.replace(secret, "***")
    return redacted
