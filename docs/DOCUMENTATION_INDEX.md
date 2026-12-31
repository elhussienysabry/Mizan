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
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2027-01-01` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (the current revision awaits review) |

> `[Verified Fact]` **The current revision awaits Project Owner review.** Section 8 holds two Project Owner approval rows. The `2026-12-16` row records approval of this index as it stood on that date. The `2026-12-21` row records approval of the 50-file revision that row describes, with 24 `Approved`, 11 `Draft`, and 15 `Draft / Pending Review`; that approval applies only to that revision. It does not approve the current 59-file revision, because the `09-decisions/` and `10-delivery/` documents, the Documentation Governance reference, and the status snapshot were added after it. No record shows Project Owner review or approval of the current revision, so this revision reads `Draft / Pending Review`. Subsequent revisions change navigation, inventory, and status reporting only, and record the Project Owner's approvals of all 14 `06-technical-design/` documents and of the complete `08-testing/` folder. They change no project decision, requirement, ADR status, Open Question status, project phase, or other document metadata. The Project Owner must review this revision before any reader calls it approved.

## 4. Context

`[Verified Fact]` MIZAN is a documentation-first **Financial Reconciliation & Investigation Engine** built around the fictional **Northstar Commerce** case study. No application code, production infrastructure, or measured result exists. All inputs are synthetic (`PD-08`, `CN-03`).

`[Verified Fact]` **Approved structure and actual tree agree.** On `2026-12-22` the workspace contains **ten documentation folders** and **59 Markdown files**: 55 documents inside the folders, plus this index, the Documentation Standards, the Documentation Governance reference, and the documentation status snapshot. Every folder now holds at least one document, so no folder is empty.

| # | Folder | Documents | Metadata state | Project Owner folder approval |
| :---: | :--- | :---: | :--- | :--- |
| 1 | `01-business/` | 8 | 1 `Approved`, 7 `Draft` | Approved |
| 2 | `02-domain/` | 4 | 4 `Draft` | Approved |
| 3 | `03-product/` | 4 | 4 `Draft / Pending Review` | Approved |
| 4 | `04-architecture/` | 5 | 5 `Draft / Pending Review` | Approved |
| 5 | `05-data-architecture/` | 5 | 5 `Draft / Pending Review` | Approved |
| 6 | `06-technical-design/` | 14 | 13 `Approved`, 1 `Draft / Pending Review` | Approved (all 14 documents, including `run-comparison-design.md`) |
| 7 | `07-reliability-security/` | 3 | 3 `Approved` | Approved |
| 8 | `08-testing/` | 5 | 3 `Approved`, 2 `Draft / Pending Review` | Approved (complete folder) |
| 9 | `09-decisions/` | 4 | 4 `Draft / Pending Review` | Approved |
| 10 | `10-delivery/` | 5 | 3 `Approved`, 2 `Draft / Pending Review` | Approved |

`[Verified Fact]` **Folder approval and document metadata are two records.** The column above separates them. A folder can be approved while its files still read `Draft`, and a file can read `Approved` while the folder is not approved. Neither column decides the other, and this index reports both without merging them. `06-technical-design/` is a current example of the first gap: all 14 documents are approved, while `run-comparison-design.md` still records `Draft / Pending Review` in its own metadata. `08-testing/` is another: the complete folder is approved, while `benchmark-design.md` and `test-evidence/README.md` still record `Draft / Pending Review` in their own metadata.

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
| 9 | `09-decisions/` | Architecture review records, requirements traceability review, risk assessment, and ADR approval records. | The ADR content itself, which currently lives in `04-architecture/architecture-decisions.md`. |
| 10 | `10-delivery/` | Implementation readiness, delivery sequencing and milestones, and handover material. | Requirements, design, or approval status. |

`[Verified Fact]` **Benchmark design has one home.** `benchmark-design.md` is owned by `08-testing/`, and `07-reliability-security/` no longer lists benchmarking as planned work. The word "benchmarking" in the phase-6 content list means the Phase 6 area as a whole, not a second document. No file was moved or renamed.

`[Verified Fact]` **Legacy folder-path statements were corrected in this reconciliation.** Earlier revisions of `DOCUMENTATION_STANDARDS.md`, `technical-design-overview.md`, several `01-business/` documents, and the five `05-data-architecture/` path notes named legacy folders (`05-technical-design/`, `06-reliability-security/`, `07-testing/`, `08-decisions/`, `09-delivery/`). Those references have been corrected to the approved ten-folder structure; see [architecture-review-record.md](./09-decisions/architecture-review-record.md) `AR-09`. `ASM-001` in [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) still says nine directories and remains preserved for Project Owner decision; `OQ-027` remains open. This index revision remains `Draft / Pending Review`.

`[Verified Fact]` **Reading paths and approval interpretation are in one governance reference.** [DOCUMENTATION_GOVERNANCE.md](./DOCUMENTATION_GOVERNANCE.md) records the approval and status governance model, reading paths for all ten folders, the documentation boundary matrix, and information-ownership rules. It is `Approved`: the Project Owner approved its current revision on `2026-12-22`. That approval covers the governance reference only. It changes no approval record in this index, and it does not approve any decision quoted in it.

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

`[Verified Fact]` **Phase 7 is a filing label, not a stage the project reached.** The name `Architecture Approval` is the recorded label in the folder mapping. It does not mean that the project advanced to an architecture approval stage. The current project phase stays `Documentation and Discovery Phase` (`PD-01`, `CN-11`). The approval of `10-delivery/` approves three documents. It does not authorize implementation. It did not approve `ADR-006` to `ADR-010` at that time. `ADR-006` and `ADR-007` are now `Accepted` on `2026-12-29`; `ADR-008` to `ADR-010` stay `Proposed`. This index does not rename Phase 7.

`[Verified Fact]` The approved structure groups **phases 1–5 as one block over six folders**. It does not assign one folder to each phase number. This index does not invent that finer assignment.

`[Verified Fact]` **Documentation organization is not approval status.** A populated Phase 6 folder does not make Phase 6 approved, and an empty Phase 7 folder does not mean Phase 7 has passed. Phase position states where a document belongs. Approval state is recorded per document in §5.C.

`[Verified Fact]` **Recorded phase labels differ from the seven-phase model.** `PD-01` and `CN-11` record the project phase as `Documentation and Discovery Phase`, and the technical design documents record `Technical Design` in their metadata. The seven-phase model organizes documentation. It does not change those recorded values, and this revision does not edit them.

---

### C. Documentation Status, Approval, and Planned Work

#### C.1 What Exists

Every document is listed in §5.D by folder, with its actual `Document Status` as written in the file.

#### C.2 Status Counts

`[Verified Fact]` Measured from the files in the workspace on `2026-12-22`, for this revision. The date is the date of the measurement, not the `Last Updated` field. The `2026-12-28` provenance amendment changed document content only: no file was added or removed, and no `Document Status` changed, so the counts below still apply:

| `Document Status` | Count | Meaning |
| :--- | :---: | :--- |
| `Approved` | 25 | Formally approved by the Project Owner in the file. |
| `Draft` | 11 | Authored, awaiting review. |
| `Draft / Pending Review` | 23 | Authored, awaiting review, with an explicit `Approval State` of `Pending Review`. |
| **Total** | **59** | 55 folder documents, plus this index, the Documentation Standards, the Documentation Governance reference, and the documentation status snapshot. |

`[Verified Fact]` **The counts follow the `Document Status` written in each file.** The approvals recorded in §4 for all 14 `06-technical-design/` documents and for the complete `08-testing/` folder do not rewrite the three file metadata entries that still read `Draft / Pending Review`: `run-comparison-design.md`, `benchmark-design.md`, and `test-evidence/README.md`.

`[Verified Fact]` **The total counts this index, the Documentation Standards, and the Documentation Governance reference.** `DOCUMENTATION_STANDARDS.md` reads `Approved`. `DOCUMENTATION_GOVERNANCE.md` reads `Approved`, approved by the Project Owner on `2026-12-22`. `DOCUMENTATION_STATUS_SNAPSHOT.md` reads `Draft / Pending Review`. This index reads `Draft / Pending Review`, because no record shows Project Owner approval of its current revision. The counts above therefore stand at 25 `Approved`, 11 `Draft`, and 23 `Draft / Pending Review`. If the Project Owner approves this index revision, the counts would move to 26 `Approved` and 22 `Draft / Pending Review`, with the same total of 59 files.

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
| `06-technical-design/` | 14 documents, all approved (13 metadata entries `Approved`) | — |
| `07-reliability-security/` | 3 documents, approved | — |
| `08-testing/` | 5 documents, folder approved (3 of 5 metadata entries `Approved`) | Executed test evidence and benchmark results (the location is reserved and still empty) |
| `09-decisions/` | 4 documents, folder approved | — |
| `10-delivery/` | 3 documents, folder approved | — |

`[Verified Fact]` The `TD-NNN` and `TC-NNN` identifier conventions are **not adopted** ([DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) §5.6.1). No document uses either prefix, so no planned document has a reserved identifier.

#### C.4 Approved, Pending, and Proposed

Three different things are often confused. They are separated here.

| Category | Meaning | Where It Applies Today |
| :--- | :--- | :--- |
| **Approved document** | The Project Owner has reviewed the document and accepted it as baseline. | 25 documents record `Approved` in their own metadata, including `DOCUMENTATION_GOVERNANCE.md`; all ten folders are approved at folder level. The Project Owner approved all 14 documents in `06-technical-design/`, including `run-comparison-design.md`, whose file metadata remains `Draft / Pending Review`. The `08-testing/` folder is approved, while two of its files remain `Draft / Pending Review` in metadata. |
| **Pending document** | The document's own metadata does not record approval. Its content may still change. | 34 documents by file metadata: 11 `Draft` and 23 `Draft / Pending Review`. This count follows the files, not folder-level approval; see §4 and §5.C.2. |
| **Proposed decision** | A decision is stated inside a document but is **not** accepted, even when the document is approved. | `ADR-008`–`ADR-010` (Proposed); the three proposed entries Q-1, Q-2, Q-3 in `run-comparison-design.md` §3.9; the `[Proposed Decision]` entries in the three `07-reliability-security/` documents and in `08-testing/`; provisional `BG`/`KPI` labels under `OQ-026`. |
| **Accepted decision** | A single decision record the Project Owner has approved, even when the containing document is not approved. | `ADR-011` (Boundary Outcome Provenance), accepted by the Project Owner on `2026-12-28`; `ADR-012` (Technical Processing Path and Run Reference, Phase 8.12), formally approved by the Project Owner on `2026-12-31`, including the Phase 8.12 scope, run reference, condition separation, and exact controlled vocabularies and compatibility map; `ADR-013` (End-to-End Integration, Phase 8.13), formally approved by the Project Owner on `2026-12-31`, including the Phase 8.13 scope, rule-version registration, read-only result retrieval, workflow integration, and PostgreSQL end-to-end verification. All three sit in `architecture-decisions.md`, whose own status stays `Draft / Pending Review`. |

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

#### C.6 Amendment Record — Boundary Outcome Provenance (`2026-12-28`)

`[Project Decision]` The Project Owner approved a documentation-first amendment that separates a caller-declared boundary outcome from an engine-evaluated one. The decision is recorded as `ADR-011` and is `Accepted`.

| Item | Record |
| :--- | :--- |
| Decision | `ADR-011` — every newly persisted boundary outcome records `disposition_provenance`, non-null, no default, checked to `caller_declared` or `engine_evaluated`. |
| Documents amended | `04-architecture/architecture-decisions.md`, `component-architecture.md`, `data-flow-and-processing-architecture.md`; `05-data-architecture/data-lineage-and-provenance.md`, `persistence-and-storage-design.md`; `02-domain/reconciliation-domain-model.md`, `conservative-matching-rules.md`; `06-technical-design/matching-engine-design.md`, `physical-database-design.md`, `reconciliation-execution-design.md`, `data-contracts-and-schemas.md`, `run-comparison-design.md`; `07-reliability-security/audit-and-operational-traceability-design.md`; `08-testing/verification-case-catalogue.md`; `10-delivery/delivery-roadmap-and-milestones.md`; and this index. |
| Document statuses | Unchanged. No file was approved, superseded, added, or removed by this amendment. |
| Open Questions | Unchanged. `OQ-004`, `OQ-006`, `OQ-010`, `OQ-012`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-024`, and `OQ-025` stay open. |
| Historical data | No inspected environment holds `boundary_outcome` rows, so no backfill is required there. Provenance is never inferred. The policy is in [physical-database-design.md](./06-technical-design/physical-database-design.md) §9.1. |
| Separate issue recorded, not fixed | [data-contracts-and-schemas.md](./06-technical-design/data-contracts-and-schemas.md) §3.1 maps the Boundary Outcome Contract to a `boundary_outcome_member` relation that does not exist in the design or the migration. |
| Implementation | Not authorized by this amendment. No code, model, migration, or test changed. |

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
| [component-architecture.md](./04-architecture/component-architecture.md) | `Draft / Pending Review` | 16 logical components across seven groups, numbered 1–16, including Reprocessing and Comparison. |
| [data-flow-and-processing-architecture.md](./04-architecture/data-flow-and-processing-architecture.md) | `Draft / Pending Review` | Stages A–L, boundary flow, stage K comparison, failure paths. Records the Phase 8.13 implemented workflow order. |
| [architecture-decisions.md](./04-architecture/architecture-decisions.md) | `Draft / Pending Review` | `ADR-001`–`ADR-005` recorded; `ADR-006` and `ADR-007` **Accepted** (`2026-12-29`); `ADR-008`–`ADR-010` **Proposed**; `ADR-011` **Accepted** (`2026-12-28`); `ADR-012` **Accepted** (`2026-12-31`) for the Phase 8.12 scope, run reference, condition separation, and exact controlled vocabularies and compatibility map; `ADR-013` **Accepted** (`2026-12-31`) for the Phase 8.13 End-to-End Integration scope. |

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
- **Status:** The Project Owner approved all 14 documents, including `run-comparison-design.md`. The table reports the exact metadata in each file: 13 documents record `Approved`; `run-comparison-design.md` records `Draft / Pending Review` with `Approval State` `Pending Review`, and that file state is preserved as found.

