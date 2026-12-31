# MIZAN — Data Flow and Processing Architecture

## 1. Title and Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Data Flow and Processing Architecture |
| **Document Path** | `docs/04-architecture/data-flow-and-processing-architecture.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** (documentation phase; the baseline phase in `PD-01` / `CN-11` remains the `Documentation and Discovery Phase`) |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Last Updated** | `2026-12-31` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Related Documents** | [architecture-overview.md](./architecture-overview.md); [system-context-and-boundaries.md](./system-context-and-boundaries.md); [architecture-decisions.md](./architecture-decisions.md); [component-architecture.md](./component-architecture.md); [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md); [business-requirements.md](../01-business/business-requirements.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Documentation / Coding Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, database schema, API contract, or measured processing result exists at the time of this draft. This document describes an **architecture-level data flow and processing view**, not an implementation specification.

### 1.1 Purpose

This document explains how financial source records move through MIZAN from synthetic CSV intake to reconciliation outcomes and investigation evidence. It defines the conceptual processing stages, the three adjacent reconciliation boundaries, the separation between financial discrepancy handling and technical exception handling, data lineage, failure paths, processing guardrails, and traceability to existing sources.

### 1.2 Scope

**In Scope:**

- End-to-end conceptual data flow across the four source categories and three reconciliation boundaries.
- Conceptual processing stages: input acquisition, validation and readiness, source data preservation, canonical representation, comparison-unit preparation, orchestration, Conservative Matching, outcome management, discrepancy and technical exception handling, evidence and investigation support, run management and reprocessing, and user consumption.
- A Mermaid end-to-end data flow diagram and boundary-specific flow notes.
- Conceptual lineage and provenance from input file and source record to outcome and evidence.
- Failure and exception paths, processing guardrails, intended traceability, and preserved Open Questions.

**Out of Scope:**

- `[Out of Scope]` Application code, package structure, class or function design, database schemas, tables, columns, migrations, API contracts, CLI commands, and UI design (`OQ-006`; `DOCUMENTATION_STANDARDS.md`).
- `[Out of Scope]` Matching algorithms, scoring formulas, numerical thresholds, tolerance values, timing windows, fee rates, settlement schedules, and operational SLAs (`OQ-004`, `OQ-014`, `OQ-022`; `CN-08`).
- `[Out of Scope]` Exact run states, persistence mechanisms, retention periods, retry policies, or recovery guarantees (`OQ-025`; `ADR-006` is Accepted).
- `[Out of Scope]` Production integrations, live source connections, and production performance targets (`PD-08`, `PD-09`, `CN-04`; `CN-09`).
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any identifier or Open Question.
- `[Out of Scope]` New business requirements, product requirements, capabilities, or architectural decisions.

### 1.3 Relationship to Other Architecture Documents

| Document | Relationship |
| :--- | :--- |
| [architecture-overview.md](./architecture-overview.md) | Defines the high-level architectural view, areas, style, and data lifecycle. This document expands the lifecycle into processing stages and data paths. |
| [system-context-and-boundaries.md](./system-context-and-boundaries.md) | Defines external actors, source systems, and conceptual boundary contracts. This document traces data movement inside that boundary. |
| [architecture-decisions.md](./architecture-decisions.md) | Records `ADR-001`–`ADR-010`. This document reflects those decisions without changing their status. |
| [component-architecture.md](./component-architecture.md) | Defines 16 logical components and dependency rules. This document maps those components to the processing stages and flow. |

---

## 2. Data Flow Architecture Overview

### 2.1 End-to-End Flow

`[Assumption]` The end-to-end flow below is a proposed conceptual processing view. It does not define processing infrastructure, module calls, or execution sequencing beyond what existing sources support.

```text
Synthetic CSV inputs (Orders, Payments, Gateway Settlements, Bank Transactions)
    → Input Acquisition
    → Source Data Preservation (all supplied raw records and original values)
    → Data Validation and Readiness (evaluates preserved source input)
        → valid records → Canonical Domain Representation
        → invalid or rejected records remain traceable via preserved source values, file/snapshot reference, and source location
        → technical input conditions and rejected-record stage outcomes → Technical Exception Management
        → validation results → Reporting and User Consumption (stage L)
    → Comparison Unit and Match Group Preparation
    → Reconciliation Orchestration across three adjacent boundaries
    → Conservative Matching
    → Boundary Outcome Management
        → every recorded outcome → Evidence Management
        → outcomes with applicable observable financial conditions → Discrepancy Classification
    → Investigation Support
    → Reporting and User Consumption
