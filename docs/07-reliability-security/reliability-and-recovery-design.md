# MIZAN — Reliability and Recovery Design

## 1. Purpose

This document defines the reliability and recovery behavior that MIZAN needs for production readiness, beyond what the Technical Design already establishes. It answers four questions:

- Which reliability guarantees MIZAN makes, and which it deliberately does not make.
- What happens to preserved evidence, derived records, and run history when an operation fails or stops partway.
- How failure stays inside one scope instead of spreading to unrelated records, boundaries, or runs.
- What an operator can and cannot recover after an interruption.

This document does not repeat the error taxonomy or the failure-handling rules in [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md), the run-identity and history rules in [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md), or the execution sequence in [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md). It references them and adds only the production-readiness decisions.

## 2. Scope

**In Scope:**

- Reliability objectives, and the reliability non-objectives that keep the design proportional to a Local Developer Tool.
- Idempotency guarantees that follow from existing decisions, and the implementation choices that stay open.
- The distinction between retry, resume, recovery, and intentional reprocessing, and the behavior each one must preserve.
- Partial execution and failure isolation, stage by stage.
- Failure scenarios across ingestion, processing, matching, persistence, and comparison.
- Recovery limitations and the preservation of previous run history.
- Expected system behavior after an interrupted or failed operation.

**Out of Scope:**

- Retry counts, backoff delays, timeouts, circuit breakers, and queue or scheduling mechanisms.
- Availability targets, service levels, recovery time objectives, and recovery point objectives.
- Backup, restore, replication, clustering, and disaster-recovery procedures.
- Monitoring, alerting, and dashboard infrastructure.
- Error-code enumerations, database migrations, and implementation code.
- Selection of an interface for retry or recovery, which remains open under `OQ-006`.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-20` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, no ADR, no assumption, and no Open Question inside it. The `[Proposed Decision]` entries remain proposed.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`, `PD-09`). It runs locally, uses synthetic CSV inputs, uses `EGP` only, covers Online Card Payments only, and is read-only toward source systems (`ADR-003`, `ADR-004`, `PD-06`, `PD-07`, `PD-11`). The intended stack is Python, PostgreSQL, Polars, FastAPI, Typer, Docker, Pytest, and Hypothesis (`PD-13`, `ADR-006` Accepted, `ADR-007` Accepted). No production deployment, availability commitment, or service level exists, and none is proposed here.

`[Verified Fact]` Product scope excludes production deployment and service-level guarantees, and excludes enterprise user management and permissions (non-goals 12 and 13 in [product-requirements.md](../03-product/product-requirements.md) §7). Reliability work therefore stays at the level of local execution integrity, not operational uptime.

`[Verified Fact]` The existing Technical Design already defines error classes and failure handling ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §2–§3), run identity and preserved history ([persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §2–§4), stage dependencies and partial coverage ([reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §4), and failed-comparison isolation ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4.2, §3.5). This document does not restate them.

`[Verified Fact]` **Label convention used here.** `[Project Decision]` marks a design requirement that this document derives from an already approved decision, and that the Project Owner may review as part of this document. `[Proposed Decision]` marks a new reliability decision that this document proposes and that is **not** approved; it needs Project Owner acceptance before it becomes binding. Neither label changes an existing decision, an ADR status, or an Open Question.

---

## 5. Main Content

### 5.1 Reliability Objectives and Boundaries

| # | Objective | What It Requires | Why It Matters |
| :---: | :--- | :--- | :--- |
| 1 | **Preserved evidence is never lost by a failure** | A failure never deletes, rewrites, repairs, or truncates a preserved source file, raw record, original value, or source location. | Source evidence is the only defensible basis for every derived result (`PD-11`, `BR-020`). |
| 2 | **A failure is reported, not absorbed** | A failed or partial operation reports what failed and what was not produced. Where persistence is available, the report is a durable record. Where it is not, the report is explicit feedback and the missing record is stated (§5.8). | Silence would turn a technical failure into an implied financial conclusion. |
| 3 | **Failure stays inside its scope** | A failure is confined to the stage, boundary, record, run, or comparison where it occurred. | One failed boundary must not lower confidence in an unrelated boundary (`PR-062`, `BR-001`). |
| 4 | **History is append-only** | A later run, retry, or comparison never overwrites a prior run, outcome, condition, or comparison record. | Prior results must stay reviewable as they were observed (`PR-058`, `ADR-010` Proposed). |
| 5 | **Recovered state is honest** | After recovery, records whose persistence is unconfirmed stay marked unconfirmed and are never presented as preserved. | A guessed record is worse than a missing record ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §2). |
| 6 | **Partial results stay visible with their limits** | A partial result is always shown with its evaluated scope, excluded scope, and limitations. | Partial success must not be read as full success (`PR-064`, `PR-067`). |

