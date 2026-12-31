"""Unit tests for secret redaction and database settings fail-closed behavior."""

from __future__ import annotations

from pathlib import Path

import pytest

from mizan.infrastructure.database.settings import DatabaseConfigurationError, DatabaseSettings
from mizan.shared.utilities.redaction import redact_text

pytestmark = pytest.mark.unit


def test_redact_text_hides_url_password() -> None:
    message = "could not connect: postgresql://mizan:super-secret@localhost:5433/mizan"
    redacted = redact_text(message)
    assert "super-secret" not in redacted
    assert "postgresql://mizan:***@localhost:5433/mizan" in redacted


def test_redact_text_hides_configured_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_PASSWORD", "local-secret")
    redacted = redact_text("password local-secret was rejected")
    assert "local-secret" not in redacted
    assert "***" in redacted


def test_redact_text_hides_password_loaded_only_from_env_file(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text("POSTGRES_PASSWORD=file-only-secret\n", encoding="utf-8")
    monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("MIZAN_TEST_DATABASE_URL", raising=False)
    monkeypatch.setattr("mizan.shared.utilities.redaction._ENV_FILE", env_file)

    redacted = redact_text("connection failed for password file-only-secret")
    assert "file-only-secret" not in redacted
    assert "***" in redacted


def test_from_env_rejects_empty_password() -> None:
    with pytest.raises(DatabaseConfigurationError, match="POSTGRES_PASSWORD"):
        DatabaseSettings.from_env(
            {
                "POSTGRES_HOST": "localhost",
                "POSTGRES_PORT": "5432",
                "POSTGRES_DB": "mizan",
                "POSTGRES_USER": "mizan",
                "POSTGRES_PASSWORD": "",
            }
        )


def test_from_env_rejects_database_url_without_password() -> None:
    with pytest.raises(DatabaseConfigurationError, match="DATABASE_URL must include"):
        DatabaseSettings.from_env({"DATABASE_URL": "postgresql://mizan@localhost:5432/mizan"})


def test_from_env_rejects_non_positive_timeout() -> None:
    with pytest.raises(DatabaseConfigurationError, match="positive whole number"):
        DatabaseSettings.from_env(
            {
                "POSTGRES_HOST": "localhost",
                "POSTGRES_PORT": "5432",
                "POSTGRES_DB": "mizan",
                "POSTGRES_USER": "mizan",
                "POSTGRES_PASSWORD": "mizanpass",
                "MIZAN_DB_CONNECT_TIMEOUT": "0",
            }
        )


def test_from_env_rejects_invalid_port() -> None:
    with pytest.raises(DatabaseConfigurationError, match="between 1 and 65535"):
        DatabaseSettings.from_env(
            {
                "POSTGRES_HOST": "localhost",
                "POSTGRES_PORT": "70000",
                "POSTGRES_DB": "mizan",
                "POSTGRES_USER": "mizan",
                "POSTGRES_PASSWORD": "mizanpass",
            }
        )


def test_safe_target_omits_credentials() -> None:
    settings = DatabaseSettings.from_env(
        {
            "POSTGRES_HOST": "localhost",
            "POSTGRES_PORT": "5432",
            "POSTGRES_DB": "mizan",
            "POSTGRES_USER": "mizan",
            "POSTGRES_PASSWORD": "mizanpass",
        }
    )
    assert settings.safe_target == "localhost:5432/mizan"
    assert "mizanpass" not in settings.safe_target
    assert "mizanpass" not in repr(settings)
