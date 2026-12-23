"""Synthetic data generator for the MIZAN workflow.

The generator produces linked, reproducible synthetic financial records for the
four supported sources: Orders, Payment Transactions, Gateway Settlements, and
Bank Transactions. It is independent of PostgreSQL, SQLAlchemy, ingestion,
validation pipelines, and matching logic.

Generated artifacts stay separate:

* source CSV files (``raw/``) — ordinary source evidence, supplied to MIZAN
* the declared scenario definition and inputs (``scenarios/``)
* the independent evaluation reference (``expected/``) — never supplied to MIZAN
"""

from mizan.infrastructure.synthetic.config import (
    GENERATOR_VERSION,
    ConfigurationError,
    GenerationConfig,
)
from mizan.infrastructure.synthetic.generator import build_dataset
from mizan.infrastructure.synthetic.models import (
    Dataset,
    ExpectedOutcomes,
    ExpectedUnitOutcome,
    InvalidRow,
    LinkageEntry,
    SyntheticDataError,
)
from mizan.infrastructure.synthetic.scenarios import SCENARIOS, ScenarioDefinition, get_scenario
from mizan.infrastructure.synthetic.validation import ValidationReport, validate_dataset
from mizan.infrastructure.synthetic.writer import WrittenFiles, write_dataset

__all__ = [
    "GENERATOR_VERSION",
    "SCENARIOS",
    "ConfigurationError",
    "Dataset",
    "ExpectedOutcomes",
    "ExpectedUnitOutcome",
    "GenerationConfig",
    "InvalidRow",
    "LinkageEntry",
    "ScenarioDefinition",
    "SyntheticDataError",
    "ValidationReport",
    "WrittenFiles",
    "build_dataset",
    "get_scenario",
    "validate_dataset",
    "write_dataset",
]
