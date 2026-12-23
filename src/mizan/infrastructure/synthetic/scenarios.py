"""Scenario registry.

Only scenarios listed in the approved Synthetic Data Generator Design (§4) are
declared here. Each definition records its maturity, the Open Questions that
still block a final business outcome, and the parameters it declares.

Maturity values:

* ``structural`` — the records and relationships can be generated under the
  provisional contracts. Declared dispositions stay provisional where they
  depend on unresolved matching rules.
* ``provisional`` — generation is allowed, but the expected business outcome
  must not be finalised.

Deliberately not implemented (see the design §4.1):

* ``partial processing and technical failure injection`` — needs an approved
  failure-injection mechanism, which remains open (`OQ-006`).
* ``repeated runs and comparison inputs`` — the generator produces inputs and
  declared expectations only, never comparison results, and the Run Comparison
  identity definition is still open (`OQ-004`).
"""

from __future__ import annotations

from dataclasses import dataclass, field

SCENARIO_VERSION = "1.0.0"

SCENARIO_NORMAL = "normal"
SCENARIO_ONE_TO_MANY = "one_to_many"
SCENARIO_MANY_TO_ONE = "many_to_one"
SCENARIO_MISSING_COUNTERPARTS = "missing_counterparts"
SCENARIO_DUPLICATES = "duplicates"
SCENARIO_AMBIGUOUS_CANDIDATES = "ambiguous_candidates"
SCENARIO_PARTIAL_CAPTURES = "partial_captures"
SCENARIO_SETTLEMENT_FEES = "settlement_fees"
SCENARIO_DELAYED_SETTLEMENT = "delayed_settlement"
SCENARIO_INVALID_INPUT = "invalid_input"


@dataclass(frozen=True)
class ScenarioDefinition:
    """One declared scenario."""

    name: str
    title: str
    summary: str
    maturity: str
    open_questions: tuple[str, ...] = ()
    parameters: dict[str, object] = field(default_factory=dict)
    design_reference: str = ""
    version: str = SCENARIO_VERSION
    min_orders: int = 1

    def as_mapping(self) -> dict[str, object]:
        """Return the declared definition as JSON-ready data."""
        return {
            "scenario": self.name,
            "title": self.title,
            "summary": self.summary,
            "maturity": self.maturity,
            "scenario_version": self.version,
            "open_questions": list(self.open_questions),
            "parameters": dict(self.parameters),
            "design_reference": self.design_reference,
        }


