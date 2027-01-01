"""Unit tests for safe reliability error mapping."""

import pytest

from mizan.interfaces.api.errors import map_application_error


class _StagedError(RuntimeError):
    def __init__(self, message: str, *, stage: str) -> None:
        super().__init__(message)
        self.stage = stage


@pytest.mark.unit
def test_repeated_engine_persist_maps_to_lifecycle_conflict() -> None:
    status, code, message = map_application_error(
        _StagedError(
            "matching run already has comparison units; engine results cannot be persisted twice",
            stage="persistence",
        )
    )
    assert status == 409
    assert code == "invalid_lifecycle"
    assert "already has comparison units" in message


@pytest.mark.unit
def test_genuine_persistence_failure_stays_database_unavailable() -> None:
    status, code, message = map_application_error(
        _StagedError(
            "could not persist engine results atomically: connection lost",
            stage="persistence",
        )
    )
    assert status == 503
    assert code == "database_unavailable"
    assert message == "The database is unavailable."
    assert "connection lost" not in message
