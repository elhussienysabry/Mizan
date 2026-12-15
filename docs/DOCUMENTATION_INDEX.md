# MIZAN Documentation Index & Workspace Roadmap

| Field | Value |
| :--- | :--- |
| **Document ID** | `MIZAN-GOV-001` |
| **Title** | MIZAN Documentation Index & Workspace Roadmap |
| **Version** | `0.1.0` |
| **Status** | `DRAFT` |
| **Project Phase** | `DISCOVERY / DOCUMENTATION PHASE` |
| **Last Updated** | `2026-12-15` |
| **Purpose** | Provide the master directory map, project identity baseline, purpose definitions for all nine documentation areas, recommended document creation sequence, and initial bootstrap register of assumptions and open questions for MIZAN. |
| **Scope** | Covers the `docs/` workspace structure and documentation roadmap for the MIZAN Financial Data Reconciliation Engine. Excludes uncreated area documents (`PLANNED`), application code, database schemas/migrations, APIs, and runtime infrastructure. |
| **References** | [MIZAN-GOV-002: MIZAN Documentation Standards & Governance Rules](./DOCUMENTATION_STANDARDS.md) |

---

## 1. Project Identity & Mission Baseline

**Project Status:** `DISCOVERY / DOCUMENTATION PHASE`

`[FACT]` MIZAN is a new **Financial Data Reconciliation Engine** designed around a fictional enterprise case study (**Northstar Commerce**).

`[FACT]` **Mission Statement:** MIZAN reconciles financial transactions across independent systems, detects discrepancies, classifies exceptions using explicit business rules, and provides traceable evidence for investigation.

### Verified Baseline Parameters

| Dimension | Established Value | Epistemic Basis |
| :--- | :--- | :--- |
| **Product Name** | MIZAN | `[FACT]` Project Charter |
| **Product Type** | Financial Data Reconciliation Engine | `[FACT]` Project Charter |
| **Case-Study Enterprise** | Northstar Commerce (fictional enterprise case study) | `[FACT]` Project Charter |
| **Enterprise Profile** | Mid-sized B2C e-commerce company operating in Egypt | `[FACT]` Project Charter |
| **Payment Channels** | 1. Multiple payment gateways<br>2. Direct bank transfers<br>3. Cash on Delivery (COD) | `[FACT]` Project Charter |
| **Internal Stakeholder Group** | Dedicated Finance Department | `[FACT]` Project Charter |
| **Initial Deployment Target** | Local Developer Tool | `[FACT]` Project Charter |
| **Initial Data Strategy** | Synthetic Financial Data | `[FACT]` Project Charter |
| **Matching Policy** | Conservative | `[FACT]` Project Charter |
| **Architecture Direction** | Modular Monolith | `[FACT]` Project Charter |
| **Documentation Governance** | Standardized IDs, epistemic tagging, and metadata rules defined in [MIZAN-GOV-002](./DOCUMENTATION_STANDARDS.md) | `[DECISION]` Workspace Bootstrap |
| **Implementation Scope (Current Phase)** | Documentation only; no application code, migrations, APIs, Docker services, or executable modules | `[FACT]` Phase Constraint |

---

## 2. Workspace Directory Structure

`[FACT]` The documentation workspace currently contains only the two root governance documents and the nine empty area directories listed below. Planned area documents are **not** pre-created as empty placeholder files.

```text
docs/
  DOCUMENTATION_INDEX.md         # MIZAN-GOV-001 (this file)
  DOCUMENTATION_STANDARDS.md     # MIZAN-GOV-002 (governance & authoring rules)
  01-business/                   # Business context, finance operations, BRs, central registers (empty)
  02-domain/                     # Domain glossary, payment channels, conservative rules, evidence model (empty)
  03-product/                    # Product scope, MVP boundaries, FRs, NFRs, synthetic data & UX (empty)
  04-architecture/               # Modular Monolith structure, boundaries, data pipelines, topology (empty)
  05-technical-design/           # Canonical data model, adapter contracts, matching & evidence design (empty)
  06-reliability-security/       # Financial data integrity, determinism, security, auditability (empty)
  07-testing/                    # Test strategy, edge-case catalog, synthetic golden datasets (empty)
  08-decisions/                  # Architecture & Product Decision Records (MIZAN-ADR-NNN) (empty)
  09-delivery/                   # Phased delivery roadmap, risk register, readiness checklists (empty)
```

