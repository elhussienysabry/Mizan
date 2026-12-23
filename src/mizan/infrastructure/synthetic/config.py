"""Declared generation inputs.

Reproducibility depends on the complete set of declared inputs: the generator
version, the scenario definition and its version, the seed, and the parameters
below. Identical declared inputs produce identical dataset content.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date

from mizan.infrastructure.synthetic.models import CURRENCY, SyntheticDataError

#: Version of the generator code and of the provisional file layouts.
GENERATOR_VERSION = "0.1.0"

MIN_ORDER_COUNT = 1
MAX_ORDER_COUNT = 500


class ConfigurationError(SyntheticDataError):
    """A declared generation input is not valid."""


@dataclass(frozen=True)
class GenerationConfig:
    """The declared inputs for one generation run."""

    scenario: str
    seed: int = 42
    order_count: int = 12
    start_date: date = date(2026, 1, 5)
    currency: str = CURRENCY
    include_settlement_lines: bool = True
    extra: dict[str, object] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not isinstance(self.scenario, str) or not self.scenario.strip():
            raise ConfigurationError("scenario must be a non-empty name")
        if isinstance(self.seed, bool) or not isinstance(self.seed, int):
            raise ConfigurationError("seed must be an integer")
        if isinstance(self.order_count, bool) or not isinstance(self.order_count, int):
            raise ConfigurationError("order_count must be an integer")
        if not MIN_ORDER_COUNT <= self.order_count <= MAX_ORDER_COUNT:
            raise ConfigurationError(
                f"order_count must be between {MIN_ORDER_COUNT} and {MAX_ORDER_COUNT}"
            )
        if not isinstance(self.start_date, date):
            raise ConfigurationError("start_date must be a date")
        if self.currency != CURRENCY:
            raise ConfigurationError(f"currency must be {CURRENCY}; no FX scope exists")
        if not isinstance(self.include_settlement_lines, bool):
            raise ConfigurationError("include_settlement_lines must be a boolean")
        if self.extra:
            raise ConfigurationError(
                "extra parameters are not supported; declare the scenario instead"
            )