`[Project Decision]` **Reliability non-objectives.** MIZAN does not promise, and this document does not define:

| Non-Objective | Reason |
| :--- | :--- |
| Availability percentage, uptime, or service level | Local Developer Tool; excluded by product non-goal 13 (`PD-09`, `CN-04`). |
| Recovery time objective or recovery point objective | No production commitment exists; the numbers would be invented. |
| Automatic restart, automatic retry, or self-healing behavior | No automatic retry, resume, or recovery mechanism is approved ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §4). |
| Backup and restore procedure | A storage-governance concern, not defined here; no backup policy exists. |
| High availability, replication, or failover | Out of scope for a single local host (`ADR-001`, `ADR-002`). |
| Monitoring, alerting, and operational dashboards | Interface and operations surface unresolved (`OQ-006`); no infrastructure is proposed. |
| Zero-loss guarantee for in-progress work | A process that stops mid-operation may lose work that was not durably written; this is stated, not hidden. |

`[Proposed Decision]` **Failed work is never silently repeated.** An operation that fails or stops partway does not restart itself, and nothing in MIZAN treats a failed operation as retired. The failed state stays visible until an operator acts or a later explicit request is made. This keeps a failure observable, and it keeps the decision of what to do next with a human. It is proposed, because it fixes behavior that the existing design leaves open.

### 5.2 Idempotency Guarantees and Unresolved Choices

`[Verified Fact]` The existing design states idempotency as an intended protection principle, not an approved mechanism ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §5; [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §5). This section does not change that. It separates the part that already holds structurally from the part that stays open.

`[Verified Fact]` **Guarantees that follow from current structure**, and that a reliability review can check now:

| Guarantee | Structural Basis | What It Prevents |
| :--- | :--- | :--- |
| **Preserved source evidence is insert-once** | Source files and raw records are preserved before validation and are never updated ([persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §2). | Re-submission overwriting or repairing earlier evidence. |
| **Snapshot membership is fixed** | One snapshot is a fixed input set; adding or changing files creates a new snapshot (`PR-056`; [canonical-data-model.md](../05-data-architecture/canonical-data-model.md) §5.2). | A run quietly taking on new files. |
| **Each execution has its own run identity** | A run receives a stable identity bound to one snapshot and one rule version (`PR-056`, `ADR-010` Proposed). | A second execution being merged into the first. |
| **Derived records are insert-once per run** | Outcomes, conditions, and evidence packets are bound to the run that produced them and are not rewritten by a later run (`PR-058`). | Later processing altering an earlier result. |
| **Comparison records are insert-once per input identity** | A comparison has a derived input identity; a repeated identical comparison returns the stored result ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.5.2, §3.5.4). | Duplicate comparisons and duplicate inconsistency findings. |
| **A refusal is a result** | A refused comparison is recorded with its reason and is never re-read as "no differences" ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1.1). | A blocked check appearing to have passed. |

`[Open Question]` **Choices that remain open.** These are not decided here, and no value is invented:

| Unresolved Choice | Effect | Existing Reference |
| :--- | :--- | :--- |
| Request identity format | Decides whether two submissions are recognised as the same request. | `OQ-001`, `OQ-006` |
| Duplicate-request handling | Decides whether a repeated request returns the existing run, is recorded as a repeat, or requires a new explicit run. | `OQ-006` |
| Uniqueness enforcement mechanism | Decides whether duplicate protection is enforced by a key, a check, or a convention. | `OQ-001`, `OQ-006`; `ADR-006` Accepted |
| Concurrency behavior | Decides what happens when two operations run at the same time. | `OQ-006`; [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §5 |

`[Verified Fact]` No idempotency key, request-identity format, uniqueness constraint, or conflict-resolution rule is defined by this document.

### 5.3 Retry, Resume, Recovery, and Intentional Reprocessing

`[Verified Fact]` Four intents are distinct, and MIZAN must never treat one as another. The distinction is inherited; this document adds only the required observable behavior of each.

| Intent | What It Means | Required Observable Behavior | What It Must Never Do |
| :--- | :--- | :--- | :--- |
| **Repeat request** | The same execution request is submitted again. | The prior run, its binding, and its outcomes stay unchanged. Whether the answer is the existing run, a recorded repeat, or a new run stays open (`OQ-006`). | Alter an existing run's snapshot, rule binding, or outcomes. |
| **Retry a failed operation** | A failed technical operation is attempted again. | The prior failure context and any confirmed partial records stay preserved and visible. | Erase the earlier failure, or present the retry as if the first attempt had not happened. |
| **Resume an interrupted operation** | Work that stopped partway is continued. | The interrupted state stays recorded, and resumed work is identifiable by its own execution context. | Continue writing into a run as if it had never stopped without that being visible. |
| **Intentional reprocessing** | A new declared run is created on a declared snapshot and rule version. | A new run identity is created; prior runs, outcomes, and evidence stay preserved (`PR-058`, `PR-059`). | Suppress the new run because the context matches an earlier run. |
| **Recovery (this document)** | Access to preserved records is restored after a technical failure, and what was not preserved is confirmed. | The operator can state which records were durably written and which were not. | Re-execute business logic automatically, reconstruct a missing record by inference, or claim unconfirmed data is preserved. |

`[Project Decision]` **Recovery is not re-execution.** Recovery restores availability of records that were durably written and reports what was not written. Producing a new result always requires a declared run, not a recovery step.

`[Proposed Decision]` **Retry and resume must resolve to one of two visible shapes.** Either the attempt continues an existing run under an explicitly recorded execution context, or it creates a new run. A retry or resume must never produce state that is neither identifiable with the original run nor identifiable as a new run. Which of the two shapes applies is still open (`OQ-006`); that the result must be one of them is proposed here.

`[Verified Fact]` No automatic retry, resume, or recovery mechanism is approved. No retry count, delay, attempt limit, or escalation rule is defined. Retry and resume interface behavior remains open under `OQ-006`.

### 5.4 Partial Execution and Failure Isolation

`[Verified Fact]` Failure isolation applies at six levels. A failure at one level must not change the recorded result of a level it does not own.

| # | Isolation Level | A Failure Here Is Confined To | What Must Stay Unchanged |
| :---: | :--- | :--- | :--- |
| 1 | **File or record** | The affected file or raw record, with a technical condition naming the file, record, and reason. | Every other preserved file and record, and every boundary outcome already recorded. |
| 2 | **Boundary** | The affected boundary and its units. | Other boundaries, their units, and their outcomes (`BR-001`, `PR-062`). |
| 3 | **Stage** | The affected stage and its outputs. | Preserved inputs, earlier stage results, and any outcome produced before the failure. |
| 4 | **Run** | The run's completion status and limitations. | Recorded outcomes already written, which are never rewritten by the failure. |
| 5 | **Comparison** | The failed comparison attempt and its own diagnostic records. | Both runs, their outcomes, and every earlier attempt ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4.2, §3.5). |
| 6 | **Retention or storage operation** | The affected write or retrieval, recorded with a confirmation state. | Confirmed durable records, which are never reported as lost. |

