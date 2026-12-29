# MIZAN — Persistence and Storage Design

## 1. Purpose and Scope

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Persistence and Storage Design |
| **Document Path** | `docs/05-data-architecture/persistence-and-storage-design.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** (data architecture continuation; the baseline phase in `PD-01` / `CN-11` remains the `Documentation and Discovery Phase`) |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Last Updated** | `2026-12-28` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Related Documents** | [data-architecture-overview.md](./data-architecture-overview.md); [canonical-data-model.md](./canonical-data-model.md); [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md); [architecture-overview.md](../04-architecture/architecture-overview.md); [architecture-decisions.md](../04-architecture/architecture-decisions.md); [component-architecture.md](../04-architecture/component-architecture.md); [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [business-requirements.md](../01-business/business-requirements.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Documentation / Coding Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, database schema, API contract, physical data store, or measured result exists at the time of this draft. This document defines a **conceptual persistence and storage design**, not a physical database implementation specification.

### 1.2 Why MIZAN Requires an Explicit Persistence Model

`[Project Decision]` MIZAN is read-only toward source financial records and never modifies, repairs, or deletes them (`PD-11`, `CN-05`, `CN-06`, `BR-020`). It must also keep outcomes traceable to source evidence and to the run that produced them (`BR-002`, `BR-017`, `BR-018`, `BR-022`).

Persistence therefore cannot be treated as an incidental save step. MIZAN needs an explicit conceptual persistence model to make clear:

- What information must be retained, and why it must be retained.
- Which information is original source evidence and which is MIZAN-derived.
- How retained information relates to processing, outcomes, and investigation.
- Which integrity and lifecycle requirements apply to each category of information.
- How prior runs, prior evidence, and unresolved states remain available without silent overwrite.

### 1.3 Relationship to the Data Architecture Overview and Canonical Data Model

| Source Document | Relationship to This Document |
| :--- | :--- |
| [data-architecture-overview.md](./data-architecture-overview.md) | Defines the conceptual data layers, core data domains, lifecycle, intended PostgreSQL role, lineage needs, and integrity requirements at the architecture level. This document details the conceptual persistence responsibilities behind those layers and domains. |
| [canonical-data-model.md](./canonical-data-model.md) | Defines the conceptual entities, attributes, relationships, identifiers/references, missing-data handling, source-fact versus derived classification, and model invariants. This document describes how those entities and their context are retained, without changing the canonical model. |
| [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md) | Defines source file intake, preservation, validation, valid-record release, and ingestion context. This document describes the persistence of that preserved source evidence, validation results, and canonical records. |
| [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) | Defines conceptual processing stages A–L, the three boundaries, and flow guardrails. This document stays consistent with those stages and does not redefine them. |
| [component-architecture.md](../04-architecture/component-architecture.md) | Defines 16 logical components, including Persistence as a supporting component. This document describes conceptual persistence responsibilities and does not assign new components or business rules. |
| [architecture-decisions.md](../04-architecture/architecture-decisions.md) | Records `ADR-001`–`ADR-010`. This document reflects those decisions and does not change their status. `ADR-006` is Accepted on `2026-12-29`. |
| [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) and [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) | Define domain entities, invariants, and classification concepts. This document references them without changing their status or resolving any Open Question. |
| Business and Product documentation | Provide the approved Business baseline and the pending-review Product baseline. This document assumes no additional product decisions beyond documented sources. |

`[Verified Fact]` The Business, Domain, and Architecture sources are treated as the primary baseline. The Product documents are used as documented drafts and are not assumed to be formally approved.

### 1.4 Scope

**In Scope:**

- The conceptual persistence principles and responsibilities of MIZAN.
- The information categories MIZAN must retain, why each is retained, and how each relates to processing and investigation.
- Conceptual logical persistence domains aligned with the Modular Monolith component architecture.
- Conceptual retention of source evidence, validation results, canonical records, run context, reconciliation results, and investigation context.
- Conceptual integrity, financial-precision, update, immutability, and lifecycle requirements.
- The current storage technology and deployment context.
- Relevant existing Open Questions and dependencies on proposed ADRs.

**Out of Scope:**

- `[Out of Scope]` SQL tables, columns, SQL data types, primary or foreign keys, constraints, indexes, views, triggers, migrations, and physical schemas.
- `[Out of Scope]` SQL statements, ORM models, code, and database access implementation.
- `[Out of Scope]` A separate database, schema, or physical store per logical domain.
- `[Out of Scope]` Additional storage technologies, object storage, cloud storage, or distributed storage architecture.
- `[Out of Scope]` Retention periods, backup policies, recovery guarantees, retry policies, and archiving.
- `[Out of Scope]` Matching algorithms, candidate criteria, thresholds, tolerance values, fee structures, and settlement schedules (`OQ-004`, `OQ-014`, `OQ-022`).
- `[Out of Scope]` API contracts, CLI commands, UI screens, and interaction design (`OQ-006`).
- `[Out of Scope]` A finalized investigation workflow, approval mechanism, or closure authority (`OQ-016`–`OQ-020`, `OQ-025`).
- `[Out of Scope]` New business rules, product requirements, architecture decisions, identifiers, or resolution of Open Questions.

`[Verified Fact]` Current scope is synthetic financial data supplied through CSV files (`PD-08`, `CN-03`, `ASM-002`), currency `EGP` only (`PD-06`, `CN-02`), and Online Card Payments through a Payment Gateway only (`PD-07`, `CN-01`).

### 1.5 Path and Naming Note

`[Verified Fact]` [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. This document is at `docs/05-data-architecture/persistence-and-storage-design.md`. The earlier reference to a planned `05-technical-design` directory is legacy and does not describe the current tree; no new global Open Question ID is assigned.

---

## 2. Persistence Context and Design Principles

### 2.1 Baseline Context

`[Project Decision]` Current persistence context:

- MIZAN is a **Modular Monolith** (`PD-12`, `ADR-001` recorded).
- Deployment is a **Local Developer Tool** (`PD-09`, `CN-04`, `ADR-002` recorded).
- Inputs are **synthetic CSV files** (`PD-08`, `CN-03`, `ADR-003` recorded).
- MIZAN is **read-only** toward source financial records (`PD-11`, `CN-05`, `CN-06`, `ADR-004` recorded).
- Matching is **Conservative Matching** (`PD-10`, `CN-07`, `ADR-005` recorded).
- The intended stack includes **PostgreSQL** (`PD-13`). Its persistence role is recorded in `ADR-006` (Accepted).
- Persistence is a **supporting logical component** that owns no business rules (`component-architecture.md` §4, §6.4).

`[Verified Fact]` No live source integration, production deployment, or cloud storage is assumed (`PD-09`, `CN-04`, `ASM-013`).

### 2.2 Persistence Principles

The principles below restate existing business, domain, and architecture rules for persistence. They do not introduce new requirements or matching criteria.

| # | Principle | Meaning for Persistence | Status / Source |
| :---: | :--- | :--- | :--- |
| 1 | **Preserve original source evidence** | Original supplied files, including unreadable files, are retained with their available submission context. Every record that can actually be extracted from a supplied file is retained with original values, source category, file/snapshot reference, source location, and provenance. Retention covers valid, invalid, and rejected records. Where extraction is impossible, no Raw Source Record is claimed. | `[Project Decision]` `PD-11`; `[Verified Fact]` `BR-002`, `BR-020`, `PR-003`–`PR-005`; `ADR-009` proposed |
| 2 | **Keep source facts separate from MIZAN-derived assessments** | Supplied source values are source facts. Validation results, canonical records, comparison units, matching results, boundary outcomes, discrepancy conditions, technical exceptions, and evidence packets are MIZAN-derived and must remain distinguishable. | `[Verified Fact]` `PD-11`, `BR-002`, `BR-017`, `PR-008`, `PR-052`; `canonical-data-model.md` §10 |
| 3 | **Preserve processing history** | Run identity, run context, stage-level outcomes, and run summaries are retained. Prior runs are not overwritten or lost. | `[Verified Fact]` `BR-018`, `PR-056`–`PR-062`; `ADR-010` proposed |
| 4 | **Maintain provenance and traceability** | Retained data keeps its links to preserved source evidence, source files, and run/rule context. Unavailable links are marked unavailable and are not fabricated. | `[Verified Fact]` `BR-002`, `BR-017`, `PR-016`, `PR-048`, `PR-051`; `ADR-009` proposed |
| 5 | **Support reproducible runs** | Each run is bound to one input snapshot and one rule/configuration version. Retained context supports comparison across runs on the same snapshot and rules. | `[Verified Fact]` `BR-018`, `PR-056`–`PR-060`; `ADR-010` proposed |
| 6 | **Prevent silent overwrites and destructive updates** | No retained source evidence, prior run history, or recorded outcome is silently overwritten or deleted. Derived data is not edited to hide its history. | `[Verified Fact]` `BR-002`, `BR-018`, `BR-020`, `PR-005`, `PR-058`; `ADR-004` recorded, `ADR-009` and `ADR-010` proposed |
| 7 | **Keep financial amounts precise** | Financial amounts use decimal-based representation as an implementation requirement, not binary floating-point representation. Amounts are `EGP` only. Exact precision, scale, and rounding remain deferred. | `[Project Decision]` Project Owner requirement; `PD-06`, `CN-02`; `data-architecture-overview.md` §9 |
| 8 | **Separate technical exceptions from financial discrepancies** | Validation and processing conditions are retained separately from financial discrepancy conditions and boundary dispositions. | `[Verified Fact]` `BR-015`, `BR-021`, `PR-004`, `PR-045`, `PR-054`; `ADR-008` proposed |
| 9 | **Support investigation without changing source systems** | Retained evidence and context support human review. No persistence path writes to a source system or performs a financial action. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `[Verified Fact]` `BR-019`, `BR-020`, `PR-006`, `PR-052`; `ADR-004` recorded |
| 10 | **Preserve unresolved and unavailable information explicitly** | Missing, unavailable, contradictory, ambiguous, and unresolved states are retained as explicit states. They are not replaced by defaults, guesses, or clean values. | `[Verified Fact]` `BR-002`, `BR-013`, `BR-014`, `BR-022`, `PR-031`, `PR-046`, `PR-049`; `ADR-005` recorded |

### 2.3 Evidence, Processing Results, and Investigation Context

`[Assumption]` The three persistence concerns below are conceptually distinct. They may be stored in the same database, but they must remain distinguishable in meaning and ownership.

| Persistence Concern | What It Holds | Nature | Must Not Be Confused With |
| :--- | :--- | :--- | :--- |
| **Persistence of evidence** | Original supplied files, raw source records, original values, source locations, file/snapshot references, and provenance. | Source facts and preserved source evidence. | MIZAN assessments, corrected values, or replacement source records. |
| **Persistence of processing results** | Validation results, canonical records, comparison units, candidate sets, match groups, boundary outcomes, discrepancy conditions, technical exceptions, run context, and run summaries. | MIZAN-derived processing outputs tied to a run and rule/configuration version. | Source facts, financial actions, or human approval. |
| **Persistence of investigation context** | Evidence packets, available/missing evidence markers, unresolved markers, and human review context only within documented scope. | MIZAN-supported review context. | Approval, closure, confirmed root cause, or a finalized workflow. |

`[Verified Fact]` Evidence packet completeness does not prove evidence sufficiency, correctness, or approval (`BR-017`, `BR-022`, `PR-050`). Investigation context retention scope remains open (`OQ-025`).

---

## 3. Conceptual Storage Responsibilities

`[Assumption]` The categories below are conceptual information groupings. They are not physical tables, columns, schemas, or modules. Exact structures remain deferred to Technical Design (`ADR-006` is Accepted).

### 3.1 Information Categories MIZAN Must Retain

| # | Category | What It Represents | Why It Must Be Retained | Main Relationships | Source Evidence or MIZAN-Derived | Lifecycle and Integrity Constraints |
| :---: | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Source file and snapshot context** | Supplied synthetic CSV files, source category, file reference, snapshot reference, supplied file identity where available, and submission context. The original file and its submission context are preserved even when the file cannot be read. | Locates original evidence and binds a run to its declared input snapshot (`PR-001`, `PR-005`, `PR-056`). | One snapshot contains one or more source files; one source file contains zero, one, or many raw source records. It contains zero raw source records when the file cannot be read or extraction is impossible. | Source-supplied content plus MIZAN-recorded context. | Original file context is not overwritten; a new snapshot is distinct from a prior snapshot (`PR-058`, `PR-059`). |
| 2 | **Raw source records** | Every record that can actually be extracted from a supplied file, with original values, source location, source category, and file/snapshot reference, including invalid and rejected records. | Preserves source evidence for validation, canonical representation, technical traceability, and investigation (`BR-002`, `BR-020`, `PR-005`). | Each raw record belongs to one source file; validation results reference it; valid raw records are referenced by canonical records. A raw record is not claimed where extraction was impossible. | Source facts. | Immutable; never repaired, overwritten, or deleted (`PR-003`–`PR-005`, `PR-006`). |
| 3 | **File-level and record-level validation results** | Pass/fail outcome, reason, source location, validation level, completeness observations, and reference to preserved evidence. | Explains what was validated and why a record was released, rejected, or not processed (`BR-015`, `PR-002`–`PR-004`). | Each validation result evaluates one source file or one raw source record; technical conditions reference validation results. | MIZAN-derived technical assessment. | Kept separate from financial discrepancies and boundary dispositions (`BR-021`, `ADR-008` proposed). |
| 4 | **Canonical records** | Source-faithful representation of valid preserved source records across the four stages, with unavailable-field markers and provenance. | Provides consistent input for comparison while preserving source meaning and lifecycle distinctions (`PR-008`–`PR-016`). | Each canonical record derives from one valid raw source record; canonical records participate in comparison units. | MIZAN-derived representation of source facts. | Never replaces raw source evidence; invalid or rejected records have no canonical record (`PR-005`, `PR-003`). |
| 5 | **Reconciliation run context** | Run identity, input snapshot reference, rule/configuration version, period context where supplied, declared scope, and run lifecycle context. | Binds results to a reproducible run and supports run history and comparison (`BR-018`, `PR-056`, `PR-058`). | One run references one snapshot and one rule/configuration version; one run produces many processing results. | MIZAN-derived run context. | Run status stays separate from boundary dispositions (`PR-062`); prior runs are not overwritten (`PR-058`). |
| 6 | **Comparison units and candidate sets** | The evaluated item at a declared boundary with its composition and provenance; plausible candidate counterparts where evidence does not disambiguate. | Preserves what was evaluated and keeps ambiguous candidates visible and unresolved (`PR-016`, `PR-031`, `BR-013`). | Comparison units are composed from canonical records; candidate sets associate with an `Ambiguous Candidate` outcome. | MIZAN-derived analytical constructs. | A candidate set is not a confirmed match; ambiguity is never resolved by arbitrary selection (`PD-10`, `CN-07`, `PR-032`). |
| 7 | **Match groups and matching evidence** | Confirmed composition of a multi-record relationship at a boundary and the evidence that supports it. | Explains confirmed relationships and preserves supported `1:1`, `1:N`, and `N:1` compositions (`BR-010`, `BR-023`, `PR-035`). | A match group associates with a `Confirmed Match` outcome and references constituent canonical records and provenance. | MIZAN-derived analytical construct and evidence. | A match group applies only to its evaluated boundary; it does not prove bank receipt or correctness beyond that boundary (`PR-035`, `PR-050`). |
| 8 | **Boundary outcomes** | The single disposition for each eligible comparison unit at a declared boundary: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`, with reason or unresolved marker. | Records the reconciliation result for every eligible unit and supports evidence and reporting (`BR-001`, `PR-021`, `PR-028`). | Each outcome belongs to one comparison unit, one boundary, and one run; each outcome links to an evidence packet. | MIZAN-derived assessment. | Exactly one disposition per eligible unit; not a run status, technical failure, or financial action (`PR-021`, `PR-062`). |
| 9 | **Financial discrepancy conditions** | Observable financial conditions, documented settlement components, and unexplained residuals where applicable. | Supports financial review while keeping documented components separate from residuals (`BR-008`, `PR-042`, `PR-065`). | Associated with boundary outcomes that have applicable observable financial conditions and with evidence packets. | MIZAN-derived assessment. | Not proof of loss, fraud, or root cause; documented components are not automatic discrepancy categories (`BR-008`, `BR-014`, `PR-046`). |
| 10 | **Technical exceptions** | Validation and processing conditions with reason, source location, and preserved-evidence reference. | Keeps technical input and processing conditions traceable and separate from financial discrepancies (`BR-015`, `BR-021`, `PR-004`, `PR-044`). | Reference preserved source records and validation results; may relate to run-level processing conditions. | MIZAN-derived technical assessment. | Never a financial discrepancy or boundary disposition by itself (`BR-021`, `ADR-008` proposed). |
| 11 | **Investigation evidence and resolution context** | Evidence packets, available/missing/contradictory evidence markers, unresolved markers, and human review context only within documented scope. | Supports human investigation with traceable evidence and explicit gaps (`BR-017`, `BR-019`, `PR-047`–`PR-053`). | Each evidence packet associates with a boundary outcome and references source evidence and run/rule context; investigation context associates with evidence and outcomes where retained. | MIZAN-derived evidence artifact; human review context where defined. | Packet completeness does not prove sufficiency; no automatic closure, approval, or root-cause claim (`PR-050`, `PR-052`); scope of retained notes is open (`OQ-025`). |
| 12 | **Run summaries and processing outcomes** | Stage-level processing outcomes, validation summary, reconciliation summary, run-level technical exceptions, and completion or failure context. | Gives operational visibility into what a run processed and produced, separately from boundary dispositions (`BR-001`, `PR-064`). | Summaries reference the run and its stage-level outcomes; run-level technical exceptions reference the run. | MIZAN-derived technical and processing summary. | Stage-level outcomes and boundary dispositions stay separate (`PR-064`); a run-level inconsistency is not a financial discrepancy (`PR-061`). |