---

## 3. Purpose of Each Documentation Area

All planned documents listed below carry status `PLANNED` until authored in the recommended sequence (Section 4). Per [MIZAN-GOV-002](./DOCUMENTATION_STANDARDS.md), `PLANNED` entries are referenced by reserved Document ID without clickable links to non-existent files.

### `01-business/` — Business Context & Case Study (`BIZ`)

- **Purpose:** Captures Northstar Commerce's fictional enterprise context, organizational workflows within its dedicated Finance Department, payment channel operating realities, problem statement, business objectives (`BR-NNN`), and the consolidated Assumptions & Open Questions register.
- **Core Questions Answered:** Why does Northstar Commerce need automated reconciliation? What manual or fragmented processes cause financial risk across payment gateways, bank transfers, and COD? Which facts are established versus assumed?
- **Planned Documents:**
  - `MIZAN-BIZ-001`: Business Context & Case Study Profile *(Planned)*
  - `MIZAN-BIZ-002`: Finance Operations & Reconciliation Pain Points *(Planned)*
  - `MIZAN-BIZ-003`: Business Requirements & Success Criteria *(Planned)*
  - `MIZAN-BIZ-004`: Consolidated Assumptions & Open Questions Register *(Planned)*

### `02-domain/` — Financial Reconciliation Domain & Rules (`DOM`)

- **Purpose:** Establishes the Ubiquitous Language (Domain Glossary), financial transaction lifecycles across independent internal and external systems, canonical channel semantics (gateways, direct bank transfers, COD), explicit **Conservative** matching semantics, deterministic domain rules (`DR-NNN`), exception classification taxonomy, and the traceable evidence model.
- **Core Questions Answered:** What constitutes a transaction, settlement, fee, refund, or discrepancy? What makes a match "conservative" rather than heuristic or risky? Which explicit rule classifies each exception type, and what evidence must back every outcome?
- **Planned Documents:**
  - `MIZAN-DOM-001`: Domain Glossary & Ubiquitous Language *(Planned)*
  - `MIZAN-DOM-002`: Payment Channels & Source System Semantics *(Planned)*
  - `MIZAN-DOM-003`: Conservative Matching & Reconciliation Rules *(Planned)*
  - `MIZAN-DOM-004`: Discrepancy & Exception Classification Taxonomy *(Planned)*
  - `MIZAN-DOM-005`: Traceable Evidence & Investigation Model *(Planned)*

### `03-product/` — Product Requirements & Experience (`PRD`)

- **Purpose:** Translates business goals and domain rules into product scope, explicit MVP boundaries (Local Developer Tool powered by Synthetic Financial Data vs. future Finance Department operational workflows), functional requirements (`FR-NNN`), non-functional requirements (`NFR-NNN`), synthetic data requirements (`SDR-NNN`), and developer/analyst interaction flows.
- **Core Questions Answered:** What capabilities are in scope for the Local Developer Tool MVP? What is deferred to later Finance Department adoption phases? How does a user run reconciliation, inspect exceptions, and trace supporting evidence?
- **Planned Documents:**
  - `MIZAN-PRD-001`: Product Vision, Scope & MVP Boundaries *(Planned)*
  - `MIZAN-PRD-002`: Functional Requirements Specification *(Planned)*
  - `MIZAN-PRD-003`: Non-Functional Requirements Specification *(Planned)*
  - `MIZAN-PRD-004`: Synthetic Financial Data Specification *(Planned)*
  - `MIZAN-PRD-005`: Local Developer Tool Interaction & Investigation Workflows *(Planned)*

### `04-architecture/` — System & Software Architecture (`ARC`)

- **Purpose:** Defines MIZAN's **Modular Monolith** structure, bounded contexts, strict module dependency rules, ingestion-to-evidence pipeline architecture, persistence boundaries, and evolutionary deployment path from a Local Developer Tool to an enterprise Finance Department deployment.
- **Core Questions Answered:** Which modules compose the Modular Monolith, and how are domain boundaries enforced? How do data ingestion, normalization, matching, rule classification, and evidence generation interact without tight coupling?
- **Planned Documents:**
  - `MIZAN-ARC-001`: Architecture Overview & System Context *(Planned)*
  - `MIZAN-ARC-002`: Modular Monolith Module Boundaries & Dependency Rules *(Planned)*
  - `MIZAN-ARC-003`: Reconciliation & Evidence Pipeline Architecture *(Planned)*
  - `MIZAN-ARC-004`: Local Tool Runtime & Enterprise Evolution Topology *(Planned)*

