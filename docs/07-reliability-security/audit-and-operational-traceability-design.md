# MIZAN — Audit and Operational Traceability Design

## 1. Purpose

This document defines what MIZAN must record about its own actions, so that a later reader can tell what was done, by which actor, to which resource, with what result. It answers five questions:

- Which actions and events need an audit record, and which do not.
- What an audit record must contain.
- How an audit record connects to runs, snapshots, source evidence, processing events, and investigation activity.
- How an audit record differs from a technical log, from lineage and provenance, and from financial evidence.
- Which integrity and access expectations apply, and which retention choices remain open.

This document does not repeat the lineage and provenance model in [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md), the investigation evidence model in [exception-and-investigation-design.md](../06-technical-design/exception-and-investigation-design.md), or the run-identity rules in [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md).

## 2. Scope

**In Scope:**

- The purpose and boundaries of audit in a Local Developer Tool.
- The actions and events that require an audit record.
- Audit record content: actor, action, timestamp, affected resource, and outcome where applicable.
- The correlation chain from a run to its snapshot, source evidence, processing events, and investigation activity.
- Separation among audit records, technical logs, lineage and provenance, and financial evidence.
- Immutability and integrity expectations.
- Retention and access considerations, stated without inventing a policy.

**Out of Scope:**

- Database tables, columns, indexes, triggers, and migrations.
- Log formats, log shipping, log rotation, and log infrastructure.
- Monitoring, alerting, and dashboards.
- A user directory, authentication mechanism, role model, or permission system.
- Retention periods, archival procedures, and deletion authority.
- Tamper-evident storage, cryptographic chaining, and external audit systems.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-28` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, no ADR, no assumption, and no Open Question inside it. The `[Proposed Decision]` entries remain proposed.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`, `PD-09`) with synthetic CSV inputs, `EGP` only, Online Card Payments only, and no write path to any source system (`ADR-003`, `ADR-004`). It has no user directory, no role model, and no permission system; enterprise user management and permissions are out of MVP scope (non-goal 12 in [product-requirements.md](../03-product/product-requirements.md) §7; `OQ-006`).

`[Verified Fact]` **No audit requirement exists in the source set.** The product documents record "security and access model (no source; future decision)" as an undefined quality gap ([product-requirements.md](../03-product/product-requirements.md) §6), and the persistence documents state that a general audit-log implementation is not defined ([persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md) §12). Nothing in this document is an approved requirement. It is a design proposal for a gap that the final Architecture Approval phase must close.

`[Verified Fact]` Lineage, provenance, and investigation evidence are already defined and are not replaced here. Lineage shows the path from source records to outcomes; provenance shows origin and context; an evidence packet explains one boundary outcome. Audit answers a different question: which actions were performed, by whom, and with what result.

`[Verified Fact]` **Label convention used here.** `[Project Decision]` marks a design requirement that this document derives from an already approved decision and that the Project Owner may review as part of this document. `[Proposed Decision]` marks a new decision that this document proposes and that is **not** approved. Neither label changes an existing decision, an ADR status, or an Open Question.

---

## 5. Main Content

### 5.1 Purpose and Boundaries of Audit

`[Proposed Decision]` MIZAN records an audit trail for one reason: to let a later reader reconstruct **who caused a change to MIZAN-derived state, when, on which resource, and with what result**, without relying on memory or on a technical log. Audit supports review, dispute handling, and reproduction of history.

`[Project Decision]` Audit is **not** any of the following, and must never be presented as any of them:

| Audit Is Not | Reason |
| :--- | :--- |
| A financial record or evidence packet | Source evidence is preserved separately and is the only defensible basis for a financial conclusion (`PD-11`, `BR-020`, `PR-047`). |
| A correctness claim about a run | A completed run and a clean audit trail do not prove reconciliation correctness (`BR-022`, `PR-070`). |
| A replacement for lineage or provenance | Lineage and provenance describe data flow and origin; audit describes actions ([data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md) §2.4). |
| A technical log | A log is for troubleshooting and may be truncated or dropped; an audit record is a retained result. |
| An approval or closure authority | No audit record grants approval authority or closes an investigation (`OQ-016`–`OQ-020`). |
| A source-system record | MIZAN writes nothing to a source system (`ADR-004`, `CN-06`). |

`[Proposed Decision]` **Boundary of audit coverage.** Audit covers actions that create or change MIZAN-derived state, and actions that grant access to sensitive records. It does not cover every internal computation, every file read, or every row processed. Auditing at that level would produce a volume that no local tool can review, and would duplicate what lineage already records.

