# Data Directory

This directory is reserved for synthetic data. No dataset is generated or stored here yet.

| Folder | Purpose | State |
| :--- | :--- | :--- |
| `synthetic/raw/` | Synthetic source exports, kept immutable after arrival. | Empty |
| `synthetic/scenarios/` | Scenario definitions and parameters. | Empty |
| `synthetic/expected/` | Expected outcomes used to check a run. | Empty |

Rules from the approved documentation:

- All inputs are synthetic (`PD-08`, `CN-03`). No real customer or financial data is used.
- Raw source data is immutable. MIZAN never edits a source file in place.
- Amounts are stored as `Decimal` and PostgreSQL `NUMERIC`, never as floating point.
- No dataset and no expected evidence exists at this stage. The verification documents in `docs/08-testing/` are designs only.

The intended volume, shapes, and discrepancy patterns are open (`OQ-005`). Do not add a dataset until that question is decided.
