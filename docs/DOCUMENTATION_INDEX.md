# MIZAN Documentation Index

## 1. Purpose

This document serves as the central navigation hub for the **MIZAN** documentation workspace. It presents the project overview, records the documentation roadmap across the nine existing documentation domains, establishes the documentation status lifecycle, provides navigation to every authored artifact, and records the established baseline project decisions.

## 2. Scope

**In Scope:**
- High-level orientation for the MIZAN project during the documentation and discovery phase.
- Mapping of the nine existing directories under `docs/` (`01-business` through `09-delivery`).
- Navigation to every document that currently exists, with its actual status.
- Summary of established baseline project decisions.

**Out of Scope:**
- Authoring domain content (business, domain, product, architecture, data architecture, technical design).
- Application implementation, Python modules, PostgreSQL schemas, FastAPI endpoints, Typer commands, Docker configurations, or synthetic datasets.
- Renaming directories or files, or deciding the canonical name of a document (`OQ-027`).

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-19` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

> `[Verified Fact]` **Re-review required.** This index was revised on `2026-12-19` after approval, because it had gone stale: it described the workspace as empty and did not list the documents that now exist. The revision changes navigation and status reporting only. It changes no project decision, no requirement, and no Open Question status. Project Owner re-review is required to confirm the revision (§8).

## 4. Context

`[Verified Fact]` Inspection of the workspace on `2026-12-19` found **42 Markdown files** under `docs/`: 40 documents in the domain folders, plus this index and the Documentation Standards. Five directories contain documents. Four are empty, and one further directory exists outside the nine-domain roadmap:

| Directory | Authored documents | Directory state |
| :--- | :---: | :--- |
| `01-business` | 8 | Populated |
| `02-domain` | 4 | Populated |
| `03-product` | 4 | Populated |
| `04-architecture` | 5 | Populated |
| `05-data-architecture` | 5 | Populated |
| `06-technical-design` | 14 | Populated |
| `06-reliability-security` | 0 | **Empty** — no reliability or security document authored yet |
| `07-testing` | 0 | **Empty** — verification currently lives in `06-technical-design` |
| `08-decisions` | 0 | **Empty** — ADRs are recorded in `04-architecture` |
| `09-delivery` | 0 | **Empty** — no delivery document authored yet |
| `05-technical-design` (not in the roadmap) | 0 | **Empty** — superseded in practice by `06-technical-design`; naming decision open (see §5.B) |

`[Verified Fact]` The earlier statement that the workspace contained nine **empty** directories with **no** authored documents is no longer true and has been removed. Two directory facts remain open and are recorded, not resolved: the unused `05-technical-design` directory, and the placement of ADR records outside `08-decisions/`. Both are governance questions for the Project Owner; this index does not rename or move anything.

All documentation in this workspace must follow the governance, epistemic classification, traceability, and approval rules defined in [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md).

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
- **Current Project Phase:** `[Verified Fact]` **Documentation and Discovery Phase**. No application code or production infrastructure has been built.

#### Business Discovery Integrity Notice

> `[Verified Fact]` **Case-Study Scope & Discovery Status:**
> - **Northstar Commerce** is a fictional case study.
> - Its operational processes and financial problems are designed scenario material, documented in `01-business/` and `02-domain/`.
> - No stakeholder interviews or actual business discovery evidence have been collected.
> - Business documents distinguish designed scenario assumptions from verified external research, and do not invent interview findings or quantitative business metrics.

---

### B. Documentation Roadmap

The documentation workspace uses the nine existing directories under `docs/` as the authoritative structure. The diagram below shows the **actual** current content.

```mermaid
flowchart TD
    D0["Root: DOCUMENTATION_INDEX.md · DOCUMENTATION_STANDARDS.md"]
    D1["01-business: 8 documents · Draft (company-profile Approved)"]
    D2["02-domain: 4 documents · Draft"]
    D3["03-product: 4 documents · Draft"]
    D4["04-architecture: 5 documents · Draft (ADR-001–ADR-010)"]
    D5["05-data-architecture: 5 documents · Draft"]
    D6["06-technical-design: 14 documents · 13 Approved, 1 Draft"]
    D7["07-testing: empty · testing covered inside 06-technical-design"]
    D8["08-decisions: empty · ADRs live in 04-architecture"]
    D9["09-delivery: empty · not yet authored"]
    D10["05-technical-design · 06-reliability-security: empty"]

    D0 --> D1
    D1 --> D2
    D2 --> D3
    D3 --> D4
    D1 --> D4
    D4 --> D5
    D5 --> D6
    D4 --> D6
    D3 --> D6
    D6 --> D7
    D6 --> D8
    D7 --> D9
