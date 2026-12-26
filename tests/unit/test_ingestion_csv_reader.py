"""Unit tests for safe, read-only CSV extraction."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from mizan.infrastructure.ingestion import ProcessingStage, codes, read_source_csv


@pytest.mark.unit
def test_reader_preserves_bytes_and_handles_utf8_bom(tmp_path: Path) -> None:
    path = tmp_path / "orders.csv"
    original = b"\xef\xbb\xbforder_id,currency\r\nORD-1,EGP\r\n"
    path.write_bytes(original)

    result = read_source_csv(path)

    assert result.content == original
    assert result.size_bytes == len(original)
    assert result.sha256 == hashlib.sha256(original).hexdigest()
    assert result.content_preserved is True
    assert result.header == ("order_id", "currency")
    assert result.rows[0].row_number == 2
    assert result.rows[0].record_number == 1
    assert result.rows[0].cells == ("ORD-1", "EGP")
    assert result.issues == ()
    assert path.read_bytes() == original


@pytest.mark.unit
def test_reader_preserves_quoted_values_and_physical_row_context(tmp_path: Path) -> None:
    path = tmp_path / "quoted.csv"
    original = b'a,b\n"x, y","line1\nline2"\n"he said ""hi""",z\n'
    path.write_bytes(original)

    result = read_source_csv(path)

    assert result.header == ("a", "b")
    assert len(result.rows) == 2
    assert result.rows[0].cells == ("x, y", "line1\nline2")
    assert result.rows[0].row_number == 2
    assert result.rows[1].cells == ('he said "hi"', "z")
    assert result.rows[1].row_number == 4
    assert result.rows[1].record_number == 2
    assert result.issues == ()
    assert path.read_bytes() == original


@pytest.mark.unit
def test_invalid_utf8_preserves_bytes_and_reports_file_issue(tmp_path: Path) -> None:
    path = tmp_path / "bad-encoding.csv"
    original = b"a,b\n\xff,2\n"
    path.write_bytes(original)

    result = read_source_csv(path)

    assert result.content == original
    assert result.content_preserved is True
    assert result.header is None
    assert result.rows == ()
    assert len(result.issues) == 1
    issue = result.issues[0]
    assert issue.code == codes.CODE_FILE_ENCODING_INVALID
    assert issue.stage is ProcessingStage.PRESERVATION_EXTRACTION


@pytest.mark.unit
def test_nul_bytes_are_rejected_without_attempting_csv_parsing(tmp_path: Path) -> None:
    path = tmp_path / "nul.csv"
    original = b"a,b\n1,2\x00\n"
    path.write_bytes(original)

    result = read_source_csv(path)

    assert result.content == original
    assert result.header is None
    assert result.rows == ()
    assert [issue.code for issue in result.issues] == [codes.CODE_FILE_CONTAINS_NUL]


@pytest.mark.unit
def test_empty_file_is_an_explicit_failure_not_a_valid_empty_csv(tmp_path: Path) -> None:
    path = tmp_path / "empty.csv"
    path.write_bytes(b"")

    result = read_source_csv(path)

    assert result.content == b""
    assert result.content_preserved is True
    assert result.size_bytes == 0
    assert result.header is None
    assert result.rows == ()
    assert [issue.code for issue in result.issues] == [codes.CODE_FILE_EMPTY]


@pytest.mark.unit
def test_header_only_file_has_no_rows_and_no_file_issue(tmp_path: Path) -> None:
    path = tmp_path / "header-only.csv"
    path.write_bytes(b"a,b\n")

    result = read_source_csv(path)

    assert result.header == ("a", "b")
    assert result.rows == ()
    assert result.issues == ()


@pytest.mark.unit
def test_blank_header_line_is_reported_and_following_rows_are_preserved(
    tmp_path: Path,
) -> None:
    path = tmp_path / "blank-header.csv"
    path.write_bytes(b"\n1,2\n")

    result = read_source_csv(path)

    assert result.header == ()
    assert [issue.code for issue in result.issues] == [codes.CODE_HEADER_MISSING]
    assert result.issues[0].row_number == 1
    assert len(result.rows) == 1
    assert result.rows[0].row_number == 2
    assert result.rows[0].cells == ("1", "2")


@pytest.mark.unit
def test_malformed_csv_preserves_rows_extracted_before_the_error(tmp_path: Path) -> None:
    path = tmp_path / "malformed.csv"
    original = b'a,b\n1,2\n"unterminated,3\n'
    path.write_bytes(original)

    result = read_source_csv(path)

    assert result.content == original
    assert result.header == ("a", "b")
    assert len(result.rows) == 1
    assert result.rows[0].cells == ("1", "2")
    assert [issue.code for issue in result.issues] == [codes.CODE_CSV_MALFORMED]
    assert result.issues[0].row_number == 3


@pytest.mark.unit
def test_missing_path_returns_unreadable_issue_without_content(tmp_path: Path) -> None:
    result = read_source_csv(tmp_path / "missing.csv")

    assert result.content is None
    assert result.content_preserved is False
    assert result.header is None
    assert result.rows == ()
    assert [issue.code for issue in result.issues] == [codes.CODE_FILE_UNREADABLE]
