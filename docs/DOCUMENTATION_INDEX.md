# MIZAN Documentation Index

## 1. Purpose

This document serves as the central navigation hub for the **MIZAN** documentation workspace. It presents the project overview, defines the documentation roadmap across all nine existing documentation domains, establishes the documentation status lifecycle, provides navigation to existing and planned artifacts, and records the established baseline project decisions.

## 2. Scope

**In Scope:**
- High-level orientation for the MIZAN project during the documentation and discovery phase.
- Mapping and sequencing of the nine existing directories under `docs/` (`01-business` through `09-delivery`).
- Navigation to created foundation documents and tracking of expected planned paths.
- Summary of established baseline project decisions.

**Out of Scope:**
- Authoring domain content (`01-business/` Company Profile, `02-domain/` domain models, `03-product/` requirements, etc.).
- Application implementation, Python modules, PostgreSQL schemas, FastAPI endpoints, Typer commands, Docker configurations, or synthetic datasets.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

## 4. Context

`[Verified Fact]` Inspection of the existing workspace confirmed the presence of nine empty documentation directories under `docs/`: `01-business`, `02-domain`, `03-product`, `04-architecture`, `05-technical-design`, `06-reliability-security`, `07-testing`, `08-decisions`, and `09-delivery`. No domain documents have been authored yet.

All documentation in this workspace must follow the governance, epistemic classification, traceability, and approval rules defined in [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md).

---

## 5. Main Content

### A. Project Overview

- **What MIZAN Is:** `[Project Decision]` MIZAN is a proposed, documentation-first **Financial Reconciliation & Investigation Engine** created around a fictional mid-sized Egyptian B2C e-commerce enterprise case study named **Northstar Commerce**.
- **Intended Purpose & Problem Framing:**
  - `[Project Decision]` **Intended Purpose:** MIZAN is intended to reconcile financial records across independent business systems—initially scoped around the business workflow **Orders → Payments → Gateway Settlements → Bank Transactions**—and help Finance Operations investigate unmatched or inconsistent transactions.
  - `[Assumption]` **Scenario Problem Premise:** The existence of specific operational reconciliation problems within the fictional **Northstar Commerce** scenario is treated as an unverified scenario assumption until explicitly defined during Business Discovery (`01-business/`).
  - `[Open Question]` **Severity, Frequency & Impact:** The actual frequency, severity, financial impact, and operational consequences of reconciliation discrepancies in the Northstar Commerce scenario remain Open Questions until supported by scenario evidence.
- **Intended Users:**
  - **Primary User:** `[Project Decision]` **Finance Operations** (the primary business user group intended to investigate unmatched or inconsistent transactions; how Finance Operations will interact with MIZAN remains an Open Question for Product Discovery).
  - **Secondary Technical Users:** `[Project Decision]` **Data Engineers and Data Teams** (the secondary technical user group for pipeline operations, data integration, and technical validation).
- **Current Project Phase:** `[Verified Fact]` **Documentation and Discovery Phase**. No application code or production infrastructure has been built.

#### Business Discovery Integrity Notice

> `[Verified Fact]` **Case-Study Scope & Discovery Status:**
> - **Northstar Commerce** is a fictional case study.
> - Its operational processes and financial problems have not yet been fully defined.
> - No stakeholder interviews or actual business discovery evidence have been collected.
> - Future business documents (`01-business/`) must explicitly distinguish designed scenario assumptions from verified external research, and must never invent interview findings or quantitative business metrics.

---

### B. Documentation Roadmap

The documentation workspace uses the nine existing directories under `docs/` as the authoritative structure.

```mermaid
flowchart TD
    D0["Root Foundation: DOCUMENTATION_INDEX.md & DOCUMENTATION_STANDARDS.md"]
    D1["01-business: Business Context & Problems"]
    D2["02-domain: Domain Language & Matching Semantics"]
    D3["03-product: Product Scope & Requirements"]
    D8["08-decisions: Architecture & Project Decision Records"]
    D4["04-architecture: Modular Monolith & Pipelines"]
    D6["06-reliability-security: Integrity, Audit & Security"]
    D5["05-technical-design: Schemas, Engines & Contracts"]
    D7["07-testing: Verification & Synthetic Scenarios"]
    D9["09-delivery: Roadmap & Readiness Gates"]

    D0 --> D1
    D1 --> D2
    D1 --> D8
    D2 --> D3
    D3 --> D4
    D8 --> D4
    D4 --> D6
    D3 --> D5
    D4 --> D5
    D6 --> D5
    D8 --> D5
    D3 --> D7
    D5 --> D7
    D6 --> D7
    D7 --> D9
    D4 --> D9
```