`[Proposed Decision]` **One dangerous crossover is called out explicitly.** If an outcome is durably written but its evidence packet persistence is not confirmed, the run completes with that outcome marked as having an unconfirmed evidence packet. The outcome is not deleted to make the record tidy, and the packet is not presented as complete. This extends the confirmation-state rule in [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §2 to run completion, and it matches the evidence-availability rule in [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4.4.

`[Verified Fact]` Partial success is never reported as full success. Excluded, skipped, and unprocessed scope is counted and named, not described vaguely (`PR-064`, `PR-067`).

### 5.5 Failure Scenarios

`[Verified Fact]` The table states expected system behavior. It defines no mechanism, delay, or threshold.

| # | Scenario | Expected System Behavior | Forbidden Behavior |
| :---: | :--- | :--- | :--- |
| 1 | A supplied CSV cannot be read or stored | The failure is reported with the file context. Where persistence is available, the failure is written as a durable failure record. Where persistence is not available, the failure is reported as temporary diagnostic feedback only (§5.8). No snapshot membership is claimed for that file; the attempt is not presented as a complete input set. | Treating the file as an empty valid file, creating partial snapshot membership without marking it, or claiming a durable failure record that was never written. |
| 2 | A file is replaced or altered on disk after registration | The preserved copy in the snapshot stays authoritative and unchanged; the difference is detectable and reportable. | Silently re-reading the new file into an existing run. |
| 3 | Validation rejects a record | The record stays preserved with its original values and source location; a technical condition is recorded; other records proceed. | Deleting, repairing, or coerced conversion of the rejected record. |
| 4 | Canonical processing cannot map a record | The record is excluded from units with a technical condition and its exclusion stays visible. | Fabricating a canonical value, or presenting the exclusion as a financial outcome. |
| 5 | Matching fails for one boundary | The affected boundary records a technical condition and its units receive no disposition; other boundaries keep their outcomes. | Assigning `Unmatched / Exception` because matching failed. |
| 6 | Persistence is unavailable at run start | The run is not reported as started with durable binding. The attempt is reported, and it is stated that no durable record of it could be written (§5.8). | Reporting a run as complete when its binding was not durably recorded, or claiming a durable failure record that was never written. |
| 7 | Persistence is lost mid-run | Everything written before the failure stays; the run records incomplete coverage; outcomes without a confirmed packet are marked unconfirmed. If no further write is possible, the loss is reported as feedback and the durable record is stated as missing (§5.8). | Reconstructing missing records by inference, or presenting the run as complete. |
| 8 | The process is killed or the host restarts mid-run | The run keeps its record and does not reach a terminal state. When that record is inspected, the run is reported as interrupted, not as completed (§5.9). | Marking the run complete, or treating the interrupted run as a valid comparison input. |
| 9 | The same execution request is submitted twice | The first run stays intact; the second is handled under the open duplicate rules without altering the first. | Creating two conflicting states for one declared request without marking the repetition. |
| 10 | A comparison attempt fails | Only that attempt is affected; diagnostic partial items stay inside it and are never a difference set; both runs are unchanged. | Changing a run, an outcome, or an investigation status because a comparison failed. |
| 11 | An evidence packet cannot be retrieved later | The outcome and its classification stay intact; the packet is reported as unavailable with its reference. | Reclassifying the outcome as unidentifiable, or deleting the item. |
| 12 | A retry is attempted without a declared context | The retry is refused or recorded as an undeclared attempt; no partial state is created. | Silently continuing into an existing run with an undeclared context. |

`[Verified Fact]` Scenario 8 aligns with [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1.1: a non-terminal run is refused as a comparison input, because its outcomes are still subject to change.

### 5.6 Recovery Limitations and Preservation of History

`[Project Decision]` Recovery is bounded. These limits are stated so no reader over-reads what a recovered system can prove.

| Limitation | Meaning | Consequence |
| :--- | :--- | :--- |
| **Unwritten work is not recoverable** | Work not durably written before the failure cannot be recovered from MIZAN. | The affected scope is reported as not processed, not as processed with no findings. |
| **A missing evidence packet is not re-derived** | MIZAN does not rebuild a packet from other records. | The packet reference is reported as unavailable ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4.4). |
| **A recorded result is never edited after the fact** | No recovery step changes a recorded outcome, condition, or evidence packet. A retry or resume that continues an existing run, if later approved, adds its own execution context and never rewrites what the run already recorded (`OQ-006`). | A corrected or repeated result requires a new run. |
| **Unconfirmed persistence stays unconfirmed** | A record whose write was not confirmed is never promoted to preserved. | The state is visible to the operator and to any later review. |
| **Recovery does not restore business context** | A recovered store does not recreate a rule version, snapshot, or decision that was never recorded. | The missing context is reported as a limitation, not assumed. |

`[Verified Fact]` **History preservation is unchanged by failure.** A failed, interrupted, or partial run keeps what it produced, with its limitations visible. Its identity, snapshot binding, rule binding, and recorded outcomes stay as observed. Later runs add new records and never rewrite them (`PR-058`, `PR-059`, `ADR-010` Proposed). Comparison of retained runs remains a separate operation that never writes back ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.5).

`[Open Question]` Whether and how a failed or interrupted operation is retried or resumed remains open (`OQ-006`). How long preserved records must be kept remains open (`OQ-025`, and no general retention duration exists). This document defines no retention period and no recovery procedure.

### 5.7 Expected Behavior After an Interrupted or Failed Operation

`[Proposed Decision]` After an interruption or failure, the system must answer five questions from its records alone, without operator guesswork:

| Question | Required Answer Source | If the Answer Is Not Available |
| :--- | :--- | :--- |
| What was attempted? | The run or comparison record, or the explicit statement that no record was created. | State that the attempt left no durable record. Do not invent an attempt record. |
| What was completed? | Recorded stage outcomes, boundary outcomes, and comparison items, each with its scope. | State that completion is unknown for that scope. |
| What was not completed? | Explicit incomplete, excluded, or unprocessed markers. | State that the scope is unverified; do not present it as empty or clean. |
| What is preserved and confirmed? | Preserved evidence references and confirmed writes. | Mark the persistence outcome unknown. |
| What may happen next? | The available, non-automatic options: a new declared run, or an explicit retry or resume request if that behavior is later approved. | State that the next step requires a Project Owner decision. |

`[Verified Fact]` A run that stopped before a terminal state is non-terminal. It is reported as interrupted, it is not a valid comparison input, and it is not counted as a completed result ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1.1). `Completed with Limitations` is a comparison state over terminal runs; it is not a run state and does not describe an interrupted run. Reporting a run as interrupted requires its record to be inspected (§5.9). Nothing here assumes that this happens automatically.

