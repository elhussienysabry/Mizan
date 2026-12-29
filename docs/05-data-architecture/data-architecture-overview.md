# MIZAN — Data Architecture Overview

## 1. Purpose

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Data Architecture Overview |
| **Document Path** | `docs/05-data-architecture/data-architecture-overview.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** (data architecture continuation; the baseline phase in `PD-01` / `CN-11` remains the `Documentation and Discovery Phase`) |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Last Updated** | `2026-12-22` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Related Documents** | [architecture-overview.md](../04-architecture/architecture-overview.md); [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md); [architecture-decisions.md](../04-architecture/architecture-decisions.md); [component-architecture.md](../04-architecture/component-architecture.md); [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [business-requirements.md](../01-business/business-requirements.md); [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Documentation / Coding Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, database schema, API contract, physical data store, or measured result exists at the time of this draft. This document defines a **conceptual data architecture**, not a database implementation specification.

### 1.2 Why This Document Exists

This is the first document in the Data Architecture folder. It explains how financial data is conceptually organized, represented, preserved, processed, persisted, and traced across MIZAN. It establishes the foundation for the remaining Data Architecture documents.

The document answers these architecture-level questions:

- Which conceptual data layers exist, and what each layer is responsible for?
- Which major data domains does MIZAN handle?
- How does data move from synthetic CSV source files to reconciliation outcomes and investigation evidence?
- What is the intended conceptual role of PostgreSQL?
- Why must every result remain traceable to source records, source files, and the processing run?
- Which data integrity and financial-safety rules are architectural requirements?

### 1.3 Relationship to Existing Architecture and Domain Documentation

| Source Document | Relationship to This Document |
| :--- | :--- |
| [architecture-overview.md](../04-architecture/architecture-overview.md) | Defines the high-level architectural direction, logical areas, quality attributes, and conceptual data lifecycle. This document focuses on the data view of that direction. |
| [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md) | Defines external actors, source systems, and what crosses the MIZAN boundary. This document covers data inside and at that boundary at the architecture level. |
| [architecture-decisions.md](../04-architecture/architecture-decisions.md) | Records `ADR-001`–`ADR-010`. This document reflects those decisions and does not change their status. |
| [component-architecture.md](../04-architecture/component-architecture.md) | Defines 16 logical components, ownership, and dependency direction. This document describes data layers and domains without assigning new components. |
| [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) | Defines conceptual processing stages A–L, the three boundaries, and flow guardrails. This document stays consistent with those stages and does not redefine them. |
| [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) | Defines the conceptual reconciliation domain, entities, cardinalities, and domain invariants. This document does not duplicate or replace that model. |
| [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) and [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) | Define matching semantics and discrepancy/exception concepts. This document references them without changing their proposed or draft status. |
| Business and Product documentation | Provide the approved Business baseline and the pending-review Product baseline. This document assumes no additional product decisions beyond documented sources. |

`[Verified Fact]` The Business and Architecture sources are treated as the primary baseline. The Product documents are used as documented drafts and are not assumed to be formally approved.

### 1.4 Path and Naming Note

`[Verified Fact]` [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. This document is at `docs/05-data-architecture/data-architecture-overview.md`. The earlier reference to a planned `05-technical-design` directory is legacy and does not describe the current tree; no new global Open Question ID is assigned.

---

## 2. Data Architecture Scope

### 2.1 In Scope

- The conceptual data architecture of MIZAN across the four source categories and three reconciliation boundaries.
- Conceptual data layers: Source Files, Raw Source Records, Validated Source Records, Canonical Records, Reconciliation and Matching Results, and Discrepancies, Exceptions, and Investigation Evidence.
- Core data domains at the architecture level.
- The conceptual data lifecycle aligned with `data-flow-and-processing-architecture.md`.
- The intended conceptual role of PostgreSQL.
- The purpose of data lineage and provenance.
- Data integrity and financial-safety requirements at the architecture level.
- Existing decisions, preserved Open Questions, and dependencies on later Data Architecture documents.

### 2.2 Out of Scope

- `[Out of Scope]` Detailed canonical entity attributes, relationships, keys, identifiers, and cardinality details (planned for `canonical-data-model.md`).
- `[Out of Scope]` Detailed lineage mechanisms, provenance structures, and traceability rules (planned for `data-lineage-and-provenance.md`).
- `[Out of Scope]` PostgreSQL tables, columns, SQL data types, constraints, indexes, partitioning strategies, migrations, and physical schemas.
- `[Out of Scope]` Physical storage mechanisms, backup/recovery design, and retention periods (`OQ-025`; `ADR-006` is Accepted).
- `[Out of Scope]` Matching algorithms, scoring, numerical thresholds, tolerance values, timing windows, fee rates, and settlement schedules (`OQ-004`, `OQ-014`, `OQ-022`).
- `[Out of Scope]` API contracts, CLI commands, UI screens, and interaction design (`OQ-006`).
- `[Out of Scope]` Production integrations, live source connections, and production performance targets (`PD-08`, `PD-09`, `CN-04`; `CN-09`).
- `[Out of Scope]` New business rules, gateway contracts, fee structures, vendor behavior, source field definitions, or source-system behavior.
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any identifier or Open Question.
- `[Out of Scope]` New business requirements, product requirements, capabilities, or architecture decisions.

`[Verified Fact]` All data in current scope is synthetic financial data supplied through CSV files (`PD-08`, `CN-03`, `ASM-002`). The scope is `EGP` only and Online Card Payments through a Payment Gateway only (`PD-06`, `PD-07`, `CN-01`, `CN-02`).

---

## 3. Data Architecture Principles

The principles below translate the existing business and architecture baseline into data architecture rules. They do not introduce new requirements or matching criteria.

| # | Principle | Meaning for MIZAN Data | Status / Source |
| :---: | :--- | :--- | :--- |
| 1 | **Source data preservation** | Preserve original supplied files, including unreadable files, before or independently of validation outcomes. Preserve every record that can actually be extracted from a supplied file and its original values before or independently of validation outcomes. Validation must not delete, repair, or replace source evidence. Original values, file/snapshot reference, source location, and provenance remain intact for valid, invalid, and rejected extracted records. An unreadable file may have zero Raw Source Records; no records are fabricated. | `[Project Decision]` `PD-11`; `[Verified Fact]` `BR-002`, `BR-020`, `PR-003`–`PR-005`; `ADR-009` proposed |
| 2 | **Data integrity** | Keep source records unchanged, keep derived items traceable to their preserved source evidence and run context, mark unavailable data explicitly, and avoid silent repair, substitution, or deletion. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `[Verified Fact]` `BR-002`, `BR-017`, `BR-020`; `PR-005`, `PR-006`, `PR-012`, `PR-014` |
| 3 | **Traceability and provenance** | Every boundary outcome, technical condition, and evidence packet must be traceable to the source records and source files considered, and to the processing run and rule/configuration version. Unavailable links are marked unavailable and are not fabricated. | `[Project Decision]` `PD-11`; `[Verified Fact]` `BR-002`, `BR-017`, `BR-022`; `PR-015`, `PR-016`, `PR-048`, `PR-051`; `ADR-009` proposed |
| 4 | **Financial precision** | Financial amounts and comparisons use decimal-based representation as an implementation requirement, not binary floating-point representation. Amounts remain `EGP`-denominated. Exact precision, decimal scale, rounding rules, and storage types are deferred to technical design. | `[Project Decision]` Project Owner requirement for this document; `PD-06`, `CN-02`; `[Verified Fact]` all amounts are `EGP` only |
| 5 | **Separation of raw, validated, canonical, and derived data** | Raw source records are preserved as supplied. Validated source records record validation results against preserved records. Canonical records are a derived, source-faithful representation of valid records. Reconciliation results, match groups, outcomes, classifications, and evidence are MIZAN-derived assessments, not source facts. No derived layer replaces or overwrites the raw layer. | `[Verified Fact]` `BR-002`, `BR-020`, `PR-005`, `PR-008`–`PR-016`; `[Assumption]` layer separation in §4 aligned to `ADR-009` proposed |
| 6 | **Reproducibility and controlled reprocessing** | Bind every run to its input snapshot, period context where supplied, and rule/configuration version. Retain run history and compare outcomes across runs. Processing a new snapshot is distinct from reprocessing the same snapshot. Repeatability is verified by comparison and does not by itself prove correctness. | `[Project Decision]` `BR-018`; `[Verified Fact]` `PR-056`–`PR-062`, `PR-068`; `ADR-010` proposed |
| 7 | **Conservative handling of ambiguous or incomplete data** | Missing values are marked unavailable, not invented. Ambiguous candidate sets are preserved and are never confirmed or selected arbitrarily. Unmatched outcomes and missing evidence do not prove loss, fraud, or root cause. Technical input conditions remain separate from financial discrepancies. | `[Project Decision]` `PD-10`, `CN-07`; `[Verified Fact]` `BR-013`, `BR-014`, `BR-015`, `BR-021`, `BR-022`; `PR-021`–`PR-034`, `PR-044`–`PR-046`, `PR-049`; `ADR-005` recorded, `ADR-008` proposed |

---

## 4. Conceptual Data Layers

`[Assumption]` The layer names and grouping below are a proposed conceptual orientation for this document. They are not approved physical stores, schemas, tables, or modules. Stage letters refer to [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §3.

### 4.1 Layer Responsibilities

| Layer | Conceptual Responsibility | Relationship to Other Layers | Guardrail |
| :--- | :--- | :--- | :--- |
| **Source Files** | The synthetic CSV files supplied for the four source categories: Orders, Payments, Gateway Settlements, and Bank Transactions. Each file has a source category and file/snapshot reference. Original supplied files are preserved even when they cannot be read. | Enter MIZAN through Input Acquisition (stage A). Original files are preserved (stage C) before or independently of validation (stage B). Raw Source Records are extracted from the file only where extraction is possible. | `[Verified Fact]` Synthetic CSV only (`PD-08`, `PR-001`). No input file is silently skipped (`PR-001`). No source file is modified (`PD-11`, `PR-006`). An unreadable file may have zero Raw Source Records. |
| **Raw Source Records** | Every record that can actually be extracted from a supplied source file, with its original values, file/snapshot reference, source location, and provenance. This includes records later found valid, invalid, or rejected. Where extraction is impossible, no Raw Source Record is claimed. | Source evidence for validation (stage B), canonical representation of valid records (stage D), technical-condition traceability, and evidence packets. | `[Verified Fact]` Preserved before or independently of validation outcomes (`PR-005`; `BR-002`, `BR-020`). No silent repair, substitution, or deletion. No record is fabricated; extraction failure is recorded explicitly against the preserved original file. |
| **Validated Source Records** | The recorded validation outcome for a preserved source record: pass/fail, reason, source location, and reference to the preserved source evidence. A validated record does not replace the preserved source record. | Built by evaluating Raw Source Records during Data Validation (stage B). Valid records are released to Canonical Records; invalid or rejected records remain traceable and are not silently removed. | `[Verified Fact]` Validation failures are recorded with a reason against the file or record (`PR-002`–`PR-004`). Only valid preserved records proceed to canonical representation. |
| **Canonical Records** | A derived, source-faithful representation of valid source records across the four stages, preserving source-specific meaning, lifecycle distinctions, supplied identifiers/references, and provenance. Absent fields are marked unavailable. | Built from valid Validated Source Records and preserved source values (stage D). They are the input to Comparison Unit and Match Group Preparation (stage E). | `[Verified Fact]` No universal cross-system identifier is assumed (`ASM-013`, `PR-015`). Authorization, capture, refund, settlement, and bank concepts stay distinct (`PR-008`–`PR-014`). Canonical records do not modify or replace source evidence. |
| **Reconciliation and Matching Results** | MIZAN-derived analytical data: comparison units, match groups, candidate sets, boundary dispositions (`Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`), stage-level processing outcomes, and associated run/rule context. | Derived from Canonical Records and run context (stages E–H, K). Every eligible comparison unit at a declared boundary receives one boundary disposition. All recorded outcomes feed evidence; only outcomes with applicable observable financial conditions proceed to financial classification. | `[Verified Fact]` Boundary outcomes remain separate from run status and stage-level processing outcomes (`BR-001`, `PR-062`). Boundaries are not blended (`PR-063`). These results are assessments, not source facts or financial actions (`PD-11`). |
| **Discrepancies, Exceptions, and Investigation Evidence** | MIZAN-derived financial discrepancy conditions, technical validation/processing conditions, evidence packets, available/missing evidence markers, unresolved markers, and human investigation support context. | Derived from recorded outcomes and preserved evidence. Every recorded boundary outcome is preserved in Evidence Management; only outcomes with applicable observable financial conditions go to Discrepancy Classification. Technical conditions follow a separate path. | `[Verified Fact]` Financial and technical conditions stay separate (`BR-021`, `ADR-008` proposed). Missing evidence is marked explicitly (`PR-049`). No automatic closure, adjustment, or unsupported root-cause claim (`PR-052`, `PR-070`; `BR-014`, `BR-019`, `BR-022`). |

### 4.2 Preservation Rule for Validation

`[Verified Fact]` Validation must evaluate the preserved source input and must not destroy or replace original source evidence.

- Original supplied files are preserved even when unreadable. Their available submission context remains preserved. An unreadable file may have zero Raw Source Records.
- Raw Source Records represent records that can actually be extracted. Every extractable record is preserved before or independently of validation outcomes (`PR-003`–`PR-005`; `BR-002`, `BR-020`).
- Where extraction is partial or impossible, any successfully extracted records remain preserved, the failure is recorded explicitly against the original preserved file, and no records are fabricated.
- Validation records pass/fail results with reasons and source locations against the affected file or record (`PR-002`, `PR-003`).
- Invalid or rejected records remain preserved and traceable through original source values, file/snapshot reference, and source location. They are not deleted, silently discarded, repaired, or substituted (`PR-003`–`PR-005`; `BR-015`, `BR-020`).
- Only valid preserved records proceed to Canonical Records (`PR-003`; `data-flow-and-processing-architecture.md` §3.B, §3.D).
- Invalid or rejected records receive a stage-level processing outcome with a reason, and no boundary disposition is created from that condition alone (`PR-004`, `PR-045`).
- Technical input conditions route to Technical Exception Management, not to financial discrepancy classification (`BR-021`; `ADR-008` proposed).

### 4.3 Conceptual Layer Diagram

`[Assumption]` This diagram shows layer responsibility and data relationships. It does not define storage, schema, execution order across boundaries (`ASM-014`), or module calls.

```mermaid
flowchart TB
    subgraph IN["Input"]
        SF["Source Files\nSynthetic CSV exports\nOrders · Payments · Gateway Settlements · Bank Transactions"]
    end

    subgraph RAW["Preserved Source Evidence"]
        RSR["Raw Source Records\nsupplied values · file/snapshot reference\nsource location · provenance"]
        INR["Invalid or Rejected Records\npreserved and traceable\noriginal values · reason · source location"]
    end

    subgraph VAL["Validation and Canonical Representation"]
        VSR["Validated Source Records\npass/fail results · reasons\nreferences to preserved evidence"]
        CR["Canonical Records\nvalid records only\nsource-faithful · unavailable fields marked"]
    end

    subgraph DER["Derived MIZAN Data"]
        RMR["Reconciliation and Matching Results\ncomparison units · match groups · candidate sets\nboundary dispositions · run and rule context"]
        FIN["Financial Discrepancy Conditions\nobservable financial conditions\ndocumented components · unexplained residuals"]
        TEC["Technical Exceptions\nvalidation and processing conditions\nseparate from financial discrepancies"]
        EVI["Investigation Evidence\nevidence packets · available and missing evidence\nunresolved markers · human review context"]
    end

    RUN["Run Context\nrun identity · snapshot · period · rule version"]

    SF -->|"preserved before or independently of validation"| RSR
    RSR -->|"evaluated by validation"| VSR
    VSR -->|"valid records only"| CR
    VSR -->|"invalid or rejected remains traceable"| INR
    RSR -.->|"original values and locations"| INR
    CR --> RMR
    RMR -->|"outcomes with applicable observable financial conditions"| FIN
    RMR -->|"every recorded outcome"| EVI
    FIN --> EVI
    VSR -->|"technical input conditions"| TEC
    RSR -.->|"preserved source references"| TEC
    TEC -.->|"technical context only"| EVI
    RUN -.->|"context attached to results and evidence"| RMR
    RUN -.->|"context attached to evidence"| EVI
