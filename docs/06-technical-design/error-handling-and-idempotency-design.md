# MIZAN — Error Handling and Idempotency Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Error Handling and Idempotency Design |
| **Document Path** | `docs/06-technical-design/error-handling-and-idempotency-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-19` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [ingestion-and-validation-design.md](./ingestion-and-validation-design.md), [reconciliation-execution-design.md](./reconciliation-execution-design.md), [persistence-and-run-management-design.md](./persistence-and-run-management-design.md), [api-and-cli-design.md](./api-and-cli-design.md) (`Approved`) |
| **Primary Upstream Sources** | Architecture, Data Architecture, Domain, Product, and Business documents listed in §8 |

This document is `Approved`. It defines conceptual error-handling, recovery, and idempotency principles, not implementation algorithms, retry schedules, error-code enumerations, or monitoring infrastructure. PostgreSQL persistence and explicit run identity with controlled reprocessing remain **Proposed** under `ADR-006` and `ADR-010`.

### 1.2 Purpose and Scope

`[Verified Fact]` This document defines how MIZAN handles technical errors, partial failures, retries, and idempotent execution while preserving source evidence and run history. It complements [ingestion-and-validation-design.md](./ingestion-and-validation-design.md) (which defines validation conditions), [reconciliation-execution-design.md](./reconciliation-execution-design.md) (stage and run behavior), [persistence-and-run-management-design.md](./persistence-and-run-management-design.md) (history and duplicate protection), and [api-and-cli-design.md](./api-and-cli-design.md) (feedback boundaries), without repeating their details.

`[Project Decision]` MIZAN is a local developer tool using synthetic CSV inputs, `EGP` only, and Online Card Payments only. It is read-only toward source systems and performs no financial actions. Technical errors and financial discrepancies remain separate; Conservative Matching remains mandatory.

`[Out of Scope]` Retry counts, backoff delays, automatic recovery policies, idempotency keys, unique-key strategies, transaction boundaries, concurrency mechanisms, error-code enumerations, monitoring or alerting infrastructure, API endpoints, CLI commands, and implementation algorithms.

---

## 2. Error Classification

`[Verified Fact]` File-level, record-level, canonicalization, execution, and persistence errors belong to the technical path. They are recorded as structured technical conditions or stage/run failures tied to their affected scope and preserved evidence. They never independently create financial discrepancy conditions or boundary dispositions. `Ambiguous Candidate` and `Unmatched / Exception` remain boundary outcomes, not technical failures.

| Error Class | Typical Scope | Evidence Retained | Not To Be Confused With |
| :--- | :--- | :--- | :--- |
| **File-level errors** | A supplied source file that is unreadable, structurally unusable, or inconsistent with declared input expectations where these exist. | Preserved original file content and context, file/snapshot reference, failure reason, and extraction result. May yield zero raw records; never treated as an empty valid file. | An empty valid file or a financial discrepancy. |
| **Record-level validation errors** | An extracted record that fails declared required-field, type, format, `EGP`, or structural checks. | Preserved raw record with original values and source location, validation result, reason, and file/snapshot reference. | Repair or deletion of the raw record, or a boundary disposition. |
| **Canonicalization errors** | A valid raw record that cannot be mapped, typed, or represented under the declared canonical contract version. | Raw record reference, declared mapping or contract context, failure reason, stage, and run context. | An invalid validation result or an invented canonical value. |
| **Execution failures** | A run or stage that cannot complete or partially completes. | Run identity, snapshot and rule version, stage and affected scope, reason, limitations, and any produced partial results. | A boundary exception, financial loss, or completed stage. |
| **Persistence failures** | An inability to durably record or retrieve evidence, derived records, outcomes, or run history. | Available failure context, affected operation scope, run and snapshot context where known, confirmed durable records, and explicit markers for records whose persistence outcome is unknown or unavailable. | Confirmed persistence, silent success, overwritten evidence, fabricated writes, or a financial outcome. |

`[Verified Fact]` Ordinary technical execution failures remain separate from comparison-based inconsistency findings. Comparison semantics, stable outcome identity, classification rules, and the reprocessing-inconsistency condition are defined in [run-comparison-design.md](./run-comparison-design.md). A reprocessing inconsistency is a comparison-scoped technical condition. It is not an execution failure, not a boundary disposition, and not a financial discrepancy.

`[Verified Fact]` For persistence failures, confirmed durable records must remain distinguishable from records whose persistence outcome is unknown. An output is not presented as preserved unless successful persistence is confirmed. Available failure context is retained with explicit confirmation state identifying what is confirmed, unavailable, or uncertain; uncertain persistence is never treated as success, and no successful writes or preserved outputs are fabricated.

`[Verified Fact]` Errors and affected-scope records remain traceable through preserved source evidence, run context, and technical conditions. Missing or failed items are represented explicitly rather than silently removed. No automatic retry, resume, recovery, or compensation path is established.

---

## 3. Failure Handling