### 5.8 Failure Reporting When Persistence Is Unavailable

`[Proposed Decision]` Two forms of failure report exist, and they are not interchangeable. Only one of them is durable.

| Form | What It Is | Durable | What It Can Prove Later |
| :--- | :--- | :--- | :--- |
| **Durable failure record** | A record written to the MIZAN store, using the existing run, condition, and confirmation-state records. | Yes, once the write is confirmed. | That the failure occurred, and what was and was not written. |
| **Temporary diagnostic feedback** | Immediate feedback during the failed attempt, through the same path that reports other technical failures. | No. It can be lost when the process ends. | Only that a failure was reported at the time, to whoever saw it. |

`[Proposed Decision]` **When the store is unavailable, no durable failure record is claimed.** These consequences follow:

- The outcome states that the durable record could not be written.
- A failure is never described as `recorded`, `logged durably`, or `preserved` when the store that would hold it was unreachable.
- The run or comparison is not reported as failed-with-record, and it is not reported as successful. Its recorded state remains unconfirmed.
- What the operator saw is temporary feedback, not a record. It cannot later be cited as proof that a record exists.

`[Verified Fact]` The confirmation-state rule in [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §2 requires unknown persistence to stay marked unknown, and it forbids fabricating a write. It does not define how the failure itself is reported when no record can be written; that gap is what this section names.

`[Verified Fact]` This document adds no logging facility, queue, spool file, journal, or second store to capture failures. Failed work is reported with the behavior the existing design already defines, and no new persistence mechanism is proposed.

`[Proposed Decision]` **One invariant survives the limit.** A failure is never presented as a successful operation. If the durable record cannot be written, the attempt is not reported as complete and its results are not presented as confirmed. The gap stays visible; it is not filled with an assumed success.

`[Open Question]` How the operator learns of a failure when no durable record can be written, and whether the attempt can be confirmed later at all, depends on the interface and stays open (`OQ-006`).

`[Verified Fact]` The same limit applies when the unavailable store also holds audit records. The audit trail then has a gap at that point, and the gap is reported the same way: as feedback, not as a record ([audit-and-operational-traceability-design.md](./audit-and-operational-traceability-design.md) §5.9).

### 5.9 Identifying an Interrupted Run After a Crash or Host Restart

`[Proposed Decision]` Detection, recovery, and resumption are three separate acts. Detection establishes that a run never reached a terminal state. Recovery reports what was and was not durably written. Neither act continues the run or re-executes its logic.

| Question | Answer in this design |
| :--- | :--- |
| What makes a run look interrupted? | Its record exists and carries no terminal state. |
| Is detection automatic? | No. No startup check, watchdog, heartbeat, lease, or expiry rule is assumed or proposed. |
| Who establishes that the run is interrupted? | An operator, by inspecting the run record and answering the questions in §5.7. |
| What may be concluded? | That the run is non-terminal, that it is not a completed result, and that it is not a valid comparison input ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1.1). |
| What may not be concluded? | Which stage was executing, whether a specific write landed, or what the result would have been. |
| What follows? | One of the explicit options in §5.7. Retry, resume, and recovery stay non-automatic (§5.3). |

`[Open Question]` The detection mechanism is an implementation decision and remains open: a non-terminal run may be found by inspecting run records, by a check at tool start, or by an explicit operator query. This document fixes only the distinction, not the mechanism.

`[Verified Fact]` Non-terminal is a run state, not a result. A run that stopped partway keeps its identity, its snapshot and rule binding, and every record already written (§5.6). Establishing that it is interrupted does not rewrite those records, and it does not create a failure record that the unavailable store could not hold (§5.8).

