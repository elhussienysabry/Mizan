# MIZAN — Documentation Governance and Reading Paths

## 1. Purpose

This document makes the documentation system easier to read, trust, and maintain. It defines:

- how folder approval, document metadata, and historical approval records relate;
- a short reading path for every documentation folder;
- the boundary between adjacent documentation areas;
- which representation is authoritative when a fact appears in more than one place;
- how the read-only documentation validator reports status.

This is a **governance model approved by the Project Owner** on `2026-12-22`. Approval covers this revision only. It does not approve any other document, change any approval record, resolve any Open Question, change any ADR status, or authorize implementation. It creates no new Project Decision, requirement, assumption, or Open Question.

## 2. Scope

**In Scope:**

- The ten existing documentation folders, `DOCUMENTATION_INDEX.md`, `DOCUMENTATION_STANDARDS.md`, and this governance reference.
- Approval and status interpretation.
- Folder reading paths and boundary responsibilities.
- Information ownership and duplication rules.
- The read-only validator under `scripts/docs/`.

**Out of Scope:**

- Renaming, moving, deleting, or merging any folder or document.
- Renaming `09-decisions/`.
- Approving a document, resolving an Open Question, or accepting a Proposed ADR.
- Changing application code, schemas, APIs, datasets, or infrastructure.
- Replacing the central index.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Documentation Governance and Reading Paths |
| **Document Path** | `docs/DOCUMENTATION_GOVERNANCE.md` |
| **Product Name** | **MIZAN** |
| **Project Phase** | `Documentation and Discovery Phase` (`PD-01`, `CN-11`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |
| **Last Updated** | `2026-12-22` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Related Documents** | [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md), [architecture-review-record.md](./09-decisions/architecture-review-record.md), [adr-approval-record.md](./09-decisions/adr-approval-record.md) |

This document is `Approved` for the current revision, approved by the Project Owner on `2026-12-22`. The approval confirms the governance model in this revision. It does not change the state of any existing record.

## 4. Context

MIZAN has ten approved documentation folders and a central index. The folder structure is clear, but three records can differ: folder-level approval, file metadata, and historical approval rows. Readers also need guidance on where to start in each folder and where one area stops and another begins.

This document addresses those usability and governance questions without changing the existing baseline. Existing approval records, including conflicting records, remain exactly as recorded.

---

## 5. Main Content

### 5.1 Approval and Status Governance

#### 5.1.1 The four records

| Record | What it is | What it is not |
| :--- | :--- | :--- |
| **Folder-level approval** | The Project Owner's acceptance of a folder and the documents it contains, as recorded in the approval or review record. | It is not a change to each file's metadata, and it does not approve every Proposed Decision inside the folder. |
| **Document metadata** | What the file currently declares about itself in `Document Status`, `Approval State`, and `Approval Authority`. | It is not proof that the Project Owner approved the current revision, and it is not a history of earlier revisions. |
| **Change History** | The file's own chronological record of revisions and declarations. | It does not override current metadata, and a historical approval row does not approve a later revision. |
| **Project Owner start authorization** | The explicit authorization to begin implementation. | It is not implied by folder approval, document approval, or a readiness rating. |

#### 5.1.2 Source-of-truth matrix

| Question | Authoritative record | How to read it |
| :--- | :--- | :--- |
| Is the folder approved? | The Project Owner folder-level approval record, reflected in the review records and the index. | Read the recorded approval and its date. Do not infer folder approval from file metadata. |
| Is this exact file revision approved? | An explicit Project Owner approval of that revision, recorded against that revision. | Check the approval record and the matching Change History row. An earlier approval covers only the revision it describes. See §5.1.5. |
| What does the file currently declare? | The file's metadata: `Document Status`, `Approval State`, and `Approval Authority`. | Read the values as declarations. Do not silently upgrade them from folder approval. |
| What happened historically? | The file's Change History, and the index's own Change History for index revisions. | Each row applies to the revision on its date. Never rewrite an earlier row. |
| Are Proposed Decisions approved? | The record that holds the proposal: the ADR status in `04-architecture/architecture-decisions.md`, the register entry in `01-business/assumptions-and-constraints.md`, or the in-document proposed entry. | Document approval does not approve a proposal inside it. `ADR-006` and `ADR-007` are `Accepted` on `2026-12-29`; `ADR-008` to `ADR-010` remain `Proposed`. `Q-1`, `Q-2`, and `Q-3` are in-document proposed entries in [run-comparison-design.md](./06-technical-design/run-comparison-design.md) §3.9; they have no identifier in the `01-business/` registers and stay pending until a Project Owner decision covers them. |
| Is implementation authorized? | The explicit Project Owner start authorization. | Folder approval, document approval, and a `Ready with Conditions` rating do not authorize work. |
| What does the index report? | The index is a navigation and status summary derived from the files and approval records. | It is not a substitute for the approval record or the file metadata. |

#### 5.1.3 How folder approval and file approval coexist

Folder approval and file approval answer different questions. A folder can be approved while a file still declares `Draft` or `Draft / Pending Review`. A file can declare `Approved` while a separate folder-level record is absent. Neither fact erases the other.

When the records differ:

1. State both records separately.
2. Do not silently change metadata to match folder approval.
3. Do not treat a pending file declaration as proof that folder approval is false.
4. Report a review finding when the records contradict each other, such as a file that declares a pending state while its Change History holds a Project Owner approval row for a revision that no later row replaces.
5. Leave reconciliation to the Project Owner.

A withdrawn approval row and a missing row are different things:

| Case | What the record shows | How to read it |
| :--- | :--- | :--- |
| **Documented withdrawal** | The Change History contains a row that states which earlier row was removed and why. | The removal is on the record. Treat the earlier approval as withdrawn, and read the withdrawal row's author. A withdrawal written by an agent is a claim by that agent, not a Project Owner decision. |
| **Deletion without a row** | No approval row remains and no row explains the removal. | The approval history is unknown, not absent. Do not state that approval was withdrawn, and do not state that it was granted. |
| **No approval ever recorded** | The Change History never held an approval row. | The file has no Project Owner approval record. This says nothing about folder approval. |

An approval row is counted only when its author is exactly `Project Owner`. A row marked `Approved` and authored by `Documentation / Coding Agent` or another role is an approval claim by that role, not a Project Owner approval.

Current examples are preserved rather than resolved:

- `06-technical-design/run-comparison-design.md` is covered by the recorded approval of all 14 technical design documents, while its metadata and text still read `Draft / Pending Review` and state that approval has not been granted.
- `08-testing/benchmark-design.md` reads `Draft / Pending Review` in metadata. Its Change History holds a `2026-12-21` Project Owner approval row, followed by later `2026-12-21` rows authored by `Documentation / Coding Agent` that are marked `Approved`. The Project Owner row cannot cover those later revisions.
- `08-testing/test-evidence/README.md` reads `Draft / Pending Review` and holds no Project Owner approval row. Its Change History contains a row, authored by `Documentation / Coding Agent`, that records the removal of two `2026-12-21` rows which claimed Project Owner approval. That row states that it is an agent-performed change to the approval record, and it is not a Project Owner withdrawal decision. The Project Owner has not confirmed a formal withdrawal, and no removed row was restored without evidence that it was an individual Project Owner approval of this document.
- All four `09-decisions/` documents read `Draft / Pending Review` while the folder is approved.

These are governance findings. They are not resolved by this document.

#### 5.1.4 Revision scope and return to review

An approval applies to the revision it names. A later edit creates a new revision.

When an approved document is revised:

- record the revision in Change History;
- do not rewrite or delete the earlier approval row;
- do not treat the earlier approval as approval of the new revision;
- state that Project Owner re-review is required when the document uses that convention;
- leave the metadata unchanged unless the Project Owner explicitly authorizes a metadata change.

#### 5.1.5 Revision identity

A date alone does not identify a revision. Two rows on the same date can describe different revisions, and a document can be revised twice in one day. An approval is tied to a revision, and a revision is identified by its Change History row: its date, its status cell, its author, and its summary. Where a document uses an explicit revision label, that label is used as well.

Read an approval against a revision with these rules:

- An approval row covers the revision described by that row and by the rows before it.
- A row that appears after an approval row starts a new revision. The approval does not cover it, even when the date is the same.
- A later row written by any role, including the Project Owner, starts a new revision; only an `Approved` row authored by the Project Owner approves it.
- Never infer approval of the current revision from an earlier approval row, and never infer it from a matching date.

The validator reports both cases as review findings and never infers approval.

### 5.2 Folder Reading Paths

Each folder below states what it owns, what it does not own, the first document to read, the next documents, and the neighboring folder for deeper implementation detail. The questions are reading aids, not new requirements.

#### 5.2.1 `01-business/`

- **Owns:** Case-study context, stakeholders, current-state workflow, business problems, goals and KPIs, business requirements, and the central registers.
- **Does not own:** Domain definitions, product requirements, architecture, or implementation design.
- **Read first:** [company-profile.md](./01-business/company-profile.md).
- **Read next:** [business-context-and-operating-model.md](./01-business/business-context-and-operating-model.md), [current-state-financial-workflow.md](./01-business/current-state-financial-workflow.md), [pain-points-and-business-problems.md](./01-business/pain-points-and-business-problems.md), [business-goals-and-kpis.md](./01-business/business-goals-and-kpis.md), [business-requirements.md](./01-business/business-requirements.md), [stakeholders-and-responsibilities.md](./01-business/stakeholders-and-responsibilities.md), [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md).
- **Deeper detail:** `03-product/` for product requirements, `02-domain/` for domain language.

| Document | Question it answers |
| :--- | :--- |
| [company-profile.md](./01-business/company-profile.md) | Who is Northstar Commerce, and what is the case-study boundary? |
| [business-context-and-operating-model.md](./01-business/business-context-and-operating-model.md) | How does an order become a payment, settlement, and bank deposit? |
| [current-state-financial-workflow.md](./01-business/current-state-financial-workflow.md) | What does the current financial workflow look like, step by step? |
| [pain-points-and-business-problems.md](./01-business/pain-points-and-business-problems.md) | Which reconciliation problems is MIZAN meant to address? |
| [business-goals-and-kpis.md](./01-business/business-goals-and-kpis.md) | What business outcomes are intended, and how would they be evaluated? |
| [business-requirements.md](./01-business/business-requirements.md) | Which testable business requirements follow from those problems and goals? |
| [stakeholders-and-responsibilities.md](./01-business/stakeholders-and-responsibilities.md) | Who does what, and where are the handoffs? |
| [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) | Which Project Decisions, Assumptions, Constraints, and Open Questions govern the project? |

#### 5.2.2 `02-domain/`

- **Owns:** Shared vocabulary, conceptual reconciliation entities, Conservative Matching semantics, discrepancy and exception taxonomy, and domain invariants.
- **Does not own:** Business justification, requirement identifiers, or implementation structure.
- **Read first:** [domain-glossary.md](./02-domain/domain-glossary.md).
- **Read next:** [reconciliation-domain-model.md](./02-domain/reconciliation-domain-model.md), [conservative-matching-rules.md](./02-domain/conservative-matching-rules.md), [discrepancy-and-exception-taxonomy.md](./02-domain/discrepancy-and-exception-taxonomy.md).
- **Deeper detail:** `06-technical-design/` for matching and exception implementation, `03-product/` for product requirements.

| Document | Question it answers |
| :--- | :--- |
| [domain-glossary.md](./02-domain/domain-glossary.md) | What do the reconciliation terms mean? |
| [reconciliation-domain-model.md](./02-domain/reconciliation-domain-model.md) | What are the conceptual entities, boundaries, comparison units, and invariants? |
| [conservative-matching-rules.md](./02-domain/conservative-matching-rules.md) | What is the matching philosophy, and what may a match claim? |
| [discrepancy-and-exception-taxonomy.md](./02-domain/discrepancy-and-exception-taxonomy.md) | How are financial discrepancies and technical exceptions classified and separated? |

#### 5.2.3 `03-product/`

- **Owns:** Product vision and principles, MVP scope and capabilities, product requirements, personas and journeys, and non-goals.
- **Does not own:** Solution architecture, physical data design, or test cases.
- **Read first:** [product-vision-and-principles.md](./03-product/product-vision-and-principles.md).
- **Read next:** [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md), [product-requirements.md](./03-product/product-requirements.md), [user-personas-and-journeys.md](./03-product/user-personas-and-journeys.md).
- **Deeper detail:** `06-technical-design/` for implementation, `01-business/` for business justification.

| Document | Question it answers |
| :--- | :--- |
| [product-vision-and-principles.md](./03-product/product-vision-and-principles.md) | What is the product intended to be, and what principles guide it? |
| [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md) | What is in the MVP, what capabilities exist, and what is excluded? |
| [product-requirements.md](./03-product/product-requirements.md) | Which product requirements define the intended behavior? |
| [user-personas-and-journeys.md](./03-product/user-personas-and-journeys.md) | Who uses the product, and what journeys matter? |

#### 5.2.4 `04-architecture/`

- **Owns:** System context and boundaries, major components, component interaction, data flow, and Architecture Decision Records.
- **Does not own:** Detailed technical contracts, physical database structures, or implementation algorithms.
- **Read first:** [system-context-and-boundaries.md](./04-architecture/system-context-and-boundaries.md).
- **Read next:** [architecture-overview.md](./04-architecture/architecture-overview.md), [component-architecture.md](./04-architecture/component-architecture.md), [data-flow-and-processing-architecture.md](./04-architecture/data-flow-and-processing-architecture.md), [architecture-decisions.md](./04-architecture/architecture-decisions.md).
- **Deeper detail:** `05-data-architecture/` for conceptual data structure, `06-technical-design/` for implementation.

| Document | Question it answers |
| :--- | :--- |
| [system-context-and-boundaries.md](./04-architecture/system-context-and-boundaries.md) | What is inside MIZAN, and what is outside it? |
| [architecture-overview.md](./04-architecture/architecture-overview.md) | What is the overall architecture direction? |
| [component-architecture.md](./04-architecture/component-architecture.md) | What are the major components, and how do they interact? |
| [data-flow-and-processing-architecture.md](./04-architecture/data-flow-and-processing-architecture.md) | How does data move through the processing stages? |
| [architecture-decisions.md](./04-architecture/architecture-decisions.md) | Which architectural decisions shape the system, and what is their status? |

#### 5.2.5 `05-data-architecture/`

- **Owns:** Conceptual data layers, the canonical data model, source ingestion model, persistence and storage responsibilities, and lineage and provenance.
- **Does not own:** Table-level physical design, SQL, runtime persistence behavior, or retention periods.
- **Read first:** [data-architecture-overview.md](./05-data-architecture/data-architecture-overview.md).
- **Read next:** [canonical-data-model.md](./05-data-architecture/canonical-data-model.md), [source-data-and-ingestion-model.md](./05-data-architecture/source-data-and-ingestion-model.md), [persistence-and-storage-design.md](./05-data-architecture/persistence-and-storage-design.md), [data-lineage-and-provenance.md](./05-data-architecture/data-lineage-and-provenance.md).
- **Deeper detail:** `06-technical-design/` for physical database, contracts, ingestion, and run persistence.

| Document | Question it answers |
| :--- | :--- |
| [data-architecture-overview.md](./05-data-architecture/data-architecture-overview.md) | What are the conceptual data layers and domains? |
| [canonical-data-model.md](./05-data-architecture/canonical-data-model.md) | What does the canonical model represent, and what invariants hold? |
| [source-data-and-ingestion-model.md](./05-data-architecture/source-data-and-ingestion-model.md) | How does source data enter the system and become preserved input? |
| [persistence-and-storage-design.md](./05-data-architecture/persistence-and-storage-design.md) | Which persistence responsibilities and retention constraints exist conceptually? |
| [data-lineage-and-provenance.md](./05-data-architecture/data-lineage-and-provenance.md) | How is data traced from source through outcomes and evidence? |

#### 5.2.6 `06-technical-design/`

- **Owns:** Implementation-ready design: physical database, technical contracts, ingestion, canonical processing, matching, execution, exceptions, persistence and runs, comparison, interfaces, error handling, verification strategy, and synthetic data generation.
- **Does not own:** Business rationale, domain semantics, approved reliability and security policy, or executed test evidence.
- **Read first:** [technical-design-overview.md](./06-technical-design/technical-design-overview.md).
- **Read next:** [physical-database-design.md](./06-technical-design/physical-database-design.md), [data-contracts-and-schemas.md](./06-technical-design/data-contracts-and-schemas.md), [ingestion-and-validation-design.md](./06-technical-design/ingestion-and-validation-design.md), [canonical-processing-design.md](./06-technical-design/canonical-processing-design.md), [matching-engine-design.md](./06-technical-design/matching-engine-design.md), [reconciliation-execution-design.md](./06-technical-design/reconciliation-execution-design.md), [exception-and-investigation-design.md](./06-technical-design/exception-and-investigation-design.md), [persistence-and-run-management-design.md](./06-technical-design/persistence-and-run-management-design.md), [run-comparison-design.md](./06-technical-design/run-comparison-design.md), [api-and-cli-design.md](./06-technical-design/api-and-cli-design.md), [error-handling-and-idempotency-design.md](./06-technical-design/error-handling-and-idempotency-design.md), [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md), [synthetic-data-generator-design.md](./06-technical-design/synthetic-data-generator-design.md).
- **Deeper detail:** `05-data-architecture/` for the conceptual model, `07-reliability-security/` for production-readiness design, `08-testing/` for verification cases.

| Document | Question it answers |
| :--- | :--- |
| [technical-design-overview.md](./06-technical-design/technical-design-overview.md) | How do the design areas fit together? |
| [physical-database-design.md](./06-technical-design/physical-database-design.md) | What physical database structures are intended? |
| [data-contracts-and-schemas.md](./06-technical-design/data-contracts-and-schemas.md) | What internal contracts and data shapes are defined? |
| [ingestion-and-validation-design.md](./06-technical-design/ingestion-and-validation-design.md) | How are inputs accepted, preserved, and validated? |
| [canonical-processing-design.md](./06-technical-design/canonical-processing-design.md) | How are source records represented canonically? |
| [matching-engine-design.md](./06-technical-design/matching-engine-design.md) | How is Conservative Matching implemented structurally? |
| [reconciliation-execution-design.md](./06-technical-design/reconciliation-execution-design.md) | How is a reconciliation run orchestrated, and what outcomes does it produce? |
| [exception-and-investigation-design.md](./06-technical-design/exception-and-investigation-design.md) | How are exceptions, evidence, and investigation supported? |
| [persistence-and-run-management-design.md](./06-technical-design/persistence-and-run-management-design.md) | How are runs, snapshots, and history persisted and repeated? |
| [run-comparison-design.md](./06-technical-design/run-comparison-design.md) | How are two runs compared, and what remains proposed? |
| [api-and-cli-design.md](./06-technical-design/api-and-cli-design.md) | What interface responsibilities and capabilities exist? |
| [error-handling-and-idempotency-design.md](./06-technical-design/error-handling-and-idempotency-design.md) | How are errors handled, and how is idempotency intended? |
| [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) | What verification strategy governs the test work? |
| [synthetic-data-generator-design.md](./06-technical-design/synthetic-data-generator-design.md) | How is synthetic scenario data generated? |

#### 5.2.7 `07-reliability-security/`

- **Owns:** Reliability objectives, recovery limits, failure isolation, audit and operational traceability, and security objectives and boundaries.
- **Does not own:** Repeating technical design, benchmark design, or executed test evidence.
- **Read first:** [reliability-and-recovery-design.md](./07-reliability-security/reliability-and-recovery-design.md).
- **Read next:** [audit-and-operational-traceability-design.md](./07-reliability-security/audit-and-operational-traceability-design.md), [security-design.md](./07-reliability-security/security-design.md).
- **Deeper detail:** `06-technical-design/` for component behavior, `08-testing/` for failure scenarios and verification.

| Document | Question it answers |
| :--- | :--- |
| [reliability-and-recovery-design.md](./07-reliability-security/reliability-and-recovery-design.md) | What reliability and recovery behavior is required? |
| [audit-and-operational-traceability-design.md](./07-reliability-security/audit-and-operational-traceability-design.md) | What must be recorded about MIZAN's own actions? |
| [security-design.md](./07-reliability-security/security-design.md) | What security boundaries and behavior apply? |

#### 5.2.8 `08-testing/`

- **Owns:** Verification case catalogue, failure-scenario suite, property-based testing design, benchmark design, and the reserved evidence location.
- **Does not own:** The verification strategy itself, which is in `06-technical-design/testing-strategy-and-technical-verification.md`, or executed results.
- **Read first:** [verification-case-catalogue.md](./08-testing/verification-case-catalogue.md).
- **Read next:** [failure-scenario-suite.md](./08-testing/failure-scenario-suite.md), [property-based-testing-design.md](./08-testing/property-based-testing-design.md), [benchmark-design.md](./08-testing/benchmark-design.md), [test-evidence/README.md](./08-testing/test-evidence/README.md).
- **Deeper detail:** `06-technical-design/` for the behavior under test, `07-reliability-security/` for failure and recovery expectations.

| Document | Question it answers |
| :--- | :--- |
| [verification-case-catalogue.md](./08-testing/verification-case-catalogue.md) | Which concrete verification cases must pass? |
| [failure-scenario-suite.md](./08-testing/failure-scenario-suite.md) | Which failure conditions must be handled and observed? |
| [property-based-testing-design.md](./08-testing/property-based-testing-design.md) | Which properties must hold for generated inputs? |
| [benchmark-design.md](./08-testing/benchmark-design.md) | How would performance be measured without inventing a result? |
| [test-evidence/README.md](./08-testing/test-evidence/README.md) | Where would executed evidence go, and why is none present? |

#### 5.2.9 `09-decisions/`

- **Owns:** Architecture review, requirements traceability review, risk assessment, and ADR approval records.
- **Does not own:** The ADR content itself, which is in `04-architecture/architecture-decisions.md`.
- **Read first:** [architecture-review-record.md](./09-decisions/architecture-review-record.md).
- **Read next:** [adr-approval-record.md](./09-decisions/adr-approval-record.md), [requirements-traceability-review.md](./09-decisions/requirements-traceability-review.md), [risk-assessment.md](./09-decisions/risk-assessment.md).
- **Deeper detail:** `04-architecture/` for decision content, `05-data-architecture/` and `06-technical-design/` for reviewed design.

| Document | Question it answers |
| :--- | :--- |
| [architecture-review-record.md](./09-decisions/architecture-review-record.md) | Is the architecture coherent, and which findings remain? |
| [adr-approval-record.md](./09-decisions/adr-approval-record.md) | Which ADRs exist, and what is each one's status? |
| [requirements-traceability-review.md](./09-decisions/requirements-traceability-review.md) | Does the chain from business need to verification hold? |
| [risk-assessment.md](./09-decisions/risk-assessment.md) | Which risks are material, and what controls apply? |

#### 5.2.10 `10-delivery/`

- **Owns:** Implementation readiness, delivery sequencing and milestones, and handover material.
- **Does not own:** Requirements, design, approval status, or implementation authorization.
- **Read first:** [project-handover.md](./10-delivery/project-handover.md).
- **Read next:** [implementation-readiness-assessment.md](./10-delivery/implementation-readiness-assessment.md), [delivery-roadmap-and-milestones.md](./10-delivery/delivery-roadmap-and-milestones.md).
- **Deeper detail:** `06-technical-design/` for design entry points, `09-decisions/` for review and risk findings.

| Document | Question it answers |
| :--- | :--- |
| [project-handover.md](./10-delivery/project-handover.md) | Where should a new contributor start? |
| [implementation-readiness-assessment.md](./10-delivery/implementation-readiness-assessment.md) | How ready is each area, and what blocks it? |
| [delivery-roadmap-and-milestones.md](./10-delivery/delivery-roadmap-and-milestones.md) | In what order could implementation proceed? |

### 5.3 Documentation Boundary and Responsibility Matrix

| Area | Primary question | Owns | References but does not own | Deeper details | Example content |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `01-business/` | Why does MIZAN exist for this case study? | Case context, workflow, problems, goals, business requirements, registers. | Domain semantics, product requirements, architecture. | `02-domain/`, `03-product/` | `BP-*`, `BR-*`, `ASM-*`, `OQ-*` |
| `02-domain/` | What do reconciliation concepts mean? | Vocabulary, conceptual model, matching philosophy, taxonomy, invariants. | Business justification, implementation. | `06-technical-design/`, `03-product/` | Boundary and outcome definitions |
| `03-product/` | What product is intended? | Vision, MVP scope, capabilities, product requirements, personas. | Architecture, physical data design, tests. | `01-business/`, `06-technical-design/` | `PR-*`, `CAP-*`, exclusions |
| `04-architecture/` | What is the system shape? | Boundaries, components, interaction, data flow, ADR content. | Detailed implementation, physical schemas. | `05-data-architecture/`, `06-technical-design/` | Component list, ADR status and rationale |
| `05-data-architecture/` | What data concepts and responsibilities exist? | Conceptual layers, canonical model, source ingestion model, persistence responsibility, lineage. | SQL, table-level design, runtime operations. | `06-technical-design/` | Canonical entities, input snapshot, lineage chains |
| `06-technical-design/` | How will each component be implemented? | Physical database, contracts, ingestion, processing, matching, execution, exceptions, persistence, comparison, interfaces, errors, verification strategy. | Business rationale, domain semantics, production-readiness policy, executed evidence. | `05-data-architecture/`, `07-reliability-security/`, `08-testing/` | Table structures, contracts, algorithms, test strategy |
| `07-reliability-security/` | How must MIZAN behave under failure and security pressure? | Reliability, recovery, audit, security objectives and boundaries. | Technical design detail, benchmark design, executed results. | `06-technical-design/`, `08-testing/` | Recovery limits, audited events, threat boundary |
| `08-testing/` | How will behavior be verified? | Verification cases, failure scenarios, properties, benchmark design, evidence location. | Verification strategy, implementation behavior. | `06-technical-design/`, `07-reliability-security/` | `VC-*`, `FS-*`, `P-*`, `BM-*` local labels |
| `09-decisions/` | Is the baseline coherent and approved? | Review, traceability, risk, and approval records. | ADR content, requirements, design. | `04-architecture/`, `05-data-architecture/`, `06-technical-design/` | `AR-*`, `TR-*`, `RISK-*` findings |
| `10-delivery/` | How could implementation proceed, and what is handed over? | Readiness, stages, milestones, gates, handover. | Requirements, design, approval status. | `06-technical-design/`, `09-decisions/` | Stages 0–9, milestones A–I, readiness rating |

#### 5.3.1 Boundary clarifications

- **`04-architecture/` versus `06-technical-design/`:** `04` defines boundaries, components, interactions, and architectural decisions. `06` defines how those components are built: physical structures, contracts, and processing behavior. A statement about why a component exists belongs in `04`; a statement about its table, contract, or algorithm belongs in `06`.
- **`05-data-architecture/` versus `06-technical-design/`:** `05` owns the conceptual canonical model, conceptual persistence responsibilities, and lineage. `06` owns the physical database, physical contracts, ingestion implementation, and run persistence. A conceptual entity belongs in `05`; its table and keys belong in `06`.
- **`07-reliability-security/` versus `08-testing/`:** `07` owns production-readiness design: reliability objectives, recovery limits, audit expectations, and security boundaries. `08` owns verification artifacts: cases, failure scenarios, properties, benchmark design, and evidence location. A required recovery behavior belongs in `07`; the case that observes it belongs in `08`.
- **ADR content versus `09-decisions/`:** ADR content remains in `04-architecture/architecture-decisions.md`. `09-decisions/` owns review, assurance, traceability, risk, and approval records. `09-decisions/` is not renamed, and this document does not propose moving the ADR content.

### 5.4 Information Ownership and Duplication Matrix

| Information | Authoritative source | Derived or navigation representation | Historical representation | Maintenance rule |
| :--- | :--- | :--- | :--- | :--- |
| Folder ownership and boundaries | This document §5.3, approved as part of this revision; the approved folder responsibilities in `DOCUMENTATION_INDEX.md` §5.B.1 remain the reference for the folder structure itself. | Reading paths, index summaries, handover summaries. | Earlier index revisions. | Keep the boundary matrix concise. Do not rewrite approved index content without identifying its approval scope. |
| Folder approval | Project Owner folder-level approval record. | Index approval table and review records. | Review records and index Change History. | Never infer folder approval from file metadata. Never change the record without explicit authorization. |
| Document current status | The file's own metadata. | Index status tables, validator output. | The file's Change History. | Do not silently reconcile metadata with folder approval. |
| Document approval of a revision | Explicit Project Owner approval of that revision. | Index summary and review records. | Change History row for that revision. | An earlier approval covers only its revision. Append a new row after a revision. |
| Stage sequence and stage purposes | `10-delivery/delivery-roadmap-and-milestones.md` §5.3 stage table. | Readiness and handover summaries. | Roadmap Change History. | A derived summary must not introduce a new stage or change a purpose. |
| Stage dependencies | `10-delivery/delivery-roadmap-and-milestones.md` §5.5 dependency table. | The §5.5 Mermaid diagram, stage-table entry conditions, and prose summaries are derived representations. | Roadmap Change History. | Change the dependency table first, then update every derived representation and validate that they agree. |
| ADR content and status | `04-architecture/architecture-decisions.md`. | `09-decisions/adr-approval-record.md` and index summaries. | ADR Change History and review records. | `09-decisions/` records approval and review; it does not own ADR content. |
| Project Decisions, Assumptions, Constraints, Open Questions | `01-business/assumptions-and-constraints.md` registers. | Index summaries and document references. | Register Change History. | Do not create, renumber, or resolve an item in a derived document. |
| Requirements and identifiers | The source requirement documents (`BP`, `BR`, `PR`). | Traceability reviews, index summaries, design references. | Review records and source Change History. | Preserve identifiers and their meanings. A review does not create a requirement. |
| Verification obligations | `06-technical-design/testing-strategy-and-technical-verification.md` and the `08-testing/` documents for their respective artifacts. | Index summaries and readiness summaries. | Testing and review Change History. | Do not claim execution from a design document. |
| Change History | The document's own Change History. | Index summaries may cite it. | It is the historical record itself. | Append only. Never rewrite an earlier row. |

#### 5.4.1 Manual versus generated representations

- **Manual authoritative records:** Project Owner approval records, file metadata, Change History, decision records, registers, and the stage-dependency table.
- **Derived representations:** Mermaid diagrams, repeated dependency statements, index status counts, folder descriptions, readiness summaries, and handover summaries. These must agree with the authoritative source.
- **Generated or validated representations:** Inventory counts, status totals, link results, anchor results, metadata checks, and change-history checks can be produced by the validator. The validator reports; it does not correct.
- **Historical representations:** Change History rows and earlier index revisions. They are not rewritten to match later state.

Where a derived representation and its source disagree, the source is authoritative, and the disagreement is a documentation defect to report. No derived representation is deleted merely to avoid duplication.

### 5.5 Documentation Validation and Status Reporting

#### 5.5.1 Existing tooling assessment

The repository contains documentation and Git metadata only. Before this phase, it contained no documentation scripts, no documentation tests, no Markdown tooling configuration, and no CI workflow. The validator below is therefore a new independent tool. It is not part of the MIZAN application.

#### 5.5.2 Validator

The read-only validator is `scripts/docs/validate_docs.py`. It reads the documentation tree and writes a report to standard output. It never edits a document, changes metadata, approves anything, moves a file, or resolves an Open Question.

Commands:

```bash
python3 scripts/docs/validate_docs.py
python3 scripts/docs/validate_docs.py --format json
python3 scripts/docs/validate_docs.py --format both
python3 -m unittest discover -s scripts/docs/tests -v
```

Exit codes:

| Code | Meaning |
| :---: | :--- |
| `0` | No validation errors. Warnings may still be present. |
| `1` | At least one validation error. |
| `2` | Invalid invocation or unreadable documentation root. |

The human report and the JSON report separate five things:

1. **Folder approval:** reported as `not_evaluated` for every folder. The validator does not infer folder approval from file metadata, from an index summary, or from the approval rows inside files. It points to the Project Owner approval record.
2. **File metadata:** the status declared by each file, with counts and metadata issues.
3. **Project Owner approval rows:** Change History rows whose author is exactly `Project Owner` and whose status cell starts with `Approved`. They are reported as records only.
4. **Approval claims by other roles:** Change History rows marked `Approved` whose author is not `Project Owner`, for example `Documentation / Coding Agent`. These are claims by that role. They are not Project Owner approval.
5. **Proposed decisions:** documents that mention proposed material, reported as mentions only, not as approvals.

The validator reports a metadata/history review finding in two forms:

| Finding kind | Condition | Meaning |
| :--- | :--- | :--- |
| `owner_approval_against_pending_metadata` | The last Change History row is a Project Owner `Approved` row, and file metadata is not `Approved`. | The file declares a pending state while a Project Owner approval row stands without a later revision row. |
| `owner_approval_before_later_revision` | A Project Owner `Approved` row exists, a later Change History row exists, and file metadata is not `Approved`. | The approval covers an earlier revision only. It is not approval of the current revision. |

A finding is a review item, not an error and not a correction. The validator never changes metadata to resolve it.

Checks:

- Markdown inventory, files missing from the index, and index entries pointing to missing files.
- Required metadata, optional metadata when present, and invalid status combinations.
- Missing Change History sections and likely metadata/history approval conflicts.
- Relative Markdown links and local anchors, with file and line.
- Expected ten folders, unexpected folders, and empty folders.

Warnings are findings that need human review, not automatic corrections. The validator does not decide whether a Project Owner approval exists.

#### 5.5.3 Known parser limitations

The validator uses the Python standard library and a small line-based parser. It is not a Markdown renderer. These limits are known and accepted:

- **Link targets:** a destination is read up to its balanced closing parenthesis, so `file_(draft).md` works. A destination split across lines is not read.
- **Link text:** one level of brackets in the link text is handled. Reference-style links (`[text][ref]`), footnotes, and link definitions in a separate block are not checked.
- **Images:** image syntax (`![alt](src)`) is ignored, so image targets are not validated.
- **Anchors:** slugs are approximated. Lowercasing, space-to-hyphen conversion, removal of inline code markers, emphasis markers, punctuation, and inline HTML tags, and duplicate suffixes (`-1`, `-2`) are handled. Headings inside fenced code blocks are skipped. HTML anchors, emoji shortcodes, and non-ASCII transliteration are not handled, and GitHub Markdown compatibility is not claimed.
- **Fenced code:** only triple-backtick fences are recognised. Tilde fences and fences inside list items are not handled.
- **Tables:** a Change History row is read only when it starts with a backticked or bare `YYYY-MM-DD` date and holds at least four cells. Multi-line cells are not joined.
- **Metadata:** a field is read only from a table row of the form `| **Field** | value |`. The first matching row in the file wins, so a repeated field later in the file is not reported.
- **HTML and MDX:** HTML blocks and JSX components are not parsed.

A limitation is not a defect in the documentation. When a limitation could hide a real problem, check the file by hand.

### 5.6 Index Responsibilities and Safe Changes

The index remains the central entry point. Its responsibilities are separated as follows:

| Responsibility | Current home | Long-term owner |
| :--- | :--- | :--- |
| Navigation to documents | `DOCUMENTATION_INDEX.md` | Index |
| Folder inventory and status totals | `DOCUMENTATION_INDEX.md` | Index summary, validated or generated from files |
| Approval and status interpretation | This document | This governance reference, once approved |
| Folder reading paths and boundaries | This document | This governance reference, once approved |
| Writing, structure, traceability, and approval standards | `DOCUMENTATION_STANDARDS.md` | Standards |
| Machine-readable status report | `scripts/docs/validate_docs.py` | Validator output |

Safe changes applied in this phase:

- Added this governance reference and linked it from the index.
- Updated the index's current inventory counts to include this root reference.
- Added the validator outside `docs/`.

Not applied, because it would change the approved navigation baseline and needs Project Owner review:

- Removing duplicated status tables from the index in favour of a generated summary.
- Replacing the index's approval explanations with a short pointer to this document.
- Splitting the index into multiple navigation files.

These are recommendations for a later, separately reviewed change.

### 5.7 Status of This Governance Model

This model is proposed. It does not change:

- any `Document Status`, `Approval State`, or `Approval Authority`;
- any folder approval or historical approval row;
- any ADR status, including `ADR-006` to `ADR-010`;
- any Open Question, including `OQ-027`, or any assumption, including `ASM-001`;
- any requirement, identifier, stage, milestone, gate, or project phase;
- any implementation authorization.

The Project Owner may accept, reject, or revise it. Until then, readers should use it as a proposed interpretation aid, not as an approval.

---

## 6. Assumptions and Open Questions

No new assumption or Open Question is created. This document proposes a governance model and preserves every existing register entry as recorded. Existing unresolved items, including `ASM-001` and `OQ-027`, remain open in their existing homes.

---

## 7. References

- [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md) — Central navigation, inventory, and status summary.
- [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) — Writing, structure, traceability, change-management, and approval standards.
- [architecture-review-record.md](./09-decisions/architecture-review-record.md) — Recorded architecture review findings.
- [adr-approval-record.md](./09-decisions/adr-approval-record.md) — Recorded ADR status and approval position.
- [delivery-roadmap-and-milestones.md](./10-delivery/delivery-roadmap-and-milestones.md) — Stage sequence and §5.5 stage-dependency table.
- [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) — Central decision, assumption, constraint, and Open Question registers.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the documentation governance and reading-path reference. Defines the four approval records, a source-of-truth matrix, folder approval and revision-scope interpretation, reading paths for all ten folders, the documentation boundary and responsibility matrix, information ownership and duplication rules, and the read-only validator's reporting model. Proposes no approval, resolves no Open Question, changes no ADR status or metadata, and creates no identifier. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Targeted remediation of approval-record interpretation, revision identity, validator classification, parsing limitations, and test coverage. §5.1.2 now cites `Q-1` to `Q-3` as in-document proposed entries in `run-comparison-design.md` §3.9 with no register identifier. §5.1.3 now separates a documented withdrawal from a deletion and from an absent record, and states that only a row authored exactly `Project Owner` counts as Project Owner approval. New §5.1.5 states that a date does not identify a revision and that a later row starts a new revision. §5.5.2 now separates Project Owner approval rows, approval claims by other roles, and two review findings, and keeps folder approval `not_evaluated`. New §5.5.3 records the parser limitations. No approval, metadata, Change History row, ADR status, Open Question, or Project Decision changed. |
| `2026-12-22` | `Approved` | Project Owner | Project Owner approved the current revision of this governance reference. `Document Status` changed from `Draft / Pending Review` to `Approved`, `Approval State` from `Pending Review` to `Approved`, and `Approval Authority` from `Project Owner (Pending Review)` to `Project Owner (Approved)`. This row approves the revision it describes and no later revision. No folder approval record, ADR, Open Question, assumption, Project Decision, constraint, or implementation authorization changed, and no other document changed. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
