"""Integration tests for ingesting generated synthetic source CSV files.

The synthetic generator is used only as an input-file source. The ingestion
package itself does not import generator internals.
"""

from __future__ import annotations

import csv
import hashlib
from datetime import date
from pathlib import Path

import pytest

from mizan.infrastructure.ingestion import (
    BANK_TRANSACTIONS_FILE,
    GATEWAY_SETTLEMENT_LINES_FILE,
    GATEWAY_SETTLEMENTS_FILE,
    ORDERS_FILE,
    PAYMENTS_FILE,
    UNAVAILABLE_MARKER,
    UNAVAILABLE_VALUE,
    FileStatus,
    RecordStatus,
    codes,
    ingest_directory,
)
from mizan.infrastructure.synthetic import (
    SCENARIOS,
    GenerationConfig,
    build_dataset,
    write_dataset,
)

pytestmark = pytest.mark.integration


def _generation_config(scenario: str, **overrides: object) -> GenerationConfig:
    values: dict[str, object] = {
        "scenario": scenario,
        "seed": 7,
        "order_count": 4,
        "start_date": date(2026, 1, 5),
    }
    values.update(overrides)
    return GenerationConfig(**values)  # type: ignore[arg-type]


def _generate(tmp_path: Path, scenario: str, **overrides: object):
    config = _generation_config(scenario, **overrides)
    return write_dataset(build_dataset(config), tmp_path / scenario)


def _file_snapshot(root: Path) -> dict[str, tuple[int, bytes]]:
    return {
        path.name: (path.stat().st_mtime_ns, path.read_bytes())
        for path in sorted(root.iterdir())
        if path.is_file()
    }


def _csv_rows(path: Path) -> list[list[str]]:
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.reader(handle))


@pytest.mark.parametrize("scenario", tuple(definition.name for definition in SCENARIOS))
def test_every_generated_scenario_ingests_and_preserves_source_files(
    tmp_path: Path,
    scenario: str,
) -> None:
    written = _generate(tmp_path, scenario)
    raw_dir = written.raw_files[0].parent
    before = _file_snapshot(raw_dir)

    report = ingest_directory(raw_dir, snapshot_reference=f"synthetic:{scenario}")

    assert report.missing_expected_files == ()
    assert report.issues == ()
    assert len(report.files) == 5
    assert all(file_result.status is FileStatus.PASSED for file_result in report.files)
    assert all(file_result.schema is not None for file_result in report.files)

    for file_result in report.files:
        source_path = raw_dir / file_result.file_name
        assert file_result.preserved_content == source_path.read_bytes()
        assert file_result.sha256 == hashlib.sha256(source_path.read_bytes()).hexdigest()
        parsed_csv = _csv_rows(source_path)
        assert list(file_result.header or ()) == parsed_csv[0]
        assert [list(record.cells) for record in file_result.raw_records] == parsed_csv[1:]
        assert all(
            record.raw_record.snapshot_reference == f"synthetic:{scenario}"
            for record in file_result.records
        )

    assert _file_snapshot(raw_dir) == before
    assert len(report.raw_records) == sum(len(_csv_rows(path)) - 1 for path in written.raw_files)
    assert (
        report.summary.valid_records
        + report.summary.invalid_records
        + (report.summary.rejected_records)
        == report.summary.raw_records_preserved
    )
    assert report.ok == (scenario != "invalid_input")

    if scenario == "invalid_input":
        assert report.summary.invalid_records == 5
        assert report.summary.rejected_records == 0
        assert report.summary.valid_records == report.summary.raw_records_preserved - 5
    else:
        assert report.summary.valid_records == report.summary.raw_records_preserved
        assert report.summary.invalid_records == 0
        assert report.summary.rejected_records == 0