```

Source Data Preservation occurs before or independently of validation outcomes and implies no physical storage mechanism or schema. Run Management supplies run identity, snapshot, period, and rule/configuration context to processing. Reprocessing and Comparison uses recorded outcomes and run history. Persistence supports retained context without defining a schema.

`[Project Decision]` Phase 8.13 (End-to-End Integration) is approved (`ADR-013`). The implemented application workflow composes the existing stages. The PostgreSQL end-to-end tests use this order: synthetic CSV inputs; matching rule version registration; ingestion and validation snapshot; canonicalization; matching run start; matching execution and default finalization; financial discrepancy analysis; financial exception creation; explicit technical processing records; explicit run comparison; and read-only result retrieval. Matching rule version registration is independent of ingestion and, in those tests, occurs before ingestion. Stage-outcome recording remains explicit. Result retrieval is an application query. It is not a dashboard, public API, or CLI (`OQ-006`).

### 2.2 Source Data Flow versus Business Financial Lifecycle

`[Verified Fact]` The business financial lifecycle is **Orders → Payments → Gateway Settlements → Bank Transactions** (`PD-05`). These are business events and source-owned records that occur in the Order Management System (OMS), Payment Gateway, Gateway Settlement Reports, and Bank (`ASM-013`).

`[Verified Fact]` MIZAN's source data flow is **observational and read-only**. It reads synthetic CSV representations of source records and evaluates the three adjacent comparisons. It does not create, trigger, modify, or settle business financial events (`PD-11`, `CN-05`, `CN-06`, `BR-020`).

| Aspect | Business Financial Lifecycle | MIZAN Source Data Flow |
| :--- | :--- | :--- |
| **What it is** | Commercial order, payment attempt, authorization, capture, refund, gateway settlement, and bank posting events. | Intake, raw source preservation, validation, representation, comparison, outcome, evidence, and investigation support over supplied records. |
| **Who owns it** | Northstar Commerce source systems and external financial parties remain authoritative (`ASM-013`). | MIZAN owns only its derived reconciliation and investigation assessments. |
| **Direction** | Events move through the business workflow independently of MIZAN. | Data moves from synthetic CSV inputs through MIZAN analysis to users. |
| **Effect of MIZAN** | No effect. MIZAN does not operate the workflow. | Produces outcomes and evidence only; no source write and no financial action (`PD-11`). |
| **Event distinction** | Order, authorization, capture, settlement, and bank credit are distinct events (`ASM-008`, `ASM-009`). | Records must preserve those distinctions and must not treat them as interchangeable. |
| **Timing** | Events occur over time across clearing and posting cycles. | A run evaluates a declared input snapshot and period; timing observations use available timestamps (`BR-011`). |

`[Verified Fact]` Important distinctions preserved by the flow:

- Authorization is not proof of capture (`PR-009`; `ASM-008`).
- Capture is not proof of settlement or bank receipt (`PR-025`; `reconciliation-domain-model.md` §6.2).
- A gateway settlement or net payout is not proof of bank receipt (`reconciliation-domain-model.md` §6.3).
- An order value is not automatically equal to a captured amount, settlement amount, or bank credit (`PR-027`; `BR-005`).
- A documented fee or refund component does not automatically explain every gross-to-net difference; amount reconciliation and sufficient evidence are required (`PR-042`; `BR-008`).
- A bank reference that is missing, generic, or truncated is limited evidence, not proof of no relationship or loss (`PR-026`; `ASM-013`).

### 2.3 The Three Reconciliation Boundaries

`[Project Decision]` MIZAN evaluates three adjacent reconciliation boundaries from the baseline workflow (`PD-05`; `BR-001`):

1. **Orders ↔ Payments**
2. **Payments ↔ Gateway Settlements**
3. **Gateway Settlements ↔ Bank Transactions**

| Boundary | Adjacent Stages Compared | Core Question at the Boundary | What the Boundary Does Not Prove |
| :--- | :--- | :--- | :--- |
| **Boundary 1: Orders ↔ Payments** | Orders and Payment events | Is a supported relationship present between an eligible order and captured payment evidence, and are amounts or statuses consistent or different? | That funds were settled, received in the bank, or that an order is paid beyond the supported capture relationship. |
| **Boundary 2: Payments ↔ Gateway Settlements** | Payment captures/refunds and Gateway Settlement evidence | Is a supported relationship present between payment/refund components and settlement batch evidence, including documented gross-to-net components and residuals? | That bank receipt occurred or that an unexplained residual is a specific fee, error, or loss. |
| **Boundary 3: Gateway Settlements ↔ Bank Transactions** | Settlement net payouts and Bank credits | Is a supported relationship present between settlement payout(s) and bank credit(s) under declared composition and available evidence? | That underlying captures or orders are correct, or that a missing bank credit proves loss or a root cause. |

`[Verified Fact]` The boundaries are related because intermediate records can participate in two adjacent boundaries, but boundary outcomes must remain distinguishable (`BR-001`; `PR-063`; `ASM-014`). The flow must not blend boundary outcomes into one score.

`[Verified Fact]` The flow does not require strict chronological execution of the three comparisons (`ASM-014`). The data flow diagram in §4 shows relationships and data contribution, not a mandatory execution schedule.

### 2.4 Conceptual Flow Principles

- `[Verified Fact]` Source records enter only as synthetic CSV files in current scope (`PD-08`, `CN-03`, `PR-001`).
- `[Verified Fact]` MIZAN is read-only toward source financial records and source systems (`PD-11`, `CN-05`, `CN-06`, `BR-020`, `PR-006`).
- `[Verified Fact]` Supplied raw source records and original values are preserved before or independently of validation outcomes. Validation evaluates preserved source input; valid records proceed to canonical representation, and invalid or rejected records remain traceable and are not silently removed (`PR-003`–`PR-005`; `BR-015`, `BR-020`).
- `[Verified Fact]` Technical input conditions and financial discrepancies remain separate paths (`BR-015`, `BR-021`, `PR-004`, `PR-045`, `ADR-008`).
- `[Project Decision]` Conservative Matching applies at every boundary (`PD-10`, `CN-07`).
- `[Verified Fact]` Uncertainty, missing evidence, and unresolved conditions must remain visible (`BR-014`, `BR-017`, `BR-022`, `PR-046`, `PR-049`).
- `[Verified Fact]` A reconciliation run is distinct from its boundary outcomes and from its run status (`PR-062`).
- `[Open Question]` Exact matching criteria, eligibility, timing thresholds, period cutoff, event scope, and interaction surface remain unresolved (`OQ-004`, `OQ-010`, `OQ-022`, `OQ-023`, `OQ-012`, `OQ-006`).

---

## 3. End-to-End Processing Stages

`[Assumption]` Stages A–L are conceptual logical stages for architectural explanation. They are not approved package names, classes, or runtime processes. Their ownership maps to the components in [component-architecture.md](./component-architecture.md).

### A. Input Acquisition

**Purpose:** Receive synthetic CSV files for the four source categories and establish their source category and file/snapshot context.

**Conceptual flow:**

1. The Data Team prepares synthetic CSV files for Orders, Payments, Gateway Settlements, and Bank Transactions. No direct production integration exists (`PD-08`, `PD-09`, `CN-04`; `ADR-003`).
2. Input Acquisition accepts each supplied file and records its source category and file reference (`PR-001`; `BR-001`, `BR-015`).
3. Input Acquisition associates the input set with the declared run context where supplied: snapshot reference, period context, and rule/configuration version (`PR-056`; `BR-018`).
4. Input Acquisition hands categorized supplied files to Source Data Preservation for preservation of raw source records, file/snapshot references, original values, and provenance before validation (`PR-005`; `BR-002`; `ADR-009`).

**Guardrails and unresolved matters:**

- `[Verified Fact]` The current input basis is synthetic CSV only (`PD-08`, `CN-03`). No production connector, live source access, or vendor API is assumed.
- `[Open Question]` The upload or submission interface is not finalized (`OQ-006`). This document does not assume a specific upload UI, CLI command, or API.
- `[Open Question]` Source export structures, field shapes, and dataset volume remain open (`OQ-003`, `OQ-005`).
- `[Verified Fact]` No input file is silently skipped (`PR-001`). A supplied file that cannot be read or does not match expected structure proceeds to explicit validation failure handling in stage B (`PR-002`).

**Primary components:** Input Management; Source Data Preservation; Data Validation; Run Management; User Interaction Boundary (interface unresolved).

### B. Data Validation and Readiness

**Purpose:** Evaluate preserved source input, check supplied files and records, record explicit pass or fail results, record completeness observations, and surface technical input conditions without discarding, repairing, or replacing preserved source records.

`[Verified Fact]` Data Validation evaluates the preserved source input supplied by Source Data Preservation. Preservation has already retained every supplied raw record; validation does not operate on a filtered subset that presupposes validity.

**Conceptual processing:**

| Activity | Conceptual Behavior | Primary Reference |
| :--- | :--- | :--- |
| **Validation of preserved input** | Evaluate preserved source input from Source Data Preservation. Record which preserved records are valid and which are invalid or rejected, with reasons. | `PR-002`, `PR-003`; `BR-015`; `ADR-009` |
| **File-level structural validation** | Check each preserved file for readability, integrity, and expected structure. Record a pass or fail result per file with a reason. A failed file must not be treated as an empty valid file. | `PR-002`; `BR-015`; `CAP-002` |
| **Record-level validation** | Check each parsable preserved record for required fields, valid `EGP` amount format, and parseable timestamps. Record each failure at record level with a reason, source location, and reference to the preserved record; preserve the original value. | `PR-003`; `BR-015`; `CAP-003` |
| **Completeness observations** | Record, for each input set, what coverage was checked and what was observed, including categories and period where supplied. Do not claim formal completeness sign-off. | `PR-007`; `BR-016`; `CAP-004`; `OQ-021` |
| **Technical input conditions** | Surface malformed, incomplete, duplicate-row, or inconsistent input records as technical conditions with source location and reference to preserved source evidence. Do not delete records and do not report them as financial discrepancies. | `PR-004`; `BR-015`, `BR-021`; `CAP-005` |
| **Stage-level processing outcomes** | Record eligible source records as processed, rejected with reason, or marked not applicable under a declared processing rule. This is separate from boundary-level reconciliation dispositions. | `PR-045`; `PR-064`; `BR-001`; `CAP-024` |
| **Validation results reporting** | Provide validation results to the user-facing boundary for Data Team consumption; technical results remain separate from financial outcomes. | `PR-044`; `BR-021`; `OQ-006` |

**Traceability of invalid or rejected input:**

- `[Verified Fact]` All supplied records remain preserved in Source Data Preservation before or independently of validation outcomes. Invalid or rejected records are not silently discarded, repaired, or substituted (`PR-003`–`PR-005`; `BR-015`, `BR-020`).
- `[Verified Fact]` Validation failures are recorded against the affected file or record with a reason, source location, and reference to the preserved source record and file/snapshot reference (`PR-003`, `PR-004`; `BR-002`). Original source values remain intact.
- `[Verified Fact]` Only valid preserved records may proceed to Canonical Domain Representation. Invalid or rejected records remain traceable through original source values, file/snapshot reference, and source location.
- `[Verified Fact]` A rejected record receives a stage-level processing outcome with a reason, and no boundary disposition is created from that condition alone (`PR-045`, `PR-004`).
- `[Verified Fact]` Technical input conditions route to **Technical Exception Management**, not to financial discrepancy classification (`BR-021`; `ADR-008`).
- `[Verified Fact]` File-level failure limits processing of that input. Existing sources do not define retry policies or recovery guarantees; this document invents none.

**Guardrails and unresolved matters:**

- `[Verified Fact]` Validation depth depends on supplied file structure and rule definitions (`OQ-003`, `OQ-005`).
- `[Open Question]` Period cutoff and in-flight handling remain unresolved. The flow records period context where supplied and must not treat an in-flight transaction as a missing record before an approved rule exists (`OQ-023`; `PR-038`).
- `[Open Question]` Formal completeness sign-off ownership remains unresolved (`OQ-021`); MIZAN records completeness evidence only.

**Primary components:** Data Validation; Source Data Preservation; Technical Exception Management; User Interaction Boundary (interface unresolved, `OQ-006`); Run Management.

### C. Source Data Preservation

**Purpose:** Preserve all supplied raw source records and original values before or independently of validation outcomes, together with source references and provenance, separately from any derived or normalized representation.

**Placement in the flow:**

- `[Verified Fact]` Source Data Preservation receives categorized raw supplied records from Input Management and preserves them before validation. Data Validation then evaluates the preserved source input (`PR-003`, `PR-005`; `BR-002`, `BR-020`; `ADR-009`).
- `[Verified Fact]` Preservation is not conditional on validation outcomes. Valid, invalid, and rejected supplied records remain preserved in their original form.
- `[Verified Fact]` Valid preserved records may proceed to Canonical Domain Representation after validation. Invalid or rejected records remain traceable through their original source values, file/snapshot reference, and source location; they are not silently removed.
- `[Out of Scope]` No physical storage mechanism, database schema, or retention period is defined here (`ADR-006` Accepted; `OQ-025`).

**Raw source evidence versus normalized representation:**

- `[Verified Fact]` Raw source evidence is the supplied source record value as it appears in the input file, together with its file/snapshot reference and source location context (`PR-005`, `PR-003`; `BR-002`).
- `[Assumption]` A normalized or canonical representation is a derived view built from preserved source evidence. It supports consistent comparison but does not replace, overwrite, or conceal the original values.
- `[Verified Fact]` Original source values, file/snapshot reference, and source location are retained for every supplied record, including invalid or rejected records; no value is repaired or substituted (`PR-003`, `PR-005`; `BR-002`, `BR-020`).
- `[Verified Fact]` Fields absent from the source export are marked unavailable rather than fabricated, including missing settlement line detail and missing or truncated bank narratives (`PR-012`, `PR-014`, `BR-002`).

**Role of immutable source evidence at a conceptual level:**

`[Assumption]` Source evidence is treated conceptually as an immutable reference for a declared run snapshot. It remains unchanged while derived representations, comparison units, outcomes, and evidence packets are produced. Reprocessing the same snapshot uses the same preserved evidence; a new input snapshot is a new declared run input with its own run identity (`PR-056`, `PR-057`, `PR-059`; `ADR-010`). Exact persistence technology and storage design are not defined here (`ADR-006` is Accepted).

**Guardrails:**

- `[Verified Fact]` No normalization step overwrites original source evidence (`PR-005`, `PD-11`), and validation outcomes do not delete or replace preserved records.
- `[Verified Fact]` No source-system write exists; preservation acts on supplied records inside MIZAN's boundary (`PD-11`, `CN-05`, `PR-006`).
- `[Verified Fact]` Missing evidence remains marked as missing and must not read as clean or empty data (`PR-049`; `BR-022`).
- `[Verified Fact]` Invalid or rejected records remain traceable through original source values, file/snapshot reference, and source location (`PR-003`, `PR-004`, `BR-002`).

**Primary components:** Source Data Preservation; Persistence (conceptual support); Data Validation (consumer of preserved input); Canonical Domain Model (consumer of valid records).

### D. Canonical Domain Representation

**Purpose:** Represent valid preserved records from different source systems consistently while preserving source-specific meaning, lifecycle distinctions, and identifiers.

`[Verified Fact]` Only valid preserved records proceed to Canonical Domain Representation. Invalid or rejected records remain preserved and traceable through original source values, file/snapshot reference, and source location; they are not deleted (`PR-003`, `PR-004`, `PR-005`; `BR-020`).

**Conceptual representation rules:**

- `[Verified Fact]` Represent Orders, Payment Attempts, Authorizations, Captures, Refunds, Gateway Settlements/Settlement Batches (and Settlement Lines where supplied), and Bank Transactions/Bank Credits as distinct concepts where the supplied source provides them (`PR-008`–`PR-014`; `ASM-008`; `CAP-007`–`CAP-011`).
- `[Verified Fact]` Do not flatten payment activity into a single paid flag; authorization is not a capture, and an attempt is not captured money (`PR-009`; `BR-003`; `reconciliation-domain-model.md` §6.2).
- `[Verified Fact]` Preserve event or record type, status, amount and `EGP` currency context, and relevant timestamps where available (`PR-008`, `PR-009`, `PR-012`, `PR-014`).
- `[Verified Fact]` Preserve source-specific identifiers and references where available; do not assume a universal cross-system identifier (`PR-015`; `ASM-013`; `BR-002`).
- `[Verified Fact]` Mark absent fields, missing references, and unavailable detail explicitly rather than inventing values (`PR-012`, `PR-014`, `PR-015`; `BR-002`).
- `[Verified Fact]` Preserve source provenance on each represented record so later comparison and evidence can link back to the original file and source record (`PR-016`, `PR-048`; `ADR-009`).

**What this stage does not do:**

- `[Verified Fact]` It does not confirm relationships, assign boundary dispositions, repair source values, or invent fields (`PR-008`; component architecture §4).
- `[Out of Scope]` Physical schemas, tables, column types, and database representation are not defined here.
- `[Open Question]` Exact canonical representation details remain subject to source export structures and unresolved scope (`OQ-003`, `OQ-012`, `OQ-015`).

**Primary components:** Canonical Domain Model; Source Data Preservation; Persistence.

### E. Comparison Unit and Match Group Preparation

**Purpose:** Prepare the conceptual items to be evaluated at each boundary and preserve multi-record relationships where supported.

**Core conceptual distinctions:**

| Concept | Definition | What It Is Not | Primary Reference |
| :--- | :--- | :--- | :--- |
| **Individual source record** | One record supplied by one source system, such as one order row, capture row, settlement batch row, or bank credit row. | Not automatically a comparison unit, and raw row counts are not comparison-unit counts. | `PR-016`; `BR-023`; `reconciliation-domain-model.md` §6.4.2 |
| **Comparison unit** | The item evaluated at a declared adjacent boundary. It can be a single record or a composed relationship with provenance. The exact definitions remain unresolved. | Not a report total and not necessarily one source row. | `PR-016`, `PR-017`–`PR-019`; `OQ-004`, `OQ-010`, `OQ-024` |
| **Match group** | The preserved composition of a confirmed multi-record relationship at a boundary, showing which source record(s) relate to which counterpart(s) under `1:1`, `1:N`, or `N:1`. | Not an arbitrary grouping and not the candidate set of an `Ambiguous Candidate`. | `PR-016`, `PR-023`; `BR-010`, `BR-023`; `reconciliation-domain-model.md` §6.4.3 |

**Why one-to-one assumptions are insufficient:**

- `[Verified Fact]` Cross-stage relationships are not universally one-to-one (`BR-023`; `ASM-008`, `ASM-009`). One order may have multiple payment attempts and multiple captures; one settlement batch may aggregate many captures, refunds, and documented deductions; settlement payouts and bank credits may be split or grouped (`BR-010`; `reconciliation-domain-model.md` §7).
- `[Verified Fact]` Comparison units must preserve supported `1:1`, `1:N`, and `N:1` compositions and must not force one-to-one pairing or compare raw record counts as if they were equivalent units (`PR-023`, `PR-016`; `BR-023`).
- `[Verified Fact]` Exact comparison-unit definitions and grouping evidence remain subject to unresolved rules (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`). This document does not invent a grouping algorithm.
- `[Verified Fact]` When no approved eligibility rule exists, a declared provisional eligibility rule is recorded with the run and outcomes are labeled provisional (`PR-020`; `OQ-010`, `OQ-015`, `OQ-024`).

**Primary components:** Comparison Unit and Match Group Representation; Canonical Domain Model; Reconciliation Orchestration.

### F. Reconciliation Orchestration

**Purpose:** Coordinate evaluation of the three adjacent boundaries within a run context and keep each boundary's evaluation context distinguishable.

**Conceptual organization:**

- `[Verified Fact]` Evaluation is organized across the three adjacent boundaries: **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions** (`BR-001`; `PR-017`–`PR-019`).
- `[Verified Fact]` Each boundary produces an explicit outcome per eligible comparison unit; units with undetermined eligibility are marked as such (`PR-017`, `PR-020`).
- `[Verified Fact]` Boundaries are related through shared intermediate records, but their outcomes remain separate dimensions. The flow must not combine boundary outcomes into one blended result or use one boundary outcome to overwrite another (`BR-001`, `PR-063`, `PR-062`).
- `[Verified Fact]` No strict chronological dependency is required across the three comparisons (`ASM-014`). Orchestration records stage/boundary context and coordinates eligibility and evaluation without requiring an unsupported execution sequence.
- `[Verified Fact]` Orchestration does not own detailed matching rules, discrepancy closure, or financial adjustments; those remain with their respective ownership areas (`component-architecture.md` §4; `ADR-005`, `ADR-008`).