`[Verified Fact]` Failure behavior follows the execution rules in [reconciliation-execution-design.md](./reconciliation-execution-design.md) §4 and the conceptual failure paths in [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §7.

| Situation | Required Behavior |
| :--- | :--- |
| **Stage fails** | Record explicit failure context and limitations. Dependent outputs for affected scope are not produced or presented as completed; unaffected inputs may still proceed where their dependencies exist. |
| **Stage partially succeeds** | Keep successful results with full provenance and record explicit technical conditions for failed or skipped items. Partial success is never reported as full success. |
| **Unaffected records or boundaries continue** | Technical failures do not automatically stop unrelated records, units, or boundaries. One boundary's technical limitation or exception does not alter another boundary's outcomes. |
| **Missing outputs** | Never fabricate records, substitute defaults, treat a failed stage as empty success, or derive boundary dispositions from a technical failure alone. |
| **Boundary exceptions present** | `Unmatched / Exception` and `Ambiguous Candidate` outcomes are normal boundary results, not failures; they do not trigger failure handling or alter other outcomes. |

`[Verified Fact]` Partial and failed results remain preserved with their limitations visible so later review and troubleshooting can distinguish what completed from what did not. Partial execution and unaffected scope remain explicitly distinguishable from failed, skipped, or unprocessed scope.

---

## 4. Retry and Recovery

`[Assumption]` Conceptual retry, resume, and recovery boundaries:

- **Preserve before retrying or resuming.** Previous partial results, technical processing conditions, failure context, and confirmed partial records remain preserved. A retry or resume must not silently overwrite or erase previous failure context or confirmed partial results.
- **Repeated request, retry, resume, and intentional new run are distinct concepts.** Repeating the same execution request is addressed as an idempotency concept in §5. Retrying a failed technical operation and resuming an interrupted operation are conceptually distinct from both repeated submission and intentional creation of a new reconciliation run.
- **Intentional new run.** Intentionally creating a new reconciliation run creates a distinct run with its own identity even when snapshot and rule version are unchanged; prior run history remains preserved. Comparing the two runs is a separate operation defined in [run-comparison-design.md](./run-comparison-design.md).
- **Retry or resume mechanism is undefined.** This document does not assume that a retry or resume either continues the same run or creates a new run. Any new state produced by a retry or resume must be identifiable with its execution context where available, and unavailable outputs remain explicitly marked unavailable rather than filled by guesswork.
- **Technical, not financial interpretation.** Retrying or resuming addresses a failed or interrupted technical operation under its declared context; it does not reclassify a failure as success or create a financial outcome.

`[Verified Fact]` No retry counts, delays, backoff schedules, automatic retry, resume, recovery, or compensation mechanisms, or recovery guarantees are approved or defined. Whether and how a failed or interrupted operation is retried or resumed remains unresolved under future design, subject to preserving history and evidence (`OQ-006`).

---

## 5. Idempotency and Duplicate Protection

`[Assumption]` Idempotency is an intended protection principle against unintended repeated effects from the same input or execution request, not an implemented or approved mechanism. Intentional reprocessing must remain possible as a new, recorded run.

| Encounter | Intended Behavior |
| :--- | :--- |
| **Same source file or snapshot content resubmitted** | Preserved source evidence and fixed snapshot membership remain unchanged; resubmission does not silently overwrite, repair, or duplicate preserved records within the same snapshot. Repeated rows inside supplied files remain preserved and surfaced as technical observations, not silently removed. |
| **Same execution request repeated** | Repeating an execution request must not silently create conflicting derived state or alter an existing run's snapshot, rule binding, or recorded outcomes. The final behavior for repeated requests remains unresolved. |
| **Intentional new run on the same snapshot and rules** | Explicitly creating a new reconciliation run creates a distinct run with its own identity and must not be suppressed merely because its snapshot and rule/configuration context match an earlier run. Prior run history and partial results remain preserved. Comparing the two runs is a separate, repeatedly safe operation ([run-comparison-design.md](./run-comparison-design.md) §3.5). |
| **Failed technical operation retried** | Retry preserves prior failure context and partial results; any new state produced is identifiable and does not silently overwrite prior records. Retry semantics and whether retry continues the same run or creates a new run remain undefined. |
| **Interrupted operation resumed** | Resume is conceptually distinct from repeating a request, retrying a failed operation, and intentional new run creation. Existing run history and partial results are not silently overwritten; resume semantics and whether resume continues the same run or creates a new run remain undefined. |

`[Open Question]` Exact identity conventions, idempotency keys, request-identity formats, duplicate-resolution behavior, and conflict handling remain open (`OQ-001`, `OQ-006`). No request IDs, idempotency keys, uniqueness constraints, duplicate-resolution rules, or concurrency mechanisms are defined here. The distinction between duplicate-request protection and intentional new runs is preserved without approving an implementation mechanism.

---

## 6. Observability and Error Feedback

`[Verified Fact]` Technical context for troubleshooting must make each error explainable without exposing it as a financial conclusion.

| Context Element | Purpose |
| :--- | :--- |
| **Run identity** | Associates the error with the run and its declared scope; where a failure precedes run creation, that is stated explicitly. |
| **Input snapshot and rule/configuration version** | Shows which preserved inputs and rule version were in effect, or that binding was not achieved. |
| **Processing stage** | Identifies whether the error occurred during input handling, preservation/extraction, validation, canonical processing, unit preparation, matching, outcome recording, or run completion. |
| **Affected file or record** | Identifies the scope of impact, with source location where available, and distinguishes file-level, record-level, or run-level effect. |
| **Failure reason and preserved evidence** | States what failed and links to confirmed preserved files, raw records, validation results, or derived records; marks persistence outcome unknown or unavailable where not confirmed. |
| **Limitations and partial scope** | Makes clear what was not processed, not evaluated, or not confirmed retained so results are not over-read. |

`[Verified Fact]` Technical diagnostics are directed to the Data Team and kept separate from Finance Operations' discrepancy reporting. Finance Operations-facing outputs may show limitations that affect confidence in results, but technical errors are never presented as financial discrepancies, losses, or boundary dispositions; financial conditions are never presented as technical defects. Feedback rules follow [api-and-cli-design.md](./api-and-cli-design.md) §5 without defining presentation formats or monitoring infrastructure.

---

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Error classification | `PR-044`, `PR-045`, `PR-054` | `BR-015`, `BR-021` | `CAP-024`, `CAP-032` | `ADR-008` (Proposed) |
| §3 Failure handling | `PR-006`, `PR-064`, `PR-067` | `BR-001`, `BR-022` | `CAP-024`, `CAP-032` | — |
| §4 Retry and recovery concepts | `PR-058` | `BR-018` | `CAP-037` | `OQ-006` open |
| §5 Idempotency and duplicate protection | `PR-056`, `PR-058` | `BR-018` | `CAP-036`, `CAP-037` | `ADR-010` (Proposed) |
| §6 Observability and error feedback | `PR-051`, `PR-067` | `BR-017`, `BR-022` | `CAP-029`, `CAP-032` | `ADR-009` (Proposed) |

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Error Handling and Idempotency | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-001` | Identifier and traceability conventions affect run, snapshot, record, outcome, and request identities. | Stable internal identities for runs and records without defining final formats or new prefixes. |
| `OQ-006` | Interaction surface affects how errors are surfaced, how repeated requests are submitted, and how retry, resume, or duplicate behavior is exposed. | Interface-neutral error context, audience separation, intended idempotency protection, and conceptual distinctions without approving retry, resume, or recovery mechanisms; no API, CLI, or UI behavior. |
| `OQ-025` | Retention of investigation status, notes, and review context remains open. | Preserve technical conditions, review records, and failure history in a distinguished form without retention periods or statuses. |
| `OQ-004` | Comparison-unit definitions, tolerances, and therefore the identity component list used by Run Comparison remain open. The comparison mechanism, its classifications, and the reprocessing-inconsistency condition are defined in [run-comparison-design.md](./run-comparison-design.md) §3.7. | Record comparison-scoped technical conditions with their declared identity definition; keep them distinct from execution failures, boundary dispositions, and financial conditions. |
| `OQ-003`, `OQ-005` | Source export structures and validation depth affect which file-level and record-level errors can be detected. | Record generic validation and extraction failures with source context; concrete rule sets remain provisional. |

`[Verified Fact]` `ADR-006` is **Accepted** on `2026-12-29`; `ADR-010` remains **Proposed**. What remains unresolved includes retry and resume policy, automatic retry, resume, or recovery mechanisms, idempotency keys, duplicate-resolution behavior, the Run Comparison identity component list, error-taxonomy enumerations, concurrency behavior, and interface presentation.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [run-comparison-design.md](./run-comparison-design.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [exception-and-investigation-design.md](./exception-and-investigation-design.md)
- [persistence-and-run-management-design.md](./persistence-and-run-management-design.md)
- [api-and-cli-design.md](./api-and-cli-design.md)

Architecture, data architecture, and domain:
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Error Handling and Idempotency Design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Aligned retry/resume/idempotency concepts with Persistence and Run Management by distinguishing repeated requests, intentional new runs, retries, and resumes without approving automatic mechanisms or run-continuation behavior; clarified idempotency as an intended protection principle and left repeated-request behavior unresolved; removed implication that automated reprocessing-inconsistency detection exists, keeping comparison semantics under `OQ-004`; clarified persistence-failure confirmation states and separation of technical failures from boundary outcomes and financial conditions. No Open Question, ADR status, or document status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Replaced the statement that reprocessing-inconsistency detection is not a supported capability with the defined comparison-scoped technical condition in `run-comparison-design.md`; narrowed the `OQ-004` effect to the identity component list and tolerances. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