| Document | Status | Description |
| :--- | :--- | :--- |
| [technical-design-overview.md](./06-technical-design/technical-design-overview.md) | `Approved` | Phase framing, 12 design areas, Open Question effects. |
| [physical-database-design.md](./06-technical-design/physical-database-design.md) | `Approved` | Proposed PostgreSQL structure. `ADR-006` and `ADR-007` are Accepted (`2026-12-29`). Stores `disposition_provenance` under `ADR-011`. |
| [data-contracts-and-schemas.md](./06-technical-design/data-contracts-and-schemas.md) | `Approved` | Internal contracts, including Comparison Result. |
| [ingestion-and-validation-design.md](./06-technical-design/ingestion-and-validation-design.md) | `Approved` | CSV intake, preservation, validation. |
| [canonical-processing-design.md](./06-technical-design/canonical-processing-design.md) | `Approved` | Canonical representation, amounts, provenance. |
| [matching-engine-design.md](./06-technical-design/matching-engine-design.md) | `Approved` | Conservative Matching flow, dispositions, composition, declared versus evaluated dispositions (§4.1), and Phase 8.13 rule-version registration and result retrieval (§7.4). |
| [reconciliation-execution-design.md](./06-technical-design/reconciliation-execution-design.md) | `Approved` | Boundary orchestration, run results, outcome separation, recorded provenance, and the Phase 8.13 implemented workflow (§2.1). |
| [exception-and-investigation-design.md](./06-technical-design/exception-and-investigation-design.md) | `Approved` | Financial/technical separation, evidence packets, review. |
| [persistence-and-run-management-design.md](./06-technical-design/persistence-and-run-management-design.md) | `Approved` | Run identity, snapshot/rule binding, history, reprocessing. Records Phase 8.13 rule-version registration and read-only result retrieval. |
| [api-and-cli-design.md](./06-technical-design/api-and-cli-design.md) | `Approved` | Interface roles and capabilities; surface open (`OQ-006`). |
| [error-handling-and-idempotency-design.md](./06-technical-design/error-handling-and-idempotency-design.md) | `Approved` | Error taxonomy, failure handling, idempotency intent. |
| [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) | `Approved` | Levels, verification areas, all 12 domain invariants, comparison scenarios, and the four Phase 8.13 end-to-end scenarios (§6.3). |
| [run-comparison-design.md](./06-technical-design/run-comparison-design.md) | `Draft / Pending Review` | Preconditions, stable outcome identity, four classifications, evidence availability, persistence, 44 verification scenarios. Records the Phase 8.13 cross-snapshot regrouping limitation; `Q-1`–`Q-3` remain pending. |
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
- **Status:** Approved as a complete folder by the Project Owner. In their own metadata, three entries record `Approved` and two record `Draft / Pending Review`: `benchmark-design.md` and `test-evidence/README.md`. The verification strategy itself stays in `06-technical-design/testing-strategy-and-technical-verification.md`. `TC-NNN` test-case identifiers are not adopted; the local labels in these documents are not identifiers.

