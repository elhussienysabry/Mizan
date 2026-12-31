# MIZAN — Persistence and Run Management Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Persistence and Run Management Design |
| **Document Path** | `docs/06-technical-design/persistence-and-run-management-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-31` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [physical-database-design.md](./physical-database-design.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [ingestion-and-validation-design.md](./ingestion-and-validation-design.md), [canonical-processing-design.md](./canonical-processing-design.md), [matching-engine-design.md](./matching-engine-design.md), [reconciliation-execution-design.md](./reconciliation-execution-design.md), [exception-and-investigation-design.md](./exception-and-investigation-design.md) (`Approved`) |
| **Primary Upstream Sources** | Data Architecture, Architecture, Domain, Product, and Business documents listed in §8 |

This document is `Approved`. It defines conceptual persistence responsibilities and run-management behavior, not physical tables, unique-key strategies, concurrency controls, or retention policy. PostgreSQL persistence and explicit run identity with controlled reprocessing remain **Proposed** under `ADR-006` and `ADR-010`.

### 1.2 Purpose and Scope

`[Verified Fact]` This document defines how MIZAN persists reconciliation data, preserves execution history, and manages run identity and reprocessing. It translates the persistence responsibilities in [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md) and the proposed structures in [physical-database-design.md](./physical-database-design.md) into run-management behavior, without repeating their entity, relationship, or lineage content.

`[Project Decision]` MIZAN is a local developer tool using synthetic CSV inputs, `EGP` only, and Online Card Payments only. Source evidence is immutable and read-only; MIZAN performs no source-system modifications or financial actions. Financial and technical outcomes remain separate.

`[Out of Scope]` Database tables, unique-key strategies, transaction boundaries, concurrency mechanisms, retention periods, cleanup or archival jobs, API endpoints, CLI commands, UI screens, scheduling infrastructure, and implementation algorithms.

---

## 2. Persistence Responsibilities

`[Verified Fact]` Persistence has two fundamental duties: keep original source evidence unchanged, and retain every MIZAN-derived result tied to the run and rule context that produced it.

| Stage | What Must Be Preserved | Evidence Classification |
| :--- | :--- | :--- |
| **Ingestion** | Supplied CSV files with exact original content, input snapshot context, extractable raw records with original values and source locations, and explicit file results for unreadable files. | Immutable source evidence; snapshot and registration context are declared input context. |
| **Validation** | File-level and record-level validation results, reasons, and released or not-released status. Invalid and rejected records remain preserved. | MIZAN-derived, run-scoped technical assessments. |
| **Canonical processing** | Canonical records, typed exact-decimal `EGP` amounts, applied contract version, and links to raw records and validation results. | MIZAN-derived representation of valid source facts. |
| **Matching and execution** | Eligible comparison units, boundary outcomes, supporting evidence packets, technical processing conditions, and financial discrepancy conditions. | MIZAN-derived analytical and assessment records, bound to the run. |
| **Investigation** | System-detected conditions and outcomes, plus any human review observations or decisions that are retained, distinguished from system results. | Mixed: derived evidence and human-recorded context; scope under `OQ-025`. |

`[Verified Fact]` Immutability is selective and explicit:

- **Immutable source evidence:** Supplied files, raw records, original values, source locations, and snapshot membership are preserved insert-once. No repair, replacement, overwrite, or deletion path is proposed.
- **MIZAN-derived records:** Validation results, canonical records, units, outcomes, conditions, and evidence packets are derived and linked to preserved evidence. They never overwrite source evidence. Results of a prior run are not silently altered by a later run; new interpretations are recorded under a new run.
- **Operational run context:** A run's lifecycle and completion or limitation context may be recorded as execution progresses, but its binding to one snapshot and one rule/configuration version and its recorded outcomes are not rewritten.

`[Verified Fact]` Historical results remain available because retained runs, outcomes, conditions, evidence packets, and any retained comparison context or structures remain addressable after later runs complete. History preservation is a design requirement, not an assertion of indefinite retention or a finalized retention policy. A failed or partial run also keeps what it produced, with its limitations visible rather than discarded.

---

## 3. Reconciliation Run Management

`[Verified Fact]` A reconciliation run is one execution of MIZAN against exactly one declared input snapshot and one declared rule/configuration version, within a declared scope and supplied period context. Multiple runs may reference the same snapshot and rule version.

| Run-Management Concept | Required Behavior |
| :--- | :--- |
| **Run identity** | Every execution receives a stable, unique run identity. The identity format remains open (`OQ-001`). |
| **Snapshot binding** | One run references one fixed input snapshot. Adding or changing files creates a new snapshot, and the run does not mix snapshots. |
| **Rule/configuration binding** | One run references one immutable rule/configuration version, including provisional labeling where applicable. Changing rules creates a new version and a new run. |
| **Scope and period context** | A run records its declared boundary scope and period context where supplied. Period context is recorded as supplied, not inferred (`OQ-023`). |
| **New run versus modification** | Continuing or re-evaluating under a different snapshot or rule version is a new run with a new identity. Modifying an existing run to change its binding or replace outcomes is not a supported behavior. |
| **Status separation** | Run status describes execution progress, completion, or failure. Stage processing outcomes and boundary dispositions are recorded separately and are never changed, masked, or replaced by run status. |

`[Verified Fact]` Reprocessing creates a new run. A prior run's identity, binding, stage outcomes, boundary dispositions, conditions, and evidence packets remain preserved. A historical result is never edited in place; if a reviewer needs to act on a different interpretation or input, that action produces a new run while preserving the prior run and its recorded results. Comparison between runs is a separate operation defined in [run-comparison-design.md](./run-comparison-design.md); this document supplies the preserved history it reads.

`[Project Decision]` Phase 8.13 (End-to-End Integration) is approved (`ADR-013`). Matching rule configuration versions are registered through `RegisterMatchingRuleVersionUseCase` onto the existing rule-configuration store. Repeated registration of the same label with the same definition reuses the stored version. A conflicting definition for the same label is rejected. Each matching run still binds one immutable rule version. Phase 8.13 introduces no new database relation and no migration.

`[Verified Fact]` `GetMatchingRunResultUseCase` reads existing matching, discrepancy, technical-processing, and exception stores. The matching repository adds read-only listing of comparison units and boundary outcomes. The query does not insert, update, or delete records.

---

## 4. Reprocessing and Reproducibility

`[Project Decision]` Controlled reprocessing means executing again under an explicitly declared context and recording the result as a new run rather than overwriting history.

**Reusing the same declared execution context.** A reproducible context requires the same preserved input snapshot, the same declared rule/configuration version, the declared boundary scope and supplied period context, and the same contract and schema versions applicable to the run. The preserved source evidence supplies the original values; rule and contract versions supply interpretation context. Missing context is recorded as a limitation rather than assumed.

**Reproducibility boundary.** Reusing the same declared input and rule context is distinct from reproducing the same execution behavior and outputs. Identical declared inputs do not by themselves guarantee deterministic outputs if implementation or execution dependencies change. Relevant execution context and versions should be preserved where available, but no execution-environment manifest or implementation-versioning mechanism is defined, and deterministic execution is not an approved guarantee.

**Comparing runs.** Historical runs and their recorded outcomes remain preserved. Run history preservation and run comparison are distinct responsibilities: this document retains runs, outcomes, bindings, and evidence, and it does not itself perform comparison. Comparison is a separate declared operation with its own semantics, identity rules, classifications, persistence, and verification scenarios, defined in [run-comparison-design.md](./run-comparison-design.md).

**Identical inputs and rules producing different results.** The comparison capability required by `PR-060`, `PR-061`, and `PR-068` reports a non-empty difference set between two runs under `Identical Condition` as a run-level technical processing condition, not a financial discrepancy. It does not replace either run's boundary dispositions and does not prove correctness or error in either run. The mechanism, its preconditions, and its identity rules are defined in [run-comparison-design.md](./run-comparison-design.md) §3.1–§3.5. What remains open under `OQ-004` is the identity component list and the tolerance effects, not the existence of the capability. Repeatability alone does not prove financial correctness, and an inconsistency does not establish a root cause.

`[Verified Fact]` Later runs may add evidence or change an interpretation only through a new declared snapshot or rule version. Reviews and follow-up investigations reference earlier results without overwriting them.

---

## 5. Idempotency and Duplicate Protection

`[Assumption]` Repeated encounter of the same input or execution request should not silently create conflicting or duplicated derived state or alter prior records.

| Situation | Intended Behavior |
| :--- | :--- |
| **Same snapshot or source content encountered again** | Preserved source evidence and snapshot membership remain unchanged; duplicate submission does not silently overwrite, repair, or re-register the same fixed snapshot contents. Repeated rows inside a supplied file remain preserved as source evidence and are surfaced as duplicate observations, not silently removed. |
| **Same execution request encountered again** | Repeated submission of the same execution request is conceptually distinct from intentionally creating a new run. Repeating an execution request should not silently alter an existing run's binding or recorded outcomes. Whether it resolves to the already-completed run, a clearly identified repeat, or requires an explicit new run is not finalized here. |
| **Intentional new reconciliation run** | A deliberate reprocessing creates a distinct run even when it uses the same snapshot and rule version. It is not suppressed as a duplicate; it is recorded as a new run, and prior run history and partial results remain preserved. Comparing the two runs is a separate operation ([run-comparison-design.md](./run-comparison-design.md)). |
| **Failed or partially completed execution retried** | Retrying a failed or partially completed execution is conceptually distinct from intentional new reprocessing. Existing partial results, prior technical conditions, and run history remain visible and are not silently overwritten. Whether retry occurs through a new run or an explicitly identified execution, and exact retry semantics, are not finalized here; no automatic retry mechanism is approved. |
| **Interrupted execution resumed** | Resuming an interrupted execution is conceptually distinct from retry and from creating an intentional new run. Any resumed work must preserve existing run history and partial results without silent overwrite. Resume semantics are not finalized here, and no automatic resume or recovery mechanism is approved. |

`[Verified Fact]` Idempotency and intentional reprocessing are different intents: idempotency protects against unintended duplication from repeated requests, while a new intentional run is a recorded execution that deliberately produces a new result set. Retry and resume semantics are also not finalized; no automatic retry, resume, or recovery mechanism is approved by this document. Exact idempotency keys, request-identity formats, conflict-resolution behavior, and concurrency mechanisms remain open (`OQ-006`; planned Error Handling and Idempotency Design). No key strategy is defined here.

---

## 6. History and Retention

**History-preservation principles:**

- Preserved source evidence, run records, derived outcomes, conditions, evidence packets, and any retained comparison context or structures remain available after subsequent runs.
- New runs, rule versions, or schema versions never rewrite earlier retained records to hide prior outcomes; schema evolution preserves retained history.
- Human review records reference underlying system results rather than replacing them, so both remain visible.
- Reports and any retained comparison context state the snapshot, rule version, limitations, and run context behind their results; retained history is not a correctness claim.

`[Open Question]` History preservation is a design requirement, not an assertion of indefinite retention or a finalized retention policy. Deletion, archival, cleanup, and retention periods remain unresolved under the relevant Open Questions, including investigation status and note retention under `OQ-025`. Source-evidence immutability is separate from retention duration: proposed MIZAN operations do not modify or delete source evidence, while how long data must remain retained is a governance decision. Retained run history and investigation-note retention are also distinct concerns. Any future retention decision must preserve source-evidence immutability and auditability of retained results; how that is achieved is left to a later decision.

---

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Persistence responsibilities | `PR-003`, `PR-005`, `PR-051` | `BR-002`, `BR-017` | `CAP-026`, `CAP-029` | `ADR-006` (Accepted), `ADR-009` (Proposed) |
| §3 Reconciliation run management | `PR-056`, `PR-057`, `PR-058`, `PR-062` | `BR-018` | `CAP-035`, `CAP-036`, `CAP-037` | `ADR-010` (Proposed) |
| §4 Reprocessing and reproducibility | `PR-057`, `PR-059` | `BR-018` | `CAP-035`, `CAP-038` | `ADR-010` (Proposed) |
| §5 Idempotency and duplicate protection | `PR-058` | `BR-015`, `BR-018` | `CAP-037` | `ADR-006` (Accepted) |
| §6 History and retention | `PR-058`, `PR-055` | `BR-018` | `CAP-033`, `CAP-037` | — (`OQ-025`) |
| Retained outcome data for KPI evaluation | `PR-069` | `BR-001` | `CAP-001`–`CAP-039` | `CN-03` |

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Persistence and Run Management | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-025` | Scope and retention of investigation status, notes, and related context remain open, as do deletion, archival, cleanup, and retention periods. | Preserve evidence packets, unresolved markers, human review records distinct from system results, and run history without assuming indefinite retention, a retention period, or a status model; keep run-history preservation distinct from investigation-note retention. |
| `OQ-023` | Period cutoff and in-flight treatment affect run scope and period context. | Record supplied period context and limitations without inferring cutoffs or eligibility. |
| `OQ-004` | Comparison-unit definitions, tolerances, and therefore the identity component list used by Run Comparison remain open. The comparison mechanism itself is defined in [run-comparison-design.md](./run-comparison-design.md) §3.7. | Preserve historical runs, outcomes, bindings, and evidence; provide the retained history that comparison reads; rely on a declared provisional identity definition. |
| `OQ-006` | Execution, interaction, presentation, and repeated-request handling surface remain open. | Interface-neutral run identity, conceptual distinctions among repeated requests, retry, resume, and intentional new runs, and history availability; no API, CLI, UI, automatic retry/resume/recovery mechanism, or request-identity format is defined. |
| `OQ-001` | Identifier conventions remain open. | Use internal run and record identities without defining global formats or new prefixes. |

`[Verified Fact]` `ADR-006` (PostgreSQL persistence) is **Accepted** on `2026-12-29`; `ADR-010` (explicit run identity and controlled reprocessing) remains **Proposed**. No run-state enumeration, transaction boundary, concurrency control, retention rule, idempotency key strategy, retry/resume policy, or approved comparison mechanism is invented here.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [run-comparison-design.md](./run-comparison-design.md)
- [physical-database-design.md](./physical-database-design.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [exception-and-investigation-design.md](./exception-and-investigation-design.md)

Data architecture, architecture, and domain:
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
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
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Persistence and Run Management Design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Clarified that run comparison classifications and reprocessing-inconsistency detection remain provisional under `OQ-004` and separate from run-history preservation; distinguished reusing declared input/rule context from guaranteeing deterministic outputs; clarified conceptual differences among repeated requests, intentional new runs, retry, and resume without approving automatic mechanisms; clarified history preservation versus retention duration and investigation-note retention without defining retention periods. No Open Question or status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Replaced the claim that run comparison is not a supported capability with the defined separation of responsibilities: this document retains history, and comparison is the separate operation specified in `run-comparison-design.md`. Narrowed the `OQ-004` effect to the identity component list and tolerances. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded Phase 8.13 rule-version registration, read-only result retrieval, and the absence of a Phase 8.13 migration. No run-identity rule, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Formal approval of Phase 8.13 and `ADR-013`. Confirmed reuse of existing persistence and no new schema. No Open Question changed. |