### `05-technical-design/` — Detailed Technical & Data Design (`TEC`)

- **Purpose:** Provides implementation-ready specifications—without writing executable code or migrations—covering the canonical financial data model, channel adapter ingestion contracts, deterministic matching algorithms, rule evaluation mechanics, structured evidence/exception output schemas, and synthetic dataset generator design.
- **Core Questions Answered:** What exact fields, monetary precision types, and invariants define canonical records? How are heterogeneous gateway, bank, and COD inputs normalized? How does the matching engine ensure deterministic, repeatable outputs?
- **Planned Documents:**
  - `MIZAN-TEC-001`: Canonical Financial Data Model *(Planned)*
  - `MIZAN-TEC-002`: Channel Adapter & Ingestion Contracts *(Planned)*
  - `MIZAN-TEC-003`: Matching Engine & Rule Evaluation Design *(Planned)*
  - `MIZAN-TEC-004`: Traceable Evidence & Exception Output Specification *(Planned)*
  - `MIZAN-TEC-005`: Synthetic Data Generator Design *(Planned)*

### `06-reliability-security/` — Reliability, Integrity, Security & Auditability (`REL`)

- **Purpose:** Specifies financial data integrity invariants (exact arithmetic, determinism, idempotent re-runs, immutable evidence logs), failure modes and recovery semantics, local security/privacy protections for financial datasets, and explicit auditability controls—without inventing unverified regulatory claims.
- **Core Questions Answered:** How does MIZAN prevent silent rounding errors, duplicate ingestion, or non-deterministic matches? How is investigation evidence preserved and protected against tampering or accidental loss?
- **Planned Documents:**
  - `MIZAN-REL-001`: Financial Data Integrity, Determinism & Idempotency *(Planned)*
  - `MIZAN-REL-002`: Security, Privacy & Sensitive Data Handling *(Planned)*
  - `MIZAN-REL-003`: Auditability, Traceability & Observability *(Planned)*

### `07-testing/` — Verification Strategy & Test Design (`TST`)

- **Purpose:** Defines the quality assurance and verification framework, requirement-to-test traceability matrix (`BR`/`DR`/`FR`/`NFR` -> `TC`), synthetic test scenario catalog across all three payment channels, adversarial edge-case coverage, and acceptance criteria for the Conservative matching policy.
- **Core Questions Answered:** How do we prove zero false-positive matches under Conservative matching? Which synthetic scenarios cover partial settlements, fee discrepancies, timing offsets, duplicate imports, bank reference mismatches, and COD return adjustments?
- **Planned Documents:**
  - `MIZAN-TST-001`: Test Strategy & Acceptance Criteria *(Planned)*
  - `MIZAN-TST-002`: Reconciliation Scenario & Edge-Case Catalog *(Planned)*
  - `MIZAN-TST-003`: Synthetic Golden Dataset & Validation Plan *(Planned)*

### `08-decisions/` — Architecture & Product Decision Records (`ADR`)

- **Purpose:** Records immutable Architecture and Product Decision Records (`MIZAN-ADR-NNN`) documenting context, evaluated alternatives, chosen outcomes, and consequences for foundational charter commitments and subsequent technical choices.
- **Core Questions Answered:** Why was each major architectural, domain-policy, or tooling choice made, what trade-offs were accepted, and under what conditions should a decision be revisited?
- **Planned Documents:**
  - `MIZAN-ADR-001`: Adopt Modular Monolith Architecture *(Planned)*
  - `MIZAN-ADR-002`: Enforce Conservative Matching Policy *(Planned)*
  - `MIZAN-ADR-003`: Target Local Developer Tool for Initial Deployment *(Planned)*
  - `MIZAN-ADR-004`: Use Synthetic Financial Data for Initial Modeling & Verification *(Planned)*
  - `MIZAN-ADR-005+`: Subsequent technology stack, persistence, monetary arithmetic, and rule representation ADRs *(Planned as needed)*

