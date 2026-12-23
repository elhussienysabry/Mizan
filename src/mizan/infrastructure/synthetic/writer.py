"""Write a generated dataset to disk.

Three folders keep the artifacts separate, as the design requires:

* ``raw/`` — the source CSV files supplied to MIZAN. Ordinary source evidence.
* ``scenarios/`` — the declared scenario definition and generation inputs.
* ``expected/`` — the independent evaluation reference. Never supplied to MIZAN.

Amounts are written as fixed-point text. Dates and timestamps use the declared
formats. Unavailable values keep the ``[UNAVAILABLE]`` marker.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from mizan.infrastructure.synthetic import rows, schemas
from mizan.infrastructure.synthetic.config import GENERATOR_VERSION
from mizan.infrastructure.synthetic.models import (
    Dataset,
    ExpectedOutcomes,
    InvalidRow,
)
from mizan.infrastructure.synthetic.scenarios import ScenarioDefinition

RAW_DIR = "raw"
SCENARIOS_DIR = "scenarios"
EXPECTED_DIR = "expected"
SCENARIO_DEFINITION_FILE = "scenario_definition.json"
EXPECTED_OUTCOMES_FILE = "expected_outcomes.json"


@dataclass(frozen=True)
class WrittenFiles:
    """Absolute paths of the files written for one dataset."""

    root: Path
    raw_files: tuple[Path, ...]
    scenario_definition: Path
    expected_outcomes: Path


def write_dataset(dataset: Dataset, output_root: str | Path) -> WrittenFiles:
    """Write one dataset below ``output_root`` and return the created paths."""
    root = Path(output_root)
    raw_dir = root / RAW_DIR
    raw_dir.mkdir(parents=True, exist_ok=True)
    (root / SCENARIOS_DIR).mkdir(parents=True, exist_ok=True)
    (root / EXPECTED_DIR).mkdir(parents=True, exist_ok=True)

    raw_paths = (
        _write_rows(
            raw_dir / schemas.ORDERS_FILE,
            schemas.ORDERS,
            [rows.order_row(record) for record in dataset.orders],
            _invalid_for(dataset, schemas.ORDERS_FILE),
            _repeated_rows(dataset, schemas.ORDERS_FILE),
        ),
        _write_rows(
            raw_dir / schemas.PAYMENTS_FILE,
            schemas.PAYMENTS,
            [rows.payment_row(record) for record in dataset.payments],
            _invalid_for(dataset, schemas.PAYMENTS_FILE),
            _repeated_rows(dataset, schemas.PAYMENTS_FILE),
        ),
        _write_rows(
            raw_dir / schemas.SETTLEMENTS_FILE,
            schemas.SETTLEMENTS,
            [rows.settlement_batch_row(record) for record in dataset.settlement_batches],
            _invalid_for(dataset, schemas.SETTLEMENTS_FILE),
            _repeated_rows(dataset, schemas.SETTLEMENTS_FILE),
        ),
        _write_rows(
            raw_dir / schemas.SETTLEMENT_LINES_FILE,
            schemas.SETTLEMENT_LINES,
            [rows.settlement_line_row(record) for record in dataset.settlement_lines],
            _invalid_for(dataset, schemas.SETTLEMENT_LINES_FILE),
            _repeated_rows(dataset, schemas.SETTLEMENT_LINES_FILE),
        ),
        _write_rows(
            raw_dir / schemas.BANK_FILE,
            schemas.BANK,
            [rows.bank_row(record) for record in dataset.bank_transactions],
            _invalid_for(dataset, schemas.BANK_FILE),
            _repeated_rows(dataset, schemas.BANK_FILE),
        ),
    )

    definition_path = root / SCENARIOS_DIR / SCENARIO_DEFINITION_FILE
    _write_json(definition_path, _scenario_mapping(dataset))

    expected_path = root / EXPECTED_DIR / EXPECTED_OUTCOMES_FILE
    if dataset.expected is not None:
        _write_json(expected_path, expected_mapping(dataset.expected))

    return WrittenFiles(
        root=root,
        raw_files=raw_paths,
        scenario_definition=definition_path,
        expected_outcomes=expected_path,
    )


def expected_mapping(expected: ExpectedOutcomes) -> dict[str, object]:
    """Return the expected outcomes as JSON-ready data."""
    return {
        "artifact_kind": "evaluation_reference",
        "not_for_mizan": True,
        "scenario": expected.scenario,
        "scenario_version": expected.scenario_version,
        "generator_version": expected.generator_version,
        "seed": expected.seed,
        "units": [
            {
                "unit_ref": unit.unit_ref,
                "boundary": unit.boundary,
                "structural_expectation": unit.structural_expectation,
                "declared_disposition": unit.declared_disposition,
                "provisional": unit.provisional,
                "open_questions": list(unit.open_questions),
                "note": unit.note,
            }
            for unit in expected.units
        ],
        "limitations": list(expected.limitations),
        "open_questions": list(expected.open_questions),
    }


def _scenario_mapping(dataset: Dataset) -> dict[str, object]:
    config = dataset.config
    scenario = dataset.scenario
    assert isinstance(scenario, ScenarioDefinition)
    return {
        "generator_version": GENERATOR_VERSION,
        "schema_version": schemas.SCHEMA_VERSION,
        "scenario": scenario.as_mapping(),
        "declared_inputs": {
            "scenario": scenario.name,
            "seed": getattr(config, "seed", None),
            "order_count": getattr(config, "order_count", None),
            "start_date": getattr(config, "start_date", None).isoformat(),
            "currency": getattr(config, "currency", None),
            "include_settlement_lines": getattr(config, "include_settlement_lines", None),
        },
        "record_counts": {
            "orders": len(dataset.orders),
            "payments": len(dataset.payments),
            "settlement_batches": len(dataset.settlement_batches),
            "settlement_lines": len(dataset.settlement_lines),
            "bank_transactions": len(dataset.bank_transactions),
            "invalid_rows": len(dataset.invalid_rows),
            "repeated_rows": len(dataset.duplicates),
        },
        "notes": list(dataset.notes),
    }


def _invalid_for(dataset: Dataset, file_name: str) -> list[InvalidRow]:
    return [row for row in dataset.invalid_rows if row.file_name == file_name]


def _repeated_rows(dataset: Dataset, file_name: str) -> list[dict[str, str]]:
    """Return extra copies of the records the scenario repeats on purpose."""
    if not dataset.duplicates:
        return []
    if file_name == schemas.PAYMENTS_FILE:
        return [
            rows.payment_row(record)
            for record in dataset.payments
            if record.payment_id in dataset.duplicates
        ]
    if file_name == schemas.BANK_FILE:
        return [
            rows.bank_row(record)
            for record in dataset.bank_transactions
            if record.bank_transaction_id in dataset.duplicates
        ]
    return []


def _write_rows(
    path: Path,
    schema: schemas.FileSchema,
    valid_rows: list[dict[str, str]],
    invalid_rows: list[InvalidRow],
    repeated_rows: list[dict[str, str]],
) -> Path:
    fieldnames = list(schema.column_names)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        for row in valid_rows:
            writer.writerow(_ordered(row, fieldnames))
        for row in repeated_rows:
            writer.writerow(_ordered(row, fieldnames))
        for invalid in invalid_rows:
            writer.writerow(_ordered(rows.invalid_row_values(invalid), fieldnames))
    return path


def _ordered(row: dict[str, str], fieldnames: list[str]) -> dict[str, str]:
    return {name: row.get(name, "") for name in fieldnames}


def _write_json(path: Path, payload: dict[str, object]) -> None:
    path.write_text(
        json.dumps(payload, indent=2, sort_keys=False) + "\n",
        encoding="utf-8",
    )
