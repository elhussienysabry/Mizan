"""Read-only ingestion and validation orchestration.

The service discovers supplied files, preserves their bytes, extracts raw rows,
runs schema and record validation, records technical observations, and reports
what passed or was blocked. It does not persist records or write database rows:
persistence, source/run identity, and reprocessing decisions remain open.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from pathlib import Path
from types import MappingProxyType

from mizan.infrastructure.ingestion import codes
from mizan.infrastructure.ingestion.csv_reader import read_source_csv
from mizan.infrastructure.ingestion.discovery import discover_source_files
from mizan.infrastructure.ingestion.models import (
    DiscoveredFile,
    FileResult,
    FileStatus,
    IngestionIssue,
    IngestionObservation,
    IngestionReport,
    ProcessingStage,
    RawRecord,
    RecordResult,
    RecordStatus,
)
from mizan.infrastructure.ingestion.schemas import (
    INGESTION_SCHEMA_VERSION,
    UNAVAILABLE_MARKER,
    FileSchema,
)
from mizan.infrastructure.ingestion.validation import validate_header, validate_record

#: Limitations accompany every report so technical results are not over-read.
REPORT_LIMITATIONS: tuple[str, ...] = (
    "Results cover technical ingestion and validation only; valid records are not "
    "proven financially correct, matched, or settled.",
    "Structural expectations describe the current synthetic CSV inputs provisionally; "
    "they are not final vendor formats (OQ-003, OQ-005).",
    "This pass is read-only and in-memory. Persistence, source/run identity, and "
    "reprocessing remain unresolved (ADR-006, ADR-010), so no records are stored.",
)


def ingest_directory(
    source_directory: str | Path,
    *,
    snapshot_reference: str | None = None,
) -> IngestionReport:
    """Ingest and validate all supplied files in one directory without writing."""
    discovery = discover_source_files(source_directory)
    file_results = tuple(
        _ingest_discovered_file(entry, snapshot_reference=snapshot_reference)
        for entry in discovery.files
    )
    return IngestionReport(
        source_directory=discovery.source_directory,
        snapshot_reference=snapshot_reference,
        schema_version=INGESTION_SCHEMA_VERSION,
        files=file_results,
        issues=discovery.issues,
        missing_expected_files=discovery.missing_expected_files,
        limitations=REPORT_LIMITATIONS,
    )


def _ingest_discovered_file(
    discovered: DiscoveredFile,
    *,
    snapshot_reference: str | None,
) -> FileResult:
    if discovered.schema is None:
        return _ingest_unsupported_file(discovered, snapshot_reference=snapshot_reference)
    return _ingest_recognized_file(discovered, snapshot_reference=snapshot_reference)


def _ingest_unsupported_file(
    discovered: DiscoveredFile,
    *,
    snapshot_reference: str | None,
) -> FileResult:
    content: bytes | None
    size_bytes: int | None
    digest: str | None
    read_issue: IngestionIssue | None = None
    try:
        content = discovered.path.read_bytes()
    except OSError as exc:
        content = None
        size_bytes = None
        digest = None
        read_issue = IngestionIssue(
            code=codes.CODE_FILE_UNREADABLE,
            message=f"source file cannot be read: {exc}",
            stage=ProcessingStage.PRESERVATION_EXTRACTION,
            file_name=discovered.file_name,
        )
    else:
        size_bytes = len(content)
        digest = hashlib.sha256(content).hexdigest()

    issues = [
        IngestionIssue(
            code=codes.CODE_UNSUPPORTED_FILE,
            message=(
                f"supplied file is not a supported current synthetic source file: "
                f"{discovered.file_name}"
            ),
            stage=ProcessingStage.INPUT_HANDLING,
            file_name=discovered.file_name,
        )
    ]
    if read_issue is not None:
        issues.append(read_issue)

    return FileResult(
        path=discovered.path,
        file_name=discovered.file_name,
        source_category=None,
        schema=None,
        snapshot_reference=snapshot_reference,
        status=FileStatus.FAILED,
        preserved_content=content,
        size_bytes=size_bytes,
        sha256=digest,
        header=None,
        issues=tuple(issues),
        records=(),
    )


def _ingest_recognized_file(
    discovered: DiscoveredFile,
    *,
    snapshot_reference: str | None,
) -> FileResult:
    schema = discovered.schema
    assert schema is not None
    csv_result = read_source_csv(discovered.path, file_name=discovered.file_name)
    issues: list[IngestionIssue] = list(csv_result.issues)
    header_issues = validate_header(
        schema,
        csv_result.header,
        file_name=discovered.file_name,
    )
    issues.extend(header_issues)
    header_valid = bool(csv_result.header) and not header_issues
    # A present header can still be all blank; validate_header flags that case.
    if header_valid and csv_result.header is not None:
        header_valid = any(cell.strip() for cell in csv_result.header)
    file_level_failed = bool(issues)
    blocking_codes = tuple(dict.fromkeys(issue.code for issue in issues))

    seen_rows: dict[tuple[str, ...], int] = {}
    seen_identifiers: dict[str, tuple[int, tuple[str, ...]]] = {}
    records: list[RecordResult] = []
    header = csv_result.header or ()

    for row in csv_result.rows:
        raw_record = _make_raw_record(
            schema=schema,
            file_name=discovered.file_name,
            snapshot_reference=snapshot_reference,
            row_number=row.row_number,
            record_number=row.record_number,
            header=header,
            cells=row.cells,
        )
        observations = _observe_repeats(
            schema,
            raw_record,
            seen_rows=seen_rows,
            seen_identifiers=seen_identifiers,
        )
        if header_valid:
            validation = validate_record(schema, raw_record)
            parsed_values = validation.parsed_values
            record_issues = validation.issues
        else:
            parsed_values = MappingProxyType({})
            record_issues = ()

        if record_issues:
            status = RecordStatus.INVALID
            blocking = ()
        elif file_level_failed:
            status = RecordStatus.REJECTED
            blocking = blocking_codes
        else:
            status = RecordStatus.VALID
            blocking = ()

        records.append(
            RecordResult(
                raw_record=raw_record,
                status=status,
                parsed_values=parsed_values,
                issues=record_issues,
                observations=observations,
                blocking_file_issue_codes=blocking,
            )
        )

    return FileResult(
        path=discovered.path,
        file_name=discovered.file_name,
        source_category=schema.source_category,
        schema=schema,
        snapshot_reference=snapshot_reference,
        status=FileStatus.FAILED if file_level_failed else FileStatus.PASSED,
        preserved_content=csv_result.content,
        size_bytes=csv_result.size_bytes,
        sha256=csv_result.sha256,
        header=csv_result.header,
        issues=tuple(issues),
        records=tuple(records),
    )


def _make_raw_record(
    *,
    schema: FileSchema,
    file_name: str,
    snapshot_reference: str | None,
    row_number: int,
    record_number: int,
    header: tuple[str, ...],
    cells: tuple[str, ...],
) -> RawRecord:
    values: Mapping[str, str]
    if header and len(header) == len(cells) and len(set(header)) == len(header):
        values = MappingProxyType(dict(zip(header, cells, strict=True)))
    else:
        values = MappingProxyType({})
    return RawRecord(
        file_name=file_name,
        source_category=schema.source_category,
        snapshot_reference=snapshot_reference,
        row_number=row_number,
        record_number=record_number,
        header=header,
        cells=cells,
        values=values,
    )


def _observe_repeats(
    schema: FileSchema,
    raw_record: RawRecord,
    *,
    seen_rows: dict[tuple[str, ...], int],
    seen_identifiers: dict[str, tuple[int, tuple[str, ...]]],
) -> tuple[IngestionObservation, ...]:
    observations: list[IngestionObservation] = []
    if raw_record.cells:
        first_row = seen_rows.get(raw_record.cells)
        if first_row is not None:
            observations.append(
                IngestionObservation(
                    code=codes.CODE_DUPLICATE_ROW_OBSERVED,
                    message=f"row repeats the record first observed at row {first_row}",
                    stage=ProcessingStage.RECORD_VALIDATION,
                    file_name=raw_record.file_name,
                    row_number=raw_record.row_number,
                    record_number=raw_record.record_number,
                    related_row_number=first_row,
                    original_value=raw_record.raw_text,
                )
            )
            return tuple(observations)
        seen_rows[raw_record.cells] = raw_record.row_number

    identifier = raw_record.values.get(schema.identifier_field)
    if identifier is not None and identifier.strip() and identifier.strip() != UNAVAILABLE_MARKER:
        previous = seen_identifiers.get(identifier)
        if previous is not None and previous[1] != raw_record.cells:
            observations.append(
                IngestionObservation(
                    code=codes.CODE_REPEATED_IDENTIFIER_OBSERVED,
                    message=(
                        f"identifier {identifier!r} repeats the value first observed "
                        f"at row {previous[0]}"
                    ),
                    stage=ProcessingStage.RECORD_VALIDATION,
                    file_name=raw_record.file_name,
                    row_number=raw_record.row_number,
                    record_number=raw_record.record_number,
                    field_name=schema.identifier_field,
                    related_row_number=previous[0],
                    original_value=identifier,
                )
            )
        elif previous is None:
            seen_identifiers[identifier] = (raw_record.row_number, raw_record.cells)

    return tuple(observations)


__all__ = ["REPORT_LIMITATIONS", "ingest_directory"]