#### 1. `01-business`
- **Purpose:** Establishes the fictional case-study boundaries for Northstar Commerce, business context and operating model, stakeholder roles, current-state financial workflow, pain points and business problems (`BP-NNN`), business goals and KPIs, business requirements (`BR-NNN`), and business-discovery assumptions, constraints, and open questions—kept cleanly separated across focused documents.
- **Questions It Should Answer:**
  - Who is Northstar Commerce in this fictional scenario, what are the scenario boundaries, and what operating model governs its e-commerce activities?
  - Which stakeholders exist, and what are their respective responsibilities?
  - How does the current-state financial workflow operate across **Orders → Payments → Gateway Settlements → Bank Transactions**?
  - What pain points and business problems (`BP-NNN`) exist in the scenario, and what business goals, KPI criteria, and business requirements (`BR-NNN`) follow from them?
  - Which statements are designed scenario assumptions, hard constraints, or unresolved open questions versus verified external research?
- **Expected Documents:**
  - [company-profile.md](./01-business/company-profile.md) (`Approved`) — Company profile and scenario boundaries
  - [business-context-and-operating-model.md](./01-business/business-context-and-operating-model.md) (`Draft`) — Business context and operating model
  - `docs/01-business/stakeholders-and-responsibilities.md` (`Planned`) — Stakeholders and their responsibilities
  - `docs/01-business/current-state-financial-workflow.md` (`Planned`) — Current-state financial workflow
  - `docs/01-business/pain-points-and-business-problems.md` (`Planned`) — Pain points and business problems (`BP-NNN`)
  - `docs/01-business/business-goals-and-kpis.md` (`Planned`) — Business goals and KPIs
  - `docs/01-business/business-requirements.md` (`Planned`) — Business requirements (`BR-NNN`)
  - `docs/01-business/assumptions-constraints-and-open-questions.md` (`Planned`) — Assumptions, constraints, and open questions
- **Dependencies:** Root documentation foundation (`DOCUMENTATION_INDEX.md`, `DOCUMENTATION_STANDARDS.md`).

#### 2. `02-domain`
- **Purpose:** Defines the domain glossary, canonical reconciliation concepts, transaction lifecycle states, **Conservative Matching** semantics, and discrepancy/exception classification principles without introducing premature implementation details.
- **Questions It Should Answer:**
  - What exact meaning do terms such as Order, Payment, Gateway Settlement, Bank Transaction, Match, Discrepancy, and Evidence carry?
  - What distinguishes a confirmed match from an ambiguous or unmatched case under Conservative Matching?
  - How are discrepancies categorized for investigation while preserving unexplained cases honestly?
- **Expected Documents (`Planned`):**
  - `docs/02-domain/domain-glossary.md`
  - `docs/02-domain/reconciliation-domain-model.md`
  - `docs/02-domain/conservative-matching-rules.md`
  - `docs/02-domain/discrepancy-and-exception-taxonomy.md`
- **Dependencies:** `01-business`.

#### 3. `03-product`
- **Purpose:** Translates business requirements and domain rules into product scope, MVP boundaries for the **Local Developer Tool** using **Synthetic Financial Data**, product requirements (`PR-NNN`), and Finance Operations / Data Engineering investigation workflows.
- **Questions It Should Answer:**
  - What capabilities belong in the initial Local Developer Tool versus future operational phases?
  - How will Finance Operations interact with MIZAN to inspect reconciliation results and investigate exceptions (interface choice intentionally open for Product Discovery), and how will Data Engineers operate technical workflows?
  - What characteristics must synthetic datasets satisfy to mirror the intended workflow?
- **Expected Documents (`Planned`):**
  - `docs/03-product/product-vision-and-scope.md`
  - `docs/03-product/product-requirements.md`
  - `docs/03-product/investigation-workflows-and-ux.md`
  - `docs/03-product/synthetic-data-requirements.md`
- **Dependencies:** `01-business`, `02-domain`, and baseline `08-decisions`.

#### 4. `04-architecture`
- **Purpose:** Defines MIZAN's **Modular Monolith** architecture, module boundaries, dependency direction rules, data-processing flow across Polars and PostgreSQL, interface boundaries for FastAPI and Typer, and local Docker runtime topology.
- **Questions It Should Answer:**
  - How is the Modular Monolith partitioned into cohesive, decoupled modules?
  - How do data ingestion, conservative matching, exception generation, and investigation persistence flow end-to-end?
  - How does the Local Developer Tool architecture support future evolution without premature distributed complexity?
