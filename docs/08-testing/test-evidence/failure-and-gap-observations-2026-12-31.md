# Failure-Scenario and Gap Observations — 2026-12-31

## 1. Context

These observations were produced on `2026-12-31` on host `fedora` with Python `3.14.11`. PostgreSQL checks used isolated database `mizan_test` on `127.0.0.1:55436`.

## 2. Executed Observations

| Label | Status | Test or existing coverage | Observed result | Limitation |
| :--- | :--- | :--- | :--- | :--- |
| `VC-15` / `P-09` | Passed | New unit and property matching tests | Equal amount and near dates with different references produced no `Confirmed Match` | Orders-to-payments engine only |
| `VC-20` / `P-13` | Passed | New unit and property matching tests | Authorization-only payment was excluded as `non_capture_payment`; recorded statements did not say unpaid or received | No later-void sequence |
| `VC-31` | Passed | `test_reachable_application_and_cli_capabilities_expose_no_financial_action` | Application use-case names and CLI commands exposed no refund, adjustment, journal, approval, or closure action | Inventory of current names only |
| `VC-51` | Failed | See `VC-51.md` | `confirmed_match_count` included the `caller_declared` confirmed match | Application behavior was not changed |
| `FS-23` | Passed | Unit fake plus PostgreSQL `test_missing_rule_version_writes_no_matching_run` | A missing rule version was refused and no matching run was stored | The use case still forwards `None` to the repository; refusal happens at persistence lookup |
| `FS-17` / `VC-36` | Partial | PostgreSQL `test_execution_without_a_declared_run_creates_no_matching_state` | Execution of an unknown run identity was refused and created no matching run | No dedicated retry command exists |
| `P-02` persistence | Passed for selected amounts | PostgreSQL round-trip of `0`, `0.00`, `-1.50`, `1.10`, `0.1`, `0.2`, `999999999999.12345678` | Stored `order_amount` equalled `Decimal` of the supplied text | Scale of trailing zeros after `NUMERIC` storage was not asserted |

## 3. Not Reclassified as Passed

Existing tests continue to cover many earlier catalogue and failure cases. This record does not convert those earlier tests into new Phase 8.16 executions.

Blocked or still incomplete after this run:

- `P-01` and `P-03` totaling: no approved total reporting path
- `VC-29`, `VC-30`: review-note capability remains unimplemented
- `VC-46`, `VC-48`: full audit implementation and automatic stage-outcome recording remain out of scope
- `FS-11`, `FS-12`: unconfirmed packet and unavailable preserved-file retrieval remain unimplemented as dedicated failure injections
- `FS-14`: host restart was not executed
- `FS-30`–`FS-32`: full audit implementation remains out of scope
- `OQ-006`, `OQ-016`–`OQ-022`, `OQ-025`, `Q-1`–`Q-3`: not resolved

## 4. Later Observation

The original `VC-51` failure in §2 remains the result of the Phase 8.16 verification run. A later post-fix suite observation is recorded in `VC-51-post-fix-2026-12-31.md`. That later record does not change the blocked or incomplete items listed above.