---

## 6. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Reliability and Recovery | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-006` | Blocks the retry, resume, and recovery interface, and blocks duplicate-request handling and concurrency behavior. | Reliability objectives, isolation levels, failure behavior, recovery limits, and the retry/resume shape requirement. |
| `OQ-001` | Blocks request-identity and uniqueness formats for repeated requests. | The structural guarantees in §5.2 and the distinction among the five intents. |
| `OQ-025` | Blocks retention of investigation context and any retention duration. | Preservation of run history and evidence without a retention period. |
| `OQ-004` | Blocks final matching rules, and therefore which outcomes are determinable after a partial execution. | Preservation of whatever was evaluated, with explicit exclusion markers. |

`[Verified Fact]` `ADR-006` and `ADR-007` are **Accepted** on `2026-12-29`. `ADR-010` remains **Proposed**. This document does not change any ADR status.

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §5.1 Objectives and non-objectives | `PR-058`, `PR-062` | `BR-018`, `BR-020` | `CAP-037` | `ADR-002`, `ADR-010` (Proposed) |
| §5.2 Idempotency guarantees | `PR-056`, `PR-058` | `BR-018` | `CAP-036`, `CAP-037` | `ADR-006` (Accepted), `ADR-010` (Proposed) |
| §5.3 Retry, resume, recovery, reprocessing | `PR-057`, `PR-059` | `BR-018` | `CAP-035`, `CAP-038` | `OQ-006` open |
| §5.4 Partial execution and isolation | `PR-045`, `PR-064` | `BR-001`, `BR-015` | `CAP-024`, `CAP-032` | `ADR-008` (Proposed) |
| §5.5 Failure scenarios | `PR-044`, `PR-045`, `PR-067` | `BR-015`, `BR-022` | `CAP-024`, `CAP-028` | `ADR-008` (Proposed) |
| §5.6 Recovery limits and history | `PR-058`, `PR-059` | `BR-018` | `CAP-033`, `CAP-037` | `ADR-010` (Proposed); `OQ-025` |
| §5.7 Behavior after interruption | `PR-062`, `PR-067` | `BR-018`, `BR-022` | `CAP-029`, `CAP-039` | `ADR-010` (Proposed) |
| §5.8 Reporting when persistence is unavailable | `PR-044`, `PR-045` | `BR-015`, `BR-022` | `CAP-024` | `ADR-008` (Proposed) |
| §5.9 Identifying an interrupted run | `PR-057`, `PR-062` | `BR-018` | `CAP-035`, `CAP-038` | `ADR-010` (Proposed); `OQ-006` |

---

## 7. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [physical-database-design.md](../06-technical-design/physical-database-design.md)
- [api-and-cli-design.md](../06-technical-design/api-and-cli-design.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)

Architecture, data architecture, and domain:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

Peer in this folder:
- [audit-and-operational-traceability-design.md](./audit-and-operational-traceability-design.md)
- [security-design.md](./security-design.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. Qualified reliability objective 2 so a failure report is durable only where persistence is available, and added §5.8 to separate a durable failure record from temporary diagnostic feedback, to forbid claiming a durable record when the store was unreachable, and to add no new logging or persistence infrastructure. Added §5.9 to separate detecting an interrupted run from recovering or resuming it, to state that no detection mechanism is assumed or approved, and to keep the mechanism open. Aligned failure scenarios 6, 7, and 8 and the closing paragraph of §5.7 with both sections. Failure Scenario 1 in §5.5 now states that a durable failure record is written only where persistence is available, and that temporary diagnostic feedback per §5.8 applies otherwise. The principle that a failure is never presented as success is preserved. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Reliability and Recovery Design. Defines six reliability objectives and seven explicit non-objectives; separates structural idempotency guarantees from four unresolved choices; distinguishes repeat request, retry, resume, intentional reprocessing, and recovery; defines six failure-isolation levels and the unconfirmed-evidence-packet crossover; states twelve failure scenarios across ingestion, processing, matching, persistence, and comparison; states five recovery limitations and the behavior expected after an interruption. References the existing error-handling, persistence, execution, and comparison designs instead of repeating them. No Open Question, ADR status, or document status changed. |
| `2026-12-20` | `Approved` | Project Owner | Project Owner approval recorded for this document on `2026-12-20`. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. No technical content, requirement, decision, assumption, Open Question, or ADR status changed. The `[Proposed Decision]` entries remain proposed and are not approved by this act. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