- **Expected Documents (`Planned`):**
  - `docs/04-architecture/system-architecture-overview.md`
  - `docs/04-architecture/modular-monolith-boundaries.md`
  - `docs/04-architecture/data-flow-and-reconciliation-pipeline.md`
  - `docs/04-architecture/local-deployment-and-evolution.md`
- **Dependencies:** `02-domain`, `03-product`, `08-decisions`.

#### 5. `05-technical-design`
- **Purpose:** Produces implementation-ready technical specifications (`TD-NNN`) for the canonical data model, PostgreSQL schema design, Polars ingestion/transformation pipelines, matching and investigation engine logic, FastAPI/Typer contracts, and synthetic data generation design.
- **Questions It Should Answer:**
  - What logical and relational structures represent orders, payments, settlements, bank transactions, match results, and investigation evidence?
  - How are monetary precision, deterministic matching steps, and rule evaluations structured in Python/Polars/PostgreSQL?
  - What CLI commands (Typer) and API contracts (FastAPI) are needed to expose approved reconciliation and investigation capabilities?
- **Expected Documents (`Planned`):**
  - `docs/05-technical-design/canonical-data-model.md`
  - `docs/05-technical-design/postgresql-schema-design.md`
  - `docs/05-technical-design/ingestion-and-polars-processing-design.md`
  - `docs/05-technical-design/matching-and-investigation-engine-design.md`
  - `docs/05-technical-design/api-and-cli-contracts.md`
  - `docs/05-technical-design/synthetic-data-generator-design.md`
- **Dependencies:** `03-product`, `04-architecture`, `06-reliability-security`, `08-decisions`.

#### 6. `06-reliability-security`
- **Purpose:** Defines financial data integrity guarantees, run idempotency, audit trails for investigation evidence, observability, and data handling/security practices appropriate for local development and future environments.
- **Questions It Should Answer:**
  - How does MIZAN prevent duplicate ingestion, silent arithmetic loss, or non-deterministic matching outcomes?
  - How are reconciliation runs and match/unmatch rationales logged for auditability?
  - What data handling, validation, and local container security boundaries apply?
- **Expected Documents (`Planned`):**
  - `docs/06-reliability-security/data-integrity-and-idempotency.md`
  - `docs/06-reliability-security/auditability-and-observability.md`
  - `docs/06-reliability-security/security-and-data-handling.md`
- **Dependencies:** `02-domain`, `03-product`, `04-architecture`.

#### 7. `07-testing`
- **Purpose:** Defines the verification strategy (`TC-NNN`) covering Pytest unit/integration tests, Hypothesis property-based invariants, reconciliation scenario catalogs, and synthetic data validation criteria.
- **Questions It Should Answer:**
  - How do we verify Conservative Matching invariants (such as zero false-positive matches on ambiguous inputs) using Pytest and Hypothesis?
  - Which reconciliation edge cases across Orders → Payments → Gateway Settlements → Bank Transactions must be verified?
  - What defines passing acceptance criteria before implementation milestones close?
- **Expected Documents (`Planned`):**
  - `docs/07-testing/test-strategy.md`
  - `docs/07-testing/reconciliation-test-scenarios.md`
  - `docs/07-testing/property-based-and-synthetic-verification.md`
- **Dependencies:** `02-domain`, `03-product`, `05-technical-design`, `06-reliability-security`.

#### 8. `08-decisions`
- **Purpose:** Maintains immutable Architecture and Project Decision Records (`ADR-NNN`) documenting context, options considered, explicit rationale, and trade-offs for foundational and emerging decisions.
- **Questions It Should Answer:**
  - Why were baseline choices (Modular Monolith, Conservative Matching, Local Developer Tool, Synthetic Data, intended stack) adopted, and what trade-offs do they entail?
  - What subsequent technical or schema decisions were evaluated and approved or superseded?
- **Expected Documents (`Planned`):**
  - `docs/08-decisions/adr-index.md`
  - `docs/08-decisions/adr-001-modular-monolith-architecture.md`
  - `docs/08-decisions/adr-002-conservative-matching-philosophy.md`
  - `docs/08-decisions/adr-003-local-developer-tool-and-synthetic-data.md`
  - `docs/08-decisions/adr-004-baseline-technology-stack.md`
- **Dependencies:** Informed by `01-business`, `02-domain`, `03-product`, and `04-architecture`; governs downstream design.

