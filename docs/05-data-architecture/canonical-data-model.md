# MIZAN — Canonical Data Model

## 1. Purpose and Scope

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Canonical Data Model |
| **Document Path** | `docs/05-data-architecture/canonical-data-model.md` |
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
| **Related Documents** | [data-architecture-overview.md](./data-architecture-overview.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [domain-glossary.md](../02-domain/domain-glossary.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md); [business-requirements.md](../01-business/business-requirements.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Documentation / Coding Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, database schema, API contract, physical data store, or measured result exists at the time of this draft. This document defines a **conceptual canonical data model**, not a PostgreSQL implementation specification.

### 1.2 What the Canonical Model Is Responsible For

The canonical data model defines how data from independent source systems is represented consistently inside MIZAN while preserving original source meaning, identifiers, financial lifecycle distinctions, and provenance. It is responsible for:

- Naming the conceptual entities in the source data, MIZAN processing, and investigation groups.
- Describing the purpose, conceptual attributes, identifiers, amounts, lifecycle distinctions, dates, and relationships of each source domain entity.
- Describing the conceptual purpose and relationships of MIZAN processing entities.
- Preserving the difference between financial lifecycle amounts instead of flattening them into one generic amount concept.
- Recording supported relationship cardinalities and preserving the existing settlement-to-bank cardinality wording conflict.
- Separating source-provided financial facts from MIZAN-derived assessments.
- Defining conceptual handling for missing, unavailable, invalid, and rejected data.
- Recording model invariants and the Open Questions that keep parts of the model provisional.

### 1.3 Relationship to the Domain Model and Data Architecture Overview

| Source Document | Relationship to This Document |
| :--- | :--- |
| [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) | Defines the conceptual reconciliation domain, entities, cardinalities, and domain invariants. This document translates that model into a consistent canonical representation of source data and processing entities. It does not duplicate or contradict the domain model. |
| [domain-glossary.md](../02-domain/domain-glossary.md) | Defines the shared reconciliation vocabulary and lifecycle distinctions. Terminology here follows that working draft. |
| [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) and [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) | Define matching semantics and discrepancy/exception classification. This document uses them for the conceptual meaning of comparison units, match groups, candidate sets, outcomes, and investigation entities. |
| [data-architecture-overview.md](./data-architecture-overview.md) | Defines the conceptual data layers, core data domains, lifecycle, intended persistence role, lineage needs, and integrity requirements at the architecture level. This document details the canonical entity model inside those layers and domains. |
| [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) | Defines conceptual processing stages A–L, the three boundaries, and flow guardrails. This document stays consistent with those stages and does not redefine them. |
| Business and Product documentation | Provide the approved Business baseline and the pending-review Product baseline. This document assumes no additional product decisions beyond documented sources. |

`[Verified Fact]` The Business and Domain sources are treated as the primary baseline. The Product documents are used as documented drafts and are not assumed to be formally approved.

### 1.4 Conceptual Entities versus Physical Database Tables

`[Project Decision]` This document is a conceptual data model. It is the bridge between the conceptual Domain Model and a future physical database design.

- A **conceptual entity** is a business or data concept with a purpose and defined relationships. Examples are `Order`, `Settlement Batch`, `Comparison Unit`, and `Evidence Packet`.
- A **physical database table** is a storage structure with columns, SQL data types, keys, constraints, and indexes. Physical tables are not defined here.
- `[Assumption]` One conceptual entity may later become one table, several tables, a part of a table, or a derived view. Several conceptual entities may share one table. This document does not decide that mapping.
- `[Out of Scope]` Physical tables, columns, SQL types, primary or foreign keys, indexes, constraints, partitioning, migrations, and database schemas.

### 1.5 Scope

**In Scope:**

- Conceptual source data entities for Orders, Payment Transactions, Gateway Settlement Data, and Bank Transactions.
- Conceptual MIZAN processing entities: Source File, Source Record, Validation Result, Canonical Record, Reconciliation Run, Comparison Unit, Match Group, Candidate Set, and Boundary Outcome.
- Conceptual investigation entities: Financial Discrepancy Condition, Technical Exception, Evidence Packet, Evidence Reference, and Investigation Context within documented scope.
- Financial lifecycle amount representation.
- Conceptual relationships and cardinalities, including the preserved settlement-to-bank cardinality wording conflict.
- Identifiers and references, missing and unavailable data, source facts versus MIZAN-derived data, model invariants, and related Open Questions.

**Out of Scope:**

- `[Out of Scope]` Physical database implementation (tables, columns, SQL types, indexes, migrations, constraints, schemas).
- `[Out of Scope]` Detailed lineage mechanisms, provenance structures, and traceability rules (planned for `data-lineage-and-provenance.md`).
- `[Out of Scope]` Matching algorithms, scoring, numerical thresholds, tolerance values, timing windows, candidate criteria, and ambiguity criteria (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Gateway fee rates, fee types, VAT treatment, adjustment types, settlement schedules, cutoffs, and reserve rules (`CN-08`, `OQ-014`).
- `[Out of Scope]` API contracts, CLI commands, UI screens, and interaction design (`OQ-006`).
- `[Out of Scope]` New business rules, product requirements, architecture decisions, source field definitions, or vendor behavior.
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any identifier or Open Question.

`[Verified Fact]` Current scope is synthetic financial data supplied through CSV files (`PD-08`, `CN-03`, `ASM-002`), currency `EGP` only, and Online Card Payments through a Payment Gateway only (`PD-06`, `PD-07`, `CN-01`, `CN-02`).

### 1.6 Path and Naming Note

`[Verified Fact]` [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. This document is at `docs/05-data-architecture/canonical-data-model.md`. The earlier reference to a planned `05-technical-design` directory is legacy and does not describe the current tree; no new global Open Question ID is assigned.

---

## 2. Canonical Modeling Principles

The principles below translate the existing business, domain, and architecture baseline into canonical modeling rules. They do not introduce new requirements or matching criteria.

| # | Principle | Meaning for the Canonical Model | Status / Source |
| :---: | :--- | :--- | :--- |
| 1 | **Source-faithful representation** | Canonical records represent the supplied source records with their original meaning, amount concepts, statuses, event types, and dates. Values are not repaired, substituted, or normalized into a different financial meaning. | `[Verified Fact]` `BR-002`, `BR-020`; `PR-003`–`PR-005`, `PR-008`–`PR-014` |
| 2 | **Preservation of original source evidence** | Raw source records and original values remain preserved before or independently of validation and canonical representation. Canonical records are a derived representation and never replace or overwrite source evidence. | `[Project Decision]` `PD-11`; `[Verified Fact]` `BR-002`, `BR-020`, `PR-003`–`PR-005`; `ADR-009` proposed |
| 3 | **Explicit source-specific identifiers and references** | Source-provided identifiers and references are kept on the represented record where the source provides them. Their meaning and availability depend on the source export. | `[Verified Fact]` `BR-002`, `PR-015`; `ASM-013` |
| 4 | **No assumed universal identifier across systems** | The OMS, Payment Gateway, Settlement Reports, and Bank are independent systems. No common key, shared key format, or one-to-one mapping between an event and a unique gateway identifier is assumed. | `[Assumption]` `ASM-013`; `[Verified Fact]` `BR-002`, `PR-015`; `reconciliation-domain-model.md` §5.2, §9 |
| 5 | **Separation of source facts from MIZAN-derived assessments** | Supplied source values are source facts. Canonical representations, comparison units, candidate sets, matching assessments, boundary outcomes, classifications, and evidence packets are MIZAN-derived. Derived assessments are never presented as source facts. | `[Verified Fact]` `PD-11`; `BR-002`, `BR-017`; `PR-008`, `PR-052`; `data-architecture-overview.md` §10 |
| 6 | **Explicit handling of unavailable fields** | A field the source does not provide, or provides incompletely, is marked unavailable with its source reference. It is not invented, guessed, or silently treated as empty or clean. | `[Verified Fact]` `BR-002`, `BR-022`; `PR-012`, `PR-014`, `PR-015`, `PR-049`; `reconciliation-domain-model.md` §9 |
| 7 | **Financial lifecycle distinctions** | Order, Payment Attempt, Authorization, Capture, Refund, Settlement Batch components, Net Payout, and Bank Credit remain distinct concepts and amount meanings. They are not flattened into one generic payment or amount entity. | `[General Domain Principle]`; `[Verified Fact]` `BR-003`–`BR-009`; `PR-008`–`PR-014`; `reconciliation-domain-model.md` §6.2–§6.3, §9 |
| 8 | **Decimal-based financial representation** | `[Project Decision]` Financial amounts use decimal-based representation as an implementation requirement, not binary floating-point representation. Amounts are `EGP` only. Exact precision, scale, rounding rules, and storage types are deferred to technical design. | `[Project Decision]` Project Owner requirement; `PD-06`, `CN-02`; `data-architecture-overview.md` §3, §9 |
| 9 | **Provenance preservation** | Each canonical record retains its link to the preserved source record, source file/snapshot reference, source location, and validation context. Provenance remains with the data through comparison, outcomes, and evidence. | `[Verified Fact]` `BR-002`, `BR-017`; `PR-016`, `PR-048`; `ADR-009` proposed |
| 10 | **Conservative handling of ambiguity** | Candidate sets are preserved as data. An `Ambiguous Candidate` is never converted to a confirmed relationship, and a Match Group represents only a confirmed relationship composition. | `[Project Decision]` `PD-10`, `CN-07`; `[Verified Fact]` `BR-013`; `PR-031`, `PR-032`; `ADR-005` recorded |

---

## 3. Canonical Model Overview

`[Assumption]` The entity names in this document are conceptual. They are not approved physical tables, schemas, modules, or code classes. Section 5 defines which are source entities, MIZAN processing entities, and investigation entities.

### 3.1 Conceptual Entity Groups

| Group | Conceptual Entities | Nature |
| :--- | :--- | :--- |
| **Source Data Entities** | Order; Payment Attempt; Authorization; Capture; Refund, where supplied and in scope; Gateway Transaction / Gateway Transaction Reference; Settlement Batch; Settlement Line, where supplied; Bank Transaction; Bank Credit | Concepts supplied by the source systems. Their values are source facts. |
| **MIZAN Processing Entities** | Input Snapshot; Source File; Source Record; Validation Result; Canonical Record; Reconciliation Run; Comparison Unit; Match Group; Candidate Set; Boundary Outcome | Concepts created by MIZAN to preserve, validate, represent, and evaluate source data. They are derived from source evidence and run context. |
| **Investigation Entities** | Financial Discrepancy Condition; Technical Exception; Evidence Packet; Evidence Reference; Investigation Context, only within documented scope | MIZAN-derived assessment and evidence concepts used to support human investigation. |

`[Verified Fact]` `Payment` is the umbrella payment-domain concept and workflow stage. It is not assumed to be a separate implementation entity and must not be flattened into a single paid flag (`ASM-008`; `reconciliation-domain-model.md` §6.2). `Gateway Settlement` is the settlement process and stage; `Settlement Batch` is one batch produced by that process.

`[Verified Fact]` Not every conceptual entity must become a separate physical table. Physical design is deferred (§1.4, §11).

### 3.2 Conceptual Group Diagram

`[Assumption]` This diagram shows entity groups and main conceptual relationships. It does not define storage, schema, cardinality, or processing order across boundaries (`ASM-014`).

```mermaid
flowchart LR
    subgraph SRC["Source Data Entities - supplied source facts, read-only"]
        ORD["Order"]
        PMT["Payment Attempt / Authorization / Capture / Refund"]
        GWT["Gateway Transaction / Gateway Transaction Reference"]
        SB["Settlement Batch"]
        SL["Settlement Line - where supplied"]
        BT["Bank Transaction"]
        BC["Bank Credit"]
    end

    subgraph PRC["MIZAN Processing Entities - derived"]
        SF["Source File"]
        SR["Source Record"]
        VR["Validation Result"]
        CR["Canonical Record"]
        RUN["Reconciliation Run"]
        CU["Comparison Unit"]
        MG["Match Group"]
        CS["Candidate Set"]
        BO["Boundary Outcome"]
    end

    subgraph INV["Investigation Entities - derived"]
        FDC["Financial Discrepancy Condition"]
        TEX["Technical Exception"]
        EP["Evidence Packet"]
        ER["Evidence Reference"]
        IC["Investigation Context - documented scope only"]
    end

    SF --> SR
    SR --> VR
    VR -->|"valid records only"| CR
    SRC -.->|"valid supplied records represented by"| CR
    CR --> CU
    CU --> BO
    RUN -.->|"run context attached to outcomes"| BO
    BO -->|"when Confirmed Match"| MG
    BO -->|"when Ambiguous Candidate"| CS
    BO -->|"every recorded outcome"| EP
    EP --> ER
    FDC --> EP
    TEX --> EP
    IC -.->|"human review context, where retained"| EP
```

### 3.3 Group Boundaries

- `[Verified Fact]` Source entities remain authoritative in their source systems. MIZAN holds preserved representations and assessments, not replacement source records (`PD-11`, `ASM-013`).
- `[Verified Fact]` Gateway Settlement Data is produced by the Payment Gateway and is not an independent source system (`ASM-013`).
- `[Verified Fact]` Processing entities and investigation entities are MIZAN-derived and must not be presented as source financial facts (`PD-11`, `BR-002`, `PR-052`).

---

## 4. Source Data Entities

`[Assumption]` The attributes below are conceptual modeling attributes derived from the Business, Domain, and Product baseline. Exact source export structures, field names, field formats, and dataset shapes remain unresolved (`OQ-003`, `OQ-005`). An attribute marked `[Proposed modeling concept]` is a conceptual way to represent a documented concept; it is not a confirmed source field. Where the source export does not provide a concept, it must remain marked unavailable.

### 4.1 Orders

**Entity purpose:** The Order is the Stage 1 (`Orders`) commercial purchase record created in the Order Management System (OMS). It establishes what was ordered and the expected `EGP` value. It does not confirm payment capture, settlement, or bank receipt.

| Conceptual Attribute | Meaning | Status / Basis |
| :--- | :--- | :--- |
| Supplied order identifier(s) / reference(s) | Source-provided identifier or reference for the order where the export provides it. | `[Verified Fact]` `PR-008`, `PR-015`; `[Proposed modeling concept]` attribute name |
| Order amount (`EGP`) | The expected commercial `EGP` total of the order (merchandise and applicable shipping less discounts per the glossary), as supplied by the source. | `[Verified Fact]` `BR-005`, `PR-008`; `[Assumption]` order composition details in `domain-glossary.md` |
| Order status | The order status supplied by the OMS. Status vocabulary is source-dependent. | `[Verified Fact]` `PR-008`; `[Open Question]` status meanings and mappings (`OQ-003`, `OQ-010`, `OQ-024`) |
| Order timestamps | Relevant order timestamps supplied by the source, including the order creation/confirmation context where available. | `[Verified Fact]` `PR-008`, `BR-011`; `[Assumption]` scenario order lifecycle contexts in `ASM-007`; `[Proposed modeling concept]` specific timestamp attribute names |
| Ordered item, quantity, discount, and shipping context | Commercial detail described for Orders in the working glossary. It is not used to invent reconciliation rules. | `[Assumption]` `domain-glossary.md` Order definition (working draft); `[Open Question]` source availability (`OQ-003`, `OQ-005`) |
| Eligibility milestone / confirmation-capture sequence context | Whether an order is eligible for reconciliation and the sequence between order confirmation and capture. | `[Open Question]` `OQ-010`, `OQ-024`; not resolved in the model |

- **Source-provided identifiers and references:** order identifier(s)/reference(s) where supplied. Bank statements generally do not contain individual Order IDs (`BP-008`, `BR-009`).
- **Financial amount concepts:** order amount / order value in `EGP` only. It is not captured amount, settled amount, net payout, or banked amount.
- **Status and lifecycle distinctions:** order status as supplied. The baseline scenario includes order creation, confirmation, cancellation, fulfillment, and delivery contexts with non-linear variations (`ASM-007`). The exact eligibility milestone remains unresolved (`OQ-010`). Order confirmation versus capture sequence remains unresolved (`OQ-024`).
- **Relevant dates and timestamps:** supplied order timestamps. `Order Created At` is distinct from `Payment Captured At`, `Settlement Date`, `Bank Posting Date`, and `Data Ingestion Time` (`BR-011`).
- **Relationships:** one Order may have zero, one, or multiple Payment Attempts (`1:N`) and may have one or more Captures (`1:1` or `1:N` where applicable) (`ASM-007`, `ASM-008`, `BR-005`).
- **Must remain unavailable when not supplied:** any order field absent from the export, including an absent eligibility or status field, is marked unavailable. No value is inferred from other source systems.

### 4.2 Payment Transactions

`[Verified Fact]` Payment activity is represented through distinct concepts—Payment Attempt, Authorization, Capture, Refund, and Gateway Transaction records/references—where the supplied source provides them (`PR-009`–`PR-011`; `ASM-008`). Authorization is not Capture, an attempt is not captured money, and payment activity is not flattened into a single paid flag.

**Entity purposes:**

| Entity | Conceptual Purpose | Primary Basis |
| :--- | :--- | :--- |
| **Payment Attempt** | One individual customer effort to pay for an Order through the payment gateway. It may fail, be declined, time out, be abandoned, or be retried. | `ASM-008`, `BR-004`; `PR-009` |
| **Authorization** | Card-issuer approval to reserve/approve the requested card amount for a payment attempt. It may expire, be voided, or never be captured. | `ASM-008`, `BR-003`; `PR-009` |
| **Capture** | Gateway confirmation of an authorized amount—full or partial—to be collected. It does not prove settlement or bank receipt. | `ASM-008`, `BR-005`, `BR-006`; `PR-009`, `PR-010` |
| **Refund** | Reversal returning previously captured funds—full or partial—to the customer's card. MIZAN never issues refunds. | `BR-007`, `PD-11`; `PR-011`; `[Open Question]` scope `OQ-012` |
| **Gateway Transaction / Gateway Transaction Reference** | A gateway-originated source record or reference through which payment activity or an outcome is evidenced, as provided by the gateway export. | `ASM-008`, `ASM-013`; `[Open Question]` identifier semantics `OQ-003` |

**Conceptual attributes shared across payment entities:**

| Conceptual Attribute | Meaning | Status / Basis |
| :--- | :--- | :--- |
| Event or record type | The supplied type of payment event or record (attempt, authorization, capture, refund, or gateway transaction record). | `[Verified Fact]` `PR-009`; `[Open Question]` exact source labels (`OQ-003`) |
| Source identifier(s) / reference(s) | Source-provided identifier or reference where available, such as distinct gateway transaction identifiers where the source provides them. | `[Verified Fact]` `BR-004`, `PR-015`; `[Open Question]` semantics and availability (`ASM-013`, `OQ-003`) |
| Amount (`EGP`) | The `EGP` amount associated with the event or record, with its financial meaning preserved. | `[Verified Fact]` `PR-009`–`PR-011`; `[Assumption]` per-event amount availability depends on source export |
| Source account/order reference context | Any reference to an order or related payment record supplied by the source. | `[Verified Fact]` `BR-002`, `PR-015`; unavailable references are marked |
| Status | The source-supplied status of the event or record. Status meanings are source-dependent. | `[Verified Fact]` `PR-009`; `[Open Question]` status mappings (`OQ-003`, `OQ-024`) |
| Relevant timestamps | Timestamps supplied for the event or record, including the capture timestamp where supplied (`Payment Captured At`). | `[Verified Fact]` `BR-011`, `PR-009`; `[Proposed modeling concept]` attribute names |
| Original capture/order link context (Refund) | Linking evidence from a Refund to its original capture or order where available. | `[Verified Fact]` `BR-007`; insufficient evidence stays unmatched/ambiguous |

- **Source-provided identifiers and references:** gateway transaction identifiers and per-event references where available. No one-to-one mapping between an event/status and a unique Gateway Transaction identifier is assumed (`ASM-013`; `reconciliation-domain-model.md` §6.2).
- **Financial amount concepts:** attempt amount where supplied, authorized amount, captured amount (full or partial), and refunded amount (full or partial). Each keeps its own meaning (§6).
- **Status and lifecycle distinctions:** Authorization does not prove Capture (`BR-003`). Capture does not prove settlement or bank receipt (`BR-006`). Refund is a customer-funds reversal event; a Refund Deduction is its settlement-batch representation (§4.3). Payment Attempt versus Authorization versus Capture versus Refund is preserved.
- **Relevant dates and timestamps:** supplied payment event timestamps, including capture time where available. Authorization timing relative to order confirmation and capture is unresolved (`OQ-024`).
- **Relationships:** one Order may have multiple Payment Attempts (`1:N`); one Order may have one or more Captures (`1:1` or `1:N`). Payment Attempt → Authorization outcome representation is unspecified/source-dependent. Gateway activity → Gateway Transaction record mapping is unspecified/source-dependent (`ASM-008`, `ASM-013`).
- **Must remain unavailable when not supplied:** absent attempt, authorization, capture, refund, or gateway reference fields are marked unavailable. No payment event is created from another source system; no refund is inferred from an unexplained settlement deduction (`PR-011`).

### 4.3 Gateway Settlement Data

**Entity purposes:**

| Entity | Conceptual Purpose | Primary Basis |
| :--- | :--- | :--- |
| **Settlement Batch** | A grouping and summary produced by the gateway settlement process for a payout cycle, with a batch identifier where provided and summary totals. | `ASM-009`, `PR-012`; `reconciliation-domain-model.md` §6.3.1 |
| **Settlement Line** | A conceptual itemized component of a settlement batch or report where the source provides line-level detail, such as a captured-payment, refund deduction, fee, or adjustment component. | `ASM-009`, `PR-012`, `PR-013`; `[Open Question]` line detail availability (`OQ-003`, `OQ-012`, `OQ-014`) |

**Conceptual attributes:**

| Conceptual Attribute | Meaning | Status / Basis |
| :--- | :--- | :--- |
| Settlement Batch identifier where provided | The batch identifier supplied by the gateway export. | `[Verified Fact]` `PR-012`; `[Open Question]` availability and format (`OQ-003`) |
| Settlement Date | The business date assigned by the gateway when a settlement batch is finalized or its payout is initiated, where supplied. | `[Verified Fact]` `BR-011`, `PR-012`; `domain-glossary.md` |
| Gross Amount (`EGP`) | The sum of positive captured transaction amounts included in the batch before deductions. | `[Verified Fact]` `BR-008`, `PR-012` |
| Net Payout (`EGP`) | The gateway-calculated payout after applying documented refund deductions, gateway fees, and adjustments. | `[Verified Fact]` `BR-008`, `PR-012` |
| Documented components | Documented Gateway Fee, Refund Deduction, and Adjustment entries where present in the source report. They are variance-explanation evidence, not automatic discrepancy categories. | `[Verified Fact]` `BR-007`, `BR-008`, `PR-013`; `CN-08`; `[Open Question]` fee and adjustment scope (`OQ-012`, `OQ-014`) |
| Settlement Line detail | Itemized constituent components where the source provides them, with the component type, amount, and available references. | `[Verified Fact]` `PR-012`, `PR-013`; `[Open Question]` availability (`OQ-003`, `OQ-011`, `OQ-014`) |
| Batch reference context | Any reference supplied on the settlement report that could support linkage. | `[Verified Fact]` `PR-015`; `[Open Question]` source structure (`OQ-003`) |

- **Source-provided identifiers and references:** Settlement Batch identifier where provided; line-level or component references where provided. Bank narratives may omit or truncate the gateway batch reference (`BP-008`, `BR-009`).
- **Financial amount concepts:** Gross Amount, documented deductions/components (Gateway Fee, Refund Deduction, Adjustment where present and in scope), and Net Payout. These values stay separate from each other and from Order value and Bank Credit amount.
- **Status and lifecycle distinctions:** a Settlement Batch is not a Bank Transaction and not proof of bank receipt. A Refund Deduction is the settlement-batch deduction; a Refund is the underlying payment-domain event and may appear in a later batch (`BR-007`). An Adjustment is not automatically an error, loss, or fee; its approved types remain unresolved (`OQ-012`).
- **Relevant dates and timestamps:** Settlement Date where supplied. It is distinct from capture time, Bank Posting Date, and data ingestion time (`BR-011`).
- **Relationships:** one Settlement Batch may aggregate many captures, refunds, and documented deductions (`N:1` from payment/refund components to batch). One Settlement Batch may contain multiple Settlement Lines (`1:N`) where line-level detail is provided. Settlement Batch → Bank Credit mapping includes `1:1`, `1:N`, and `N:1` with the preserved wording conflict (§7.2).
- **Must remain unavailable when not supplied:** absent Settlement Line detail, absent fee/adjustment component values, absent batch identifiers, and absent references are marked unavailable. Missing line detail is not invented; undocumented fees, refunds, or adjustments are never created to explain a gross-to-net difference (`BR-008`, `PR-012`, `PR-013`).

### 4.4 Bank Transactions

**Entity purposes:**

| Entity | Conceptual Purpose | Primary Basis |
| :--- | :--- | :--- |
| **Bank Transaction** | A bank-originated statement record representing a line item posted to Northstar's corporate `EGP` statement. It includes amount and currency, account context, applicable bank-provided date field(s), and a bank-generated reference or narrative where supplied. | `PR-014`, `BR-009`; `ASM-013` |
| **Bank Credit** | The incoming-funds subset of Bank Transactions relevant to gateway settlement payouts. It is evidence of bank-recorded receipt, not proof that underlying orders or captures are valid. | `BR-009`, `BR-010`; `PR-014` |

**Conceptual attributes:**

| Conceptual Attribute | Meaning | Status / Basis |
| :--- | :--- | :--- |
| Amount and currency | The posted `EGP` amount and currency context supplied by the bank statement. | `[Verified Fact]` `PR-014`; `PD-06` |
| Account context | The bank account context supplied for the statement record. | `[Verified Fact]` `PR-014`; `[Open Question]` number of accounts (`OQ-011`) |
| Bank Posting Date | The date the bank records/posts the transaction to the statement. It is distinct from Settlement Date. | `[Verified Fact]` `BR-011`, `PR-014`; `domain-glossary.md` |
| Optional Value Date | A distinct, optional bank-provided date field where a source export separately provides it. It is not interchangeable with Bank Posting Date, and its bank-specific semantics are not defined here. | `[Assumption]` `reconciliation-domain-model.md` §6.3.2, §8.6; `[Open Question]` availability (`OQ-003`, `OQ-014`) |
| Bank-generated reference or narrative | A bank-provided reference or narrative where supplied. It may be missing, generic, truncated, or formatted differently from gateway references. | `[Verified Fact]` `BR-009`, `PR-014`, `PR-026`; `BP-008`; `ASM-013` |
| Transaction direction / type context | Context indicating incoming funds versus other statement lines such as debits or bank charges where the source provides it. | `[General Domain Principle]` `reconciliation-domain-model.md` §6.3.2; `PR-014`; `[Open Question]` source labels (`OQ-003`) |

- **Source-provided identifiers and references:** bank-provided identifier or reference where available. No universal unique bank identifier is assumed (`ASM-013`, `BP-008`). Bank narratives generally do not contain individual Order IDs and may omit the settlement batch reference.
- **Financial amount concepts:** the posted `EGP` Bank Credit amount. In clean cases it may equal the Net Payout, but bank charges, combined transfers, or split transfers can create differences. A missing Bank Credit is not automatically financial loss (`BR-009`, `BR-014`).
- **Status and lifecycle distinctions:** a Bank Transaction is authoritative bank-recorded cash movement. A Bank Credit is the incoming-funds subset representing funds received in the corporate account. A Bank Transaction may also be a debit or bank charge and not a Bank Credit.
- **Relevant dates and timestamps:** Bank Posting Date, optional distinct Value Date where supplied, and data ingestion time where recorded. Settlement Date, Bank Posting Date, and ingestion time stay distinct (`BR-011`).
- **Relationships:** Bank Transaction → Bank Credit is a subset relationship, `1:1` when the Bank Transaction is an incoming credit. Bank Credit ↔ Settlement Batch mapping includes `1:1` typical, `1:N` split, and `N:1` grouped possibilities (§7.2).
- **Must remain unavailable when not supplied:** missing, generic, or truncated narratives and unavailable reference fields are recorded as supplied and marked as unavailable or limited evidence. No bank narrative or reference is fabricated, and missing evidence is not treated as proof of no relationship or of loss (`PR-014`, `PR-026`, `BR-009`).

---

## 5. MIZAN Processing Entities

`[Assumption]` The processing entities below are conceptual MIZAN constructs. They are not approved physical tables or classes. They map to the conceptual layers and stages in [data-architecture-overview.md](./data-architecture-overview.md) §4, §6 and [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §3.

### 5.1 Source File and Source Record

- **Source File:** One supplied synthetic CSV file for a source category (Orders, Payments, Gateway Settlements, or Bank Transactions), associated with a source category and a file/snapshot reference. A file is preserved with its supplied context before or independently of validation, including when it cannot be read. A supplied file that cannot be read or does not match expected structure produces an explicit file-level validation failure and is not treated as an empty valid file (`PR-001`, `PR-002`). A Source File may contain zero, one, or many Source Records. A file that cannot be read may have zero Source Records.
- **Source Record:** One record actually extracted from a supplied source file, with its original values, source location, and reference to the file/snapshot. Source Records include records later found valid, invalid, or rejected. They are preserved before or independently of validation outcomes (`PR-003`–`PR-005`; `BR-002`, `BR-020`). Where extraction is impossible, no Source Record is claimed and no record is fabricated; the original file and its available submission context remain preserved, and the failure is recorded explicitly.
- **Terminology note:** `[Verified Fact]` **Source Record** in this document is the same concept that the ingestion model and the physical design call **Raw Source Record** (`raw_source_record`). One record extracted from one supplied file, preserved with its original values before validation. Two names, one concept; no second entity is implied.
- **Relationships:** One Source File may contain zero, one, or many Source Records, depending on what can actually be extracted. Each Source Record belongs to one Source File and represents an actually extracted record. A Source Record does not reference a Canonical Record; instead, a Canonical Record references its valid Source Record.

### 5.2 Input Snapshot

- **Purpose:** One declared, fixed set of supplied source files that a run processes as a single unit. The Input Snapshot is the boundary of reproducibility: it states exactly which evidence a run was given, so a later run can be given the same evidence (`PR-056`, `PR-057`; `BR-018`; `ADR-010` proposed).
- **Identity:** Snapshot identity is MIZAN-derived and allocated when the snapshot is declared. It is stable for the life of the snapshot and is never reused. It is an internal identity, not a source identifier and not a cross-run outcome identity.
- **Conceptual content:** snapshot identity; declaration time; the declared member Source Files, each with its source category and ordinal position in the snapshot; optional supplied period context, recorded as supplied; submission context where available; and explicit completeness observations about what was supplied, never a claim that the supply was complete (`BR-016`, `BR-022`; `OQ-021`, `OQ-023`).
- **Relationship to Source Files:** One Input Snapshot contains zero, one, or many Source Files. Each Source File belongs to exactly one Input Snapshot when the snapshot is declared. A file cannot be added to, removed from, or replaced within a declared snapshot; adding or changing a file requires a new snapshot (`PR-056`, `PR-059`). A file supplied but unreadable is still a member of the snapshot and is preserved with an explicit file-level failure (`PR-002`).
- **Relationship to Source Records:** Source Records are extracted from member Source Files, so every Source Record reaches its Input Snapshot through exactly one Source File. A snapshot with an unreadable file therefore contains that file and zero Source Records from it. No Source Record exists outside a snapshot.
- **Relationship to Reconciliation Runs:** One Reconciliation Run references exactly one Input Snapshot. Multiple runs may reference the same snapshot; a run never mixes two snapshots (`PR-056`). The snapshot reference is part of every outcome's run context (`PR-051`, `PR-062`).
- **Role in repeatable processing:** Repeatable processing means executing again against the same declared snapshot and rule/configuration version. The snapshot supplies unchanged evidence; the rule/configuration version supplies unchanged interpretation. Neither is edited in place, so a difference between runs is a property of execution, not of hidden input change (`PR-057`, `PR-058`; `BR-018`).
- **Role in Run Comparison:** Snapshot identity is a comparability input. Two runs on the same snapshot and rule version can be compared under the `Identical Condition`; two runs on different snapshots can still be compared, but the difference is labelled `Different Declared Condition` and is not a reprocessing inconsistency (`PR-060`, `PR-061`, `PR-068`; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1).
- **Lifecycle and immutability:** Declaration, then use by one or more runs. After declaration the snapshot is insert-once and immutable: its membership, member ordinals, and recorded period context are never updated, repaired, or deleted by MIZAN. A new input set is a new snapshot. Retention duration is not defined here (`OQ-025`); immutability is a design requirement, not a retention policy. Source-evidence immutability and snapshot immutability are separate requirements that reinforce each other (`PD-11`; `BR-002`, `BR-020`).
- **Guardrails:** A snapshot is not a data-quality certificate: it does not prove the supplied data is complete, valid, or sufficient (`BR-022`, `PR-050`). Registering files in a snapshot never implies validation success (`PR-002`, `PR-044`). A snapshot is not a source record and is not a financial event.

`[Assumption]` The snapshot is the unit of declared input, rather than the period or the run. Reason: a period can be re-declared, and a run is an execution, not an input set. `PR-056` requires exactly one snapshot per run, which this structure satisfies directly.

### 5.3 Validation Result

- **Purpose:** Records the outcome of evaluating a preserved Source File or Source Record: pass or fail, reason, source location, and reference to the preserved source evidence. Validation results also record completeness observations and technical input conditions separately from financial outcomes.
- **Conceptual content:** validation level (file or record), outcome, reason, source location, reference to the preserved source record and file/snapshot reference. A Validation Result is not a boundary disposition and is not a financial discrepancy (`BR-015`, `BR-021`; `PR-002`–`PR-004`, `PR-044`).
- **Relationships:** A Validation Result evaluates one Source File or one Source Record. A Source Record may have a validation outcome and remain preserved whether valid or invalid. Only valid preserved records proceed to Canonical Records. Invalid or rejected records remain traceable through their Validation Result, original values, file/snapshot reference, and source location.

### 5.4 Canonical Record

- **Purpose:** A derived, source-faithful representation of a valid preserved Source Record across the four stages. It preserves source-specific meaning, identifiers/references, lifecycle distinctions, and provenance, and marks absent fields as unavailable (`PR-008`–`PR-016`).
- **Conceptual content:** represented entity type (Order, Payment Attempt, Authorization, Capture, Refund, Gateway Transaction, Settlement Batch, Settlement Line, Bank Transaction, or Bank Credit where supplied), supplied identifiers/references, `EGP` amount concepts, status/lifecycle context, supplied dates/timestamps, provenance reference to the preserved Source Record and its Source File, and explicit unavailable-field markers where applicable.
- **Guardrails:** A Canonical Record never replaces source evidence, never repairs a source value, and never creates a universal cross-system identifier or an unsupported link (`PR-005`, `PR-015`, `PR-048`; `BR-002`).
- **Relationships:** `[Assumption]` Each Canonical Record derives from one valid preserved Source Record. Invalid or rejected Source Records have no Canonical Record. A Canonical Record may participate in zero, one, or multiple Comparison Units, because one source record may participate in zero, one, or multiple boundary-level evaluations without contradiction (`BR-001`; `reconciliation-domain-model.md` §6.4.1; `domain-glossary.md` Comparison Unit).

### 5.5 Reconciliation Run

- **Purpose:** One execution of MIZAN against one declared input snapshot, one period context where supplied, and one rule/configuration version, with a unique run identity (`PR-056`; `BR-018`; `ADR-010` proposed).
- **Conceptual content:** run identity, input snapshot reference, period context where supplied, rule/configuration version, declared scope, outcome context, and run history context. Exact run states and status vocabulary are not defined here (`PR-062`).
- **Relationships:** One Reconciliation Run produces the stage-level processing outcomes, Comparison Units, Boundary Outcomes, Candidate Sets, Match Groups, discrepancy and technical conditions, and Evidence Packets produced in its declared scope. Run context is attached to each outcome and evidence packet (`PR-051`).
- **Guardrails:** A run is distinct from its Boundary Outcomes and from run status. Run status must not change, mask, or replace a boundary disposition (`PR-062`; `BR-001`). Prior runs are preserved and not overwritten (`PR-058`). Repeatability does not prove correctness (`BR-022`).

### 5.6 Comparison Unit

- **Purpose:** The item evaluated at one declared adjacent boundary. It is not necessarily a single source record; it can be a composed relationship with provenance, such as an order-to-capture unit or a settlement-payout-to-bank-credit unit under `1:1`, `1:N`, or `N:1` composition (`PR-016`, `PR-017`–`PR-019`, `PR-023`; `BR-023`).
- **Conceptual content:** boundary context, constituent Canonical Record references and their composition, provenance, eligibility basis including a declared provisional rule where no approved rule exists (`PR-020`), and run/rule context.
- **Relationships:** A Comparison Unit is composed from one or more Canonical Records. One Canonical Record may participate in more than one Comparison Unit. Each eligible Comparison Unit at a declared boundary receives exactly one Boundary Outcome disposition.
- **Guardrails:** Exact comparison-unit definitions remain unresolved (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`). Raw record counts from different stages are not treated as equivalent denominators (`BR-023`).

### 5.7 Match Group

- **Purpose:** Preserves the composition of a confirmed multi-record relationship at a boundary, showing which source record(s) correspond to which counterpart(s) under `1:1`, `1:N`, or `N:1` where supported by evidence (`BR-010`, `BR-023`; `reconciliation-domain-model.md` §6.4.3).
- **Relationships:** A Match Group is associated with a `Confirmed Match` Boundary Outcome (`1:1` conceptually). It refers to the constituent Comparison Unit elements and Canonical Records, with their provenance. It is not the candidate set of an `Ambiguous Candidate`.
- **Guardrail:** A Match Group is a confirmed relationship composition at the evaluated boundary only. It does not prove bank receipt, financial correctness beyond that boundary, or that other boundaries are correct (`PR-035`, `PR-050`; `BR-001`, `BR-022`).

### 5.8 Candidate Set

- **Purpose:** Preserves two or more plausible candidate counterparts that satisfy declared candidate criteria when available evidence does not disambiguate them. The Candidate Set and its supporting evidence are kept for human review (`PR-031`; `BR-013`; `CN-07`).
- **Relationships:** A Candidate Set is associated with an `Ambiguous Candidate` Boundary Outcome. It refers to the plausible candidate records or comparison elements and the evidence that made them plausible. It is not a Match Group and never a confirmed relationship.
- **Guardrail:** MIZAN must not select the first, nearest, highest-ranked, or any arbitrary candidate. An `Ambiguous Candidate` is never counted as a `Confirmed Match` (`PR-029`, `PR-031`, `PR-032`). Exact candidate and ambiguity criteria remain unresolved (`OQ-004`).

### 5.9 Boundary Outcome

- **Purpose:** Records the single boundary-level reconciliation disposition for an eligible Comparison Unit at a declared boundary: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception` (`PR-021`; `BR-001`, `BR-013`, `BR-014`).
- **Conceptual content:** boundary, Comparison Unit reference, disposition, reason category or explicit unresolved marker, run context, snapshot and period context, and rule/configuration version (`PR-051`).
- **Relationships:** Each eligible Comparison Unit receives exactly one Boundary Outcome at its boundary. A Boundary Outcome is associated with a Match Group when `Confirmed Match`, a Candidate Set when `Ambiguous Candidate`, and an Evidence Packet in every case (`1:1`). Every recorded outcome is preserved in Evidence Management; only outcomes with applicable observable financial conditions proceed to Discrepancy Classification (`PR-047`; `BR-017`).
- **Guardrail:** A Boundary Outcome is a MIZAN reconciliation assessment. It is not a replacement for source records and not a financial action (`PD-11`, `PR-052`).

### 5.10 Separate Dimensions of Outcome

The dimensions below must remain distinct in the model (`BR-001`, `BR-021`; `PR-004`, `PR-045`, `PR-062`, `PR-064`; `ADR-008` proposed):

| Dimension | Scope | Allowed Values / Meaning | Must Not Be Used To |
| :--- | :--- | :--- | :--- |
| **Run status** | The Reconciliation Run as a whole | Overall status of the run. Exact status vocabulary is not defined here. | Change, mask, or replace any boundary disposition |
| **Stage-level processing outcome** | Per eligible in-scope source record | Processed successfully, rejected with reason, or marked not applicable under a declared processing rule | Replace a boundary disposition or create a financial exception from a technical rejection alone |
| **Boundary-level disposition** | Per eligible Comparison Unit at a declared boundary | `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception` | Represent a run status, a technical validation failure, or a stage-level rejection |
| **Technical processing condition** | Validation or processing condition | Condition with a reason and source location or preserved-evidence reference | Become a financial discrepancy or a boundary disposition |

`[Verified Fact]` Stage-level processing outcomes and boundary-level dispositions are reported and stored as separate dimensions and are never blended into one score (`BR-001`; `PR-063`, `PR-064`).

---

## 6. Financial Lifecycle Representation

`[General Domain Principle]` The canonical model must preserve the different financial meanings of amounts across the lifecycle. The table below lists the distinct amount concepts and their meanings. No fee rate, settlement timing, percentage, or financial calculation is invented here.

### 6.1 Financial Amount Concepts

| Amount Concept | Lifecycle Position | Meaning | Must Not Be Treated As | Primary Reference |
| :--- | :--- | :--- | :--- | :--- |
| **Order amount** (order value) | Stage 1 — Orders | The commercial `EGP` value of the Order as supplied by the OMS. | Captured amount, settled amount, net payout, or banked amount | `BR-005`; `PR-008`, `PR-027`; `BP-017` |
| **Payment attempt amount** | Stage 2 — Payments | `[Assumption]` The `EGP` amount associated with a payment attempt as recorded by the source where supplied. | Captured money or a successful payment | `ASM-008`; `BR-004`; `PR-009`; `[Proposed modeling concept]` amount field |
| **Authorized amount** | Stage 2 — Payments | The requested card amount approved or reserved by the issuer through the gateway for a payment attempt. | Captured amount, settled amount, or received money | `BR-003`; `PR-009`; `domain-glossary.md` Authorization |
| **Captured amount** | Stage 2 — Payments | The amount confirmed as captured through the gateway—full or partial—across one or more captures where applicable. | Settlement, net payout, or bank receipt | `BR-003`, `BR-005`, `BR-006`; `PR-010`, `PR-027` |
| **Refunded amount** | Stage 2 — Payments, reflected in Stage 3 — Gateway Settlements | The full or partial amount returned to the customer's card from previously captured funds. Its settlement representation is a Refund Deduction, which may appear in the same or a later Settlement Batch. | A settlement-batch deduction itself, or a forced full-amount equivalence to the original capture | `BR-007`; `PR-011`; `BP-006`; `domain-glossary.md` Refund / Refund Deduction |
| **Settlement gross amount** (Gross Amount) | Stage 3 — Gateway Settlements | The sum of positive captured transaction amounts included in a Settlement Batch before deductions. | Net Payout, bank credit, or Order value | `BR-008`; `PR-012` |
| **Documented settlement deductions / components** | Stage 3 — Gateway Settlements | Documented Gateway Fee, Refund Deduction, and Adjustment entries present in the source report where in scope. They are variance-explanation evidence. | Automatic discrepancy categories, invented fees, or proof of loss | `BR-007`, `BR-008`; `PR-013`, `PR-042`, `PR-043`; `CN-08` |
| **Settlement net payout** (Net Payout) | Stage 3 — Gateway Settlements | The gateway-calculated `EGP` payout after documented components are applied, where supplied. | Proof of bank receipt or a Bank Credit | `BR-008`, `BR-009`; `PR-012`, `PR-026` |
| **Bank credit amount** | Stage 4 — Bank Transactions | The incoming `EGP` amount recorded on the corporate bank statement as supplied by the bank. | Proof that underlying captures or orders are correct, or automatically equal to Net Payout | `BR-009`, `BR-010`; `PR-014` |

### 6.2 Why These Amounts Must Not Be Flattened

`[Verified Fact]` Authorization does not prove Capture; Capture does not prove Settlement or bank receipt; Settlement does not prove bank receipt (`BR-003`, `BR-006`, `BR-009`; `reconciliation-domain-model.md` §9).

`[Verified Fact]` A single generic `amount` concept would lose the financial meaning needed to evaluate each boundary correctly:

- An order value and a captured total can legitimately differ because of partial captures, multiple captures, documented order changes, or unexplained variance (`BR-005`, `BP-017`).
- A captured amount and a settlement gross amount describe different populations: a Settlement Batch may aggregate many captures and refunds (`N:1`) (`ASM-009`, `BR-006`, `BR-023`).
- A Gross Amount and a Net Payout can differ because of documented components, and an unexplained residual must remain visible and unexplained (`BR-008`, `PR-042`, `PR-065`).
- A Net Payout and a Bank Credit amount can differ because of bank charges, combined transfers, or split transfers (`BR-009`, `BR-010`).
- A Refund and a Refund Deduction are different concepts: the reversal event can appear in a later settlement batch than its original capture (`BR-007`, `BP-006`).

`[Assumption]` Each canonical financial amount therefore keeps its concept name, lifecycle stage, currency (`EGP`), and provenance. Amounts from different concepts are compared explicitly at a declared boundary and never merged into one undifferentiated value.

### 6.3 Financial Precision

`[Project Decision]` Financial amounts, totals, differences, gross-to-net comparisons, and evidence amounts use decimal-based representation as an implementation requirement. Binary floating-point representation is not acceptable for financial amounts. Amounts are `EGP` only (`PD-06`, `CN-02`).

`[Out of Scope]` Exact decimal precision, scale, rounding rules, and storage types remain for technical design and are not defined here.

---

## 7. Relationships and Cardinalities

`[Assumption]` The relationships below are conceptual. Cardinalities are used only where supported by the existing baseline; relationships not established are marked **Unspecified / Source-dependent**. This section does not resolve the settlement-to-bank cardinality wording conflict (§7.2).

### 7.1 Relationship Register

| Relationship | Cardinality | Explanation | Source / Qualification |
| :--- | :--- | :--- | :--- |
| **Order → Payment Attempts** | `1:N` | One Order may have zero, one, or multiple payment attempts, including failed, declined, timed-out, or retried attempts. | `[Assumption]` `ASM-007`, `ASM-008`; `BR-004`; `reconciliation-domain-model.md` §7 |
| **Order → Captures** | `1:1` or `1:N` where applicable | One Order may have one or more successful captures, including partial or duplicate captures where present. | `[Assumption]` `ASM-007`, `ASM-008`; `BR-005`, `BR-023`; scope subject to `OQ-012`; eligibility/sequence subject to `OQ-010`, `OQ-024` |
| **Payment Attempt → Authorization outcome** | **Unspecified / Source-dependent** | A payment attempt may result in an authorization or decline outcome. Exact record representation, identifier semantics, and event/cardinality mapping are not established by approved sources. | `[General Domain Principle]` `BR-003`; `ASM-008`; `OQ-024`; `reconciliation-domain-model.md` §7 |
| **Authorization → Capture** | **Unspecified / Source-dependent** | Authorization may expire, be voided, or never be captured. Authorization does not prove Capture. The model does not assume a fixed mapping from one Authorization to one Capture. | `[General Domain Principle]` `BR-003`; `ASM-008`; `OQ-024` |
| **Gateway activity/event → Gateway Transaction records/references** | **Unspecified / Source-dependent** | Gateway exports may represent events and gateway references in source-dependent ways. No one-to-one mapping between an event/status and a unique Gateway Transaction identifier is assumed. | `[Assumption]` `ASM-008`, `ASM-013`; `domain-glossary.md` Gateway Transaction |
| **Captures / refunds / payment components → Settlement Batches** | `N:1` at batch aggregation | One Settlement Batch may aggregate many captures, refunds, and documented deductions. Capture-to-line mapping is Unspecified / Source-dependent. | `[Assumption]` `ASM-009`; `BR-006`, `BR-007`, `BR-008`, `BR-023`; `OQ-011`, `OQ-012`, `OQ-014` |
| **Settlement Batch → Settlement Lines** | `1:N` where line-level detail is provided | One batch may contain multiple conceptual itemized components when the source report provides line-level detail. Line detail is not guaranteed in every export. | `[Assumption]` `ASM-009`; `BR-006`, `BR-007`, `BR-008`; `PR-012`, `PR-013`; `reconciliation-domain-model.md` §7 |
| **Refund → original capture/order and settlement deduction** | **Unspecified / Requires evidence** | A refund may appear in the same or a later batch. Tracing to the original capture/order and to the batch deduction requires available linking evidence; insufficient evidence produces unmatched or ambiguous outcomes, not a forced link. | `[Verified Fact]` `BR-007`; `PR-011`; `OQ-012`; `conservative-matching-rules.md` §9.2 |
| **Settlement Batches → Bank Credits** | `1:1` typical; `1:N` split; `N:1` grouped possible | One settlement payout typically maps to one bank credit; a payout may split across multiple bank credits, or multiple payout batches may group into one bank credit. | `[Assumption]` `ASM-009`; `[Verified Fact]` `BR-010`, `BR-023`; **preserved wording conflict (§7.2)** |
| **Bank Credits → Settlement Batches (inverse view)** | `1:1` typical; `1:N` grouped; `N:1` split possible | Viewed from the bank side: one credit typically corresponds to one batch, one credit may correspond to multiple grouped batches, or multiple credits may correspond to one split batch. | Same mapping patterns as above; `ASM-009`, `BR-010`; **preserved wording conflict (§7.2)** |
| **Bank Transaction → Bank Credit** | Subset; `1:1` when the Bank Transaction is an incoming credit | A Bank Credit is a Bank Transaction representing incoming funds. Bank statements may also contain other transactions such as debits or bank charges. | `[General Domain Principle]` `ASM-013`; `BR-009`; `reconciliation-domain-model.md` §7 |
| **Input Snapshot → Source Files** | `1:N`; membership fixed at declaration | One declared snapshot contains zero, one, or many Source Files. Each Source File belongs to exactly one snapshot. A file cannot be added, removed, or replaced inside a declared snapshot; a change of membership requires a new snapshot. | `[Verified Fact]` `PR-001`, `PR-056`, `PR-059`; `BR-018`; `ADR-010` proposed |
| **Input Snapshot → Source Records** | Indirect `1:N` through Source Files | Every Source Record reaches its snapshot through exactly one member Source File. An unreadable member file contributes zero Source Records and remains a member. No Source Record exists outside a snapshot. | `[Verified Fact]` `PR-002`–`PR-005`; `BR-002` |
| **Reconciliation Run → Input Snapshot** | `N:1`; exactly one snapshot per run | One run references exactly one declared Input Snapshot, and multiple runs may reference the same snapshot. A run never mixes snapshots. | `[Verified Fact]` `PR-056`; `BR-018`; `ADR-010` proposed |
| **Input Snapshot → Run Comparison** | Comparability input, not a relationship | Snapshot identity participates in the comparison comparability state: same snapshot and rules allows the `Identical Condition`; a different snapshot yields `Different Declared Condition` and no reprocessing inconsistency. | `[Verified Fact]` `PR-060`, `PR-061`, `PR-068`; [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.1 |
| **Source Record → Canonical Record** | `[Assumption]` Valid source record `1:[0..1]` canonical record; invalid or rejected source records have no canonical record | A Canonical Record derives from one valid preserved Source Record and references its provenance. Invalid or rejected records remain preserved and traceable through validation results, not through canonical records. | `[Assumption]` model rule consistent with `PR-003`–`PR-005`, `PR-008`–`PR-016`; no approved cardinality exists |
| **Canonical Record → Comparison Units** | One record may participate in zero, one, or multiple comparison units | One source record may participate in zero, one, or multiple boundary-level evaluations across or within boundaries without contradiction. Exact unit definitions remain unresolved. | `[Verified Fact]` `BR-001`, `BR-023`; `PR-016`; `reconciliation-domain-model.md` §6.4.1; `OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024` |
| **Comparison Unit → Boundary Outcome** | `1:1` per declared boundary | Each eligible Comparison Unit at a boundary receives exactly one boundary-level disposition: `Confirmed Match`, `Unmatched / Exception`, or `Ambiguous Candidate`. | `[Verified Fact]` `BR-001`, `BR-013`, `BR-014`; `PR-021` |
| **Boundary Outcome → Match Group** | `1:1` conceptually when `Confirmed Match` | One confirmed matched relationship is represented by one Match Group preserving its composition. An `Ambiguous Candidate` candidate set is not a Match Group; an `Unmatched / Exception` outcome has no Match Group. | `[Verified Fact]` `BR-010`, `BR-019`, `BR-023`; `reconciliation-domain-model.md` §7; `[Assumption]` `1:0..1` for non-confirmed dispositions |
| **Boundary Outcome → Candidate Set** | `1:1` when `Ambiguous Candidate` | The candidate set is preserved for an `Ambiguous Candidate` outcome and is never a confirmed relationship. | `[Verified Fact]` `BR-013`; `PR-031`, `PR-032` |
| **Boundary Outcome → Evidence Packet** | `1:1` | Each match, unmatched exception, or ambiguous candidate output is accompanied by an Evidence Packet with its required traceable elements and explicit unavailable markers. | `[Verified Fact]` `BR-017`, `BR-022`; `PR-047`; `OQ-006` presentation, `OQ-025` retained notes |
| **Reconciliation Run → Processing results** | `1:N` | One run spans the stages and boundaries in scope and produces stage-level processing outcomes, Comparison Units, Boundary Outcomes, Candidate Sets, Match Groups, discrepancy and technical conditions, and Evidence Packets, each tied to the run context. | `[Verified Fact]` `BR-001`, `BR-018`; `PR-051`, `PR-056`–`PR-062`; `reconciliation-domain-model.md` §7 |

`[Verified Fact]` No universal cross-system identifier or unsupported direct relationship is assumed between source entities. For example, a direct Order-to-Settlement Batch or Order-to-Bank Credit relationship is not established; those stages relate only through the documented adjacent boundaries and intermediate records (`BR-001`; `reconciliation-domain-model.md` §6.4).

### 7.2 Preserved Conflict — Settlement-to-Bank Cardinality Wording

`[Verified Fact]` A wording inconsistency exists in the source baseline and is preserved without resolution:

- [company-profile.md](../01-business/company-profile.md) §5.4, *Lifecycle Comparison Across Payment Channels*, summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1`, omitting split `1:N`.
- The detailed statements in [company-profile.md](../01-business/company-profile.md) §5.6–§5.7, [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) §5.6–§5.7 and §5.10, [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) §5.5, and `BR-010` explicitly include **`1:1`, `1:N` (split), and `N:1` (grouped)**.

`[Verified Fact]` This is the same conflict recorded in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §10.2, [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §9.4, [domain-glossary.md](../02-domain/domain-glossary.md), [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §5.3, and [product-requirements.md](../03-product/product-requirements.md) §10.2. This document preserves the conflict, modifies no source document, and creates no new Open Question ID.

### 7.3 Conceptual Relationship Diagram

`[Assumption]` This diagram shows conceptual relationships and documented cardinalities. It is not a schema, not an entity-relationship diagram for physical design, and not a processing order across boundaries (`ASM-014`).

```mermaid
flowchart TB
    subgraph S1["Stage 1 - Orders"]
        ORD["Order"]
    end
    subgraph S2["Stage 2 - Payments"]
        ATT["Payment Attempt"]
        AUTH["Authorization"]
        CAP["Capture"]
        REF["Refund"]
        GWT["Gateway Transaction / Reference"]
    end
    subgraph S3["Stage 3 - Gateway Settlements"]
        SB["Settlement Batch"]
        SL["Settlement Line - where supplied"]
    end
    subgraph S4["Stage 4 - Bank Transactions"]
        BT["Bank Transaction"]
        BC["Bank Credit"]
    end
    subgraph PROC["MIZAN Processing"]
        SR["Source Record"]
        CR["Canonical Record"]
        CU["Comparison Unit"]
        BO["Boundary Outcome"]
        MG["Match Group"]
        CS["Candidate Set"]
        EP["Evidence Packet"]
        RUN["Reconciliation Run"]
    end

    ORD -->|"1:N"| ATT
    ORD -->|"1:1 or 1:N"| CAP
    ATT -.->|"unspecified / source-dependent"| AUTH
    ATT -.->|"unspecified / source-dependent"| CAP
    CAP -->|"N:1 at batch aggregation"| SB
    REF -->|"N:1 toward batch, requires evidence"| SB
    SB -->|"1:N where lines supplied"| SL
    SB -->|"1:1 typical, 1:N split, N:1 grouped - conflict preserved"| BC
    BT -->|"1:1 when credit"| BC
    SR -->|"valid records only"| CR
    CR -->|"zero, one, or many"| CU
    CU -->|"1:1 disposition"| BO
    BO -->|"1:1 when Confirmed Match"| MG
    BO -->|"1:1 when Ambiguous Candidate"| CS
    BO -->|"1:1"| EP
    RUN -.->|"1:N processing results"| BO
```

---

## 8. Identifiers and References

`[Assumption]` The categories below distinguish source-owned identity from MIZAN-generated references. No finalized identifier format, naming pattern, generation strategy, or new global ID prefix is defined here (`OQ-001`, `OQ-005`).

### 8.1 Identifier and Reference Categories

| Category | What It Is | Examples Documented in the Baseline | Nature and Guardrails |
| :--- | :--- | :--- | :--- |
| **Source-provided business identifiers** | Identifiers a source system assigns in its own records. | Order identifier where supplied; Settlement Batch ID where provided. | Source-owned and source-dependent; may be absent, duplicated, reused, truncated, or formatted differently (`ASM-013`, `PR-015`). |
| **Source transaction references** | References used on source records to point to a related transaction or event, where supplied. | Distinct gateway transaction identifiers where the source provides them (`BR-004`); `Refund ID` (`BR-007`); bank reference or narrative (`BR-009`, `BP-008`). | Source-owned; meaning and reliability are source-dependent. A shared reference alone may not establish uniqueness or meaning (`conservative-matching-rules.md` §6.1). Bank narratives may be missing, generic, truncated, or differ from gateway references. |
| **MIZAN internal identifiers** | References MIZAN may create conceptually for its own constructs. | Run identity (`PR-056`); comparison-unit, boundary-outcome, match-group, candidate-set, and evidence-packet references; declared stable outcome identity for run comparison (`PR-060`). | MIZAN-derived; must not replace, overwrite, or be confused with source identifiers. Exact format and generation strategy are deferred (`OQ-001`). |
| **File and record location references** | References that locate original source evidence. | File/snapshot reference (`PR-001`, `PR-005`, `PR-056`); source category; source location of a record within a file or export (`PR-003`–`PR-005`). | MIZAN-recorded around the supplied file and record; they preserve traceability to original values for valid, invalid, and rejected records. |
| **Run and rule/configuration references** | References that bind results to a run context and declared rules. | Run identity, input snapshot reference, period context where supplied, rule/configuration version (`PR-051`, `PR-056`); declared provisional eligibility rule where used (`PR-020`). | MIZAN-derived context attached to outcomes, evidence packets, and comparisons. A run is bound to exactly one snapshot and one rule/configuration version (`PR-056`). |

### 8.2 Why Source Identifiers Must Be Preserved

`[Verified Fact]` Source identifiers and references must remain on canonical records and traceable to evidence even when MIZAN creates internal references, because:

- Evidence must let a reviewer follow an outcome back to the exact source record, amount, and timestamp where those values exist (`BR-002`; `PR-048`).
- Source identifiers may be absent, duplicated, truncated, reused, or formatted differently, so preserving them as supplied is the only reliable record of what the source actually provided (`ASM-013`, `PR-015`).
- A MIZAN internal reference cannot substitute for a source identifier that does not exist, and an unsupported link is marked unavailable rather than fabricated (`PR-048`; `BR-002`).
- Invalid or rejected records keep their original source values, file/snapshot reference, and source location so technical conditions remain traceable without deletion (`PR-003`, `PR-004`).

`[Verified Fact]` Exact identifier and traceability conventions remain unresolved (`OQ-001`; `OQ-005`). No new global identifier prefix is introduced by this document.

---

## 9. Missing and Unavailable Data

`[Verified Fact]` Unavailable information must never be silently invented or substituted. A missing value is marked unavailable with its source reference and remains distinguishable from an empty value (`PR-049`; `BR-002`, `BR-022`).

| Condition | Conceptual Handling in the Model | Guardrails / References |
| :--- | :--- | :--- |
| **Missing optional fields** | The field is marked unavailable on the canonical record with source reference. A supplied value and an unavailable value stay distinguishable. No default, guess, or borrowed value from another source is used. | `PR-049`, `PR-012`, `PR-014`; `BR-002`, `BR-022` |
| **Missing source identifiers** | The identifier or reference is marked unavailable rather than omitted silently, and no link is inferred from the missing value. Linkage relies only on available source evidence under declared rules. | `BR-002`; `PR-015`, `PR-026`, `PR-048`; `ASM-013`; `OQ-004`, `OQ-011` |
| **Missing settlement line details** | Settlement Line detail absent from the source export is recorded as unavailable. Missing line detail is not invented; batch summary evidence and explicitly unavailable detail are used together. | `PR-012`; `BR-002`, `BR-006`, `BR-008`, `BR-017`; `conservative-matching-rules.md` §9.2 |
| **Missing bank narratives** | A missing, generic, or truncated bank narrative or reference is recorded as supplied and marked as unavailable or limited evidence. It is not treated as proof of no relationship or of loss, and no narrative is fabricated. | `BR-009`; `PR-014`, `PR-026`; `BP-008`; `ASM-013` |
| **Unavailable timestamps** | A timestamp absent from the source is marked unavailable. Dates are not collapsed: `Order Created At`, `Payment Captured At`, `Settlement Date`, `Bank Posting Date`, and `Data Ingestion Time` stay distinct; optional `Value Date` stays distinct where supplied. No date is inferred from another stage. | `BR-011`; `PR-036`; `reconciliation-domain-model.md` §8.7 |
| **Invalid source records** | The record remains preserved with original values. A Validation Result records the failure, reason, and source location against the preserved record. The record does not proceed to Canonical Records and receives a stage-level rejected or not-processed outcome with a reason. | `PR-003`–`PR-005`, `PR-044`, `PR-045`; `BR-015`, `BR-020`, `BR-021` |
| **Rejected records** | A rejected record stays preserved and traceable through original values, file/snapshot reference, and source location. Rejection is a technical condition routed to Technical Exception Management. No boundary disposition is created from the rejection alone. | `PR-004`, `PR-045`, `PR-054`; `BR-012`, `BR-015`, `BR-021`; `ADR-008` proposed |

### 9.1 Unavailable Data Guardrails

- `[Verified Fact]` A missing source file is not silently skipped. A supplied file that cannot be read or does not match expected structure receives an explicit file-level failure and is not treated as an empty valid file (`PR-001`, `PR-002`).
- `[Verified Fact]` Missing evidence does not prove absence, financial loss, error, or root cause. Unavailable or incomplete evidence stays visible (`BR-014`, `BR-022`; `PR-046`, `PR-049`).
- `[Verified Fact]` A missing or unavailable field does not automatically create a discrepancy; the condition is recorded with its evidence state and assessed under the pending taxonomy and rules (`discrepancy-and-exception-taxonomy.md` §6; `BR-022`).
- `[Open Question]` Period cutoff and in-flight handling remain unresolved. An in-flight transaction is not treated as a missing record before an approved rule exists (`OQ-023`; `PR-038`).
- `[Open Question]` Source export structures and field availability remain unresolved (`OQ-003`, `OQ-005`).

---

## 10. Source Facts vs MIZAN-Derived Data

`[Verified Fact]` MIZAN must keep source-provided financial facts separate from MIZAN-generated assessments. A derived assessment must never be presented as an original source fact (`PD-11`; `BR-002`, `BR-017`; `PR-052`).

### 10.1 Data Classification

| Concept | Classification | What It Represents | Must Not Be Presented As | Primary Reference |
| :--- | :--- | :--- | :--- | :--- |
| **Supplied source values and original source evidence** | Source facts | The original values and statements supplied by the OMS, Payment Gateway, Settlement Reports, and Bank. | MIZAN assessment or created value | `PD-11`; `BR-002`, `BR-020`; `PR-003`, `PR-005` |
| **Canonical Record** | MIZAN-derived representation of valid source facts | A consistent, source-faithful representation built from valid preserved source records; the underlying values remain source facts with provenance. | Replacement for original evidence, corrected source record, or new financial fact | `PR-005`, `PR-008`–`PR-016`; `ADR-009` proposed |
| **Validation Result** | MIZAN-derived technical assessment | Whether a preserved file or record passed or failed validation, with reason and source location. | Financial discrepancy, boundary disposition, or source fact | `BR-015`, `BR-021`; `PR-002`–`PR-004`, `PR-044` |
| **Comparison Unit** | MIZAN-derived analytical construct | The item evaluated at a declared boundary, with composition and provenance. | Source record or source relationship | `BR-001`, `BR-023`; `PR-016`; `OQ-004` |
| **Candidate Set** | MIZAN-derived analytical construct | Plausible candidate counterparts preserved when evidence does not disambiguate them. | Confirmed match, Match Group, or proof of loss | `BR-013`; `PR-031`, `PR-032` |
| **Matching assessment** | MIZAN-derived assessment | The rule-governed evaluation of a comparison unit under declared matching rules and available evidence. | Source fact or financial action | `PD-10`; `BR-013`; `PR-021`, `PR-022`, `PR-029`–`PR-034`; `ADR-005` recorded |
| **Match Group** | MIZAN-derived analytical construct | The confirmed composition of a multi-record relationship at a boundary where evidence supports it. | Source relationship, proof of bank receipt, or proof of correctness beyond the evaluated boundary | `BR-010`, `BR-023`; `PR-016`, `PR-023`, `PR-035`, `PR-050` |
| **Boundary Outcome** | MIZAN-derived assessment | The single recorded disposition for an eligible comparison unit at a declared boundary, with reason or unresolved marker. | Source fact, run status, technical failure, or financial action | `PD-11`; `BR-001`, `BR-014`; `PR-021`, `PR-052` |
| **Financial Discrepancy Condition** | MIZAN-derived assessment | An observable financial condition and any documented components or unexplained residual, classified under the proposed taxonomy. | Proof of loss, fraud, error, confirmed root cause, or verified business impact | `BR-008`, `BR-014`, `BR-022`; `PR-035`–`PR-043`, `PR-046`; `discrepancy-and-exception-taxonomy.md` §6 |
| **Technical Exception** | MIZAN-derived technical assessment | A validation or processing condition with a reason and preserved-evidence reference. | Financial discrepancy, boundary disposition, or proof of loss | `BR-015`, `BR-021`; `PR-004`, `PR-044`, `PR-045`, `PR-054`; `ADR-008` proposed |
| **Evidence Packet and Evidence Reference** | MIZAN-derived evidence artifact | A structured artifact for a boundary outcome containing source references, amounts, timestamps, supporting and missing evidence, matching rationale, and run/rule context. It quotes source facts while keeping them labelled as source facts. | New source evidence, proof of evidence sufficiency, or approval | `BR-017`, `BR-022`; `PR-047`–`PR-051`; `ADR-009` proposed |
| **Investigation Context** | MIZAN-supported human review context, only within documented scope | Unresolved status and notes where defined; scope of retained investigation status and notes remains open. | Approval, closure, confirmed root cause, or financial action | `PD-11`; `BR-019`; `PR-052`, `PR-053`, `PR-055`; `OQ-025` |

### 10.2 Separation Rules

- `[Verified Fact]` A derived assessment must identify the source facts it relies on and keep them distinguishable from the assessment itself (`BR-002`, `BR-017`; `PR-047`, `PR-048`).
- `[Verified Fact]` An unresolved condition, missing evidence, unexplained residual, candidate set, and technical condition stay marked as such and are never converted into confirmed source facts (`BR-013`, `BR-014`, `BR-022`; `PR-046`, `PR-049`).
- `[Verified Fact]` Packet completeness does not prove evidence sufficiency, and a `Confirmed Match` applies only to its evaluated boundary and comparison unit (`BR-017`, `BR-022`; `PR-050`).
- `[Verified Fact]` MIZAN-derived data is not a financial action and never modifies source records (`PD-11`, `CN-05`, `CN-06`; `PR-006`, `PR-052`).

---

## 11. Model Invariants and Integrity Rules

`[Verified Fact]` The invariants below apply to the canonical model and must not be weakened by later design. They reference the existing domain invariants in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9 and the architecture requirements in [data-architecture-overview.md](./data-architecture-overview.md) §9; they do not duplicate or contradict them.

| # | Invariant | Model Rule | Related Existing Invariant / Source |
| :---: | :--- | :--- | :--- |
| 1 | **Source evidence preservation** | Every Source Record that can actually be extracted from a supplied file and its original values are preserved with file/snapshot reference, source location, and provenance, including invalid and rejected records. Original supplied files are preserved even when unreadable; where extraction is impossible, no Source Record is claimed and no record is fabricated. Canonical and derived data never replace or overwrite source evidence. | Domain invariant 2; `PD-11`; `BR-002`, `BR-020`; `PR-003`–`PR-005`; `ADR-004` recorded, `ADR-009` proposed |
| 2 | **Canonical-to-source traceability** | Every Canonical Record references its valid preserved Source Record and provenance. Every Comparison Unit, Boundary Outcome, and Evidence Packet traces to its source evidence or marks a link unavailable; no link is fabricated. | Domain invariants 1, 10; `BR-002`, `BR-017`; `PR-016`, `PR-048` |
| 3 | **Financial lifecycle separation** | Order, Payment Attempt, Authorization, Capture, Refund, Settlement Batch components, Net Payout, and Bank Credit remain distinct entities and amount concepts. Authorization does not prove Capture; Capture does not prove Settlement or bank receipt; Settlement does not prove bank receipt. | Domain invariants 3–5; `BR-003`, `BR-006`, `BR-009`; `PR-008`–`PR-014` |
| 4 | **Currency consistency (`EGP` only)** | All financial amounts are `EGP`-denominated. No other currency or FX concept is present in the canonical model in current scope. | `PD-06`, `CN-02`; `OQ-008`, `OQ-009` out of scope |
| 5 | **Decimal-based financial representation** | Financial amounts, totals, differences, and evidence amounts use decimal-based representation as an implementation requirement, not binary floating-point representation. Exact precision and scale are deferred. | `[Project Decision]` Project Owner requirement; `data-architecture-overview.md` §9 |
| 6 | **Relationship integrity** | Supported `1:1`, `1:N`, and `N:1` compositions are preserved and not forced into one-to-one pairing. Each eligible Comparison Unit has exactly one boundary disposition. A Match Group exists only for a `Confirmed Match`; a Candidate Set only for an `Ambiguous Candidate`. | Domain invariant 11; `BR-001`, `BR-010`, `BR-013`, `BR-023`; `PR-016`, `PR-021`, `PR-023` |
| 7 | **Run and boundary context** | Each Boundary Outcome, Candidate Set, Match Group, discrepancy or technical condition, and Evidence Packet is tied to its boundary, Comparison Unit, run identity, input snapshot, period context where supplied, and rule/configuration version. Run status stays separate from boundary dispositions. | `BR-001`, `BR-018`; `PR-051`, `PR-062`; `ADR-010` proposed |
| 8 | **Ambiguity preservation** | Candidate sets are preserved and never resolved by arbitrary selection. An `Ambiguous Candidate` is never a `Confirmed Match` and is excluded from confirmed-match counts. | Domain invariant 8; `PD-10`, `CN-07`; `BR-013`; `PR-031`, `PR-032`; `ADR-005` recorded |
| 9 | **Separation of financial and technical conditions** | Technical input or processing conditions, Validation Results, rejected stage outcomes, and run-level reprocessing inconsistency stay separate from financial discrepancy conditions and boundary dispositions. | `BR-015`, `BR-021`; `PR-004`, `PR-045`, `PR-054`, `PR-061`; `ADR-008` proposed |
| 10 | **No unsupported financial conclusions** | Missing or unmatched data, an unexplained residual, a discrepancy condition, or an evidence packet never establish loss, fraud, gateway or bank failure, or a confirmed root cause. Documented components are variance-explanation evidence, not automatic discrepancy categories. | Domain invariants 6, 7, 9, 10; `BR-008`, `BR-014`, `BR-017`, `BR-022`; `PR-042`, `PR-046`, `PR-052`, `PR-070` |
| 11 | **No universal identifier assumption** | Source identifiers and references are preserved as supplied; no common cross-system key is required, assumed, or fabricated. Unavailable references are marked unavailable. | Domain invariant 1; `ASM-013`; `BR-002`; `PR-015`, `PR-048` |
| 12 | **Synthetic scenario scope** | Northstar Commerce is fictional and all scenario data is synthetic. Canonical entities are designed for the documented baseline only. | Domain invariant 12; `PD-02`, `PD-08`, `CN-03`; `PR-070` |
| 13 | **Input snapshot immutability** | A declared Input Snapshot is insert-once. Its membership, member ordinals, and recorded period context are never updated, repaired, or deleted; a different input set is a new snapshot. A snapshot never states that the supplied data was complete or valid. | `PR-001`, `PR-002`, `PR-056`, `PR-059`; `BR-016`, `BR-022`; `ADR-010` proposed |

---

## 12. Open Questions and Modeling Dependencies

### 12.1 Existing Open Questions Relevant to the Canonical Model

All existing Open Questions remain unresolved. No Open Question is resolved, downgraded, or closed by this document.

| Open Question | Area Kept Provisional in the Canonical Model |
| :--- | :--- |
| `OQ-001` | Domain-rule traceability identifier convention and any dedicated prefix. This document introduces no new ID prefix and uses existing references only. |
| `OQ-003`, `OQ-005` | Source export structures, field shapes, status vocabularies, identifier availability, and synthetic dataset volume. Conceptual attributes in §4 are therefore modeling concepts, not confirmed source fields. |
| `OQ-004` | Matching rules, candidate criteria, ambiguity criteria, and matching tolerance boundaries affect Comparison Unit composition, Candidate Set structure, Match Group composition, and Boundary Outcome reasons. |
| `OQ-010`, `OQ-024` | Order eligibility milestone and the sequence between order confirmation and capture affect eligible populations, Comparison Units, and order eligibility context. |
| `OQ-011` | Number of gateways and corporate bank accounts affects account context, grouping complexity, and settlement-to-bank Comparison Units. |
| `OQ-012` | Refund, partial capture, duplicate capture, chargeback, and adjustment scope affects which source entities and documented settlement components are represented. |
| `OQ-014` | Gateway fee and settlement timing parameters affect documented settlement components and gross-to-net explanation. No fee structure or schedule is modeled. |
| `OQ-015` | Whether an additional Orders source exists affects the Orders domain and source references. |
| `OQ-016`–`OQ-020` | Approval authority, cross-team tie-breaking, source-change approval, delayed-payout escalation, and refund/chargeback review ownership affect Investigation Context and governance scope. |
| `OQ-021` | Formal completeness sign-off ownership. Completeness observations are recorded as evidence only; the model claims no sign-off. |
| `OQ-022` | Business timing tolerances and delay thresholds affect timing-exception classification only, not matching criteria. Timing-related attributes and conditions stay provisional. |
| `OQ-023` | Period cutoff and in-flight handling affect period context, run scope, eligibility, and cross-period canonical data. |
| `OQ-025` | Scope of retained investigation status and notes affects Investigation Context. No retention period is defined. |
| `OQ-026` | Official Business Goal and KPI identifier convention; existing provisional labels are cited only as used in source documents. |
| `OQ-027` | Register file path alignment; documentation governance only. |

### 12.2 Provisional Parts of the Model

| Model Area | Why It Remains Provisional | Related Open Questions |
| :--- | :--- | :--- |
| **Source entity attributes and field shapes** | Actual CSV export structures and field availability are not fixed. Attributes in §4 are conceptual and rely on supplied source content. | `OQ-003`, `OQ-005`, `OQ-015` |
| **Source identifier and reference semantics** | Identifier presence, uniqueness, formatting, and reliability are source-dependent; bank narratives may be limited. | `OQ-003`, `OQ-011`; `ASM-013` |
| **Source entity scope** | Refund, partial capture, duplicate capture, adjustment, chargeback, and multi-gateway/account scope are unresolved. | `OQ-011`, `OQ-012` |
| **Documented settlement components** | Fee types, rates, VAT treatment, adjustment types, and settlement timing are unresolved. No component is modeled beyond documented/evidenced source content. | `OQ-012`, `OQ-014`; `CN-08` |
| **Eligibility and Comparison Unit definitions** | Order eligibility milestone, confirmation/capture sequence, and exact comparison-unit definitions are unresolved. `PR-020` allows a declared provisional eligibility rule recorded with the run. | `OQ-004`, `OQ-010`, `OQ-023`, `OQ-024` |
| **Candidate Set and Match Group structure** | Exact candidate/ambiguity criteria and grouping limits are unresolved. The model preserves candidate sets and confirmed compositions without defining criteria. | `OQ-004`, `OQ-011` |
| **Settlement-to-bank cardinality** | The documented `1:1`, `1:N`, and `N:1` patterns are preserved, and the wording conflict in `company-profile.md` §5.4 is recorded without resolution (§7.2). | No new OQ ID; conflict preserved |
| **Missing and unavailable data handling** | Source structures and export coverage are unresolved; the model records unavailable markers without inventing values. | `OQ-003`, `OQ-005`, `OQ-023` |
| **Investigation Context** | Retained investigation status and notes scope is unresolved; the model includes it only within documented scope. | `OQ-025`; `PR-055` |
| **Traceability references** | Exact identifier format is deferred; the model uses reference categories without formats. The Run Comparison identity **component list** is deferred, while the identity structure (boundary plus declared key) and comparison semantics are defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md). | `OQ-001`; `OQ-004`; `PR-060` |

### 12.3 Document-Local Assumptions and Open Notes

| # | Assumption or Open Note | Why Used | What Would Invalidate It |
| :---: | :--- | :--- | :--- |
| 1 | The conceptual source attributes in §4 are proposed modeling concepts derived from the documented baseline. | Describes entity content without inventing source schemas or field definitions. | Actual source export structures from an approved data design (`OQ-003`, `OQ-005`). |
| 2 | `[Assumption]` Each Canonical Record derives from one valid preserved Source Record; invalid or rejected records have no Canonical Record. | States a consistent canonical-to-source modeling rule aligned with validation flow. | An approved data design that defines a different canonical record derivation or granularity. |
| 3 | `[Assumption]` One conceptual entity may map to several physical tables or share a table; conceptual entities are not physical tables. | Keeps the model conceptual and avoids prescribing storage. | An approved physical data design, which remains out of scope here. |
| 4 | `[Assumption]` A Match Group exists only for a `Confirmed Match` outcome; a Candidate Set only for an `Ambiguous Candidate` outcome. | Aligns with the documented distinction between confirmed composition and ambiguous candidate sets. | An approved matching rule or data design that defines a different association. |
| 5 | `[Verified Fact]` Settlement-to-bank cardinality wording conflict is preserved without resolution. | Follows the existing conflict notes in Domain, Architecture, and Product documents. | Project Owner resolution of the conflict in source documents. |
| 6 | `[Verified Fact]` Document-local path note: this file uses `docs/05-data-architecture/`, and `DOCUMENTATION_INDEX.md` §5.B lists both `05-data-architecture/` and `06-technical-design/`. | Records the current path without creating a global `OQ` ID. | Not applicable; the approved index lists this folder. |
| 7 | `[Verified Fact]` No new global identifier, domain-rule prefix, decision ID, or Open Question ID is introduced by this document. | Preserves existing identifier conventions. | Not applicable; this is a guardrail, not an assumption. |

---

## 13. References and Change History

### 13.1 References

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

### 13.2 Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-18` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/05-data-architecture/canonical-data-model.md` covering purpose and scope, canonical modeling principles, conceptual entity group overview, source data entities, MIZAN processing entities, financial lifecycle representation, relationships and cardinalities with the preserved settlement-to-bank wording conflict, identifiers and references, missing and unavailable data, source facts versus MIZAN-derived data, model invariants, relevant Open Questions, and references. No existing document was modified, and no identifier was created, renumbered, or resolved. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: added the Input Snapshot entity as §5.2 (purpose, identity, relationship to source files, source records, runs, repeatable processing, and Run Comparison, lifecycle and immutability), renumbered the following processing-entity sections, added the entity to §3.1, added snapshot relationships to §7.1, added invariant 13, and narrowed the outcome-identity note in §12.2. No Open Question resolved, no status changed, and no physical design decided. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation: corrected the stale §1.6 path note and §12.3 local path row to state that `DOCUMENTATION_INDEX.md` §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. No entity, invariant, identifier, Open Question, or status changed. |