| Document | Status | Description |
| :--- | :--- | :--- |
| [verification-case-catalogue.md](./08-testing/verification-case-catalogue.md) | `Approved` | 53 document-local cases (`VC-01`–`VC-53`), their fields, and the coverage map. |
| [failure-scenario-suite.md](./08-testing/failure-scenario-suite.md) | `Approved` | 32 failure scenarios (`FS-01`–`FS-32`), durable evidence, and diagnostic behavior. |
| [property-based-testing-design.md](./08-testing/property-based-testing-design.md) | `Approved` | 23 properties (`P-01`–`P-23`), input dimensions, and forbidden properties. |
| [benchmark-design.md](./08-testing/benchmark-design.md) | `Draft / Pending Review` | Objectives, workload dimensions, metrics, 12 scenarios (`BM-01`–`BM-12`), methodology, reporting structure. |
| [test-evidence/README.md](./08-testing/test-evidence/README.md) | `Draft / Pending Review` | Reserved evidence location and entry rules. Holds no evidence. |

`[Verified Fact]` **No test, benchmark, or measurement was executed.** The folder holds design and verification obligations only. The approval does not approve any `[Proposed Decision]` inside the documents and does not approve any project decision.

`[Verified Fact]` **Folder approval and file metadata differ for two entries.** The Project Owner approved the complete folder on `2026-12-21`. Three files record `Document Status` `Approved` and `Approval State` `Approved` in their own metadata: `verification-case-catalogue.md`, `failure-scenario-suite.md`, and `property-based-testing-design.md`. `benchmark-design.md` records `Document Status` `Draft / Pending Review` and `Approval State` `Pending Review`; `test-evidence/README.md` records `Document Status` `Draft / Pending Review`, `Approval State` `Pending Review`, and `Approval Authority` `Project Owner (Pending Review)`. Their metadata is preserved as found. The folder approval covers the verification obligations and the reserved evidence location, approves no `[Proposed Decision]` and no project decision, and does not claim that any test, benchmark, or measurement was executed.