### 3.2 What This Section Does Not Define

- `[Out of Scope]` Physical tables, columns, data types, keys, constraints, indexes, and storage structures.
- `[Out of Scope]` Whether one category maps to one table, several tables, or a shared structure.
- `[Out of Scope]` Retention periods, archiving, backup, or recovery policies.
- `[Out of Scope]` New business rules, matching criteria, or discrepancy classifications.

---

## 4. Logical Persistence Domains

`[Assumption]` The logical domains below are conceptual groupings of persistence responsibilities. They are not databases, schemas, modules, or packages. They are aligned with the Modular Monolith component architecture and do not assume that each domain maps to a separate database or schema.

### 4.1 Conceptual Domains

| Domain | Responsibility | Main Conceptual Entities | Dependencies on Other Domains | What It Must Not Own or Modify |
| :--- | :--- | :--- | :--- | :--- |
| **Source Evidence** | Retain supplied files, raw source records, original values, source locations, file/snapshot references, and provenance. | Source File; Raw Source Record; file/snapshot reference; source location; unavailable-field markers. | None for its own content; it is the evidence base for the other domains. | Must not own validation outcomes, canonical representation, matching results, or financial assessments. Must not modify or delete original source evidence. |
| **Validation and Canonical Data** | Retain validation results, completeness observations, technical input conditions, and canonical records derived from valid preserved records. | Validation Result; Canonical Record; technical input condition; unavailable-field marker; provenance reference. | Depends on Source Evidence for preserved records and provenance. | Must not own matching results, boundary outcomes, financial classifications, or investigation closure. Must not replace or modify source evidence. |
| **Run and Processing History** | Retain run identity, input snapshot reference, rule/configuration version, period context, run lifecycle context, stage-level outcomes, run summaries, and run comparison context. | Reconciliation Run; run context; stage-level processing outcome; run summary; run-level technical exception; run comparison context. | References Source Evidence through the input snapshot; references processing results produced by the run. | Must not own matching rules, boundary dispositions, financial classification, or source evidence. Must not overwrite prior runs. |
| **Reconciliation Results** | Retain comparison units, candidate sets, match groups, matching evidence, boundary outcomes, financial discrepancy conditions, documented components, and unexplained residuals. | Comparison Unit; Candidate Set; Match Group; Boundary Outcome; Financial Discrepancy Condition; documented settlement component; unexplained residual. | Depends on Validation and Canonical Data for canonical records and on Run and Processing History for run context. | Must not own source evidence, technical exception classification, or investigation closure. Must not convert ambiguity into a confirmed match. |
| **Investigation and Evidence** | Retain evidence packets, evidence references, available/missing/contradictory evidence markers, unresolved markers, and human review context within documented scope. | Evidence Packet; Evidence Reference; available/missing evidence marker; unresolved marker; Investigation Context within documented scope. | Depends on Source Evidence for source references, on Reconciliation Results for outcomes and conditions, and on Run and Processing History for run/rule context. | Must not own source evidence, matching rules, financial classification, or approval/closure authority. Must not replace preserved source records. |