**Unresolved orchestration context:**

- `[Open Question]` Boundary eligibility, order recognition milestone, event scope, and period cutoff affect what is evaluated and how populations are formed (`OQ-010`, `OQ-012`, `OQ-015`, `OQ-023`, `OQ-024`).
- `[Open Question]` Gateway/account scope affects grouping complexity at the second and third boundaries (`OQ-011`).
- `[Verified Fact]` A run and its individual boundary outcomes remain distinct (`PR-062`; §3.K).

**Primary components:** Reconciliation Orchestration; Run Management; Matching Policy; Boundary Outcome Management.

### G. Conservative Matching

**Purpose:** Evaluate candidate relationships against declared matching rules and available evidence, and preserve uncertainty when confirmation is not supported.

**Conceptual evaluation:**

- `[Project Decision]` Conservative Matching applies: MIZAN prefers an unresolved or ambiguous result over an unsupported confirmed match (`PD-10`, `CN-07`; `conservative-matching-rules.md` §5.2).
- `[Verified Fact]` A relationship is evaluated only against the declared matching rules and the available evidence for the comparison unit; supporting evidence, missing evidence, and rule version are recorded with the decision (`PR-022`, `PR-030`).
- `[Verified Fact]` Equal or nearby amounts, nearby or equal dates, or a shared reference whose reliability is unverified are insufficient alone to produce a `Confirmed Match` (`PR-029`; `BR-013`).
- `[Verified Fact]` Contradictory evidence is preserved with both sides shown, and the relationship is not confirmed while the contradiction remains unresolved (`PR-033`).
- `[Verified Fact]` Insufficient evidence is stated explicitly, and missing evidence is not completed or fabricated (`PR-034`).
- `[Verified Fact]` Supported multi-record relationships are preserved rather than forced into one-to-one pairing (`PR-023`; `BR-023`).

**Boundary outcomes under Conservative Matching:**

| Outcome | Conceptual Meaning | Guardrails | Primary Reference |
| :--- | :--- | :--- | :--- |
| **Confirmed Match** | The records or comparison elements satisfy declared rules, supporting evidence establishes the relationship with sufficient disambiguation, and composition is preserved. | Applies only to the evaluated boundary and comparison unit; does not prove financial correctness beyond that boundary or bank receipt. | `PR-021`, `PR-035`; `BR-001`, `BR-013` |
| **Ambiguous Candidate** | Two or more plausible candidates remain under declared criteria and available evidence does not disambiguate them. | Never a `Confirmed Match`; never selected by first, nearest, highest-ranked, or arbitrary rule; candidate set and evidence preserved; not counted as confirmed. | `PR-021`, `PR-031`, `PR-032`; `BR-013`; `CN-07` |
| **Unmatched / Exception** | No supported counterpart can be confirmed and the unit is not ambiguous under declared candidate criteria; recorded with a reason category or explicit unresolved marker. | Does not establish loss, fraud, failed payment, gateway error, bank failure, or confirmed root cause; remains open for human review. | `PR-021`, `PR-028`; `BR-014` |

**Guardrails:**

- `[Verified Fact]` Every eligible comparison unit at a boundary receives exactly one of the three boundary dispositions (`PR-021`).
- `[Out of Scope]` Detailed matching algorithms, scoring formulas, matching tolerance rules, numerical thresholds, candidate criteria, and ambiguity criteria are not defined here (`OQ-004`; `ADR-005`). Business-approved timing tolerances and delay thresholds govern timing-exception classification separately (`OQ-022`) and do not define matching criteria.
- `[Open Question]` Exact Conservative Matching rules, candidate criteria, ambiguity criteria, and matching tolerance boundaries remain unresolved (`OQ-004`). Business-approved timing tolerances and delay-exception thresholds remain unresolved (`OQ-022`) and affect timing-breach classification only. Scope of refunds and partial captures remains unresolved (`OQ-012`).

**Primary components:** Matching Policy; Reconciliation Orchestration; Boundary Outcome Management; Discrepancy Classification; Evidence Management.

### H. Boundary Outcome Management

**Purpose:** Record boundary-level reconciliation dispositions with their provenance, and keep them associated with the boundary, comparison unit, and run context.

**Conceptual behavior:**

- `[Verified Fact]` For each eligible comparison unit at a declared boundary, record one boundary disposition: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception` (`PR-021`; `BR-001`, `BR-014`).
- `[Verified Fact]` Keep the outcome tied to its boundary and comparison unit; outcomes from different boundaries must remain distinguishable (`PR-063`; `BR-001`).
- `[Verified Fact]` Attach outcome context: boundary, comparison unit, input snapshot, period, run identity, and rule/configuration version (`PR-051`; `BR-018`, `BR-022`).
- `[Verified Fact]` The outcome is a MIZAN reconciliation assessment, not a replacement for source records and not a financial action (`PD-11`; `PR-052`).
- `[Project Decision]` Record with each disposition whether the engine evaluated the unit (`engine_evaluated`) or an external caller declared it (`caller_declared`). A repository insertion method never implies `engine_evaluated` (`ADR-011`).
- `[Verified Fact]` A `caller_declared` outcome is not an evaluated result. It is never converted into an `engine_evaluated` outcome, and it never counts as evaluated coverage or a Confirmed Match (`ADR-011`).
- `[Verified Fact]` Every recorded boundary outcome is preserved in Evidence Management, whether or not a financial discrepancy condition applies (`PR-047`; `BR-017`).
- `[Verified Fact]` Only outcomes with applicable observable financial conditions proceed to Discrepancy Classification. A `Confirmed Match` is not automatically a discrepancy; an `Ambiguous Candidate` is not automatically a confirmed financial error; an `Unmatched / Exception` outcome does not prove loss, fraud, or root cause (`PR-021`, `PR-028`; `BR-014`).

**Separate dimensions that must not be conflated:**

| Dimension | Meaning in the Flow | Must Not Be Used To |
| :--- | :--- | :--- |
| **Stage-level processing outcome** | Per eligible in-scope source record: processed successfully, rejected with reason, or marked not applicable under a declared processing rule. | Replace a boundary disposition or create a financial exception from a technical rejection alone. |
| **Boundary-level reconciliation disposition** | Per eligible comparison unit at one boundary: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`, with `disposition_provenance` stating whether the engine evaluated the unit or a caller declared the disposition. | Represent a run status, a technical validation failure, or a stage-level rejection; treat a declared disposition as an evaluated result. |
| **Run status** | The status of the reconciliation run as a whole. | Change, mask, or replace any boundary disposition (`PR-062`). |
| **Technical processing condition** | A validation or processing condition with a reason. | Become a financial discrepancy or a boundary disposition (`PR-004`, `PR-045`; `ADR-008`). |

`[Verified Fact]` A technical processing failure is not a financial discrepancy, and an unmatched outcome is not proof of a technical failure or financial loss (`BR-021`, `PR-004`, `PR-045`, `PR-062`).

**Primary components:** Boundary Outcome Management; Persistence; Discrepancy Classification; Evidence Management.

### I. Discrepancy and Technical Exception Management

**Purpose:** Generate separate outputs for observable financial discrepancy conditions and for technical validation/processing conditions, and preserve the difference between symptoms, potential causes, and confirmed root causes.

#### I.1 Financial Discrepancy Classification

- `[Verified Fact]` Discrepancy Classification receives only boundary outcomes with applicable observable financial conditions. Every eligible unit still receives its boundary disposition, but not every disposition is a financial discrepancy. `Confirmed Match` is not automatically a discrepancy, `Ambiguous Candidate` is not automatically a confirmed financial error, and `Unmatched / Exception` does not prove loss, fraud, or root cause (`PR-021`, `PR-028`; `BR-014`).
- `[Verified Fact]` Classification organizes observable financial conditions by boundary and observed condition, using the proposed taxonomy in [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) (`PR-035`–`PR-043`, `PR-046`; `BR-005`, `BR-008`, `BR-011`, `BR-012`, `BR-014`). Those taxonomy categories are proposed pending Project Owner review.
- `[Verified Fact]` Documented settlement components are variance-explanation evidence, not automatically discrepancy categories and not automatically a discrepancy (`PR-042`; `BR-007`, `BR-008`). Each documented component is evaluated against the gross-to-net difference; any unexplained residual remains visible and unexplained (`PR-042`, `PR-065`; `CN-08`).
- `[Verified Fact]` An adjustment-like amount without adequate documentation is surfaced as an unresolved condition, not treated as a valid fee, error, or loss (`PR-043`).
- `[Verified Fact]` Timing observations are recorded from available timestamps; a timing exception or delay breach is classified only under an established timing rule, cutoff, or approved tolerance (`PR-036`, `PR-037`, `PR-038`; `OQ-022`, `OQ-023`). No timing threshold is invented here.
- `[Verified Fact]` Observable symptoms, potential causes, and confirmed root causes remain separate concepts. Automated detection or classification does not establish a confirmed root cause (`PR-046`; `BR-014`, `BR-022`; `discrepancy-and-exception-taxonomy.md` §6).
- `[Verified Fact]` An unresolved condition is marked unresolved when evidence or authority is insufficient; no root cause, severity, or closure is asserted without evidence or authority (`PR-046`; `BR-019`, `BR-022`).
- `[Verified Fact]` Financial discrepancy outputs are evidence-supported assessments, not proof of loss, fraud, or closure (`BR-014`, `BR-022`).

#### I.2 Technical Exception Management

- `[Verified Fact]` File-level validation failures and record-level validation failures are reported with reason codes, separately from boundary dispositions (`PR-044`; `BR-015`, `BR-021`).
- `[Verified Fact]` Eligible records rejected or not processed are reported as stage-level processing outcomes with a reason, separate from the boundary disposition of any comparison unit (`PR-045`).
- `[Verified Fact]` Malformed, incomplete, duplicate-row, or inconsistent input conditions are technical conditions with a source location; the original rows remain intact (`PR-004`; `BR-015`).
- `[Verified Fact]` Technical conditions route to the Data Team within documented responsibilities; they must not be labeled as financial discrepancies or loss without evidence (`BR-021`, `PR-054`; `ASM-011`).
- `[Verified Fact]` A run-level reprocessing inconsistency is a run-level/operational condition, not a financial discrepancy and not a replacement for a boundary disposition (`PR-061`; `discrepancy-and-exception-taxonomy.md` §8.4, §9.2). Its detection, identity, and classification rules are defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md).

#### I.3 Separation Rule

`[Verified Fact]` The financial discrepancy path and the technical exception path may both contribute context to evidence and reporting, but they must remain distinguishable. A technical input or processing condition is not converted into a financial discrepancy; a financial exception is not reported as a technical defect (`BR-021`, `PR-004`, `PR-045`, `PR-054`; `ADR-008`).

**Primary components:** Discrepancy Classification; Technical Exception Management; Boundary Outcome Management; Evidence Management.

### J. Evidence and Investigation

**Purpose:** Preserve traceable evidence for each outcome and support human investigation without automatic financial decisions.

**Evidence assembled per boundary outcome:**

| Evidence Element | Conceptual Content | Primary Reference |
| :--- | :--- | :--- |
| **Boundary and comparison context** | Boundary, comparison unit, composition where applicable, and outcome context. | `PR-047`, `PR-051`; `BR-017` |
| **Source references** | Source records considered, with supplied identifiers or references where available; unavailable links marked unavailable. | `PR-047`, `PR-048`; `BR-002`; `ASM-013` |
| **Amounts and timestamps** | Relevant `EGP` amounts and relevant stage timestamps/dates where available. | `PR-047`; `BR-011`, `BR-017` |
| **Matching rationale** | Disposition, supporting evidence, missing evidence, contradictory evidence, candidate set for ambiguity, and rule/configuration version. | `PR-035`, `PR-047`; `BR-013`, `BR-017` |
| **Discrepancy observations** | Financial condition categories, documented components, unexplained residual, timing observation, and unresolved markers where applicable. | `PR-042`, `PR-046`, `PR-065`; `BR-008`, `BR-022` |
| **Technical validation information** | Separate technical condition context and validation result references where relevant to investigation; never reclassified as financial evidence of loss. | `PR-044`, `PR-067`; `BR-021` |
| **Run and rule context** | Input snapshot, period, run identity, and rule/configuration version. | `PR-051`; `BR-018`, `BR-022` |

**Evidence limitations:**