#### 9. `09-delivery`
- **Purpose:** Tracks phased delivery milestones, cross-domain dependencies, open risks, and readiness checklists gating the transition from documentation/discovery to implementation.
- **Questions It Should Answer:**
  - In what sequence should documentation waves and later implementation increments proceed?
  - What open risks or unresolved questions block implementation readiness?
  - Have all traceability links and Project Owner approvals been satisfied before coding begins?
- **Expected Documents (`Planned`):**
  - `docs/09-delivery/delivery-roadmap-and-milestones.md`
  - `docs/09-delivery/risk-and-open-questions-register.md`
  - `docs/09-delivery/implementation-readiness-checklist.md`
- **Dependencies:** Synthesizes outputs across `01-business` through `08-decisions`.

---

### C. Documentation Status

All MIZAN documentation uses the six lifecycle statuses below. **No document may be marked `Approved` unless the Project Owner has explicitly approved it.**

| Status | Definition |
| :--- | :--- |
| **Planned** | Expected document identified in the roadmap; file does not yet exist on disk. |
| **In Progress** | Authoring is actively underway; incomplete sections remain. |
| **Draft** | Initial complete version authored by contributor/agent, awaiting review. |
| **Under Review** | Submitted to the Project Owner (or designated reviewer) for formal evaluation and feedback. |
| **Approved** | Explicitly reviewed and approved by the **Project Owner** as authoritative baseline documentation. |
| **Superseded** | Replaced by a newer approved document or decision record; retained for historical traceability. |

---

### D. Navigation

#### Existing Foundation Documents

| Document | Relative Path | Status | Description |
| :--- | :--- | :--- | :--- |
| Documentation Index | [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md) | `Approved` | Central navigation, roadmap, status definitions, and baseline decisions summary. |
| Documentation Standards | [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) | `Approved` | Writing, epistemic labeling, structure, traceability, change management, and approval rules. |

#### Existing Business & Domain Documents

| Domain | Document | Relative Path | Status | Description |
| :--- | :--- | :--- | :--- | :--- |
| `01-business` | Company Profile | [01-business/company-profile.md](./01-business/company-profile.md) | `Approved` | Approved fictional case-study profile, payment channel baseline (`EGP` Online Card Payments), actors, and conceptual systems context. |
| `01-business` | Business Context & Operating Model | [01-business/business-context-and-operating-model.md](./01-business/business-context-and-operating-model.md) | `Draft` | Baseline operating model, order/payment/settlement/bank lifecycles, normal variations, timestamps, and MIZAN business context. |

#### Planned Domain Documents (Not Yet Created)

*(Expected paths listed below are `Planned` roadmap entries only. No empty placeholder files have been created.)*

| Domain | Expected Relative Path | Status |
| :--- | :--- | :--- |
| `01-business` | `01-business/stakeholders-and-responsibilities.md` | `Planned` |
| `01-business` | `01-business/current-state-financial-workflow.md` | `Planned` |
| `01-business` | `01-business/pain-points-and-business-problems.md` | `Planned` |
| `01-business` | `01-business/business-goals-and-kpis.md` | `Planned` |
| `01-business` | `01-business/business-requirements.md` | `Planned` |
| `01-business` | `01-business/assumptions-constraints-and-open-questions.md` | `Planned` |
| `02-domain` | `02-domain/domain-glossary.md` | `Planned` |
| `02-domain` | `02-domain/reconciliation-domain-model.md` | `Planned` |
| `02-domain` | `02-domain/conservative-matching-rules.md` | `Planned` |
| `02-domain` | `02-domain/discrepancy-and-exception-taxonomy.md` | `Planned` |
| `03-product` | `03-product/product-vision-and-scope.md` | `Planned` |
| `03-product` | `03-product/product-requirements.md` | `Planned` |
| `03-product` | `03-product/investigation-workflows-and-ux.md` | `Planned` |
| `03-product` | `03-product/synthetic-data-requirements.md` | `Planned` |
| `04-architecture` | `04-architecture/system-architecture-overview.md` | `Planned` |
| `04-architecture` | `04-architecture/modular-monolith-boundaries.md` | `Planned` |
| `04-architecture` | `04-architecture/data-flow-and-reconciliation-pipeline.md` | `Planned` |
| `04-architecture` | `04-architecture/local-deployment-and-evolution.md` | `Planned` |
| `05-technical-design` | `05-technical-design/canonical-data-model.md` | `Planned` |
| `05-technical-design` | `05-technical-design/postgresql-schema-design.md` | `Planned` |
| `05-technical-design` | `05-technical-design/ingestion-and-polars-processing-design.md` | `Planned` |
| `05-technical-design` | `05-technical-design/matching-and-investigation-engine-design.md` | `Planned` |
| `05-technical-design` | `05-technical-design/api-and-cli-contracts.md` | `Planned` |
| `05-technical-design` | `05-technical-design/synthetic-data-generator-design.md` | `Planned` |
| `06-reliability-security` | `06-reliability-security/data-integrity-and-idempotency.md` | `Planned` |
| `06-reliability-security` | `06-reliability-security/auditability-and-observability.md` | `Planned` |
| `06-reliability-security` | `06-reliability-security/security-and-data-handling.md` | `Planned` |
| `07-testing` | `07-testing/test-strategy.md` | `Planned` |
| `07-testing` | `07-testing/reconciliation-test-scenarios.md` | `Planned` |
| `07-testing` | `07-testing/property-based-and-synthetic-verification.md` | `Planned` |
| `08-decisions` | `08-decisions/adr-index.md` | `Planned` |
| `08-decisions` | `08-decisions/adr-001-modular-monolith-architecture.md` | `Planned` |
| `08-decisions` | `08-decisions/adr-002-conservative-matching-philosophy.md` | `Planned` |
| `08-decisions` | `08-decisions/adr-003-local-developer-tool-and-synthetic-data.md` | `Planned` |
| `08-decisions` | `08-decisions/adr-004-baseline-technology-stack.md` | `Planned` |
| `09-delivery` | `09-delivery/delivery-roadmap-and-milestones.md` | `Planned` |
| `09-delivery` | `09-delivery/risk-and-open-questions-register.md` | `Planned` |
| `09-delivery` | `09-delivery/implementation-readiness-checklist.md` | `Planned` |