#### D.9 `09-decisions` (4 documents)

- **Purpose:** Review, decision, and approval records that cite the whole documentation chain.
- **Status:** Approved as a folder by the Project Owner. All four documents still record `Draft / Pending Review` in their own metadata, so the two records differ. Architecture Decision Records are maintained in `04-architecture/architecture-decisions.md`. Moving the ADR content here is a Project Owner decision and is not proposed by this revision.

| Document | Status | Description |
| :--- | :--- | :--- |
| [architecture-review-record.md](./09-decisions/architecture-review-record.md) | `Draft / Pending Review` | Architecture review findings (`AR-01`–`AR-08`), reviewed areas, and the recorded review position. |
| [requirements-traceability-review.md](./09-decisions/requirements-traceability-review.md) | `Draft / Pending Review` | Requirement-to-design traceability findings (`TR-01`–`TR-03`) and the gaps they record. |
| [risk-assessment.md](./09-decisions/risk-assessment.md) | `Draft / Pending Review` | 14 project risks (`RISK-01`–`RISK-14`), structural work versus policy decisions, controls, and next actions. |
| [adr-approval-record.md](./09-decisions/adr-approval-record.md) | `Draft / Pending Review` | `ADR-001`–`ADR-005` as restatements of established decisions; `ADR-006`, `ADR-007`, `ADR-011`, `ADR-012`, and `ADR-013` as `Accepted`; `ADR-008`–`ADR-010` as `Proposed`. |

`[Verified Fact]` **Folder approval is not ADR approval.** The Project Owner approved this folder. `ADR-006` and `ADR-007` were accepted by separate Project Owner decisions on `2026-12-29`. `ADR-011` was accepted on `2026-12-28`. `ADR-012` and `ADR-013` were accepted on `2026-12-31`. `ADR-008` to `ADR-010` stay `Proposed`.

#### D.10 `10-delivery` (5 documents)

- **Purpose:** Implementation readiness, delivery sequencing, handover material, and local operational procedures.
- **Status:** Approved as a folder by the Project Owner. The original three documents record `Approved` in their own metadata. The two Phase 8.14 operational documents record `Draft / Pending Review`. This folder states readiness; it does not authorize production operation.

