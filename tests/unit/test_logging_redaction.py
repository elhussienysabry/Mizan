"""Unit tests for secret-safe operational logging."""

from __future__ import annotations

import logging

import pytest

from mizan.infrastructure.logging import SecretRedactingFilter

pytestmark = pytest.mark.unit


def test_logging_filter_redacts_password(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("POSTGRES_PASSWORD", "log-secret")
    record = logging.LogRecord(
        name="mizan.test",
        level=logging.ERROR,
        pathname=__file__,
        lineno=1,
        msg="database failed for password log-secret",
        args=(),
        exc_info=None,
    )
    assert SecretRedactingFilter().filter(record) is True
    assert "log-secret" not in str(record.msg)
    assert "***" in str(record.msg)