### `09-delivery/` — Delivery Roadmap, Risks & Readiness (`DEL`)

- **Purpose:** Governs project execution milestones, transition gates from Discovery/Documentation to Implementation, project risk tracking, cross-area dependencies, and pre-implementation readiness checklists.
- **Core Questions Answered:** When is documentation sufficiently complete and internally consistent to authorize implementation? What risks threaten delivery or domain fidelity, and how are they mitigated?
- **Planned Documents:**
  - `MIZAN-DEL-001`: Phased Delivery Roadmap & Phase Gates *(Planned)*
  - `MIZAN-DEL-002`: Project Risk & Mitigation Register *(Planned)*
  - `MIZAN-DEL-003`: Implementation Readiness Checklist *(Planned)*

---

## 4. Recommended Document Creation Order

`[DECISION]` Documentation MUST be authored in dependency-ordered waves so upstream business truth, domain language, and invariants anchor downstream architecture, technical specifications, and tests.

### Dependency Flow Across Waves

```mermaid
flowchart TD
    W0["Wave 0: Workspace Governance (MIZAN-GOV-001, MIZAN-GOV-002)"]
    W1["Wave 1: Business Context & Baseline ADRs (01-business, 08-decisions)"]
    W2["Wave 2: Domain Glossary, Channels & Conservative Rules (02-domain)"]
    W3["Wave 3: Business Goals & Product Scope / Requirements (01-business, 03-product)"]
    W4["Wave 4: Modular Monolith Architecture & Integrity Invariants (04-architecture, 06-reliability-security, 08-decisions)"]
    W5["Wave 5: Technical Design & Verification Scenarios (05-technical-design, 07-testing)"]
    W6["Wave 6: Delivery Roadmap & Implementation Readiness Gate (09-delivery)"]

    W0 --> W1
    W1 --> W2
    W2 --> W3
    W3 --> W4
    W4 --> W5
    W5 --> W6
```

### Ordered Creation Sequence

