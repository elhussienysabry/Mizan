"""Safe, read-only CSV extraction that preserves original source content.

The reader never modifies the source file. It preserves the original bytes for
the lifetime of the result and extracts CSV rows with original cell values and
source locations. Encoding, NUL-byte, CSV syntax, and malformed-file conditions
are returned as structured technical issues rather than repaired or raised.
"""

from __future__ import annotations

import csv
import hashlib
import io
from pathlib import Path

from mizan.infrastructure.ingestion import codes
from mizan.infrastructure.ingestion.models import (
    CsvReadResult,
    CsvRow,
    IngestionIssue,
    ProcessingStage,
)

#: BOM handling strips only a leading UTF-8 BOM from decoded text. Original bytes
#: remain preserved unchanged in ``CsvReadResult.content``.
_TEXT_ENCODING = "utf-8-sig"


def read_source_csv(path: str | Path, *, file_name: str | None = None) -> CsvReadResult:
    """Preserve a source file's bytes and safely extract CSV rows."""
    source_path = Path(path)
    display_name = file_name or source_path.name
    try:
        content = source_path.read_bytes()
    except OSError as exc:
        return CsvReadResult(
            content=None,
            size_bytes=None,
            sha256=None,
            header=None,
            rows=(),
            issues=(
                IngestionIssue(
                    code=codes.CODE_FILE_UNREADABLE,
                    message=f"source file cannot be read: {exc}",
                    stage=ProcessingStage.PRESERVATION_EXTRACTION,
                    file_name=display_name,
                ),
            ),
        )

    size_bytes = len(content)
    digest = hashlib.sha256(content).hexdigest()

    if not content:
        return CsvReadResult(
            content=content,
            size_bytes=size_bytes,
            sha256=digest,
            header=None,
            rows=(),
            issues=(
                IngestionIssue(
                    code=codes.CODE_FILE_EMPTY,
                    message="source file is empty and has no header",
                    stage=ProcessingStage.PRESERVATION_EXTRACTION,
                    file_name=display_name,
                ),
            ),
        )

    if b"\x00" in content:
        return CsvReadResult(
            content=content,
            size_bytes=size_bytes,
            sha256=digest,
            header=None,
            rows=(),
            issues=(
                IngestionIssue(
                    code=codes.CODE_FILE_CONTAINS_NUL,
                    message="source file contains NUL bytes and cannot be parsed as CSV text",
                    stage=ProcessingStage.PRESERVATION_EXTRACTION,
                    file_name=display_name,
                ),
            ),
        )

    try:
        text = content.decode(_TEXT_ENCODING, errors="strict")
    except UnicodeDecodeError as exc:
        return CsvReadResult(
            content=content,
            size_bytes=size_bytes,
            sha256=digest,
            header=None,
            rows=(),
            issues=(
                IngestionIssue(
                    code=codes.CODE_FILE_ENCODING_INVALID,
                    message=f"source file is not valid UTF-8: {exc}",
                    stage=ProcessingStage.PRESERVATION_EXTRACTION,
                    file_name=display_name,
                ),
            ),
        )

    stream = io.StringIO(text, newline="")
    reader = csv.reader(stream, strict=True)
    issues: list[IngestionIssue] = []
    rows: list[CsvRow] = []

    try:
        raw_header = next(reader)
    except StopIteration:
        issues.append(
            IngestionIssue(
                code=codes.CODE_HEADER_MISSING,
                message="source file has no header row",
                stage=ProcessingStage.PRESERVATION_EXTRACTION,
                file_name=display_name,
                row_number=1,
            )
        )
        return CsvReadResult(
            content=content,
            size_bytes=size_bytes,
            sha256=digest,
            header=(),
            rows=(),
            issues=tuple(issues),
        )
    except csv.Error as exc:
        issues.append(
            IngestionIssue(
                code=codes.CODE_CSV_MALFORMED,
                message=f"CSV header is malformed: {exc}",
                stage=ProcessingStage.PRESERVATION_EXTRACTION,
                file_name=display_name,
                row_number=max(reader.line_num, 1),
            )
        )
        return CsvReadResult(
            content=content,
            size_bytes=size_bytes,
            sha256=digest,
            header=None,
            rows=(),
            issues=tuple(issues),
        )

    header = tuple(raw_header)
    if not header:
        issues.append(
            IngestionIssue(
                code=codes.CODE_HEADER_MISSING,
                message="source file has an empty header row",
                stage=ProcessingStage.PRESERVATION_EXTRACTION,
                file_name=display_name,
                row_number=1,
            )
        )

    record_number = 0
    while True:
        start_line = reader.line_num + 1
        try:
            raw_row = next(reader)
        except StopIteration:
            break
        except csv.Error as exc:
            issues.append(
                IngestionIssue(
                    code=codes.CODE_CSV_MALFORMED,
                    message=f"CSV row is malformed: {exc}",
                    stage=ProcessingStage.PRESERVATION_EXTRACTION,
                    file_name=display_name,
                    row_number=max(reader.line_num, start_line),
                )
            )
            break
        record_number += 1
        rows.append(
            CsvRow(
                row_number=start_line,
                record_number=record_number,
                cells=tuple(raw_row),
            )
        )

    return CsvReadResult(
        content=content,
        size_bytes=size_bytes,
        sha256=digest,
        header=header,
        rows=tuple(rows),
        issues=tuple(issues),
    )


__all__ = ["read_source_csv"]