### 5.2 Actions and Events That Need an Audit Record

`[Proposed Decision]` The events below require an audit record. The list is deliberately short, because each entry is a reviewable action rather than a processing artifact.

| # | Event | Why It Is Audited | Affected Resource |
| :---: | :--- | :--- | :--- |
| 1 | **Input submitted and snapshot registered** | Establishes which files entered MIZAN, when, and by whom. | Input snapshot, source files |
| 2 | **Run started** | Establishes that a declared run exists, under which snapshot and rule version. | Reconciliation run |
| 3 | **Run reached a terminal state** | Records completion, limitation, or failure, and the declared limitations. | Reconciliation run |
| 4 | **Run recorded as non-terminal or interrupted** | Records that a run which should have reached a terminal state did not, so the interruption is visible later without relying on someone's memory. | Reconciliation run |
| 5 | **Rule/configuration version registered or activated** | Rule changes alter outcomes, so the moment of change must be attributable. | Rule/configuration version |
| 6 | **Comparison requested or initiated** | Records that a comparison exists, its ordered pair, its scope, and its initiation origin. | Comparison record |
| 7 | **Comparison reached a terminal state or was refused** | Records the completion state, or the refusal and its reason. | Comparison record |
| 8 | **Retry, resume, or reprocessing requested** | Distinguishes deliberate repetition from an unnoticed repeat. | Run, or the declared attempt |
| 9 | **Human review observation recorded** | Distinguishes a human statement from a system result. | Investigation context |
| 10 | **Evidence packet or preserved evidence retrieved for review** | Records access to sensitive evidence where the interaction model supports it; the scope of access logging stays open. | Evidence packet, source file |
| 11 | **Record exported or handed to another audience** | Records that a result left MIZAN's boundary, where export exists. | Report or export artifact |
| 12 | **Retention or deletion action performed** | Any future removal must be attributable. No such action is approved today. | Any preserved or derived record |

`[Verified Fact]` **Status of events 1–9.** The *underlying operations* already exist in the project design: input registration, run start and completion, rule versions, comparisons, retries and reprocessing, and human review observations are defined elsewhere in the documentation set. The *obligation to create an audit record* for each of them is a proposal in this document. It is not an existing product or business requirement, and events 10–12 are proposals as well, with preconditions that stay open (`OQ-006`, `OQ-025`). Nothing here implies that any requirement already mandates a complete audit subsystem.

`[Proposed Decision]` **A recorded interruption is not a detected one.** Event 4 is written only if something writes it. Whether a run stopped partway is established by inspecting the run record, as described in [reliability-and-recovery-design.md](./reliability-and-recovery-design.md) §5.9. This document assumes no automatic crash detection, no startup scan, and no heartbeat. Where a run was never recorded as interrupted, the audit trail has a gap at that point, and §5.6 and §5.9 require the gap to be stated rather than filled.

`[Proposed Decision]` **What is not audited separately.** File reads during processing, row-level validation results, canonical record creation, matching steps, and comparison item creation are recorded as **processing results and conditions**, not as audit events. They remain traceable through lineage, run context, and evidence packets.

### 5.3 Audit Record Content

`[Proposed Decision]` Every audit record carries the six elements below. An element that cannot be established is recorded as explicitly unavailable, never guessed and never omitted silently.

| Element | Content | Note |
| :--- | :--- | :--- |
| **Actor** | The acting identity: a declared local operator identity where one exists, or the recorded execution context for an operation started without a named operator. | No user model exists. See the assumption below. |
| **Action** | One named action from §5.2, expressed as a verb and an object. | Free text alone is not enough; the action must be one of the declared events. |
| **Timestamp** | When the action occurred, recorded at the time of the action. No time is back-dated or supplied by a caller. | Time zone handling and precision are implementation detail, not defined here. |
| **Affected resource** | The reference of the affected record: snapshot, source file, run, comparison, rule version, evidence packet, or investigation context. | References use existing identities; no new identifier prefix is introduced. |
| **Outcome** | The result where the action has one: started, completed, completed with limitations, failed, interrupted, refused, accepted, or retrieved. | An audit record of a start is not a record of success. |
| **Reason or correlation** | The stated reason where one was supplied, and the correlation to the run, comparison, or attempt that the action belongs to. | A reason is never invented to make an entry look complete. |

`[Assumption]` **Actor identity is local and unverified.** MIZAN does not authenticate users. An audit record can state which declared operator identity was used for an action, or that no operator identity was recorded. It cannot prove that the person operating the machine was that person. If this assumption is wrong, audit becomes an identity claim that MIZAN cannot support, and the Project Owner must decide whether authentication is required before audit is relied on.