- `[Verified Fact]` Show which evidence exists and which is missing, unavailable, or contradictory, with explicit markers; missing evidence must not appear as empty or clean (`PR-049`; `BR-017`, `BR-022`).
- `[Verified Fact]` Evidence packet completeness does not prove evidence sufficiency, correctness, or approval (`PR-050`; `BR-017`, `BR-022`).
- `[Verified Fact]` Unavailable evidence and unverified claims are reported as limitations (`PR-067`; `BR-022`).
- `[Verified Fact]` An outcome links to source records considered only by supported references; no link is fabricated (`PR-048`).

**Roles and human oversight:**

- `[Verified Fact]` Finance Operations performs business review and initial exception investigation using outcomes and evidence (`PD-03`, `ASM-010`; `BR-019`; `PR-052`, `PR-053`).
- `[Verified Fact]` The Data Team owns technical input preparation, file validation support, local run execution/support, and technical troubleshooting (`PD-04`, `ASM-011`; `BR-021`; `PR-054`).
- `[Verified Fact]` MIZAN supports human review and must not close a case, write off an amount, adjust a value, assert a root cause, or assign approval authority (`PR-052`; `BR-019`; `PD-11`).
- `[Verified Fact]` Unresolved cases remain visible and open with their evidence and unresolved status (`PR-053`; `BR-019`).
- `[Open Question]` Retained investigation status and notes across runs remain open (`OQ-025`; `PR-055`).
- `[Open Question]` The interaction model and presentation surface remain unresolved (`OQ-006`). No dashboard, web UI, or CLI is assumed as the approved interface.

**Primary components:** Evidence Management; Investigation Support; Discrepancy Classification; Technical Exception Management; Persistence.

### K. Run Management and Reprocessing

**Purpose:** Bind processing to run identity, snapshot, period, and rule/configuration context; preserve run history; and support controlled reprocessing and conceptual comparison between runs.

**Conceptual run lifecycle:**

`[Assumption]` The lifecycle below is a conceptual sequence of activities, not an invented run-state model or status enum.

1. **Declare run context:** Declare one input snapshot, one period context where supplied, and one rule/configuration version; assign a unique run identity (`PR-056`; `BR-018`; `ADR-010`).
2. **Process input and boundaries:** Validate inputs, prepare representations and comparison units, and evaluate boundaries under the run's declared rules and snapshot (`PR-017`–`PR-022`).
3. **Record outcomes and context:** Record stage-level processing outcomes, boundary dispositions, discrepancy/technical conditions, and evidence packets, each tied to the run context (`PR-051`, `PR-062`; `PR-047`).
4. **Retain run history:** Preserve the run with its identity, snapshot, rule version, and outcome summary; do not overwrite or lose prior runs (`PR-058`).
5. **Compare and reprocess under declared conditions:** Compare runs under a declared stable outcome identity; report added, dropped, changed, and regrouped outcomes (`PR-060`, `PR-068`). Controlled reprocessing uses a declared snapshot and rule version; a changed snapshot or rule version is recorded as a new declared run input (`PR-059`).

**Key distinctions:**