### 4.2 Domain Dependency Diagram

`[Assumption]` This diagram shows conceptual dependency and reference direction between logical persistence domains. It does not define databases, schemas, tables, or module calls.

```mermaid
flowchart TB
    subgraph SE["Source Evidence"]
        SF["Source File"]
        RSR["Raw Source Record"]
    end

    subgraph VC["Validation and Canonical Data"]
        VR["Validation Result"]
        CR["Canonical Record"]
    end

    subgraph RH["Run and Processing History"]
        RUN["Reconciliation Run"]
        RSUM["Run Summary and Stage Outcomes"]
    end

    subgraph RR["Reconciliation Results"]
        CU["Comparison Unit"]
        BO["Boundary Outcome"]
        MG["Match Group / Candidate Set"]
        FDC["Financial Discrepancy Condition"]
    end

    subgraph IE["Investigation and Evidence"]
        EP["Evidence Packet"]
        IC["Investigation Context - documented scope"]
    end

    SF --> RSR
    RSR -->|"preserved evidence evaluated by"| VR
    VR -->|"valid records only"| CR
    CR -->|"composed into"| CU
    CU -->|"one disposition per unit"| BO
    BO -->|"when Confirmed Match"| MG
    BO -->|"when Ambiguous Candidate"| MG
    BO -->|"applicable observable financial conditions"| FDC
    RUN -.->|"run context"| BO
    RUN -.->|"run context"| RSUM
    BO -->|"every recorded outcome"| EP
    FDC --> EP
    RSR -.->|"source references"| EP
    IC -.->|"review context where retained"| EP
```

### 4.3 Relationship to the Modular Monolith Components

`[Verified Fact]` The logical domains align with existing component ownership and do not create new components (`component-architecture.md` §4, §6.4).

| Logical Persistence Domain | Main Related Components | Ownership Note |
| :--- | :--- | :--- |
| **Source Evidence** | Source Data Preservation; Input Management | Source Data Preservation owns preservation of original supplied files, extracted records, and provenance. Persistence retains it without owning business rules. |
| **Validation and Canonical Data** | Data Validation; Canonical Domain Model; Technical Exception Management | Data Validation owns validation outcomes; Canonical Domain Model owns canonical representation; Technical Exception Management owns technical conditions. |
| **Run and Processing History** | Run Management; Reprocessing and Comparison; Reconciliation Orchestration | Run Management owns run identity and context; Reprocessing and Comparison owns run comparison; Persistence retains history. |
| **Reconciliation Results** | Comparison Unit and Match Group Representation; Matching Policy; Boundary Outcome Management; Discrepancy Classification | Matching Policy owns matching semantics; Boundary Outcome Management owns disposition recording; Discrepancy Classification owns financial condition categorization. |
| **Investigation and Evidence** | Evidence Management; Investigation Support | Evidence Management owns evidence assembly and traceability; Investigation Support owns presentation of review context. |