def test_invalid_input_scenario_preserves_declared_bad_rows_with_reasons(
    tmp_path: Path,
) -> None:
    written = _generate(tmp_path, "invalid_input")
    report = ingest_directory(written.raw_files[0].parent)

    invalid_by_file = {
        file_result.file_name: file_result.invalid_records for file_result in report.files
    }
    assert set(invalid_by_file) == {
        ORDERS_FILE,
        PAYMENTS_FILE,
        GATEWAY_SETTLEMENTS_FILE,
        GATEWAY_SETTLEMENT_LINES_FILE,
        BANK_TRANSACTIONS_FILE,
    }
    assert all(len(records) == 1 for records in invalid_by_file.values())

    order_record = invalid_by_file[ORDERS_FILE][0]
    assert order_record.raw_record.values["order_amount"] == "12O.50"
    assert [issue.code for issue in order_record.issues] == [codes.CODE_AMOUNT_INVALID]
    assert order_record.issues[0].original_value == "12O.50"

    payment_record = invalid_by_file[PAYMENTS_FILE][0]
    assert payment_record.raw_record.values["event_timestamp"] == "2026-13-45T99:00:00Z"
    assert [issue.code for issue in payment_record.issues] == [codes.CODE_TIMESTAMP_INVALID]

    settlement_record = invalid_by_file[GATEWAY_SETTLEMENTS_FILE][0]
    assert settlement_record.raw_record.values["currency"] == "USD"
    assert [issue.code for issue in settlement_record.issues] == [codes.CODE_CURRENCY_INVALID]

    line_record = invalid_by_file[GATEWAY_SETTLEMENT_LINES_FILE][0]
    assert line_record.raw_record.values["gateway_reference"] == ""
    assert [issue.code for issue in line_record.issues] == [codes.CODE_REQUIRED_FIELD_MISSING]

    bank_record = invalid_by_file[BANK_TRANSACTIONS_FILE][0]
    assert bank_record.raw_record.values["posting_date"] == "2026-02-30"
    assert [issue.code for issue in bank_record.issues] == [
        codes.CODE_DATE_INVALID,
        codes.CODE_DATE_INVALID,
    ]
    assert all(
        record.status is RecordStatus.INVALID
        for record in [
            order_record,
            payment_record,
            settlement_record,
            line_record,
            bank_record,
        ]
    )
    assert all(
        not record.is_released
        for record in [
            order_record,
            payment_record,
            settlement_record,
            line_record,
            bank_record,
        ]
    )


def test_duplicates_scenario_preserves_repeated_rows_as_valid_with_observations(
    tmp_path: Path,
) -> None:
    dataset = build_dataset(_generation_config("duplicates"))
    written = write_dataset(dataset, tmp_path / "duplicates")
    report = ingest_directory(written.raw_files[0].parent)

    assert report.ok is True
    assert report.summary.valid_records == report.summary.raw_records_preserved
    assert report.summary.rejected_records == 0
    assert report.summary.observations == len(dataset.duplicates)
    assert [observation.code for observation in report.observations] == [
        codes.CODE_DUPLICATE_ROW_OBSERVED,
        codes.CODE_DUPLICATE_ROW_OBSERVED,
    ]

    for duplicate_id in dataset.duplicates:
        matches = [record for record in report.records if duplicate_id in record.raw_record.cells]
        assert len(matches) == 2
        assert all(record.status is RecordStatus.VALID for record in matches)
        assert all(record.is_released for record in matches)
        assert matches[1].observations[0].related_row_number == 2


def test_ambiguous_candidates_are_not_rejected_for_unavailable_references(
    tmp_path: Path,
) -> None:
    written = _generate(tmp_path, "ambiguous_candidates")
    report = ingest_directory(written.raw_files[0].parent)

    payments = next(
        file_result for file_result in report.files if file_result.file_name == PAYMENTS_FILE
    )
    ambiguous = [
        record
        for record in payments.records
        if record.raw_record.values["merchant_order_reference"] == UNAVAILABLE_MARKER
    ]
    assert len(ambiguous) == 2
    for record in ambiguous:
        assert record.status is RecordStatus.VALID
        assert record.is_released is True
        assert record.issues == ()
        assert record.parsed_values["merchant_order_reference"] is UNAVAILABLE_VALUE
    assert report.ok is True


def test_generated_header_only_settlement_lines_file_is_valid_and_empty(
    tmp_path: Path,
) -> None:
    written = _generate(tmp_path, "normal", include_settlement_lines=False)
    report = ingest_directory(written.raw_files[0].parent)

    lines = next(
        file_result
        for file_result in report.files
        if file_result.file_name == GATEWAY_SETTLEMENT_LINES_FILE
    )
    assert lines.status is FileStatus.PASSED
    assert lines.records == ()
    assert report.ok is True

    settlements = next(
        file_result
        for file_result in report.files
        if file_result.file_name == GATEWAY_SETTLEMENTS_FILE
    )
    assert all(
        record.parsed_values["line_detail_available"] is False for record in settlements.records
    )
