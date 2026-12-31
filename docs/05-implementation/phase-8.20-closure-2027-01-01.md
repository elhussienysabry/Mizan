# Phase 8.20 Closure Record — 2027-01-01

## 1. Record identity

| Field | Value |
| :--- | :--- |
| **Record kind** | Phase closure with documented limitations |
| **Date** | `2027-01-01` |
| **Branch** | `feat/final-engineering-cinematic-demo` |
| **Baseline** | Phase 8.19 closure commit `ab6f017725e0689b1273f17a9e506e7d27511195` |
| **Demo guide** | [docs/demo/README.md](../demo/README.md) |

This record closes Phase 8.20 as local operational-reliability work, a usable operator CLI, a reproducible demonstration, and a rendered product film. It approves no production service, Open Question, retry policy, or recovery target.

**Closure status: CLOSED WITH DOCUMENTED LIMITATIONS**

## 2. Phase objective

Phase 8.20 makes important processing failures visible, verifies transaction and persistence safety, and prepares a real end-to-end demonstration. It does not invent automatic crash detection, retry, resume, idempotency keys, audit-write policy, RTO, RPO, or backup retention.

## 3. Implemented reliability capabilities

- Matching, canonicalization, and ingestion GET responses now include `terminal` and `open_run_notice`.
- `GET /system/operational-status` reports database reachability and counts of stored open ingestion, canonicalization, and matching runs. It states that automatic retry and resume are false and that interrupted-run detection is operator inspection.
- Overview shows open matching and ingestion counts. Matching, Results, and Ingestion show the open-run notice when a stored run has no terminal status. `RUNNING` and `open` are labeled **Open**.
- Genuine persistence failures remain HTTP 503 with a safe message. Repeated engine persistence remains HTTP 409 `invalid_lifecycle`.
- Correlation IDs continue to be returned on success and failure responses.

No automatic recovery job, heartbeat, startup scan, or resume path was added. That matches the approved reliability design: a non-terminal record is inspected; it is not rewritten as completed.

## 4. Interrupted processing and recovery behavior

If the process stops after a matching or canonicalization run is created, the stored status remains `RUNNING`. Ingestion remains `open` until finalized. The run is not a completed result and is not a valid comparison input.

Safe operator path:

1. Inspect the stored run, outcomes, packets, and technical records.
2. If execute already persisted comparison units, a second execute is refused. Stored units, outcomes, and packets stay as recorded.
3. Finalize only after required evidence exists. Premature finalize leaves the run `RUNNING`.
4. If more work is needed, start a new declared run. Do not continue the interrupted run as if it had never stopped.

**Owner decision still required:** interrupted-run detection and recovery semantics, including whether any later process may mark, resume, or replace a non-terminal run. This phase does not decide that question.

## 5. Transaction and persistence guarantees

Verified local guarantees:

- `session_scope` commits on success and rolls back on error. A failed write inside that scope does not remain persisted.
- Matching execute persists engine units, outcomes, and packets together. A repeated execute after that persistence is refused and does not rewrite the stored results.
- Finalization requires the existing evidence rules. A run finalized too early stays non-terminal.
- Persistence integrity-like failures map to 409. Connection or atomic-persist failures map to 503 and do not expose SQL details.
- Database integrity constraints remain the persistence backstop. This phase did not refactor transaction boundaries.

This is local PostgreSQL behavior. It is not a claim of production high availability.

## 6. Failure scenarios tested

| Scenario | Verification |
| :--- | :--- |
| Transaction rollback | Integration test injects a failure inside `session_scope` and asserts the probe table is absent |
| Open run visibility | Started matching run is `RUNNING`, `terminal` false, and counted by operational status |
| Premature finalization | Finalize before execute returns 409; run stays `RUNNING` with no `finalized_at` |
| Comparison of a non-terminal run | Comparison request is refused |
| Repeated execute | Second execute returns 409; stored outcome and packet IDs are unchanged |
| Finalize after execute | Run becomes terminal; open matching count returns to 0 |
| Repeated engine persist mapping | Unit test maps the existing persistence conflict to 409 |
| Genuine persistence failure mapping | Unit test maps atomic persist / connection loss to 503 without leaking internals |
| Database unavailable | Existing and extended API tests: readiness and operational status return safe 503 |
| Correlation ID | Success and error responses include `X-Request-ID` / `correlation_id` |
| Evidence packet requirement | Existing finalize unit test refuses missing evidence packets |

## 7. Idempotency status

| Operation | Status |
| :--- | :--- |
| Read APIs | Naturally idempotent |
| Exception creation from one condition | Protected by existing idempotent reuse |
| Comparison-context recording | Insert-once for the same declared identity |
| Comparison request with the same stored identity | Insert-once / attempt history, not a new silent rewrite |
| Database integrity constraints | Protect unique stored identities already defined by the schema |
| `POST /ingestion/runs` | Not idempotent. Each request creates a new run |
| `POST /matching-runs` | Not idempotent. Each request creates a new run |
| Repeated execute after engine persist | Refused; not a silent rewrite |
| Idempotency keys | Not implemented. No approved contract authorizes them |