`[Verified Fact]` Persistence is a supporting component. Durable-state consumers depend on Persistence; Persistence depends on no business component and owns no business rules (`component-architecture.md` §6.4).

---

## 5. Source Evidence Persistence

`[Assumption]` Source evidence persistence is conceptual. It does not define file storage mechanisms, physical tables, or a storage location design.

### 5.1 What Is Retained

| Retained Element | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Original supplied files** | The synthetic CSV files supplied for the four source categories, preserved with their supplied content and context. The original file and its available submission context are preserved even when the file cannot be read. | No supplied file is silently skipped or modified (`PR-001`, `PR-006`; `PD-11`). |
| **Raw source records** | Every record that can actually be extracted from a supplied file, with original values, including records later found valid, invalid, or rejected. Where extraction is impossible, no Raw Source Record is claimed. Where extraction is partial, the original file and successfully extracted records remain preserved and the failure is recorded explicitly. | Preserved before or independently of validation outcomes (`PR-003`–`PR-005`; `BR-002`, `BR-020`). |
| **Source category** | The declared input category: Orders, Payment Transactions, Gateway Settlements, or Bank Transactions. | One file is associated with one declared source category; inconsistent category context is recorded explicitly (`PR-001`; `BR-015`). |
| **File and snapshot references** | References that locate a record in its supplied file and declared input snapshot. | Retained for valid, invalid, and rejected records (`PR-005`, `PR-056`). |
| **Source location** | The position of the record within the source file, such as row or record position, where available. | Used to trace validation failures and technical conditions to the affected record (`PR-003`, `PR-004`). |
| **Original supplied values** | The values exactly as supplied, without repair, normalization, defaulting, or substitution. | Never modified, repaired, or overwritten (`PR-003`, `PR-005`; `BR-002`, `BR-020`). |
| **Unavailable fields** | Explicit markers for fields absent from the source or provided incompletely. | Distinguishable from empty values; never inferred from another source (`PR-049`, `PR-012`, `PR-014`). |
| **Provenance** | Links to source category, snapshot, run context, and supplied origin context where available. | Remains attached to preserved records, validation results, and released records (`PR-016`, `PR-048`; `ADR-009` proposed). |

### 5.2 Why Raw Source Evidence Is Immutable

- `[Verified Fact]` Source records are read-only. MIZAN never modifies, overwrites, deletes, repairs, or substitutes source financial records (`PD-11`, `CN-05`, `CN-06`, `BR-020`, `PR-006`).
- `[Verified Fact]` Original values are the only reliable record of what the source actually supplied. Source identifiers and references may be absent, duplicated, truncated, reused, or formatted differently (`ASM-013`, `PR-015`).
- `[Verified Fact]` Evidence must let a reviewer follow an outcome back to the exact source record, amount, and timestamp where those values exist (`BR-002`, `PR-048`).
- `[Verified Fact]` Reprocessing and later runs must use the same preserved source evidence without overwriting it (`PR-058`, `PR-059`; `ADR-010` proposed).

### 5.3 Why Invalid and Rejected Records Remain Preserved

- `[Verified Fact]` Invalid or rejected records remain preserved with original values, file/snapshot reference, and source location. They are not deleted, repaired, or substituted (`PR-003`–`PR-005`; `BR-020`).
- `[Verified Fact]` A rejected record receives an explicit validation reason and stage-level processing outcome with a reason, and remains traceable through its preserved source evidence (`PR-004`, `PR-045`; `BR-015`).
- `[Verified Fact]` Rejection is a technical condition routed to Technical Exception Management. No boundary disposition is created from the rejection alone (`PR-004`, `PR-045`; `BR-021`; `ADR-008` proposed).
- `[Verified Fact]` Preserving invalid records supports technical troubleshooting by the Data Team and keeps the supplied input set complete for review (`PD-04`, `ASM-011`; `BR-015`, `BR-021`).
- `[Verified Fact]` An unreadable file does not imply that extractable Raw Source Records exist. The original file and its available submission context remain retained, extraction or file-level failure is recorded explicitly, any records that were successfully extracted are preserved where possible, and no records are fabricated (`PR-001`–`PR-005`; `BR-015`; `source-data-and-ingestion-model.md` §7.2).

### 5.4 Why Validation Results Must Not Overwrite Original Values

- `[Verified Fact]` Validation evaluates the preserved source input. A validation outcome is recorded in a Validation Result that references the preserved record, not by editing the record (`PR-005`, `PR-004`; `BR-002`).
- `[Verified Fact]` Overwriting original values would destroy the evidence needed to explain validation failures and would mix source facts with MIZAN-derived assessments (`BR-002`, `BR-017`; `canonical-data-model.md` §10).
- `[Verified Fact]` Canonical records are derived from valid preserved records and never replace them (`PR-005`, `PR-008`–`PR-016`).

### 5.5 Linking Source Evidence to Later Data

- `[Verified Fact]` Each canonical record references its valid preserved raw source record and provenance (`PR-016`, `PR-048`).
- `[Verified Fact]` Comparison units, match groups, boundary outcomes, and evidence packets trace to source evidence through supported references or mark a link unavailable (`PR-016`, `PR-048`, `PR-051`).
- `[Verified Fact]` Invalid or rejected records remain referenceable through validation results and technical conditions (`PR-003`, `PR-004`).
- `[Verified Fact]` No link is fabricated, and no universal cross-system identifier is assumed (`ASM-013`, `BR-002`, `PR-015`, `PR-048`).

### 5.6 File Identity versus MIZAN Internal References

- `[Verified Fact]` The original file name or identity belongs to the supplied context where available. Its uniqueness and availability are not guaranteed.
- `[Assumption]` MIZAN records a file reference and snapshot reference to identify the supplied file and its input set reliably. Exact formats, naming, and generation strategy are not finalized (`OQ-001`).
- `[Verified Fact]` A MIZAN file reference must not replace the supplied file identity context; both remain available where supplied, and an unavailable supplied name is marked unavailable rather than invented.
- `[Verified Fact]` Re-uploading the same file is distinct from receiving a new file or a new snapshot. Prior preserved files are not overwritten (`PR-058`, `PR-059`).

---

## 6. Canonical and Validation Data Persistence

`[Assumption]` Validation and canonical persistence is conceptual. It does not define physical tables, columns, or data types.

### 6.1 What Is Retained

| Retained Element | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Canonical records** | Source-faithful representations derived from valid preserved source records across the four stages. | Built only from valid preserved records; never replace raw source evidence (`PR-005`, `PR-008`–`PR-016`). |
| **Validation results** | File-level and record-level pass/fail outcomes with reasons and source locations. | Kept separate from financial discrepancies and boundary dispositions (`BR-015`, `BR-021`, `PR-002`–`PR-004`). |
| **Validation reasons and technical conditions** | The reason a file or record failed, the affected source location, and the technical input condition. | Routed to Technical Exception Management; never a financial discrepancy by themselves (`PR-004`, `PR-044`; `ADR-008` proposed). |
| **Source-to-canonical references** | The link from each canonical record to its valid preserved raw source record, source file, and source location. | Required for traceability; unavailable links are marked unavailable (`PR-016`, `PR-048`). |
| **Unavailable information** | Explicit markers for fields the source does not provide or provides incompletely. | Distinguishable from empty values; never invented or inferred from another source (`PR-049`, `PR-012`, `PR-014`). |
| **Source-specific identifiers and statuses** | Source-provided identifiers, references, statuses, and lifecycle context preserved as supplied. | Preserved as supplied; no universal cross-system identifier is assumed (`PR-015`, `ASM-013`). |

### 6.2 Required Distinctions