- `[Verified Fact]` A run is not a boundary outcome. One run spans the stages and boundaries in scope; boundary outcomes belong to their boundaries and comparison units (`PR-062`; `BR-001`).
- `[Verified Fact]` Run status is reported separately from boundary dispositions and must not change or mask them (`PR-062`).
- `[Verified Fact]` Repeatable processing on the same snapshot and rule version creates distinct runs with comparable outcomes (`PR-057`).
- `[Verified Fact]` A reprocessing inconsistency on identical snapshot and rules is reported as a run-level exception with the difference set visible; it is not presented as a financial discrepancy (`PR-061`; `BR-022`). The comparison is a separate declared operation after both runs complete ([run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.5).
- `[Verified Fact]` Repeatability or consistency does not prove correctness (`BR-022`, `PR-070`).
- `[Out of Scope]` Exact run states, persistence mechanisms, and retention periods are not defined here (`OQ-025`; `ADR-006` Accepted).
- `[Open Question]` Period cutoff and in-flight handling affect a run's declared scope and period context (`OQ-023`, `PR-038`).

**Primary components:** Run Management; Reprocessing and Comparison; Persistence.

### L. Reporting and User Consumption

**Purpose:** Present business-facing reconciliation results and technical data-quality information to the relevant user group, with the exact interface left unresolved.

**What Finance Operations consumes:**

- Boundary-level outcomes by boundary and disposition, without blending boundaries or counting ambiguous candidates as confirmed (`PR-063`; `BR-001`, `BR-013`).
- Confirmed matches, ambiguous candidate sets, and unmatched outcomes with their reason categories or unresolved markers (`PR-066`; `BR-013`, `BR-014`).
- Evidence packets, available and missing evidence, and evidence limitations (`PR-047`–`PR-050`, `PR-067`; `BR-017`).
- Compared amounts, documented components, and unexplained residuals where supported (`PR-065`; `BR-008`, `BR-022`).
- Investigation support for human review, with unresolved cases remaining visible and no automatic closure or adjustment (`PR-052`, `PR-053`; `BR-019`).
- Run comparison results where relevant to outcome interpretation (`PR-068`; `BR-018`).

**What the Data Team consumes:**

- File-level and record-level validation results with reason codes (`PR-044`; `BR-015`).
- Technical input conditions, including malformed, incomplete, duplicate-row, or inconsistent records with source location (`PR-004`; `BR-015`, `BR-021`).
- Completeness evidence and its limitations, without formal sign-off (`PR-007`; `BR-016`).
- Stage-level processing outcomes, including rejected or not-processed records with reasons (`PR-045`, `PR-064`; `BR-001`).
- Run history, run context, and reprocessing comparison, including run-level reprocessing inconsistency (`PR-058`–`PR-062`, `PR-068`; `BR-018`).
- Technical outputs kept separate from financial exceptions and financial decisions (`PR-054`; `BR-021`).

**Shared reporting rules:**

- `[Verified Fact]` Stage-level processing outcomes and boundary-level dispositions are reported separately (`PR-064`; `BR-001`).
- `[Verified Fact]` Technical data conditions and financial exceptions are distinguished in outputs; no financial decision is attributed to the Data Team and no completeness sign-off is claimed for Finance Operations (`PR-054`; `BR-021`).
- `[Verified Fact]` Reports include interpretation guardrails: coverage does not prove correctness; packet completeness does not prove sufficiency; reprocessing consistency does not prove correctness; unmatched is not loss; synthetic results are not real-world benchmarks (`PR-070`; `BR-022`; `CN-03`, `CN-09`).
- `[Verified Fact]` MIZAN produces outcome data needed to evaluate existing `KPI-001`–`KPI-012` definitions against synthetic fixtures, without redefining a KPI formula or inventing a target (`PR-069`).

**Unresolved interface and scope:**

- `[Open Question]` The Finance Operations interaction model is unresolved (`OQ-006`). No dashboard, web UI, CLI, or API is assumed as the approved interface.
- `[Verified Fact]` Report export outside the local tool is deferred; `CAP-034` has no MVP requirement (`system-context-and-boundaries.md` §6).
- `[Verified Fact]` Reporting is not a financial action and does not modify source records (`PD-11`, `CN-05`, `CN-06`, `PR-006`).

**Primary components:** User Interaction Boundary; Investigation Support; Evidence Management; Discrepancy Classification; Technical Exception Management; Reprocessing and Comparison.

---

## 4. End-to-End Data Flow Diagram

`[Assumption]` This is a conceptual logical data flow diagram. It shows data contribution and processing relationships, not deployment topology, database schema, API design, or a mandatory execution schedule. The three boundary nodes are shown in parallel to avoid implying a required chronological order (`ASM-014`).

```mermaid
flowchart TB
    subgraph SRC["Source systems - outside MIZAN; authoritative; read-only"]
        OMS["Order Management System"]
        PG["Payment Gateway"]
        GSR["Gateway Settlement Reports - produced by Payment Gateway"]
        BK["Bank"]
    end

    CSV["Synthetic CSV inputs\nOrders, Payments, Gateway Settlements, Bank Transactions"]
    GUARD["Read-only boundary guardrail\nno write, command, refund, journal entry, or adjustment path to source systems"]

    subgraph USR["User consumption - interface unresolved (OQ-006)"]
        FO["Finance Operations\nbusiness-facing outcomes and investigation evidence"]
        DT["Data Team\ntechnical validation, technical conditions, run history"]
    end

    subgraph MZ["MIZAN - local application boundary (read-only toward sources)"]
        A["A. Input Acquisition\nsynthetic CSV intake; source category and file reference"]
        B["B. Data Validation and Readiness\nevaluates preserved source input; validation results; technical conditions; completeness evidence"]
        C["C. Source Data Preservation\nall supplied raw records; original values, file/snapshot reference, source location, provenance"]
        D["D. Canonical Domain Representation\nvalid preserved records; source-specific identities and lifecycle distinctions"]
        E["E. Comparison Unit and Match Group Preparation\nsupported composition and provenance"]

        subgraph ORCH["F. Reconciliation Orchestration"]
            F0["Boundary evaluation coordination\nrun context; detailed matching rules not owned here"]
            B1["Boundary 1\nOrders ↔ Payments"]
            B2["Boundary 2\nPayments ↔ Gateway Settlements"]
            B3["Boundary 3\nGateway Settlements ↔ Bank Transactions"]
        end

        G["G. Conservative Matching\nevidence-based candidate evaluation"]
        H["H. Boundary Outcome Management\none disposition per eligible unit per boundary"]

        subgraph FIN["Financial discrepancy path"]
            I1["I. Discrepancy Classification\nobservable financial conditions, documented components, and residuals"]
        end

        subgraph TECH["Technical exception path"]
            I2["I. Technical Exception Management\ninput validation and processing conditions"]
        end

        J1["J. Evidence Management\nevidence packets; available and missing evidence"]
        J2["J. Investigation Support\nhuman review; unresolved cases remain open"]
        K1["K. Run Management\nrun identity; snapshot; period; rule version"]
        K2["K. Reprocessing and Comparison\nrun history; added, dropped, changed, regrouped outcomes"]
        L["L. Reporting and User Consumption"]
        PER[("Persistence (conceptual)\nretained context; no schema defined")]
    end

    OMS -.->|"source exports prepared as synthetic CSV"| CSV
    PG -.->|"source exports prepared as synthetic CSV"| CSV
    GSR -.->|"source exports prepared as synthetic CSV"| CSV
    BK -.->|"source exports prepared as synthetic CSV"| CSV
    DT -->|"prepares and supplies synthetic CSV inputs"| CSV
    CSV --> A

    GUARD -.-|"no path from MIZAN to source systems"| SRC

    A -->|"categorized raw supplied records for preservation before validation"| C
    C -->|"preserved source input for evaluation"| B
    B -->|"valid records with preserved source references"| D
    C -->|"preserved source values and provenance for valid records"| D
    B -->|"technical input conditions, rejected-record references, and stage outcomes"| I2
    C -.->|"preserved original values, file/snapshot references, and source locations for invalid or rejected records"| I2
    B -->|"validation results"| L
    D --> E
    E -->|"eligible comparison units"| F0
    F0 --> B1
    F0 --> B2
    F0 --> B3
    B1 --> G
    B2 --> G
    B3 --> G
    G --> H
    H -->|"outcomes with applicable observable financial conditions"| I1
    H -->|"all recorded outcomes and evidence context"| J1
    I1 -->|"financial conditions, documented components, and unexplained residuals"| J1
    I2 -.->|"technical context only; never classified as a financial discrepancy"| J1
    I2 -->|"technical conditions and validation limitations"| L
    J1 --> J2
    J2 -->|"investigation context; human review; no automatic closure or adjustment"| L
    L --> FO
    L --> DT
    K1 -->|"run identity, snapshot, period, rule version"| F0
    DT -->|"run or reprocessing request where defined"| K1
    FO -.->|"investigation context where defined (OQ-025)"| J2
    H -->|"current outcomes for comparison"| K2
    K1 --> K2
    K2 -->|"run history and comparison"| L
    C -.->|"retained context"| PER
    D -.->|"retained context"| PER
    H -.->|"retained context"| PER
    J1 -.->|"retained context"| PER
    K1 -.->|"retained context"| PER
    K2 -.->|"retained context"| PER
```

### 4.1 Diagram Notes

- `[Verified Fact]` Source data enters MIZAN only as synthetic CSV files (`PD-08`, `PR-001`; `ADR-003`).
- `[Verified Fact]` Supplied raw records and original values are preserved before or independently of validation outcomes. Data Validation evaluates the preserved source input. Valid records proceed to canonical representation; invalid or rejected records remain preserved and traceable through original values, file/snapshot reference, and source location. They are not silently removed.
- `[Verified Fact]` The diagram has no write, command, refund, journal-entry, or adjustment path from MIZAN to the OMS, Payment Gateway, or Bank (`PD-11`, `CN-05`, `CN-06`; `PR-006`). The guardrail link records a constraint, not an integration.
- `[Verified Fact]` Validation results go from Data Validation to Reporting and User Consumption for the Data Team. Technical input conditions go to Technical Exception Management; they do not pass through Discrepancy Classification as financial outcomes (`BR-021`; `ADR-008`).
- `[Verified Fact]` Every recorded boundary outcome goes to Evidence Management. Only outcomes with applicable observable financial conditions go to Discrepancy Classification. `Confirmed Match` is not automatically a discrepancy, `Ambiguous Candidate` is not automatically a confirmed financial error, and `Unmatched / Exception` does not prove loss, fraud, or root cause (`BR-001`, `BR-014`, `BR-017`; `ADR-008`).
- `[Verified Fact]` Run Management supplies run context; it is distinct from Boundary Outcome Management and from Reprocessing and Comparison (`PR-056`–`PR-062`; `ADR-010`).
- `[Verified Fact]` Persistence is shown as a supporting component receiving retained context from durable-state consumers. The links point from consuming stages to Persistence, matching the dependency direction in component architecture §6.4. Persistence owns no business rules; no schema or persistence design is defined (`ADR-006` is Accepted).
- `[Open Question]` The interaction surface is unresolved (`OQ-006`); the diagram does not choose a dashboard, web UI, CLI, or API.
- `[Verified Fact]` The diagram does not imply automatic financial resolution, automatic closure, source correction, or root-cause assertion (`PR-052`, `PR-070`; `BR-019`, `BR-022`).

---

## 5. Boundary-Specific Data Flow

`[Assumption]` The boundary notes below are conceptual descriptions aligned to the existing domain model and Conservative Matching rules. They do not define comparison-unit algorithms, matching thresholds, or grouping structures.

### 5.1 Boundary 1: Orders ↔ Payments

**Input records (conceptually):**

- Order records supplied by the OMS export: supplied order identifiers/references, order amount in `EGP`, status, and timestamps where available (`PR-008`; `BR-001`, `BR-002`).
- Payment records supplied by the Payment Gateway export: Payment Attempts, Authorizations, Captures, Refunds, and gateway references as supplied (`PR-009`–`PR-011`; `ASM-008`, `ASM-013`).
- Availability of order and payment fields depends on the declared source export (`OQ-003`, `OQ-005`). Eligibility milestone and checkout sequence remain unresolved (`OQ-010`, `OQ-024`).

**Conceptual comparison:**

- Evaluate eligible Order comparison units against captured payment evidence, distinguishing Payment Attempts and Authorizations from Captures (`PR-003`, `PR-009`; `BR-003`).
- Compare captured amounts with order values where supported, including partial or multiple captures without reducing them to one value (`PR-010`, `PR-027`; `BR-005`).
- Preserve attempts, authorizations, captures, and refunds as distinct events; multiple failed attempts are not captured money or duplicate captures (`PR-024`; `BR-004`).
- Surface an amount difference or a duplicate/review condition without assuming error, loss, or fraud (`PR-027`, `PR-040`; `BR-005`, `BR-014`).

**Possible relationship cardinalities:**

| Relationship | Cardinality | Qualification | Reference |
| :--- | :---: | :--- | :--- |
| Order → Payment Attempts | `1:N` | One order may have multiple failed, declined, timed-out, or retried attempts; not every order must have an attempt. | `ASM-007`, `ASM-008`; `reconciliation-domain-model.md` §7 |
| Order → Captures | `1:1` or `1:N` where applicable | Includes partial or duplicate captures where in scope; scope remains subject to `OQ-012`. | `ASM-007`, `ASM-008`; `BR-005`, `BR-023`; `OQ-010`, `OQ-024` |
| Payment Attempts → Authorization outcomes | Unspecified / source-dependent | Exact representation and mapping are not established by approved sources. | `ASM-008`; `reconciliation-domain-model.md` §7 |
| Gateway activity/events → Gateway Transaction records | Unspecified / source-dependent | No one-to-one mapping between an event and a unique gateway record or identifier is assumed. | `ASM-008`, `ASM-013` |

**What this boundary can establish:**

- Whether a supported relationship exists between an eligible order and captured payment evidence under declared rules and available evidence (`PR-017`, `PR-022`; `BR-001`, `BR-013`).
- The presence of a captured total compared with the order value, and any observed difference or unresolved condition (`PR-027`; `BR-005`).
- That an authorization alone is not a capture, and that an order with no supported capture remains unmatched/unresolved rather than being declared unpaid or lost (`PR-009`, `PR-028`; `BR-003`, `BR-014`).
- A review condition for multiple successful captures when supported by evidence, without asserting duplicate payment, fraud, or refundable error (`PR-040`; `BR-004`).

**What this boundary cannot establish:**

- That funds were settled, received in the bank, or that the order is financially closed beyond the supported capture relationship (`PR-025`; `reconciliation-domain-model.md` §6.2).
- Order eligibility or capture sequence without approved rules (`OQ-010`, `OQ-024`).
- Root cause, loss, fraud, or business impact from a difference or unmatched outcome alone (`PR-028`, `PR-046`; `BR-014`, `BR-022`).

### 5.2 Boundary 2: Payments ↔ Gateway Settlements

**Input records (conceptually):**

- Payment/refund records from the Payments source: Captures, Refunds, and available references (`PR-009`, `PR-011`; `BR-006`, `BR-007`).
- Gateway Settlement reports: Settlement Batches, settlement dates, gross totals, net payouts, documented components, and available Settlement Line detail (`PR-012`, `PR-013`; `ASM-009`).
- Missing settlement line detail is marked unavailable and is not invented (`PR-012`; `BR-002`, `BR-008`).

**Conceptual comparison:**

- Evaluate eligible capture/refund comparison units against settlement batch evidence, including batch membership where provided (`PR-018`; `BR-006`, `BR-023`).
- Preserve the `N:1` relationship from payment/refund components to a Settlement Batch (`ASM-009`; `BR-023`).
- Evaluate documented components against the gross-to-net difference, keeping documented components separate from any unexplained residual (`PR-042`, `PR-065`; `BR-008`).
- Represent refunds and settlement deductions separately; do not infer a refund from an unexplained deduction (`PR-011`; `BR-007`).
- Record timing observations from available settlement dates and related timestamps; do not classify a delay breach without an approved timing rule (`PR-036`, `PR-037`; `BR-011`).

**Possible relationship cardinalities:**

| Relationship | Cardinality | Qualification | Reference |
| :--- | :---: | :--- | :--- |
| Captures/refunds/other payment components → Settlement Batch | `N:1` at batch aggregation | One settlement batch may aggregate many captures, refunds, and documented deductions. | `ASM-009`; `BR-006`, `BR-023` |
| Settlement Batch → Settlement Lines | `1:N` where line detail is provided | Line-level detail is not guaranteed in every export; no specific line format is assumed. | `ASM-009`; `BR-008`; `reconciliation-domain-model.md` §7 |
| Capture/refund → Settlement Line or batch membership | Unspecified / source-dependent | Depends on source export detail and evidence; missing detail is marked unavailable. | `ASM-013`; `BR-006`, `BR-017` |
| Refund → original capture/order and deduction | Unspecified / requires evidence | A refund may appear in the same or a later batch; insufficient evidence produces an unmatched or ambiguous outcome rather than a forced link. | `BR-007`; `OQ-012`; `conservative-matching-rules.md` §9.2 |

**What this boundary can establish:**

- Whether a supported relationship exists between capture/refund evidence and settlement batch evidence under declared rules (`PR-018`, `PR-025`; `BR-006`).
- Whether a capture is absent from available settlement evidence, recorded explicitly without asserting that it is settled, lost, or missing from the gateway (`PR-025`; `BR-006`, `BR-014`).
- Gross-to-net explanation supported by documented components, with any residual preserved as unexplained (`PR-042`, `PR-065`; `BR-008`).
- Settlement batch composition and membership where supported by available evidence, including unavailable line detail (`PR-012`, `PR-042`; `BR-008`).

**What this boundary cannot establish:**

- That a settlement payout reached the bank (`reconciliation-domain-model.md` §6.3).
- That an unexplained residual is a specific fee, error, loss, or undocumented adjustment (`PR-042`, `PR-043`; `CN-08`; `BR-022`).
- A gateway failure or loss solely because a capture is absent from available settlement evidence (`PR-025`; `BR-014`).
- Root cause, confirmed discrepancy, or business impact without sufficient evidence and authorized review (`PR-046`; `OQ-016`–`OQ-020`).

### 5.3 Boundary 3: Gateway Settlements ↔ Bank Transactions

**Input records (conceptually):**

- Settlement batch/net payout records from Gateway Settlement Reports, including supplied reference context and composition evidence (`PR-012`; `BR-009`, `BR-010`).
- Bank statement or bank transaction export records, including Bank Credits with amount, posting date, account context, and reference narrative where supplied (`PR-014`; `ASM-013`).
- A missing, generic, or truncated bank narrative is recorded as unavailable or limited evidence and is not fabricated (`PR-014`, `PR-026`; `ASM-013`).

**Conceptual comparison:**

- Evaluate eligible settlement payout comparison units against bank credit evidence using available amounts, dates, reference context, and relationship composition (`PR-019`, `PR-022`; `BR-009`, `BR-010`).
- Preserve supported mapping possibilities: typical one-to-one, split payout, and grouped settlement batches (`PR-023`; `BR-010`, `BR-023`).
- Record timing observations where settlement date and bank posting date differ; do not treat equal calendar dates as required or a date difference as loss (`PR-036`; `BR-011`).
- Use bank credits as bank-origin evidence; a settlement report or net payout alone does not prove bank receipt (`reconciliation-domain-model.md` §6.3).

**Possible relationship cardinalities:**

| Relationship | Cardinality | Qualification | Reference |
| :--- | :---: | :--- | :--- |
| Settlement Batch/payout → Bank Credits | `1:1` typical, `1:N` split, `N:1` grouped possible | Composition must be preserved where evidence supports it; no forced one-to-one pairing. | `BR-010`, `BR-023`; `conservative-matching-rules.md` §9.3 |
| Bank Credit → Settlement Batch | Multiple/unspecified where evidence is limited | Bank narratives may be missing, generic, truncated, or formatted differently; no universal identifier is assumed. | `ASM-013`; `BR-009`; `PR-026` |
| Settlement Batch → Bank Credit in a single-bank-account scope | Source-dependent | Number of gateways and bank accounts remains open. | `OQ-011` |

**Preserved source conflict — settlement-to-bank cardinality wording:**

`[Verified Fact]` A wording inconsistency exists in the source baseline and is preserved here without resolution:

- [company-profile.md](../01-business/company-profile.md) §5.4, *Lifecycle Comparison Across Payment Channels*, summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1`, omitting split `1:N`.
- The detailed statements in [company-profile.md](../01-business/company-profile.md) §5.6–§5.7, [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) §5.6–§5.7 and §5.10, [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) §5.5, and `BR-010` explicitly include **`1:1`, `1:N` (split), and `N:1` (grouped)**.

`[Verified Fact]` This is the same conflict recorded in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §9.4 and in the domain model. This document does not modify any source document, does not resolve the conflict, and does not create a new Open Question ID.

**What this boundary can establish:**

- Whether a supported relationship exists between settlement payout(s) and bank credit(s) under declared rules and available evidence (`PR-019`; `BR-009`, `BR-010`).
- An explicit outcome when a settlement payout has no supported bank credit, without stating that funds were not received, lost, or affected by a bank/gateway failure (`PR-028`; `BR-014`).
- Whether a bank credit cannot be reliably linked to a settlement batch because references are limited or ambiguous (`PR-026`; `BR-009`).
- Timing observations from available settlement and bank posting dates (`PR-036`; `BR-011`).
- Amount differences between expected net payout(s) and bank credit(s), with both source amounts and composition context (`PR-041`; `BR-010`, `BR-022`).

**What this boundary cannot establish:**

- That individual captures, refunds, or orders are correct; that requires the adjacent boundaries and their evidence (`BR-001`; `PR-063`).
- That a missing bank credit proves loss, fraud, non-receipt, or a confirmed root cause (`PR-028`, `PR-046`; `BR-014`, `BR-022`).
- A confirmed relationship from a shared amount or date alone, or from an unreliable bank narrative (`PR-029`, `PR-026`; `ASM-013`).
- That a difference is a bank error, gateway error, fee, or loss without sufficient evidence (`PR-041`, `PR-043`; `BR-022`).

### 5.4 Cross-Boundary Reading Rule

`[Verified Fact]` An intermediate record can participate in two adjacent boundaries, but each boundary outcome applies only to its evaluated boundary and comparison unit (`PR-035`, `PR-050`; `BR-001`). Reports must show each boundary separately and must not blend boundaries or count an `Ambiguous Candidate` as a `Confirmed Match` (`PR-063`, `PR-032`).

---

## 6. Data Lineage and Provenance

`[Assumption]` The lineage model below is conceptual. It defines what must remain traceable and distinguishes source identity from MIZAN-derived references without defining a final identifier format, schema, or storage mechanism.

### 6.1 Lineage Chain

| Lineage Step | What Is Traceable | Source Identity vs MIZAN-Generated Reference | Primary Reference |
| :--- | :--- | :--- | :--- |
| **1. Original input file / snapshot** | Supplied file and snapshot reference, source category, and run association. | File/snapshot reference is recorded by MIZAN around the supplied file; names and identifiers come from the supplied context where available. | `PR-001`, `PR-005`, `PR-056`; `BR-018` |
| **2. Source record** | The individual record as supplied, its original field values, and its source location. | Source identifiers/references are source-supplied and preserved where available; they are not replaced by MIZAN identifiers. | `PR-003`, `PR-005`, `PR-015`; `BR-002`; `ASM-013` |
| **3. Preserved source evidence** | Immutable conceptual reference copy of original values, unavailable markers, file/snapshot reference, source location, and provenance, covering valid, invalid, and rejected records. | Retains source identity and links to file/snapshot reference; no silent repair, deletion, or substitution. | `PR-003`, `PR-005`, `PR-012`, `PR-014`; `BR-002`, `BR-020` |
| **4. Validation outcome and status** | Whether each preserved record is valid, invalid, or rejected, with reason, source location, and reference to the preserved source record. | Only valid records proceed to canonical representation; invalid or rejected records remain traceable through preserved source values, file/snapshot reference, and source location. | `PR-002`–`PR-004`, `PR-045`; `BR-015`, `BR-020` |
| **5. Canonical representation** | Source-faithful representation of valid records with source-specific identifiers, event/record type, status, amount, and relevant timestamps. | Canonical record must still point to its source record and provenance; it does not create a universal cross-system key. | `PR-008`–`PR-016`; `BR-002`, `BR-023` |
| **6. Comparison unit** | The item evaluated at a boundary, including its composition and eligibility basis where provisional. | MIZAN-derived comparison-unit reference is associated with constituent source records and their provenance. | `PR-016`, `PR-020`; `BR-001`, `BR-023` |
| **7. Candidate set or match group** | For ambiguity: the preserved candidate set. For a confirmed multi-record relationship: the preserved composition of the match group. | Candidate/match-group reference is derived from the evaluated unit and source references; it does not invent source links. | `PR-016`, `PR-031`; `BR-010`, `BR-013`, `BR-023` |
| **8. Boundary outcome** | The recorded boundary disposition, reason or unresolved marker, and outcome context. | MIZAN-derived outcome reference links to boundary, comparison unit, run, snapshot, period, and rule version. | `PR-021`, `PR-051`; `BR-001`, `BR-014`, `BR-018` |
| **9. Evidence packet** | Source references, amounts, timestamps, supporting and missing evidence, matching rationale, and run/rule context tied to the outcome. | Packet reference links to outcome and source references; unavailable links are marked unavailable, not fabricated. | `PR-047`–`PR-051`; `BR-017`, `BR-022` |
| **10. Investigation context** | Human-review context, unresolved status, and notes only where defined. | Investigation context attaches to a case or outcome without implying approval or closure. | `PR-052`, `PR-053`, `PR-055`; `OQ-025` |
| **11. Run history and comparison** | Preserved runs, their identities, snapshots, rule versions, summaries, and comparison results. | MIZAN-derived run identity is bound to one snapshot and one rule version; stable outcome identity is declared by the run for comparison. | `PR-056`–`PR-060`, `PR-068`; `BR-018` |

### 6.2 Source Identity versus MIZAN-Generated Identifiers

- `[Verified Fact]` Source identifiers and references belong to the source system and may be absent, duplicated, truncated, reused, formatted differently, or unreliable (`ASM-013`; `PR-015`).
- `[Verified Fact]` MIZAN must retain source identifiers and references where available and must not assume or require a universal cross-source identifier (`PR-015`; `ASM-013`).
- `[Verified Fact]` Invalid or rejected records retain their original source values, file/snapshot reference, and source location, so technical conditions and stage-level outcomes remain traceable without deletion (`PR-003`, `PR-004`; `BR-002`, `BR-015`).
- `[Assumption]` MIZAN-generated references may be needed conceptually for file/snapshot identity, run identity, comparison units, outcomes, and evidence packets. Their exact format, naming, generation strategy, and persistence are not finalized here.
- `[Verified Fact]` A MIZAN outcome must not fabricate a link to a source record that the evidence does not support; unsupported links are marked unavailable (`PR-048`; `BR-002`).
- `[Verified Fact]` Run identity is bound to exactly one input snapshot and one rule/configuration version (`PR-056`). Run comparison uses a declared stable outcome identity (`PR-060`) composed from the boundary and a declared comparison-unit key; the identity **structure** is defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.2, while the identity **component list** remains open under `OQ-004`.
- `[Verified Fact]` Exact identifier and domain-rule traceability conventions remain open (`OQ-001`; `OQ-005` dataset shapes). No new project-wide identifier prefix is introduced.

### 6.3 Provenance Guardrails

- `[Verified Fact]` Provenance is attached to outcomes and evidence packets so a reviewer can trace back to the source records considered and the run/rule context (`PR-047`, `PR-048`, `PR-051`; `BR-002`, `BR-017`; `ADR-009`).
- `[Verified Fact]` Preservation covers valid, invalid, and rejected records before or independently of validation outcomes; invalid or rejected records remain traceable through original values, file/snapshot reference, and source location.
- `[Verified Fact]` Missing evidence is recorded as missing and is distinguishable from an empty value (`PR-049`; `BR-022`).
- `[Verified Fact]` A packet that is complete is not thereby proven sufficient (`PR-050`; `BR-022`).
- `[Verified Fact]` Provenance supports human investigation but does not prove correctness beyond the evaluated boundary (`PR-050`, `PR-070`).

---

## 7. Failure and Exception Paths

`[Assumption]` The table below describes conceptual handling paths. It does not define retry policies, recovery guarantees, run-state enumerations, or incident workflows; those are not established in existing sources.

| Condition | Detection Point | Conceptual Processing Behavior | Continuation or Stop Behavior | Output Path | Not Allowed | Primary Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Malformed or unreadable file** | File-level validation in stage B, evaluated on preserved source input | Record a file-level failure with a reason. Do not treat the failed file as an empty valid file. Preserve supplied file context and original source records in Source Data Preservation. | Affected input cannot be used as valid input; unaffected inputs may still be validated. Do not invent a retry or recovery rule. | Technical validation result to Technical Exception Management; preserved source evidence remains traceable in Source Data Preservation; Data Team | Treating unreadable input as valid; silently skipping input; deleting preserved source records; classifying as financial discrepancy | `PR-001`, `PR-002`, `PR-004`, `PR-044`; `BR-015`, `BR-021` |
| **Invalid record (required field, `EGP` format, timestamp)** | Record-level validation of preserved source input in stage B | Record each failure against that preserved record with a reason, source location, and reference to preserved source evidence; preserve original value; record technical condition. | Continue validation of other records; invalid or rejected record remains in Source Data Preservation and traceable; do not delete or repair it; no boundary disposition from the condition alone. | Record-level validation failure and stage-level rejected outcome; Technical Exception Management; preserved source record with original values, file/snapshot reference, and source location | Silent removal, repair, or substitution; overwriting preserved source records; reporting the record defect as a financial discrepancy | `PR-003`, `PR-004`, `PR-045`, `PR-044`; `BR-015`, `BR-021` |
| **Missing record or counterpart** | Boundary evaluation in stages E–G (and eligibility handling in F) | Record an explicit outcome with a reason category or unresolved marker and available evidence. Do not infer absence, loss, or root cause. | Boundary unit remains `Unmatched / Exception` or `Ambiguous Candidate` as supported; case remains open for review. | Boundary Outcome Management; Discrepancy Classification if a financial condition applies; Evidence Management | Treating missing counterpart as proof of loss, fraud, or gateway/bank failure | `PR-014`, `PR-025`, `PR-028`, `PR-046`; `BR-009`, `BR-014`, `BR-022` |
| **Incomplete export or completeness gap** | Input readiness in stage B | Record completeness evidence, categories, and period observed; mark coverage limitations. Do not claim formal sign-off. | Processing can continue with available inputs; affected coverage and conclusions remain limited and explicit. Missing slices must not be treated as absent financial events. | Completeness evidence; validation/limitations reporting; Data Team and Finance Operations where relevant | Claiming completeness sign-off; concluding missing money from an incomplete export | `PR-007`, `PR-067`; `BR-016`, `BR-022`; `OQ-021`, `OQ-023` |
| **In-flight or period-edge transaction** | Input period context and boundary evaluation | Record period context; do not treat an in-flight transaction as a missing record before an approved rule exists. | Remain unresolved where cutoff rule is absent; preserve explicit unresolved marker. | Boundary outcome and evidence with period context; reporting limitation | Inventing cutoff rules or classifying normal in-flight timing as missing | `PR-038`; `BR-012`; `OQ-023` |
| **Ambiguous candidates** | Conservative Matching in stage G | Preserve candidate set and supporting evidence; record `Ambiguous Candidate`; never select arbitrarily. | Unit remains unconfirmed for human review; do not count as `Confirmed Match`. | Boundary Outcome Management; Evidence Management; Investigation Support | Choosing first, nearest, highest-ranked, or arbitrary candidate; treating ambiguity as loss or error | `PR-029`, `PR-031`, `PR-032`, `PR-033`; `BR-013`; `CN-07` |
| **Contradictory evidence** | Conservative Matching in stage G | Preserve conflicting values with both sides shown; do not confirm the relationship while contradiction remains unresolved. | Unit remains unconfirmed/unresolved; both values remain visible. | Outcome with unresolved marker; Evidence Management | Suppressing one side; confirming on conflicting evidence | `PR-033`, `PR-046`; `BR-013`, `BR-022` |
| **Insufficient evidence** | Conservative Matching and evidence assembly in stages G–J | State missing or unavailable evidence explicitly; do not complete or fabricate it; mark unresolved where needed. | Unit is not `Confirmed Match`; remains open for review. | Boundary outcome; Evidence Management available/missing markers | Fabricating a reference, link, or explanation; treating packet completeness as sufficiency | `PR-034`, `PR-049`, `PR-050`; `BR-014`, `BR-017`, `BR-022` |
| **Inconsistent reprocessing** | Run comparison in stage K | Report a run-level reprocessing inconsistency when identical snapshot and rules produce added, dropped, changed, or regrouped outcomes. Preserve run history. | Surface difference set visibly; do not present as a financial discrepancy; do not overwrite prior run. | Run-level exception; Reprocessing and Comparison; Data Team | Treating repeatability as proof of correctness; treating inconsistency as a financial discrepancy; overwriting prior outcomes | `PR-058`–`PR-061`, `PR-068`; `BR-018`, `BR-022` |
| **Technical processing condition or rejected record** | Validation/processing in stages B, F–I | Record stage-level outcome or technical condition with a reason and reference to preserved source evidence; keep separate from boundary dispositions. | Continue for unaffected records/units where possible; affected unit must not receive an `Unmatched / Exception` disposition from the technical condition alone. | Technical Exception Management; Data Team; reporting limitations; preserved source evidence remains traceable in Source Data Preservation | Classifying technical failure as financial discrepancy or loss; deleting or overwriting preserved input | `PR-004`, `PR-044`, `PR-045`, `PR-054`; `BR-015`, `BR-021`; `ADR-008` |
| **Unsupported or unexplained settlement residual** | Discrepancy classification in stage I | Keep documented components separate from the residual; preserve residual as unexplained and unresolved where evidence is insufficient. | Financial condition remains visible for review; do not invent a component or cause. | Discrepancy Classification; Evidence Management; Finance Operations review | Inventing a fee, adjustment, loss, or root cause; treating a documented component as explaining unrelated differences | `PR-042`, `PR-043`, `PR-065`; `BR-008`, `BR-022`; `CN-08` |

`[Verified Fact]` No retry policy, automatic recovery guarantee, or automatic closure path is established by this table or by existing sources (`PD-11`, `BR-019`, `PR-052`).

---

## 8. Data Integrity and Processing Guardrails

| Guardrail | Required Processing Behavior | Primary Reference |
| :--- | :--- | :--- |
| **Source evidence preservation** | Preserve all supplied raw source records and original values before or independently of validation outcomes, including invalid and rejected records. Retain file/snapshot references, source locations, and source provenance. Do not repair, substitute, or overwrite source evidence. Mark absent fields unavailable. | `PD-11`; `BR-002`, `BR-020`; `PR-003`–`PR-005`, `PR-012`, `PR-014`; `ADR-004`, `ADR-009` |
| **No source-system writes or financial actions** | No write, command, refund, journal entry, adjustment, or source correction path exists from MIZAN to source systems or records. | `PD-11`, `CN-05`, `CN-06`; `BR-020`; `PR-006`; `ADR-004` |
| **No unsupported automatic matches** | Produce `Confirmed Match` only with declared rule support and sufficient supporting evidence. Preserve ambiguity; never select arbitrarily; never confirm on amount or date alone. | `PD-10`, `CN-07`; `BR-013`, `BR-014`; `PR-021`, `PR-029`, `PR-031`, `PR-032`; `ADR-005` |
| **No unsupported root-cause claims** | Do not assert a cause, loss, fraud, gateway/bank failure, or financial impact from an unmatched record or difference alone. Separate symptom, potential cause, and confirmed root cause. | `BR-014`, `BR-019`, `BR-022`; `PR-046`, `PR-070`; `CN-08`, `CN-09` |
| **No silent removal of invalid or rejected records** | Keep supplied raw records, including invalid, rejected, or repeated rows, preserved and traceable through original values, file/snapshot reference, and source location. Report technical conditions with reason; do not delete, repair, or silently skip. | `BR-002`, `BR-015`, `BR-020`, `BR-021`; `PR-001`, `PR-003`, `PR-004`, `PR-005` |
| **No conflation of technical failures and financial discrepancies** | Keep input validation failures, rejected-record stage outcomes, technical processing conditions, and run-level reprocessing inconsistency separate from financial discrepancy classification and boundary dispositions. | `BR-015`, `BR-021`, `BR-022`; `PR-004`, `PR-044`, `PR-045`, `PR-054`, `PR-061`; `ADR-008` |
| **Explicit uncertainty and human oversight** | Mark unresolved conditions; keep ambiguous candidate sets, missing evidence, contradictions, and unexplained residuals visible; support human review without automatic closure or financial action. | `BR-013`, `BR-014`, `BR-017`, `BR-019`, `BR-022`; `PR-031`, `PR-034`, `PR-046`, `PR-049`, `PR-052`, `PR-053` |
| **Preserve unexplained residuals** | Evaluate documented settlement components against the gross-to-net difference; keep each documented component separate from any unexplained residual. Do not invent explanations. | `BR-007`, `BR-008`; `PR-042`, `PR-043`, `PR-065`; `CN-08` |
| **Preserve relationship composition** | Support `1:1`, `1:N`, and `N:1` where supported; do not force one-to-one pairing or compare raw record counts as if they were comparison units. | `BR-010`, `BR-023`; `PR-016`, `PR-023` |
| **Separate stage, boundary, run, and technical dimensions** | Report stage-level processing outcomes separately from boundary dispositions; report run status separately from boundary dispositions; keep technical conditions separate from both. | `BR-001`; `PR-054`, `PR-062`, `PR-064`; `ADR-008` |
| **No invented policy or vendor data** | Do not invent matching thresholds, tolerances, timing windows, fee rates, cutoff rules, settlement schedules, retention periods, SLAs, or vendor behavior. | `CN-08`; `OQ-004`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-025` |
| **Scope limits preserved** | Use synthetic CSV inputs, `EGP` only, Online Card Payments through a gateway only, and local developer tool direction; do not imply production integration or deferred channels/currencies. | `PD-06`–`PD-09`, `CN-01`–`CN-04`; `OQ-008`, `OQ-009` |
| **Read-only local boundary** | Data enters only from synthetic CSV inputs; no production system connection or write path is part of the flow. | `PD-08`, `PD-09`, `PD-11`; `CN-03`, `CN-04`; `PR-001`, `PR-006`; `ADR-003` |

`[Verified Fact]` These guardrails do not add capabilities or policies. They restate constraints and rules already established in existing business, domain, product, and architecture sources.

---

## 9. Traceability

`[Assumption]` The mappings below are **intended architectural traceability** between existing identifiers and the conceptual processing stages. They do not claim that a requirement is implemented, and they do not add, rename, or renumber any identifier.

### 9.1 Business Requirements to Processing Stages

| Business Requirement | Processing Stages and Flow Elements | Traceability Note |
| :--- | :--- | :--- |
| `BR-001` | A–L; stage F; stage H; §2.3 | Defines four-stage coverage and separate stage and boundary dimensions. |
| `BR-002` | B, C, D, E, J; §6 | Traceable record linkage and provenance without a universal identifier; invalid and rejected records remain traceable through preserved source values, file/snapshot reference, and source location. |
| `BR-003` | D, E, F, G; §5.1 | Orders ↔ Payments evaluation and payment-event distinction. |
| `BR-004` | D, E, G, I; §5.1 | Multiple attempts and duplicate-capture review condition. |
| `BR-005` | D, E, G, I; §5.1 | Order-to-capture amount comparison, including partial and multiple captures. |
| `BR-006` | D, E, F, G; §5.2 | Payments ↔ Gateway Settlements comparison. |
| `BR-007` | D, E, G, I; §5.2 | Refund and settlement-deduction traceability. |
| `BR-008` | D, G, I; §5.2 | Gross-to-net decomposition with documented components and unexplained residual. |
| `BR-009` | D, E, G; §5.3 | Settlement-to-bank payout identification with limited bank references. |
| `BR-010` | E, G; §5.3 | Settlement-to-bank mapping patterns `1:1`, `1:N`, `N:1`. |
| `BR-011` | G, I; §5.2, §5.3 | Timing observations versus unexplained variances and delay-breach classification limits. |
| `BR-012` | A, B, F, K; §7 | Period cutoff and in-flight context; unresolved handling. |
| `BR-013` | G, H, I, J; §3.G | Conservative handling of ambiguous candidates. |
| `BR-014` | G, H, I, J; §3.G, §7 | Explicit unmatched and exception outcomes; unresolved transparency. |
| `BR-015` | A, B, I, §7 | Structural file and record validation; technical exception path. |
| `BR-016` | B, L | Input completeness check execution and result recording; no formal sign-off. |
| `BR-017` | G, H, J; §6 | Traceable evidence packets and investigation view. |
| `BR-018` | K, L; §6 | Run history, repeatability, controlled reprocessing, and comparison. |
| `BR-019` | I, J, L; §8 | Human investigation support and unresolved case transparency. |
| `BR-020` | C; §2.2, §8, diagram | Read-only source financial integrity; no source write or financial action. |
| `BR-021` | B, I, J, L; §2.4, §8 | Separation of Finance Operations and Data Team responsibilities and output types. |
| `BR-022` | I, J, L; §8 | Reporting limitations, evidence gaps, and interpretation guardrails. |
| `BR-023` | E, G; §5, §6 | Preservation of documented `1:N` and `N:1` relationships and composition. |

### 9.2 Product Requirements to Processing Stages

| Product Requirements | Processing Stages | Scope of Mapping |
| :--- | :--- | :--- |
| `PR-001`–`PR-004`, `PR-007` | A, B | Input intake, file/record validation, defective input handling, completeness evidence. |
| `PR-005`–`PR-006` | C, §8 | Source value preservation and read-only integrity. |
| `PR-008`–`PR-015` | D | Canonical record representation, event distinctions, source identifiers and references. |
| `PR-016` | E | Comparison units, match groups, and provenance. |
| `PR-017`–`PR-020` | F | Boundary evaluation and eligibility handling. |
| `PR-021`–`PR-028` | G, H | Conservative Matching outcomes, boundary dispositions, ambiguous and unmatched conditions. |
| `PR-029`–`PR-034` | G | Evidence-based matching, no arbitrary selection, contradictory and insufficient evidence. |
| `PR-035` | G, J | Explainability of confirmed outcomes; evidence and context. |
| `PR-036`–`PR-043` | I | Timing observations, period context, duplicate conditions, financial conditions, documented components and residuals. |
| `PR-044`–`PR-046` | I, §7 | Technical validation/processing reporting, unresolved condition marking, separation from financial outcomes. |
| `PR-047`–`PR-051` | J, §6 | Evidence packets, source traceability, available/missing evidence, sufficiency limitation, outcome context. |
| `PR-052`–`PR-055` | J | Human investigation support, unresolved case transparency, responsibility separation in outputs, investigation retention. |
| `PR-056`–`PR-062` | K | Run identity, repeatability, run history, controlled reprocessing, run comparison, reprocessing inconsistency, run status versus boundary disposition. |
| `PR-063`–`PR-070` | L | Boundary/stage reporting, amounts/residuals, ambiguity/unmatched visibility, validation/evidence limitations, run comparison, KPI support, interpretation guardrails. |

`[Verified Fact]` All mapped product requirements are existing IDs from [product-requirements.md](../03-product/product-requirements.md). This mapping does not assert implementation status.

### 9.3 Components to Processing Flow

| Component | Primary Processing Stage(s) | Role in the Flow |
| :--- | :--- | :--- |
| **1. Input Management** | A | Accept synthetic CSV inputs; record source category and file reference; hand categorized raw supplied records to Source Data Preservation before validation; associate run context. |
| **2. Data Validation** | B | Evaluate preserved source input; file-level and record-level validation; validity and rejected-record traceability; completeness observations; technical input conditions; send validation results to the user-facing boundary. |
| **3. Source Data Preservation** | C (before validation) | Preserve all supplied raw records, original values, references, source locations, and provenance before or independently of validation; mark absent fields unavailable; keep invalid and rejected records traceable. |
| **4. Canonical Domain Model** | D | Source-faithful representation of valid preserved records across the four stages and distinct payment/settlement/bank records. |
| **5. Comparison Unit and Match Group Representation** | E | Represent eligible comparison units and supported multi-record compositions. |
| **6. Reconciliation Orchestration** | F | Coordinate the three boundaries and keep boundary context distinguishable. |
| **7. Matching Policy** | G | Apply Conservative Matching semantics and evidence evaluation. |
| **8. Boundary Outcome Management** | H | Record one boundary disposition per eligible unit; preserve outcome context for every recorded outcome as evidence; qualify only outcomes with applicable observable financial conditions for classification. |
| **9. Discrepancy Classification** | I (financial path) | Classify observable financial conditions only where applicable conditions exist; keep documented components separate from residuals. |
| **10. Technical Exception Management** | B, I (technical path) | Represent technical validation and processing conditions, source locations, and preserved source references separately from financial outcomes. |
| **11. Evidence Management** | J | Assemble evidence packets, source traceability, and available/missing evidence. |
| **12. Investigation Support** | J | Present investigation context and support human review without automatic decisions. |
| **13. Run Management** | K | Own run identity, snapshot/period/rule binding, and run lifecycle coordination. |
| **14. Reprocessing and Comparison** | K | Compare runs and report added, dropped, changed, and regrouped outcomes. |
| **15. Persistence** | Supporting stages C, D, H, J, K | Supporting component for conceptual durable context; durable-state consumers depend on Persistence; no schema defined here (`ADR-006` Accepted). |
| **16. User Interaction Boundary** | A (input submission where defined); L (consumption) | Submit permitted input and requests to relevant components; present separated validation results, technical outputs, business outcomes/evidence, and run context/comparison results; interface remains unresolved (`OQ-006`). |

### 9.4 Architecture Decisions to Processing Flow

| ADR | Relevance to the Flow | Status Reminder |
| :--- | :--- | :--- |
| `ADR-001` | Stages A–L are internal logical areas within one local application direction; no distributed execution is implied. | Recorded — Established Project Decision (`PD-12`). |
| `ADR-002` | Local execution and local persistence apply across the flow; no production deployment or external integration is implied. | Recorded — Established Project Decision (`PD-09`). |
| `ADR-003` | Synthetic CSV input boundary defines stage A and the input basis for stages B–L. | Recorded — Established Project Decision (`PD-08`). |
| `ADR-004` | Read-only source integrity defines stage C and the no-write guardrail across the entire flow and diagram. | Recorded — Established Project Decision (`PD-11`). |
| `ADR-005` | Conservative Matching defines stage G and the matching evidence for the three boundary outcomes in stage H; timing-exception classification remains separate (`OQ-022`). | Recorded — Established Project Decision (`PD-10`). |
| `ADR-006` | Conceptual persistence support for preserved records, outcomes, evidence, and run history; no schema is defined here. | Accepted (`2026-12-29`). |
| `ADR-007` | Accepted tabular processing support for CSV intake and comparison preparation; not mandatory for every stage and no algorithm defined. | Accepted (`2026-12-29`). |
| `ADR-008` | Separation of business reconciliation outcomes and technical processing outcomes shapes stages B, H, I, and L. | Proposed. |
| `ADR-009` | Evidence and provenance as first-class concerns shape stages C, D, H, J, and lineage. | Proposed. |
| `ADR-010` | Run identity and controlled reprocessing shape stage K and run context supplied to stages F–H and J. | Proposed. |

`[Verified Fact]` No ADR status is changed by this document. `ADR-001`–`ADR-005` record existing Project Decisions; `ADR-006` and `ADR-007` are Accepted; `ADR-008`–`ADR-010` remain Proposed in [architecture-decisions.md](./architecture-decisions.md).

---

## 10. Dependencies, Assumptions, and Open Questions

### 10.1 Inherited Decisions and Constraints

`[Project Decision]` The flow preserves the baseline decisions in `PD-01`–`PD-13`, including the four-stage workflow (`PD-05`), `EGP` only (`PD-06`), Online Card Payments through a Payment Gateway only (`PD-07`), synthetic CSV data (`PD-08`), Local Developer Tool (`PD-09`), Conservative Matching (`PD-10`), read-only source integrity (`PD-11`), Modular Monolith (`PD-12`), and the intended technology stack direction (`PD-13`).

| Constraint | Effect on the Data Flow | Source |
| :--- | :--- | :--- |
| `CN-01` | Only gateway-mediated Online Card Payments are in scope; no COD or Direct Bank Transfers flow. | `PD-07` |
| `CN-02` | All amounts and comparisons use `EGP`; no FX or multi-currency path. | `PD-06` |
| `CN-03` | Inputs, scenarios, and evaluation use designed synthetic data only. | `PD-08` |
| `CN-04` | Local developer deployment direction; no production integration. | `PD-09` |
| `CN-05` | No automatic source-system modification; no write path. | `PD-11` |
| `CN-06` | No refunds, journal entries, or financial adjustments by MIZAN. | `PD-11` |
| `CN-07` | Conservative Matching and human review for ambiguous cases. | `PD-10` |
| `CN-08` | No invented vendor-specific assumptions, fee rates, schedules, or cutoff rules. | Business/domain sources |
| `CN-09` | No real-world performance or benchmark claims. | `DOCUMENTATION_STANDARDS.md` |
| `CN-10` | Approval and identifier stability; no identifier renumbering. | `DOCUMENTATION_STANDARDS.md` |
| `CN-11` | Architecture remains documentation-stage; no implementation finalization implied. | `DOCUMENTATION_INDEX.md` |

### 10.2 Relevant Assumptions Preserved

| Assumption | Relevance to Processing Behavior |
| :--- | :--- |
| `ASM-002` | All scenario discrepancies and records are designed synthetic material, not verified incidents. |
| `ASM-007` | Baseline workflow includes non-linear variations such as declines, cancellations, retries, and capture timing. |
| `ASM-008` | Payment exports contain separate records or explicit statuses for attempts, authorizations, captures, and refunds. |
| `ASM-009` | Settlement batches aggregate multiple payment/refund components; `N:1` aggregation and gross-to-net variance are expected baseline features. |
| `ASM-010` | Finance Operations performs human review and initial investigation without assumed formal approval authority. |
| `ASM-011` | Data Team owns technical input preparation, validation, local run execution/support, and troubleshooting. |
| `ASM-013` | Source systems are independent; settlement reports come from the Payment Gateway; no universal cross-system identifier is guaranteed; bank references may be limited. |
| `ASM-014` | Three adjacent comparisons are reviewed without requiring strict chronological execution order. |
| `ASM-015` | Manual or basic two-file workflows lack persistent multi-stage lineage and run history; this is a hypothetical scenario premise. |

### 10.3 Open Questions Preserved — Processing Behavior

`[Open Question]` All questions below remain **open and unresolved**. This document does not close, downgrade, or resolve any of them.

| OQ | Preserved Question | Effect on Processing Behavior | Register Blocking Classification (Preserved) |
| :--- | :--- | :--- | :--- |
| `OQ-003` | Specific fictional workflow details and source structures. | Affects source field availability, status meanings, and validation expectations. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-004` | Exact Conservative Matching rules, tolerance boundaries, ambiguity criteria. | Affects candidate evaluation, confirmed/ambiguous/unmatched outcomes, and comparison-unit definitions. | Blocks a specific requirement or business-rule definition. |
| `OQ-005` | Synthetic dataset volume, schema shapes, discrepancy patterns. | Affects input readiness, validation depth, and fixture design. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-006` | Finance Operations interaction model. | Affects stage L consumption and presentation; does not change core processing paths. | Does not block current documentation and can be deferred. |
| `OQ-010` | Order recognition milestone. | Affects eligible population at Boundary 1 and whether a unit is evaluated. | Blocks a specific requirement or business-rule definition. |
| `OQ-011` | Number of gateways and bank accounts. | Affects source scope, grouping complexity, and boundary comparison units. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-012` | Refund and adjustment event scope. | Affects canonical event coverage, Boundary 2 participation, and gross-to-net components. | Blocks a specific requirement or business-rule definition. |
| `OQ-014` | Gateway settlement timing and fee parameters. | Affects documented-components expectations and scenario data; no vendor parameters are invented. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-015` | Order source of truth system. | Affects whether an additional Orders source enters stage A and representation. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-017` | Cross-team disagreement ownership. | Affects routing ownership when technical and financial interpretations conflict; classification paths remain separate. | Blocks a specific requirement or business-rule definition. |
| `OQ-021` | Data completeness sign-off. | Affects whether completeness can be formally signed off; completeness evidence recording can proceed. | Blocks a specific requirement or business-rule definition (sign-off only). |
| `OQ-022` | Business-approved timing tolerances and delay thresholds. | Affects timing-exception classification only; timing observations remain possible. | Blocks a specific requirement or business-rule definition. |
| `OQ-023` | Period cutoff and in-flight transaction handling. | Affects input period context, eligibility, and whether a period-edge record is treated as missing. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-024` | Order confirmation versus payment capture sequence. | Affects expected order/capture relationship and comparison-unit composition. | Blocks a specific requirement or business-rule definition. |
| `OQ-025` | Investigation status and evidence retention scope. | Affects retained investigation context and persistence scope across runs. | Blocks a specific requirement or business-rule definition. |

**Questions that block a specific requirement or business-rule definition (authoritative register classification):**

- `OQ-004` (matching rules, candidate criteria, and ambiguity criteria), `OQ-010` (eligibility), `OQ-012` (event scope), `OQ-022` (timing-observation and delay-exception classification only), `OQ-024` (sequence), and `OQ-025` (retained investigation context) block exact business-rule or policy definition.
- `OQ-021` blocks formal sign-off definition only; completeness evidence and assessment can proceed (`PR-007`).
- `OQ-017` blocks cross-team routing-ownership definition, but it does not change this flow architecture; technical and financial paths remain separate.

**Questions that block scenario configuration or synthetic evaluation (authoritative register classification):**

- `OQ-003`, `OQ-005`, `OQ-011`, `OQ-014`, and `OQ-015` block scenario configuration and exact input/scenario parameters (field detail, dataset shape, gateway/account scope, fee/timing parameters for synthetic data, and order source).
- `OQ-023` blocks scenario configuration or synthetic evaluation, including period-edge handling and input period context. It affects eligibility and whether a period-edge record is treated as missing in synthetic evaluation. It is not grouped with the business-rule policy blockers above; its global meaning and blocking classification are unchanged.

**Questions that can be deferred without changing this flow architecture:**

- `OQ-006` affects the consumption interface, not the core processing stages or read-only guardrails.
- `OQ-016`, `OQ-018`, `OQ-019`, and `OQ-020` affect approval, source-change, delayed-payout, and refund/chargeback governance outside MIZAN; they do not create a write or financial-action path.
- `OQ-001`, `OQ-002`, `OQ-026`, and `OQ-027` affect traceability conventions, repository tracking, goal/KPI identifier conventions, and documentation paths; they do not change processing logic.
- `OQ-007` and `OQ-013` affect scenario severity, impact parameters, and targets; they do not change the processing stages.
- `OQ-008` and `OQ-009` concern deferred future channels and multi-currency scope; they remain `[Out of Scope]` here.

`[Verified Fact]` No Open Question is resolved, renumbered, or removed by this document.

### 10.4 Document-Local Assumptions

| # | Assumption | Why Used | What Would Invalidate It |
| :---: | :--- | :--- | :--- |
| 1 | Stages A–L are conceptual processing stages, not approved components, packages, or runtime processes. | Explains data movement without defining implementation structure. | An approved architecture or technical design that defines a different processing decomposition. |
| 2 | The end-to-end diagram shows data contribution and processing relationships, not a mandatory execution schedule. | Avoids implying unsupported strict ordering, especially across boundaries (`ASM-014`). | An approved scheduling or execution requirement. |
| 3 | Source evidence is treated conceptually as an immutable reference for a run snapshot. | Explains preservation and provenance without defining persistence mechanics. | A later approved persistence or retention design with different semantics. |
| 4 | Component-to-stage and requirement-to-stage mappings are intended architectural mappings, not implementation claims. | Connects the flow to existing sources without asserting build status. | An approved implementation or verification artifact that establishes actual behavior. |

### 10.5 Preserved Conflicts and Gaps

- `[Verified Fact]` **Settlement-to-bank cardinality wording conflict:** [company-profile.md](../01-business/company-profile.md) §5.4 summarizes Settlement → Bank Credit as `1:1 or N:1`, while detailed statements and `BR-010` include `1:1`, `1:N`, and `N:1`. This conflict is recorded in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §9.4 and is preserved here without resolution (§5.3).
- `[Verified Fact]` **Architecture document naming note:** `DOCUMENTATION_INDEX.md` §5.B lists different planned architecture filenames from the current task names. This document does not modify the index and does not resolve the naming question; the document-local note remains in [architecture-overview.md](./architecture-overview.md) §12.
- `[Open Question]` No exact run-state model, persistence schema, retention period, retry policy, or interaction surface is defined in existing sources; this document introduces none.

---

## 11. References

### Technical Design

- [run-comparison-design.md](../06-technical-design/run-comparison-design.md) — Defined Run Comparison behavior (stage K)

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
- [architecture-decisions.md](./architecture-decisions.md)
- [component-architecture.md](./component-architecture.md)

### Governing Standards

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

---

## 12. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/04-architecture/data-flow-and-processing-architecture.md` covering metadata, data flow overview, stages A–L, Mermaid end-to-end data flow diagram, boundary-specific data flow, lineage and provenance, failure and exception paths, integrity guardrails, traceability, dependencies/assumptions/open questions, references, and change history. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: pointed the stage K and §7 reprocessing statements at the defined Run Comparison operation, and separated the identity structure (defined) from the identity component list (open under `OQ-004`). No Open Question resolved and no status changed. |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Refined raw source preservation before validation and invalid/rejected-record traceability, qualified boundary outcomes for financial classification, separated `OQ-004` matching criteria from `OQ-022` timing classification, aligned `OQ-023` narrative with the register classification, and aligned Persistence supporting direction. No identifiers or statuses changed. |
| `2026-12-28` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model in stage H and its separate-dimensions table: each disposition records `engine_evaluated` or `caller_declared`, and a declared outcome is never an evaluated result. No stage, guardrail, Open Question, or status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
| `2026-12-31` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the Phase 8.13 implemented workflow order, explicit stage recording, and read-only result retrieval. No stage definition, Open Question, or approval status changed. |
| `2026-12-31` | `Draft / Pending Review` | Project Owner | Formal approval of Phase 8.13 and `ADR-013`. No new interface, comparison-behavior change, or Open Question resolution is approved. |