```

### 4.4 What the Layers Do Not Mean

- `[Verified Fact]` A layer is not a database table, schema, or physical store. Physical design is deferred (§7, §11).
- `[Verified Fact]` Validation results and canonical records are derived data; they do not replace original source evidence (`PR-005`, `PD-11`).
- `[Verified Fact]` Reconciliation and matching results are MIZAN assessments, not source financial facts and not financial actions (`PD-11`, `PR-052`).
- `[Verified Fact]` Evidence packet completeness does not prove evidence sufficiency, correctness, or approval (`PR-050`; `BR-017`, `BR-022`).

---

## 5. Core Data Domains

`[Assumption]` The domains below are conceptual groupings at the architecture level. They do not define canonical entity attributes, keys, relationships, or validation rules; those belong in `canonical-data-model.md` and the Domain documentation.

MIZAN handles two kinds of data domains:

- **Source domains**: record concepts supplied by independent source systems (Orders, Payments, Gateway Settlements, Bank Transactions).
- **MIZAN-derived domains**: analytical data produced by MIZAN (Reconciliation Runs, Matching Results, Discrepancies and Exceptions, Investigation Evidence).

### 5.1 Source Data Domains

| Domain | Conceptual Content at the Architecture Level | Primary References |
| :--- | :--- | :--- |
| **Orders** | Order records supplied by the Order Management System: supplied order identifiers/references, order amount in `EGP`, status, and timestamps where available. Order eligibility milestone and confirmation/capture sequence remain unresolved. | `PR-008`; `BR-001`, `BR-002`; `OQ-010`, `OQ-015`, `OQ-024`; `ASM-013`; `reconciliation-domain-model.md` §6.2 |
| **Payment Transactions** | Gateway-recorded payment activity represented as distinct supplied concepts where the source provides them: Payment Attempts, Authorizations, Captures, Refunds, and Gateway Transaction records/references. Authorization is not Capture; an attempt is not captured money; payment activity is not flattened into one paid flag. | `PR-009`–`PR-011`; `BR-003`, `BR-004`, `BR-007`; `ASM-008`, `ASM-013`; `reconciliation-domain-model.md` §6.2 |
| **Gateway Settlement Data** | Gateway-produced settlement records: Settlement Batches, settlement dates, Gross Amount, Net Payout, documented deductions/components, and Settlement Lines where the source provides line-level detail. Missing line detail or absent fields are marked unavailable and are not invented. | `PR-012`, `PR-013`; `BR-006`–`BR-008`; `ASM-009`; `OQ-011`, `OQ-012`, `OQ-014`; `reconciliation-domain-model.md` §6.3 |
| **Bank Transactions** | Bank statement records on the corporate `EGP` account, including Bank Credits for incoming funds, Bank Posting Date, an optional distinct Value Date where supplied, and reference/narrative context where supplied. Missing, generic, or truncated narratives are marked as unavailable or limited evidence. | `PR-014`; `BR-009`, `BR-010`; `ASM-013`; `reconciliation-domain-model.md` §6.3, §8.6 |

`[Verified Fact]` The four source domains are independent and do not share a guaranteed universal identifier or timestamp (`ASM-013`, `BR-002`). No source domain is modified by MIZAN (`PD-11`, `PR-006`).

`[Verified Fact]` A wording conflict about Settlement-to-Bank cardinality exists in the source baseline: [company-profile.md](../01-business/company-profile.md) §5.4 summarizes `1:1 or N:1` and omits split `1:N`, while detailed baseline statements and `BR-010` include `1:1`, `1:N`, and `N:1`. This document preserves the conflict without resolving it, consistent with `reconciliation-domain-model.md` §10.2 and `data-flow-and-processing-architecture.md` §5.3.

### 5.2 MIZAN-Derived Data Domains

| Domain | Conceptual Content at the Architecture Level | Primary References |
| :--- | :--- | :--- |
| **Reconciliation Runs** | Run identity, input snapshot reference, period context where supplied, rule/configuration version, declared scope, and run history context. A run is distinct from its boundary outcomes and from run status. | `PR-056`–`PR-062`; `BR-018`; `ADR-010` proposed; `data-flow-and-processing-architecture.md` §3.K |
| **Matching Results** | Comparison units, match groups preserving supported `1:1`, `1:N`, and `N:1` compositions, candidate sets, boundary dispositions (`Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`), stage-level processing outcomes, and boundary/unit/run context. | `PR-016`–`PR-034`, `PR-045`, `PR-063`; `BR-001`, `BR-010`, `BR-013`, `BR-014`, `BR-023`; `reconciliation-domain-model.md` §6.4 |
| **Discrepancies and Exceptions** | Separate domains for observable financial discrepancy conditions and for technical validation/processing conditions. Financial conditions keep documented components separate from unexplained residuals and keep symptoms separate from potential causes and confirmed root causes. Technical conditions keep reasons, source locations, and preserved-evidence references. | `PR-004`, `PR-027`, `PR-035`–`PR-046`; `BR-005`, `BR-008`, `BR-011`, `BR-012`, `BR-014`, `BR-015`, `BR-021`; `ADR-008` proposed; `discrepancy-and-exception-taxonomy.md` |
| **Investigation Evidence** | Evidence packets for boundary outcomes, available/missing/contradictory evidence markers, source record and file references, matching rationale, financial and technical condition context, run/rule context, unresolved markers, and human investigation support context. | `PR-047`–`PR-055`; `BR-017`, `BR-019`, `BR-022`; `ADR-009` proposed; `OQ-006`, `OQ-025` |

### 5.3 Domain Boundaries and Ownership

- `[Verified Fact]` Source domains remain authoritative in their source systems; MIZAN holds preserved representations and assessments, not replacement source records (`PD-11`, `ASM-013`).
- `[Verified Fact]` Gateway Settlement Data is produced by the Payment Gateway and is not an independent source system (`ASM-013`).
- `[Verified Fact]` Source data preservation and evidence management concern traceability to source records; matching policy owns matching semantics; boundary outcome management records dispositions; discrepancy classification owns financial condition categorization. Persistence supports these components and owns no business rules (`component-architecture.md` §4, §6.3, §6.4).
- `[Verified Fact]` Detailed attributes, identifiers, and relationships for these domains are not defined here. They belong in `canonical-data-model.md` and the existing Domain documentation.

---

## 6. Data Lifecycle

`[Assumption]` The lifecycle below is a conceptual data view aligned with stages A–L in [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §3. It does not define algorithms, schemas, or a mandatory comparison sequence across boundaries (`ASM-014`).

### 6.1 Conceptual Lifecycle

| Step | Conceptual Data Movement | Data-Flow Stage(s) | Conceptual Data Output |
| :--- | :--- | :--- | :--- |
| **1. Source file intake** | The Data Team supplies synthetic CSV files for the four source categories. MIZAN records each file's source category and file/snapshot reference. | A. Input Acquisition | Categorized source files with file/snapshot and run context |
| **2. Preservation** | Original supplied files are preserved, including unreadable files. Every record that can actually be extracted from a supplied file and its original values are preserved before or independently of validation outcomes, with source location, provenance, and explicit unavailable-field markers. An unreadable file may have zero Raw Source Records; no records are fabricated. | C. Source Data Preservation | Preserved original files; Raw Source Records covering valid, invalid, and rejected extracted records; explicit extraction failure where extraction was impossible |
| **3. Validation and readiness** | Validation evaluates the preserved source input. It records file-level and record-level pass/fail results with reasons, completeness observations, technical input conditions, and stage-level processing outcomes. Only valid preserved records are released for canonical representation. | B. Data Validation and Readiness | Validated Source Records, validation results, technical conditions; preserved traceability for invalid/rejected records |
| **4. Canonical representation** | Valid preserved records are represented consistently across the four stages while preserving source-specific meaning, lifecycle distinctions, supplied identifiers/references, provenance, and unavailable-field markers. | D. Canonical Domain Representation | Canonical Records derived from valid preserved records |
| **5. Comparison-unit and match-group preparation** | Canonical records and declared boundary/eligibility context are organized into comparison units and supported grouped relationships, preserving composition and provenance. | E. Comparison Unit and Match Group Preparation | Comparison units and match groups with provenance |
| **6. Reconciliation and Conservative Matching** | Run context is attached. The three adjacent boundaries are evaluated, and evidence-based matching produces confirmed, ambiguous, or unmatched assessments without arbitrary selection. | F. Reconciliation Orchestration; G. Conservative Matching | Matching assessments, candidate sets, and rule/run context |
| **7. Outcome recording and classification** | Every eligible comparison unit at a declared boundary receives one disposition. All recorded outcomes are preserved for evidence. Only outcomes with applicable observable financial conditions proceed to financial classification. Technical input and processing conditions follow a separate path. | H. Boundary Outcome Management; I. Discrepancy and Technical Exception Management | Boundary outcomes; financial discrepancy conditions with residuals; technical conditions |
| **8. Evidence and investigation support** | Evidence packets are assembled with source references, amounts and timestamps where available, matching rationale, financial/technical context, run/rule context, and explicit available/missing evidence markers. Human review context remains supported without automatic closure or adjustment. | J. Evidence and Investigation | Evidence packets, unresolved markers, investigation context |
| **9. Run history and reprocessing** | Run identity and context are retained with outcomes and evidence. Runs on the same snapshot and rule version are comparable; a new snapshot or rule version is recorded as a new declared run input. Added, dropped, changed, and regrouped outcomes are reported. | K. Run Management and Reprocessing | Run history, run context, and run comparison results |
| **10. User consumption** | Business-facing outcomes and evidence and technical validation/run results are reported through the unresolved interaction surface, with audience separation and interpretation guardrails. | L. Reporting and User Consumption | Business and technical outputs separated by audience |

### 6.2 Lifecycle Guardrails

- `[Verified Fact]` Source records are read-only throughout the lifecycle; no stage modifies, repairs, deletes, or substitutes source financial records (`PD-11`, `CN-05`, `CN-06`, `BR-020`, `PR-006`).
- `[Verified Fact]` Validation results and canonical representations are derived from preserved source evidence and do not overwrite it (`PR-005`, `PR-003`, `BR-002`).
- `[Verified Fact]` Invalid or rejected records remain preserved and traceable; they are not silently removed and do not create boundary dispositions from a technical condition alone (`PR-003`–`PR-005`, `PR-004`, `PR-045`).
- `[Verified Fact]` Technical conditions and financial discrepancies remain separate paths (`BR-015`, `BR-021`, `ADR-008` proposed).
- `[Verified Fact]` Boundaries are related through intermediate records but remain distinguishable; boundary outcomes are not blended into one score (`BR-001`, `PR-063`).
- `[Verified Fact]` A run is distinct from its boundary outcomes and from run status (`PR-062`).
- `[Open Question]` Exact eligibility, comparison units, matching criteria, timing tolerances, period cutoff, event scope, source export structures, and the interaction surface remain unresolved (`OQ-003`, `OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-015`, `OQ-022`, `OQ-023`, `OQ-024`, `OQ-006`). This document invents none of them.
- `[Open Question]` Retention scope for investigation status and notes remains unresolved (`OQ-025`; `PR-055`). No retention period is defined here.

---

## 7. Persistence Strategy

### 7.1 Intended Role of PostgreSQL

`[Project Decision]` The intended technology stack includes **PostgreSQL** (`PD-13`). This is a stack direction, not an implementation specification.

`[Assumption]` Conceptual role, consistent with `ADR-006` (Accepted) and `architecture-overview.md` §9: PostgreSQL is the local persistent store that supports retained source-faithful data, validation results, reconciliation context, outcomes, evidence context, and run history for the local Developer Tool (`PD-09`, `CN-04`). The detailed schema and physical design remain separate.

### 7.2 Conceptual Responsibilities

At the architecture level, PostgreSQL is intended to support retention of:

- preserved original supplied files, including unreadable files, and their available submission context;
- preserved raw source records that can actually be extracted, with original values, file/snapshot references, source locations, and provenance, including invalid or rejected records;
- validation results, reasons, and completeness observations;
- canonical records derived from valid preserved records;
- comparison units, match groups, candidate sets, boundary outcomes, and stage-level processing outcomes;
- financial discrepancy conditions and technical conditions, kept separate;
- evidence packets, available/missing evidence markers, and run/rule context;
- run identities, input snapshots, period contexts, rule/configuration versions, run history, and reprocessing comparison results;
- investigation context only where later documents and Project Owner decisions define it (`OQ-025`).

`[Verified Fact]` Durable-state consumers depend on Persistence; Persistence is a supporting component and owns no business rules (`component-architecture.md` §6.4). Persistence does not initiate or own business flow.

### 7.3 What This Document Does Not Define

- `[Out of Scope]` Table definitions, columns, SQL data types, primary or foreign keys, constraints, indexes, partitioning strategies, views, and triggers.
- `[Out of Scope]` Database schema, entity-relationship diagrams, migration design, and physical data modeling.
- `[Out of Scope]` Backup, recovery, replication, retention periods, archiving, and physical storage mechanisms (`OQ-025`; `ADR-006` is Accepted).
- `[Out of Scope]` Concrete query, loading, or processing implementation with PostgreSQL or Polars (`ADR-007` is Accepted).

### 7.4 Conceptual Persistence Guardrails

- `[Verified Fact]` Preserved source evidence remains unchanged and is not replaced by canonical or derived data (`PR-005`, `PD-11`, `ADR-009` proposed).
- `[Verified Fact]` Prior run history and outcomes are not overwritten or lost (`PR-058`; `ADR-010` proposed).
- `[Verified Fact]` Technical conditions and financial outcomes remain distinguishable in retained data (`BR-021`, `ADR-008` proposed).
- `[Verified Fact]` No persistence path writes to source systems or performs a financial action (`PD-11`, `CN-05`, `CN-06`, `PR-006`).

---

## 8. Data Lineage and Provenance

### 8.1 Why MIZAN Needs Lineage and Provenance

`[Verified Fact]` MIZAN must explain which records were considered and why an outcome occurred, and must support human investigation with traceable evidence (`BR-002`, `BR-017`, `BR-022`, `BR-019`). An outcome or evidence packet that cannot be linked to its source records, source files, and processing run cannot be independently reviewed, compared across reprocessing, or interpreted with its limitations.

Lineage and provenance are therefore first-class data architecture concerns, reflected in `ADR-009` (Proposed).

### 8.2 Conceptual Lineage Chain

`[Assumption]` The chain below is a conceptual traceability path. Exact mechanisms, structures, and traceability rules belong in `data-lineage-and-provenance.md`.

```text
Run context (run identity, snapshot, period, rule/configuration version)
    → boundary outcome or technical condition
    → comparison unit / match group where applicable
    → canonical record(s) where applicable
    → validation result
    → preserved raw source record
    → source file / snapshot reference and source location