**Owner decision still required:** repeated-request handling where no approved contract exists, including whether create-run requests should ever be client-idempotent.

## 8. Audit guarantees and limitations

Traceability that exists today:

- raw source records and lineage
- run history
- engine-evaluated versus caller-declared provenance
- evidence packets
- exception creation history
- correlation IDs on API requests

A general audit trail for every operational action is **not implemented**. This phase does not claim that audit writes are guaranteed.

**Owner decision still required:** audit-write failure policy. Alternatives already named by the approved audit design are: write the audit record before the action; write it after the action; write both and reconcile. Either a blocking or non-blocking policy can be compatible later. Claiming that a failed action was audited when no audit record could be written is not compatible. This phase does not choose among those alternatives.

## 9. Backup and restore status

Phase 8.14 already provides local logical backup and isolated restore:

- `mizan db-backup`
- `mizan db-restore` into a new empty database, with configured-database protection

This phase did not add cloud backup, retention, scheduling, RTO, or RPO. Those remain owner decisions. Restore of `mizan_demo` was not required for the demonstration; the demo reset recreates an empty isolated database instead.

## 10. Demonstration

The demonstration uses the real API, UI, and PostgreSQL. Dataset, startup, reset, and walkthrough are in [docs/demo/README.md](../demo/README.md).

Recorded live results from `data/demo/input/northstar-week`:

- ingestion valid 18 / invalid 1, one `amount_invalid` technical condition
- canonicalization `COMPLETED` 18/18
- matching execute left the first run `RUNNING`; finalize produced `PARTIALLY_COMPLETED`
- 10 engine-evaluated outcomes, 6 confirmed matches, 10 evidence packets
- 4 financial conditions, including `50.00` EGP amount difference
- one exception created from that amount-difference condition
- second run compared as Identical Condition / Completed with Limitations, including pending Q-2

Screenshots and CLI captures were taken from the live demonstration. The CLI and Web UI read the same `mizan_demo` results.

The operator CLI calls existing application use cases. It covers health, ingestion, canonicalization, matching lifecycle, evidence, financial analysis, exceptions, comparison, and `mizan demo setup|run|reset`.

The product film is `demo/video/mizan-demo.mp4`: 90 seconds, 1920x1080, 30 fps, H.264, AAC audio.

## 11. Verification recorded on this branch

| Check | Result |
| :--- | :--- |
| `ruff check src tests scripts/demo scripts/__init__.py` | Passed |
| `ruff format --check src tests scripts/demo scripts/__init__.py` | Passed |
| `pytest tests/unit/test_lifecycle_visibility.py tests/unit/test_error_mapping_reliability.py tests/unit/test_api_contracts.py tests/unit/test_query_evidence_packets.py tests/integration/test_operational_reliability_postgres.py tests/integration/test_api_postgres.py` | 25 passed |
| Frontend `npm test` | 42 passed across 27 files |
| Frontend `oxlint` | Passed |
| Live demo scenario | Passed against `mizan_demo` |
| Browser inspection | Overview, Ingestion, Results, evidence packet, exceptions, comparison, technical processing |
| `pytest tests/unit/test_operator_cli.py` | 5 passed |
| Product film | `demo/video/mizan-demo.mp4` rendered and inspected |

Not run in this closure:

- the full backend pytest suite
- a production frontend build
- backup/restore of the demonstration database
- exhaustive browser coverage of every interaction

The project volume is mounted `fuseblk` with `noexec`. Frontend checks ran from a copy on an executable filesystem. Git mode-only `100644` to `100755` working-tree noise was ignored with `git -c core.fileMode=false`. Repository Git configuration was not changed.

## 12. Known limitations

- Authentication and authorization are not implemented.
- The Application API remains local-only.
- `OQ-006` remains unresolved.
- Interrupted-run recovery is inspection only.
- Create-run requests are not idempotent.
- General audit persistence is unimplemented; audit-write failure policy is unresolved.
- Backup retention, RTO, and RPO are undefined.
- Gateway Settlements to Bank Transactions remains deferred.
- Comparison still follows `Q-1`, `Q-2`, and `Q-3`.
- Matching execution does not automatically write technical-processing stage outcomes.
- Exception assignment, closure, and notes remain unavailable.
- Closure does not claim production readiness.

## 13. Remaining owner decisions

- Interrupted-run detection and recovery semantics
- Repeated-request / idempotency-key policy where no approved contract exists
- Audit-write failure policy
- `OQ-005` synthetic dataset volume and patterns
- `OQ-006` Finance Operations interaction model
- Comparison questions `Q-1`, `Q-2`, and `Q-3`
- Backup retention, RTO, RPO, and production platform

## 14. Final closure decision

**Phase 8.20 is CLOSED WITH DOCUMENTED LIMITATIONS.**

Critical local reliability visibility and focused failure verification are in place. A reproducible synthetic demonstration runs through the real application. Remaining recovery, idempotency, audit, and production-operations decisions stay with the Project Owner.