| Order | Wave | Document ID | Working Title | Area | Primary Dependencies | Rationale | Current Status |
| :---: | :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Wave 0 | `MIZAN-GOV-002` | Documentation Standards & Governance Rules | Root (`docs/`) | Charter | Establishes IDs, metadata, epistemic rules, and cross-referencing before any authoring begins. | `CREATED` (`DRAFT`) |
| 2 | Wave 0 | `MIZAN-GOV-001` | Documentation Index & Workspace Roadmap | Root (`docs/`) | `MIZAN-GOV-002` | Defines workspace map, area boundaries, and authoring roadmap. | `CREATED` (`DRAFT`) |
| 3 | Wave 1 | `MIZAN-BIZ-001` | Business Context & Case Study Profile | `01-business/` | `MIZAN-GOV-001`, `MIZAN-GOV-002` | Grounds Northstar Commerce context and separates `[FACT]` from `[ASSUMPTION]`. | `PLANNED` |
| 4 | Wave 1 | `MIZAN-BIZ-002` | Finance Operations & Reconciliation Pain Points | `01-business/` | `MIZAN-BIZ-001` | Captures Finance Department investigation needs across gateways, bank transfers, and COD. | `PLANNED` |
| 5 | Wave 1 | `MIZAN-BIZ-004` | Consolidated Assumptions & Open Questions Register | `01-business/` | `MIZAN-BIZ-001`, `MIZAN-BIZ-002` | Consolidates and expands the seed register from `MIZAN-GOV-001` into a dedicated tracker. | `PLANNED` |
| 6 | Wave 1 | `MIZAN-ADR-001` .. `004` | Foundational Charter ADRs (Monolith, Conservative Policy, Local Tool, Synthetic Data) | `08-decisions/` | `MIZAN-BIZ-001` | Formalizes constraints, trade-offs, and reversibility of the four baseline project commitments. | `PLANNED` |
| 7 | Wave 2 | `MIZAN-DOM-001` | Domain Glossary & Ubiquitous Language | `02-domain/` | `MIZAN-BIZ-001`, `MIZAN-BIZ-002` | Eliminates terminology drift before modeling rules, requirements, or schemas. | `PLANNED` |
| 8 | Wave 2 | `MIZAN-DOM-002` | Payment Channels & Source System Semantics | `02-domain/` | `MIZAN-DOM-001` | Models internal ledger vs. payment gateways, direct bank transfers, and COD couriers. | `PLANNED` |
| 9 | Wave 2 | `MIZAN-DOM-003` | Conservative Matching & Reconciliation Rules | `02-domain/` | `MIZAN-DOM-002`, `MIZAN-ADR-002` | Defines explicit matching criteria and strict anti-false-positive posture (`DR-NNN`). | `PLANNED` |
| 10 | Wave 2 | `MIZAN-DOM-004` | Discrepancy & Exception Classification Taxonomy | `02-domain/` | `MIZAN-DOM-003` | Formalizes deterministic exception classes and explicit rule triggers (`DR-NNN`). | `PLANNED` |
| 11 | Wave 2 | `MIZAN-DOM-005` | Traceable Evidence & Investigation Model | `02-domain/` | `MIZAN-DOM-003`, `MIZAN-DOM-004` | Defines evidence lineage required by Finance investigators. | `PLANNED` |
| 12 | Wave 3 | `MIZAN-BIZ-003` | Business Requirements & Success Criteria | `01-business/` | Wave 1, Wave 2 | Formalizes `BR-NNN` tied to domain outcomes and measurable goals. | `PLANNED` |
| 13 | Wave 3 | `MIZAN-PRD-001` | Product Vision, Scope & MVP Boundaries | `03-product/` | `MIZAN-BIZ-003`, `MIZAN-ADR-003`, `MIZAN-ADR-004` | Separates Local Developer Tool MVP scope from future enterprise features. | `PLANNED` |
| 14 | Wave 3 | `MIZAN-PRD-002` | Functional Requirements Specification | `03-product/` | `MIZAN-PRD-001`, Wave 2 | Defines `FR-NNN` mapped directly to `BR-NNN` and `DR-NNN`. | `PLANNED` |
| 15 | Wave 3 | `MIZAN-PRD-003` | Non-Functional Requirements Specification | `03-product/` | `MIZAN-PRD-001` | Defines `NFR-NNN` for determinism, accuracy, auditability, and local performance. | `PLANNED` |
| 16 | Wave 3 | `MIZAN-PRD-004` | Synthetic Financial Data Specification | `03-product/` | `MIZAN-DOM-002`, `MIZAN-PRD-001`, `MIZAN-ADR-004` | Defines `SDR-NNN` covering realistic channel behaviors and injected discrepancies. | `PLANNED` |
| 17 | Wave 3 | `MIZAN-PRD-005` | Local Developer Tool Interaction & Investigation Workflows | `03-product/` | `MIZAN-PRD-002` | Specifies developer/analyst workflows for running jobs and inspecting evidence. | `PLANNED` |
| 18 | Wave 4 | `MIZAN-ARC-001` | Architecture Overview & System Context | `04-architecture/` | Wave 3, `MIZAN-ADR-001` | Establishes system context, external source boundaries, and component overview. | `PLANNED` |
| 19 | Wave 4 | `MIZAN-ARC-002` | Modular Monolith Module Boundaries & Dependency Rules | `04-architecture/` | `MIZAN-ARC-001`, `MIZAN-ADR-001` | Defines strict internal module contracts and forbidden dependencies. | `PLANNED` |
| 20 | Wave 4 | `MIZAN-REL-001` | Financial Data Integrity, Determinism & Idempotency | `06-reliability-security/` | `MIZAN-DOM-003`, `MIZAN-PRD-003`, `MIZAN-ARC-001` | Establishes invariants (monetary precision, replay safety, immutability) before technical schema design. | `PLANNED` |
| 21 | Wave 4 | `MIZAN-ARC-003` | Reconciliation & Evidence Pipeline Architecture | `04-architecture/` | `MIZAN-ARC-002`, `MIZAN-REL-001` | Designs end-to-end ingestion, matching, classification, and evidence persistence flow. | `PLANNED` |
| 22 | Wave 4 | `MIZAN-ARC-004` | Local Tool Runtime & Enterprise Evolution Topology | `04-architecture/` | `MIZAN-ARC-003`, `MIZAN-ADR-003` | Explains local packaging and clean migration path toward Finance Department hosting. | `PLANNED` |
| 23 | Wave 4 | `MIZAN-REL-002`, `003` | Security/Privacy & Auditability/Observability | `06-reliability-security/` | `MIZAN-ARC-003`, `MIZAN-REL-001` | Defines data protection, audit logging, and operational diagnostics. | `PLANNED` |
| 24 | Wave 4 | `MIZAN-ADR-005+` | Implementation-Relevant Architecture ADRs | `08-decisions/` | Wave 4 | Records technology stack, persistence strategy, arithmetic precision, and rule engine ADRs. | `PLANNED` |
| 25 | Wave 5 | `MIZAN-TEC-001` .. `005` | Technical Design Specifications (Data Model, Adapters, Engine, Evidence, Synthetic Generator) | `05-technical-design/` | Wave 4 | Translates architecture and invariants into unambiguous module-level technical contracts. | `PLANNED` |
| 26 | Wave 5 | `MIZAN-TST-001` .. `003` | Test Strategy, Edge-Case Catalog & Golden Dataset Plan | `07-testing/` | Wave 3, Wave 5 (`TEC`) | Links every `BR`/`DR`/`FR`/`NFR` to deterministic synthetic test cases (`TC-NNN`). | `PLANNED` |
| 27 | Wave 6 | `MIZAN-DEL-001` .. `003` | Delivery Roadmap, Risk Register & Readiness Checklist | `09-delivery/` | Waves 1–5 | Confirms cross-document consistency and gates entry into `IMPLEMENTATION PHASE`. | `PLANNED` |

