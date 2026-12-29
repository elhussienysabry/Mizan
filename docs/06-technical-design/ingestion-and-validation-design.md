# MIZAN — Ingestion and Validation Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Ingestion and Validation Design |
| **Document Path** | `docs/06-technical-design/ingestion-and-validation-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-19` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [physical-database-design.md](./physical-database-design.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md) (`Approved`) |
| **Primary Upstream Sources** | Data Architecture, Architecture, Domain, Product, and Business documents listed in §7 |

This document is `Approved`. It defines a proposed ingestion and validation approach, not final CSV schemas, parser code, database DDL, or interface behavior. PostgreSQL persistence and Python/Polars processing are accepted directions (`ADR-006`, `ADR-007`, `2026-12-29`).

### 1.2 Purpose and Scope

`[Verified Fact]` This document explains how MIZAN receives synthetic CSV files, preserves their original content, extracts source records, validates files and records, and releases valid records to canonical processing. It aligns with the four supported input categories (Orders, Payment Transactions, Gateway Settlements, and Bank Transactions) and the contracts in [data-contracts-and-schemas.md](./data-contracts-and-schemas.md).

`[Project Decision]` Current scope is Online Card Payments only, `EGP` only, synthetic CSV inputs, and a local developer tool. Source evidence is read-only; MIZAN does not modify source systems or perform financial actions.

`[Out of Scope]` Implementation code, Polars scripts, final CSV column mappings, complete schemas, API/CLI definitions, matching logic, business thresholds, and synthetic datasets. Concrete source formats and validation rules remain subject to unresolved questions (§6).

---

## 2. Ingestion Flow

`[Assumption]` The essential sequence is:

```mermaid
flowchart TB
    A["1. Receive synthetic CSV files"] --> B["2. Register input snapshot<br/>and file context"]
    B --> C["3. Preserve original file content"]
    C --> D["4. Extract source records"]
    D --> E["5. Record extraction results"]
    C --> F["6. Validate file and records"]
    E --> F
    F -->|"valid preserved records only"| G["7. Release to canonical processing"]
    E -.-> H["Technical conditions and reporting<br/>invalid/rejected records remain preserved"]
    F -.-> H
```

- **Receive and register:** Each supplied CSV belongs to one declared source category and one input snapshot. The supplied file name/identity, source category, file reference, snapshot reference, and available period context are recorded. No supplied file is silently skipped.
- **Preserve before validation:** Original file content is preserved unchanged before or independently of validation. The source snapshot is fixed; adding or changing files creates a new snapshot, and reprocessing creates a distinct run rather than overwriting prior evidence or history.
- **Extract and record:** Every record that can actually be extracted is preserved with original values, source location where available, and file/snapshot reference. Extraction results record whether extraction succeeded, failed, or was partial. No raw record is fabricated when extraction is impossible.
- **Validate and release:** Validation evaluates the preserved file and preserved records. Only valid preserved records are released to canonical processing, linked to their raw source record and validation result.

---

## 3. Source Preservation

| Requirement | Ingestion Design |
| :--- | :--- |
| **Original files remain unchanged** | Preserve supplied CSV content exactly as received, with source category and available submission context. No repair, rewriting, replacement, or deletion path is proposed. |
| **Raw records retain original values** | Preserve every extractable record exactly as supplied, including malformed, repeated, invalid, or rejected records. Unavailable values carry explicit markers and are not replaced with defaults. |
| **Source file and location references** | Every raw record references its source file, snapshot, source category, and source location (such as row or record position) where available. These references remain intact for all records. |
| **Invalid records are not deleted or repaired** | Validation results and technical conditions are stored separately and reference the preserved record. They never overwrite or edit the raw data. |
| **Unreadable files are preserved** | A file that cannot be read is still preserved with its available context. It may have zero raw records, receives an explicit file-level failure, and is never treated as an empty valid file. |

`[Verified Fact]` Preservation is not conditional on validation. Invalid, rejected, and repeated records remain part of the preserved input evidence so failures and later technical investigation remain traceable. No automatic merge, deduplication, or record deletion is proposed.

---

## 4. Validation

| Validation Category | Scope and Essential Behavior |
| :--- | :--- |
| **File-level validation** | Evaluate each preserved file for readability, expected structure where a declared expectation exists, header/column availability, basic structural consistency, and source-category consistency. File-level failure is explicit; no expected structure is invented. |
| **Structural validation** | Check that file structure and extracted record shape conform to the declared expectation where one exists. Structural abnormalities are recorded as technical conditions with source context; original content stays intact. |
| **Required-field validation** | Check required information only where a requirement is declared. Missing required information fails validation; where no requirement is declared, absence is marked unavailable rather than assumed invalid. |
| **Data-type and format validation** | Check declared value types and formats, including date and timestamp parseability. Malformed values produce a validation failure with reason and original value preserved; distinct dates/timestamps are not collapsed. |
| **Financial amount validation** | Check that supplied amounts are valid exact decimals under declared format rules and are `EGP`-denominated. Original source text remains preserved. Binary floating point, silent rounding, and value repair are not acceptable. |
| **Duplicate and identifier observations** | Surface repeated rows or records as technical input conditions without deleting or merging them. Preserve identifiers and references as supplied, marking missing ones unavailable. No cross-system identifier is assumed, and no duplicate policy or threshold is invented. |