`[Proposed Decision]` **An audit record states its own limits.** Where the actor, the outcome, or the correlation could not be established, the record says so. An entry with an unknown actor is still useful; an entry with a fabricated actor is not.

### 5.4 Traceability Between Runs, Snapshots, Evidence, Processing, and Investigation

`[Verified Fact]` Audit records join the existing chain rather than duplicating it. Each row below states which existing reference carries the link.

| Link | Carried By | What It Proves |
| :--- | :--- | :--- |
| Audit record → run | Run identity on the audit record | Which run the action concerned. |
| Run → input snapshot | Run binding to exactly one snapshot (`PR-056`, `ADR-010` Proposed) | Which inputs were in force. |
| Run → rule/configuration version | Run binding to one immutable rule version | Which rules were applied. |
| Snapshot → source evidence | Preserved file and raw record membership ([canonical-data-model.md](../05-data-architecture/canonical-data-model.md) §5.2) | Which files and records entered MIZAN. |
| Processing event → outcome | Run stage outcomes, boundary outcomes, and conditions ([reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §6) | What each stage and boundary produced. |
| Outcome → evidence packet | Packet reference and evidence markers (`PR-047`, `PR-049`) | What supports the outcome, and what is missing. |
| Investigation activity → outcome | Review records referencing outcomes ([exception-and-investigation-design.md](../06-technical-design/exception-and-investigation-design.md) §6) | Who recorded an observation, and about what. |
| Comparison → both runs | Ordered baseline and target references ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.5.4) | Which two runs a comparison examined. |

`[Proposed Decision]` **Audit never becomes the only record of a fact.** If an audit record and a processing record disagree, the processing record and preserved evidence are authoritative, and the disagreement is surfaced for review. Audit does not overwrite, correct, or supersede a result.

### 5.5 Separation of Record Kinds

`[Verified Fact]` Four kinds of record coexist. They answer different questions and must stay distinguishable in storage, in review, and in reporting.

| Record Kind | Question It Answers | Owner or Source | Mutability | Retention Status |
| :--- | :--- | :--- | :--- | :--- |
| **Financial evidence** | What did the source systems actually state? | Preserved source files and raw records (`PD-11`, `BR-020`) | Immutable, insert-once | No deletion path proposed |
| **Lineage and provenance** | How did data move, and where did each derived item come from? | Runs, canonical records, units, outcomes with their `disposition_provenance`, packets ([data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md); `ADR-011`) | Derived, insert-once per run | Open (`OQ-025`) |
| **Audit record** | Who did what, when, to which resource, with what result? | This document (proposed) | Append-only | Open (see §5.7) |
| **Technical log** | What did the program do while it was running, for troubleshooting? | Implementation concern, not defined here | Rotatable, may be dropped | Not defined |

`[Proposed Decision]` **No record kind substitutes for another.** A missing technical log does not damage auditability, because audit records are retained results. A complete audit trail does not reconstruct a missing evidence packet. A dropped log line is not a lost financial fact.

`[Verified Fact]` A recorded `disposition_provenance` value is provenance, not an audit record. It states which code path produced the outcome. It does not state who acted, when, or with what result, and it never substitutes for an audit record of that action (`ADR-011`).

`[Verified Fact]` Technical diagnostics are directed to the Data Team and kept separate from Finance Operations reporting ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §6). An audit record is a retained result, not a diagnostic, and it uses references rather than copied source values.

### 5.6 Immutability and Integrity

`[Proposed Decision]` Audit records have these properties:

| Property | Requirement |
| :--- | :--- |
| **Append-only** | A record is written once and is never updated or deleted by MIZAN. |
| **Correction by addition** | A wrong entry is superseded by a new entry that references it; the earlier entry stays readable. |
| **No fabricated completion** | A record is written only when the action occurred. An action that failed before recording leaves no success entry. |
| **Explicit gaps** | An action that could not be recorded is reported as an unrecorded action, not silently skipped. That report is diagnostic feedback, not an audit record (§5.9). |
| **Ordering** | Records carry the time of the action, and they must also remain orderable when timestamps are insufficient: two records in the same clock interval, at the same precision, or across a clock change. |
| **Independence from processing** | An audit write failure does not rewrite a financial result, and a processing failure does not delete an audit record. The failure itself is reported (§5.9). |

`[Proposed Decision]` **The ordering requirement is stated without a mechanism.** Its purpose is ordering only: to let a later reader place two records in sequence when the recorded time cannot decide. This document does not prescribe how the order is assigned — not a sequence column, not a counter, not a transaction or locking strategy, not a database feature. Those choices are implementation decisions and stay open.

