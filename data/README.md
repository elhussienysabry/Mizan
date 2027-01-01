# Data Directory

This directory holds synthetic inputs only.

| Folder | Purpose | State |
| :--- | :--- | :--- |
| `demo/input/` | Synthetic Northstar demonstration CSVs for Phase 8.20. | Present. Not the approved `OQ-005` dataset. |
| `synthetic/raw/` | Synthetic source exports, kept immutable after arrival. | Empty |
| `synthetic/scenarios/` | Scenario definitions and parameters. | Empty |
| `synthetic/expected/` | Expected outcomes used to check a run. | Empty |

Rules from the approved documentation:

- All inputs are synthetic (`PD-08`, `CN-03`). No real customer or financial data is used.
- Raw source data is immutable. MIZAN never edits a source file in place.
- Amounts are stored as `Decimal` and PostgreSQL `NUMERIC`, never as floating point.
- The intended volume, shapes, and discrepancy patterns remain open (`OQ-005`).

The demonstration batch is documented in [`data/demo/README.md`](./demo/README.md) and [`docs/demo/README.md`](../docs/demo/README.md). It does not resolve `OQ-005`.