- `[Verified Fact]` Canonical records do not replace raw source evidence. They are a derived representation built from valid preserved records (`PR-005`, `PR-008`–`PR-016`).
- `[Verified Fact]` Only valid preserved records proceed to canonical representation. Invalid or rejected records remain preserved but do not become valid canonical records (`PR-003`–`PR-005`; `data-flow-and-processing-architecture.md` §3.B, §3.D).
- `[Verified Fact]` Validation results are derived information. They record an assessment of preserved input, not a change to the input (`BR-015`, `PR-002`–`PR-004`).
- `[Verified Fact]` Invalid records remain preserved and traceable through validation results, original values, file/snapshot reference, and source location (`PR-003`, `PR-004`).
- `[Verified Fact]` Canonical representation must preserve the source meaning and provenance. It must not repair values, flatten lifecycle distinctions, or create unsupported links (`PR-008`–`PR-016`; `canonical-data-model.md` §2, §10).
- `[Verified Fact]` Completeness observations are recorded as evidence only. MIZAN does not claim formal completeness sign-off (`BR-016`, `PR-007`; `OQ-021`).

---

## 7. Reconciliation Run and Processing History

`[Assumption]` Run and processing history persistence is conceptual. It does not define physical tables, run-state enums, or scheduling mechanisms.

### 7.1 Information Retained for a Reconciliation Run

| Information | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Run identity** | The stable identity of one execution of MIZAN against a declared snapshot and rule/configuration version. | Unique per run; exact format is deferred (`PR-056`, `OQ-001`; `ADR-010` proposed). |
| **Input snapshot reference** | The declared set of supplied files and their references for the run. | A run is bound to exactly one input snapshot (`PR-056`, `BR-018`). |
| **Rule/configuration version** | The declared version of matching and processing rules applied in the run. | A run is bound to exactly one rule/configuration version (`PR-056`, `BR-018`). |
| **Period context where supplied** | The declared period context for the run where the source supplies one. | Recorded where supplied; period cutoff and in-flight handling remain unresolved (`OQ-023`, `PR-038`). |
| **Processing lifecycle and status** | The overall status and progress context of the run. | Exact status vocabulary is not defined here; run status stays separate from boundary dispositions (`PR-062`). |
| **Stage-level outcomes** | Per eligible in-scope source record: processed successfully, rejected with reason, or marked not applicable under a declared processing rule. | Reported and retained separately from boundary dispositions (`PR-045`, `PR-064`; `BR-001`). |
| **Validation summary** | A conceptual summary of file-level and record-level validation results, including valid, invalid, and rejected counts and observed technical conditions. | Reflects supplied inputs only; does not claim completeness sign-off or correctness (`BR-016`, `PR-007`). |
| **Reconciliation summary** | A conceptual summary of stage, comparison-unit, and boundary results produced in the run's scope. | Boundary outcomes remain separate from run status (`PR-062`, `PR-063`). |
| **Run-level technical exceptions** | Technical conditions that apply to the run as a whole rather than to one record. | Never presented as a financial discrepancy (`PR-061`, `BR-021`; `ADR-008` proposed). |
| **Completion or failure context** | Context describing whether the run completed or failed and the associated limitations. | Failure is a technical condition, not a financial discrepancy (`PR-006`, `PR-061`; `ADR-008` proposed). |

### 7.2 Required Run-History Rules

- `[Verified Fact]` Each run is bound to exactly one input snapshot and one rule/configuration version (`PR-056`, `BR-018`; `ADR-010` proposed).
- `[Verified Fact]` A run must not mix snapshots or rule versions. A second snapshot or rule version requires a distinct run identity (`PR-056`, `PR-059`).
- `[Verified Fact]` Reprocessing creates a distinct run with its own run identity and comparable outcomes. Prior run history and prior evidence are not overwritten (`PR-058`, `PR-059`; `BR-018`).
- `[Verified Fact]` Previous run history remains available for review and comparison (`PR-058`, `PR-060`).
- `[Verified Fact]` Identical snapshot and rule versions should support comparable outcomes under a declared stable outcome identity (`PR-057`, `PR-060`).
- `[Verified Fact]` Repeatability or consistency does not prove reconciliation correctness (`BR-022`, `PR-070`).
- `[Verified Fact]` A run-level processing inconsistency on identical snapshot and rules is reported as a run-level exception with the difference set visible. It is not automatically a financial discrepancy (`PR-061`, `BR-022`; `ADR-008` proposed).
- `[Verified Fact]` Run status must not change, mask, or replace a boundary disposition (`PR-062`, `BR-001`).
- `[Verified Fact]` Retained outcomes and their run context provide the data needed to evaluate the existing `KPI-001`–`KPI-012` definitions against synthetic fixtures, without redefining a formula or inventing a target (`PR-069`; `CN-03`).
- `[Verified Fact]` Comparison of two retained runs is a separate operation defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md); persistence retains the runs and their outcomes and does not perform comparison itself.

### 7.3 What This Section Does Not Define

- `[Out of Scope]` Retry policies, recovery guarantees, scheduling policies, and run retention periods.
- `[Out of Scope]` Exact run states or status enums.
- `[Out of Scope]` Physical storage of run history.

---

## 8. Reconciliation Results Persistence

`[Assumption]` Reconciliation results persistence is based on the canonical model entities and the documented boundaries. It introduces no new matching rules, thresholds, or discrepancy classifications.

### 8.1 What Is Retained

| Retained Element | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Comparison units** | The item evaluated at one declared adjacent boundary, with composition, provenance, eligibility basis, and run/rule context. | One eligible unit receives exactly one boundary disposition (`PR-016`, `PR-021`). |
| **Candidate sets** | Two or more plausible candidate counterparts preserved when available evidence does not disambiguate them. | Never a confirmed match; ambiguity is never resolved by arbitrary selection (`PD-10`, `CN-07`, `BR-013`, `PR-031`, `PR-032`). |
| **Match groups** | The confirmed composition of a multi-record relationship at a boundary, with constituent canonical records and provenance. | Exists only for a `Confirmed Match`; applies only to its evaluated boundary (`PR-023`, `PR-035`, `BR-010`). |
| **Matching evidence** | The supporting evidence, missing evidence, contradictory evidence, disposition, and rule/configuration version for the assessment. | Retains references to the source evidence that supports it (`PR-035`, `PR-048`). |
| **Boundary outcomes** | The single disposition for each eligible comparison unit at a declared boundary, with its `disposition_provenance` (`caller_declared` or `engine_evaluated`), and reason category or explicit unresolved marker. | Exactly one per eligible unit; not a run status, technical failure, or financial action (`PR-021`, `PR-028`, `PR-062`). A declared outcome is retained, is never converted into an evaluated outcome, and is reported apart from evaluated coverage (`ADR-011`). |
| **Financial discrepancy conditions** | Observable financial conditions where an applicable observable financial condition is present. | Not proof of loss, fraud, or root cause (`BR-014`, `PR-046`; `discrepancy-and-exception-taxonomy.md` §6). |
| **Documented settlement components** | Documented fees, refund deductions, and adjustments present in the source report where in scope. | Kept separate from unexplained residuals; not automatic discrepancy categories (`BR-008`, `PR-042`, `PR-065`; `CN-08`). |
| **Unexplained residuals where applicable** | The remaining gross-to-net or compared-amount difference not explained by documented components. | Remains visible and unexplained; no undocumented component is invented (`BR-008`, `PR-042`; `CN-08`). |

### 8.2 Required Distinctions

- `[Verified Fact]` A Candidate Set is not a confirmed Match Group. A Match Group exists only for a `Confirmed Match`; a Candidate Set only for an `Ambiguous Candidate` (`PD-10`, `CN-07`, `BR-013`, `PR-031`).
- `[Verified Fact]` An ambiguous candidate must remain ambiguous. MIZAN must not select the first, nearest, highest-ranked, or any arbitrary candidate (`PR-029`–`PR-032`).
- `[Verified Fact]` A Boundary Outcome is not necessarily a discrepancy. Every eligible unit receives a disposition, but only outcomes with applicable observable financial conditions proceed to Discrepancy Classification (`BR-001`, `PR-021`; `component-architecture.md` §6.5).
- `[Verified Fact]` A `caller_declared` boundary outcome is not an evaluated result. It is stored with its provenance value, its composition stays declared, and it never counts as evaluated coverage or a Confirmed Match (`ADR-011`).
- `[Verified Fact]` A financial discrepancy condition is distinct from a technical exception. Validation or processing conditions never become financial discrepancies by themselves (`BR-015`, `BR-021`, `PR-004`, `PR-045`; `ADR-008` proposed).
- `[Verified Fact]` Documented components must remain distinguishable from unexplained residuals (`BR-008`, `PR-042`, `PR-065`).
- `[Verified Fact]` Matching results must retain references to the source evidence that supports them. Unsupported links are marked unavailable and not fabricated (`PR-048`, `BR-002`).
- `[Verified Fact]` Supported `1:1`, `1:N`, and `N:1` compositions are preserved and not forced into one-to-one pairing (`BR-010`, `BR-023`, `PR-023`).
- `[Verified Fact]` The preserved settlement-to-bank cardinality wording conflict is not resolved by persistence design. Storage must not assume a single cardinality pattern (`canonical-data-model.md` §7.2; `reconciliation-domain-model.md` §10.2).

