"""Schema, field, and record validation.

Validation checks structural and technical conformance only. It does not check
cross-source relationships, resolve ambiguous references, assess financial
differences, or perform reconciliation.
"""

from __future__ import annotations

import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal, InvalidOperation
from types import MappingProxyType

from mizan.infrastructure.ingestion import codes
from mizan.infrastructure.ingestion.models import (
    UNAVAILABLE_VALUE,
    IngestionIssue,
    ProcessingStage,
    RawRecord,
)
from mizan.infrastructure.ingestion.schemas import (
    CURRENCY,
    UNAVAILABLE_MARKER,
    FieldKind,
    FieldSpec,
    FileSchema,
)

_DECIMAL_PATTERN = re.compile(r"^[+-]?\d+(?:\.\d+)?$")
_DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_TIMESTAMP_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


@dataclass(frozen=True)
class RecordValidation:
    """Technical validation outcome for one preserved record."""

    issues: tuple[IngestionIssue, ...]
    parsed_values: Mapping[str, object]


def validate_header(
    schema: FileSchema,
    header: tuple[str, ...] | None,
    *,
    file_name: str,
) -> tuple[IngestionIssue, ...]:
    """Check a file header against the declared current synthetic schema."""
    if header is None:
        return ()
    if len(header) == 0:
        return ()
    if all(not cell.strip() for cell in header):
        return (
            IngestionIssue(
                code=codes.CODE_HEADER_MISSING,
                message="source file has a blank header row",
                stage=ProcessingStage.FILE_VALIDATION,
                file_name=file_name,
                row_number=1,
                original_value=",".join(header),
            ),
        )

    issues: list[IngestionIssue] = []
    header_text = ",".join(header)

    duplicates = tuple(dict.fromkeys(name for name in header if header.count(name) > 1))
    if duplicates:
        issues.append(
            IngestionIssue(
                code=codes.CODE_HEADER_DUPLICATE_COLUMNS,
                message="duplicate header columns: " + ", ".join(duplicates),
                stage=ProcessingStage.FILE_VALIDATION,
                file_name=file_name,
                row_number=1,
                original_value=header_text,
            )
        )

    expected = schema.column_names
    missing = tuple(name for name in expected if name not in header)
    if missing:
        issues.append(
            IngestionIssue(
                code=codes.CODE_HEADER_MISSING_COLUMNS,
                message="missing expected columns: " + ", ".join(missing),
                stage=ProcessingStage.FILE_VALIDATION,
                file_name=file_name,
                row_number=1,
                original_value=header_text,
            )
        )

    unexpected = tuple(name for name in header if name not in expected)
    if unexpected:
        issues.append(
            IngestionIssue(
                code=codes.CODE_HEADER_UNEXPECTED_COLUMNS,
                message="unexpected columns: " + ", ".join(repr(name) for name in unexpected),
                stage=ProcessingStage.FILE_VALIDATION,
                file_name=file_name,
                row_number=1,
                original_value=header_text,
            )
        )

    if not duplicates and not missing and not unexpected and tuple(header) != expected:
        issues.append(
            IngestionIssue(
                code=codes.CODE_HEADER_COLUMN_ORDER_MISMATCH,
                message="header columns are not in the declared order",
                stage=ProcessingStage.FILE_VALIDATION,
                file_name=file_name,
                row_number=1,
                original_value=header_text,
            )
        )

    return tuple(issues)


def validate_record(
    schema: FileSchema,
    raw_record: RawRecord,
) -> RecordValidation:
    """Check one extracted record's row shape and declared field values."""
    file_name = raw_record.file_name
    row_number = raw_record.row_number
    record_number = raw_record.record_number
    issues: list[IngestionIssue] = []

    if len(raw_record.cells) == 0:
        issues.append(
            IngestionIssue(
                code=codes.CODE_ROW_EMPTY,
                message="CSV record is an empty row",
                stage=ProcessingStage.RECORD_VALIDATION,
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
            )
        )
        return RecordValidation(issues=tuple(issues), parsed_values=MappingProxyType({}))

    expected_count = len(schema.fields)
    actual_count = len(raw_record.cells)
    if actual_count != expected_count:
        issues.append(
            IngestionIssue(
                code=codes.CODE_ROW_COLUMN_COUNT_MISMATCH,
                message=(f"row has {actual_count} columns; expected {expected_count}"),
                stage=ProcessingStage.RECORD_VALIDATION,
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
                original_value=raw_record.raw_text,
            )
        )
        return RecordValidation(issues=tuple(issues), parsed_values=MappingProxyType({}))

    parsed: dict[str, object] = {}
    for spec in schema.fields:
        raw_value = raw_record.values[spec.name]
        value, issue = parse_field_value(
            spec,
            raw_value,
            file_name=file_name,
            row_number=row_number,
            record_number=record_number,
        )
        if issue is not None:
            issues.append(issue)
        elif value is not None:
            parsed[spec.name] = value

    return RecordValidation(
        issues=tuple(issues),
        parsed_values=MappingProxyType(parsed),
    )