`[Verified Fact]` All categories above are **technical validation checks**. A file-level or record-level failure becomes a validation result or technical processing condition routed to Technical Exception Management; it is not a financial reconciliation discrepancy, not a boundary disposition, and not proof of financial loss or error. Financial assessment belongs only to later reconciliation stages.

`[Open Question]` Exact structural expectations, required fields, format rules, amount validation bounds, and duplicate-detection criteria depend on unresolved source structures and cannot be finalized here.

---

## 5. Processing Outcomes

| Input | Outcome and Traceability |
| :--- | :--- |
| **Valid records** | Record passed declared validation, remains linked to preserved raw evidence and its validation result, and is released for canonical representation. Validity means only that declared technical checks passed; it does **not** mean the record is financially matched, correct, or settled. |
| **Invalid records** | Record failed a declared validation check. It remains preserved unchanged, receives a validation result with reason and source location, and is not released to canonical processing. It receives a separate stage-level outcome with a reason and routes to technical handling. |
| **Rejected records** | Record is not accepted for canonical processing under a declared condition. It remains preserved with original values, receives an explicit reason and stage-level outcome, and does not create a boundary disposition or financial discrepancy by itself. |
| **Unreadable files** | Original file and context are preserved. An explicit file-level failure is recorded; zero raw records are possible; no empty valid file or fabricated records are produced. |
| **Partially processed files** | Original file and all successfully extracted records are preserved where possible. The extraction or file-level failure is recorded explicitly. Successfully extracted records are validated and released to canonical processing only when they pass validation and are not blocked by the declared file-level condition; the file-level limitation remains visible. |

`[Verified Fact]` Only valid preserved records proceed to canonical representation. Invalid or rejected records remain part of the eligible technical record set and reporting so they are not silently lost from ingestion coverage. Successful validation is never presented as financial correctness or a confirmed match.

---

## 6. Error Handling and Traceability

Every ingestion or validation error is recorded as a structured technical condition or validation result, separate from source evidence and financial outcomes. The record retains:

| Retained Element | Purpose |
| :--- | :--- |
| **Source file reference** | Locates the preserved file within its snapshot. |
| **Record location when available** | Identifies the affected row or record position for targeted review. |
| **Processing stage** | Records where the condition occurred (input handling, preservation/extraction, or validation). |
| **Error reason or condition code** | States why validation or extraction failed, or records an explicit unresolved marker. |
| **Run context** | Associates the condition with the run, snapshot, and rule/configuration version. |
| **Preserved evidence reference** | Points to the unchanged raw record or file evaluated. |

`[Verified Fact]` Ingestion reports what was received, preserved, validated, released, and not released. Reports state limitations and completeness observations as evidence only; they do not claim completeness sign-off, data correctness, or financial conclusions. Errors never trigger repair of source records.

---

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Ingestion flow | `PR-001`, `PR-002` | `BR-016` | `CAP-005`, `CAP-006` | `ADR-003` (Recorded) |
| §3 Source preservation | `PR-003`, `PR-005` | `BR-002`, `BR-020` | `CAP-007` | `ADR-004` (Recorded) |
| §4 Validation | `PR-004`, `PR-044` | `BR-015` | `CAP-024` | — |
| §4, §5 Completeness observations as evidence, not sign-off | `PR-007` | `BR-016` | `CAP-004` | — (`OQ-021`) |
| §5 Processing outcomes | `PR-045`, `PR-064` | `BR-001`, `BR-021` | `CAP-024`, `CAP-032` | `ADR-008` (Proposed) |
| §6 Error handling and traceability | `PR-047`, `PR-049` | `BR-017` | `CAP-027`, `CAP-028` | `ADR-009` (Proposed) |

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document. The ingestion framework can be designed now; concrete rules remain provisional.

| Open Question | Impact on Ingestion and Validation | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-003`, `OQ-005` | Source export structures, field names, status vocabularies, required fields, available columns, and synthetic dataset shapes remain open. | Preserve exact file content and raw records; carry locations/provenance; record generic technical validation outcomes. Concrete field validation and CSV mappings remain provisional. |
| `OQ-023` | Period cutoff and in-flight handling remain open. | Record supplied period context without inferring cutoff semantics. Do not treat in-flight records as missing before an approved rule exists. |
| `OQ-011` | Number of gateways and corporate bank accounts affects source grouping and account context. | Preserve supplied gateway/account context and keep references extensible; do not assume a fixed single gateway or account. |

`[Open Question]` Financial amount precision, scale, and rounding rules remain pending Project Owner approval. Exact decimal representation and `EGP` currency validation can proceed; concrete numeric bounds and rounding behavior cannot be finalized. No CSV columns, source formats, or validation thresholds are invented.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [physical-database-design.md](./physical-database-design.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)

Data Architecture and Architecture:
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [data-architecture-overview.md](../05-data-architecture/data-architecture-overview.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)

Domain, product, and business:
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed ingestion and validation design. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review. Added §6.1 upstream traceability to existing `PR`/`BR`/`CAP`/`ADR` identifiers. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