---

## 9. Investigation and Evidence Persistence

`[Assumption]` Investigation and evidence persistence is limited to documented scope. It does not define a finalized investigation workflow, user interface, retention period, or approval mechanism.

### 9.1 Investigation Context Associations

| Associated Object | Conceptual Relationship | Guardrails / References |
| :--- | :--- | :--- |
| **Relevant source records** | Evidence packets and review context reference preserved source records or mark a reference unavailable. | No source record is modified (`PR-006`, `PR-048`). |
| **Canonical records** | Evidence packets reference the canonical records considered at the boundary. | Canonical records remain derived representations, not source evidence (`PR-008`–`PR-016`). |
| **Reconciliation run** | Evidence packets and review context retain the run identity, snapshot, period context where supplied, and rule/configuration version. | Run context is attached to each evidence packet (`PR-051`). |
| **Boundary outcome** | Each evidence packet accompanies its boundary outcome. Investigation context associates with outcomes where retained. | One evidence packet per boundary outcome (`PR-047`, `BR-017`). |
| **Discrepancy or technical exception** | Evidence packets retain applicable financial condition context and separate technical condition context where relevant. | Financial and technical context stay separate (`BR-021`, `PR-054`). |
| **Supporting evidence** | Evidence references, available/missing/contradictory evidence markers, and evidence limitations. | Missing evidence is marked explicitly; packet completeness does not prove sufficiency (`PR-049`, `PR-050`, `PR-067`). |
| **Review and resolution context where supported** | Human review status or notes only within documented scope where defined. | Scope of retained investigation status and notes remains open (`OQ-025`, `PR-055`). No approval mechanism is invented. |

### 9.2 Three Distinguishable Kinds of Investigation Information

| Kind | Meaning | Nature | Guardrails / References |
| :--- | :--- | :--- | :--- |
| **Original source evidence** | Preserved source files and raw source records, original values, source locations, and provenance. | Source facts. | Immutable; never replaced by derived evidence (`PD-11`, `BR-002`, `PR-005`). |
| **MIZAN-generated evidence** | Evidence packets, evidence references, matching rationale, financial and technical condition context, available/missing markers, and run/rule context assembled for a boundary outcome. | MIZAN-derived evidence artifact. | Quotes source facts while keeping them labelled as source facts; completeness does not prove sufficiency (`BR-017`, `PR-050`; `ADR-009` proposed). |
| **Investigation notes or review context** | Human review status, observations, or notes where defined. | MIZAN-supported human review context. | Not approval, closure, or confirmed root cause; scope remains open (`BR-019`, `PR-052`, `PR-055`; `OQ-025`). |

### 9.3 Required Guardrails

- `[Verified Fact]` MIZAN supports human review and must not close a case, write off an amount, adjust a value, assert a root cause, or assign approval authority (`PD-11`, `BR-019`, `PR-052`).
- `[Verified Fact]` Unresolved cases remain visible and open with their evidence and unresolved status (`PR-053`, `BR-019`).
- `[Verified Fact]` Every recorded boundary outcome is preserved in evidence, whether or not a financial condition applies (`PR-047`; `component-architecture.md` §6.5).
- `[Verified Fact]` Evidence packets keep business and technical context separate (`BR-021`, `PR-054`).
- `[Open Question]` `OQ-006` (interaction surface) and `OQ-025` (investigation status and note retention scope) remain unresolved. No workflow, interface, retention period, or approval mechanism is defined here.

---

## 10. Data Integrity and Relationships

`[Assumption]` The integrity requirements below are conceptual. They do not define database constraints, foreign keys, indexes, or exact identifier formats; physical enforcement remains deferred to Technical Design.

### 10.1 Conceptual Integrity Requirements

| # | Integrity Requirement | Conceptual Rule | Guardrails and References |
| :---: | :--- | :--- | :--- |
| 1 | **Stable internal references** | MIZAN-internal references for runs, events, outcomes, evidence, and source locations stay stable across the data lifecycle so that later comparison and review can rely on them. | `PR-016`, `PR-060`; `OQ-001`; formats deferred. |
| 2 | **Source provenance** | Every retained record retains its connection to the preserved source evidence, source file, source location, and source category where available. | `BR-002`, `PR-005`, `PR-048`; `ADR-009` proposed. |
| 2a | **Outcome provenance** | Every retained boundary outcome records whether the engine evaluated it or an external caller declared it, and that value is never inferred from the disposition or overwritten. | `BR-001`, `BR-013`, `PR-021`, `PR-028`; `ADR-011` accepted. |
| 3 | **Referential traceability** | Every canonical record references its valid preserved source record; every comparison unit and match group references its canonical and source provenance; every boundary outcome references its boundary, comparison unit, and run context; every evidence packet references its outcome, source evidence, and run/rule context. | `BR-001`, `BR-002`, `BR-017`, `BR-018`, `PR-016`, `PR-048`, `PR-051`; missing links are marked unavailable. |
| 4 | **Run and snapshot consistency** | A run is bound to exactly one input snapshot and one rule/configuration version. Results carry the context of the run that produced them and are not mixed across runs. | `BR-018`, `PR-056`, `PR-059`, `PR-062`; `ADR-010` proposed. |
| 5 | **Source evidence immutability** | Preserved source files, raw source records, original values, source locations, and provenance are never modified, repaired, overwritten, or deleted. | `PD-11`, `CN-05`, `CN-06`, `BR-002`, `BR-020`, `PR-003`–`PR-006`; `ADR-004` recorded. |
| 6 | **Derived-result separation** | Source facts, validation results, canonical records, matching results, boundary outcomes, financial conditions, technical exceptions, and evidence packets remain distinguishable in retention, and derived results never replace source evidence. | `PD-11`, `BR-002`, `BR-017`, `PR-008`, `PR-052`; `canonical-data-model.md` §10. |
| 7 | **Financial precision** | Financial amounts are retained as exact decimal values, not binary floating-point values, and remain `EGP`-denominated. | `[Project Decision]` Project Owner requirement; `PD-06`, `CN-02`; §11. |
| 8 | **Explicit missing or unavailable information** | Missing, unavailable, or incomplete information is retained as an explicit state with its source reference and remains distinguishable from an empty value. | `BR-002`, `BR-022`, `PR-049`; `canonical-data-model.md` §9. |
| 9 | **Preservation of ambiguous states** | Candidate sets and ambiguous outcomes are retained as ambiguous. They are never converted into confirmed relationships or excluded arbitrarily. | `PD-10`, `CN-07`, `BR-013`, `PR-031`, `PR-032`; `ADR-005` recorded. |
| 10 | **No unsupported cross-source inference** | No value, identifier, or relationship is inferred from another source system to fill a gap or fabricate a link. A missing value is not replaced by another source's value. | `ASM-013`, `BR-002`, `PR-015`, `PR-048`. |

### 10.2 Key Relationships Between Persistence Domains