---

### E. Project Decision Summary

> **Important Note:** The entries below are **established baseline decisions** provided in the project initiation context. They are **not implementation specifications** and do not imply that any modules, schemas, or integrations have been designed or implemented yet.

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
- `[Assumption][ASM-002]` In the fictional Northstar Commerce scenario, specific operational reconciliation problems exist across independent financial records and require investigation tooling; these scenario details remain to be explicitly designed and documented in `01-business/`.
- `[Open Question][OQ-003]` What specific fictional operational details (order capture, payment methods, gateway settlement cycles, and bank statement structures) should define Northstar Commerce's initial **Orders → Payments → Gateway Settlements → Bank Transactions** workflow in `01-business/` and `02-domain/`?
- `[Open Question][OQ-004]` What exact business rules, tolerance boundaries (if any), and ambiguity criteria constitute **Conservative Matching** in `02-domain/`?
- `[Open Question][OQ-005]` What synthetic dataset volume, schema shapes, and discrepancy patterns should be modeled for initial local development and verification?
- `[Open Question][OQ-006]` **Finance Operations Interaction Model (Product Discovery):** How will Finance Operations interact with MIZAN to review reconciliation outputs and investigate exceptions? It is not assumed that Finance Operations users will operate Typer CLI directly, and no web dashboard or UI has been adopted as a project decision; the interface choice remains open for the Product Discovery phase (`03-product/`).
- `[Open Question][OQ-007]` **Scenario Problem Severity, Frequency & Impact:** What are the actual frequency, severity, financial impact, and operational consequences of reconciliation discrepancies within the Northstar Commerce scenario? (Remains open until supported by explicit scenario design/evidence in `01-business/`.)

---

## 7. References

- [DOCUMENTATION_STANDARDS.md](./DOCUMENTATION_STANDARDS.md) — Documentation principles, integrity rules, epistemic classifications, document structure, traceability conventions, and review/approval lifecycle.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/DOCUMENTATION_INDEX.md` with Project Overview, Documentation Roadmap across `01-business` through `09-delivery`, Status lifecycle definitions, Navigation table, and Established Baseline Project Decisions summary. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined classification of intended purpose (`Project Decision`), scenario problems (`Assumption`), and severity/frequency/impact (`Open Question`); added Business Discovery Integrity Notice; expanded `01-business` roadmap separation; and reframed `OQ-006` so Finance Operations interaction/interface choices remain open for Product Discovery without assuming CLI usage or deciding a web dashboard. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Updated navigation and roadmap status for `01-business/company-profile.md` (`Approved` per Project Owner approval) and added `01-business/business-context-and-operating-model.md` (`Draft`). |
| `2026-12-16` | `Approved` | Project Owner | Approved `docs/DOCUMENTATION_INDEX.md` and updated status entries for `DOCUMENTATION_INDEX.md` and `DOCUMENTATION_STANDARDS.md` to `Approved` (keeping `01-business/business-context-and-operating-model.md` as `Draft`). |