| Document | Status | Description |
| :--- | :--- | :--- |
| [delivery-roadmap-and-milestones.md](./10-delivery/delivery-roadmap-and-milestones.md) | `Approved` | Ten proposed stages (`0`–`9`), nine milestones (`A`–`I`), ten decision gates, stage dependencies, and work that can proceed. |
| [implementation-readiness-assessment.md](./10-delivery/implementation-readiness-assessment.md) | `Approved` | Nine readiness areas, confirmed foundations, blockers, conditional work, nine entry criteria, and the `Ready with Conditions` conclusion. |
| [project-handover.md](./10-delivery/project-handover.md) | `Approved` | Consolidation and starting point for a new contributor: scope, architecture, design entry points, decision state, risks, and known inconsistencies. |
| [production-readiness-assessment.md](./10-delivery/production-readiness-assessment.md) | `Draft / Pending Review` | Phase 8.14 operational assessment. Classifies reliability, security, database, observability, backup, and remaining owner decisions. Does not declare production readiness. |
| [operations-runbook.md](./10-delivery/operations-runbook.md) | `Draft / Pending Review` | Local startup, configuration, health, migrations, logical backup, isolated restore, troubleshooting, and release checklist. |

`[Verified Fact]` **Approval of this folder is not an implementation authorization.** The three original documents record that implementation is not authorized and that no start authorization exists. Approving them approves the plan and the assessment, not the start of work. The Phase 8.14 documents describe implemented local operations and remain unapproved.

`[Verified Fact]` **The folder is part of the approved ten-folder structure.** Its original three documents were authored after the structure was approved and were then approved by the Project Owner. The Phase 8.14 documents were added later. No file was renamed or moved.

#### C.7 Amendment Record — Phase 8.12 Technical Processing Path (`2026-12-31`)

`[Project Decision]` The Project Owner selected the following directions for Phase 8.12 on `2026-12-31`. The decisions are recorded in `ADR-012`.

| Item | Record |
| :--- | :--- |
| Phase 8.12 scope | Phase 8.12 is formally approved with the scope Technical Processing Path. It includes stage processing outcomes, technical processing conditions, stage and subject scope contracts, persistence and querying of technical processing records, database-level immutability protection, and atomic and idempotent recording. The scope covers `run_stage_outcome`, `technical_processing_condition`, their contracts, persistence, use cases, queries, migration, append-only triggers, and tests. |
| Run reference | Stage outcomes and technical conditions reference the existing `matching_run` aggregate through `matching_run_id`. No separate `reconciliation_run` aggregate is introduced. `TechnicalScopeKind.RECONCILIATION_RUN` stays the existing reference-target token that resolves to a `matching_run` row. |
| Comparison-scoped conditions | Comparison-scoped technical conditions stay in the Phase 8.11 comparison table `run_comparison_technical_condition`. They are separate from stage-level `technical_processing_condition` rows and have different ownership and lifecycle. The models are not merged. |
| Controlled vocabulary | The Project Owner approved the exact stage names, processing outcomes, scope kinds, and `STAGE_SCOPE_KINDS` compatibility map in [physical-database-design.md](./06-technical-design/physical-database-design.md) §3.2.5 as implemented. No runtime behavior changed. |
| Documents amended | `04-architecture/architecture-decisions.md`; `06-technical-design/physical-database-design.md`, `reconciliation-execution-design.md`, `run-comparison-design.md`, `data-contracts-and-schemas.md`; `09-decisions/adr-approval-record.md`; and this index. |
| Document statuses | Unchanged. No file was approved, superseded, added, or removed by this amendment. |
| Open Questions | Unchanged. No Open Question is resolved, narrowed, or closed. |

---

#### C.8 Amendment Record — Phase 8.13 End-to-End Integration (`2026-12-31`)

`[Project Decision]` The Project Owner approved Phase 8.13 on `2026-12-31`. The decisions are recorded in `ADR-013`.

| Item | Record |
| :--- | :--- |
| Phase 8.13 scope | Phase 8.13 is formally approved with the scope End-to-End Integration. It includes matching rule configuration version registration through an application use case; read-only retrieval of a coherent matching run result across existing result dimensions; integration of the existing ingestion-to-matching-to-discrepancy-to-exception workflow; real PostgreSQL end-to-end integration testing using synthetic CSV inputs; and verification of lineage, provenance, partial processing, idempotency, and source-data preservation. It is not a new product, public API, dashboard, or workflow engine. |
| Persistence | Existing repositories and persistence are reused. No Phase 8.13 database migration is required. |
| Result view | `GetMatchingRunResultUseCase` returns separate result dimensions and writes nothing. Exception history and run comparison remain on their existing queries. |
| Stage recording | Technical stage outcomes and technical conditions remain explicitly recorded. Matching execution does not write them automatically. |
| Run Comparison | Comparison behavior is unchanged. Cross-snapshot identities are not normalized. `Q-1`, `Q-2`, and `Q-3` remain pending. A cross-snapshot `Regrouped Outcome` is not a confirmed financial change. |
| Deferred | Automatic stage-outcome recording, public API, CLI, dashboard, automatic run-comparison initiation, new financial policies or conclusions, cross-snapshot identity normalization, and additional reporting or KPI frameworks remain outside Phase 8.13. |
| Documents amended | `04-architecture/architecture-decisions.md`, `data-flow-and-processing-architecture.md`; `06-technical-design/reconciliation-execution-design.md`, `matching-engine-design.md`, `persistence-and-run-management-design.md`, `testing-strategy-and-technical-verification.md`, `run-comparison-design.md`; `09-decisions/adr-approval-record.md`; and this index. |
| Document statuses | Unchanged. No file was approved, superseded, added, or removed by this amendment. |
| Open Questions | Unchanged. No Open Question is resolved, narrowed, or closed. `ADR-008`–`ADR-010` remain `Proposed`. |

