"""Structured technical condition and observation codes.

These codes identify technical ingestion and validation conditions only. They do
not represent financial discrepancies, matching outcomes, or boundary
dispositions.
"""

from __future__ import annotations

# Snapshot and discovery conditions.
CODE_SOURCE_DIRECTORY_NOT_FOUND = "source_directory_not_found"
CODE_SOURCE_NOT_DIRECTORY = "source_not_directory"
CODE_SOURCE_DIRECTORY_UNREADABLE = "source_directory_unreadable"
CODE_MISSING_EXPECTED_FILE = "missing_expected_file"
CODE_UNSUPPORTED_FILE = "unsupported_file"

# File preservation and extraction conditions.
CODE_FILE_UNREADABLE = "file_unreadable"
CODE_FILE_EMPTY = "file_empty"
CODE_FILE_CONTAINS_NUL = "file_contains_nul"
CODE_FILE_ENCODING_INVALID = "file_encoding_invalid"
CODE_CSV_MALFORMED = "csv_malformed"
CODE_HEADER_MISSING = "header_missing"

# File-level schema conditions.
CODE_HEADER_DUPLICATE_COLUMNS = "header_duplicate_columns"
CODE_HEADER_MISSING_COLUMNS = "header_missing_columns"
CODE_HEADER_UNEXPECTED_COLUMNS = "header_unexpected_columns"
CODE_HEADER_COLUMN_ORDER_MISMATCH = "header_column_order_mismatch"

# Record-level validation conditions.
CODE_ROW_EMPTY = "row_empty"
CODE_ROW_COLUMN_COUNT_MISMATCH = "row_column_count_mismatch"
CODE_REQUIRED_FIELD_MISSING = "required_field_missing"
CODE_AMOUNT_INVALID = "amount_invalid"
CODE_CURRENCY_INVALID = "currency_invalid"
CODE_DATE_INVALID = "date_invalid"
CODE_TIMESTAMP_INVALID = "timestamp_invalid"
CODE_BOOLEAN_INVALID = "boolean_invalid"
CODE_VALUE_NOT_ALLOWED = "value_not_allowed"

# Technical observations. These do not make a record invalid or rejected.
CODE_DUPLICATE_ROW_OBSERVED = "duplicate_row_observed"
CODE_REPEATED_IDENTIFIER_OBSERVED = "repeated_identifier_observed"

__all__ = [
    "CODE_AMOUNT_INVALID",
    "CODE_BOOLEAN_INVALID",
    "CODE_CSV_MALFORMED",
    "CODE_CURRENCY_INVALID",
    "CODE_DATE_INVALID",
    "CODE_DUPLICATE_ROW_OBSERVED",
    "CODE_FILE_CONTAINS_NUL",
    "CODE_FILE_EMPTY",
    "CODE_FILE_ENCODING_INVALID",
    "CODE_FILE_UNREADABLE",
    "CODE_HEADER_COLUMN_ORDER_MISMATCH",
    "CODE_HEADER_DUPLICATE_COLUMNS",
    "CODE_HEADER_MISSING",
    "CODE_HEADER_MISSING_COLUMNS",
    "CODE_HEADER_UNEXPECTED_COLUMNS",
    "CODE_MISSING_EXPECTED_FILE",
    "CODE_REPEATED_IDENTIFIER_OBSERVED",
    "CODE_REQUIRED_FIELD_MISSING",
    "CODE_ROW_COLUMN_COUNT_MISMATCH",
    "CODE_ROW_EMPTY",
    "CODE_SOURCE_DIRECTORY_NOT_FOUND",
    "CODE_SOURCE_DIRECTORY_UNREADABLE",
    "CODE_SOURCE_NOT_DIRECTORY",
    "CODE_TIMESTAMP_INVALID",
    "CODE_UNSUPPORTED_FILE",
    "CODE_VALUE_NOT_ALLOWED",
]
