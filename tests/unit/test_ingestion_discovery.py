"""Unit tests for read-only ingestion file discovery."""

from __future__ import annotations

from pathlib import Path

import pytest

from mizan.infrastructure.ingestion import (
    BANK_TRANSACTIONS_FILE,
    GATEWAY_SETTLEMENT_LINES_FILE,
    GATEWAY_SETTLEMENTS_FILE,
    ORDERS_FILE,
    PAYMENTS_FILE,
    SCHEMA_BY_FILE,
    SourceCategory,
    codes,
    discover_source_files,
)

ALL_SOURCE_FILES = (
    BANK_TRANSACTIONS_FILE,
    GATEWAY_SETTLEMENT_LINES_FILE,
    GATEWAY_SETTLEMENTS_FILE,
    ORDERS_FILE,
    PAYMENTS_FILE,
)


def _create_files(root: Path, names: tuple[str, ...]) -> None:
    for name in names:
        (root / name).write_text("header\n", encoding="utf-8")


@pytest.mark.unit
def test_discovers_all_current_synthetic_files_deterministically(tmp_path: Path) -> None:
    _create_files(tmp_path, ALL_SOURCE_FILES)

    result = discover_source_files(tmp_path)

    assert result.source_directory == tmp_path
    assert tuple(entry.file_name for entry in result.files) == ALL_SOURCE_FILES
    assert result.missing_expected_files == ()
    assert result.issues == ()
    assert result.unsupported_files == ()
    assert [entry.schema for entry in result.files if entry.schema] == [
        SCHEMA_BY_FILE[name] for name in ALL_SOURCE_FILES
    ]
    assert {entry.schema.source_category for entry in result.files if entry.schema} == {
        SourceCategory.ORDERS,
        SourceCategory.PAYMENT_TRANSACTIONS,
        SourceCategory.GATEWAY_SETTLEMENTS,
        SourceCategory.BANK_TRANSACTIONS,
    }


@pytest.mark.unit
def test_unsupported_files_are_discovered_not_silently_skipped(tmp_path: Path) -> None:
    _create_files(tmp_path, ALL_SOURCE_FILES)
    (tmp_path / "notes.txt").write_text("do not ignore me", encoding="utf-8")
    (tmp_path / "other.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    result = discover_source_files(tmp_path)

    names = tuple(entry.file_name for entry in result.files)
    assert "notes.txt" in names
    assert "other.csv" in names
    assert tuple(entry.file_name for entry in result.unsupported_files) == (
        "notes.txt",
        "other.csv",
    )
    assert all(entry.schema is None for entry in result.unsupported_files)
    assert result.issues == ()


@pytest.mark.unit
def test_missing_required_files_are_reported_but_settlement_lines_is_optional(
    tmp_path: Path,
) -> None:
    _create_files(
        tmp_path,
        (
            BANK_TRANSACTIONS_FILE,
            GATEWAY_SETTLEMENTS_FILE,
            ORDERS_FILE,
            PAYMENTS_FILE,
        ),
    )

    without_optional = discover_source_files(tmp_path)
    assert without_optional.missing_expected_files == ()
    assert without_optional.issues == ()

    (tmp_path / BANK_TRANSACTIONS_FILE).unlink()
    with_missing_required = discover_source_files(tmp_path)

    assert with_missing_required.missing_expected_files == (BANK_TRANSACTIONS_FILE,)
    assert len(with_missing_required.issues) == 1
    issue = with_missing_required.issues[0]
    assert issue.code == codes.CODE_MISSING_EXPECTED_FILE
    assert issue.file_name == BANK_TRANSACTIONS_FILE


@pytest.mark.unit
def test_missing_directory_and_file_path_return_structured_issues(tmp_path: Path) -> None:
    missing_path = tmp_path / "does-not-exist"
    missing = discover_source_files(missing_path)
    assert missing.files == ()
    assert missing.missing_expected_files == ()
    assert len(missing.issues) == 1
    assert missing.issues[0].code == codes.CODE_SOURCE_DIRECTORY_NOT_FOUND

    a_file = tmp_path / "not-a-directory.txt"
    a_file.write_text("x", encoding="utf-8")
    not_directory = discover_source_files(a_file)
    assert not_directory.files == ()
    assert len(not_directory.issues) == 1
    assert not_directory.issues[0].code == codes.CODE_SOURCE_NOT_DIRECTORY


@pytest.mark.unit
def test_nested_directories_are_not_treated_as_supplied_files(tmp_path: Path) -> None:
    _create_files(tmp_path, ALL_SOURCE_FILES)
    nested = tmp_path / "nested"
    nested.mkdir()
    (nested / ORDERS_FILE).write_text("not a top-level source\n", encoding="utf-8")

    result = discover_source_files(tmp_path)

    assert tuple(entry.file_name for entry in result.files) == ALL_SOURCE_FILES
    assert all(entry.path.parent == tmp_path for entry in result.files)
