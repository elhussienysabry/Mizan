# MIZAN Documentation Index

## 1. Purpose

This document is the central navigation hub for the **MIZAN** documentation workspace. It states the approved folder structure, the responsibility of each folder, the mapping between folders and the seven project phases, the actual status of every document that exists, and the dependencies between documentation areas.

It answers five questions for a new contributor:

- Where does a document of this kind belong?
- Which folder is authoritative for a topic?
- What already exists, and what is still planned?
- Which documents are approved, which await review, and which contain proposed decisions?
- Which area must be read before which?

This index organizes documentation. It does not approve anything. The Project Owner remains the only approval authority.

## 2. Scope

**In Scope:**

- The purpose of MIZAN documentation and of this index.
- The approved ten-folder structure under `docs/`, and the responsibility of each folder.
- The mapping between the ten folders and the seven project phases.
- The actual documentation status, derived from the files on disk.
- Navigation to every document that exists.
- Dependencies between documentation areas, and the planned-versus-completed view.
- The distinction between approved documents, documents awaiting review, and proposed decisions.

**Out of Scope:**

- Authoring domain content (business, domain, product, architecture, data architecture, technical design, reliability, security).
- Application implementation, PostgreSQL schemas, FastAPI endpoints, Typer commands, Docker configuration, and synthetic datasets.
- Creating, moving, renaming, or deleting directories and documents.
- Granting approval, changing an ADR status, or resolving an Open Question.
- Deciding the canonical file path of a document (`OQ-027`).

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-21` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

> `[Verified Fact]` **Revision reviewed and approved.** This index is `Approved`, and it was revised after approval on `2026-12-19`, twice on `2026-12-20`, and on `2026-12-21`. The first `2026-12-20` revision records the approved ten-folder structure, the phase mapping, and the actual folder contents. The second `2026-12-20` revision records the Coding Agent final review of the three `07-reliability-security/` documents. The `2026-12-21` revisions record the approved `08-testing/` documents (§5.D.8), the Project Owner approval of the three `07-reliability-security/` documents (§5.D.7), the corrected benchmark-design ownership, and this index revision. The Project Owner reviewed and approved this index revision on `2026-12-21` (§8). The revisions change navigation and status reporting only, apart from the document approvals the Project Owner gave. They change no project decision, no requirement, no ADR status, no Open Question status, and no other document state.

## 4. Context

`[Verified Fact]` MIZAN is a documentation-first **Financial Reconciliation & Investigation Engine** built around the fictional **Northstar Commerce** case study. No application code, production infrastructure, or measured result exists. All inputs are synthetic (`PD-08`, `CN-03`).

`[Verified Fact]` **Approved structure and actual tree agree.** On `2026-12-21` the workspace contains **ten documentation folders** and **50 Markdown files**: 48 documents inside the folders, plus this index and the Documentation Standards. The two folders that carry no document are empty and planned, not missing.

| # | Folder | Documents | State |
| :---: | :--- | :---: | :--- |
| 1 | `01-business/` | 8 | Populated |
| 2 | `02-domain/` | 4 | Populated |
| 3 | `03-product/` | 4 | Populated |
| 4 | `04-architecture/` | 5 | Populated |
| 5 | `05-data-architecture/` | 5 | Populated |
| 6 | `06-technical-design/` | 14 | Populated |
| 7 | `07-reliability-security/` | 3 | Populated, approved |
| 8 | `08-testing/` | 5 | Populated, approved |
| 9 | `09-decisions/` | 0 | **Empty — planned** |
| 10 | `10-delivery/` | 0 | **Empty — planned** |

`[Verified Fact]` **The earlier legacy directory no longer exists.** The workspace previously contained an empty `05-technical-design/` directory and an empty `06-reliability-security/` directory. Neither is present in the tree today. `06-technical-design/` is the actual and approved Technical Design directory, and reliability and security now live in `07-reliability-security/`. No directory was renamed, moved, or deleted by this revision.

All documentation in this workspace follows the governance, epistemic classification, traceability, and approval rules in [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md).

---

## 5. Main Content

### A. Project Overview

- **What MIZAN Is:** `[Project Decision]` MIZAN is a proposed, documentation-first **Financial Reconciliation & Investigation Engine** created around a fictional mid-sized Egyptian B2C e-commerce enterprise case study named **Northstar Commerce**.
- **Intended Purpose & Problem Framing:**
  - `[Project Decision]` **Intended Purpose:** MIZAN is intended to reconcile financial records across independent business systems—initially scoped around the business workflow **Orders → Payments → Gateway Settlements → Bank Transactions**—and help Finance Operations investigate unmatched or inconsistent transactions.
  - `[Assumption]` **Scenario Problem Premise:** The specific operational reconciliation problems within the fictional **Northstar Commerce** scenario are designed scenario material (`BP-001`–`BP-017`). They are not verified incidents.
  - `[Open Question]` **Severity, Frequency & Impact:** The actual frequency, severity, financial impact, and operational consequences of reconciliation discrepancies remain open (`OQ-007`, `OQ-013`).
- **Intended Users:**
  - **Primary User:** `[Project Decision]` **Finance Operations** (the primary business user group intended to investigate unmatched or inconsistent transactions; how Finance Operations will interact with MIZAN remains open under `OQ-006`).
  - **Secondary Technical Users:** `[Project Decision]` **Data Engineers and Data Teams** (the secondary technical user group for pipeline operations, data integration, and technical validation).
- **Current Project Phase:** `[Verified Fact]` **Documentation and Discovery Phase** as recorded in `PD-01` and `CN-11`. No application code or production infrastructure has been built.

#### Business Discovery Integrity Notice

> `[Verified Fact]` **Case-Study Scope & Discovery Status:**
> - **Northstar Commerce** is a fictional case study.
> - Its operational processes and financial problems are designed scenario material, documented in `01-business/` and `02-domain/`.
> - No stakeholder interviews or actual business discovery evidence have been collected.
> - Business documents distinguish designed scenario assumptions from verified external research, and do not invent interview findings or quantitative business metrics.

---

### B. Approved Documentation Structure

`[Project Decision]` The approved structure contains these ten folders. A document belongs to exactly one folder, and the Technical Design folder is `06-technical-design/`.

```text
docs/
├── 01-business/
├── 02-domain/
├── 03-product/
├── 04-architecture/
├── 05-data-architecture/
├── 06-technical-design/
├── 07-reliability-security/
├── 08-testing/
├── 09-decisions/
└── 10-delivery/
```

#### B.1 Folder Responsibilities

| # | Folder | Owns | Does Not Own |
| :---: | :--- | :--- | :--- |
| 1 | `01-business/` | Case-study context, stakeholders, current-state workflow, business problems (`BP-NNN`), goals and KPIs, business requirements (`BR-NNN`), and the central decision, assumption, constraint, and Open Question registers. | Domain definitions, product requirements, architecture, technical design. |
| 2 | `02-domain/` | Canonical domain language, conceptual reconciliation entities, Conservative Matching semantics, discrepancy and exception taxonomy, domain invariants. | Business justification, requirement identifiers, implementation structure. |
| 3 | `03-product/` | Product vision and principles, MVP scope and capabilities (`CAP-NNN`), product requirements (`PR-NNN`), personas and journeys, non-goals. | Solution architecture, physical data design, test cases. |
| 4 | `04-architecture/` | Modular Monolith architecture, components, data flow, system context and boundaries, and the Architecture Decision Records (`ADR-NNN`). | Detailed technical contracts, physical database structure, reliability and security design. |
| 5 | `05-data-architecture/` | Conceptual data layers, canonical data model including the input snapshot, source ingestion model, persistence and storage responsibilities, lineage and provenance. | Table-level design, SQL, retention periods. |
| 6 | `06-technical-design/` | Implementation-ready technical design: physical database, contracts, ingestion, canonical processing, matching, execution, exceptions, persistence and run management, run comparison, interfaces, error handling, testing strategy, synthetic data generation. | Business rationale, domain semantics, approved reliability and security policy. |
| 7 | `07-reliability-security/` | Production-readiness design: reliability objectives, recovery limits, failure isolation, audit and operational traceability, security objectives and boundaries. | Repeating technical design; benchmark design, which `08-testing/` owns; retry, timeout, and retention values that remain undecided. |
| 8 | `08-testing/` | Verification case catalogue, failure-scenario suite, property-based testing design, benchmark design, and the reserved test evidence location. | Verification strategy itself, which is owned by `06-technical-design/testing-strategy-and-technical-verification.md`. |
| 9 | `09-decisions/` | Planned: architecture review records, requirements traceability review, risk assessment, and ADR approval records. | The ADR content itself, which currently lives in `04-architecture/architecture-decisions.md`. |
| 10 | `10-delivery/` | Planned: implementation readiness, delivery sequencing, and handover material. | Requirements, design, or approval status. |

`[Verified Fact]` **Benchmark design has one home.** `benchmark-design.md` is owned by `08-testing/`, and `07-reliability-security/` no longer lists benchmarking as planned work. The word "benchmarking" in the phase-6 content list means the Phase 6 area as a whole, not a second document. No file was moved or renamed.

`[Verified Fact]` **Path note, recorded not resolved.** Some existing documents still name the old folder paths. `DOCUMENTATION_STANDARDS.md` §5.5 and §5.6 refer to `05-technical-design/`, `06-reliability-security/`, and `07-testing/`; `technical-design-overview.md` §1.3 notes a separate empty reliability and security directory. Those statements are now stale. They are in `Approved` documents, so they are reported here and not edited by this revision.

#### B.2 Folder-to-Phase Mapping

`[Project Decision]` The documentation structure maps to seven project phases as follows.

| Phase | Phase Name | Folders | Expected Content |
| :---: | :--- | :--- | :--- |
| **1–5** | Business, Domain, Product and Architecture Design | `01-business/`, `02-domain/`, `03-product/`, `04-architecture/`, `05-data-architecture/`, `06-technical-design/` | Business problems and requirements, domain semantics, product requirements and scope, architecture and ADRs, data model and lineage, and implementation-ready technical design. |
| **6** | Production Readiness Design | `07-reliability-security/`, `08-testing/` | Reliability, recovery, idempotency, audit, security, testing, benchmarking, and failure scenarios. |
| **7** | Architecture Approval | `09-decisions/`, `10-delivery/` | Architecture review, requirements traceability, risk assessment, ADR approval, and implementation readiness. |

```mermaid
flowchart LR
    P15["Phases 1-5<br/>Business, Domain, Product<br/>and Architecture Design"] --> F15["01-business · 02-domain · 03-product<br/>04-architecture · 05-data-architecture<br/>06-technical-design"]
    P6["Phase 6<br/>Production Readiness Design"] --> F6["07-reliability-security<br/>08-testing"]
    P7["Phase 7<br/>Architecture Approval"] --> F7["09-decisions<br/>10-delivery"]
