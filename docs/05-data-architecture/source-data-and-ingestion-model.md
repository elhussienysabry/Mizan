# MIZAN — Source Data and Ingestion Model

## 1. Purpose and Scope

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Source Data and Ingestion Model |
| **Document Path** | `docs/05-data-architecture/source-data-and-ingestion-model.md` |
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
| **Related Documents** | [data-architecture-overview.md](./data-architecture-overview.md); [canonical-data-model.md](./canonical-data-model.md); [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md); [component-architecture.md](../04-architecture/component-architecture.md); [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [business-requirements.md](../01-business/business-requirements.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Documentation / Coding Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, database schema, API contract, physical data store, or measured result exists at the time of this draft. This document defines a **conceptual ingestion model**, not an implementation guide.

### 1.2 Why Source Ingestion Requires an Explicit Model

`[Project Decision]` MIZAN is read-only toward source financial records and never modifies, repairs, or deletes them (`PD-11`, `CN-05`, `CN-06`, `BR-020`). It must also support investigation with traceable evidence (`BR-002`, `BR-017`, `BR-022`).

Source ingestion therefore cannot be a simple load-and-clean step. The ingestion model must make explicit:

- How each supplied file is identified, categorized, and referenced.
- How original files and raw records are preserved before or independently of validation outcomes.
- How file-level and record-level validation evaluate preserved input without acting as a destructive filter.
- How invalid, rejected, incomplete, duplicate, or unavailable input remains preserved and traceable.
- How technical input conditions stay separate from financial discrepancies.
- Which preserved records are released for canonical representation and which are not.

### 1.3 Relationship to the Data Architecture Overview and Canonical Data Model

| Source Document | Relationship to This Document |
| :--- | :--- |
| [data-architecture-overview.md](./data-architecture-overview.md) | Defines the conceptual data layers (Source Files, Raw Source Records, Validated Source Records, Canonical Records), the data lifecycle, persistence role, lineage needs, and integrity requirements at the architecture level. This document details the ingestion part of that lifecycle: source file intake, preservation, validation, and release for canonical representation. |
| [canonical-data-model.md](./canonical-data-model.md) | Defines the conceptual Source File, Source Record, Validation Result, and Canonical Record entities, their attributes and relationships, identifiers/references, missing-data handling, and model invariants. This document defines the ingestion process and context around those entities without changing the canonical model. |
| [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) | Defines conceptual processing stages A–L. This document details stages A, B, C, and the input to stage D, and does not redefine other stages. |
| [component-architecture.md](../04-architecture/component-architecture.md) | Defines logical component ownership. Ingestion involves Input Management, Source Data Preservation, Data Validation, Technical Exception Management, Run Management, and the user interaction surface where unresolved. |
| [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md) | Defines the source systems, the conceptual input boundary, and read-only source integrity. This document stays inside that boundary. |
| Business, Domain, and Product documentation | Provide the approved Business baseline and the pending-review Product baseline. This document assumes no additional product decisions beyond documented sources. |

`[Verified Fact]` The Business, Domain, and Architecture sources are treated as the primary baseline. The Product documents are used as documented drafts and are not assumed to be formally approved.

### 1.4 Scope

**In Scope:**

- The four supported synthetic CSV input categories: Orders, Payment Transactions, Gateway Settlement Reports, and Bank Transactions.
- Conceptual ingestion principles and the conceptual ingestion lifecycle from file submission to valid-record release and ingestion summary.
- The conceptual Source File model and Raw Source Record model.
- File-level validation, record-level validation, validation result recording, and technical exception routing.
- Handling of valid, invalid, rejected, missing, unavailable, duplicate, and repeated input.
- Conceptual ingestion summary and operational visibility.
- Reprocessing, snapshot, and integrity considerations at the ingestion boundary.
- Relevant Open Questions and dependencies.

**Out of Scope:**

- `[Out of Scope]` Actual CSV schemas, column names, delimiter formats, vendor export formats, or file layout specifications (`OQ-003`, `OQ-005`).
- `[Out of Scope]` A specific CSV library or implementation technology (`ADR-007` is Accepted).
- `[Out of Scope]` PostgreSQL tables, columns, SQL types, constraints, indexes, migrations, and physical storage structures (`ADR-006` is Accepted).
- `[Out of Scope]` UI screens, CLI commands, API responses, upload mechanisms, and report layouts (`OQ-006`).
- `[Out of Scope]` Matching algorithms, candidate criteria, eligibility rules, and tolerance values (`OQ-004`, `OQ-010`, `OQ-022`, `OQ-024`).
- `[Out of Scope]` Exact duplicate-detection policy where not established.
- `[Out of Scope]` Retention periods, retry policies, recovery guarantees, and formal completeness sign-off (`OQ-021`, `OQ-025`).
- `[Out of Scope]` Production integrations, live source connections, and authentication, authorization, or encryption requirements that are not established.
- `[Out of Scope]` New business rules, product requirements, architecture decisions, identifiers, or resolution of Open Questions.

### 1.5 Path and Naming Note

`[Verified Fact]` [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. This document is at `docs/05-data-architecture/source-data-and-ingestion-model.md`. The earlier reference to a planned `05-technical-design` directory is legacy and does not describe the current tree; no new global Open Question ID is assigned.

---

## 2. Ingestion Context and Source Categories

### 2.1 Baseline Context

`[Project Decision]` Current ingest basis and scope:

- All inputs are **synthetic CSV files** (`PD-08`, `CN-03`, `ASM-002`, `PR-001`).
- Currency is **`EGP` only** (`PD-06`, `CN-02`).
- Initial scope is **Online Card Payments through a Payment Gateway only** (`PD-07`, `CN-01`).
- MIZAN runs as a **Local Developer Tool** with no production integrations (`PD-09`, `CN-04`; `ASM-013`).
- The **Data Team** prepares and supplies synthetic CSV inputs; the **Data Team** owns technical input preparation, file validation support, local run execution/support, and technical troubleshooting (`PD-04`, `ASM-011`).
- **Finance Operations** is the primary business user and performs business review and initial exception investigation (`PD-03`, `ASM-010`).

`[Verified Fact]` No live source integrations, vendor APIs, or direct production connections are assumed. Source records reach MIZAN only as synthetic CSV inputs (`PD-08`, `CN-04`; `system-context-and-boundaries.md` §5, §8.1).

### 2.2 Four Supported Input Categories

| Input Category | Source of Records | Conceptual Content Supplied | Known Limitations | Primary References |
| :--- | :--- | :--- | :--- | :--- |
| **Orders** | Order Management System (OMS) / Order exports | Order records with supplied identifiers/references, `EGP` amounts, status, and timestamps. | Export field design is provisional (`OQ-003`, `OQ-005`). Eligibility milestone (`OQ-010`), confirmation/capture sequence (`OQ-024`), and order source of truth (`OQ-015`) remain open. | `PR-008`; `BR-001`, `BR-002`; `system-context-and-boundaries.md` §8.1 |
| **Payment Transactions** | Payment Gateway / payment records | Payment Attempt, Authorization, Capture, Refund, and Gateway Transaction records/references as supplied. | Export representation and status detail depend on the scenario (`ASM-008`, `OQ-003`). Event scope remains open (`OQ-012`). | `PR-009`–`PR-011`; `BR-003`, `BR-004`, `BR-007` |
| **Gateway Settlement Reports** | Payment Gateway settlement process / settlement reports | Settlement Batches, settlement dates, Gross Amount, Net Payout, documented components, and Settlement Lines where supplied. | Missing line detail is marked unavailable (`PR-012`). Fee, timing, and adjustment parameters are not invented (`CN-08`, `OQ-014`). | `PR-012`, `PR-013`; `BR-006`–`BR-008`; `ASM-009` |
| **Bank Transactions** | Bank / corporate `EGP` bank statement exports | Bank Transactions and Bank Credits with amounts, posting dates, optional distinct Value Date where supplied, and reference narratives. | References may be missing, generic, or truncated (`ASM-013`, `BP-008`, `BR-009`). Account scope remains open (`OQ-011`). | `PR-014`; `BR-009`, `BR-010` |

`[Verified Fact]` **Gateway Settlement Reports** are produced by the Payment Gateway and are not a separate independent source system (`ASM-013`; `system-context-and-boundaries.md` §5.1). MIZAN treats them as a distinct input category, not as an independent external authority.

`[Verified Fact]` No actual CSV schema, column name, or vendor export format is defined by this document. Source export structures and field availability remain unresolved (`OQ-003`, `OQ-005`).

### 2.3 Scope Boundaries for Ingestion

- `[Verified Fact]` `Payment` is the umbrella payment-domain concept. The Payment Transactions category must not be treated as supplying a single paid flag (`ASM-008`; `PR-009`).
- `[Verified Fact]` Authorization is not Capture. Attempts are not captured money (`BR-003`; `PR-009`).
- `[Verified Fact]` Corpus scope excludes Cash on Delivery and Direct Bank Transfers (`PD-07`, `CN-01`, `OQ-008`), and multi-currency or FX (`PD-06`, `CN-02`, `OQ-009`).
- `[Verified Fact]` Ingestion does not evaluate financial reconciliation boundaries. It preserves, validates, and releases records for later comparison (`data-flow-and-processing-architecture.md` §3.A–§3.D).

---

## 3. Ingestion Principles

The principles below restate existing business, domain, and architecture rules for ingestion. They do not introduce new requirements.

| # | Principle | Meaning for Ingestion | Status / Source |
| :---: | :--- | :--- | :--- |
| 1 | **Original file preservation** | Every supplied file is recorded with its source category, file/snapshot reference, and provenance before or independently of validation outcomes. No supplied file is silently skipped. | `[Verified Fact]` `PR-001`, `PR-005`; `BR-002`; `[Assumption]` original file preservation is conceptual, not a physical storage design |
| 2 | **Raw record preservation before or independently of validation** | Every record that can actually be extracted from a supplied file and its original values are preserved before validation evaluates them, including records later found valid, invalid, rejected, or repeated. Where extraction is impossible, no Raw Source Record is claimed; the original file and its available submission context remain preserved. Preservation is not conditional on validation results. | `[Verified Fact]` `PR-003`, `PR-005`; `BR-002`, `BR-020`; `ADR-009` proposed; `data-flow-and-processing-architecture.md` §3.C |
| 3 | **Read-only source integrity** | MIZAN has no write, repair, deletion, refund, journal-entry, or adjustment path to source systems or source records. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `[Verified Fact]` `BR-020`; `PR-006`; `ADR-004` recorded |
| 4 | **Explicit source category and file/snapshot references** | Each file is associated with one source category and a file/snapshot reference. Missing or mismatched category context is recorded explicitly, not guessed into validity. | `[Verified Fact]` `PR-001`; `BR-001`, `BR-015`; `data-flow-and-processing-architecture.md` §3.A |
| 5 | **File-level and record-level validation** | Validation checks files as a whole and records individually. A failed file is not treated as an empty valid file. A record failure is recorded against that record with a reason and source location. | `[Verified Fact]` `PR-002`–`PR-004`; `BR-015`; `CAP-002`, `CAP-003` |
| 6 | **No silent data loss** | No extracted record is silently removed, discarded, repaired, or substituted. Invalid, rejected, malformed, or duplicate-row input stays preserved and traceable. Where extraction is impossible, the failure is recorded explicitly and no Raw Source Record is claimed. | `[Verified Fact]` `PR-003`–`PR-005`; `BR-015`, `BR-020`; `PR-001` |
| 7 | **Explicit unavailable fields** | A field absent from the source, or provided incompletely, is marked unavailable with its source reference. It is distinguishable from an empty value and is never inferred from another source. | `[Verified Fact]` `BR-002`, `BR-022`; `PR-012`, `PR-014`, `PR-015`, `PR-049` |
| 8 | **Traceability and provenance** | Preserved records retain original values, file/snapshot reference, source location, source category, and provenance. Validation results reference the preserved evidence they evaluated. | `[Verified Fact]` `BR-002`, `BR-017`; `PR-003`–`PR-005`, `PR-016`, `PR-048`; `ADR-009` proposed |
| 9 | **Controlled processing and reprocessing** | Each run is bound to one input snapshot and one rule/configuration version. Reprocessing the same snapshot creates a distinct run with comparable results; prior source evidence and run history are not overwritten. | `[Verified Fact]` `BR-018`; `PR-056`–`PR-060`; `[Assumption]` input snapshot is a declared set of supplied files; `ADR-010` proposed |
| 10 | **Separation of technical input conditions from financial discrepancies** | Malformed, incomplete, duplicate-row, inconsistent, or rejected input is a technical condition routed to Technical Exception Management. It never becomes a financial discrepancy or a boundary disposition by itself. | `[Verified Fact]` `BR-015`, `BR-021`, `BR-022`; `PR-004`, `PR-044`, `PR-045`, `PR-054`; `ADR-008` proposed |
| 11 | **No unsupported conclusions from ingestion** | Ingestion states what was supplied, preserved, validated, and released. It does not claim source completeness sign-off, data correctness, or financial conclusions. | `[Verified Fact]` `BR-016`, `BR-022`; `PR-007`, `PR-050`, `PR-070`; `OQ-021` |
| 12 | **Conservative handling of defects and ambiguity** | Unknown validation parameters, duplicate-detection policy, or period-cutoff rules are not invented. Where a rule is absent, the condition is recorded explicitly and remains unresolved. | `[Verified Fact]` `BR-002`, `BR-014`; `PR-025`, `PR-034`, `PR-038`, `PR-049`; `OQ-003`, `OQ-005`, `OQ-023` |

---

## 4. Conceptual Ingestion Lifecycle

`[Assumption]` The lifecycle below is a conceptual ingestion view aligned with stages A, B, C, and D in [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §3. It does not define an upload interface, file parser, package structure, or storage mechanism.

### 4.1 Ingestion Steps

| # | Ingestion Step | Conceptual Behavior | Processing Stage | Output |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Source file submission** | The Data Team supplies synthetic CSV files for Orders, Payments, Gateway Settlements, and Bank Transactions. No live connection exists. | A. Input Acquisition | Supplied files for a declared input set |
| 2 | **File identification and categorization** | Each supplied file is identified with one source category. The supplied file name or identity is recorded where available. No file is silently skipped. | A. Input Acquisition | Categorized files with source category and supplied identity |
| 3 | **File and snapshot reference recording** | MIZAN records a file reference and associates the input set with the declared snapshot reference and run context where supplied: period context and rule/configuration version. | A. Input Acquisition; K. Run Management context | File reference, snapshot reference, run association |
| 4 | **Original file preservation** | The supplied file and its original content are preserved with source category, file/snapshot reference, and provenance before or independently of validation. This remains possible even when the file cannot be read. | C. Source Data Preservation | Preserved original file reference and provenance |
| 5 | **Raw record extraction and preservation** | Every record that can actually be extracted from the supplied file is preserved with original values, source file and snapshot reference, source location such as row or record position where available, and source category. This includes records later found invalid or rejected. Where extraction is impossible or partial, MIZAN does not claim that Raw Source Records exist for records it could not extract. | C. Source Data Preservation | Raw Source Records for records that could be extracted; explicit extraction condition where extraction was partial or failed |
| 6 | **File-level validation** | Each preserved file is evaluated for readability, expected structure where a declared expectation exists, header and column availability, basic structural consistency, and source category consistency. A file that cannot be read receives an explicit file-level technical failure and is not treated as an empty valid file. A failed file receives an explicit file-level failure. | B. Data Validation and Readiness | File-level validation results |
| 7 | **Record-level validation** | Applies only to records that can be extracted and preserved. Each such record is evaluated for required information where defined, data type and format validity, date/timestamp parseability, financial amount validity, currency consistency, identifier/reference availability, and row-level structural integrity. Record-level failures retain their original evidence and source locations where available. | B. Data Validation and Readiness | Record-level validation results with reasons and source locations |
| 8 | **Validation result recording** | Pass/fail outcomes, reasons or validation conditions, source references, source locations, original evidence references, and processing stage context are recorded. Completeness observations and technical input conditions are recorded separately from financial outcomes. | B. Data Validation and Readiness | Validation Results, completeness observations, technical conditions |
| 9 | **Valid-record release to canonical representation** | Only valid preserved records, still linked to their preserved raw source records and validation results, are released for canonical representation. | B output to D. Canonical Domain Representation | Valid records eligible for Canonical Records |
| 10 | **Invalid, rejected, or partially extracted-record handling** | Invalid or rejected records remain preserved with original values, file/snapshot reference, and source location. They receive explicit validation reasons and stage-level processing outcomes with a reason. They do not proceed to canonical representation and do not create boundary dispositions. Where extraction was partial or failed, the original file and any records successfully extracted are preserved where possible, and the extraction or file-level failure is recorded explicitly. No records are fabricated and available evidence is not silently discarded. | B; Technical Exception Management | Preserved invalid/rejected records, validation failures, stage-level outcomes, technical conditions |
| 11 | **Ingestion summary and technical reporting** | MIZAN reports what was received, preserved, validated, released, and not released, with technical conditions and limitations, separately from financial outcomes. | L. Reporting and User Consumption (ingestion scope) | Ingestion summary and technical validation reporting |

### 4.2 Relationship to Stages A, B, C, and D

| Processing Stage | Ingestion Responsibility | Key Guardrail |
| :--- | :--- | :--- |
| **A. Input Acquisition** | Receive files, record source category, file reference, snapshot reference, and run context. | Synthetic CSV only; no input file is silently skipped (`PR-001`; `PD-08`, `CN-03`). |
| **C. Source Data Preservation** | Preserve original supplied files, including unreadable files, with their available submission context. Preserve every record that can actually be extracted from a supplied file and its original values before or independently of validation outcomes. Where extraction is impossible, no Raw Source Record is claimed, and the failure is recorded explicitly. No records are fabricated. | Preservation is not conditional on validation results; original files and extracted records are not overwritten, repaired, or deleted (`PR-003`, `PR-005`; `BR-002`, `BR-020`). An unreadable file may have zero Raw Source Records. |
| **B. Data Validation and Readiness** | Evaluate the preserved source input at file and record level, record validation results, completeness observations, and technical conditions, and release valid preserved records. | Validation is not a destructive filter; a failed file is not an empty valid file; technical conditions are not financial discrepancies (`PR-002`–`PR-004`, `PR-044`; `BR-015`, `BR-021`; `ADR-008` proposed). |
| **D. Canonical Domain Representation** | Consume only valid preserved records released from validation, with references to preserved source evidence and validation results. | Invalid or rejected records remain traceable and are not represented as canonical valid records (`PR-005`, `PR-008`–`PR-016`; `BR-020`). |

`[Verified Fact]` The data-flow architecture places Source Data Preservation (stage C) before Data Validation (stage B) so that validation evaluates preserved source input. The letter order A–D is a document label, not a dependency that allows validation to run before preservation (`data-flow-and-processing-architecture.md` §2.1, §3.B, §3.C).

### 4.3 Preservation Rule: Validation Is Not a Destructive Filter

- `[Verified Fact]` Original supplied files and their available submission context are preserved before or independently of validation outcomes, even when the file cannot be read.
- `[Verified Fact]` Every record that can actually be extracted from a supplied file and its original values are preserved before or independently of validation outcomes, including records later found valid, invalid, rejected, or repeated (`PR-003`, `PR-005`; `BR-002`, `BR-020`).
- `[Verified Fact]` Where extraction is impossible, no Raw Source Record is claimed. The original file remains preserved, the failure is recorded explicitly, and no records are fabricated. An unreadable file may have zero Raw Source Records.
- `[Verified Fact]` Validation evaluates the preserved source input. It does not operate on a pre-filtered subset that presupposes validity (`data-flow-and-processing-architecture.md` §3.B).
- `[Verified Fact]` Original values are never repaired, replaced, or removed. Invalid or rejected records remain preserved and traceable through original values, file/snapshot reference, and source location (`PR-003`–`PR-005`, `PR-004`).
- `[Verified Fact]` Only valid preserved records proceed to Canonical Records. Invalid or rejected records do not proceed, but remain part of the preserved evidence (`PR-003`, `PR-005`; `data-flow-and-processing-architecture.md` §3.D).
- `[Verified Fact]` Validation results are derived data. They do not replace or destroy original source evidence (`PR-005`, `PD-11`).

### 4.4 Conceptual Ingestion Flow Diagram

`[Assumption]` This diagram shows ingestion data flow and preservation relationships. It does not define modules, storage, APIs, or a user interface.

```mermaid
flowchart TB
    subgraph IN["Input Acquisition - Stage A"]
        CSV["Synthetic CSV files\nOrders, Payments, Gateway Settlements, Bank Transactions"]
        CAT["File identification and categorization\nsource category, file reference, snapshot reference"]
    end

    subgraph PRES["Source Data Preservation - Stage C"]
        OF["Original file preservation\npreserved even when the file cannot be read\nfile reference, snapshot reference, provenance"]
        RSR["Raw Source Records for records that can be extracted\noriginal values, source location, source category\nno Raw Source Record claimed when extraction is impossible"]
        BAD["Extracted records later invalid or rejected\noriginal values remain intact"]
    end

    subgraph VAL["Data Validation and Readiness - Stage B"]
        FLV["File-level validation\nreadability, structure, header/columns, category consistency"]
        RLV["Record-level validation\nrequired info, formats, timestamps, EGP amounts, identifiers, row integrity"]
        RES["Validation Results\npass or fail, reason, source location\nreference to preserved evidence"]
        TEC["Technical input conditions\nCompleteness observations"]
    end

    subgraph DOWN["Downstream"]
        CAN["Canonical Domain Representation - Stage D\nvalid records only"]
        TEM["Technical Exception Management\ntechnical conditions only"]
        RPT["Ingestion summary and technical reporting"]
    end

    CSV -->|"supplied read-only"| CAT
    CAT -->|"original file preserved even if unreadable"| OF
    CAT -->|"records actually extracted, where possible"| RSR
    OF -->|"file-level evaluation of preserved file"| FLV
    RSR -->|"preserved before record-level validation"| RLV
    FLV -->|"file readable"| RLV
    FLV -->|"file failure: explicit technical failure"| RES
    FLV -.->|"partial or failed extraction recorded explicitly"| TEC
    RLV -->|"per record"| RES
    RES -->|"valid preserved records only"| CAN
    RES -->|"invalid or rejected records"| BAD
    BAD -.->|"preserved and traceable"| TEM
    RES -->|"technical conditions and completeness observations"| TEC
    TEC --> TEM
    TEC --> RPT
    RES --> RPT
    CAN --> RPT
```

---

## 5. Source File Model

`[Assumption]` The Source File is a conceptual entity. It is not a physical table, file system object, or storage design. Exact field names and identifier formats are not defined here (`OQ-001`, `OQ-003`, `OQ-005`).

### 5.1 Conceptual Information Associated with a Submitted File

| Conceptual Element | Meaning | Source-Facts or MIZAN-Derived | Guardrails / References |
| :--- | :--- | :--- | :--- |
| **Source category** | The input category of the file: Orders, Payment Transactions, Gateway Settlements, or Bank Transactions. | Category context is recorded by MIZAN around the supplied input; the supplied content is a source fact. | One file is associated with one declared source category (`PR-001`; `BR-001`, `BR-015`). Inconsistent category context is recorded explicitly (`BR-015`, `PR-002`). |
| **File reference** | A reference that identifies the supplied file within its ingestion and run context. | MIZAN-recorded around the supplied file. | Distinct from the original supplied file name where that name is not unique or not available (`PR-001`, `PR-005`). |
| **Snapshot reference** | The reference of the declared input snapshot to which the file belongs. | MIZAN-recorded run context; a run is bound to one input snapshot and one rule/configuration version (`PR-056`). | The same snapshot remains distinguishable from a new snapshot (`BR-018`; `PR-056`, `PR-059`). |
| **Original file identity or supplied name where available** | The file name or identity supplied by the Data Team where available. | Source-supplied or Data Team-supplied context where available. | Preserved as supplied; if unavailable, marked unavailable rather than invented. |
| **Submission or ingestion context** | Context in which the file was supplied, including run context where supplied: period context and rule/configuration version. | MIZAN-recorded context from the supplied input set and run request. | Period context is recorded where supplied; period cutoff rules remain unresolved (`OQ-023`; `PR-038`). The submission interface remains unresolved (`OQ-006`). |
| **File-level processing outcome** | The file-level validation result: pass or explicit failure. | MIZAN-derived technical assessment. | A file that cannot be read or does not match declared structural expectations receives an explicit technical failure and is not treated as an empty valid file (`PR-002`; `CAP-002`). |
| **Validation summary** | A conceptual summary of file-level and record-level validation results for the file, including counts of valid, invalid, and rejected records and observed technical conditions. | MIZAN-derived technical summary, kept separate from financial outcomes. | Summary reflects supplied inputs only; it does not claim completeness sign-off or data correctness (`BR-016`, `BR-022`; `OQ-021`). |
| **Source provenance** | Provenance linking the file to its source category, snapshot, run context, and supplied origin context where available. | MIZAN-recorded provenance. | Provenance remains attached to preserved records, validation results, and released records (`PR-016`, `PR-048`; `ADR-009` proposed). |

### 5.2 Source File Identity versus MIZAN Internal References

- `[Verified Fact]` The original file name or identity belongs to the supplied context where available. Its uniqueness and availability are not guaranteed.
- `[Assumption]` MIZAN may record a file reference and snapshot reference to identify the supplied file and its input set reliably. Exact formats, naming, and generation strategy are not finalized (`OQ-001`).
- `[Verified Fact]` A MIZAN file reference must not replace the supplied file identity context; both remain available where supplied, and an unavailable supplied name is marked unavailable rather than invented.
- `[Verified Fact]` Re-uploading the same file is distinct from receiving a new file or a new snapshot (§11, §13). A new file or snapshot is a new declared input context; prior preserved files are not overwritten (`PR-058`, `PR-059`).

---

## 6. Raw Source Record Model

`[Assumption]` A Raw Source Record is a conceptual preserved record from a supplied source file. This section does not prescribe a database table, column, file format, or physical storage representation.

### 6.1 What Constitutes One Raw Source Record

- `[Verified Fact]` A Raw Source Record corresponds to one record actually extracted from a supplied source file, such as one extracted row of a CSV export. Its exact structure and row boundaries depend on the source export design (`OQ-003`, `OQ-005`). A Source Record is not claimed when extraction was impossible.
- `[Verified Fact]` A Raw Source Record is not automatically a Comparison Unit or Canonical Record. It is the preserved source evidence from which validation results and, for valid records, a Canonical Record are derived (`PR-005`, `PR-016`; `canonical-data-model.md` §5.1, §5.3).
- `[Verified Fact]` Every record that can actually be extracted from a supplied file is preserved, including records later found valid, invalid, rejected, or repeated (`PR-003`–`PR-005`; `BR-002`, `BR-020`). If extraction is impossible, no Raw Source Record is claimed. The original file and its available submission context remain preserved, and the failure is recorded explicitly.

### 6.2 Raw Source Record Information

| Conceptual Element | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Original supplied values** | The record values exactly as supplied in the source file, without repair, normalization, defaulting, or substitution. | Never modified, repaired, or overwritten (`PR-003`, `PR-005`; `BR-002`, `BR-020`). Unavailable fields are marked unavailable, not invented (`PR-049`). |
| **Source file and snapshot reference** | References that locate the record in its supplied file and declared input snapshot. | Preserved for valid, invalid, and rejected records (`PR-003`–`PR-005`; `BR-002`). |
| **Source location** | The position of the record within the source file, such as row or record position, where available. | Used to trace validation failures and technical conditions to the affected record (`PR-003`, `PR-004`; `BR-015`). |
| **Source category** | The declared category of the source file from which the record came. | One of the four supported categories (§2.2); inconsistent category context is recorded explicitly. |
| **Preservation context** | Conceptual context that the record is preserved source evidence tied to an ingestion event and snapshot. | Preservation occurs before or independently of validation (`PR-005`; `BR-020`). No physical storage design is defined. |
| **Unavailable markers** | Explicit markers for fields absent from the source or provided incompletely. | Distinguishable from empty values; never replaced by values from another source (`PR-049`, `PR-012`, `PR-014`). |

### 6.3 Preservation for Valid, Invalid, and Rejected Records

- `[Verified Fact]` Original supplied files remain preserved independently of extraction success. A file that cannot be read may have zero Raw Source Records; no Source Record is claimed when extraction was impossible, and no records are fabricated (`PR-001`–`PR-005`; `BR-015`).
- `[Verified Fact]` Valid records remain preserved after validation. Their Canonical Records reference the preserved raw source record and its provenance (`PR-005`, `PR-016`; `canonical-data-model.md` §5.3).
- `[Verified Fact]` Invalid or rejected records remain preserved with original values, file/snapshot reference, and source location. They are not deleted, repaired, or substituted (`PR-003`–`PR-005`; `BR-020`).
- `[Verified Fact]` A rejected record receives an explicit validation reason and stage-level processing outcome with a reason, and remains traceable through its preserved source evidence (`PR-004`, `PR-045`; `BR-015`).
- `[Verified Fact]` Preserved raw records are never rewritten to reflect validation outcomes. A validation outcome is recorded in a Validation Result that references the preserved record, not by editing the record (`PR-005`, `PR-004`; `BR-002`).
- `[Verified Fact]` Exact physical representation of preserved records and original files is deferred (`ADR-006` is Accepted).

---

## 7. File-Level Validation

`[Assumption]` File-level validation is a conceptual check of the supplied file structure. It evaluates the preserved file context before record-level checks. Exact required columns and validation rules remain unresolved (`OQ-003`, `OQ-005`; `CAP-002`).

### 7.1 Conceptual File-Level Checks

| Conceptual Check | Meaning | Outcome Behavior | References |
| :--- | :--- | :--- | :--- |
| **File readability** | The file can be read and parsed as supplied. | If unreadable, record an explicit file-level failure with a reason. Do not treat the file as an empty valid file. | `PR-002`; `BR-015`; `CAP-002` |
| **Expected file structure where a declared expectation exists** | Where a declared structural expectation exists for the source category, the supplied structure is checked against it. | A mismatch produces an explicit file-level failure or structural condition with a reason. No structure is invented where no expectation is declared. | `PR-002`; `BR-015`; `OQ-003`, `OQ-005` |
| **Header and column availability** | The file provides header and column information needed for the declared expectation, where applicable. | Missing or unusable header/column context is recorded explicitly as a file-level condition or failure. Exact column names are not defined here. | `PR-002`; `BR-015`; `CAP-002` |
| **Basic structural consistency** | The file has consistent structural shape for parsing its records. | Structural abnormality is surfaced as a technical condition with source context so it remains visible. | `PR-002`, `PR-004`; `BR-015`, `BR-021` |
| **Empty or unreadable file handling** | An empty file or a file with no usable content is handled as an explicit technical failure or condition. | It must not be treated as an empty valid file or silently skipped. | `PR-001`, `PR-002`; `BR-015`; `data-flow-and-processing-architecture.md` §3.B |
| **Source category consistency** | The file matches its declared source category context where a declared expectation exists. | A mismatch is recorded explicitly as a technical condition. The category is not silently reassigned to make the file appear valid. | `PR-001`; `BR-001`, `BR-015` |

### 7.2 File-Level Failure Behavior

- `[Verified Fact]` A file that cannot be read or does not meet declared structural expectations must produce an explicit technical failure. It must not be treated as an empty valid file (`PR-002`; `data-flow-and-processing-architecture.md` §3.B).
- `[Verified Fact]` A supplied file is never silently skipped. A file that cannot be used as valid input still has its supplied content preserved in Source Data Preservation (`PR-001`, `PR-003`, `PR-005`; `data-flow-and-processing-architecture.md` §7).
- `[Assumption]` When a file-level failure limits processing of that file, the failure is recorded against the file. Unaffected files may still be validated. Existing sources define no retry policy or recovery guarantee (`data-flow-and-processing-architecture.md` §3.B, §7).
- `[Verified Fact]` A file-level failure is a technical validation result routed to Technical Exception Management. It is not a financial discrepancy and does not create a boundary disposition (`PR-004`, `PR-044`; `BR-015`, `BR-021`; `ADR-008` proposed).
- `[Verified Fact]` An unreadable file can have zero extractable Raw Source Records. Its original file and available submission context are still preserved, and MIZAN does not claim that Raw Source Records exist for it. Partial extraction preserves the original file and any successfully extracted records, and records the extraction or file-level failure explicitly. No records are fabricated and available evidence is not silently discarded.

---

## 8. Record-Level Validation

`[Assumption]` Record-level validation evaluates each parsable preserved record after file-level checks. It is not a destructive filter. Validation depth depends on supplied file structure and declared rules (`OQ-003`, `OQ-005`; `CAP-003`).

### 8.1 Conceptual Validation Categories

| Conceptual Category | What Is Checked | Conceptual Outcome | References |
| :--- | :--- | :--- | :--- |
| **Required information availability where defined** | Required fields or information for the record where a declared expectation exists. | A missing required field is recorded as an invalid record with a reason and source location. Where no requirement is declared, absence is marked unavailable rather than assumed invalid. | `PR-003`, `PR-004`; `BR-015`; `OQ-003`, `OQ-005` |
| **Data type and format validity** | Whether supplied values conform to their expected type or format under declared rules. | Malformed values are recorded with a reason and original value preserved. | `PR-003`; `BR-015` |
| **Date and timestamp parseability** | Whether supplied dates or timestamps can be interpreted under declared rules. | Unparseable dates or timestamps are recorded with a reason; original value is preserved. | `PR-003`; `BR-011`, `BR-015` |
| **Financial amount validity** | Whether supplied `EGP` amounts are valid under declared amount format rules. | Invalid amounts are recorded with a reason; original value is preserved. No amount is repaired or replaced. | `PR-003`; `BR-015`; `PR-008`–`PR-014` |
| **Currency consistency** | Whether the supplied currency context is `EGP` as required by scope. | A non-`EGP` or inconsistent currency context is recorded as a technical condition; no currency conversion or FX assumption is introduced. | `PD-06`, `CN-02`; `OQ-008`, `OQ-009` out of scope |
| **Identifier and reference availability** | Whether identifiers or references expected for the record are present where required; whether supplied references are usable. | Absence is recorded as invalid where required, or as unavailable where optional. No missing identifier is invented or inferred from another source. | `PR-003`, `PR-015`; `BR-002`; `ASM-013` |
| **Row-level structural integrity** | Whether the record has the expected structural shape for its declared context. | Structural issues, including repeated rows where detected, are recorded as technical conditions with source location. Original rows stay intact. | `PR-003`, `PR-004`, `PR-039`; `BR-015` |

### 8.2 Distinctions That Must Be Preserved

| Condition | Meaning | Model Treatment | Must Not Be Treated As | References |
| :--- | :--- | :--- | :--- | :--- |
| **Invalid value** | A supplied value does not conform to a declared validation rule. | Validation failure at record level with a reason, source location, and preserved original value. Record does not proceed to canonical representation. | A corrected value, a deleted record, or a financial discrepancy | `PR-003`, `PR-004`; `BR-015` |
| **Missing optional field** | A field not required by a declared rule is absent from the source export. | Marked unavailable on the record; record can still be valid where no required information is missing. | An invalid value, an empty value, or proof that the event did not occur | `PR-012`, `PR-014`, `PR-049`; `BR-002`, `BR-022` |
| **Unavailable source information** | The source export does not provide a field, detail, or reference that the model or evidence would use where available. | Recorded as unavailable with source reference; no inference from another source. | A fabricated value or a discrepancy conclusion | `PR-012`, `PR-014`, `PR-015`, `PR-049`; `BR-002` |
| **Incomplete evidence** | Available evidence is missing, partial, or insufficient for a conclusion. | Recorded with an explicit evidence-state marker. Missing evidence remains visible and does not prove absence. | Proof of loss, error, or root cause | `PR-034`, `PR-049`; `BR-017`, `BR-022` |
| **Business-level financial discrepancy** | An observed financial difference or inconsistency not explained by documented components under declared rules. | Assessed only at reconciliation boundaries and Discrepancy Classification, under the proposed taxonomy. | A validation failure or technical input condition | `BR-008`, `BR-014`, `BR-021`; `PR-035`–`PR-043`; `discrepancy-and-exception-taxonomy.md` §6 |

### 8.3 Validation Boundaries

- `[Verified Fact]` Record-level validation checks structure, required information, formats, and technical validity. It does not match records, evaluate boundaries, or classify financial discrepancies (`data-flow-and-processing-architecture.md` §3.B, §3.F, §3.I; `BR-021`).
- `[Verified Fact]` An invalid record is not automatically a financial discrepancy or proof of loss. A valid record does not prove financial correctness or successful matching (`BR-015`, `BR-021`, `BR-022`).
- `[Open Question]` Exact validation rules, required fields, amount-format details, and status mappings remain unresolved (`OQ-003`, `OQ-005`). This document invents no validation rule or numerical threshold.
- `[Verified Fact]` Existing source types do not define a retry policy or automatic repair path (`data-flow-and-processing-architecture.md` §3.B, §7; `PD-11`).

---

## 9. Validation Results and Technical Exceptions

`[Assumption]` Validation Results are MIZAN-derived technical records. They reference preserved evidence and do not replace it (`PR-004`, `PR-005`; `BR-002`).

### 9.1 Conceptual Validation Result Information

| Element | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Validation level** | Whether the result applies to a Source File or a Source Record. | File-level and record-level results are distinguishable (`PR-002`, `PR-003`; `CAP-002`, `CAP-003`). |
| **Pass/fail outcome** | The recorded result of the check. | A pass is not proof of completeness or financial correctness (`BR-022`, `PR-007`). |
| **Reason or validation condition** | The reason for a failure or the named technical input condition. | Recorded with the affected file or record (`PR-002`–`PR-004`, `PR-044`). |
| **Source file and record references** | References to the preserved file and, for record-level results, the preserved record. | Traceable to preserved evidence (`PR-003`–`PR-005`; `BR-002`). |
| **Source location** | The position of the affected record in the source file where available. | Retained for invalid or rejected records (`PR-003`, `PR-004`; `BR-015`). |
| **Original evidence reference** | A reference to the preserved original values and file/snapshot context evaluated. | Original values remain intact and are not repaired or replaced (`PR-005`; `BR-020`). |
| **Processing stage context** | The stage or processing context in which the result was recorded, such as file-level or record-level validation in stage B. | Kept separate from boundary and financial context (`BR-015`, `BR-021`; `PR-051`). |

### 9.2 Routing Technical Input Conditions

- `[Verified Fact]` File-level failures and record-level failures are reported with reason codes, separately from boundary dispositions (`PR-044`; `BR-015`, `BR-021`).
- `[Verified Fact]` Malformed, incomplete, duplicate-row, or inconsistent input records are surfaced as technical input conditions with source location and reference to preserved source evidence (`PR-004`; `BR-015`, `BR-021`; `CAP-005`).
- `[Verified Fact]` Technical input conditions route to **Technical Exception Management** and to the Data Team within documented responsibilities. They are not converted into financial discrepancies or loss (`BR-021`, `PR-054`; `ASM-011`; `ADR-008` proposed).
- `[Verified Fact]` Eligible records that are rejected or not processed receive a stage-level processing outcome with a reason, which is separate from any boundary disposition (`PR-045`; `BR-001`).
- `[Verified Fact]` Validation failures alone must not create financial boundary dispositions or discrepancy classifications (`PR-004`, `PR-045`; `BR-021`; `data-flow-and-processing-architecture.md` §3.H, §3.I).
- `[Verified Fact]` A technical validation failure is not a financial discrepancy, and a rejected record does not receive an `Unmatched / Exception` disposition from that condition alone (`PR-004`, `PR-045`; `BR-021`).
- `[Verified Fact]` Completeness observations are recorded without claiming formal completeness sign-off (`PR-007`; `BR-016`; `OQ-021`).

---

## 10. Valid and Invalid Record Handling

`[Verified Fact]` Validation separates records that may proceed to canonical representation from records that may not. Both groups remain preserved in source evidence (`PR-003`–`PR-005`; `BR-002`, `BR-020`).

### 10.1 Valid Records

- **Remain linked to preserved raw source records.** A valid record keeps its reference to the preserved Raw Source Record, source file/snapshot, source location, and provenance (`PR-005`, `PR-016`; `BR-002`).
- **Carry validation results.** The record has a recorded validation result indicating that it passed validation at the record level, and its file has a pass result or applicable file-level context (`PR-003`; `BR-015`).
- **Become eligible for canonical representation.** Only valid preserved records are released to the Canonical Domain Model for representation as Canonical Records (`PR-003`, `PR-005`; `data-flow-and-processing-architecture.md` §3.D).
- **Preserve source meaning and provenance.** Canonical representation keeps source-specific identifiers/references, financial lifecycle meaning, statuses, dates, and provenance. Absent fields stay marked unavailable (`PR-008`–`PR-016`; `canonical-data-model.md` §4, §5.3).
- **Do not become accepted financial facts beyond their source meaning.** A valid record proves only that the supplied record passed declared validation checks. It does not prove the financial event occurred as expected or that the record matches another stage (`BR-015`, `BR-022`).

### 10.2 Invalid or Rejected Records

- **Remain preserved.** Invalid or rejected records stay in preserved source evidence with original values (`PR-003`–`PR-005`; `BR-020`).
- **Retain original values.** No value is repaired, replaced, or defaulted (`PR-003`, `PR-005`; `BR-020`).
- **Retain file/snapshot and source-location references.** The record remains traceable to its source file, snapshot, and source location (`PR-003`, `PR-004`; `BR-002`).
- **Receive explicit validation reasons.** A Validation Result records the failure or rejection condition with a reason and reference to the preserved record (`PR-003`, `PR-004`, `PR-044`).
- **Do not proceed to canonical representation.** Invalid or rejected records are not represented as Canonical Records (`PR-003`, `PR-005`; `data-flow-and-processing-architecture.md` §3.D).
- **Do not create boundary dispositions from validation failure alone.** Rejection is reported as a stage-level processing outcome with a reason, separate from any boundary disposition (`PR-004`, `PR-045`; `BR-001`, `BR-021`).
- **Route to technical handling.** The condition routes to Technical Exception Management and reporting for the Data Team (`BR-021`, `PR-054`; `ASM-011`).

### 10.3 Why the Distinction Matters

| Concern | Why the Distinction Matters |
| :--- | :--- |
| **Reconciliation completeness** | Eligible records that fail validation must remain visible in the eligible population with a stage-level processing outcome, so they are not silently lost from coverage (`BR-001`; `PR-045`, `PR-064`). |
| **Evidence integrity** | Original values, source location, and validation reasons stay intact for later evidence packets, investigation, and technical troubleshooting (`BR-002`, `BR-017`, `BR-021`). |
| **Separation of technical and financial conditions** | A malformed or rejected record is a technical data-quality condition. It must not be misreported as a financial discrepancy or loss (`BR-015`, `BR-021`; `ADR-008` proposed). |
| **No silent repair or deletion** | Repairing or deleting defective records would destroy source evidence and hide defects. Preserved records support auditability and later review (`PD-11`, `CN-05`; `BR-020`). |
| **Correct downstream population** | Only valid records are compared at boundaries. Invalid records cannot create false matches or false discrepancies from unvalidated values (`PR-003`, `PR-005`; `data-flow-and-processing-architecture.md` §3.D). |

---

## 11. Duplicate and Repeated Input Handling

`[Verified Fact]` MIZAN must not automatically delete, merge, or deduplicate source records. Duplicate or repeated input is preserved and surfaced as a technical condition where detected. Exact duplicate-detection policy remains unresolved where not established.

### 11.1 Conceptual Distinctions

| Situation | Conceptual Meaning | Model Treatment | Must Not Be Treated As | References |
| :--- | :--- | :--- | :--- | :--- |
| **Re-uploading the same source file** | The same supplied file is submitted again, possibly in a new run or as part of another input set. | The supplied file and every record that can actually be extracted from it are preserved with their file/snapshot and run context. A new submission is not assumed to overwrite prior evidence. Reprocessing the same snapshot is a distinct run with comparable outcomes. | Destructive replacement of prior evidence or prior run history | `PR-056`–`PR-059`; `BR-018`; `ADR-010` proposed |
| **New file containing repeated source records** | A newly supplied file contains records that also appear in another file or snapshot. | Both supplied files and the records actually extracted from them remain preserved. The repetition is recorded as an input condition where detected; it is not silently removed or assumed to be a duplicate financial event. | Automatic merging, deletion, or overwrite | `PR-001`, `PR-003`, `PR-004`; `BR-002`, `BR-020` |
| **Duplicate records within one file** | Two or more identical or repeated rows appear in the same supplied file. | The original rows remain intact. The repeated rows are recorded as a technical duplication condition with source location. Original rows are not deleted. | A financial duplicate-capture conclusion or a financial discrepancy from the row alone | `PR-039`; `BR-015`, `BR-021`; `system-context-and-boundaries.md` §11 scenario 6 |
| **Legitimate repeated financial events** | Distinct financial events can legitimately look similar, such as multiple payment attempts, failed retries, or multiple or partial captures for one order. | All represented events are preserved with their distinct identity and evidence where available. A duplicate-capture review condition is surfaced only as a review condition where documented, without asserting fraud, error, or refundability. | Proof that one event should be deleted or deduplicated; automatic refund or adjustment | `BR-004`, `BR-005`; `PR-024`, `PR-039`, `PR-040`; `ASM-008` |

### 11.2 Duplicate Handling Rules

- `[Verified Fact]` Repeated export rows are a technical condition. They must be kept distinct from duplicate captures or duplicate payments (`PR-039`; `BR-021`).
- `[Verified Fact]` More than one successful capture for one order is a review condition where documented, not automatically a duplicate payment error, fraud, or a refundable action (`PR-040`; `BR-004`; `OQ-012`).
- `[Verified Fact]` Duplicate evidence is preserved. Rows are not automatically deleted, merged, or deduplicated (`PR-003`–`PR-005`; `BR-020`).
- `[Open Question]` Exact duplicate-detection rules, matching criteria, and duplicate-event scope remain unresolved (`OQ-004`, `OQ-005`, `OQ-012`). This document invents no duplicate-detection policy.

---

## 12. Ingestion Summary and Operational Visibility

`[Assumption]` After ingestion and validation, MIZAN reports an ingestion summary for the Data Team (technical) and relevant limitations for Finance Operations. Exact report layout, format, and interaction surface remain unresolved (`OQ-006`).

### 12.1 Conceptual Summary Information

| Summary Element | Conceptual Content | Audience / Guardrail | References |
| :--- | :--- | :--- | :--- |
| **Files received** | Files supplied for the input set and snapshot, with source category and file reference. | Technical visibility; no file is silently omitted. | `PR-001`; `BR-015` |
| **Files readable or unreadable** | File-level pass/fail results and reasons for unreadable or structurally failed files. | A failed file is reported explicitly, not as an empty valid file. | `PR-002`, `PR-044`; `CAP-002` |
| **Raw records preserved** | Count or summary of actually extracted records preserved, including invalid and rejected records. Where extraction was impossible, no Raw Source Record is claimed and the failure is reported explicitly. | Technical visibility; original evidence remains intact. | `PR-003`, `PR-005`; `BR-020` |
| **Valid records** | Records that passed declared validation checks and are eligible for canonical representation. | Validity is not proof of financial correctness. | `PR-003`, `PR-005`; `BR-022` |
| **Invalid or rejected records** | Records with validation failures or rejection reasons and source locations. | Reported with reasons; kept separate from financial outcomes. | `PR-003`, `PR-004`, `PR-044`, `PR-045`; `BR-015`, `BR-021` |
| **Missing or unavailable information** | Fields, references, or details absent from the source export and marked unavailable. | Explicit markers; not presented as clean or empty data. | `PR-012`, `PR-014`, `PR-049`; `BR-002`, `BR-022` |
| **File-level and record-level technical conditions** | Named technical input conditions with reasons and source locations. | Routed to Technical Exception Management; not financial discrepancies. | `PR-004`, `PR-044`; `BR-015`, `BR-021`; `CAP-005` |
| **Records released for canonical representation** | The valid preserved records released to stage D. | Released records remain linked to preserved evidence and validation results. | `PR-005`, `PR-016`; `data-flow-and-processing-architecture.md` §3.D |
| **Completeness observations** | What input coverage was checked and observed, including categories and period where supplied. | Recorded as evidence only; no formal sign-off claimed. | `PR-007`; `BR-016`; `OQ-021` |

### 12.2 Reporting Guardrails

- `[Verified Fact]` Ingestion reporting is technical output, kept separate from boundary dispositions and financial exception outputs (`BR-021`, `PR-054`; `ADR-008` proposed).
- `[Verified Fact]` Reports state that validation results reflect supplied inputs only and do not prove source completeness, correctness, or financial truth (`BR-022`; `PR-007`, `PR-050`, `PR-070`).
- `[Out of Scope]` UI screens, CLI commands, API responses, dashboard layouts, and report export formats are not defined here (`OQ-006`; `CAP-034` has no MVP requirement).
- `[Verified Fact]` Reporting is not a financial action and does not modify source records (`PD-11`, `CN-05`, `CN-06`; `PR-006`).

---

## 13. Reprocessing and Snapshot Considerations

### 13.1 Ingestion and Input Snapshots

- `[Verified Fact]` Each run is bound to exactly one input snapshot and one rule/configuration version (`PR-056`; `BR-018`; `ADR-010` proposed).
- `[Assumption]` An input snapshot is the declared set of supplied files and their references for a run, with period context where supplied. Ingestion records the file/snapshot reference for each supplied file and preserves the records that can actually be extracted under it. The snapshot is declared once, is insert-once, and is never edited in place ([canonical-data-model.md](./canonical-data-model.md) §5.2).
- `[Verified Fact]` A run must not mix snapshots or rule versions. A second snapshot requires a different run identity (`PR-056`; `BR-018`).
- `[Open Question]` Period cutoff and in-flight handling remain unresolved. Period context is recorded where supplied; no cutoff rule is invented (`OQ-023`; `PR-038`).

### 13.2 Same Snapshot versus New Snapshot

| Situation | Conceptual Meaning | Model Treatment | References |
| :--- | :--- | :--- | :--- |
| **Reprocessing the same snapshot** | A new run evaluates the same declared snapshot and rule version. | Creates a distinct run with its own run identity and comparable outcomes. Same preserved source evidence is used. Prior run history and source evidence are not overwritten. | `PR-057`, `PR-058`, `PR-059`; `BR-018` |
| **New snapshot** | A changed input set, changed rule version, or changed period context is declared. | Recorded as a new declared run input with its own run identity and snapshot reference. Prior snapshot evidence remains preserved. | `PR-056`, `PR-058`, `PR-059`; `BR-018`; `ADR-010` proposed |
| **Re-upload of a previously supplied file** | The same file is supplied again. | Preserved with its ingestion context; no prior evidence is overwritten. Whether and how repetition is surfaced is recorded as an input condition where detected (§11). | `PR-003`–`PR-005`, `PR-058`; `BR-020` |

### 13.3 Reprocessing Guardrails

- `[Verified Fact]` Ingestion must not overwrite previous source evidence or previous run history. Prior runs are preserved with their identity, snapshot, rule version, and outcome summary (`PR-058`; `BR-018`; `data-flow-and-processing-architecture.md` §3.K).
- `[Verified Fact]` A reprocessing inconsistency on identical snapshot and rules is reported as a run-level exception with the difference set visible. It is not presented as a financial discrepancy (`PR-061`; `BR-022`). The comparison that detects it is defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md); ingestion neither runs it nor depends on it.
- `[Verified Fact]` Reprocessing consistency does not prove reconciliation correctness (`BR-022`; `PR-070`).
- `[Assumption]` Ingestion context (file reference, snapshot reference, source category, source location, and validation results tied to the run) supports reproducibility and later comparison between runs. Snapshot identity is a comparability input for Run Comparison: a different snapshot yields `Different Declared Condition`, not a reprocessing inconsistency.

---

## 14. Security, Integrity, and Data Safety

| Concern | Ingestion Requirement | Guardrails / References |
| :--- | :--- | :--- |
| **Read-only treatment of source data** | MIZAN reads supplied files and never writes to source systems or source records. No write, repair, deletion, refund, journal-entry, or adjustment path exists. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `[Verified Fact]` `BR-020`; `PR-006`; `ADR-004` recorded |
| **Preservation of original values** | Supplied original values are preserved before or independently of validation outcomes for valid, invalid, and rejected records. | `[Verified Fact]` `PR-003`–`PR-005`; `BR-002`, `BR-020`; `ADR-009` proposed |
| **No silent repair or deletion** | No value is repaired, defaulted, or replaced. No record is silently removed, merged, or deduplicated. | `[Verified Fact]` `PR-003`–`PR-005`, `PR-039`; `BR-015`, `BR-020` |
| **Explicit failure handling** | Unreadable, empty, or structurally failing files and invalid records produce explicit technical failures or conditions with reasons. A failed file is not an empty valid file. | `[Verified Fact]` `PR-001`, `PR-002`, `PR-004`, `PR-044`; `BR-015` |
| **Traceable processing outcomes** | Every file-level and record-level validation result references preserved evidence, source location where available, and processing context. | `[Verified Fact]` `PR-003`, `PR-004`, `PR-044`, `PR-045`; `BR-002`, `BR-017`; `ADR-009` proposed |
| **No unsupported financial conclusions** | Ingestion states what was supplied, preserved, validated, and released. It never claims loss, fraud, root cause, completeness sign-off, or financial correctness. | `[Verified Fact]` `BR-014`, `BR-016`, `BR-022`; `PR-007`, `PR-046`, `PR-052`, `PR-070` |
| **No write path to source systems** | No integration with production OMS, gateway, or bank exists in current scope. | `[Project Decision]` `PD-08`, `PD-09`, `PD-11`, `CN-04`; `[Verified Fact]` `PR-001`, `PR-006`; `ADR-003` recorded |
| **Technical and financial separation** | Technical input conditions stay separate from financial discrepancies and boundary dispositions. | `[Verified Fact]` `BR-015`, `BR-021`; `PR-004`, `PR-045`, `PR-054`; `ADR-008` proposed |

`[Verified Fact]` No authentication, authorization, encryption, access-control, or retention requirement is defined or invented here. Those are not established in current sources (`system-context-and-boundaries.md` §9; `OQ-025`).

---

## 15. Open Questions and Dependencies

### 15.1 Relevant Existing Open Questions

All existing Open Questions remain unresolved. No Open Question is resolved, downgraded, or closed by this document.

| Open Question | Impact on the Ingestion Model |
| :--- | :--- |
| `OQ-003` | Source export structures, status vocabularies, and field details affect file structure expectations, required fields, and validation depth. No schema is invented. |
| `OQ-004` | Conservative Matching criteria and ambiguity criteria. These are matching criteria, **not** ingestion validation criteria. Ingestion must not use or invent them. |
| `OQ-005` | Synthetic dataset shapes, volume, and discrepancy patterns affect validation depth, file-size considerations, and summary counts. |
| `OQ-006` | The user interaction surface affects how files are submitted and how ingestion summaries and validation results are presented. No UI, CLI, or API format is assumed. |
| `OQ-011` | Number of gateways and bank accounts affects source category grouping and account context in supplied files. |
| `OQ-012` | Refund, partial capture, duplicate capture, chargeback, and adjustment scope affects which record types and fields appear in supplied inputs. |
| `OQ-023` | Period cutoff and in-flight handling affect period context, snapshot scope, and how period-edge records are interpreted during ingestion and validation. |
| `OQ-025` | Scope of retained investigation status and notes is downstream; ingestion does not define investigation retention or any retention period. |
| `OQ-001` | Identifier and traceability conventions affect file, snapshot, and record reference formats. No format or new prefix is defined. |
| `OQ-010`, `OQ-015`, `OQ-024` | Order eligibility milestone, order source of truth, and confirmation/capture sequence affect what order records are expected and how they are later interpreted. Ingestion does not apply eligibility rules. |
| `OQ-018` | Source-record change approval remains outside MIZAN. Ingestion has no source modification path. |
| `OQ-021` | Formal completeness sign-off ownership requires that completeness observations are recorded as evidence only. |
| `OQ-022` | Business timing tolerances and delay thresholds affect timing-exception classification only, not ingestion validation. |

### 15.2 Provisional Areas of the Ingestion Model

| Ingestion Area | Why It Remains Provisional | Related Open Questions |
| :--- | :--- | :--- |
| **File structure expectations** | Actual CSV schemas, headers, and column availability are unresolved. | `OQ-003`, `OQ-005` |
| **Required fields and validation rules** | Required information and validation rules depend on source export design and scope. | `OQ-003`, `OQ-005`, `OQ-012` |
| **Submission and summary presentation** | The interaction surface is unresolved; no interface is assumed. | `OQ-006` |
| **Duplicate-detection policy** | Exact duplicate policy and duplicate-event scope are not established. | `OQ-004`, `OQ-005`, `OQ-012` |
| **Period cutoff and in-flight handling** | Cutoff rules and cross-period handling are unresolved. | `OQ-023`; `PR-038` |
| **Retention and history scope** | Investigation status/notes retention is downstream and unresolved; prior run history and source evidence preservation remain required. | `OQ-025`; `BR-018` |

### 15.3 Document-Local Assumptions and Open Notes

| # | Assumption or Open Note | Why Used | What Would Invalidate It |
| :---: | :--- | :--- | :--- |
| 1 | `[Assumption]` An input snapshot is the declared set of supplied files and their references for a run, with period context where supplied. | Explains the ingestion relationship to snapshots and reprocessing. | An approved definition of input snapshot that differs. |
| 2 | `[Assumption]` File and record references in this document are conceptual. | Describes traceability without defining identifier formats or storage. | An approved identifier convention or data design (`OQ-001`). |
| 3 | `[Verified Fact]` Settlement-to-bank cardinality wording conflict is preserved in the source baseline: `company-profile.md` §5.4 says `1:1 or N:1`; detailed sources and `BR-010` include `1:1`, `1:N`, `N:1`. Ingestion does not model that cardinality and does not resolve the conflict. | Cross-document consistency note; recorded in `canonical-data-model.md` §7.2 and `reconciliation-domain-model.md` §10.2. | Project Owner resolution in source documents. |
| 4 | `[Verified Fact]` Document-local path note: this file uses `docs/05-data-architecture/`, and `DOCUMENTATION_INDEX.md` §5.B lists both `05-data-architecture/` and `06-technical-design/`. | Records the current path without creating a global `OQ` ID. | Not applicable; the approved index lists this folder. |
| 5 | `[Verified Fact]` No new global identifier, domain-rule prefix, decision ID, or Open Question ID is introduced by this document. | Preserves existing identifier conventions. | Not applicable; this is a guardrail, not an assumption. |

---

## 16. References and Change History

### 16.1 References

#### Governing Standards and Navigation

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

#### Business Documentation

- [company-profile.md](../01-business/company-profile.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

#### Domain Documentation

- [domain-glossary.md](../02-domain/domain-glossary.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

#### Product Documentation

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

### 16.2 Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-18` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/05-data-architecture/source-data-and-ingestion-model.md` covering purpose and scope, ingestion context and source categories, ingestion principles, conceptual ingestion lifecycle aligned with stages A–D, Source File model, Raw Source Record model, file-level and record-level validation, validation results and technical exceptions, valid and invalid record handling, duplicate and repeated input handling, ingestion summary, reprocessing and snapshot considerations, security and integrity, relevant Open Questions, and references. No existing document was modified, and no identifier was created, renumbered, or resolved. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: aligned §13.1 with the Input Snapshot entity in `canonical-data-model.md` §5.2 (insert-once declaration), and referenced the defined Run Comparison operation in §13.3 instead of an unspecified comparison. No Open Question resolved and no status changed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation: corrected the stale §1.5 path note and §15.3 local path row to state that `DOCUMENTATION_INDEX.md` §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. No ingestion rule, identifier, Open Question, or status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
