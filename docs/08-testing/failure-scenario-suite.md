# MIZAN — Failure Scenario Suite

## 1. Purpose

This document lists the failure conditions MIZAN must handle, and what a reviewer must be able to observe for each one. It answers four questions:

- Which failure conditions are in scope for verification.
- What the system must do, and must not do, when each one occurs.
- What durable evidence exists when persistence works, and what feedback exists when it does not.
- Which design section each expected behavior comes from.

This document does not decide failure handling. The behavior is already defined in the technical design, the reliability and recovery design, the security design, and the audit design. This document collects those obligations into checkable scenarios.

## 2. Scope

**In Scope:**

- Failure conditions in file intake, partial ingestion and validation, persistence, interrupted processing, duplicate execution, incomplete boundary evaluation, invalid state transitions, security, and audit and traceability.
- Expected durable evidence, and expected diagnostic behavior when durable evidence cannot be written.
- References from each scenario to the design that governs it.

**Out of Scope:**

- Normal-path behavior, which belongs to [verification-case-catalogue.md](./verification-case-catalogue.md).
- Automatic retry, automatic resume, compensation, fallback, or recovery mechanisms. None is approved, and none is introduced here.
- Retry counts, delays, timeouts, and escalation policy.
- Failure-injection tooling, test code, and fixtures.
- Retention periods and deletion rules.
- Any claim that a scenario has been executed.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Failure Scenario Suite |
| **Document Path** | `docs/08-testing/failure-scenario-suite.md` |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-21` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, ADR, assumption, or Open Question inside it, and it asserts no executed test or benchmark.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`, `PD-09`). It runs on one host, with one local database and a local file store, and it has no availability, service-level, backup, or failover commitment ([reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.1).

`[Verified Fact]` Three behavior rules shape every scenario in this document:

1. A failure is reported, not absorbed. Where persistence is available the report is a durable record; where it is not, the report is temporary feedback and the missing record is stated ([reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.1 objective 2, §5.8).
2. A failure is never presented as a successful operation, and partial coverage is never presented as full coverage (§5.1 objective 2, §5.4).
3. An interrupted run is detected and reported, not recovered or resumed automatically. The detection mechanism stays open (§5.9).

`[Verified Fact]` **Labels used here.** `[Project Decision]` marks a requirement derived from an approved decision. `[Proposed Decision]` marks a proposal that is not approved. `FS-NN` is a document-local scenario label; it is not a `TC-NNN` identifier, and that convention is not adopted ([DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.6.2 item I-2).

---

## 5. Main Content

### 5.1 Scenario Fields

`[Project Decision]` Every scenario states the seven fields below.

| Field | Meaning | Rule |
| :--- | :--- | :--- |
| **Case** | Document-local label `FS-NN` | Stable within this document; never reused. |
| **Scenario description** | The situation in one line | States the condition, not the cause of the defect. |
| **Failure condition** | The exact condition that breaks the operation | One condition per scenario. |
| **Expected system behavior** | What MIZAN must do, and what it must never do | Includes a negative expectation where a false claim is the risk. |
| **Expected durable evidence, if persistence is available** | The record a reviewer can retrieve afterwards | States "not claimed" where the design does not require a record. |
| **Diagnostic behavior when durable evidence cannot be written** | The feedback the operator receives instead | Never a claim that a record exists. |
| **Reference** | The governing design section | An existing identifier or named section. |

`[Verified Fact]` Two fields are deliberately separate. A durable record and temporary diagnostic feedback answer different questions, and one is never described as the other. Where the audit obligation for an action is itself a proposal, the durable-evidence field says so.

### 5.2 Input File Failures

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-01` | The supplied CSV cannot be read | The file is truncated, binary, or otherwise unreadable | Explicit file-level failure; no raw records claimed valid; no snapshot membership claimed for that file; the input set is not presented as complete. Never treated as an empty valid file. | A file-level technical condition naming the file and the reason, where persistence is available | Feedback names the file and the reason, and states that no durable failure record was written | [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md) §4; `PR-002`, `PR-004` |
| `FS-02` | Structurally inconsistent file | The declared structure does not hold, for example a missing required column | Explicit structural failure naming the missing element; zero or partial records are counted, never implied complete. | A file-level technical condition with the structural reason | Feedback states the structural reason and the missing durable record | [security-design.md](../07-reliability-security/security-design.md) §5.3 row 4; `PR-002` |
| `FS-03` | The file contains no data rows | A header-only file | The empty input is reported as empty, not as a failure of processing and not as full coverage of a period. | The file record and the zero-record count | Feedback states the zero count and the missing durable record | `PR-004`, `PR-064` |
| `FS-04` | Crafted file name | A name containing path separators or traversal sequences | The name is rejected or stored as declared content; no filesystem path is followed; nothing is written outside the intended location. | A technical condition naming the rejected name | Feedback names the rejected name, without echoing a resolved path | [security-design.md](../07-reliability-security/security-design.md) §5.3 row 2 |
| `FS-05` | Ambiguous file structure | Encoding, delimiter, quoting, or line endings are ambiguous | The ambiguity is reported; no silent coercion that changes financial meaning. | A technical condition naming the ambiguity | Feedback states the ambiguity and the missing durable record | [security-design.md](../07-reliability-security/security-design.md) §5.3 rows 5 and 8 |

### 5.3 Partial Ingestion and Validation Failures

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-06` | Some rows are rejected | Record-level validation rejects one or more rows | Rejected rows stay preserved with original values and source locations; valid rows continue; rejections are counted and named. Never a silent drop. | Record-level technical conditions linked to the source locations, plus the accepted and rejected counts | Feedback names the rejected rows by reference and count, and states which records were not written | [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md) §4–§5; `PR-003`, `PR-044` |
| `FS-07` | A required value is absent | A field that the declared contract requires has no value | The value stays explicitly unavailable; no zero, empty string, or guess is substituted; the record's outcome states the gap. | The raw record and a record-level condition naming the unavailable field | Feedback names the field and the record reference, never a substituted value | `PR-005`, `PR-015`, invariant 1 |
| `FS-08` | Duplicate rows or duplicate events | Rows repeat, or one financial event appears twice | Both rows stay preserved as distinct raw records; any duplicate review condition is recorded under the declared rule; the duplication is not resolved by deletion. | A review condition or a recorded duplicate marker, where the declared rule applies | Feedback states that both rows were received and that the condition was not durably recorded | `PR-039`, `PR-040` |

### 5.4 Persistence Failures

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-09` | The store is unreachable at run start | No database connection | The run is not reported as started with a durable binding; the attempt is reported and the missing record is stated. | Not claimed for this attempt: no durable run binding can exist | Feedback states that the attempt failed and that no durable record of it was written | [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.5 row 6, §5.8 |
| `FS-10` | The store is lost mid-run | The connection fails during processing | Everything written before the failure stays; the run records incomplete coverage; outcomes with an unconfirmed packet are marked unconfirmed; the run does not reach a terminal success state. | Whatever was durably written before the failure, plus the incomplete-coverage record **only if** a later write succeeds. A later successful write is conditional, not expected, and not guaranteed. | Feedback states what was confirmed written and what is missing; the durable record is stated as missing, not assumed. No automatic reconnection, retry, or recovery is assumed. | reliability §5.5 row 7, §5.8 |
| `FS-11` | An evidence packet write is not confirmed | The packet write fails while the outcome write succeeds | The outcome is kept and marked as having an unconfirmed evidence packet; the packet reference is reported as unavailable. The outcome is not deleted to tidy the record. | The outcome record with its unconfirmed packet state | Feedback names the outcome and states that the packet is unconfirmed | [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §2; reliability §5.4 |
| `FS-12` | A preserved file cannot be retrieved later | The file store is unavailable during a read | The record that references the file stays intact; the file is reported as unavailable with its reference; no reconstruction, repair, or substitute file. | No new record is required; the existing reference and its state are retained | Feedback names the reference and states that the file is unavailable | `PR-049`, `PR-051`; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4.4 |

`[Verified Fact]` No scenario in this section assumes a retry, a spool, a queue, a second store, or a fallback path. None is approved.

### 5.5 Interrupted Processing

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-13` | The process is killed mid-boundary | The process stops without a shutdown path | The run keeps its record and does not reach a terminal success state; outcomes already written stay unchanged; units not evaluated receive no disposition. | The run record as written, with no terminal success status, and the outcomes written before the stop | Feedback after restart states that an interrupted run was found and that the run is not complete | reliability §5.5 row 8, §5.9 |
| `FS-14` | The host restarts mid-run | The machine stops during processing | The run keeps its record and does not reach a terminal success state; outcomes already written stay unchanged; units not evaluated receive no disposition. The run is reported as interrupted, not as completed. No automatic restart, resume, or continuation is assumed. | The run record and its written outcomes; no fabricated completion record | Feedback states the interruption; if the store is also unavailable, it states that no durable record could be written | reliability §5.9 |
| `FS-15` | An interrupted run is offered as a comparison input | A run with no terminal status | The comparison is refused with `Run Not Terminal`; no item is created; the refusal is never shown as "no differences". | Not claimed for this scenario | Feedback states the refusal and reason; it does not claim that a durable refusal record was written | [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1.1, §4.4 scenario 43 |

`[Verified Fact]` Detecting an interrupted run is not recovering it. No scenario here verifies a resume, a restart, or a repaired run.

### 5.6 Duplicate Execution and Idempotency

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-16` | The same execution request is submitted twice | A repeated submission of one declared request | The first run stays intact; the second submission is handled under the open duplicate rules without altering the first run. | The second attempt's own record, or the existing run reference, depending on the rule that remains open | Feedback states which run was affected and that the duplicate handling was not durably recorded | `PR-056`, `PR-057`; reliability §5.2 |
| `FS-17` | A retry arrives with no declared execution context | A retry that names no run or context | The retry is refused or recorded as an undeclared attempt; no partial state is created inside an existing run. | The refusal or the undeclared-attempt record | Feedback states the refusal and that no durable record was written | reliability §5.3, §5.5 row 12 |
| `FS-18` | A repeated request arrives with a changed declared context | Same request intent, different snapshot or rule version | A new declared run is created, not a continuation; earlier records stay unchanged. No automatic retry, resume, or recovery is assumed. | A new run record with its own snapshot and rule bindings | If persistence of the new run fails, feedback states that the new run was not durably created and that no new run record exists. This is a persistence failure for the new run, not a refusal of the changed declared context. | `PR-059`, `PR-058` |

### 5.7 Incomplete Boundary Evaluation

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-19` | A boundary cannot be evaluated | A dependency of one boundary failed | That boundary records a technical condition; other boundaries keep their outcomes; the affected units receive no disposition. Never `Unmatched / Exception` because evaluation did not happen. | A boundary-scoped technical condition naming the boundary and reason | Feedback names the boundary and states that the condition was not durably recorded | `PR-021`, `PR-062`; [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §4 |
| `FS-20` | Evaluation stops early | An early stop during boundary processing | The run records incomplete coverage; evaluated units keep their dispositions; unevaluated units have none; the counts state the gap. | The run's coverage record and the conditions for the stopped boundary | Feedback states the stopped scope and the missing record | `PR-064`, `PR-067` |
| `FS-21` | A unit is prepared but never evaluated | The unit exists with no evaluation result | No disposition is recorded; a missing outcome is never read as `Unmatched / Exception`; any report derived from it states the unit as not evaluated. | A recorded non-evaluated state, or an explicit coverage statement | Feedback states the unit count that was not evaluated | invariant 11; reliability §5.4 |

### 5.8 Invalid State Transitions

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-22` | A file is added to an existing snapshot | A request to extend a fixed input set | The request is refused; a new snapshot is required to include the file. No member is added to the existing set. | Not claimed for this scenario | Feedback states the refusal and that a new snapshot is required; it does not claim that a durable refusal record was written | `PR-056`; [canonical-data-model.md](../05-data-architecture/canonical-data-model.md) §5.2 |
| `FS-23` | A run is started with no declared rule version | An incomplete run declaration | The run is refused; no run identity is allocated; no partial binding is recorded. | Not claimed for this scenario | Feedback names the missing declaration and states the refusal; it does not claim that a durable refusal record was written | `PR-056`; [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §3 |
| `FS-24` | A preserved record is updated or deleted | An attempt through a normal application capability | The attempt is refused; no update or delete path exists; history is unchanged. | Not required: nothing is written | Feedback states that the operation does not exist, not that it failed | invariant 2; [security-design.md](../07-reliability-security/security-design.md) §5.4 |
| `FS-25` | A comparison is requested across differing identity definitions | Two runs declare different identity definition references | The comparison is refused as `Not Comparable` with `Identity Definition Mismatch`; no items; never shown as zero differences. | Not claimed for this scenario | Feedback states the refusal and reason; it does not claim that a durable refusal record was written | run-comparison §3.1.1 precondition 4, §4.2 scenario 18 |

### 5.9 Security Failure Conditions

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-26` | A required secret is missing | No credential or configuration value is available | The operation fails closed and explicitly; no default credential and no insecure connection is used. | A technical condition naming the missing configuration item, never its value | Feedback names the missing item by reference only | [security-design.md](../07-reliability-security/security-design.md) §5.5 rule 5 |
| `FS-27` | Input content attempts to inject | A cell or field contains a command, query, or template expression | The value is treated as data; nothing is executed; no record field reaches an interpreter, shell, template engine, or query builder as code. | The preserved record and, where rendering is attempted, a neutralized value | Feedback reports the rejection or neutralization without executing content | security §5.3 rows 1 and 6 |
| `FS-28` | Feedback would expose a value | A failure message would include a secret or a raw source value | The message carries a reference, a field name, or a location instead; the value is not included. | The technical condition with references only | Feedback names the record or configuration item, never the value | security §5.5 rule 4, §5.6 |
| `FS-29` | Local data is changed outside the application | Direct database or host access by an administrator | No tamper-proofing, tamper-evidence, or general detection of the change is claimed. Local records are not tamper-proof. A record that appears changed must not be silently rebuilt or reused. | No tamper-evidence record is claimed; the change is a documented limitation. Any inconsistency that a later operation notices is reported by that operation, not by a monitoring capability. | Feedback reports an inconsistency only where an operation actually compares what it reads with the recorded context; it never claims to have detected a modification in general | security §5.4; run-comparison §3.5.4 `Comparison Context Changed` |

`[Verified Fact]` `FS-29` verifies the stated limitation, not a protection. No checksum chain, witness, or external store is proposed. Two things stay separate: the documented limit that local data is not tamper-proof, and the specific inconsistency a later operation may actually notice. A later operation that rereads a record and finds different content reports that one mismatch and refuses to reuse the content. This is not detection of direct database or host modification in general, and the absence of a reported mismatch proves nothing.

### 5.10 Audit and Operational Traceability Limitations

| Case | Scenario description | Failure condition | Expected system behavior | Expected durable evidence, if persistence is available | Diagnostic behavior when durable evidence cannot be written | Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FS-30` | A required audit record cannot be written | The audit write fails during the audited action | The failure to record is reported; an audit record cannot record its own failure. Whether the failure blocks the underlying action stays open. | Only what the approved persistence boundaries actually record for the action. No separate audit store is assumed, and no audit record is claimed when the write failed. | Feedback states that the audit record was not written; it does not imply that the action was audited, and it does not imply that it was unaudited | [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) §5.9 |
| `FS-31` | A failure leaves no audit trail | A failure occurred and no audit record exists | The absence is stated where it is known; no reconstructed audit record is written, and no claim is made that the event was recorded. | Not claimed: no audit record exists to inspect | Feedback states the gap explicitly | audit §5.6, §5.9 |
| `FS-32` | An audit record references evidence that is gone | The referenced evidence packet cannot be retrieved | The audit record and its reference stay intact; the evidence is reported as unavailable; no replacement reference is invented. | The audit record with its retained reference | Feedback names the unavailable reference | audit §5.4, §5.7 |

`[Verified Fact]` **No separate audit store is assumed.** The audit design defines audit records as a record kind, and it leaves the storage arrangement, the failure behavior, and the retention policy open ([audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) §5.6–§5.9). These three scenarios therefore say "the audit write failed" and not "the audit database is down". They assume no second store, no log spool, and no queue.

### 5.11 Prohibited Behavior in Every Scenario

`[Verified Fact]` These behaviors are forbidden in all 32 scenarios. A verification pass that observes any of them is a failure of that scenario.

| Forbidden behavior | Why |
| :--- | :--- |
| Presenting a failed, partial, or unevaluated result as a successful or complete result | Turns a technical failure into an implied financial conclusion |
| Claiming a durable record exists when no write was confirmed | Fabricates evidence |
| Presenting diagnostic feedback as an audit or failure record | Blurs two different record kinds |
| Retrying, resuming, or recovering automatically | No such mechanism is approved |
| Reconstructing a missing record by inference | Invents evidence |
| Treating a missing disposition as `Unmatched / Exception` | Fabricates a financial outcome |
| Deleting or repairing preserved evidence to tidy the state | Destroys the evidence the review depends on |
| Raising a financial discrepancy because a technical failure occurred | Conflates two conditions |

---

## 6. Assumptions and Open Questions

- `[Assumption]` Every scenario can be triggered through declared inputs, a storage condition, or a process stop, without new components.
- `[Assumption]` A "durable evidence" column can be checked by reading records; it never requires a report to be produced by the failure path itself.
- `[Open Question]` Repeated-request handling stays open. `FS-16` verifies non-alteration of the first run only, not which duplicate shape occurs.
- `[Open Question][OQ-005]` Dataset shapes stay open. No scenario fixes an input dataset.
- `[Open Question]` Whether an audit-write failure blocks the underlying action remains open ([audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md) §5.9). `FS-30` verifies reporting only.
- `[Open Question]` The interrupted-run detection mechanism remains open ([reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md) §5.9). `FS-13` and `FS-14` verify the reported state, not the detection method.
- `[Open Question][OQ-004]` Matching rules stay open. No scenario asserts an expected disposition for a rule-dependent case.

### 6.1 Upstream Traceability

No new identifier is introduced.

| This Document | Product Requirement | Business Requirement | Decision |
| :--- | :--- | :--- | :--- |
| §5.2 Input file failures | `PR-001`, `PR-002`, `PR-004` | `BR-001` | `ADR-004` (Recorded) |
| §5.3 Partial ingestion and validation | `PR-003`, `PR-005`, `PR-039`, `PR-044` | `BR-015` | `ADR-004` (Recorded) |
| §5.4 Persistence failures | `PR-049`, `PR-051`, `PR-064` | `BR-002` | — |
| §5.5 Interrupted processing | `PR-062`, `PR-058` | `BR-018` | `ADR-010` (Proposed) |
| §5.6 Duplicate execution and idempotency | `PR-056`, `PR-057`, `PR-059` | `BR-018` | `ADR-006` (Accepted) |
| §5.7 Incomplete boundary evaluation | `PR-021`, `PR-062`, `PR-067` | `BR-001` | — |
| §5.8 Invalid state transitions | `PR-006`, `PR-056`, `PR-060` | `BR-013` | `ADR-005` (Recorded) |
| §5.9 Security failure conditions | `PR-006`, `PR-029` | `BR-003`, `BR-020` | `ADR-003`, `ADR-004` (Recorded) |
| §5.10 Audit and traceability limitations | `PR-007`, `PR-048` | `BR-017` | — |

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [verification-case-catalogue.md](./verification-case-catalogue.md)
- [property-based-testing-design.md](./property-based-testing-design.md)
- [benchmark-design.md](./benchmark-design.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md)
- [reliability-and-recovery-design.md](../07-reliability-security/reliability-and-recovery-design.md)
- [audit-and-operational-traceability-design.md](../07-reliability-security/audit-and-operational-traceability-design.md)
- [security-design.md](../07-reliability-security/security-design.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9
- [product-requirements.md](../03-product/product-requirements.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. `FS-10` now states that a later successful write after a mid-run store loss is conditional and not guaranteed, and that no automatic reconnection, retry, or recovery is assumed. `FS-29` separates the documented limit that local data is not tamper-proof from the specific inconsistency a later operation may actually notice, and states that no general detection of direct database or host modification is claimed. `FS-30` no longer implies a separate audit store; it refers to a failed audit write under the approved persistence boundaries, and a new note records that the storage arrangement, the blocking question, and retention stay open. No scenario added, no identifier changed, no approval state changed. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Failure Scenario Suite. Defines seven fields per scenario, keeps durable evidence separate from diagnostic feedback, and adds 32 document-local `FS-NN` scenarios across input files, partial ingestion and validation, persistence, interrupted processing, duplicate execution, incomplete boundary evaluation, invalid state transitions, security, and audit and traceability. Adds a prohibited-behavior list applied to every scenario. Assumes no automatic retry, resume, recovery, or fallback, and keeps the interrupted-run detection mechanism and the audit-write blocking question open. No new identifier, Open Question, ADR status, or approval state changed. |
| `2026-12-21` | `Approved` | Project Owner | Project Owner approval recorded. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. No scenario, identifier, decision, assumption, or Open Question changed, and no `[Proposed Decision]` was approved by this act. No test was executed. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 remediation. `FS-15`, `FS-22`, `FS-23`, and `FS-25` no longer claim a durable refusal record, and their diagnostic-feedback cells state that no such record is claimed. `FS-14` now states its expected behavior in full instead of referring to `FS-13`. Removed the incorrect `OQ-006` reference from `FS-16` and its §6 note without substituting another Open Question. No scenario added, no identifier changed, no approval state changed, and no test was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Phase 08 final review remediation. Clarified `FS-18` diagnostic behavior: the normal changed-context path creates a new declared run; if persistence of that run fails, feedback states that the new run was not durably created and that no new run record exists, without describing the changed-context path itself as a refusal. Reaffirmed that no automatic retry, resume, or recovery is assumed. No identifier or approval metadata changed, and no test was executed. Project Owner re-review is required. |
| `2026-12-21` | `Approved` | Documentation / Coding Agent | Records the Project Owner's folder-level approval of the complete `08-testing/` folder, given on `2026-12-21`, as the reason the earlier remediation rows no longer carry a pending-re-review qualifier. Author corrected: this row was written by the Documentation / Coding Agent and was previously signed `Project Owner`. It records a folder-level approval. It is not an individual Project Owner approval of this document's current revision, and no revision of this document is approved by it. No scenario, identifier, decision, assumption, or Open Question changed, and no test or benchmark was executed. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