---

## 5. Initial Bootstrap Register: Assumptions & Open Questions

Until `MIZAN-BIZ-004` (`01-business/`) is authored in Wave 1, the baseline assumptions and open questions identified during workspace bootstrap are tracked below per [MIZAN-GOV-002](./DOCUMENTATION_STANDARDS.md) Section 9.

### 5.1 Initial Assumptions (`ASM-NNN`)

| ID | Statement | Area / Impacted Docs | Rationale | Impact if Wrong | Validation Path | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ASM-001` | Northstar Commerce's primary settlement/reporting currency is EGP (Egyptian Pound), though foreign-currency or multi-currency card edge cases may exist. | `01-business/`, `02-domain/`, `05-technical-design/` | Operating as a mid-sized B2C e-commerce company in Egypt makes EGP the expected primary ledger currency. | Canonical data model and matching rules would need immediate multi-currency / FX conversion handling. | Resolve `OQ-005` during Wave 1–2 case-study definition. | `OPEN` |
| `ASM-002` | During the Local Developer Tool phase with Synthetic Financial Data, inputs will arrive as structured local files (e.g., CSV/JSON exports) rather than live external gateway or bank APIs. | `03-product/`, `04-architecture/`, `05-technical-design/` | No external integrations or production credentials exist in a synthetic local developer setup. | Ingestion architecture would require live API client/webhook specs earlier than planned. | Resolve `OQ-002`, `OQ-003`, `OQ-007` in Wave 1–3. | `OPEN` |
| `ASM-003` | A "Conservative" matching policy prioritizes zero false-positive matches over auto-match coverage, routing ambiguous or near-match records to explicit exception queues. | `02-domain/`, `07-testing/`, `08-decisions/` | Standard financial control posture for conservative automated reconciliation. | Match tolerance thresholds and exception taxonomy boundaries would change substantially. | Formalize via `OQ-006` and `MIZAN-ADR-002`. | `OPEN` |
| `ASM-004` | Finance Department investigators require human-readable, deterministic evidence linking each matched set or flagged exception back to exact source record IDs, field diffs, and rule IDs. | `02-domain/`, `03-product/`, `06-reliability-security/` | Derived from MIZAN's stated mission to provide "traceable evidence for investigation." | Output schemas and UI/report design would require different evidence granularity. | Validate during `MIZAN-BIZ-002` and `MIZAN-DOM-005`. | `OPEN` |

### 5.2 Initial Open Questions (`OQ-NNN`)

| ID | Question | Context | Blocking Scope | Target Resolution Role | Status | Resolution Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OQ-001` | What internal system(s) represent Northstar Commerce's source of truth (e.g., e-commerce order ledger, invoicing system, ERP accounting ledger) against which external payment channels are reconciled? | Project brief names three external payment channels but does not specify internal ledger systems. | `MIZAN-BIZ-001`, `MIZAN-DOM-002`, `MIZAN-ARC-001` | Business Analyst / Domain Architect | `OPEN` | — |
| `OQ-002` | Which specific payment gateways are modeled, what export/settlement formats do they provide, and how are gateway fees, partial captures, refunds, and chargebacks structured? | Project brief specifies "Multiple payment gateways" without naming providers or formats. | `MIZAN-DOM-002`, `MIZAN-PRD-004`, `MIZAN-TEC-002` | Domain Architect / Product Lead | `OPEN` | — |
| `OQ-003` | Which bank statement formats represent "Direct bank transfers" (e.g., bank CSV, MT940, ISO 20022), and what customer reference fields link transfers to orders? | Direct bank transfers often suffer from unstructured payer references; exact case-study model is undefined. | `MIZAN-DOM-002`, `MIZAN-DOM-003`, `MIZAN-TEC-002` | Domain Architect / Finance SME | `OPEN` | — |
| `OQ-004` | How do Cash on Delivery (COD) courier partners report collections, failed deliveries, partial returns, courier fees, and delayed batch remittances? | COD is a primary channel in Egypt B2C e-commerce with distinct settlement timing and deduction behaviors. | `MIZAN-DOM-002`, `MIZAN-DOM-004`, `MIZAN-PRD-004` | Domain Architect / Finance SME | `OPEN` | — |
| `OQ-005` | Is MIZAN's initial scope single-currency (EGP) or multi-currency, and what rounding/minor-unit rules apply? | Currency and FX conversion rules strongly affect canonical schemas and conservative matching tolerances. | `MIZAN-DOM-003`, `MIZAN-TEC-001`, `MIZAN-REL-001` | Domain Architect | `OPEN` | — |
| `OQ-006` | What exact criteria define the "Conservative" matching policy (e.g., exact amount + exact reference only, bounded settlement date windows, fee tolerance = 0 vs. deterministic fee schedule)? | "Conservative" is stated as a policy direction without concrete mathematical/business boundary rules yet. | `MIZAN-DOM-003`, `MIZAN-ADR-002`, `MIZAN-TST-002` | Domain Architect / Finance SME | `OPEN` | — |
| `OQ-007` | What form factor should the "Local Developer Tool" take (CLI, library + CLI, local web dashboard) and how does it bridge to Finance Department workflows? | Initial deployment targets local developers while case-study users are Finance Department staff. | `MIZAN-PRD-001`, `MIZAN-PRD-005`, `MIZAN-ADR-003` | Product Lead / Project Architect | `OPEN` | — |
| `OQ-008` | What synthetic dataset scale, channel distribution, and anomaly injection ratios are needed for baseline verification? | Initial data strategy is Synthetic Financial Data, but sizing and scenario distributions are unspecified. | `MIZAN-PRD-004`, `MIZAN-TEC-005`, `MIZAN-TST-003` | QA / Product Lead | `OPEN` | — |
| `OQ-009` | Are there specific Egyptian tax, e-invoicing, financial recordkeeping, or data protection rules that must constrain future production phases? | Per project rules, no regulatory claims may be fabricated or assumed without verified domain guidance. | `MIZAN-BIZ-001`, `MIZAN-REL-002`, `MIZAN-REL-003` | Legal / Compliance / Business Lead | `OPEN` | — |
| `OQ-010` | When Git or another VCS is initialized, how should empty documentation area directories be handled until Wave 1 documents are authored? | Current workspace contains empty `01-business/` through `09-delivery/` directories without placeholder files. | Workspace Operations | Project Architect | `OPEN` | — |

---

## 6. Current Phase Gate & Constraints

`[FACT]` As of `2026-12-15`, only workspace initialization (`Wave 0`) is complete. No application source code, database migrations, APIs, Docker services, or executable modules have been created, and none are permitted until the documentation baseline passes readiness review (`09-delivery/`).

---

## 7. Revision History

| Version | Date | Author / Role | Summary of Changes |
| :--- | :--- | :--- | :--- |
| `0.1.0` | `2026-12-15` | Documentation Lead & Project Architect | Initial documentation index, workspace directory map, area purpose definitions, wave-based creation order, and seed register of assumptions and open questions. |
