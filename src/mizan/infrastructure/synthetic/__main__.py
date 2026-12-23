"""Run the generator.

Example::

    python -m mizan.infrastructure.synthetic --scenario normal --seed 42 --out /tmp/sample

This is a generator entry point. It is not a MIZAN application interface, and it
adds no API or CLI for reconciliation.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date
from pathlib import Path

from mizan.infrastructure.synthetic.config import (
    GENERATOR_VERSION,
    ConfigurationError,
    GenerationConfig,
)
from mizan.infrastructure.synthetic.generator import build_dataset
from mizan.infrastructure.synthetic.scenarios import SCENARIOS
from mizan.infrastructure.synthetic.validation import validate_dataset
from mizan.infrastructure.synthetic.writer import write_dataset

DEFAULT_OUTPUT = Path("data/synthetic")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m mizan.infrastructure.synthetic",
        description="Generate a linked synthetic dataset for one declared scenario.",
    )
    parser.add_argument("--scenario", default="normal", help="declared scenario name")
    parser.add_argument("--seed", type=int, default=42, help="random seed")
    parser.add_argument("--orders", type=int, default=12, help="number of orders")
    parser.add_argument(
        "--start-date",
        default="2026-01-05",
        help="first order date, in YYYY-MM-DD form",
    )
    parser.add_argument(
        "--out",
        default=str(DEFAULT_OUTPUT),
        help=f"output folder (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--no-settlement-lines",
        action="store_true",
        help="declare settlement line detail as unavailable",
    )
    parser.add_argument(
        "--list-scenarios",
        action="store_true",
        help="print the declared scenarios and exit",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Generate one dataset, validate it, and write it. Return an exit code."""
    arguments = _parser().parse_args(argv)
    if arguments.list_scenarios:
        for definition in SCENARIOS:
            print(f"{definition.name:22} {definition.maturity:12} {definition.title}")
        return 0
    try:
        config = GenerationConfig(
            scenario=arguments.scenario,
            seed=arguments.seed,
            order_count=arguments.orders,
            start_date=date.fromisoformat(arguments.start_date),
            include_settlement_lines=not arguments.no_settlement_lines,
        )
        dataset = build_dataset(config)
    except (ConfigurationError, ValueError) as error:
        print(f"generation refused: {error}", file=sys.stderr)
        return 2

    report = validate_dataset(dataset)
    written = write_dataset(dataset, arguments.out)
    summary = {
        "generator_version": GENERATOR_VERSION,
        "scenario": dataset.scenario.name,
        "seed": config.seed,
        "orders": len(dataset.orders),
        "payments": len(dataset.payments),
        "settlement_batches": len(dataset.settlement_batches),
        "settlement_lines": len(dataset.settlement_lines),
        "bank_transactions": len(dataset.bank_transactions),
        "invalid_rows": len(dataset.invalid_rows),
        "repeated_rows": len(dataset.duplicates),
        "expected_units": len(dataset.expected.units) if dataset.expected else 0,
        "validation_ok": report.ok,
        "validation_issues": [
            {
                "code": issue.code,
                "file": issue.file_name,
                "record": issue.record_id,
                "message": issue.message,
            }
            for issue in report.issues
        ],
        "written": {
            "raw": [str(path) for path in written.raw_files],
            "scenario_definition": str(written.scenario_definition),
            "expected_outcomes": str(written.expected_outcomes),
        },
    }
    print(json.dumps(summary, indent=2))
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
