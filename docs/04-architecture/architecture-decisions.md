# MIZAN — Architecture Decisions

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Architecture Decisions |
| **Document Path** | `docs/04-architecture/architecture-decisions.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-31` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Source Documents** | [architecture-overview.md](./architecture-overview.md); [system-context-and-boundaries.md](./system-context-and-boundaries.md); [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md); [business-requirements.md](../01-business/business-requirements.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Project Decision]` Exception recorded on `2026-12-28`: the Project Owner approved `ADR-011` (Boundary Outcome Provenance) directly. That decision record carries `Accepted` status. On `2026-12-31`, the Project Owner formally approved Phase 8.12 (Technical Processing Path) and its decisions recorded in `ADR-012`, including the exact controlled vocabulary tokens and compatibility map. That record carries `Accepted` status. On `2026-12-31`, the Project Owner formally approved Phase 8.13 (End-to-End Integration) and its decisions recorded in `ADR-013`. That record carries `Accepted` status. The containing document keeps its `Draft / Pending Review` status, and no other ADR status changed.

`[Verified Fact]` MIZAN is not implemented. No application code, deployment, schema, API, or measured result exists at the time of this draft.

---

## 2. Purpose and Scope

### 2.1 Why Architecture Decisions Are Recorded

Architecture decisions are recorded to make the reasoning, alternatives, consequences, and trade-offs of material architectural choices explicit and traceable. A reader should see what was established in the project baseline, what is only proposed, and what remains deferred.

### 2.2 In Scope

- A consistent ADR methodology and status vocabulary.
- Summary of the existing architectural baseline (`PD-06`–`PD-13`).
- Thirteen ADRs covering architecture style, deployment, input boundary, source integrity, matching philosophy, persistence, processing technology, outcome separation, evidence/provenance, run identity, boundary-outcome provenance, the technical processing path (Phase 8.12), and end-to-end integration (Phase 8.13).
- A register of deferred architecture decisions linked to existing Open Questions.
- A decision dependency map, trade-off summary, and preserved Open Questions/constraints.

### 2.3 Out of Scope

- `[Out of Scope]` Detailed module boundaries, component interfaces, package structure, and dependency rules (planned for `component-architecture.md`).
- `[Out of Scope]` Database schemas, migrations, tables, columns, and indexes.
- `[Out of Scope]` API contracts, CLI commands, UI design, and interaction formats (`OQ-006`).
- `[Out of Scope]` Detailed processing algorithms, scoring, or business timing thresholds (`OQ-022`). Matching rules and tolerances are approved in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14.
- `[Out of Scope]` Deployment topology, container configuration, and infrastructure design.
- `[Out of Scope]` Performance benchmarks, measured benefits, production requirements, or security guarantees.
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any Open Question or existing identifier.
- `[Out of Scope]` New business or product capabilities.

### 2.4 Relationship to Other Architecture Documents

| Document | Relationship |
| :--- | :--- |
| [architecture-overview.md](./architecture-overview.md) | Gives the high-level architectural view, style, areas, and quality attributes. This document records the decisions behind the direction. |
| [system-context-and-boundaries.md](./system-context-and-boundaries.md) | Defines external actors, source systems, system boundary, and conceptual boundary contracts. |
| `component-architecture.md` (planned) | Will define internal component boundaries and interfaces inside the boundary. It depends on ADR-001, ADR-004, ADR-008, ADR-009, and ADR-010. |

This document does not define detailed implementation designs.

---

## 3. ADR Methodology

### 3.1 Required ADR Structure

Every decision record in §5 contains:

1. ADR ID.
2. Title.
3. Status.
4. Context.
5. Decision.
6. Alternatives Considered.
7. Rationale.
8. Consequences.
9. Trade-offs.
10. Related Requirements and Constraints.
11. Related Open Questions.
12. References.

### 3.2 Status Vocabulary

| Status | Meaning in This Document |
| :--- | :--- |
| **Proposed** | A proposed architectural decision awaiting Project Owner review. |
| **Recorded — Established Project Decision** | Records an existing decision already in the project baseline (`PD-NNN`). This document does not grant new approval. |
| **Accepted** | Accepted by the Project Owner only. The Coding Agent never assigns this status. |
| **Superseded** | Replaced by a later approved decision. None recorded yet. |
| **Deferred** | Cannot be finalized until an Open Question is resolved or later design work occurs. |

`[Verified Fact]` `Accepted` in this register is reserved for Project Owner approval. No ADR in this draft has `Accepted` status unless it records an existing approved Project Decision. Existing `PD-NNN` decisions remain binding baseline decisions and are not changed by this document.

---

## 4. Existing Architectural Baseline

`[Project Decision]` The following are established in the project baseline. They are not new proposals.

| Baseline Decision | ID | Summary | Source |
| :--- | :--- | :--- | :--- |
| Architecture direction | `PD-12` | Modular Monolith. | `DOCUMENTATION_INDEX.md` §5.E; `assumptions-and-constraints.md` §6 |
| Deployment direction | `PD-09` | Local Developer Tool. | `DOCUMENTATION_INDEX.md` §5.E |
| Input data | `PD-08` | Synthetic Financial Data; source exports are CSV files. | `DOCUMENTATION_INDEX.md` §5.E |
| Currency scope | `PD-06` | `EGP` only. | `company-profile.md`; `assumptions-and-constraints.md` §6 |
| Payment channel | `PD-07` | Online Card Payments through a Payment Gateway only. | `company-profile.md`; `assumptions-and-constraints.md` §6 |
| Matching philosophy | `PD-10` | Conservative Matching; rules and ambiguity criteria are approved (`OQ-004`). Source limits remain under `OQ-003`. | `DOCUMENTATION_INDEX.md` §5.E; [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14 |
| Source integrity | `PD-11` | Read-only; no source modification, refunds, journal entries, or financial adjustments. | `business-goals-and-kpis.md` §4 |
| Intended technology stack | `PD-13` | Python, PostgreSQL, Polars, FastAPI, Typer, Docker, Pytest, Hypothesis. A direction, not an implementation specification. | `DOCUMENTATION_INDEX.md` §5.E |

`[Assumption]` ADR-006 and ADR-007 interpret `PD-13` at an architectural role level. Their detailed responsibility is recorded in each ADR and in the approved design. Established baseline decisions are marked "Recorded — Established Project Decision" in §5.

---

## 5. Architecture Decision Records

### ADR-001: Modular Monolith Architecture

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-001` (document-local Architecture Decision Record identifier; not a new global project convention) |
| **Title** | Modular Monolith Architecture |
| **Status** | **Recorded — Established Project Decision (`PD-12`)**; record drafted for Project Owner review |
| **Context** | MIZAN is a local reconciliation and investigation tool (`PD-09`, `CN-04`) for synthetic CSV inputs (`PD-08`) with a four-stage workflow and three boundaries (`PD-05`). No production scale, availability, or multi-team driver is established (`CN-11`). |
| **Decision** | Keep one deployable local application with internally separated architectural areas. Do not adopt distributed services. |
| **Alternatives Considered** | (a) Microservices: separate deployable services per area; (b) Unstructured monolith: one codebase with no internal area separation; (c) Serverless functions. |
| **Rationale** | A local tool does not need network-distributed operation. Internal area separation supports cohesion and testing without deployment complexity. Distributed services add operational cost with no stated requirement. |
| **Consequences** | Positive: simpler local setup, one runtime and local store, explicit internal areas. Negative: internal boundaries must be actively preserved; one runtime and store are shared constraints. |
| **Trade-offs** | Modular Monolith can degrade into an unstructured monolith if boundaries are not enforced. Extraction to services later would require explicit boundaries and is not currently required. Modular Monolith is **not** claimed to be universally superior. |
| **Related Requirements and Constraints** | `PD-12`, `CN-04`, `CN-11`; `BR-001`, `BR-018`, `BR-021`; `PR-054`, `PR-056`–`PR-062`; `CAP-001`–`CAP-039` |
| **Related Open Questions** | Dependency-direction principles are approved in principle on `2026-12-29` and recorded in [component-architecture.md](./component-architecture.md) §11.3. Detailed mapping of the 16 logical components into Python packages or modules is deferred; no registered OQ governs it. Product interaction model remains `OQ-006`. |
| **References** | [architecture-overview.md](./architecture-overview.md) §5, §6; [component-architecture.md](./component-architecture.md) §6.4, §11.3; [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6; `DOCUMENTATION_INDEX.md` §5.E |

---

### ADR-002: Local Developer Tool Deployment

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-002` (document-local) |
| **Title** | Local Developer Tool Deployment |
| **Status** | **Recorded — Established Project Decision (`PD-09`)**; record drafted for Project Owner review |
| **Context** | Initial inputs are synthetic CSV files (`PD-08`, `CN-03`). Finance Operations and the Data Team use the tool in a local case-study context. No production deployment, integration, or availability target exists (`CN-04`). |
| **Decision** | Initial deployment direction is a local developer tool. Use local execution and local persistence; do not require cloud-hosted or distributed deployment. |
| **Alternatives Considered** | (a) Cloud-hosted multi-user service; (b) distributed deployment; (c) local desktop application with a different runtime. |
| **Rationale** | Local execution fits synthetic CSV processing, repeatable local runs, and source isolation. It avoids operational overhead and production expectations not supported by current requirements. |
| **Consequences** | Positive: simple local setup, controlled snapshots, repeatable runs, no external integration. Negative: limited collaboration, availability, and multi-user operation; local data is not shared centrally. |
| **Trade-offs** | Multi-user collaboration and shared availability are limited by design. The interaction surface is not chosen here; `OQ-006` remains open. |
| **Related Requirements and Constraints** | `PD-09`, `CN-04`, `OQ-006`; `BR-018`; `PR-056`–`PR-062` |
| **Related Open Questions** | `OQ-006` interaction model; `OQ-005` synthetic dataset scope; `OQ-002` repository tracking (not deployment-affecting) |
| **References** | [architecture-overview.md](./architecture-overview.md) §5; [system-context-and-boundaries.md](./system-context-and-boundaries.md) §7; [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6 |

---

### ADR-003: CSV-Based Synthetic Input Boundary

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-003` (document-local) |
| **Title** | CSV-Based Synthetic Input Boundary |
| **Status** | **Recorded — Established Project Decision (`PD-08`)**; record drafted for Project Owner review |
| **Context** | Scenario source exports are represented as CSV files (`PD-08`). The project evaluates designed synthetic data only (`CN-03`, `ASM-002`). Production integrations are outside current scope (`CN-04`). |
| **Decision** | Accept synthetic CSV files for the four source categories (Orders, Payments, Gateway Settlements, Bank Transactions) through a local input boundary. Do not build direct production connectors. |
| **Alternatives Considered** | (a) Direct API integrations with OMS, gateway, and bank; (b) shared databases; (c) file formats other than CSV. |
| **Rationale** | Synthetic CSV supports reproducibility, controlled datasets, scenario isolation, and read-only source handling. It matches the local tool direction and avoids vendor dependency. |
| **Consequences** | Positive: repeatable fixtures, explicit file references, no vendor API assumptions. Negative: manual file preparation; no live data; validation depends on supplied file structure. |
| **Trade-offs** | File-based ingestion can hide timeliness and export-completeness issues that live integrations would expose. File schemas are not defined here (`OQ-003`, `OQ-005`). |
| **Related Requirements and Constraints** | `PD-08`, `CN-03`, `CN-04`, `OQ-003`, `OQ-005`; `BR-001`, `BR-015`, `BR-016`; `PR-001`–`PR-007`; `CAP-001`–`CAP-006` |
| **Related Open Questions** | `OQ-003`, `OQ-005`, `OQ-011`, `OQ-015` |
| **References** | [system-context-and-boundaries.md](./system-context-and-boundaries.md) §5, §8; [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6 |

---

### ADR-004: Read-Only Source Integrity

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-004` (document-local) |
| **Title** | Read-Only Source Integrity |
| **Status** | **Recorded — Established Project Decision (`PD-11`)**; this is an existing Project Decision, not a new proposal |
| **Context** | Source financial records are authoritative and independent (`ASM-013`). MIZAN supports reconciliation and investigation, not financial execution. Source integrity is a broader safety principle (`CN-05`, `CN-06`). |
| **Decision** | MIZAN never modifies, overwrites, or deletes source financial records, issues refunds, posts journal entries, or makes financial adjustments. It preserves original source values and provenance. |
| **Alternatives Considered** | (a) Allow MIZAN to correct source records; (b) allow MIZAN to execute refunds or adjustments; (c) read-only operation. |
| **Rationale** | Separating assessment from execution preserves evidence and prevents an unauthorized financial actor. Human review and external correction workflows remain outside MIZAN. |
| **Consequences** | Positive: evidence remains intact; outcomes are traceable and audit-friendly; no accidental financial action. Negative: corrections must happen outside MIZAN; MIZAN output is not a correction system. |
| **Trade-offs** | Some users may want one-step correction. That is intentionally not provided; source-record change approval remains `OQ-018`, and closure authority remains `OQ-016`. |
| **Related Requirements and Constraints** | `PD-11`, `CN-05`, `CN-06`, `BR-020`; `BR-002`, `BR-019`; `PR-005`, `PR-006`, `PR-052`, `PR-053`; `CAP-006`, `CAP-031` |
| **Related Open Questions** | `OQ-016`, `OQ-018` (authority outside MIZAN) |
| **References** | [system-context-and-boundaries.md](./system-context-and-boundaries.md) §6, §9, §10; [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6, §8 |

---

### ADR-005: Conservative Matching Philosophy

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-005` (document-local) |
| **Title** | Conservative Matching Philosophy |
| **Status** | **Recorded — Established Project Decision (`PD-10`)**; record drafted for Project Owner review |
| **Context** | Financial records use different identifiers, timestamps, and granularities (`ASM-013`). Confirming an unsupported relationship can hide a real discrepancy (`BR-013`). Ambiguous candidates must remain unconfirmed (`CN-07`). The matching rules, candidate criteria, ambiguity criteria, and tolerance boundaries are approved (`OQ-004`). Source coverage limits remain under `OQ-003`. Business-approved timing tolerances and delay thresholds (`OQ-022`) concern timing-exception classification separately and do not define matching criteria. |
| **Decision** | Apply Conservative Matching: confirm a relationship only when declared rules and available evidence support it. Preserve ambiguous candidate sets. Never select an arbitrary candidate. |
| **Alternatives Considered** | (a) Aggressive automatic matching using amount/date similarity; (b) rule-only exact matching with no ambiguity state; (c) Conservative Matching with explicit ambiguous and unmatched outcomes. |
| **Rationale** | A false confirmation is a safety failure. Preserving ambiguity and unmatched outcomes keeps uncertainty visible for human investigation. Evidence traceability and human review support this choice. |
| **Consequences** | Positive: fewer unsupported confirmations; transparent uncertainty. Negative: lower confirmed-match coverage may be correct behavior; more cases go to manual investigation. |
| **Trade-offs** | Precision and transparency take priority over automatic coverage. Manual investigation effort can rise when evidence is missing. This ADR does not restate the approved matching rules or tolerances (`OQ-004`). Timing-observation and delay-breach classification depend separately on business-approved timing tolerances and thresholds (`OQ-022`); `OQ-022` does not define matching criteria. |
| **Related Requirements and Constraints** | `PD-10`, `CN-07`, `BR-013`, `OQ-004`; `BR-014`, `BR-017`; `PR-021`–`PR-034`; `CAP-016`–`CAP-019`, `CAP-025` |
| **Related Open Questions** | `OQ-004` (partially resolved; source limits remain under `OQ-003`); `OQ-010`, `OQ-012`, `OQ-023`, `OQ-024` (approved for initial scope); `OQ-022` (open; separate timing-observation and delay-breach classification only) |
| **References** | [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [architecture-overview.md](./architecture-overview.md) §4 |

---

### ADR-006: PostgreSQL as the Intended Persistence Technology

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-006` (document-local) |
| **Title** | PostgreSQL as the Intended Persistence Technology |
| **Status** | **Accepted** — Project Owner decision recorded on `2026-12-29`. `PD-13` sets the stack direction; this record selects PostgreSQL. No schema or migration is authorized. |
| **Context** | MIZAN must retain source-faithful records, validation results, outcomes, evidence context, and run history locally (`BR-002`, `BR-017`, `BR-018`). `PD-13` names PostgreSQL as the intended stack database. No schema or migration design exists. |
| **Decision** | Use PostgreSQL as the intended local persistent store, as a proposed architectural role within the `PD-13` stack direction. Detailed tables, relationships, indexing, and migrations remain undecided. |
| **Alternatives Considered** | (a) SQLite as a lightweight local relational store; (b) file-based persistence such as JSON/CSV artifacts; (c) PostgreSQL. |
| **Rationale** | PostgreSQL provides relational structure and transactional consistency suited to structured reconciliation data, outcomes, and run history. It is already named in the intended stack. |
| **Consequences** | Positive: structured persistence, relational constraints, transactional consistency, single local database. Negative: more local operational setup than file-based storage; requires schema and migration design later. |
| **Trade-offs** | PostgreSQL adds setup and operational weight for a local tool. SQLite or file-based storage would be simpler locally but offer different concurrency and querying characteristics. Detailed persistence decisions remain proposed; no schema or migration design is defined here. |
| **Related Requirements and Constraints** | `PD-13`, `PD-09`, `PD-12`; `BR-002`, `BR-017`, `BR-018`; `PR-005`, `PR-051`, `PR-056`–`PR-060` |
| **Related Open Questions** | `OQ-025` (investigation status/notes retention scope); database schema and detailed persistence strategy remain deferred |
| **References** | [architecture-overview.md](./architecture-overview.md) §9; [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6 |

---

### ADR-007: Python and Polars for Data Processing

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-007` (document-local) |
| **Title** | Python and Polars for Data Processing |
| **Status** | **Accepted** — Project Owner decision recorded on `2026-12-29`. `PD-13` sets the stack direction; this record selects Python + Polars. Polars is optional, not mandatory across all processing paths. |
| **Context** | MIZAN processes tabular synthetic CSV inputs and evaluates reconciliation evidence (`PD-08`, `BR-001`, `BR-015`). `PD-13` names Python and Polars in the intended stack. No processing pipeline or benchmark exists. |
| **Decision** | Use Python for application and domain orchestration, with Polars as the proposed tabular processing engine for intake and comparison support. Polars is not mandatory for every processing operation. |
| **Alternatives Considered** | (a) Python with pandas; (b) SQL-first processing in PostgreSQL; (c) another language or processing engine. |
| **Rationale** | Python supports domain orchestration and is named in the intended stack. Polars is a named tabular engine suited to columnar data processing. Exact responsibilities remain for later design. |
| **Consequences** | Positive: expressive data processing and a single main language for orchestration. Negative: adds a processing dependency to learn and operate; no performance result is claimed. |
| **Trade-offs** | Pandas has broader familiarity; SQL-first leverages the database. No benchmark or measured benefit is claimed for Polars, and no engine choice is made mandatory for every operation. |
| **Related Requirements and Constraints** | `PD-13`, `PD-08`; `BR-001`, `BR-015`, `BR-018`; `PR-001`–`PR-019` |
| **Related Open Questions** | `OQ-005` (synthetic data shape); detailed processing architecture remains deferred |
| **References** | [architecture-overview.md](./architecture-overview.md) §9; [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6 |

### Phase 8.7 Final Closure Audit — ADR-006 and ADR-007

`[Verified Fact]` This audit was performed on `2026-12-29`. The Project Owner accepted both decisions on the same date. Both records are now **Accepted**.

| ADR | Exact unresolved decision | Why it is required before Phase 8.8 | Available options and consequences | Audit recommendation |
| :--- | :--- | :--- | :--- | :--- |
| `ADR-006` | Choose the local persistence store for source evidence, canonical records, outcomes, run history, and provenance. The schema and migration design are separate. | Phase 8.8 code that stores or reads records cannot run on an undecided store. The approved physical database design assumes a relational store. | **PostgreSQL:** relational constraints, transactions, and fit with the approved structure. Cost: local setup, service operation, and migration tooling. **SQLite:** simpler local setup and fewer services. Cost: different concurrency and typing behavior; the physical design and migration approach need review. **File-based storage:** simplest setup. Cost: weak constraints and transactions, harder querying and run history, and poor fit with the approved relational structure. | **PostgreSQL.** It matches `PD-13`, the approved physical database design, and the provenance and run-history needs. Accepting it does not approve any schema or migration. |
| `ADR-007` | Choose the processing runtime and tabular engine for input handling, canonical processing, and matching support. | Phase 8.8 code needs a runtime. The approved design names Python and Polars as roles. | **Python + Polars:** fits `PD-13` and the approved processing design; columnar tabular support. Cost: an extra dependency and no measured performance benefit. **Python + pandas:** broader familiarity and a mature ecosystem. Cost: the processing design and dependency records need revision; no measured benefit over Polars. **SQL-first:** uses PostgreSQL directly. Cost: moves processing into SQL, weakens local testability and portability, and does not fit the approved Python orchestration. **Another language:** high rework and no recorded benefit. | **Python + Polars.** It matches `PD-13` and the approved processing design. Keep Polars non-mandatory for every operation and claim no performance benefit without a benchmark. |

`[Project Decision]` The Project Owner accepted `ADR-006` and `ADR-007` on `2026-12-29`. PostgreSQL is the selected persistence store. Python + Polars is the selected processing runtime. Polars remains optional, and no performance superiority is claimed. This decision does not authorize schema or migration changes.

---

### ADR-008: Separation of Business Reconciliation Outcomes and Technical Processing Outcomes

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-008` (document-local) |
| **Title** | Separation of Business Reconciliation Outcomes and Technical Processing Outcomes |
| **Status** | **Proposed** — derived from existing requirements and domain/product distinctions; not yet an approved ADR |
| **Context** | The domain and product baseline separate stage-level processing outcomes from boundary-level dispositions (`BR-001`) and keep technical data-quality conditions distinct from financial discrepancies (`BR-015`, `BR-021`, `BR-022`). Input failures must not be reported as financial discrepancies (`PR-004`). |
| **Decision** | Model and report technical processing outcomes (validation/run conditions) separately from financial reconciliation outcomes (boundary dispositions and exception conditions). A failed run or failed input is not a financial discrepancy. |
| **Alternatives Considered** | (a) One combined outcome category for technical and financial conditions; (b) separate technical processing results and boundary dispositions. |
| **Rationale** | Different owners and responses apply. Technical conditions route to the Data Team; financial exceptions route to Finance Operations (`BR-021`, `ASM-011`). Mixing them would misattribute defects and distort reconciliation interpretation. |
| **Consequences** | Positive: clear routing, accurate reporting, no false financial conclusions from technical failures. Negative: more distinct outcome representations and reporting views. |
| **Trade-offs** | Extra reporting structure is needed, but it prevents misclassification. Reprocessing must distinguish run status from boundary disposition (`PR-062`). |
| **Related Requirements and Constraints** | `BR-001`, `BR-015`, `BR-018`, `BR-021`, `BR-022`; `PR-004`, `PR-044`–`PR-046`, `PR-054`, `PR-062`–`PR-067`; `CAP-024`, `CAP-032` |
| **Related Open Questions** | `OQ-017` (routing ownership); `OQ-005` (validation depth) |
| **References** | [architecture-overview.md](./architecture-overview.md) §4, §6; [system-context-and-boundaries.md](./system-context-and-boundaries.md) §8; [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) |

---

### ADR-009: Evidence and Provenance as First-Class Architectural Concerns

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-009` (document-local) |
| **Title** | Evidence and Provenance as First-Class Architectural Concerns |
| **Status** | **Proposed** — derived from existing requirements and domain/product principles; not yet an approved ADR |
| **Context** | Outcomes must link to source records, be explainable, and expose available and missing evidence (`BR-002`, `BR-017`, `BR-022`). Source values must remain unchanged (`PD-11`). Evidence packet completeness must not be treated as sufficiency (`PR-050`). |
| **Decision** | Treat evidence and provenance as first-class architectural concerns stored with every outcome, including source references, original values, missing evidence, and run/rule context. |
| **Alternatives Considered** | (a) Reconstruct evidence on demand from source files; (b) persist evidence packets and provenance with outcomes. |
| **Rationale** | Reconstruction may fail when files change or are unavailable, and cannot reliably show what was evaluated. Persisted evidence supports explainability, investigation, and later review. |
| **Consequences** | Positive: explainable outcomes, durable investigation context, explicit gaps. Negative: additional storage and data handling; completeness is still not evidence sufficiency. |
| **Trade-offs** | Storage and persistence complexity increase; the benefit is traceability and defensibility. Retention scope for investigation notes remains open (`OQ-025`). |
| **Related Requirements and Constraints** | `BR-002`, `BR-017`, `BR-022`, `PD-11`; `PR-005`, `PR-015`, `PR-047`–`PR-051`; `CAP-026`–`CAP-030` |
| **Related Open Questions** | `OQ-006` (interaction), `OQ-025` (investigation retention), `OQ-004` (evidence criteria) |
| **References** | [architecture-overview.md](./architecture-overview.md) §4, §8; [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) |

---

### ADR-010: Explicit Run Identity and Controlled Reprocessing

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-010` (document-local) |
| **Title** | Explicit Run Identity and Controlled Reprocessing |
| **Status** | **Proposed** — derived from existing requirements; not yet an approved ADR |
| **Context** | Runs must be repeatable and bound to an input snapshot and rule/configuration version (`BR-018`). Reprocessing must show added, dropped, changed, or regrouped outcomes (`PR-059`–`PR-061`). Investigation status/note retention scope remains open (`OQ-025`). |
| **Decision** | Give each run a stable identity tied to its input snapshot, period, and rule/configuration version. Distinguish reprocessing the same snapshot from processing a new snapshot. Preserve run history and comparison results. |
| **Alternatives Considered** | (a) Overwrite previous outcomes on each run; (b) no explicit run identity; (c) preserve run history with explicit identity and comparison. |
| **Rationale** | Explicit run identity makes repeatability verifiable, preserves historical outcomes, and lets users see changes across reprocessing instead of silent replacements. |
| **Consequences** | Positive: traceable history, controlled reprocessing, comparable outcomes. Negative: more stored data and comparison logic; retention scope is unresolved. |
| **Trade-offs** | Retention and storage costs trade against history and comparability. Retention periods are **not** defined here; `OQ-025` remains open. |
| **Related Requirements and Constraints** | `BR-018`; `PR-056`–`PR-062`, `PR-068`; `CAP-029`, `CAP-035`–`CAP-039` |
| **Related Open Questions** | `OQ-025`, `OQ-023` (period cutoff), `OQ-022` (timing thresholds) |
| **References** | [architecture-overview.md](./architecture-overview.md) §7; [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md) §5 |

---

### ADR-011: Boundary Outcome Provenance

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-011` (document-local) |
| **Title** | Boundary Outcome Provenance |
| **Status** | **Accepted** — approved by the Project Owner on `2026-12-28` |
| **Context** | A boundary outcome records one of three dispositions for one comparison unit. Two different origins can produce such a row. An explicit external caller can declare a disposition without any matching evaluation. The MIZAN engine can produce a disposition by evaluating the unit under the run's declared rule version. Without a stored marker, these two rows are identical, so a declared disposition could be read as an evaluated result, and could count as reconciliation coverage. The approved Matching Engine design and the approved Physical Database Design currently state that the engine produces the disposition and that an outcome row exists only when evaluation completes. |
| **Decision** | `[Project Decision]` Every newly persisted boundary outcome records `disposition_provenance`, with exactly one of two values: `caller_declared` (the disposition was supplied explicitly by an external caller; no matching evaluation is implied) or `engine_evaluated` (the disposition was produced by an actual matching evaluation by the MIZAN engine under approved evaluation rules). The column is `NOT NULL`, has no server default, and is restricted by a `CHECK` constraint to these two values. A repository insertion method alone never implies `engine_evaluated`. Provenance is determined by the producing application code path, not by a user role. One outcome per `(run_id, comparison_unit_id)` is preserved: a declared outcome is never replaced, mutated, or converted into an evaluated outcome, and a later evaluation needs a new Matching Run and its own Comparison Unit. `caller_declared` outcomes may carry disposition-aligned Match Groups or Candidate Sets; that composition is declared and does not establish evaluation, evidence sufficiency, or coverage. Run Comparison never classifies different provenance values as `Changed Outcome`. Historical provenance is never inferred. |
| **Alternatives Considered** | (a) No stored marker; rely on the caller to know how a row was produced. (b) Encode the distinction inside an existing field such as `unresolved_marker`, `reason_code`, the rule version's provisional label, or an evidence-packet marker. (c) A computed constant that is not persisted. (d) A stored, checked `disposition_provenance` column with non-null values and no default. |
| **Rationale** | Only option (d) states the distinction in storage, where every later reader can check it. Option (a) lets a declared row pass as an evaluated result. Option (b) collides with real uses of those fields: `unresolved_marker` means an unresolved disposition, `reason_code` carries a caller reason category, and the rule version labels rules, not outcomes. Option (c) cannot be checked from stored data. |
| **Consequences** | Positive: declared and evaluated outcomes stay distinguishable; coverage, completion, and comparison checks can read one explicit value; the audit trail shows which path produced each outcome. Negative: one extra column and constraint; declared outcomes form a separate reporting population; mixed-provenance comparisons are limited. The two approved design statements in Context must now be read together with this decision. |
| **Trade-offs** | A declared-recording path exists beside evaluation. This adds a second producer of outcome rows, and every consumer must read provenance. The alternative, hiding provenance in another field, misstates the data. `OQ-004` is partially resolved; `OQ-006` stays open. |
| **Related Requirements and Constraints** | `BR-001`, `BR-002`, `BR-013`, `BR-018`, `BR-022`; `PR-021`, `PR-028`, `PR-047`–`PR-051`, `PR-062`, `PR-068`; `CAP-012`, `CAP-018`, `CAP-019`, `CAP-026`–`CAP-030`, `CAP-036`–`CAP-039`; `KPI-002` |
| **Related Open Questions** | `OQ-004` (partially resolved; provenance creates no rule), `OQ-006` (interaction surface; no user role is invented), `OQ-025` (retention of investigation context). `OQ-010`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` are approved for initial scope. `OQ-022` remains open. |
| **References** | [matching-engine-design.md](../06-technical-design/matching-engine-design.md) §2, §4; [physical-database-design.md](../06-technical-design/physical-database-design.md) §3.2.3, §4.2; [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §2, §5; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.3; [data-contracts-and-schemas.md](../06-technical-design/data-contracts-and-schemas.md) §3; [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md) §4, §6 |

---

### ADR-012: Technical Processing Path and Run Reference (Phase 8.12)

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-012` (document-local) |
| **Title** | Technical Processing Path and Run Reference (Phase 8.12) |
| **Status** | **Accepted** — formal Project Owner approval recorded on `2026-12-31` for the Phase 8.12 scope, run reference, condition separation, and the exact controlled vocabulary tokens and compatibility map in physical design §3.2.5. |
| **Context** | The implemented Technical Processing Path adds `run_stage_outcome` and `technical_processing_condition`, their domain contracts, repository, use cases, queries, migration, and tests. The physical design uses older run terminology (`run_id`, `reconciliation_run`) and lists comparison as a possible `technical_processing_condition` scope. The implementation references the existing `matching_run` aggregate through `matching_run_id`, and Phase 8.11 already stores comparison-scoped technical conditions in `run_comparison_technical_condition`. |
| **Decision** | `[Project Decision]` **Phase 8.12 approval and scope.** Phase 8.12 is formally approved with the scope **Technical Processing Path**. The phase includes stage processing outcomes, technical processing conditions, stage and subject scope contracts, persistence and querying of technical processing records, database-level immutability protection, and atomic and idempotent recording. The scope covers `run_stage_outcome` and stage-level `technical_processing_condition`, their contracts, repository, use cases, queries, migration, append-only triggers, and tests. It adds no matching, financial, eligibility, or closure rule. **Run reference.** Stage outcomes and technical conditions reference the existing `matching_run` aggregate through `matching_run_id`. No separate `reconciliation_run` aggregate or database entity is introduced. `reconciliation_run` stays the existing scope reference-target token for compatibility: it is a reference-target token only, resolves to an existing `matching_run` database row, and is not renamed. **Comparison-scoped conditions.** Stage-level technical conditions stay in `technical_processing_condition`. Comparison-scoped technical conditions stay in the Phase 8.11 table `run_comparison_technical_condition`. The two models have different ownership and lifecycle and are not merged: stage-level conditions belong to a processing stage of a matching run, while comparison-scoped conditions belong to one run comparison. **Controlled vocabulary.** The exact stage names, processing outcomes, scope kinds, and `STAGE_SCOPE_KINDS` compatibility map in physical design §3.2.5 are approved exactly as implemented, with no runtime behavior change: stage names `ingestion_and_validation`, `canonical_processing`, `comparison_unit_preparation`, `matching_evaluation`, `run_completion`; processing outcomes `processed`, `rejected`, `not_applicable`, `limited_not_executed`; scope kinds `source_file`, `raw_source_record`, `validation_result`, `canonical_record`, `comparison_unit`, `reconciliation_run`. `[Verified Fact]` The two Phase 8.12 relations also reject `UPDATE`, `DELETE`, and `TRUNCATE` through PostgreSQL triggers, matching the append-only convention of Phase 8.10 and Phase 8.11. |
| **Alternatives Considered** | (a) Introduce a separate `reconciliation_run` relation and `run_id` column to match the older design text. (b) Merge comparison-scoped conditions into `technical_processing_condition`. (c) Rename the stored `reconciliation_run` reference-target token. (d) Adopt the existing `matching_run` reference, keep stage-level and comparison-scoped conditions separate, keep the compatibility token, and approve the exact implemented vocabularies and compatibility map. |
| **Rationale** | `matching_run` is the actual existing aggregate in the domain model and schema. All Phase 8.10 and Phase 8.11 relations already reference it through `matching_run_id`, so a new run entity would duplicate identity and require unrelated schema change. Stage-level conditions and comparison-scoped conditions belong to different operations, with different ownership and lifecycle, so each stays in its own table. Keeping the existing `reconciliation_run` reference-target token avoids changing stored values. Approving the exact implemented vocabulary and map keeps runtime behavior unchanged and makes the contract explicit. |
| **Consequences** | Positive: one run aggregate and one naming convention across matching, exception, comparison, and technical processing records; stage-level and comparison-scoped conditions stay with their owning operations; the exact vocabulary and compatibility map are approved and match the implementation. Negative: older design prose that says `reconciliation_run` or `run_id` must be read with this decision; the `reconciliation_run` token name differs from the `matching_run` relation it resolves to. |
| **Trade-offs** | Keeping the existing `reconciliation_run` reference-target kind token preserves compatibility with the shared `reference_target` check and existing stored values, at the cost of a name that differs from the `matching_run` relation. Renaming that token would change stored reference-target values and is not part of this decision. |
| **Related Requirements and Constraints** | `BR-001`, `BR-015`, `BR-018`, `BR-021`, `BR-022`; `PR-004`, `PR-044`–`PR-046`, `PR-054`, `PR-062`–`PR-067`; `CAP-024`, `CAP-032`; `ADR-008` (Proposed). |
| **Related Open Questions** | No Open Question is resolved, narrowed, or closed. `OQ-017` (routing ownership) and `OQ-005` (validation depth) still limit technical-condition policy. |
| **References** | [physical-database-design.md](../06-technical-design/physical-database-design.md) §3.2.2, §3.2.4, §3.2.5, §4.1, §7.2; [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §5, §6; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.4, §3.5; [data-contracts-and-schemas.md](../06-technical-design/data-contracts-and-schemas.md) §3.1; [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.C.7 |

---

### ADR-013: End-to-End Integration (Phase 8.13)

| Field | Content |
| :--- | :--- |
| **ADR ID** | `ADR-013` (document-local) |
| **Title** | End-to-End Integration (Phase 8.13) |
| **Status** | **Accepted** — formal Project Owner approval recorded on `2026-12-31` for the Phase 8.13 End-to-End Integration scope. |
| **Context** | Phases 8.8 through 8.12 implemented matching evaluation, financial discrepancy analysis, exception management, run comparison, and the technical processing path as separate capabilities. Those components already persist through existing repositories. They were not yet composed into one coherent application workflow, and no application query returned one matching run's stored result dimensions together. Matching rule versions were stored by existing persistence, but registration was not exposed as an application use case. |
| **Decision** | `[Project Decision]` **Phase 8.13 approval and scope.** Phase 8.13 is formally approved with the scope **End-to-End Integration**. The phase verifies that existing MIZAN components compose into one coherent financial reconciliation workflow, closes genuine application integration gaps, and provides a coherent read-only result view. The approved scope is: (1) matching rule configuration version registration through an application use case; (2) read-only retrieval of a coherent matching run result across existing result dimensions; (3) integration of the existing ingestion-to-matching-to-discrepancy-to-exception workflow; (4) real PostgreSQL end-to-end integration testing using synthetic CSV inputs; (5) verification of lineage, provenance, partial processing, idempotency, and source-data preservation. Phase 8.13 is not a new product, public API, dashboard, or workflow engine. It introduces no new business rule, financial policy, KPI formula, score, or financial conclusion. **Existing architecture preserved.** Matching remains read-only. Source financial records remain unmodified. Caller-declared outcomes remain distinct from engine-evaluated outcomes (`ADR-011`). Financial discrepancy conditions remain separate from technical processing conditions. Stage-level technical conditions remain separate from comparison-scoped technical conditions (`ADR-012`). Existing transaction, integrity, and idempotency guarantees are not weakened. `ADR-008` through `ADR-010` remain **Proposed**. **Run Comparison decisions preserved.** `Q-1`, `Q-2`, and `Q-3` remain pending. Phase 8.13 does not normalize cross-snapshot identities and does not change comparison behavior. `[Verified Fact]` **Engineering implementation.** `RegisterMatchingRuleVersionUseCase` builds and validates a matching rule payload with existing domain and processing functions, registers one immutable rule configuration version, reuses an identical existing label, and rejects a conflicting definition for the same label. `GetMatchingRunResultUseCase` composes existing repositories and returns `MatchingRunResult`, a read-only view that keeps result dimensions separate: run status and lifecycle fields; comparison units by boundary and eligibility; boundary outcomes and provenance; financial discrepancy conditions and typed amount roles; technical processing stage outcomes and conditions; and financial exception records. Immutable exception history remains on the existing exception-detail query. Run comparison results remain on the existing comparison query. The matching repository adds read-only `list_comparison_units` and `list_boundary_outcomes`. No database migration is required. Stage-outcome recording remains explicit; matching execution does not automatically write `run_stage_outcome` or `technical_processing_condition` rows. The end-to-end tests register a rule version, ingest synthetic CSV files, canonicalize, start and execute matching, analyze discrepancies, create exceptions, record technical processing, compare runs, and retrieve results. |
| **Alternatives Considered** | (a) Leave the existing use cases uncomposed and document only component-level tests. (b) Introduce a new workflow engine, public API, CLI, or dashboard as the integration surface. (c) Persist a new blended run-result table or introduce a Phase 8.13 migration. (d) Compose the existing application use cases, add rule-version registration and a read-only result query, reuse existing persistence, and verify the workflow with PostgreSQL end-to-end tests. |
| **Rationale** | Option (d) closes the application integration gaps without expanding product scope. A workflow engine, API, or dashboard is outside the approved Phase 8.13 boundary and remains deferred under `OQ-006`. A new result table would duplicate stored dimensions and risk blending them. Reusing existing repositories keeps financial, technical, matching, exception, and comparison records in their current stores. |
| **Consequences** | Positive: one application path can register a rule version, execute the existing workflow, and retrieve a coherent read-only result view; the four PostgreSQL scenarios verify composition, partial processing, idempotency, lineage, and source-file preservation. Negative: the result query does not replace existing specialized queries for exception history or run comparison; technical stage outcomes remain absent until they are recorded explicitly. |
| **Trade-offs** | A composed read view improves coherence, at the cost of callers still using separate queries for comparison results and exception history. Keeping stage recording explicit preserves the Phase 8.12 contract, at the cost of empty technical dimensions until a caller records those rows. |
| **Related Requirements and Constraints** | `BR-001`, `BR-002`, `BR-015`, `BR-017`, `BR-018`, `BR-021`, `BR-022`; `PR-001`–`PR-006`, `PR-044`–`PR-051`, `PR-054`, `PR-056`, `PR-062`–`PR-068`; `CAP-024`, `CAP-026`–`CAP-030`, `CAP-032`, `CAP-036`–`CAP-039`. |
| **Related Open Questions** | No Open Question is resolved, narrowed, or closed. `OQ-006` (interaction surface) remains open; Phase 8.13 adds no public API, CLI, or dashboard. `Q-1`, `Q-2`, and `Q-3` remain pending. |
| **References** | [reconciliation-execution-design.md](../06-technical-design/reconciliation-execution-design.md) §2, §5; [matching-engine-design.md](../06-technical-design/matching-engine-design.md) §7; [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md) §3; [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §6.3; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.3, §3.9; [data-flow-and-processing-architecture.md](./data-flow-and-processing-architecture.md) §2.1; [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.C.8 |

---

## 6. Deferred Architecture Decisions

All items below are `[Open Question]` or deferred design matters. None is resolved here.

| Deferred Decision | Why It Is Deferred | Evidence or Decision Needed | Affected Documents / Requirements | Blocks Architecture Direction or Only Detailed Design? |
| :--- | :--- | :--- | :--- | :--- |
| **Finance Operations interaction surface** (`OQ-006`) | Interaction model is unresolved; no UI/CLI format is assumed. | Project Owner decision on the interaction model. | `system-context-and-boundaries.md`; PRs for reporting and investigation support; `ADR-002` | Detailed design; does not block Modular Monolith or boundary. |
| **Exact matching semantics and criteria** (`OQ-004`) | Rules, tolerance boundaries, and ambiguity criteria are approved. Source coverage limits remain under `OQ-003`. | Approved domain rules in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14. | `conservative-matching-rules.md`; `BR-013`; PRs for matching outcomes; `ADR-005` | Detailed design of supported boundaries; direction is fixed by `PD-10`. |
| **Source export structures and synthetic data shape** (`OQ-003`, `OQ-005`) | Workflow details and synthetic dataset volume/schema shapes are not fixed. | Scenario details and synthetic dataset requirements approved by Project Owner. | Input validation and representation PRs; `ADR-003`; Technical Design | Detailed design of input/validation; boundary direction is fixed. |
| **Period cutoff and in-flight handling** (`OQ-023`) | Cross-period matching is deferred. No cutoff or carry-forward rule is approved. | Approved initial-scope deferral. | Input/completeness and period-related PRs; `ADR-010` | Detailed design of period-edge review; does not block architecture direction. |
| **Timing thresholds** (`OQ-022`) | Business-approved timing tolerances and delay thresholds are unresolved. | Approved timing rules from Project Owner and domain design. | Timing classification PRs (`PR-037`); `discrepancy-and-exception-taxonomy.md` timing classification | Detailed design; timing observation and boundary comparison remain possible. Timing classification does not define Conservative Matching criteria (`ADR-005`). |
| **Refund and adjustment event representation** (`OQ-012`) | Initial scope is capture-only. Refunds, partial captures, chargebacks, and adjustments are excluded. | Approved initial-scope decision. | Representation and settlement PRs; `ADR-005` | Preserve excluded events; no new scope. |
| **Source-of-truth questions** (`OQ-015`) | Whether an additional Orders source exists is unresolved. | Project Owner scenario decision. | Order representation and boundary PRs; `ADR-003` | Detailed boundary/source design. |
| **Investigation status and evidence retention** (`OQ-025`) | Business-level investigation status/notes retention scope is unresolved. | Project Owner decision on investigation status and notes scope. | Investigation PRs (`PR-055`); `ADR-009`, `ADR-010` | Detailed persistence/retention design; no retention period is defined. |
| **Database schema and detailed persistence strategy** | Only the intended stack is named (`PD-13`); no schema, table, index, or migration is defined. | Later Technical Design and persistence decisions. | `ADR-006`; Technical Design documents | Detailed design; does not block architecture direction. |
| **Detailed deployment and packaging choices** | Only the Local Developer Tool direction and intended Docker stack exist (`PD-09`, `PD-13`). | Later Architecture/Technical Design decisions on local packaging and runtime topology. | `ADR-002`; deployment design | Detailed design; no production deployment is implied. |

`[Verified Fact]` No deferred decision above is approved or resolved by this document.

---

## 7. Decision Dependency Map

`[Assumption]` The diagram shows conceptual relationships between decisions. It does not impose mandatory implementation details.

```mermaid
flowchart TB
    A["ADR-001\nModular Monolith"]
    B["ADR-002\nLocal Developer Tool"]
    C["ADR-003\nSynthetic CSV Input Boundary"]
    D["ADR-004\nRead-Only Source Integrity"]
    E["ADR-005\nConservative Matching"]
    F["ADR-006\nPostgreSQL Persistence"]
    G["ADR-007\nPython + Polars Processing"]
    H["ADR-008\nBusiness vs Technical Outcomes"]
    I["ADR-009\nEvidence & Provenance"]
    J["ADR-010\nRun Identity & Reprocessing"]
    K["ADR-011\nBoundary Outcome Provenance"]
    L["ADR-012\nTechnical Processing Path"]
    M["ADR-013\nEnd-to-End Integration"]

    B --> A
    C --> B
    D --> A
    D --> H
    D --> I
    E --> H
    E --> I
    E --> J
    H --> I
    H --> K
    I --> J
    I --> K
    A --> F
    A --> G
    C --> G
    C --> H
    F --> J
    F --> K
    I --> F
    J --> K
    H --> L
    F --> L
    J --> L
    L --> M
    J --> M
    K --> M
```

### 7.1 Reading the Map

- `ADR-001` (Modular Monolith) is grounded by `ADR-002` (local execution) and `ADR-004` (read-only integrity).
- `ADR-003` (CSV boundary) supports the local execution direction and the separation of technical input conditions.
- `ADR-005` (Conservative Matching) depends conceptually on outcome separation (`ADR-008`) and evidence (`ADR-009`).
- `ADR-009` (Evidence) and `ADR-010` (Run identity) relate to persistence (`ADR-006`).
- `ADR-011` (Boundary Outcome provenance) rests on outcome separation (`ADR-008`) and on evidence and provenance as first-class concerns (`ADR-009`). It constrains stored outcomes (`ADR-006`) and cross-run comparison (`ADR-010`).
- `ADR-012` (Technical Processing Path) rests on outcome separation (`ADR-008`), persistence (`ADR-006`), and run identity (`ADR-010`). It selects the existing `matching_run` reference, keeps stage-level and comparison-scoped conditions separate, and approves the exact implemented vocabularies and compatibility map.
- `ADR-013` (End-to-End Integration) composes the existing matching, discrepancy, exception, technical-processing, and comparison capabilities. It keeps result dimensions separate, reuses existing persistence, and does not resolve `Q-1`, `Q-2`, or `Q-3`.
- These relationships are conceptual, not mandatory technical dependencies. Exact module dependencies remain for `component-architecture.md`.

---

## 8. Trade-off Summary

| Choice | Current Direction or Status | Main Benefit | Main Cost or Limitation | Conditions That Could Justify Revisiting |
| :--- | :--- | :--- | :--- | :--- |
| **Modular Monolith vs Microservices** | Modular Monolith — established direction (`PD-12`) | Simpler local setup; clear internal areas; no distributed operations. | Shared runtime and store; internal boundaries must be enforced. | Multiple independent deployment needs, scaling needs, or separate teams with explicit production requirements. |
| **Local Tool vs Hosted Service** | Local Developer Tool — established direction (`PD-09`) | Controlled local runs; source isolation; simple setup. | Limited collaboration, availability, and multi-user operation. | Approved multi-user or shared remote operation requirement. |
| **CSV Inputs vs Direct Integrations** | Synthetic CSV inputs — established direction (`PD-08`) | Reproducible fixtures; no vendor API dependency; clear snapshots. | Manual file preparation; no live data; file-structure dependence. | Approved production integration scope with real authoritative sources and interface definitions. |
| **PostgreSQL vs SQLite / file-based persistence** | PostgreSQL selected in `ADR-006` (`Accepted`, `2026-12-29`). | Relational structure, constraints, transactional consistency. | More local setup and operational weight than file-based storage. | An approved persistence design that selects a simpler local store for current scope. |
| **Python + Polars vs Python + pandas / SQL-first** | Python + Polars selected in `ADR-007` (`Accepted`, `2026-12-29`). Polars is optional. | Columnar tabular processing and Python orchestration. | Additional dependency; performance is not measured or claimed. | Later approved processing design or evaluation that shows a simpler fit. |
| **Conservative Matching vs aggressive automatic matching** | Conservative Matching — established direction (`PD-10`) | Preserves ambiguity; avoids unsupported confirmation. | Lower automatic coverage; more manual investigation. | Never for safety-critical ambiguity; the exact criteria are approved in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14. |

`[Verified Fact]` No quantitative performance, accuracy, ROI, or availability claim is made in this table.

---

## 9. Open Questions and Constraints

### 9.1 Existing Project Decisions Preserved

All `PD-01`–`PD-13` remain unchanged. Key architecture-relevant decisions are summarized in §4 and §5. Earlier registers record them in full in [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6.

### 9.2 Existing Constraints Preserved

| Constraint | Summary | Source |
| :--- | :--- | :--- |
| `CN-01` | Online Card Payments only; COD and Direct Bank Transfers excluded. | `PD-07` |
| `CN-02` | `EGP` only; no FX or multi-currency. | `PD-06` |
| `CN-03` | Synthetic data only for current evaluation. | `PD-08` |
| `CN-04` | Local developer deployment direction. | `PD-09` |
| `CN-05` | No automatic source-system modification. | `PD-11` |
| `CN-06` | No refunds, journal entries, or financial adjustments by MIZAN. | `PD-11` |
| `CN-07` | Conservative Matching and human review for ambiguous cases. | `PD-10` |
| `CN-08` | No unsupported vendor-specific assumptions. | Business/domain sources |
| `CN-09` | No real-world performance claims. | `DOCUMENTATION_STANDARDS.md` |
| `CN-10` | Approval and baseline governance; identifiers stable. | `DOCUMENTATION_STANDARDS.md` |
| `CN-11` | Current phase boundary; business/domain before technical design. | `DOCUMENTATION_INDEX.md` |

### 9.3 Open Questions Preserved

All `OQ-001`–`OQ-027` remain unchanged and unresolved. Relevant to this document:

- `OQ-001`, `OQ-002`, `OQ-026`, `OQ-027` — traceability, repository, identifier, and path governance.
- `OQ-003`, `OQ-005`, `OQ-007`, `OQ-013` — scenario details, synthetic data, severity, and targets.
- `OQ-004` — Conservative Matching rules, candidate criteria, ambiguity criteria, and matching tolerance boundaries; `OQ-022` — business-approved timing tolerances and delay thresholds for timing-exception classification only; `OQ-023` — period cutoff and in-flight handling; `OQ-024` — order confirmation versus capture sequence.
- `OQ-006`, `OQ-025` — interaction and retained investigation context.
- `OQ-004`, `OQ-006`, `OQ-010`, `OQ-012`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-024`, `OQ-025` — unchanged by `ADR-011`. Provenance states who produced a disposition. It states no matching rule, tolerance, threshold, or interaction format.
- `OQ-008`, `OQ-009`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-015` — future channels/currency and scenario scope.
- `OQ-016`–`OQ-021` — governance, closure, routing, correction, escalation, review, and sign-off authorities.

`[Verified Fact]` No Open Question is resolved, downgraded, or closed by this document.

---

## 10. References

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

### Architecture Documentation

- [architecture-overview.md](./architecture-overview.md)
- [system-context-and-boundaries.md](./system-context-and-boundaries.md)

### Governing Standards

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

---

## 11. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/04-architecture/architecture-decisions.md` with ADR methodology, existing architectural baseline, ten Architecture Decision Records (`ADR-001`–`ADR-010`), deferred decisions register, decision dependency map, trade-off summary, and preserved Open Questions and constraints. |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Clarified in ADR-005 and related references that `OQ-004` governs matching rules, candidate/ambiguity criteria, and matching tolerance boundaries, while `OQ-022` separately governs business-approved timing tolerances and delay-exception classification. No decision status changed. |
| `2026-12-28` | `Draft / Pending Review` *(ADR-011 Accepted)* | Documentation / Coding Agent | Added `ADR-011` (Boundary Outcome Provenance) at the Project Owner's direction, with `Accepted` status for that record only. Updated the in-scope ADR count to eleven, added `ADR-011` to the dependency map and reading notes, and recorded that `ADR-011` resolves no Open Question. The containing document keeps its `Draft / Pending Review` status; no other ADR status, decision, or constraint changed. |
| `2026-12-29` | `Draft` / `Pending Review` *(ADR-011 Accepted)* | Documentation / Coding Agent | Added a Phase 8.7 final closure audit section for `ADR-006` and `ADR-007`. It records the unresolved decisions, why Phase 8.8 needs them, the options and consequences, and a recommendation. Corrected stale current-state rows that presented approved matching decisions as open. Both ADRs remained **Proposed** at that point. No ADR status or constraint changed. |
| `2026-12-29` | `Draft` / `Pending Review` *(ADR-006, ADR-007, ADR-011 Accepted)* | Project Owner | Accepted `ADR-006` (PostgreSQL persistence store) and `ADR-007` (Python + Polars processing runtime). Polars is optional, not mandatory across all paths. No schema, migration, or performance claim is authorized. `ADR-008` to `ADR-010` remain `Proposed`. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Updated active `ADR-006` and `ADR-007` status wording to Accepted and linked the `ADR-001` module-boundary gap to component-architecture §11.3. No ADR status, decision, rule, Open Question, or approval changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Project Owner decision on `2026-12-29`: dependency-direction principles are approved in principle in component-architecture §11.3, and detailed package/module mapping is deferred. `ADR-001` and all other ADR statuses are unchanged. |
| `2026-12-31` | `Draft / Pending Review` *(ADR-012 Accepted)* | Documentation / Coding Agent | Added `ADR-012` (Technical Processing Path and Run Reference, Phase 8.12) recording the Project Owner directions: the Phase 8.12 scope is the implemented Technical Processing Path, referenced through `matching_run_id` to the existing `matching_run`, comparison-scoped conditions stay in Phase 8.11 `run_comparison_technical_condition`, and the exact vocabulary tokens remain a proposed decision. Updated the in-scope ADR count and dependency map. No Open Question or other ADR status changed. |
| `2026-12-31` | `Draft / Pending Review` *(ADR-012 Accepted)* | Project Owner | Formal approval of Phase 8.12 (Technical Processing Path), including the phase scope, the `matching_run_id` reference to the existing `matching_run`, the separation of stage-level `technical_processing_condition` from comparison-scoped `run_comparison_technical_condition`, the `reconciliation_run` reference-target clarification, and the exact implemented controlled vocabularies and `STAGE_SCOPE_KINDS` compatibility map in physical design §3.2.5. No runtime behavior, Open Question, or other ADR status changed. |
| `2026-12-31` | `Draft / Pending Review` *(ADR-013 Accepted)* | Documentation / Coding Agent | Added `ADR-013` (End-to-End Integration, Phase 8.13) recording the approved Phase 8.13 scope, the rule-version registration use case, the read-only matching-run result query, reuse of existing persistence, and the decision that no Phase 8.13 migration is required. Updated the in-scope ADR count and dependency map. `ADR-008`–`ADR-010` remain `Proposed`. `Q-1`–`Q-3` remain pending. No Open Question or other ADR status changed. |
| `2026-12-31` | `Draft / Pending Review` *(ADR-013 Accepted)* | Project Owner | Formal approval of Phase 8.13 (End-to-End Integration), including matching rule version registration through an application use case, read-only retrieval of a coherent matching run result, integration of the existing workflow, PostgreSQL end-to-end verification with synthetic CSV inputs, and verification of lineage, provenance, partial processing, idempotency, and source-data preservation. No new business rule, public API, dashboard, comparison-behavior change, or Open Question resolution is approved. |
