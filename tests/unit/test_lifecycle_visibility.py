"""Unit tests for stored lifecycle visibility helpers."""

from datetime import UTC, datetime

import pytest

from mizan.application.lifecycle import (
    OPEN_RUN_NOTICE,
    canonicalization_run_is_terminal,
    ingestion_run_is_terminal,
    matching_run_is_terminal,
    open_run_notice,
)


@pytest.mark.unit
def test_open_matching_and_canonicalization_runs_are_not_terminal() -> None:
    assert matching_run_is_terminal("RUNNING", None) is False
    assert canonicalization_run_is_terminal("RUNNING", None) is False
    assert matching_run_is_terminal("COMPLETED", datetime(2027, 1, 1, tzinfo=UTC)) is True
    assert canonicalization_run_is_terminal("FAILED", datetime(2027, 1, 1, tzinfo=UTC)) is True
    assert open_run_notice(terminal=False) == OPEN_RUN_NOTICE
    assert open_run_notice(terminal=True) is None


@pytest.mark.unit
def test_open_ingestion_run_is_not_treated_as_finalized() -> None:
    assert ingestion_run_is_terminal("open", None) is False
    assert ingestion_run_is_terminal("finalized", datetime(2027, 1, 1, tzinfo=UTC)) is True