- `[Verified Fact]` Source Evidence is the reference base for Validation and Canonical Data and for Investigation and Evidence. Other domains reference it and must not modify it (`PR-005`, `PR-006`).
- `[Verified Fact]` Validation and Canonical Data derives from Source Evidence. Only valid preserved records produce canonical records; invalid or rejected records remain referenceable through validation results and technical conditions (`PR-003`–`PR-005`).
- `[Verified Fact]` Reconciliation Results derives from canonical records and run context. Every eligible comparison unit receives exactly one boundary outcome (`PR-021`, `PR-056`).
- `[Verified Fact]` Run and Processing History binds results to a run, snapshot, period context, and rule/configuration version. A distinct snapshot or rule version is a new run input, not an overwrite (`PR-056`, `PR-058`, `PR-059`).
- `[Verified Fact]` Investigation and Evidence references outcomes, conditions, source evidence, and run/rule context. Evidence does not replace source records and does not assert approval or closure (`PR-047`, `PR-048`, `PR-052`).

### 10.3 Conceptual Integrity Relationship Diagram

`[Assumption]` This diagram shows conceptual integrity and reference relationships between persistence domains. It is not a database schema, an entity-relationship diagram, or a constraint definition.

```mermaid
flowchart LR
    SE["Source Evidence\nimmutable source facts"]
    VC["Validation and Canonical Data\nderived from valid preserved records"]
    RH["Run and Processing History\nrun, snapshot, rules, summaries"]
    RR["Reconciliation Results\ndispositions and conditions"]
    IE["Investigation and Evidence\nevidence packets and review context"]

    SE -->|"preserved values and provenance"| VC
    VC -->|"valid canonical records only"| RR
    RH -.->|"run and rule context"| RR
    RH -.->|"run and rule context"| IE
    RR -->|"every recorded outcome"| IE
    SE -.->|"source references, unmodifiable"| IE
    SE -.->|"technical conditions reference preserved evidence"| IE
```

---

## 11. Financial Data Precision and Representation

### 11.1 Why Financial Values Require Exact Decimal Representation

`[Project Decision]` Financial amounts must not rely on binary floating-point representation. Conceptual money values use exact decimal semantics (`data-architecture-overview.md` §9; `canonical-data-model.md` §6.3).

`[Verified Fact]` Binary floating-point representation cannot represent many decimal fractions exactly and can introduce small differences in totals, comparisons, and residuals. For a reconciliation engine, an exact comparison between two amounts is core evidence, so amounts must keep exact decimal semantics.

### 11.2 Established Precision Rules

| Rule | Statement | Status / References |
| :--- | :--- | :--- |
| **No binary floating-point for money** | Financial amounts, totals, differences, gross-to-net comparisons, and evidence amounts must not use binary floating-point representation. | `[Project Decision]` Project Owner requirement; `data-architecture-overview.md` §9; `canonical-data-model.md` §6.3 |
| **Exact decimal semantics** | Conceptual money values use exact decimal semantics. | `[Project Decision]` Project Owner requirement |
| **PostgreSQL `NUMERIC` as a possible direction** | PostgreSQL `NUMERIC` is a possible implementation direction for decimal amounts. It is not a finalized schema decision. | `[Assumption]` consistent with `ADR-006` (Accepted); no schema is defined here |
| **Precision and scale deferred** | Exact decimal precision, scale, and rounding rules remain deferred to Technical Design. | `[Out of Scope]` `data-architecture-overview.md` §9; `canonical-data-model.md` §6.3 |
| **Currency** | Currency is `EGP` only in current scope. No other currency or FX concept is present. | `[Verified Fact]` `PD-06`, `CN-02`; `OQ-008`, `OQ-009` out of scope |

### 11.3 Distinct Financial Amount Concepts

`[Verified Fact]` The amount concepts below must remain distinct and must not be collapsed into one generic amount field (`canonical-data-model.md` §6; `reconciliation-domain-model.md` §9).

| Amount Concept | Lifecycle Position | Meaning | Must Not Be Treated As |
| :--- | :--- | :--- | :--- |
| **Order Amount** | Stage 1 — Orders | The commercial `EGP` value of the Order as supplied by the OMS. | Captured, settled, net payout, or banked amount |
| **Authorized Amount** | Stage 2 — Payments | The card amount approved or reserved by the issuer through the gateway for a payment attempt. | Captured, settled, or received money |
| **Captured Amount** | Stage 2 — Payments | The amount confirmed as captured through the gateway, full or partial, across one or more captures. | Settlement, net payout, or bank receipt |
| **Refunded Amount** | Stage 2 — Payments, reflected in Stage 3 — Gateway Settlements | The full or partial amount returned to the customer's card from previously captured funds. | A settlement-batch deduction itself |
| **Settlement Gross Amount** | Stage 3 — Gateway Settlements | The sum of positive captured transaction amounts included in a Settlement Batch before deductions. | Net Payout, bank credit, or Order Amount |
| **Documented Settlement Components** | Stage 3 — Gateway Settlements | Documented Gateway Fee, Refund Deduction, and Adjustment entries present in the source report where in scope. | Automatic discrepancy categories or proof of loss |
| **Net Payout** | Stage 3 — Gateway Settlements | The gateway-calculated `EGP` payout after documented components are applied, where supplied. | Proof of bank receipt or a Bank Credit |
| **Bank Credit Amount** | Stage 4 — Bank Transactions | The incoming `EGP` amount recorded on the corporate bank statement as supplied by the bank. | Proof that underlying captures or orders are correct, or automatically equal to Net Payout |

`[Verified Fact]` Each amount concept retains its concept name, lifecycle stage, currency (`EGP`), and provenance. Amounts from different concepts are compared explicitly at a declared boundary and never merged into one undifferentiated value (`canonical-data-model.md` §6.2).

---

## 12. Updates, Immutability, and Lifecycle

`[Assumption]` This section states conceptual update behavior. Detailed versioning and update rules remain deferred to Technical Design where unresolved.

### 12.1 Conceptual Update Behavior by Information Kind

| Information Kind | Conceptual Update Behavior | Must Never Be Silently Overwritten or Deleted | References |
| :--- | :--- | :--- | :--- |
| **Original source evidence** | Immutable. Original files, raw source records, original values, source locations, and provenance remain unchanged after preservation. | Original source files, raw source records, original values, and provenance. | `PD-11`, `BR-002`, `BR-020`, `PR-003`–`PR-006`; `ADR-004` recorded |
| **Derived validation and canonical data** | Derived from preserved evidence. A new run may produce new derived data; prior derived data tied to a prior run is not overwritten to hide earlier outcomes. | Prior validation results and canonical records tied to a prior run or snapshot. | `BR-018`, `PR-005`, `PR-058`, `PR-059`; `ADR-010` proposed |
| **Run-specific processing outputs** | Bound to one run, snapshot, and rule/configuration version. New runs create new outputs; prior run outputs remain available for comparison. | Prior run identities, summaries, outcomes, and run context. | `BR-018`, `PR-056`–`PR-062`; `ADR-010` proposed |
| **Investigation context and review outcomes** | Human review context may be added or updated where defined and supported. MIZAN never converts it into approval, closure, or confirmed root cause. | Prior investigation context where retained, within unresolved scope. | `BR-019`, `PR-052`, `PR-055`; `OQ-025` |

### 12.2 Lifecycle Guardrails

- `[Verified Fact]` No persistence path silently overwrites or deletes original source evidence (`PD-11`, `BR-020`, `PR-005`, `PR-006`).
- `[Verified Fact]` Prior run history and outcomes remain available and are not overwritten or lost (`PR-058`, `BR-018`).
- `[Verified Fact]` Recorded boundary outcomes, candidate sets, and unresolved markers are retained as recorded. They are not silently removed when a later run produces different results (`PR-031`, `PR-053`, `PR-058`).
- `[Verified Fact]` Derived objects are not all assumed immutable. A conceptual distinction exists between immutable source evidence and derived data; detailed versioning and update rules remain for Technical Design where unresolved (`ADR-006` is accepted).
- `[Out of Scope]` A general audit-log implementation, retention period, backup policy, or recovery guarantee is not invented here.
- `[Open Question]` Retention scope for investigation status and notes remains unresolved (`OQ-025`, `PR-055`).

---

## 13. Storage Technology and Deployment Context

### 13.1 Current Technology Direction