---

#### D.11 Cross-Cutting Entry Points

| Need | Start here |
| :--- | :--- |
| Governance, labels, traceability rules | [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) |
| Point-in-time status and readiness | [DOCUMENTATION_STATUS_SNAPSHOT.md](./DOCUMENTATION_STATUS_SNAPSHOT.md) |
| Business problem → requirement chain | [pain-points-and-business-problems.md](./01-business/pain-points-and-business-problems.md) → [business-requirements.md](./01-business/business-requirements.md) → [product-requirements.md](./03-product/product-requirements.md) |
| Decided scope and MVP capabilities | [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md) |
| Decisions, including Proposed ADRs | [architecture-decisions.md](./04-architecture/architecture-decisions.md) |
| Every unresolved question | [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) §9 |
| Data model and input snapshot | [canonical-data-model.md](./05-data-architecture/canonical-data-model.md) |
| Run comparison behavior | [run-comparison-design.md](./06-technical-design/run-comparison-design.md) |
| Declared versus evaluated outcomes | [architecture-decisions.md](./04-architecture/architecture-decisions.md) `ADR-011`; [matching-engine-design.md](./06-technical-design/matching-engine-design.md) §4.1 |
| Technical processing path (Phase 8.12) | [architecture-decisions.md](./04-architecture/architecture-decisions.md) `ADR-012`; [physical-database-design.md](./06-technical-design/physical-database-design.md) §3.2.5 |
| End-to-end integration (Phase 8.13) | [architecture-decisions.md](./04-architecture/architecture-decisions.md) `ADR-013`; [reconciliation-execution-design.md](./06-technical-design/reconciliation-execution-design.md) §2.1; [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) §6.3 |
| Failure and recovery behavior | [reliability-and-recovery-design.md](./07-reliability-security/reliability-and-recovery-design.md) |
| Audit expectations | [audit-and-operational-traceability-design.md](./07-reliability-security/audit-and-operational-traceability-design.md) |
| Security boundaries | [security-design.md](./07-reliability-security/security-design.md) |
| Verification obligations | [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) |
| Local operations, backup, and restore | [operations-runbook.md](./10-delivery/operations-runbook.md) |
| Production-readiness assessment (Phase 8.14) | [production-readiness-assessment.md](./10-delivery/production-readiness-assessment.md) |
| Local Application API (Phase 8.17) | [phase-8.17-application-api.md](./05-implementation/phase-8.17-application-api.md) |
| Local Web UI (Phase 8.18) | [phase-8.18-web-ui.md](./05-implementation/phase-8.18-web-ui.md) |
| Phase 8.18 closure | [phase-8.18-closure-2027-01-01.md](./05-implementation/phase-8.18-closure-2027-01-01.md) |
| Phase 8.19 closure | [phase-8.19-closure-2027-01-01.md](./05-implementation/phase-8.19-closure-2027-01-01.md) |
| Phase 8.20 closure | [phase-8.20-closure-2027-01-01.md](./05-implementation/phase-8.20-closure-2027-01-01.md) |
| Demonstration guide | [docs/demo/README.md](./demo/README.md) |
| Product film | [docs/demo/video-production.md](./demo/video-production.md) |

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

- `[Assumption][ASM-001]` The directories under `docs/` form the complete top-level documentation taxonomy intended by the Project Owner. `[Verified Fact]` This assumption states **nine** directories (`01-business` through `09-delivery`); the approved structure now has **ten** (`01-business` through `10-delivery`). The register is not edited by this revision. The assumption stays unresolved, and the classification does not change. This inconsistency needs a separate Project Owner decision: either `ASM-001` is corrected to ten directories, or the tenth directory is recorded as an intended exception.
- `[Assumption][ASM-002]` In the fictional Northstar Commerce scenario, specific operational reconciliation problems exist across independent financial records and require investigation tooling; these are designed scenario cases, not verified incidents.
- `[Open Question][OQ-002]` Whether empty documentation folders should be tracked in Git, and whether repository tracking rules should be specified, remains open. The corrected folder structure does not answer it.
- `[Open Question][OQ-003]` Which source attributes and exact cross-boundary link keys define the supported boundaries, alongside the fictional operational details of the initial workflow? The boundary keys are approved for policy on `2026-12-29`; external source-contract recommendations remain.
- `[Open Question][OQ-004]` What exact business rules, tolerance boundaries, and ambiguity criteria constitute **Conservative Matching**? The six policy groups are approved. The question is partially resolved; source availability remains limited. It limits the Run Comparison identity component list, not the comparison mechanism.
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