`[Verified Fact]` **Mutability describes MIZAN's behavior, not the resilience of the record.** `Insert-once` and `append-only` mean that MIZAN provides no update or delete path. They do not make a local record tamper-proof: a person with direct database or host access can alter it. The protection layers and this limit are described in [security-design.md](./security-design.md) §5.4. No cryptographic chaining or external witness is proposed here (§2).

`[Verified Fact]` These properties follow the same insert-once and history-preservation principles already required for source evidence and run records ([persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §2, §6). They do not weaken them and do not change any approved record.

`[Open Question]` Whether an audit record must be written **before** an action (so that a failed write blocks the action) or **after** it (so that a recorded action is completed) is unresolved. A pre-write blocks work when storage is unhealthy; a post-write can lose the record of an action that partially happened. See §5.8.

### 5.7 Retention and Access

`[Verified Fact]` This document defines no retention period, no archival rule, and no deletion authority. No approved retention policy exists, and retention of investigation context is open under `OQ-025`.

| Consideration | State of the Design |
| :--- | :--- |
| **Retention duration of audit records** | Open. No period is proposed. A duration would be a governance decision, not a design detail. |
| **Relationship to run-history retention** | Open. Audit retention and run-history retention are distinct concerns and may not need the same period. |
| **Deletion of audit records** | Not permitted by this design. Any future deletion requires an explicit decision and must remain attributable (event 12 in §5.2). |
| **Access to audit records** | The local operator can read them. Whether Finance Operations and the Data Team need different access is open, because no permission model exists (`OQ-006`). |
| **Access to source evidence through audit** | Audit records point to evidence; they do not copy financial values. Reading the evidence itself remains a separate, controlled act. |
| **Audit of access** | Whether reads must be audited at all is open (event 10 in §5.2). Auditing every read can be disproportionate for a local tool. |

`[Proposed Decision]` **Audit content is minimised.** An audit record holds references, action names, states, and reasons. It does not duplicate source amounts, customer-level values, or packet contents, because duplication creates a second copy of sensitive data with its own retention problem.

### 5.8 Unresolved Decisions

`[Open Question]` Four audit decisions cannot be made by a contributor. No identifier is assigned to them, because new identifiers are not created here. All four are recorded for Project Owner decision.

| Unresolved Decision | Requirement It Blocks | Available Options | What Can Proceed Without It |
| :--- | :--- | :--- | :--- |
| **Audit retention duration** | How long audit records are kept, and whether they outlive run history. | Keep with run history; keep longer; keep indefinitely while the tool is in use. | Recording audit events, with retention stated as open. |
| **Audit write ordering** | Whether a failed audit write blocks the action (§5.6, §5.9). | Write before the action; write after the action; write both and reconcile. | The record content, the event list, and the failure-reporting rules in §5.9. |
| **Access audit scope** | Whether reading evidence or outcomes is audited (§5.7). | Audit all reads; audit sensitive reads only; audit writes only. | The action-event list for changes to state. |
| **Actor identity requirement** | Whether an authenticated identity is needed before audit is relied on (§5.3). | Local declared identity only; OS-level identity; authenticated identity in a later phase. | All audit content except a verified actor claim. |

### 5.9 Audit-Write Failure Behavior

`[Proposed Decision]` Failing to create an audit record and reporting that failure are two different things. Only the first is an audit record.

| | Durable audit record | Diagnostic feedback about the failure |
| :--- | :--- | :--- |
| **What it is** | A written audit record for the action, with the content in §5.3. | Immediate feedback during the failed attempt, through the same path that reports other technical failures. |
| **Durable?** | Yes, once the write is confirmed. | No. It can be lost when the process ends. |
| **What it can prove** | That the action occurred, and what it was. | Only that the failure was reported at the time, to whoever saw it. It carries no audit standing. |

`[Proposed Decision]` **An unavailable audit store cannot record its own failure.** When the store that would hold audit records is unavailable, MIZAN creates no audit record of that unavailability and claims none. The failure is reported as diagnostic feedback, and the action is also reported as an unrecorded action. The trail has a gap at that point, and the gap is stated rather than filled.

`[Verified Fact]` This document adds no logging facility, queue, spool file, journal, or second store to capture audit-write failures. The reporting path is the behavior the existing error handling already defines ([error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md) §2–§3, §6).

`[Open Question]` Whether a failed audit write blocks the underlying action remains open (§5.8). Either choice is compatible with this section. What is not compatible is claiming that a failure was audited when no audit record could be written.

---

## 6. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Audit and Operational Traceability | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-006` | Blocks the interaction surface, and therefore how audit records are read and whether access is audited. | Event list, record content, and correlation chain. |
| `OQ-025` | Blocks retention of investigation context, and interacts with audit retention. | Audit of review actions without a retention period. |
| `OQ-001` | Blocks identifier conventions for references carried in an audit record. | Use of existing run, snapshot, and comparison references. |
| `OQ-016`–`OQ-020` | Block approval, closure, and escalation authority, which an audit record must never imply. | Recording that a human recorded an observation, without approval meaning. |

`[Verified Fact]` `ADR-009` (evidence and provenance as first-class concerns) and `ADR-010` (explicit run identity) remain **Proposed**. This document depends on both and approves neither.

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §5.1 Purpose and boundaries | `PR-070` | `BR-017`, `BR-022` | `CAP-032` | `ADR-009` (Proposed) |
| §5.2 Audited events | `PR-056`, `PR-058`, `PR-068` | `BR-018` | `CAP-036`, `CAP-037`, `CAP-039` | `ADR-010` (Proposed) |
| §5.3 Record content | `PR-047`, `PR-051` | `BR-017`, `BR-018` | `CAP-029` | `ADR-009` (Proposed) |
| §5.4 Traceability chain | `PR-048`, `PR-051` | `BR-002`, `BR-017` | `CAP-026`, `CAP-029` | `ADR-009` (Proposed) |
| §5.5 Record-kind separation | `PR-049`, `PR-054` | `BR-020`, `BR-021` | `CAP-032` | `ADR-008` (Proposed) |
| §5.6 Immutability and integrity | `PR-003`, `PR-058` | `BR-018`, `BR-020` | `CAP-026`, `CAP-037` | `ADR-004`, `ADR-010` (Proposed) |
| §5.7 Retention and access | `PR-055` | `BR-018`, `BR-019` | `CAP-033` | `OQ-025`, `OQ-006` open |
| §5.9 Audit-write failure behavior | `PR-044`, `PR-045` | `BR-015`, `BR-022` | `CAP-024` | `ADR-008` (Proposed) |

`[Verified Fact]` **Traceability gap, recorded not resolved.** No product requirement or business requirement states an audit obligation. The mappings above show the nearest related requirement, not an audit requirement. A future audit requirement — or an explicit decision that audit is not required — is a Project Owner action and would need a new identifier, which this document does not create.

---

## 7. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [exception-and-investigation-design.md](../06-technical-design/exception-and-investigation-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)
- [physical-database-design.md](../06-technical-design/physical-database-design.md)
- [api-and-cli-design.md](../06-technical-design/api-and-cli-design.md)

Architecture and data architecture:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

Peer in this folder:
- [reliability-and-recovery-design.md](./reliability-and-recovery-design.md)
- [security-design.md](./security-design.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. Added §5.9 to separate a failed durable audit record from diagnostic feedback about that failure, to state that an unavailable audit store cannot record its own failure, and to keep open whether an audit-write failure blocks the underlying action; no logging or second store introduced. Restated the ordering property as a requirement for ordering when timestamps are insufficient, with no sequence-generation mechanism, transaction strategy, or database implementation prescribed. Rewrote the status of audited events 1–9 to separate the existing operations from the proposed obligation to audit them. Aligned event 4 and the interruption wording with the Reliability and Recovery Design §5.9, and recorded that `insert-once` and `append-only` describe MIZAN's behavior rather than tamper-proofing. No new identifier, Open Question, or ADR change. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Audit and Operational Traceability Design. Defines audit purpose and six explicit non-purposes; lists twelve audited events and states which processing artifacts are not audited; defines six audit-record elements with explicit unavailability; maps the correlation chain to existing run, snapshot, outcome, packet, and comparison references; separates audit, technical log, lineage, and financial evidence; states six integrity properties; records four unresolved decisions without assigning identifiers. Records that no audit requirement exists in the source set. No Open Question, ADR status, or document status changed. |
| `2026-12-20` | `Approved` | Project Owner | Project Owner approval recorded for this document on `2026-12-20`. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. No technical content, requirement, decision, assumption, Open Question, or ADR status changed. The `[Proposed Decision]` entries remain proposed and are not approved by this act. |
| `2026-12-28` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded that outcome `disposition_provenance` is provenance and not an audit record, per `ADR-011`, in the §5 record-kind table and the following note. No requirement, event, integrity property, Open Question, or approval status changed. Project Owner re-review required. |