| Aspect | Current Direction | Status / References |
| :--- | :--- | :--- |
| **Persistence technology** | PostgreSQL is the intended primary relational persistence technology. | `[Project Decision]` intended stack (`PD-13`, `ADR-006` Accepted) |
| **Architecture style** | Modular Monolith: one local application with logically separated internal areas. | `[Project Decision]` `PD-12`; `ADR-001` recorded |
| **Deployment** | Local Developer Tool. | `[Project Decision]` `PD-09`, `CN-04`; `ADR-002` recorded |
| **Source inputs** | Synthetic CSV files for the four source categories. | `[Project Decision]` `PD-08`, `CN-03`; `ADR-003` recorded |
| **Processing technology** | Python and Polars are named in the intended stack. | `[Project Decision]` `PD-13`; `ADR-007` Accepted |

### 13.2 What the PostgreSQL Direction Does Not Define

- `[Verified Fact]` PostgreSQL's conceptual role does not define a physical schema, table design, data types, keys, constraints, indexes, or migrations (`ADR-006` Accepted; `data-architecture-overview.md` §7.3).
- `[Assumption]` No separate database or schema per module or logical domain is assumed. The logical persistence domains in §4 are conceptual and may share one local database.
- `[Verified Fact]` No object-storage service is assumed.
- `[Verified Fact]` No distributed storage architecture is assumed.
- `[Verified Fact]` No production-scale, high-availability, or cloud-storage requirement is established (`PD-09`, `CN-04`).
- `[Verified Fact]` `ADR-006` is **Accepted** on `2026-12-29`. Schema and migration design remain separate. This document does not change its status.
- `[Out of Scope]` Backup, recovery, replication, retention periods, archiving, and physical storage mechanisms (`OQ-025`).

### 13.3 Component Context

`[Verified Fact]` Persistence is a supporting logical component in the Modular Monolith. Durable-state consumers depend on Persistence; Persistence depends on no business component and owns no business rules (`component-architecture.md` §4, §6.4).

---

## 14. Open Questions and Dependencies

### 14.1 Relevant Existing Open Questions

All existing Open Questions remain unresolved. No Open Question is resolved, downgraded, or closed by this document.

| Open Question | Impact on Persistence Design |
| :--- | :--- |
| `OQ-001` | Identifier and traceability conventions affect file, snapshot, record, run, outcome, and evidence reference formats. No format or new prefix is defined here. |
| `OQ-003` | Source export structures affect what must be preserved for raw records, validation results, and canonical representation. No schema is invented. |
| `OQ-005` | Synthetic dataset shape and volume affect storage sizing and validation depth. No volume or size assumption is made. |
| `OQ-006` | The interaction surface affects how retained data is consumed and presented. No interface or storage access pattern is assumed. |
| `OQ-021` | Formal completeness sign-off ownership requires that completeness evidence is retained as evidence only, without a claimed sign-off. |
| `OQ-023` | Period cutoff and in-flight handling affect period context, run scope, and how period-edge records are retained and interpreted. No cutoff rule is invented. |
| `OQ-025` | Scope of retained investigation status and notes affects investigation context persistence. No retention period is defined. |
| `OQ-026` | Official Business Goal and KPI identifier convention; existing provisional labels are cited only as used in source documents. |
| `OQ-004`, `OQ-011`, `OQ-012`, `OQ-014` | Matching criteria, gateway/account scope, event scope, and fee/timing parameters affect candidate sets, match groups, documented components, and residuals. None is defined or resolved here. |
| `OQ-016`–`OQ-020` | Approval authority, tie-breaking, source-change approval, escalation, and review ownership affect investigation context and governance scope. None is invented. |
| `OQ-015`, `OQ-024` | Order source of truth and confirmation/capture sequence affect eligible order populations and canonical representation. Not resolved. |

### 14.2 Dependencies on Proposed ADRs

| Proposed ADR | Dependency | Current Status |
| :--- | :--- | :--- |
| `ADR-006` — PostgreSQL as the Intended Persistence Technology | Defines the accepted relational persistence role. This document describes conceptual responsibilities within that direction without finalizing schema. | **Accepted** (`2026-12-29`) |
| `ADR-007` — Python and Polars for Data Processing | Defines the accepted processing technology. No processing implementation or storage access mechanism is defined here. | **Accepted** (`2026-12-29`) |
| `ADR-008` — Separation of Business Reconciliation Outcomes and Technical Processing Outcomes | Defines the conceptual separation retained between financial and technical conditions. | **Proposed** — not treated as approved |
| `ADR-009` — Evidence and Provenance as First-Class Architectural Concerns | Defines the retention of evidence packets and provenance with outcomes. | **Proposed** — not treated as approved |
| `ADR-010` — Explicit Run Identity and Controlled Reprocessing | Defines run identity, run history retention, and controlled reprocessing. | **Proposed** — not treated as approved |

`[Verified Fact]` Recorded ADRs (`ADR-001`–`ADR-005`) remain recorded. No ADR status is changed by this document.

### 14.3 Document-Local Assumptions and Open Notes

| # | Assumption or Open Note | Why Used | What Would Invalidate It |
| :---: | :--- | :--- | :--- |
| 1 | `[Assumption]` The five logical persistence domains in §4 are a useful conceptual grouping. | Organizes persistence responsibilities without defining databases, schemas, or modules. | An approved persistence design that defines different logical domains. |
| 2 | `[Assumption]` Logical persistence domains may share one local database. | Keeps the model aligned with the Modular Monolith and avoids assuming one database per domain. | An approved design that defines a different storage topology. |
| 3 | `[Assumption]` Input snapshots, file references, and record references are conceptual. | Describes traceability without defining identifier formats or physical storage. | An approved identifier convention or data design (`OQ-001`). |
| 4 | `[Assumption]` PostgreSQL `NUMERIC` in §11 is a possible implementation direction, not a finalized schema decision. | Records the decimal precision direction without defining a physical type. | Technical Design decisions on precision, scale, rounding, or storage types. |
| 5 | `[Verified Fact]` No new global identifier, domain-rule prefix, decision ID, or Open Question ID is introduced by this document. | Preserves existing identifier conventions. | Not applicable; this is a guardrail, not an assumption. |
| 6 | `[Verified Fact]` Document-local path note: this file uses `docs/05-data-architecture/`, and `DOCUMENTATION_INDEX.md` §5.B lists both `05-data-architecture/` and `06-technical-design/`. | Records the current path without creating a global `OQ` ID. | Not applicable; the approved index lists this folder. |

---

## 15. References and Change History

### 15.1 References

#### Governing Standards and Navigation

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

#### Business Documentation

- [company-profile.md](../01-business/company-profile.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

#### Domain Documentation

- [domain-glossary.md](../02-domain/domain-glossary.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

#### Product Documentation

- [product-vision-and-principles.md](../03-product/product-vision-and-principles.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

#### Architecture Documentation

- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)

#### Data Architecture Documentation

- [data-architecture-overview.md](./data-architecture-overview.md)
- [canonical-data-model.md](./canonical-data-model.md)
- [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md)

### 15.2 Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-18` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/05-data-architecture/persistence-and-storage-design.md` covering purpose and scope, persistence context and design principles, conceptual storage responsibilities, logical persistence domains, source evidence persistence, canonical and validation data persistence, reconciliation run and processing history, reconciliation results persistence, investigation and evidence persistence, data integrity and relationships, financial data precision and representation, updates/immutability and lifecycle, storage technology and deployment context, relevant Open Questions, and references. No existing document was modified, and no identifier was created, renumbered, or resolved. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: added §7.2 rules covering retained outcome data for KPI evaluation (`PR-069`) and the separation of retained run history from the defined Run Comparison operation. No Open Question resolved and no status changed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation: corrected the stale §1.5 path note and §14.3 local path row to state that `DOCUMENTATION_INDEX.md` §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. No persistence rule, identifier, Open Question, or status changed. |
| `2026-12-28` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model in §8.1, §8.2, and §10.1 (new integrity requirement 2a). Declared outcomes are kept distinct from evaluated results. No other persistence rule, Open Question, or status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