```

#### 1. `01-business` (8 documents)

- **Purpose:** Establishes the fictional case-study boundaries for Northstar Commerce, business context and operating model, stakeholders, current-state financial workflow, pain points and business problems (`BP-NNN`), goals and KPIs, business requirements (`BR-NNN`), and the centralized Project Decision / Assumption / Constraint / Open Question registers.
- **Documents:**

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

- **Naming note:** earlier versions of this index listed a planned file named `assumptions-constraints-and-open-questions.md`. The register exists as `assumptions-and-constraints.md`. The canonical path question remains `OQ-027` and is not resolved here.

#### 2. `02-domain` (4 documents)

- **Purpose:** Defines domain language, conceptual reconciliation concepts, Conservative Matching semantics, and discrepancy/exception classification principles.
- **Documents:**

| Document | Status | Description |
| :--- | :--- | :--- |
| [domain-glossary.md](./02-domain/domain-glossary.md) | `Draft` | Canonical terminology and glossary distinctions. |
| [reconciliation-domain-model.md](./02-domain/reconciliation-domain-model.md) | `Draft` | Conceptual entities, boundaries, comparison units, dispositions, 12 invariants, preserved cardinality conflict. |
| [conservative-matching-rules.md](./02-domain/conservative-matching-rules.md) | `Draft` | Conservative Matching principles and preserved conflict notes. |
| [discrepancy-and-exception-taxonomy.md](./02-domain/discrepancy-and-exception-taxonomy.md) | `Draft` | Discrepancy and exception categories, separation principles. |

#### 3. `03-product` (4 documents)

- **Purpose:** Defines product vision, MVP scope and capabilities (`CAP-NNN`), product requirements (`PR-NNN`), and user journeys.
- **Documents:**

| Document | Status | Description |
| :--- | :--- | :--- |
| [product-vision-and-principles.md](./03-product/product-vision-and-principles.md) | `Draft` | Vision, principles, non-goals framing. |
| [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md) | `Draft` | MVP scope, 39 document-local capabilities (`CAP-001`–`CAP-039`), exclusions, risks. |
| [product-requirements.md](./03-product/product-requirements.md) | `Draft` | 70 product requirements (`PR-001`–`PR-070`), maturity, traceability, OQ dependency register. |
| [user-personas-and-journeys.md](./03-product/user-personas-and-journeys.md) | `Draft` | Personas and journeys; interaction model open (`OQ-006`). |

#### 4. `04-architecture` (5 documents)

- **Purpose:** Defines the Modular Monolith architecture, components, data flow, system context, and architecture decision records.
- **Documents:**

| Document | Status | Description |
| :--- | :--- | :--- |
| [architecture-overview.md](./04-architecture/architecture-overview.md) | `Draft` | Architecture principles and component overview. |
| [system-context-and-boundaries.md](./04-architecture/system-context-and-boundaries.md) | `Draft` | System boundary and in/out-of-scope capabilities. |
| [component-architecture.md](./04-architecture/component-architecture.md) | `Draft` | 15 components, including 14. Reprocessing and Comparison. |
| [data-flow-and-processing-architecture.md](./04-architecture/data-flow-and-processing-architecture.md) | `Draft` | Stages A–L, boundary flow, stage K comparison, failure paths. |
| [architecture-decisions.md](./04-architecture/architecture-decisions.md) | `Draft` | `ADR-001`–`ADR-005` recorded; `ADR-006`–`ADR-010` **Proposed**. |

#### 5. `05-data-architecture` (5 documents)

- **Purpose:** Defines conceptual data layers, the canonical data model (including Input Snapshot), source ingestion, persistence responsibilities, and lineage and provenance.
- **Documents:**

| Document | Status | Description |
| :--- | :--- | :--- |
| [data-architecture-overview.md](./05-data-architecture/data-architecture-overview.md) | `Draft` | Layers, data domains, lifecycle, requirement coverage. |
| [canonical-data-model.md](./05-data-architecture/canonical-data-model.md) | `Draft` | Source and processing entities including Input Snapshot (§5.2), relationships, invariants. |
| [source-data-and-ingestion-model.md](./05-data-architecture/source-data-and-ingestion-model.md) | `Draft` | File intake, preservation, extraction, validation, snapshots. |
| [persistence-and-storage-design.md](./05-data-architecture/persistence-and-storage-design.md) | `Draft` | Conceptual persistence responsibilities and retention constraints. |
| [data-lineage-and-provenance.md](./05-data-architecture/data-lineage-and-provenance.md) | `Draft` | Lineage chains A–L, provenance, historical lineage. |

#### 6. `06-technical-design` (14 documents)

- **Purpose:** Implementation-ready technical design: physical database, contracts, ingestion, canonical processing, matching, execution, exceptions, persistence and run management, comparison, interfaces, error handling, testing, and synthetic data generation.
- **Documents:**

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
| [run-comparison-design.md](./06-technical-design/run-comparison-design.md) | `Draft` | Preconditions, stable outcome identity, four classifications, persistence, verification. |
| [api-and-cli-design.md](./06-technical-design/api-and-cli-design.md) | `Approved` | Interface roles and capabilities; surface open (`OQ-006`). |
| [error-handling-and-idempotency-design.md](./06-technical-design/error-handling-and-idempotency-design.md) | `Approved` | Error taxonomy, failure handling, idempotency intent. |
| [testing-strategy-and-technical-verification.md](./06-technical-design/testing-strategy-and-technical-verification.md) | `Approved` | Levels, verification areas, all 12 domain invariants, comparison scenarios. |
| [synthetic-data-generator-design.md](./06-technical-design/synthetic-data-generator-design.md) | `Approved` | Supporting document: synthetic scenario generation. |

#### 7. `07-testing` (0 documents)

- **Status:** Empty. Test scenarios (`TC-NNN`) are not yet authored. Verification is currently specified in `06-technical-design/testing-strategy-and-technical-verification.md`.
- **Open governance note:** none of the authored documents uses a `TC-NNN` identifier. The convention question is recorded in [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) §5.6.

#### 8. `08-decisions` (0 documents)

- **Status:** Empty. Architecture decision records are maintained in [architecture-decisions.md](./04-architecture/architecture-decisions.md), not in this directory. The directory/home mismatch is recorded and not resolved here.

#### 9. `09-delivery` (0 documents)

- **Status:** Empty. No delivery roadmap, risk register, or readiness checklist has been authored.

#### Also empty

- `05-technical-design` — no documents; the technical design lives in `06-technical-design`. Recorded, not resolved.
- `06-reliability-security` — no documents; reliability and security content currently lives inside the technical design documents.

---

### C. Documentation Status

All MIZAN documentation uses the six lifecycle statuses below. **No document may be marked `Approved` unless the Project Owner has explicitly approved it.**

| Status | Definition |
| :--- | :--- |
| **Planned** | Expected document identified in the roadmap; file does not yet exist on disk. |
| **In Progress** | Authoring is actively underway; incomplete sections remain. |
| **Draft** | Complete version authored by contributor/agent, awaiting review. |
| **Under Review** | Submitted to the Project Owner for formal evaluation and feedback. |
| **Approved** | Explicitly reviewed and approved by the **Project Owner** as authoritative baseline documentation. |
| **Superseded** | Replaced by a newer approved document or decision record; retained for historical traceability. |

`[Verified Fact]` **Observed status wording differs from this table.** Documents use three forms in their own Status section:

| Observed `Document Status` | Count | Meaning |
| :--- | :---: | :--- |
| `Approved` | 16 | Formally approved by the Project Owner. |
| `Draft` | 11 | Authored, awaiting review. |
| `Draft / Pending Review` | 15 | Authored, awaiting review, with an explicit `Approval State` of `Pending Review`. |

`[Verified Fact]` `Draft / Pending Review` is not one of the six lifecycle statuses above; it is a combined label used by later documents. The two labels carry the same lifecycle position (**awaiting review, not approved**). Standardising the wording is a documentation-governance change and is left to the Project Owner; this index reports both forms rather than converting them.

`[Verified Fact]` Seven documents do not carry an `Approval State` row: `company-profile.md`, `business-context-and-operating-model.md`, `stakeholders-and-responsibilities.md`, `current-state-financial-workflow.md`, `pain-points-and-business-problems.md`, this index, and the Documentation Standards. The field was introduced later. Adding it to an `Approved` document is an approval-scope change, so it is recorded here and not applied.

---

### D. Navigation

Every authored document is listed above in §5.B by directory. Cross-cutting entry points:

| Need | Start here |
| :--- | :--- |
| Governance, labels, traceability rules | [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) |
| Business problem → requirement chain | [pain-points-and-business-problems.md](./01-business/pain-points-and-business-problems.md) → [business-requirements.md](./01-business/business-requirements.md) → [product-requirements.md](./03-product/product-requirements.md) |
| Decided scope and MVP capabilities | [product-scope-and-mvp.md](./03-product/product-scope-and-mvp.md) |
| Decisions, including Proposed ADRs | [architecture-decisions.md](./04-architecture/architecture-decisions.md) |
| Every unresolved question | [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) §9 |
| Data model and snapshot | [canonical-data-model.md](./05-data-architecture/canonical-data-model.md) |
| Run comparison behavior | [run-comparison-design.md](./06-technical-design/run-comparison-design.md) |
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

## 6. Assumptions and Open Questions

- `[Assumption][ASM-001]` The nine existing directories (`01-business` through `09-delivery`) represent the complete top-level documentation taxonomy intended by the Project Owner.
- `[Assumption][ASM-002]` In the fictional Northstar Commerce scenario, specific operational reconciliation problems exist across independent financial records and require investigation tooling; these are designed scenario cases, not verified incidents.
- `[Open Question][OQ-003]` What specific fictional operational details should define Northstar Commerce's initial workflow in `01-business/` and `02-domain/`?
- `[Open Question][OQ-004]` What exact business rules, tolerance boundaries (if any), and ambiguity criteria constitute **Conservative Matching**? This question limits the Run Comparison identity component list, not the comparison mechanism.
- `[Open Question][OQ-005]` What synthetic dataset volume, schema shapes, and discrepancy patterns should be modeled?
- `[Open Question][OQ-006]` **Finance Operations Interaction Model:** How will Finance Operations interact with MIZAN? No CLI use and no web dashboard are assumed.
- `[Open Question][OQ-007]` **Scenario Problem Severity, Frequency & Impact:** What are the frequency, severity, financial impact, and operational consequences of discrepancies in the scenario?
- `[Open Question][OQ-027]` **Register file path alignment:** the register exists at `assumptions-and-constraints.md`. The canonical path is undecided; no file is renamed and no identifier is reassigned.

All `OQ-001`–`OQ-027` remain open. The complete register is [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) §9.

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) — Documentation principles, integrity rules, epistemic classifications, document structure, traceability conventions, and review/approval lifecycle.
- [assumptions-and-constraints.md](./01-business/assumptions-and-constraints.md) — Project Decisions, Assumptions, Constraints, and Open Questions registers.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/DOCUMENTATION_INDEX.md` with Project Overview, Documentation Roadmap across `01-business` through `09-delivery`, Status lifecycle definitions, Navigation table, and Established Baseline Project Decisions summary. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined classification of intended purpose (`Project Decision`), scenario problems (`Assumption`), and severity/frequency/impact (`Open Question`); added Business Discovery Integrity Notice; expanded `01-business` roadmap separation; and reframed `OQ-006` so Finance Operations interaction/interface choices remain open without assuming CLI usage or deciding a web dashboard. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Updated navigation and roadmap status for `01-business/company-profile.md` (`Approved` per Project Owner approval) and added `01-business/business-context-and-operating-model.md` (`Draft`). |
| `2026-12-16` | `Approved` | Project Owner | Approved `docs/DOCUMENTATION_INDEX.md` and updated status entries for `DOCUMENTATION_INDEX.md` and `DOCUMENTATION_STANDARDS.md` to `Approved`. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review. Rebuilt §4 and §5.B–§5.D from the actual workspace: removed the stale claim of nine empty directories with no authored documents; listed all 42 documents with their real statuses across the populated directories; recorded the empty directories, the unused `05-technical-design`, and the ADR home mismatch without renaming anything; reported the three observed status wordings and the seven documents without an `Approval State` row; corrected the register link to `assumptions-and-constraints.md` while keeping `OQ-027` unresolved. The Project Decision summary is unchanged. No decision, requirement, or Open Question status changed. Project Owner re-review required. |