```

`[Verified Fact]` The following traceability expectations apply:

- Every boundary outcome is tied to its boundary, comparison unit, input snapshot, period, run identity, and rule/configuration version where applicable (`PR-051`, `PR-062`; `BR-018`).
- Every boundary outcome links to the source records considered by supported references only; no link is fabricated (`PR-048`).
- Every evidence packet includes available source references, matching rationale, run/rule context, available/missing evidence markers, and limitations (`PR-047`–`PR-051`, `PR-067`).
- Invalid or rejected records remain traceable to their preserved original values, file/snapshot reference, and source location through validation results or technical conditions (`PR-003`, `PR-004`; `BR-002`).
- Unavailable identifiers, references, narratives, or fields are marked unavailable rather than invented. No universal cross-system identifier is assumed (`PR-012`, `PR-014`, `PR-015`; `ASM-013`; `BR-002`).
- Provenance remains with the data through validation, canonical representation, comparison, outcome recording, evidence assembly, and reprocessing comparison (`PR-016`, `PR-048`; `BR-002`, `BR-017`, `BR-022`).

### 8.3 Scope of This Document

`[Verified Fact]` This overview defines the need and purpose of lineage and provenance. Detailed lineage mechanisms, provenance elements, traceability rules, and how lineage appears in evidence and run comparison belong in `data-lineage-and-provenance.md`.

---

## 9. Data Integrity and Financial Safety

### 9.1 Requirements

| Concern | Architectural Requirement | Guardrails and References |
| :--- | :--- | :--- |
| **Decimal-based financial representation** | `[Project Decision]` Financial amounts, totals, differences, gross-to-net comparisons, and evidence amounts use decimal-based representation as an implementation requirement. Binary floating-point representation is not acceptable for financial amounts. Amounts are `EGP` only. Exact decimal precision, scale, rounding rules, and storage types remain for technical design. | Project Owner requirement for this document; `PD-06`, `CN-02`; no requirement or threshold is invented beyond decimal representation. |
| **Original evidence preservation** | `[Verified Fact]` Original supplied files, including unreadable files, are preserved before or independently of validation outcomes. Every record that can actually be extracted from a supplied file and its original values are preserved together with file/snapshot references, source locations, and provenance. Invalid or rejected extracted records remain preserved and traceable. An unreadable file may have zero Raw Source Records; no records are fabricated. | `PD-11`, `CN-05`, `CN-06`; `BR-002`, `BR-020`; `PR-003`–`PR-005`; `ADR-009` proposed |
| **Referential integrity** | `[Verified Fact]` Conceptually, every canonical record must reference its valid preserved source evidence; every comparison unit or match group must reference its canonical and source provenance; every boundary outcome must reference its boundary, comparison unit, and run context; every evidence packet must reference its outcome(s), preserved source evidence, and run/rule context. Invalid or rejected records must remain referenceable through validation results or technical conditions. Missing links are recorded as unavailable, not fabricated. | `BR-001`, `BR-002`, `BR-017`, `BR-018`; `PR-003`, `PR-004`, `PR-015`, `PR-016`, `PR-048`, `PR-051`; `ADR-009`, `ADR-010` proposed; physical constraints are deferred to technical design |
| **Run isolation and reproducibility** | `[Verified Fact]` Each run is bound to a declared input snapshot, period context where supplied, and rule/configuration version. Run history is preserved and not overwritten. Reprocessing the same snapshot and rules is distinct from processing a new snapshot or rule version. Run status remains separate from boundary dispositions. Consistency does not prove correctness. | `BR-018`, `PR-056`–`PR-062`, `PR-068`; `ADR-010` proposed; `OQ-023` period cutoff |
| **No silent modification of source financial records** | `[Verified Fact]` MIZAN never modifies, overwrites, deletes, repairs, or substitutes source financial records and never issues refunds, posts journal entries, or makes financial adjustments. No write path exists to source systems. Source-record change approval remains outside MIZAN. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `BR-020`; `PR-005`, `PR-006`, `PR-052`; `OQ-018` |
| **No unsupported financial conclusions** | `[Verified Fact]` Boundary outcomes and discrepancy conditions are evidence-supported assessments, not proof of loss, fraud, gateway/bank failure, or confirmed root cause. Missing evidence remains explicit. Ambiguous candidates are never confirmed. Unmatched outcomes do not prove loss. Technical conditions are not financial discrepancies. MIZAN does not close cases, write off amounts, adjust values, or assign approval authority. | `PD-10`, `PD-11`, `CN-06`, `CN-07`; `BR-013`, `BR-014`, `BR-017`, `BR-019`, `BR-021`, `BR-022`; `PR-021`, `PR-028`, `PR-029`–`PR-034`, `PR-046`, `PR-049`, `PR-052`, `PR-053`, `PR-070`; `ADR-005` recorded, `ADR-008`, `ADR-009` proposed |
| **Layer and domain separation** | `[Verified Fact]` Raw, validated, canonical, and derived data remain distinguishable. Technical and financial conditions remain distinguishable. Stage-level processing outcomes and boundary-level dispositions remain separate dimensions. | `BR-001`, `BR-015`, `BR-021`; `PR-004`, `PR-045`, `PR-064`; `ADR-008` proposed; §4, §5, §6 |

### 9.2 Financial-Safety Guardrails

- `[Verified Fact]` This section does not weaken any existing domain invariant in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9.
- `[Verified Fact]` Authorization does not prove capture; capture does not prove settlement or bank receipt; settlement does not prove bank receipt (`BR-003`, `BR-006`, `BR-009`; `reconciliation-domain-model.md` §9).
- `[Verified Fact]` Documented settlement components are variance-explanation evidence, not automatic discrepancy categories. Unexplained residuals remain visible and unexplained (`PR-042`, `PR-065`; `BR-008`; `CN-08`).
- `[Verified Fact]` Evidence packet completeness does not prove evidence sufficiency, correctness, or approval (`PR-050`; `BR-017`, `BR-022`).
- `[Verified Fact]` Synthetic scenario results are not real-world benchmarks or performance claims (`CN-03`, `CN-09`; `PR-070`).

---

## 10. Architectural Decisions and Open Questions

### 10.1 Existing Decisions Referenced

No decision status is changed by this document.

| Decision | Current Status | Relevance to Data Architecture | Reference |
| :--- | :--- | :--- | :--- |
| `PD-05`–`PD-13` | `[Project Decision]` established baseline | Workflow, currency, channel, synthetic CSV data, local deployment, Conservative Matching, read-only integrity, Modular Monolith, and intended stack shape the data architecture. | [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) §6 |
| `ADR-001` Modular Monolith | Recorded — Established Project Decision (`PD-12`), pending review | One local application; data areas are logically separated inside one boundary. | [architecture-decisions.md](../04-architecture/architecture-decisions.md) §5 |
| `ADR-002` Local Developer Tool | Recorded — Established Project Decision (`PD-09`), pending review | Local persistence and controlled local runs; no production integration. | `architecture-decisions.md` §5 |
| `ADR-003` CSV-Based Synthetic Input Boundary | Recorded — Established Project Decision (`PD-08`), pending review | Data enters only as synthetic CSV files; file/snapshot references support reproducibility. | `architecture-decisions.md` §5 |
| `ADR-004` Read-Only Source Integrity | Recorded — Established Project Decision (`PD-11`), pending review | No write path to source records; original values and provenance preserved. | `architecture-decisions.md` §5 |
| `ADR-005` Conservative Matching Philosophy | Recorded — Established Project Decision (`PD-10`), pending review | Candidate sets, ambiguity, and unmatched outcomes are preserved data, not guessed resolutions. | `architecture-decisions.md` §5 |
| `ADR-006` PostgreSQL as the Intended Persistence Technology | **Accepted** (`2026-12-29`) | PostgreSQL is the selected persistence store. Its detailed schema and migrations remain separate. | `architecture-decisions.md` §5, §6 |
| `ADR-007` Python and Polars for Data Processing | **Accepted** (`2026-12-29`) | Python + Polars is the selected processing runtime. Polars is optional; no schema or data pipeline implementation is defined here. | `architecture-decisions.md` §5 |
| `ADR-008` Separation of Business Reconciliation Outcomes and Technical Processing Outcomes | **Proposed** | Technical and financial conditions remain separate data domains and outputs. | `architecture-decisions.md` §5 |
| `ADR-009` Evidence and Provenance as First-Class Architectural Concerns | **Proposed** | Provenance is retained with data layers, outcomes, and evidence. | `architecture-decisions.md` §5 |
| `ADR-010` Explicit Run Identity and Controlled Reprocessing | **Proposed** | Run identity, history, and comparison context are retained without overwriting prior outcomes. | `architecture-decisions.md` §5 |

### 10.2 Open Questions Relevant to Data Architecture

All existing Open Questions remain unresolved. No Open Question is resolved, downgraded, or closed by this document.

| Open Question | Relevance to Data Architecture |
| :--- | :--- |
| `OQ-003`, `OQ-005` | Source export structures, field shapes, and synthetic dataset volume/shape affect validation depth, canonical representation, and data design. |
| `OQ-004` | Conservative Matching rules, candidate criteria, ambiguity criteria, and matching tolerance boundaries affect comparison-unit, candidate-set, and outcome data. |
| `OQ-006` | The interaction model affects how data outputs are consumed and presented; no storage or interface is assumed. |
| `OQ-010`, `OQ-024` | Order eligibility milestone and confirmation/capture sequence affect eligible populations and comparison units. |
| `OQ-011` | Number of gateways and bank accounts affects grouping complexity of settlement and bank data. |
| `OQ-012` | Refund, partial capture, duplicate, chargeback, and adjustment scope affects source-domain representation and settlement data. |
| `OQ-014` | Gateway fee and settlement timing parameters affect documented-component evidence; no vendor parameters are invented. |
| `OQ-015` | Whether an additional Orders source exists affects the Orders domain and source references. |
| `OQ-021` | Formal completeness sign-off ownership affects interpretation of completeness evidence; MIZAN records evidence only. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds affect timing-exception classification only, not matching criteria. |
| `OQ-023` | Period cutoff and in-flight handling affect run scope, period context, eligibility, and cross-period data. |
| `OQ-025` | Scope of retained investigation status and notes affects persistence scope; no retention period is defined. |
| `OQ-001` | Domain-rule traceability identifier convention remains unresolved; this document introduces no new ID prefix. |
| `OQ-018` | Source-record change approval remains outside MIZAN; MIZAN has no source modification path. |

### 10.3 Document-Local Assumptions and Open Notes

| # | Assumption or Open Note | Why Used | What Would Invalidate It |
| :---: | :--- | :--- | :--- |
| 1 | The six conceptual data layers in §4 are a useful architecture orientation. | Explains data responsibilities without defining physical stores or schemas. | An approved data architecture or canonical data model that defines different layers. |
| 2 | The conceptual role of PostgreSQL in §7 rests on accepted `ADR-006` and `PD-13`. | Describes intended retention responsibility without designing a schema. | A later approved architecture decision or persistence design that changes the role. |
| 3 | The decimal-based financial representation requirement in §9 is established by the Project Owner requirement for this document. | Records the explicit financial-precision requirement. | Later approved technical design that changes representation requirements; exact precision, scale, and rounding remain open. |
| 4 | `[Verified Fact]` Document-local path note: this file uses `docs/05-data-architecture/`, and `DOCUMENTATION_INDEX.md` §5.B lists both `05-data-architecture/` and `06-technical-design/`. | Records the current path without creating a global `OQ` ID. | Not applicable; the approved index lists this folder. |
| 5 | `[Verified Fact]` No new global identifier, decision ID, or Open Question ID is introduced by this document. | Preserves existing identifier conventions. | Not applicable; this is a guardrail, not an assumption. |

---

## 11. Dependencies on Other Data Architecture Documents

`[Verified Fact]` This overview establishes the data architecture foundation. The four detailed Data Architecture documents add detail without contradicting this overview, the Architecture baseline, or the Domain model.

| Detailed Document | Responsibility | Boundary with This Overview |
| :--- | :--- | :--- |
| `canonical-data-model.md` | Defines the conceptual canonical entities, attributes, relationships, identifiers/references, unavailable-field treatment, and canonical layer rules for Orders, Payment Transactions, Gateway Settlement Data, and Bank Transactions. It is the authority for conceptual entities and relationships. | This overview defines domains and layers at the architecture level only. Detailed entity attributes, relationships, and cardinalities are not defined here. |
| `source-data-and-ingestion-model.md` | Defines source file intake, original file preservation, raw record extraction and preservation, file-level and record-level validation, valid-record release, and ingestion context. It is the authority for source intake, preservation, and validation. | This overview names the source layers and lifecycle steps at the architecture level. Detailed ingestion behavior, validation handling, and failure behavior are not defined here. |
| `persistence-and-storage-design.md` | Defines the conceptual persistence responsibilities, logical persistence domains, conceptual retention of source evidence, validation and canonical data, run history, reconciliation results, and investigation evidence, and the conceptual retention constraints. It is the authority for conceptual retention responsibilities. | This overview states the intended PostgreSQL role and conceptual persistence guardrails. Detailed persistence responsibilities and retention behavior are not defined here. |
| `data-lineage-and-provenance.md` | Defines the distinction between lineage and provenance, conceptual lineage chains mapped to stages A–L, provenance context, backward and forward traceability, handling of missing, contradictory, and ambiguous lineage, and historical lineage across reprocessing. It explains traceability without redefining entity ownership. | This overview defines why lineage and provenance are required and gives a conceptual chain. Detailed traceability rules, provenance elements, and lineage handling are not defined here. |

`[Verified Fact]` Physical database implementation (tables, columns, SQL types, indexes, migrations, partitioning) is not part of this Data Architecture overview and remains deferred to later technical design (`ADR-006` is Accepted).

### 11.1 Product Requirement Coverage

`[Verified Fact]` Most product requirements are cited by the section that owns their data behavior. The six requirements below had no Data Architecture citation before the consistency remediation. Each is now covered explicitly, at the location named, without changing its meaning:

| Product Requirement | Behavior Owned by Data Architecture | Covered In |
| :--- | :--- | :--- |
| `PR-018` | Payments ↔ Gateway Settlements boundary evaluation and explicit per-unit outcome | [canonical-data-model.md](./canonical-data-model.md) §5.6, §5.9; [data-lineage-and-provenance.md](./data-lineage-and-provenance.md) §6 |
| `PR-030` | Composite evidence evaluation across amount meaning, record type, status, timing, batch membership, and composition | [canonical-data-model.md](./canonical-data-model.md) §5.6, §6; [data-lineage-and-provenance.md](./data-lineage-and-provenance.md) §6 |
| `PR-037` | Timing-exception classification only under an established rule | [canonical-data-model.md](./canonical-data-model.md) §6.1; [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md) §13.1 |
| `PR-041` | Amount-difference conditions with compared amounts and evidence context | [canonical-data-model.md](./canonical-data-model.md) §5.1, §5.9, §6 |
| `PR-066` | Ambiguous candidates and unmatched outcomes visible with candidate sets or reason markers | [canonical-data-model.md](./canonical-data-model.md) §5.8, §5.9 |
| `PR-069` | Outcome data supports the existing KPI definitions against synthetic fixtures without redefining a formula or target | [persistence-and-storage-design.md](./persistence-and-storage-design.md) §7.2; [canonical-data-model.md](./canonical-data-model.md) §5.10 |

`[Verified Fact]` A citation here records that the named document already defines the data behavior for that requirement. It does not add a requirement, a rule, or a new capability.

---

## 12. References and Change History

### 12.1 References

#### Governing Standards and Navigation

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

#### Business Documentation

- [company-profile.md](../01-business/company-profile.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md)
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md)
- [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

#### Domain Documentation

- [domain-glossary.md](../02-domain/domain-glossary.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

#### Product Documentation

- [product-vision-and-principles.md](../03-product/product-vision-and-principles.md)
- [user-personas-and-journeys.md](../03-product/user-personas-and-journeys.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

#### Architecture Documentation

- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)

### 12.2 Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-18` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/05-data-architecture/data-architecture-overview.md` covering purpose and metadata, scope, data architecture principles, conceptual data layers, core data domains, conceptual data lifecycle, intended PostgreSQL persistence role, lineage and provenance purposes, data integrity and financial safety, referenced decisions and Open Questions, dependencies on later Data Architecture documents, and references. No existing document was modified, and no identifier was created, renumbered, or resolved. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: added §11.1 recording where the previously uncited product requirements (`PR-018`, `PR-030`, `PR-037`, `PR-041`, `PR-066`, `PR-069`) are now covered in the Data Architecture documents. No requirement, rule, Open Question, or status changed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation: corrected the stale §1.4 path note and §10.3 local path row to state that `DOCUMENTATION_INDEX.md` §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. No requirement, rule, identifier, Open Question, or status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
