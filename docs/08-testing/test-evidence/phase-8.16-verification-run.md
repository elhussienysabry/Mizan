# Phase 8.16 Verification Run Record

## 1. Record Identity

| Field | Value |
| :--- | :--- |
| **Record kind** | Verification run observation |
| **Date** | `2026-12-31` |
| **Branch** | `test/phase-8.16-verification-coverage` |
| **Baseline commit** | `484b0a7d5448f827003bc96046142c5bad37d707` |
| **Host** | `fedora`, Linux `7.3.11-200.fc44.x86_64` |
| **Python** | `3.14.11` |
| **PostgreSQL** | Isolated cluster on `127.0.0.1:55436`, server `18.6` |
| **Test database** | `mizan_test` |
| **Benchmark database** | `mizan_benchmark` |
| **Configured development database** | Not used. Port `5433` was not started. Port `5432` was not modified. |

This record states observed results only. It does not approve a case, a property, a benchmark, or readiness.

## 2. Commands Executed

```bash
ruff check src tests
ruff format --check src tests
pytest
python scripts/development/benchmark_processing.py --sizes 100 1000 5000
```

`pytest` used `MIZAN_TEST_DATABASE_URL` pointing at the isolated `mizan_test` database. The benchmark used `MIZAN_BENCHMARK_DATABASE_URL` pointing at the isolated `mizan_benchmark` database.

## 3. Suite Result

| Check | Observed result |
| :--- | :--- |
| `ruff check src tests` | Passed |
| `ruff format --check src tests` | Passed |
| Collected tests | `847` (`818` baseline + `29` new) |
| `pytest` | `846` passed, `1` failed |
| Failed test | `tests/unit/test_phase_8_16_verification_gaps.py::test_caller_declared_confirmed_match_is_excluded_from_confirmed_match_count` |

The failed test is the `VC-51` catalogue check. `MatchingRunResult.confirmed_match_count` counted `2` confirmed matches when one outcome was `engine_evaluated` and one was `caller_declared`. The catalogue requires the confirmed-match count to exclude `caller_declared` outcomes. Application behavior was not changed.

## 4. Status Summary

| Status | Meaning in this record |
| :--- | :--- |
| **Passed** | The named check was executed and its assertions held. |
| **Failed** | The named check was executed and an assertion did not hold. |
| **Partial** | Related behavior was executed, but the catalogue or property obligation is not fully established by those assertions. |
| **Blocked** | The check was not executed because a required capability, owner decision, or reporting path is absent. |
| **Planned** | The check remains unimplemented. |

A missing record is not a pass.

## 5. Limitations

- Passing tests establish only the assertions they contain.
- Hypothesis checks cover the generated domain of each property, not every possible input.
- The existing benchmark harness measures ingestion and canonicalization only.
- `P-01` and the totaling clause of `P-03` remain blocked because no approved money-total reporting path exists.
- Open questions named in the Phase 8.16 request were not resolved.
