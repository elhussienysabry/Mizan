"""In-memory result models for ingestion and validation.

The models keep preserved source evidence separate from validation results and
technical observations. Nothing here is a database model or a financial
reconciliation outcome.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from mizan.infrastructure.ingestion.schemas import FileSchema, SourceCategory


class ProcessingStage(StrEnum):
    """Processing stage that produced a technical condition."""

    INPUT_HANDLING = "input_handling"
    PRESERVATION_EXTRACTION = "preservation_extraction"
    FILE_VALIDATION = "file_validation"
    RECORD_VALIDATION = "record_validation"
    RECORD_RELEASE = "record_release"


class FileStatus(StrEnum):
    """File-level technical outcome."""

    PASSED = "passed"
    FAILED = "failed"


class RecordStatus(StrEnum):
    """Record-level technical outcome.

    ``VALID`` records are released to downstream consumers. ``INVALID`` records
    failed record-level checks. ``REJECTED`` records passed extraction but are
    not accepted because of a file-level failure or because validation could not
    be applied safely. None of these statuses is a financial conclusion.
    """

    VALID = "valid"
    INVALID = "invalid"
    REJECTED = "rejected"


@dataclass(frozen=True)
class IngestionIssue:
    """One structured file-level or record-level technical condition."""

    code: str
    message: str
    stage: ProcessingStage
    file_name: str | None = None
    row_number: int | None = None
    record_number: int | None = None
    field_name: str | None = None
    original_value: str | None = None


@dataclass(frozen=True)
class IngestionObservation:
    """One technical input observation that does not fail validation."""

    code: str
    message: str
    stage: ProcessingStage
    file_name: str | None = None
    row_number: int | None = None
    record_number: int | None = None
    field_name: str | None = None
    related_row_number: int | None = None
    original_value: str | None = None


@dataclass(frozen=True)
class UnavailableValue:
    """Explicit marker for a field that was not supplied."""

    def __repr__(self) -> str:
        return "UNAVAILABLE_VALUE"


UNAVAILABLE_VALUE = UnavailableValue()


@dataclass(frozen=True)
class DiscoveredFile:
    """One file-system entry found in the source directory."""

    path: Path
    file_name: str
    schema: FileSchema | None


@dataclass(frozen=True)
class DiscoveryResult:
    """Outcome of discovering supplied source files."""

    source_directory: Path
    files: tuple[DiscoveredFile, ...]
    missing_expected_files: tuple[str, ...]
    issues: tuple[IngestionIssue, ...]

    @property
    def unsupported_files(self) -> tuple[DiscoveredFile, ...]:
        return tuple(entry for entry in self.files if entry.schema is None)


@dataclass(frozen=True)
class CsvRow:
    """One CSV record extracted without altering its cell values."""

    row_number: int
    record_number: int
    cells: tuple[str, ...]


@dataclass(frozen=True)
class CsvReadResult:
    """Preserved file content and safe CSV extraction outcome."""

    content: bytes | None
    size_bytes: int | None
    sha256: str | None
    header: tuple[str, ...] | None
    rows: tuple[CsvRow, ...]
    issues: tuple[IngestionIssue, ...]

    @property
    def content_preserved(self) -> bool:
        return self.content is not None


@dataclass(frozen=True)
class RawRecord:
    """One preserved source record with original values and location context."""

    file_name: str
    source_category: SourceCategory | None
    snapshot_reference: str | None
    row_number: int
    record_number: int
    header: tuple[str, ...]
    cells: tuple[str, ...]
    values: Mapping[str, str]

    @property
    def raw_text(self) -> str:
        """Return the original cells joined only for diagnostics, not reparsing."""
        return ",".join(self.cells)


@dataclass(frozen=True)
class RecordResult:
    """One preserved raw record with its technical validation outcome."""

    raw_record: RawRecord
    status: RecordStatus
    parsed_values: Mapping[str, object]
    issues: tuple[IngestionIssue, ...] = ()
    observations: tuple[IngestionObservation, ...] = ()
    blocking_file_issue_codes: tuple[str, ...] = ()

    @property
    def is_released(self) -> bool:
        return self.status is RecordStatus.VALID

    @property
    def reason(self) -> str | None:
        """Return an explicit non-release reason, or ``None`` for valid records."""
        if self.status is RecordStatus.VALID:
            return None
        if self.issues:
            return "; ".join(issue.message for issue in self.issues)
        if self.blocking_file_issue_codes:
            return "blocked by file-level issues: " + ", ".join(self.blocking_file_issue_codes)
        return "record was not released"


@dataclass(frozen=True)
class FileResult:
    """Preserved file context and all file/record validation outcomes."""

    path: Path
    file_name: str
    source_category: SourceCategory | None
    schema: FileSchema | None
    snapshot_reference: str | None
    status: FileStatus
    preserved_content: bytes | None
    size_bytes: int | None
    sha256: str | None
    header: tuple[str, ...] | None
    issues: tuple[IngestionIssue, ...]
    records: tuple[RecordResult, ...]

    @property
    def content_preserved(self) -> bool:
        return self.preserved_content is not None

    @property
    def raw_records(self) -> tuple[RawRecord, ...]:
        return tuple(result.raw_record for result in self.records)

    @property
    def valid_records(self) -> tuple[RecordResult, ...]:
        return tuple(result for result in self.records if result.status is RecordStatus.VALID)

    @property
    def invalid_records(self) -> tuple[RecordResult, ...]:
        return tuple(result for result in self.records if result.status is RecordStatus.INVALID)

    @property
    def rejected_records(self) -> tuple[RecordResult, ...]:
        return tuple(result for result in self.records if result.status is RecordStatus.REJECTED)

    @property
    def released_records(self) -> tuple[RecordResult, ...]:
        return self.valid_records

    @property
    def observations(self) -> tuple[IngestionObservation, ...]:
        return tuple(observation for result in self.records for observation in result.observations)


@dataclass(frozen=True)
class IngestionSummary:
    """Structured counts for reporting what was received and processed."""

    files_discovered: int
    recognized_files: int
    unsupported_files: int
    files_passed: int
    files_failed: int
    raw_records_preserved: int
    valid_records: int
    invalid_records: int
    rejected_records: int
    released_records: int
    observations: int
    issue_count: int


@dataclass(frozen=True)
class IngestionReport:
    """Structured outcome of one read-only ingestion and validation pass."""

    source_directory: Path
    snapshot_reference: str | None
    schema_version: str
    files: tuple[FileResult, ...]
    issues: tuple[IngestionIssue, ...]
    missing_expected_files: tuple[str, ...]
    limitations: tuple[str, ...]

    @property
    def records(self) -> tuple[RecordResult, ...]:
        return tuple(record for file_result in self.files for record in file_result.records)

    @property
    def raw_records(self) -> tuple[RawRecord, ...]:
        return tuple(record.raw_record for record in self.records)

    @property
    def valid_records(self) -> tuple[RecordResult, ...]:
        return tuple(record for record in self.records if record.status is RecordStatus.VALID)

    @property
    def invalid_records(self) -> tuple[RecordResult, ...]:
        return tuple(record for record in self.records if record.status is RecordStatus.INVALID)

    @property
    def rejected_records(self) -> tuple[RecordResult, ...]:
        return tuple(record for record in self.records if record.status is RecordStatus.REJECTED)

    @property
    def released_records(self) -> tuple[RecordResult, ...]:
        return self.valid_records

    @property
    def observations(self) -> tuple[IngestionObservation, ...]:
        return tuple(
            observation for file_result in self.files for observation in file_result.observations
        )

    @property
    def summary(self) -> IngestionSummary:
        records = self.records
        return IngestionSummary(
            files_discovered=len(self.files),
            recognized_files=sum(1 for file_result in self.files if file_result.schema is not None),
            unsupported_files=sum(1 for file_result in self.files if file_result.schema is None),
            files_passed=sum(
                1 for file_result in self.files if file_result.status is FileStatus.PASSED
            ),
            files_failed=sum(
                1 for file_result in self.files if file_result.status is FileStatus.FAILED
            ),
            raw_records_preserved=len(records),
            valid_records=sum(1 for record in records if record.status is RecordStatus.VALID),
            invalid_records=sum(1 for record in records if record.status is RecordStatus.INVALID),
            rejected_records=sum(1 for record in records if record.status is RecordStatus.REJECTED),
            released_records=sum(1 for record in records if record.is_released),
            observations=len(self.observations),
            issue_count=(
                len(self.issues)
                + sum(len(file_result.issues) for file_result in self.files)
                + sum(len(record.issues) for record in records)
            ),
        )

    @property
    def ok(self) -> bool:
        """Return whether files passed and every preserved record was released."""
        if self.issues or self.missing_expected_files:
            return False
        return all(
            file_result.status is FileStatus.PASSED
            and all(record.status is RecordStatus.VALID for record in file_result.records)
            for file_result in self.files
        )


__all__ = [
    "UNAVAILABLE_VALUE",
    "CsvReadResult",
    "CsvRow",
    "DiscoveredFile",
    "DiscoveryResult",
    "FileResult",
    "FileStatus",
    "IngestionIssue",
    "IngestionObservation",
    "IngestionReport",
    "IngestionSummary",
    "ProcessingStage",
    "RawRecord",
    "RecordResult",
    "RecordStatus",
    "UnavailableValue",
]
