# MIZAN — Architecture Overview

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Architecture Overview |
| **Document Path** | `docs/04-architecture/architecture-overview.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** (documentation phase; the baseline phase in `PD-01` / `CN-11` remains the `Documentation and Discovery Phase`) |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-17` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Source Documents** | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md); [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md); [business-requirements.md](../01-business/business-requirements.md); [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [product-vision-and-principles.md](../03-product/product-vision-and-principles.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, deployment, database schema, API contract, or measured result exists at the time of this draft. This document describes a **high-level architectural view**, not an implementation design.

---

## 2. Purpose and Scope

### 2.1 Purpose

This is the first document in the Architecture & System Design documentation phase. It gives a new engineer a high-level understanding of:

- what kind of system MIZAN is;
- why **Modular Monolith** is the current architectural direction;
- the major architectural areas;
- how data moves through the system at a conceptual level;
- how business reconciliation concepts relate to the software architecture;
- the architectural qualities and constraints that guide the design;
- the architectural questions that remain unresolved.

### 2.2 In Scope

- Conceptual architecture at a high level, traceable to existing Business, Domain, and Product sources.
- The established architectural direction and intended technology stack (`PD-12`, `PD-13`).
- A logical, conceptual view of major architectural areas and their relationships.
- A conceptual data lifecycle, quality attributes, constraints, and open questions.
- Separation of established decisions, proposed interpretations, and unresolved questions.

### 2.3 Out of Scope

- `[Out of Scope]` Detailed module boundaries, module interfaces, dependency rules, and code structure (planned for `component-architecture.md`).
- `[Out of Scope]` Database schemas, tables, columns, types, indexes, and migrations.
- `[Out of Scope]` API contracts, CLI command specifications, UI screens, and interaction design (`OQ-006` remains unresolved).
- `[Out of Scope]` Container topology, deployment diagrams, and infrastructure configuration.
- `[Out of Scope]` Detailed processing algorithms, matching rules, tolerances, thresholds, scoring, or timing rules (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Production requirements, performance targets, availability targets, security guarantees, vendor behavior, and operational metrics.
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any identifier or Open Question.
- `[Out of Scope]` New business requirements, product requirements, capabilities, or business rules.

### 2.4 Relationship to Other Architecture Documents

This document is the conceptual entry point. The other planned Architecture documents add detail as described in §12. This document does not duplicate their detailed content.

---

## 3. System Overview

### 3.1 Purpose of MIZAN

`[Project Decision]` MIZAN is a proposed **Financial Reconciliation & Investigation Engine** (`PD-01`). It is intended to compare independent financial records across the baseline workflow **Orders → Payments → Gateway Settlements → Bank Transactions**, support evidence-backed reconciliation under **Conservative Matching**, explain outcomes traceably, and support human investigation of unresolved exceptions (`PD-05`, `PD-10`).

The three reconciliation boundaries are:

- **Orders ↔ Payments**
- **Payments ↔ Gateway Settlements**
- **Gateway Settlements ↔ Bank Transactions**

### 3.2 Primary Users

| User Group | Role | Source |
| :--- | :--- | :--- |
| **Finance Operations** | Primary business user. Reviews reconciliation outcomes and investigates exceptions. | `PD-03`, `ASM-010` |
| **Data Team** | Secondary technical user. Prepares inputs, validates data, executes local runs, and troubleshoots technical issues. | `PD-04`, `ASM-011` |

### 3.3 Operating Environment and Data Basis

- `[Project Decision]` Initial deployment direction is a **Local Developer Tool** (`PD-09`, `CN-04`).
- `[Project Decision]` Initial data is **Synthetic Financial Data** supplied through **CSV files** (`PD-08`, `CN-03`).
- `[Project Decision]` Currency scope is **Egyptian Pounds (`EGP`) only** (`PD-06`, `CN-02`).
- `[Project Decision]` Payment channel scope is **Online Card Payments through a Payment Gateway only** (`PD-07`, `CN-01`).

### 3.4 High-Level Input and Output

| Direction | Conceptual Content | Source |
| :--- | :--- | :--- |
| **Input** | Synthetic CSV source exports for the four stages: Orders, Payments, Gateway Settlements, Bank Transactions. | `PD-08`, `PR-001`, `BR-001` |
| **Output** | Validation results, comparison outcomes per boundary, dispositions, evidence packets, unresolved conditions, and run history/reprocessing comparison. | `BR-015`, `BR-017`, `BR-018`, `PR-047`, `PR-058`–`PR-068` |

### 3.5 Place in the Financial Reconciliation Workflow

MIZAN sits beside the financial workflow as a read-only reconciliation and investigation layer. It reads the four source stages and evaluates the three adjacent boundaries. It does not operate the source systems.

### 3.6 What MIZAN Is Not

| Not This | Reason / Source |
| :--- | :--- |
| An ERP or accounting system | MIZAN does not post journal entries or hold the accounting ledger (`PD-11`, `CN-06`). |
| A payment gateway | MIZAN reads gateway records and settlement reports; it does not process payments (`ASM-013`, `PD-07`). |
| A banking system | MIZAN reads bank statement records; it does not move funds (`ASM-013`). |
| A source of truth | Source systems remain authoritative for their records (`ASM-013`, `PD-11`). |
| A financial execution system | MIZAN must never issue refunds, post journal entries, modify source records, or make financial adjustments (`PD-11`, `CN-05`, `CN-06`, `PR-006`). |

---

## 4. Architectural Drivers

All drivers below are derived from existing requirements and principles. No performance, availability, scalability, or security target is invented.

| # | Architectural Driver | Why It Matters Architecturally | Source |
| :--- | :--- | :--- | :--- |
| 1 | **Evidence traceability** | Outcomes must link back to source records, comparison units, match-group composition, and run/rule context. The architecture must preserve provenance end to end, including unavailable fields. | `BR-002`, `BR-017`, `BR-022`; `PR-015`, `PR-016`, `PR-048`, `PR-051` |
| 2 | **Conservative Matching** | Confirmation requires supporting evidence. The architecture must represent candidate sets and ambiguous outcomes without forcing a resolution. | `PD-10`, `CN-07`; `BR-013`, `BR-014`; `PR-022`, `PR-029`–`PR-034` |
| 3 | **Source data integrity** | MIZAN must be read-only toward source financial records. The architecture must prevent any write or financial action on source data and preserve original values. | `PD-11`, `CN-05`, `CN-06`; `BR-020`; `PR-005`, `PR-006` |
| 4 | **Repeatability and controlled reprocessing** | Runs must be bound to a declared input snapshot and rule/configuration version. The architecture must retain run history and compare outcomes across runs. | `BR-018`; `PR-056`–`PR-062` |
| 5 | **Explicit uncertainty** | Missing evidence, ambiguity, and unresolved conditions must be representable and visible rather than hidden. The architecture must model uncertainty as a first-class state. | `BR-014`, `BR-017`, `BR-022`; `PR-031`–`PR-034`, `PR-046`, `PR-049`, `PR-050` |
| 6 | **Separation of technical data-quality conditions and financial discrepancies** | Technical validation conditions and financial exceptions need separate representation, reason categories, and output paths. | `BR-015`, `BR-021`, `BR-022`; `PR-004`, `PR-044`–`PR-046`, `PR-054` |
| 7 | **Human investigation and oversight** | The architecture must support review and investigation without automatic financial decisions, closure, or asserted root causes. | `ASM-010`, `PD-11`; `BR-019`; `PR-052`, `PR-053` |
| 8 | **Local execution** | The initial deployment is a local developer tool. The architecture should stay runnable locally without distributed infrastructure. | `PD-09`, `CN-04`; `BR-018` |
| 9 | **Maintainability and testability** | Reconciliation behavior must be verifiable, including property-based checks of invariants. The architecture should keep areas cohesive and separable. | `PD-12`, `PD-13`; `BR-001`, `BR-013`, `BR-018` |

---

## 5. Architecture Style

### 5.1 Established Decision

`[Project Decision]` The initial architecture direction is a **Modular Monolith** (`PD-12`). This is an architectural direction, not a detailed module decomposition.

### 5.2 What Modular Monolith Means in MIZAN

`[Assumption]` Proposed interpretation, pending later architecture documents: MIZAN is built as **one deployable local application** with **internally separated architectural areas** that own their concepts and communicate through explicit boundaries. The separation exists to keep reconciliation, evidence, run management, and input handling distinct. It does not require distributed services or network boundaries.

### 5.3 Why It Is Appropriate for Current Scope

- `[Project Decision]` The target is a local developer tool (`PD-09`), so network-distributed operation is not needed.
- The baseline workflow has four stages and three adjacent boundaries (`PD-05`), which can be organized as distinct internal areas.
- The system is read-only toward sources (`PD-11`) and runs locally on synthetic CSV files (`PD-08`).
- Testability and repeatability (`BR-018`) are simpler when one local process owns the data and the run context.

### 5.4 Expected Benefits

`[Assumption]` Proposed interpretation: a modular monolith is expected to support:

- cohesive separation of input validation, canonical representation, reconciliation, evidence, and run management;
- explicit dependency direction inside one codebase;
- simpler local setup and testing with one runtime and one database;
- easier preservation of traceability because all areas share one run context.

These expected benefits are architectural expectations, not measured results.

### 5.5 Trade-offs

`[Assumption]` Proposed interpretation: a modular monolith introduces:

- pressure on internal boundaries; a single codebase can lose modularity if boundaries are not enforced;
- one runtime and one database become scaling and availability constraints if the system later grows;
- area coupling can become implicit if shared persistence is used carelessly;
- change management must actively preserve area independence.

### 5.6 Why Not Microservices Currently

`[Assumption]` Proposed interpretation: Microservices are not currently adopted because the project targets a local developer tool (`PD-09`) with synthetic CSV inputs (`PD-08`) and has no established production, throughput, availability, or multi-team drivers. Adopting them now would add deployment, network, and operational complexity without a stated requirement.

`[Verified Fact]` This document does not claim that Modular Monolith is universally superior. The direction is specific to the current project scope.

### 5.7 Decision vs. Undecided Detail

| Classification | Content |
| :--- | :--- |
| **Established** | `[Project Decision]` Modular Monolith (`PD-12`) and intended technology stack (`PD-13`). |
| **Proposed interpretation** | `[Assumption]` Meaning, expected benefits, and trade-offs in §5.2–§5.6. |
| **Undecided** | `[Open Question]` Exact module boundaries, module interfaces, dependency rules, and package structure belong in later Architecture documents. |

---

## 6. High-Level Architectural View

### 6.1 Conceptual Diagram

`[Assumption]` The diagram below is a proposed **logical view** based on existing product capabilities and domain concepts. It is not a deployment diagram and does not define classes, tables, APIs, or execution sequences.

```mermaid
flowchart TB
    subgraph U["User Interaction"]
        UI["Finance Operations & Data Team interaction\n(interface not yet decided: OQ-006)"]
    end

    subgraph IN["Input and Data Readiness"]
        I1["Synthetic CSV intake\n(Orders · Payments · Gateway Settlements · Bank)"]
        I2["File & record validation\nValidation conditions"]
        I3["Completeness evidence"]
    end

    subgraph CAN["Canonical Domain Representation"]
        C1["Canonical source records\nsource values & provenance preserved"]
        C2["Comparison units & match groups"]
    end

    subgraph REC["Reconciliation and Matching"]
        R1["Boundary evaluation\nOrders↔Payments · Payments↔Settlements · Settlements↔Bank"]
        R2["Conservative Matching\nConfirmed · Ambiguous · Unmatched"]
    end

    subgraph DISC["Discrepancy and Exception Management"]
        D1["Financial conditions\namount differences · timing observations · residuals"]
        D2["Technical conditions\nvalidation & processing exceptions"]
    end

    subgraph EVI["Evidence and Investigation"]
        E1["Evidence packets\ntraceability · available/missing evidence"]
        E2["Human investigation support\nno automatic decisions"]
    end

    subgraph RUN["Run Management and Reprocessing"]
        RM1["Run context\nsnapshot · period · rule version"]
        RM2["Run history & run comparison"]
    end

    subgraph PER["Persistence"]
        P1["Local persistent store\nhistory · outcomes · evidence context"]
    end

    U --> IN
    IN --> CAN
    CAN --> REC
    REC --> DISC
    REC --> EVI
    DISC --> EVI
    EVI --> U
    RUN --> REC
    RUN --> EVI
    RUN --> PER
    EVI --> PER
    DISC --> PER
    CAN --> PER
    IN --> PER
    U --> RUN
```

### 6.2 Major Architectural Areas

`[Assumption]` The area names and grouping are a proposed logical orientation. They are not approved module names, components, or package boundaries.

| Area | Conceptual Responsibility | Primary Source |
| :--- | :--- | :--- |
| **Input and Data Readiness** | Accept synthetic CSV inputs, validate files and records, record completeness evidence, and surface technical input conditions. | `BR-015`, `BR-016`; `PR-001`–`PR-007`; `CAP-001`–`CAP-006` |
| **Canonical Domain Representation** | Hold source-faithful records, comparison units, match groups, and provenance without inventing fields or a universal identifier. | `BR-001`, `BR-002`, `BR-023`; `PR-008`–`PR-016`; `CAP-007`–`CAP-012` |
| **Reconciliation and Matching** | Evaluate the three boundaries, apply Conservative Matching, preserve multi-record relationships, and record one disposition per eligible unit. | `BR-001`, `BR-003`–`BR-014`, `BR-023`; `PR-017`–`PR-034`; `CAP-013`–`CAP-019` |
| **Discrepancy and Exception Management** | Distinguish financial conditions from technical conditions; keep documented components separate from unexplained residuals; mark unresolved conditions. | `BR-005`, `BR-008`, `BR-011`, `BR-012`, `BR-014`, `BR-015`, `BR-021`, `BR-022`; `PR-004`, `PR-027`, `PR-036`–`PR-046`, `PR-054`; `CAP-020`–`CAP-025`, `CAP-032` |
| **Evidence and Investigation** | Build evidence packets, link outcomes to source records, make available/missing evidence visible, and support human review without automatic decisions. | `BR-017`, `BR-019`; `PR-047`–`PR-055`; `CAP-026`–`CAP-033` |
| **Run Management and Reprocessing** | Bind runs to snapshots and rule versions, keep run history, and compare outcomes across reprocessing. | `BR-018`; `PR-056`–`PR-062`; `CAP-029`, `CAP-035`–`CAP-039` |
| **Persistence** | Retain source-faithful records, validation results, outcomes, evidence context, and run history locally. | `BR-002`, `BR-017`, `BR-018`; `PD-11`; `PR-005`, `PR-051`, `PR-056`–`PR-060` |
| **User Interaction** | Provide the interaction surface for Finance Operations and the Data Team. The interaction model is unresolved. | `PD-03`, `PD-04`; `OQ-006`; `PR-035`, `PR-052`, `PR-063`–`PR-070` |

### 6.3 Conceptual Relationships and Dependency Care

- `[Assumption]` Proposed interpretation: input readiness feeds canonical representation; canonical representation feeds reconciliation; reconciliation feeds discrepancy handling and evidence; run management context attaches to reconciliation, evidence, and persistence.
- Input and Data Readiness does not depend on Reconciliation and Matching.
- Reconciliation and Matching does not own Validation rules or Evidence packet presentation.
- All areas may read shared persistence, but `[Open Question]` shared persistence can couple areas if not governed by explicit boundaries. Exact dependency rules remain for `component-architecture.md`.
- The diagram shows conceptual proximity, not mandatory execution order.

---

## 7. High-Level Data Lifecycle

`[Assumption]` The lifecycle below is a conceptual orientation. It does not specify algorithms, schemas, or exact processing order beyond what existing requirements support.

| Stage | Purpose | Source |
| :--- | :--- | :--- |
| **1. CSV Inputs** | Receive the four source categories as synthetic CSV files and record source category and file/snapshot reference. | `PD-08`, `PR-001`, `BR-001` |
| **2. Input Validation** | Check files and records, record explicit pass/fail results with reasons, and surface technical conditions without deleting records or reporting them as financial discrepancies. | `BR-015`, `BR-016`, `BR-021`; `PR-002`–`PR-004`, `PR-007` |
| **3. Canonical Representation** | Represent source records with supplied values and provenance, mark absent fields as unavailable, and build comparison units and match groups. | `BR-001`, `BR-002`, `BR-023`; `PR-005`, `PR-008`–`PR-016` |
| **4. Reconciliation Processing** | Evaluate eligible comparison units at the declared boundaries, including eligibility handling and timing observation from available evidence. | `BR-001`, `BR-003`, `BR-006`, `BR-009`; `PR-017`–`PR-020`, `PR-036` |
| **5. Matching and Outcome Classification** | Apply Conservative Matching evidence rules, preserve `1:1`, `1:N`, and `N:1` compositions, and assign one boundary disposition per eligible unit: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`. | `PD-10`, `CN-07`; `BR-010`, `BR-013`, `BR-014`; `PR-021`–`PR-034` |
| **6. Evidence and Investigation Results** | Assemble evidence packets, record available and missing evidence, explain outcomes, separate technical and financial conditions, and support human review. | `BR-017`, `BR-019`, `BR-021`, `BR-022`; `PR-035`, `PR-047`–`PR-055`, `PR-063`–`PR-070` |
| **7. Run History and Reprocessing** | Keep run context and history, and show added, dropped, changed, or regrouped outcomes when reprocessing the same snapshot and rule version. | `BR-018`; `PR-056`–`PR-062`, `PR-068` |

### 7.1 Lifecycle Guardrails

- `[Project Decision]` Stages are read-only toward source records; no stage modifies, repairs, or deletes source financial records (`PD-11`, `PR-006`).
- `[Verified Fact]` Source assumptions do not require strict chronological execution of the three comparisons (`ASM-014`).
- `[Open Question]` Period cutoff and in-flight treatment (`OQ-023`), matching criteria (`OQ-004`), and timing breach rules (`OQ-022`) constrain final behavior.
- `[Open Question]` Retained investigation status and notes across runs depend on `OQ-025`.

---

## 8. Architectural Quality Attributes

`[Assumption]` The architectural implications below are proposed interpretations for later architecture documents. No quantitative target is introduced.

| Quality Attribute | Why It Matters | Architectural Implication | Source Reference | Unresolved Considerations |
| :--- | :--- | :--- | :--- | :--- |
| **Modularity** | Keeps input readiness, reconciliation, evidence, and run management independently changeable and testable. | Separate logical areas with explicit boundaries inside one deployable application. | `PD-12`; `BR-021`; `PR-054` | `[Open Question]` Exact module boundaries and dependency rules are not yet decided. |
| **Traceability** | Every outcome must link back to source records, comparison units, evidence, and run/rule context. | Persist source references, provenance, and run context with each outcome and evidence packet. | `BR-002`, `BR-017`, `BR-022`; `PR-015`, `PR-016`, `PR-048`, `PR-051` | `[Open Question]` Domain-rule traceability prefix remains `OQ-001`. |
| **Data Integrity** | Source financial records must remain untouched; original values must be preserved. | Read-only source handling; preserve original values and file/snapshot references; no repair or substitution. | `PD-11`, `CN-05`, `CN-06`; `BR-020`; `PR-005`, `PR-006` | `[Open Question]` Source-record change approval ownership is `OQ-018` (outside MIZAN action). |
| **Repeatability** | Runs must be bound to a snapshot and rule version, and reprocessing must be comparable. | Attach snapshot, period, and rule/configuration version to each run; persist run history and comparisons. | `BR-018`; `PR-056`–`PR-062` | `[Open Question]` Period-edge handling is `OQ-023`. |
| **Testability** | Reconciliation invariants and edge cases must be verifiable. | Keep validation, matching outcome logic, and evidence assembly separable so they can be tested in isolation and with property-based checks. | `PD-13`; `BR-013`, `BR-018` | `[Assumption]` Test structure and property invariants are later Testing/Technical Design content. |
| **Explainability** | Users must understand which records were considered and why an outcome occurred. | Persist evidence packets, rule context, available/missing evidence, and reason categories with each outcome. | `BR-017`, `BR-022`; `PR-035`, `PR-047`, `PR-049`, `PR-050` | `[Open Question]` Interaction model is `OQ-006`; investigation status/notes scope is `OQ-025`. |
| **Maintainability** | Rules, validation depth, and evidence needs may evolve without rewriting the whole system. | Keep areas cohesive; isolate rule/configuration versions from stored outcomes. | `PD-12`; `BR-018`, `BR-022` | `[Open Question]` Exact module interfaces and persistence design remain for later documents. |
| **Controlled extensibility** | Future channels and currencies may be considered, but scope must not expand implicitly. | Keep scope boundaries explicit; do not build unapproved capability. | `CN-01`, `CN-02`, `OQ-008`, `OQ-009` | `[Out of Scope]` COD, Direct Bank Transfers, FX, and multi-currency are deferred. |
| **Human oversight** | Financial judgement, closure, and correction stay with people. | No automatic financial action; outputs support review and remain unresolved where evidence or authority is insufficient. | `PD-11`; `BR-019`; `PR-052`, `PR-053` | `[Open Question]` Approval, closure, routing, and sign-off ownership: `OQ-016`–`OQ-021`. |

---

## 9. Technology Responsibilities — High Level

`[Project Decision]` The intended technology stack is **Python, PostgreSQL, Polars, FastAPI, Typer, Docker, Pytest, and Hypothesis** (`PD-13`). That is a direction, not an implementation specification.

`[Assumption]` The role descriptions below are **proposed interpretations** at a high level. Detailed responsibility, interfaces, and structure are not formally decided and remain for later documents.

| Technology | Proposed High-Level Architectural Role | Status |
| :--- | :--- | :--- |
| **Python** | Main implementation language for the system. | `[Project Decision]` stack (`PD-13`); role is a `[Assumption]` interpretation. |
| **PostgreSQL** | Local persistent store for records, validation results, outcomes, evidence context, and run history. | `[Project Decision]` stack (`PD-13`); exact persistence role and schema are `[Assumption]` / later design. |
| **Polars** | Tabular data processing for CSV intake, validation support, and comparison preparation. | `[Project Decision]` stack (`PD-13`); exact processing role is a `[Assumption]` / later design. |
| **FastAPI** | Interface layer for programmatic access if the interaction model requires a service interface. | `[Project Decision]` stack (`PD-13`); `[Open Question]` interaction model is `OQ-006`; role is a proposed interpretation. |
| **Typer** | Command-line interface layer for local operation. | `[Project Decision]` stack (`PD-13`); `[Open Question]` interaction model is `OQ-006`; specific commands are later design. |
| **Docker** | Local containerized runtime for the developer tool. | `[Project Decision]` stack (`PD-13`); container topology is `[Out of Scope]` here. |
| **Pytest** | Test framework for functional and integration verification. | `[Project Decision]` stack (`PD-13`); test design is later Testing content. |
| **Hypothesis** | Property-based testing for reconciliation invariants. | `[Project Decision]` stack (`PD-13`); property design is later Testing content. |

`[Verified Fact]` This document does not define database schemas, API endpoints, module interfaces, or container topology.

---

## 10. Architectural Constraints and Guardrails

| Constraint | Architectural Consequence | Source |
| :--- | :--- | :--- |
| **Local Developer Tool** | Single local runtime and local persistence; no production deployment, external integration, or enterprise-scale guarantees in current scope. | `PD-09`, `CN-04` |
| **Modular Monolith** | One deployable application with internal logical areas; no microservices. | `PD-12` |
| **Synthetic CSV inputs** | Input area accepts synthetic CSV source categories; volume, schema shapes, and discrepancy patterns remain open. | `PD-08`, `CN-03`, `OQ-005` |
| **EGP-only scope** | All records, amounts, comparisons, and outputs are `EGP`-denominated. | `PD-06`, `CN-02` |
| **Online Card Payments only** | Payment and settlement handling covers gateway-mediated card flows only. | `PD-07`, `CN-01` |
| **Read-only source integrity** | No write path to source financial records; original values and provenance are preserved. | `PD-11`, `CN-05`, `CN-06`, `BR-020`, `PR-006` |
| **Conservative Matching** | Outcome logic must support ambiguous candidates and cannot confirm without evidence; exact criteria remain open. | `PD-10`, `CN-07`, `BR-013`, `OQ-004` |
| **No automatic financial execution** | No refund, journal entry, adjustment, closure, or correction action exists in the architecture. | `PD-11`, `CN-06`, `BR-019`, `BR-020` |
| **No unsupported root-cause claims** | Outcomes must not assert causes, loss amounts, or closure unsupported by evidence. | `BR-014`, `BR-019`, `BR-022`, `PR-070`, `CN-08`, `CN-09` |
| **Human oversight** | Outputs support human investigation; formal authority remains unresolved, not invented. | `ASM-010`, `BR-019`, `OQ-016`–`OQ-021` |

`[Verified Fact]` Constraints limit scope and design. They do not contradict the MVP scope; each is either a current MVP limitation or a broader safety principle (`PD-12`, `CN-01`–`CN-11`).

---

## 11. Architecture Decisions and Open Questions

### 11.1 Established Architectural Decisions

| Decision | Source |
| :--- | :--- |
| Modular Monolith (`PD-12`) | [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6; `DOCUMENTATION_INDEX.md` §5.E |
| Local Developer Tool (`PD-09`) | `assumptions-and-constraints.md` §6; `CN-04` |
| Intended technology stack (`PD-13`) | `assumptions-and-constraints.md` §6 |
| Conservative Matching (`PD-10`) | `assumptions-and-constraints.md` §6; `CN-07` |
| Read-only source integrity (`PD-11`) | `assumptions-and-constraints.md` §6; `CN-05`, `CN-06` |
| Four-stage workflow and three boundaries (`PD-05`) | `assumptions-and-constraints.md` §6; `BR-001` |
| Currency and channel scope (`PD-06`, `PD-07`) | `assumptions-and-constraints.md` §6; `CN-01`, `CN-02` |
| Synthetic CSV data basis (`PD-08`) | `assumptions-and-constraints.md` §6; `CN-03` |

### 11.2 Proposed Architectural Interpretations

`[Assumption]` The following are working interpretations in this draft, not approved decisions:

- The meaning, benefits, and trade-offs of Modular Monolith in §5.
- The logical areas and conceptual diagram in §6.
- The lifecycle orientation in §7.
- The high-level technology roles in §9.
- The quality-attribute implications in §8.

All remain subject to Project Owner review and later Architecture documents.

### 11.3 Unresolved Architectural Questions

| Open Question | Architectural Relevance | Source |
| :--- | :--- | :--- |
| `[Open Question]` Interaction model for Finance Operations and interface choice | Affects the User Interaction area and whether FastAPI and/or Typer are used and how. | `OQ-006` |
| `[Open Question]` Exact Conservative Matching rules, tolerance boundaries, ambiguity criteria | Affects outcome logic and candidate representation. | `OQ-004` |
| `[Open Question]` Timing tolerances and delay thresholds | Affect timing-exception classification only; timing observation and boundary comparison remain possible. | `OQ-022` |
| `[Open Question]` Period cutoff and in-flight handling | Affects input completeness, eligibility, and cross-period behavior. | `OQ-023` |
| `[Open Question]` Synthetic dataset volume, schema shapes, and discrepancy patterns | Affects input area expectations and test data; not a production performance target. | `OQ-005` |
| `[Open Question]` Order source of truth | Affects whether an extra Orders source exists. | `OQ-015` |
| `[Open Question]` Number of gateways and bank accounts | Affects source scope and grouping complexity. | `OQ-011` |
| `[Open Question]` Refunds and adjustment event scope | Affects canonical representation and settlement behavior. | `OQ-012` |
| `[Open Question]` Gateway settlement timing and fee parameters | Affects documented-components handling and scenario data. | `OQ-014` |
| `[Open Question]` Eligibility milestone and checkout sequence | Affect eligible populations and comparison units. | `OQ-010`, `OQ-024` |
| `[Open Question]` Investigation status and notes across runs | Affects retained investigation context and persistence scope. | `OQ-025` |
| `[Open Question]` Governance authorities (closure, routing, corrections, sign-off, etc.) | Affect human oversight boundaries; MIZAN does not invent them. | `OQ-016`–`OQ-021` |
| `[Open Question]` Domain-rule traceability identifier prefix | Affects traceability conventions only. | `OQ-001` |
| `[Open Question]` Official identifier convention for goals and KPIs | Affects downstream traceability citations only. | `OQ-026` |
| `[Open Question]` Planned architecture document names | `DOCUMENTATION_INDEX.md` §5.B lists different architecture filenames from the planned filenames in §12 below. The canonical names are not decided here. *Document-local open note; no new global OQ ID is assigned.* | `DOCUMENTATION_INDEX.md` §5.B |
| `[Open Question]` Register file path alignment | Documentation navigation only. | `OQ-027` |

`[Verified Fact]` No Open Question is resolved, downgraded, or closed by this document. No new global decision ID is introduced.

---

## 12. Relationship to Subsequent Architecture Documents

| Planned Document | What It Will Detail | What This Document Does Not Cover |
| :--- | :--- | :--- |
| `system-context-and-boundaries.md` | System context, external actors and source systems, system boundary, and inputs/outputs at the boundary. | No detailed external interface contracts or data fields here. |
| `architecture-decisions.md` | Architecture decisions with context, alternatives, rationale, consequences, and trade-offs. | No ADR records or approved alternatives analysis here. |
| `component-architecture.md` | Module/component boundaries, responsibilities, interfaces, and dependency direction rules. | No module list, interfaces, or package structure here. |
| `data-flow-and-processing-architecture.md` | Detailed processing flow across input, representation, reconciliation, evidence, and run management, with Polars and PostgreSQL responsibilities. | No algorithms, schemas, processing sequences, or performance targets here. |

`[Open Question]` `DOCUMENTATION_INDEX.md` §5.B lists `system-architecture-overview.md`, `modular-monolith-boundaries.md`, `data-flow-and-reconciliation-pipeline.md`, and `local-deployment-and-evolution.md` as planned Architecture documents. The names above follow the current task instructions. The Project Owner must decide the canonical names; this document does not modify the index.

---

## 13. References

### Business Documentation

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [company-profile.md](../01-business/company-profile.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md)
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md)
- [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

### Domain Documentation

- [domain-glossary.md](../02-domain/domain-glossary.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

### Product Documentation

- [product-vision-and-principles.md](../03-product/product-vision-and-principles.md)
- [user-personas-and-journeys.md](../03-product/user-personas-and-journeys.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

### Governing Standards

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

---

## 14. Assumptions and Open Questions

### 14.1 Document-Local Assumptions

| # | Assumption | Why Used | What Would Invalidate It |
| :--- | :--- | :--- | :--- |
| 1 | The eight architectural areas in §6 are a useful logical grouping. | Gives a conceptual view without claiming module boundaries. | An approved component architecture that defines different boundaries. |
| 2 | Modular Monolith benefits and trade-offs in §5 are reasonable for current scope. | Explains the established direction without claiming measured outcomes. | A later decision or evidence that changes scope or deployment. |
| 3 | Technology role descriptions in §9 are high-level interpretations of `PD-13`. | Describes intended responsibility without designing interfaces. | Later Technical Design or Architecture decisions that define concrete roles. |

### 14.2 Inherited Assumptions, Decisions, and Open Questions

- Inherited decisions and constraints are preserved from `assumptions-and-constraints.md` (`PD-01`–`PD-13`, `CN-01`–`CN-11`).
- Inherited Open Questions `OQ-001`–`OQ-027` remain open.
- The document-local open note about Architecture document names is recorded in §12; it is not assigned a new global ID.

---

## 15. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/04-architecture/architecture-overview.md` covering metadata, purpose and scope, system overview, architectural drivers, Modular Monolith style, high-level logical view, data lifecycle, quality attributes, high-level technology responsibilities, constraints, decisions and open questions, relationship to later Architecture documents, and references. |