`[Verified Fact]` **Each row describes one revision, on its date.** The status in the second column applies to the revision in that row only. An approval row approves the revision it describes and no later revision. File counts and status totals in a row describe the tree on that date, so rows with different dates do not agree. The `2026-12-21` Project Owner row reports 50 files; the later reconciliation row reports 57, because the `09-decisions/` and `10-delivery/` documents were added in between. Neither row approves the current revision.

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
| `2026-12-21` | `Approved` | Project Owner | Approved the index revision of this date, which reported 50 files. This is a historical record; it does not approve any later revision. Recorded the Project Owner approval of the three `07-reliability-security/` documents and updated their navigation rows to `Approved`; removed the duplicate "Benchmarking and performance-limits design" planned-work entry from `07-reliability-security/`, because `benchmark-design.md` is owned by `08-testing/`; re-measured the tree to 24 `Approved`, 11 `Draft`, and 15 `Draft / Pending Review` of 50 files. Verified every documented path, folder count, and approval state against the tree, with 0 broken relative links. No document was moved or renamed, and no decision, ADR status, Open Question status, or other document state changed. |
| `2026-12-21` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Documentation state reconciliation after the folder-level reviews. Rebuilt §4, §5.B.1, §5.C, §5.D.9, and §5.D.10 from the actual tree: 10 folders, 55 folder documents, 57 Markdown files, and 27 `Approved`, 11 `Draft`, 19 `Draft / Pending Review`. Separated document metadata from folder approval in every table. Recorded `09-decisions/` as approved with four documents that still read `Draft / Pending Review`, `10-delivery/` as approved with three `Approved` documents, `06-technical-design/` as 13 approved of 14, and `08-testing/` as metadata-approved only, with folder approval not established. No file was moved or renamed, and no decision, ADR status, Open Question, or project phase changed. **Corrected by final reconciliation below:** the current tree has 24 `Approved`, 11 `Draft`, and 22 `Draft / Pending Review` of 57 files; `08-testing/` was subsequently approved as a complete folder, and all 14 `06-technical-design/` documents are approved with file metadata preserved as written. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Final index reconciliation. Set this index to `Draft / Pending Review` with `Approval State` `Pending Review`, because no record shows Project Owner approval of the current revision. Made the change-history chronology and scope explicit: each row covers one revision, and the earlier approval row covers its own revision only. Corrected the `component-architecture.md` description in §5.D.4 from 15 to 16 logical components, verified against §4 of that document. Added the §5.B.2 note that Phase 7 is a filing label and that the project phase stays `Documentation and Discovery Phase` (`PD-01`, `CN-11`). Kept `ASM-001` unresolved and named the separate Project Owner decision it needs. Left the six documents without an `Approval State` row and the folder approval matrix unchanged. Re-measured the tree to 26 `Approved`, 11 `Draft`, and 20 `Draft / Pending Review` of 57 files. Only this file was edited. No decision, ADR, Open Question, requirement, or project phase changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Index polish. Reworded the `component-architecture.md` row in §5.D.4, keeping the verified count of 16. Reworded the §3 note so it names the `2026-12-21` Project Owner row in §8, states that the approval covers that 50-file revision only, and states that it does not approve the current 57-file revision. Named `2026-12-21` in §5.C.2 as the date of the measurement, not the `Last Updated` field. Counts, folder approvals, document statuses, ADRs, Open Questions, and the project phase are unchanged. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Project Owner's approval of the complete `08-testing/` folder. Updated §3, §4, §5.C.3, §5.C.4, and §5.D.8 so the folder reads approved, the approved-folder count is nine, and the metadata and folder records agree. Corrected the `verification-case-catalogue.md` inventory count to 49 cases (`VC-01`–`VC-49`). This index remains `Draft / Pending Review`; its own approval state is unchanged and its review is separate. No decision, ADR status, Open Question, requirement, project phase, or other document state changed, and no test or benchmark was executed. **Corrected by final reconciliation below:** the metadata records do not all agree: three of the five `08-testing/` entries read `Approved` and two read `Draft / Pending Review`; with all 14 `06-technical-design/` documents approved, all ten folders are approved at folder level. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Final metadata reconciliation, index-only. Audited all 57 Markdown files under `docs/` and corrected §3, §4, §5.C.2–§5.C.4, §5.D.6, §5.D.8, and stale Change History claims. Actual file metadata is 24 `Approved`, 11 `Draft`, and 22 `Draft / Pending Review`; all ten folders are approved at folder level. §5.D.6 records Project Owner approval of all 14 `06-technical-design/` documents, including `run-comparison-design.md`, whose exact metadata remains `Draft / Pending Review` and `Pending Review`. §5.D.8 records approval of the complete `08-testing/` folder while reporting three files with `Approved` metadata and two (`benchmark-design.md`, `test-evidence/README.md`) with `Draft / Pending Review` metadata. Earlier Project Owner approval records retain their original revision scope. No other file, decision, ADR status, Open Question, requirement, project phase, identifier, or document metadata changed, and no test, benchmark, or Git operation was performed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation. Updated §5.B.1 to record correction of legacy folder-path references in `DOCUMENTATION_STANDARDS.md`, `technical-design-overview.md`, several `01-business/` documents, and the five `05-data-architecture/` path notes, while preserving `ASM-001` (nine directories) and `OQ-027`. Updated `09-decisions/`, `10-delivery/`, `06-technical-design/`, `01-business/`, and `05-data-architecture/` documents and their Change History records to reflect all ten approved folders, all 14 approved `06-technical-design/` documents with `run-comparison-design.md` metadata preserved, complete-folder approval of `08-testing/` with the `benchmark-design.md` and `test-evidence/README.md` conflicts preserved, and the `07-reliability-security/` approval date of `2026-12-20`. No document metadata, decision, ADR status, Open Question status, identifier, project phase, or historical approval record changed; this index revision remains `Draft / Pending Review`. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Index reconciliation after the Project Owner approved `DOCUMENTATION_GOVERNANCE.md` on `2026-12-22`. Updated the §4 governance-reference statement, the §5.C.2 status counts to 25 `Approved`, 11 `Draft`, and 22 `Draft / Pending Review` of 58 files, and the §5.C.4 approved and pending counts to 25 and 33. This index remains `Draft / Pending Review`, because its own current revision is not approved. Folder-level approval, per-file metadata of every other document, and the historical Project Owner rows of `2026-12-16` and `2026-12-21` are unchanged. No ADR, Open Question, assumption, requirement, Project Decision, or implementation authorization changed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the new `DOCUMENTATION_STATUS_SNAPSHOT.md` in the inventory and navigation. Updated §3, §4, §5.C.2, §5.C.4, and §5.D.11 to report 59 Markdown files, 25 `Approved`, 11 `Draft`, and 23 `Draft / Pending Review`. The snapshot reads `Draft / Pending Review` in its own metadata and approves nothing. This index remains `Draft / Pending Review`; no approval is recorded for its current revision. Folder-level approval, the metadata of every other document, and the historical Project Owner rows of `2026-12-16` and `2026-12-21` are unchanged. No ADR, Open Question, assumption, constraint, Project Decision, or implementation authorization changed. |
| `2026-12-28` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` boundary-outcome provenance amendment. §5.D.4 and §5.C.4 record `ADR-011` as `Accepted`, distinct from the `ADR-006`–`ADR-010` proposals. Added §5.C.6 with the amendment record, the amended-document list, the unchanged statuses, the preserved Open Questions, the historical-data policy, and the separate `boundary_outcome_member` issue. Updated the §5.D.6 and §5.D.8 descriptions and the `VC-01`–`VC-53` count, and added a §5.D.11 entry point. No file was added or removed, no `Document Status` changed, and the status counts of this revision are unchanged. No code, migration, or test changed, and no Git operation was performed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Project Owner-approved Phase 8.7 final policy package in §6: `OQ-003` boundary keys are approved for policy and `OQ-004` is partially resolved. External source-contract recommendations remain. No file was added or removed, no document status changed, and no ADR status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded `ADR-006` and `ADR-007` as `Accepted` on `2026-12-29`. Updated the ADR and proposed-decision entries. `ADR-008` to `ADR-010` remain `Proposed`. Phase 8.8 start remains unauthorized. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Phase 8.12 Project Owner directions in `ADR-012` and §5.C.7: the Technical Processing Path is the scope of Phase 8.12; technical processing records reference `matching_run` through `matching_run_id`; comparison-scoped conditions stay in `run_comparison_technical_condition`; the exact vocabulary tokens remain proposed for approval. Updated the ADR description and added a §5.D.11 entry point. No file was added or removed, no document status changed, and no Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of Phase 8.12 (Technical Processing Path) and `ADR-012`, including the exact controlled vocabularies and `STAGE_SCOPE_KINDS` compatibility map. Updated §5.C.7 and the ADR descriptions. No file was added or removed, no document status changed, and no Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded Phase 8.13 and `ADR-013` in §5.C.8, the ADR descriptions, and a §5.D.11 entry point. `ADR-008`–`ADR-010` remain `Proposed`. `Q-1`–`Q-3` remain pending. No file was added or removed, no document status changed, and no Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of Phase 8.13 (End-to-End Integration) and `ADR-013`. Updated §5.C.8 and the ADR descriptions. No file was added or removed, no document status changed, and no Open Question changed. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the two Phase 8.14 operational documents in §4, §5.D.10, and §5.D.11: `production-readiness-assessment.md` and `operations-runbook.md`. Both read `Draft / Pending Review`. No existing document status, ADR status, Open Question, or `Q-1`–`Q-3` changed. This index revision remains unapproved. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded Phase 8.14 review corrections in the two operational documents. No document status, ADR status, Open Question, or `Q-1`–`Q-3` changed. This index revision remains unapproved. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Added the Phase 8.18 local Web UI implementation record and a navigation entry. `OQ-006` remains unresolved. This index revision remains unapproved. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Phase 8.18 visual redesign, chalkboard design tokens, Analytics workspace, and remaining analytics API gaps. `OQ-006` remains unresolved. This index revision remains unapproved. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Phase 8.18 operator-experience enhancement: motion system, searchable selectors, guided workflows, and read-only catalogue endpoints. `OQ-006` remains unresolved. This index revision remains unapproved. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Phase 8.18 motion and interaction pass: button system, collapsible navigation, chart interactions, and persistent error toasts. `OQ-006` remains unresolved. This index revision remains unapproved. |
| `2027-01-01` | `Draft / Pending Review` | Documentation / Coding Agent | Closed Phase 8.18 with documented limitations. Added the closure record, updated the Web UI implementation status, and preserved authentication, local-only API, analytics, bundle, browser-coverage, and exception-workflow limitations. This index revision remains unapproved. |
| `2027-01-01` | `Draft / Pending Review` | Documentation / Coding Agent | Closed Phase 8.19 with documented limitations. Added stored evidence-packet and comparison-context reads, completed operator workflows, and preserved authentication, local-only API, `OQ-006`, and unsupported exception-lifecycle limitations. This index revision remains unapproved. |
| `2027-01-01` | `Draft / Pending Review` | Documentation / Coding Agent | Closed Phase 8.20 with documented limitations. Added open-run operational visibility, focused reliability verification, and a synthetic demonstration guide. Interrupted-run recovery, audit-write failure policy, idempotency keys, `OQ-006`, and `Q-1`–`Q-3` remain unresolved. This index revision remains unapproved. |
| `2027-01-01` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the operator CLI, shared CLI/UI demonstration results, and the rendered product film. `OQ-006` remains unresolved. This index revision remains unapproved. |