```

`[Verified Fact]` The approved structure groups **phases 1–5 as one block over six folders**. It does not assign one folder to each phase number. This index does not invent that finer assignment.

`[Verified Fact]` **Documentation organization is not approval status.** A populated Phase 6 folder does not make Phase 6 approved, and an empty Phase 7 folder does not mean Phase 7 has passed. Phase position states where a document belongs. Approval state is recorded per document in §5.C.

`[Verified Fact]` **Recorded phase labels differ from the seven-phase model.** `PD-01` and `CN-11` record the project phase as `Documentation and Discovery Phase`, and the technical design documents record `Technical Design` in their metadata. The seven-phase model organizes documentation. It does not change those recorded values, and this revision does not edit them.

---

### C. Documentation Status, Approval, and Planned Work

#### C.1 What Exists

Every document is listed in §5.D by folder, with its actual `Document Status` as written in the file.

#### C.2 Status Counts

`[Verified Fact]` Measured from the files on `2026-12-21`:

| `Document Status` | Count | Meaning |
| :--- | :---: | :--- |
| `Approved` | 24 | Formally approved by the Project Owner. |
| `Draft` | 11 | Authored, awaiting review. |
| `Draft / Pending Review` | 15 | Authored, awaiting review, with an explicit `Approval State` of `Pending Review`. |
| **Total** | **50** | 48 folder documents, plus this index and the Documentation Standards. |

`[Verified Fact]` **Two status wordings coexist.** `Draft` and `Draft / Pending Review` are not two lifecycle positions. Both mean *authored, awaiting review, not approved*; `Draft / Pending Review` adds an explicit `Approval State` row. Only the six lifecycle statuses in §5.C.4 are formal, and standardising the wording is a governance change for the Project Owner.

`[Verified Fact]` **Six documents carry no `Approval State` row:** `company-profile.md`, `business-context-and-operating-model.md`, `stakeholders-and-responsibilities.md`, `current-state-financial-workflow.md`, `pain-points-and-business-problems.md`, and `DOCUMENTATION_STANDARDS.md`. The field was introduced later. Adding it to an `Approved` document is an approval-scope change, so it is recorded here and not applied.

#### C.3 Planned Versus Completed

| Folder | Completed | Planned but not authored |
| :--- | :--- | :--- |
| `01-business/` | 8 documents | — |
| `02-domain/` | 4 documents | — |
| `03-product/` | 4 documents | — |
| `04-architecture/` | 5 documents | — |
| `05-data-architecture/` | 5 documents | — |
| `06-technical-design/` | 14 documents | — |
| `07-reliability-security/` | 3 documents, approved | — |
| `08-testing/` | 5 documents, approved | Executed test evidence and benchmark results (the location is reserved and still empty) |
| `09-decisions/` | 0 documents | Architecture review record, traceability review, risk assessment, ADR approval record |
| `10-delivery/` | 0 documents | Implementation readiness and delivery sequencing |

`[Verified Fact]` The `TD-NNN` and `TC-NNN` identifier conventions are **not adopted** ([DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) §5.6.1). No document uses either prefix, so no planned document has a reserved identifier.

#### C.4 Approved, Pending, and Proposed

Three different things are often confused. They are separated here.

| Category | Meaning | Where It Applies Today |
| :--- | :--- | :--- |
| **Approved document** | The Project Owner has reviewed the document and accepted it as baseline. | 24 documents. |
| **Pending document** | The document is complete but not approved. Its content may still change. | 26 documents: 11 `Draft` and 15 `Draft / Pending Review`. |
| **Proposed decision** | A decision is stated inside a document but is **not** accepted, even when the document is approved. | `ADR-006`–`ADR-010` (Proposed); the three proposed entries Q-1, Q-2, Q-3 in `run-comparison-design.md` §3.9; the `[Proposed Decision]` entries in the three `07-reliability-security/` documents and in `08-testing/`; provisional `BG`/`KPI` labels under `OQ-026`. |

`[Verified Fact]` An approved document can contain a proposed decision. Approval of a document does not approve every proposal inside it, and approval of a proposal is not implied by the document's status.

#### C.5 Lifecycle Statuses

All MIZAN documentation uses the six lifecycle statuses below. **No document may be marked `Approved` unless the Project Owner has explicitly approved it.**

| Status | Definition |
| :--- | :--- |
| **Planned** | Expected document identified in the structure; file does not yet exist on disk. |
| **In Progress** | Authoring is actively underway; incomplete sections remain. |
| **Draft** | Complete version authored by contributor/agent, awaiting review. |
| **Under Review** | Submitted to the Project Owner for formal evaluation and feedback. |
| **Approved** | Explicitly reviewed and approved by the **Project Owner** as authoritative baseline documentation. |
| **Superseded** | Replaced by a newer approved document or decision record; retained for historical traceability. |

---

### D. Navigation

#### D.1 `01-business` (8 documents)

- **Purpose:** Establishes the fictional case-study boundary, business context and operating model, stakeholders, current-state workflow, business problems (`BP-NNN`), goals and KPIs, business requirements (`BR-NNN`), and the central registers.

| Document | Status | Description |
| :--- | :--- | :--- |
| [company-profile.md](./01-business/company-profile.md) | `Approved` | Fictional case-study profile, `EGP` Online Card Payments baseline, actors, conceptual systems context. |
| [business-context-and-operating-model.md](./01-business/business-context-and-operating-model.md) | `Draft` | Operating model, order/payment/settlement/bank lifecycles, timestamps, business context. |
| [stakeholders-and-responsibilities.md](./01-business/stakeholders-and-responsibilities.md) | `Draft` | Stakeholder roles, handoffs, Finance Operations vs. Data Team separation. |
| [current-state-financial-workflow.md](./01-business/current-state-financial-workflow.md) | `Draft` | Four-stage current-state workflow, exception scenarios, timing. |
| [pain-points-and-business-problems.md](./01-business/pain-points-and-business-problems.md) | `Draft` | Designed scenario problems (`BP-001`–`BP-017`), symptom versus root cause. |
| [business-goals-and-kpis.md](./01-business/business-goals-and-kpis.md) | `Draft` | Goals (`BG-001`–`BG-006`) and provisional KPIs (`KPI-001`–`KPI-012`). |
| [business-requirements.md](./01-business/business-requirements.md) | `Draft` | Business requirements (`BR-001`–`BR-023`) and boundaries. |
| [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) | `Draft` | Central register: `PD-01`–`PD-13`, `ASM-001`–`ASM-015`, `CN-01`–`CN-11`, `OQ-001`–`OQ-027`. |

- **Path note:** earlier versions of this index listed a planned file named `assumptions-constraints-and-open-questions.md`. The register exists as `assumptions-and-constraints.md`. The canonical path question remains `OQ-027` and is not resolved here.

#### D.2 `02-domain` (4 documents)

- **Purpose:** Defines domain language, conceptual reconciliation concepts, Conservative Matching semantics, and discrepancy and exception classification principles.

| Document | Status | Description |
| :--- | :--- | :--- |
| [domain-glossary.md](./02-domain/domain-glossary.md) | `Draft` | Canonical terminology and glossary distinctions. |
| [reconciliation-domain-model.md](./02-domain/reconciliation-domain-model.md) | `Draft` | Conceptual entities, boundaries, comparison units, dispositions, 12 invariants, preserved cardinality conflict. |
| [conservative-matching-rules.md](./02-domain/conservative-matching-rules.md) | `Draft` | Conservative Matching principles and preserved conflict notes. |
| [discrepancy-and-exception-taxonomy.md](./02-domain/discrepancy-and-exception-taxonomy.md) | `Draft` | Discrepancy and exception categories, separation principles. |

#### D.3 `03-product` (4 documents)

- **Purpose:** Defines product vision, MVP scope and capabilities (`CAP-NNN`), product requirements (`PR-NNN`), and user journeys.

| Document | Status | Description |
| :--- | :--- | :--- |
| [product-vision-and-principles.md](./03-product/product-vision-and-principles.md) | `Draft / Pending Review` | Vision, principles, non-goals framing. |
| [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md) | `Draft / Pending Review` | MVP scope, 39 document-local capabilities (`CAP-001`–`CAP-039`), exclusions, risks. |
| [product-requirements.md](./03-product/product-requirements.md) | `Draft / Pending Review` | 70 product requirements (`PR-001`–`PR-070`), maturity, traceability, OQ dependency register. |
| [user-personas-and-journeys.md](./03-product/user-personas-and-journeys.md) | `Draft / Pending Review` | Personas and journeys; interaction model open (`OQ-006`). |

#### D.4 `04-architecture` (5 documents)

- **Purpose:** Defines the Modular Monolith architecture, components, data flow, system context, and Architecture Decision Records.

| Document | Status | Description |
| :--- | :--- | :--- |
| [architecture-overview.md](./04-architecture/architecture-overview.md) | `Draft / Pending Review` | Architecture principles and component overview. |
| [system-context-and-boundaries.md](./04-architecture/system-context-and-boundaries.md) | `Draft / Pending Review` | System boundary and in/out-of-scope capabilities. |
| [component-architecture.md](./04-architecture/component-architecture.md) | `Draft / Pending Review` | 15 components, including 14. Reprocessing and Comparison. |
| [data-flow-and-processing-architecture.md](./04-architecture/data-flow-and-processing-architecture.md) | `Draft / Pending Review` | Stages A–L, boundary flow, stage K comparison, failure paths. |
| [architecture-decisions.md](./04-architecture/architecture-decisions.md) | `Draft / Pending Review` | `ADR-001`–`ADR-005` recorded; `ADR-006`–`ADR-010` **Proposed**. |

#### D.5 `05-data-architecture` (5 documents)

- **Purpose:** Defines conceptual data layers, the canonical data model, source ingestion, persistence responsibilities, and lineage and provenance.

| Document | Status | Description |
| :--- | :--- | :--- |
| [data-architecture-overview.md](./05-data-architecture/data-architecture-overview.md) | `Draft / Pending Review` | Layers, data domains, lifecycle, requirement coverage. |
| [canonical-data-model.md](./05-data-architecture/canonical-data-model.md) | `Draft / Pending Review` | Source and processing entities including Input Snapshot (§5.2), relationships, invariants. |
| [source-data-and-ingestion-model.md](./05-data-architecture/source-data-and-ingestion-model.md) | `Draft / Pending Review` | File intake, preservation, extraction, validation, snapshots. |
| [persistence-and-storage-design.md](./05-data-architecture/persistence-and-storage-design.md) | `Draft / Pending Review` | Conceptual persistence responsibilities and retention constraints. |
| [data-lineage-and-provenance.md](./05-data-architecture/data-lineage-and-provenance.md) | `Draft / Pending Review` | Lineage chains A–L, provenance, historical lineage. |

#### D.6 `06-technical-design` (14 documents)

- **Purpose:** Implementation-ready technical design. This is the single Technical Design folder; it replaces the planned `05-technical-design` location.

| Document | Status | Description |
| :--- | :--- | :--- |
| [technical-design-overview.md](./06-technical-design/technical-design-overview.md) | `Approved` | Phase framing, 12 design areas, Open Question effects. |
| [physical-database-design.md](./06-technical-design/physical-database-design.md) | `Approved` | Proposed PostgreSQL structure; depends on Proposed `ADR-006`/`ADR-007`. |
| [data-contracts-and-schemas.md](./06-technical-design/data-contracts-and-schemas.md) | `Approved` | Internal contracts, including Comparison Result. |
| [ingestion-and-validation-design.md](./06-technical-design/ingestion-and-validation-design.md) | `Approved` | CSV intake, preservation, validation. |
| [canonical-processing-design.md](./06-technical-design/canonical-processing-design.md) | `Approved` | Canonical representation, amounts, provenance. |
| [matching-engine-design.md](./06-technical-design/matching-engine-design.md) | `Approved` | Conservative Matching flow, dispositions, composition. |
| [reconciliation-execution-design.md](./06-technical-design/reconciliation-execution-design.md) | `Approved` | Boundary orchestration, run results, outcome separation. |
| [exception-and-investigation-design.md](./06-technical-design/exception-and-investigation-design.md) | `Approved` | Financial/technical separation, evidence packets, review. |
| [persistence-and-run-management-design.md](./06-technical-design/persistence-and-run-management-design.md) | `Approved` | Run identity, snapshot/rule binding, history, reprocessing. |
| [api-and-cli-design.md](./06-technical-design/api-and-cli-design.md) | `Approved` | Interface roles and capabilities; surface open (`OQ-006`). |
| [error-handling-and-idempotency-design.md](./06-technical-design/error-handling-and-idempotency-design.md) | `Approved` | Error taxonomy, failure handling, idempotency intent. |
| [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) | `Approved` | Levels, verification areas, all 12 domain invariants, comparison scenarios. |
| [run-comparison-design.md](./06-technical-design/run-comparison-design.md) | `Draft / Pending Review` | Preconditions, stable outcome identity, four classifications, evidence availability, persistence, 44 verification scenarios. |
| [synthetic-data-generator-design.md](./06-technical-design/synthetic-data-generator-design.md) | `Approved` | Supporting document: synthetic scenario generation. |

#### D.7 `07-reliability-security` (3 documents)

- **Purpose:** Production Readiness Design. Extends the Technical Design; does not repeat it.

| Document | Status | Description |
| :--- | :--- | :--- |
| [reliability-and-recovery-design.md](./07-reliability-security/reliability-and-recovery-design.md) | `Approved` | Reliability objectives and non-objectives, idempotency guarantees, retry/resume/recovery separation, failure isolation, 12 failure scenarios, recovery limits. |
| [audit-and-operational-traceability-design.md](./07-reliability-security/audit-and-operational-traceability-design.md) | `Approved` | Audit purpose, 12 audited events, record content, traceability chain, record-kind separation, integrity, retention and access. |
| [security-design.md](./07-reliability-security/security-design.md) | `Approved` | Security objectives and threat boundary, local deployment assumptions, CSV safety, protection layers, secrets, diagnostics, dependencies, 6 unresolved authorization requirements, 12 failure scenarios. |

`[Verified Fact]` **Coding Agent final review complete; Project Owner approval given.** On `2026-12-20` all three documents passed a final readiness review by the Coding Agent, and the Project Owner approved the three documents on `2026-12-20`. The review covered failure handling and recovery boundaries, interrupted runs, persistence availability and diagnostic feedback, audit-write failure behavior, application-level versus database-enforced protection, source-data immutability, and cross-document consistency. Each document records the outcome in its own §8 Change History.

`[Verified Fact]` **Document approval is not proposal approval.** All three now record `Document Status` `Approved` and `Approval State` `Approved`, with `Approval Authority` `Project Owner`. The `[Proposed Decision]` entries inside them remain proposed, and no ADR status, assumption, or Open Question changed.

#### D.8 `08-testing` (5 documents)

- **Purpose:** Concrete verification artifacts: named cases, failure scenarios, generated-input properties, and benchmark design.
- **Status:** Approved. The verification strategy itself stays in `06-technical-design/testing-strategy-and-technical-verification.md`. `TC-NNN` test-case identifiers are not adopted; the local labels in these documents are not identifiers.

| Document | Status | Description |
| :--- | :--- | :--- |
| [verification-case-catalogue.md](./08-testing/verification-case-catalogue.md) | `Approved` | 47 document-local cases (`VC-01`–`VC-47`), their fields, and the coverage map. |
| [failure-scenario-suite.md](./08-testing/failure-scenario-suite.md) | `Approved` | 32 failure scenarios (`FS-01`–`FS-32`), durable evidence, and diagnostic behavior. |
| [property-based-testing-design.md](./08-testing/property-based-testing-design.md) | `Approved` | 23 properties (`P-01`–`P-23`), input dimensions, and forbidden properties. |
| [benchmark-design.md](./08-testing/benchmark-design.md) | `Approved` | Objectives, workload dimensions, metrics, 12 scenarios (`BM-01`–`BM-12`), methodology, reporting structure. |
| [test-evidence/README.md](./08-testing/test-evidence/README.md) | `Approved` | Reserved evidence location and entry rules. Holds no evidence. |

`[Verified Fact]` **No test, benchmark, or measurement was executed.** The folder holds design and verification obligations only. Approval of these documents approves the obligations, not any `[Proposed Decision]` inside them and not any project decision.

#### D.9 `09-decisions` (0 documents)

- **Status:** Empty and planned. Architecture Decision Records are maintained in `04-architecture/architecture-decisions.md`. The approved structure gives this folder the review and approval records, not the ADR content. Moving the ADR records here is a Project Owner decision and is not proposed by this revision.

#### D.10 `10-delivery` (0 documents)

- **Status:** Empty and planned. No delivery, readiness, or handover document has been authored.

#### D.11 Cross-Cutting Entry Points

| Need | Start here |
| :--- | :--- |
| Governance, labels, traceability rules | [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) |
| Business problem → requirement chain | [pain-points-and-business-problems.md](./01-business/pain-points-and-business-problems.md) → [business-requirements.md](./01-business/business-requirements.md) → [product-requirements.md](./03-product/product-requirements.md) |
| Decided scope and MVP capabilities | [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md) |
| Decisions, including Proposed ADRs | [architecture-decisions.md](./04-architecture/architecture-decisions.md) |
| Every unresolved question | [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) §9 |
| Data model and input snapshot | [canonical-data-model.md](./05-data-architecture/canonical-data-model.md) |
| Run comparison behavior | [run-comparison-design.md](./06-technical-design/run-comparison-design.md) |
| Failure and recovery behavior | [reliability-and-recovery-design.md](./07-reliability-security/reliability-and-recovery-design.md) |
| Audit expectations | [audit-and-operational-traceability-design.md](./07-reliability-security/audit-and-operational-traceability-design.md) |
| Security boundaries | [security-design.md](./07-reliability-security/security-design.md) |
| Verification obligations | [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) |

---

### E. Project Decision Summary

> **Important Note:** The entries below are **established baseline decisions** provided in the project initiation context. They are **not implementation specifications**.

| Decision Area | Established Baseline Decision | Classification |
| :--- | :--- | :--- |
| **Product Direction** | Financial Reconciliation & Investigation Engine | `Project Decision` |
| **Primary User** | Finance Operations | `Project Decision` |
| **Secondary Technical Users** | Data Engineers and Data Teams | `Project Decision` |
| **Company Scenario** | Northstar Commerce, a fictional mid-sized Egyptian B2C e-commerce company | `Project Decision` |
| **Initial Data** | Synthetic financial data | `Project Decision` |
| **Initial Deployment** | Local Developer Tool | `Project Decision` |
| **Initial Architecture Direction** | Modular Monolith | `Project Decision` |
| **Matching Philosophy** | Conservative Matching | `Project Decision` |
| **Initial Business Workflow** | Orders → Payments → Gateway Settlements → Bank Transactions | `Project Decision` |
| **Intended Technology Stack** | Python, PostgreSQL, Polars, FastAPI, Typer, Docker, Pytest, Hypothesis | `Project Decision` |

---

### F. Dependencies Between Documentation Areas

`[Verified Fact]` Documentation areas depend on each other in one direction. A document must not contradict the area it depends on; if it must, the conflict is surfaced as an Open Question rather than resolved silently.

| Area | Depends On | Why |
| :--- | :--- | :--- |
| `01-business/` | — | Root of the requirement chain. |
| `02-domain/` | `01-business/` | Domain terms and invariants must serve stated business problems. |
| `03-product/` | `01-business/`, `02-domain/` | Requirements cite `BR-NNN` and domain semantics. |
| `04-architecture/` | `03-product/`, `02-domain/` | ADRs cite requirements and invariants. |
| `05-data-architecture/` | `04-architecture/`, `02-domain/` | Data model follows architectural boundaries. |
| `06-technical-design/` | `03-product/`, `04-architecture/`, `05-data-architecture/`, `02-domain/` | Design cites requirements, ADRs, and the canonical model. |
| `07-reliability-security/` | `06-technical-design/`, `04-architecture/` | Extends approved design without repeating it. |
| `08-testing/` | `06-technical-design/`, `07-reliability-security/` | Cases verify declared behavior and failure scenarios. |
| `09-decisions/` | all areas | Review and approval records cite the whole chain. |
| `10-delivery/` | `09-decisions/` | Readiness follows approval and risk review. |

`[Verified Fact]` Within `06-technical-design/`, the order is: overview, then physical database, contracts, ingestion, canonical processing, matching, execution, exceptions, persistence, comparison, interfaces, error handling, and testing strategy.

---

## 6. Assumptions and Open Questions

- `[Assumption][ASM-001]` The directories under `docs/` form the complete top-level documentation taxonomy intended by the Project Owner. `[Verified Fact]` This assumption states **nine** directories (`01-business` through `09-delivery`); the approved structure now has **ten** (`01-business` through `10-delivery`). The register is not edited by this revision, and the assumption remains unresolved.
- `[Assumption][ASM-002]` In the fictional Northstar Commerce scenario, specific operational reconciliation problems exist across independent financial records and require investigation tooling; these are designed scenario cases, not verified incidents.
- `[Open Question][OQ-002]` Whether empty documentation folders should be tracked in Git, and whether repository tracking rules should be specified, remains open. The corrected folder structure does not answer it.
- `[Open Question][OQ-003]` What specific fictional operational details define Northstar Commerce's initial workflow in `01-business/` and `02-domain/`?
- `[Open Question][OQ-004]` What exact business rules, tolerance boundaries, and ambiguity criteria constitute **Conservative Matching**? This question limits the Run Comparison identity component list, not the comparison mechanism.
- `[Open Question][OQ-005]` What synthetic dataset volume, schema shapes, and discrepancy patterns should be modeled?
- `[Open Question][OQ-006]` **Finance Operations Interaction Model:** How will Finance Operations interact with MIZAN? No CLI use and no web dashboard are assumed.
- `[Open Question][OQ-007]` **Scenario Problem Severity, Frequency & Impact:** What are the frequency, severity, financial impact, and operational consequences of discrepancies in the scenario?
- `[Open Question][OQ-027]` **Register file path alignment:** the register exists at `assumptions-and-constraints.md`. The canonical path is undecided; no file is renamed and no identifier is reassigned. The approved folder numbering does **not** resolve this question.

All `OQ-001`–`OQ-027` remain open. The complete register is [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) §9.

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) — Documentation principles, integrity rules, epistemic classifications, document structure, traceability conventions, and review/approval lifecycle.
- [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) — Project Decisions, Assumptions, Constraints, and Open Questions registers.
- [technical-design-overview.md](./06-technical-design/technical-design-overview.md) — Entry point to the Technical Design folder.
- [reliability-and-recovery-design.md](./07-reliability-security/reliability-and-recovery-design.md) — Entry point to the Production Readiness Design folder.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/DOCUMENTATION_INDEX.md` with Project Overview, Documentation Roadmap across `01-business` through `09-delivery`, Status lifecycle definitions, Navigation table, and Established Baseline Project Decisions summary. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined classification of intended purpose (`Project Decision`), scenario problems (`Assumption`), and severity/frequency/impact (`Open Question`); added Business Discovery Integrity Notice; expanded `01-business` roadmap separation; and reframed `OQ-006` so Finance Operations interaction/interface choices remain open without assuming CLI usage or deciding a web dashboard. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Updated navigation and roadmap status for `01-business/company-profile.md` (`Approved` per Project Owner approval) and added `01-business/business-context-and-operating-model.md` (`Draft`). |
| `2026-12-16` | `Approved` | Project Owner | Approved `docs/DOCUMENTATION_INDEX.md` and updated status entries for `DOCUMENTATION_INDEX.md` and `DOCUMENTATION_STANDARDS.md` to `Approved`. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review. Rebuilt §4 and §5.B–§5.D from the actual workspace: removed the stale claim of nine empty directories with no authored documents; listed all 42 documents with their real statuses; recorded the empty directories, the unused `05-technical-design`, and the ADR home mismatch; reported the three observed status wordings and the documents without an `Approval State` row. No decision, requirement, or Open Question status changed. |
| `2026-12-20` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Structure alignment after the approved documentation structure. Recorded the ten-folder structure and removed the stale `05-technical-design` canonical reference; added §5.B folder responsibilities, §5.B.2 folder-to-phase mapping for the seven project phases, §5.C.3 planned-versus-completed view, §5.C.4 separation of approved documents, pending documents, and proposed decisions, and §5.F dependencies between documentation areas. Re-measured status from the 45 files on disk and updated navigation to include `07-reliability-security/`. Recorded that the legacy empty directories no longer exist and that stale old-path references remain in `DOCUMENTATION_STANDARDS.md` and `technical-design-overview.md`. No decision, ADR status, Open Question status, approval state, or other file changed. |
| `2026-12-20` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Final review record for `07-reliability-security/`. Recorded that the three documents completed the Coding Agent final review and await Project Owner approval, in §4, §5.C.3, and §5.D.7. Confirmed the three keep `Document Status` `Draft / Pending Review` and `Approval State` `Pending Review`, and that no document in that folder is labelled `Approved`. Status counts, folder contents, and phase mapping are unchanged from the earlier `2026-12-20` revision. No document outside this index was edited by this entry. |
| `2026-12-21` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the approved `08-testing/` documentation set. Added §5.D.8 as a document table, updated the folder count, the status counts to 21 `Approved` of 50 files, and the planned-versus-completed view. Recorded that no test, benchmark, or measurement was executed and that the `test-evidence/` location is still empty. No other document status, decision, ADR status, or Open Question status changed. Project Owner re-review required. |
| `2026-12-21` | `Approved` | Project Owner | Final index review and approval. Recorded the Project Owner approval of the three `07-reliability-security/` documents and updated their navigation rows to `Approved`; removed the duplicate "Benchmarking and performance-limits design" planned-work entry from `07-reliability-security/`, because `benchmark-design.md` is owned by `08-testing/`; re-measured the tree to 24 `Approved`, 11 `Draft`, and 15 `Draft / Pending Review` of 50 files. Verified every documented path, folder count, and approval state against the tree, with 0 broken relative links. No document was moved or renamed, and no decision, ADR status, Open Question status, or other document state changed. |