def parse_field_value(
    spec: FieldSpec,
    raw_value: str,
    *,
    file_name: str,
    row_number: int,
    record_number: int,
) -> tuple[object | None, IngestionIssue | None]:
    """Parse one field without repairing or rounding the supplied value."""
    stripped = raw_value.strip()
    if stripped == "" or stripped == UNAVAILABLE_MARKER:
        if spec.required:
            return None, _issue(
                codes.CODE_REQUIRED_FIELD_MISSING,
                f"required field {spec.name!r} is missing",
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
                field_name=spec.name,
                original_value=raw_value,
            )
        return UNAVAILABLE_VALUE, None

    if spec.kind is FieldKind.TEXT:
        return raw_value, None

    if spec.kind is FieldKind.CURRENCY:
        if raw_value != CURRENCY:
            return None, _issue(
                codes.CODE_CURRENCY_INVALID,
                f"currency must be {CURRENCY}, got {raw_value!r}",
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
                field_name=spec.name,
                original_value=raw_value,
            )
        return raw_value, None

    if spec.kind is FieldKind.DECIMAL:
        if not _DECIMAL_PATTERN.fullmatch(raw_value):
            return None, _issue(
                codes.CODE_AMOUNT_INVALID,
                f"field {spec.name!r} is not a valid fixed-point decimal: {raw_value!r}",
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
                field_name=spec.name,
                original_value=raw_value,
            )
        try:
            amount = Decimal(raw_value)
        except (InvalidOperation, ValueError):
            amount = None
        if amount is None or not amount.is_finite():
            return None, _issue(
                codes.CODE_AMOUNT_INVALID,
                f"field {spec.name!r} is not a finite decimal: {raw_value!r}",
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
                field_name=spec.name,
                original_value=raw_value,
            )
        return amount, None

    if spec.kind is FieldKind.DATE:
        if not _DATE_PATTERN.fullmatch(raw_value):
            return None, _invalid_date(
                spec,
                raw_value,
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
            )
        try:
            parsed_date = date.fromisoformat(raw_value)
        except ValueError:
            return None, _invalid_date(
                spec,
                raw_value,
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
            )
        return parsed_date, None

    if spec.kind is FieldKind.TIMESTAMP:
        if not _TIMESTAMP_PATTERN.fullmatch(raw_value):
            return None, _invalid_timestamp(
                spec,
                raw_value,
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
            )
        try:
            parsed_timestamp = datetime.strptime(
                raw_value,
                "%Y-%m-%dT%H:%M:%SZ",
            ).replace(tzinfo=UTC)
        except ValueError:
            return None, _invalid_timestamp(
                spec,
                raw_value,
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
            )
        return parsed_timestamp, None

    if spec.kind is FieldKind.BOOLEAN:
        if raw_value == "true":
            return True, None
        if raw_value == "false":
            return False, None
        return None, _issue(
            codes.CODE_BOOLEAN_INVALID,
            f"field {spec.name!r} must be 'true' or 'false', got {raw_value!r}",
            file_name=file_name,
            row_number=row_number,
            record_number=record_number,
            field_name=spec.name,
            original_value=raw_value,
        )

    if spec.kind is FieldKind.ENUM:
        if raw_value not in spec.choices:
            return None, _issue(
                codes.CODE_VALUE_NOT_ALLOWED,
                (
                    f"field {spec.name!r} value {raw_value!r} is outside the declared "
                    f"set: {', '.join(spec.choices)}"
                ),
                file_name=file_name,
                row_number=row_number,
                record_number=record_number,
                field_name=spec.name,
                original_value=raw_value,
            )
        return raw_value, None

    raise AssertionError(f"unhandled field kind {spec.kind!r}")  # pragma: no cover


def _invalid_date(
    spec: FieldSpec,
    raw_value: str,
    *,
    file_name: str,
    row_number: int,
    record_number: int,
) -> IngestionIssue:
    return _issue(
        codes.CODE_DATE_INVALID,
        f"field {spec.name!r} is not a valid YYYY-MM-DD date: {raw_value!r}",
        file_name=file_name,
        row_number=row_number,
        record_number=record_number,
        field_name=spec.name,
        original_value=raw_value,
    )


def _invalid_timestamp(
    spec: FieldSpec,
    raw_value: str,
    *,
    file_name: str,
    row_number: int,
    record_number: int,
) -> IngestionIssue:
    return _issue(
        codes.CODE_TIMESTAMP_INVALID,
        f"field {spec.name!r} is not a valid UTC timestamp: {raw_value!r}",
        file_name=file_name,
        row_number=row_number,
        record_number=record_number,
        field_name=spec.name,
        original_value=raw_value,
    )


def _issue(
    code: str,
    message: str,
    *,
    file_name: str,
    row_number: int,
    record_number: int,
    field_name: str | None,
    original_value: str | None,
) -> IngestionIssue:
    return IngestionIssue(
        code=code,
        message=message,
        stage=ProcessingStage.RECORD_VALIDATION,
        file_name=file_name,
        row_number=row_number,
        record_number=record_number,
        field_name=field_name,
        original_value=original_value,
    )


__all__ = ["RecordValidation", "parse_field_value", "validate_header", "validate_record"]