SCENARIOS: tuple[ScenarioDefinition, ...] = (
    ScenarioDefinition(
        name=SCENARIO_NORMAL,
        title="Normal successful reconciliation",
        summary=(
            "Coherent orders, captures, one settlement batch per capture, and one bank "
            "credit per payout."
        ),
        maturity="structural",
        open_questions=("OQ-004", "OQ-010"),
        parameters={"bank_composition": "1:1", "settlement_composition": "1:1"},
        design_reference="synthetic-data-generator-design.md §4 row 1",
    ),
    ScenarioDefinition(
        name=SCENARIO_ONE_TO_MANY,
        title="Supported one-to-many relationships",
        summary="One settlement net payout is credited by several bank transactions.",
        maturity="structural",
        open_questions=("OQ-004",),
        parameters={"bank_composition": "1:N", "settlement_composition": "1:1"},
        design_reference="synthetic-data-generator-design.md §4 row 2",
    ),
    ScenarioDefinition(
        name=SCENARIO_MANY_TO_ONE,
        title="Supported many-to-one relationships",
        summary="Several captures are aggregated into one settlement batch and one payout.",
        maturity="structural",
        open_questions=("OQ-004",),
        parameters={"bank_composition": "1:1", "settlement_composition": "N:1"},
        design_reference="synthetic-data-generator-design.md §4 row 2",
        min_orders=3,
    ),
    ScenarioDefinition(
        name=SCENARIO_MISSING_COUNTERPARTS,
        title="Missing counterparts",
        summary=(
            "An order with no capture, a capture absent from settlement evidence, and a "
            "settlement payout with no bank credit."
        ),
        maturity="structural",
        open_questions=("OQ-004", "OQ-010", "OQ-011", "OQ-023"),
        parameters={
            "missing_order_capture": 1,
            "missing_settlement_line": 1,
            "missing_bank_credit": 1,
        },
        design_reference="synthetic-data-generator-design.md §4 row 3",
        min_orders=3,
    ),
    ScenarioDefinition(
        name=SCENARIO_DUPLICATES,
        title="Duplicate and repeated records",
        summary="Repeated export rows stay preserved as distinct raw rows.",
        maturity="structural",
        open_questions=(),
        parameters={"repeated_payment_rows": 1, "repeated_bank_rows": 1},
        design_reference="synthetic-data-generator-design.md §4 row 4",
    ),
    ScenarioDefinition(
        name=SCENARIO_AMBIGUOUS_CANDIDATES,
        title="Ambiguous candidates",
        summary=(
            "Two equally plausible captures carry the same amount, the same date, and no "
            "usable order reference, so no candidate can be selected."
        ),
        maturity="structural",
        open_questions=("OQ-004",),
        parameters={"ambiguous_orders": 2},
        design_reference="synthetic-data-generator-design.md §4 row 5",
        min_orders=2,
    ),
    ScenarioDefinition(
        name=SCENARIO_PARTIAL_CAPTURES,
        title="Partial captures and refunds",
        summary=(
            "One order captured in two parts, one order captured below its order amount, and "
            "one full capture followed by a partial refund."
        ),
        maturity="provisional",
        open_questions=("OQ-012", "OQ-004"),
        parameters={"split_capture_orders": 1, "short_capture_orders": 1, "refund_orders": 1},
        design_reference="synthetic-data-generator-design.md §4 row 6, §4.1",
        min_orders=3,
    ),
    ScenarioDefinition(
        name=SCENARIO_SETTLEMENT_FEES,
        title="Settlement fees and gross-to-net differences",
        summary=(
            "One batch explained only by documented components, one with a documented "
            "component plus an unexplained residual, and one with no documented component."
        ),
        maturity="provisional",
        open_questions=("OQ-012", "OQ-014"),
        parameters={"documented_only": 1, "documented_and_residual": 1, "undocumented": 1},
        design_reference="synthetic-data-generator-design.md §4 row 7, §4.1",
        min_orders=3,
    ),
    ScenarioDefinition(
        name=SCENARIO_DELAYED_SETTLEMENT,
        title="Delayed settlement and bank posting",
        summary="Supplied settlement dates and posting dates differ; no breach is classified.",
        maturity="provisional",
        open_questions=("OQ-022", "OQ-023"),
        parameters={"late_settlement_days": 9, "late_posting_days": 7},
        design_reference="synthetic-data-generator-design.md §4 row 8, §4.1",
        min_orders=2,
    ),
    ScenarioDefinition(
        name=SCENARIO_INVALID_INPUT,
        title="Invalid and malformed input",
        summary=(
            "Structurally invalid fields and missing required values are supplied next to "
            "valid rows, and every defective row is declared."
        ),
        maturity="structural",
        open_questions=("OQ-003", "OQ-005"),
        parameters={"invalid_rows_per_file": 1},
        design_reference="synthetic-data-generator-design.md §4 row 9",
    ),
)

SCENARIO_BY_NAME = {definition.name: definition for definition in SCENARIOS}


def get_scenario(name: str) -> ScenarioDefinition:
    """Return the declared scenario, or raise for an undeclared name."""
    try:
        return SCENARIO_BY_NAME[name]
    except KeyError as exc:
        known = ", ".join(sorted(SCENARIO_BY_NAME))
        raise KeyError(f"unknown scenario {name!r}; declared scenarios are: {known}") from exc
