# MIZAN — System Context and Boundaries

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — System Context and Boundaries |
| **Document Path** | `docs/04-architecture/system-context-and-boundaries.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-17` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Source Documents** | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md); [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md); [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md); [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md); [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md); [business-requirements.md](../01-business/business-requirements.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md); [architecture-overview.md](./architecture-overview.md) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, deployment, database schema, API contract, or measured result exists at the time of this draft. This document defines a **logical system context**, not an implementation design.

---

## 2. Purpose and Scope

### 2.1 Purpose

This document defines the **system context and boundaries** of MIZAN. It explains who interacts with MIZAN, which external systems and parties provide source records, what information crosses the system boundary, what MIZAN returns to its users, what remains outside MIZAN's responsibility, and what MIZAN can and cannot claim from its available evidence.

### 2.2 In Scope

- The system context of MIZAN within Northstar Commerce's financial reconciliation workflow.
- External actors and stakeholders, and whether their interaction is direct or indirect.
- External source systems and the source records they supply.
- What is inside and outside the MIZAN system boundary.
- Conceptual input and output boundary contracts.
- Trust boundaries, data integrity, and responsibility boundaries.
- Boundary scenarios and non-goals.
- Preserved Open Questions and constraints.

### 2.3 Out of Scope

- `[Out of Scope]` Internal module design, component boundaries, interfaces, and dependency rules (planned for `component-architecture.md`).
- `[Out of Scope]` Database schemas, APIs, CLI commands, UI screens, and file schemas (`OQ-006` remains unresolved).
- `[Out of Scope]` Deployment topology, container configuration, and infrastructure.
- `[Out of Scope]` Matching algorithms, tolerances, thresholds, scoring, or timing rules (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Vendor names, vendor APIs, fee terms, settlement schedules, and source-system capabilities.
- `[Out of Scope]` Authentication, encryption, network security, access-control guarantees, and production operational requirements.
- `[Out of Scope]` New business capabilities, identifiers, requirements, or decisions.
- `[Out of Scope]` Resolving, renumbering, or reinterpreting any Open Question.

### 2.4 Relationship to Other Architecture Documents

| Document | Relationship |
| :--- | :--- |
| [architecture-overview.md](./architecture-overview.md) | Gives the high-level architectural view, style, and logical areas. This document zooms the boundary around MIZAN. |
| `component-architecture.md` (planned) | Will define internal module boundaries and interfaces inside the MIZAN boundary defined here. |

This document does not repeat internal design.

---

## 3. System Context

`[Project Decision]` MIZAN is a **Financial Reconciliation & Investigation Engine** that supports a local, repeatable, evidence-backed reconciliation and investigation workflow (`PD-01`). Its baseline financial workflow is **Orders → Payments → Gateway Settlements → Bank Transactions**, with three adjacent reconciliation boundaries: **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions** (`PD-05`).

### 3.1 Context Participants

| Participant | Distinction |
| :--- | :--- |
| **Northstar Commerce** | The fictional business context and case-study company. It owns the business process and the source records in the scenario. It is not a MIZAN user account or system component. |
| **MIZAN** | The reconciliation and investigation layer. It observes, compares, explains, and supports investigation of source records. |
| **Source systems** | The Order Management System, Payment Gateway (including gateway-produced Settlement Reports), and Bank. They remain authoritative for their own records. |
| **External financial parties** | The Payment Gateway and the Bank, which record payment activity, settlement payouts, and bank postings. The Delivery Provider participates in physical delivery only in the baseline scenario. |
| **Human users** | **Finance Operations** (primary business user) and the **Data Team** (secondary technical user). |

### 3.2 Position in the Workflow

`[Assumption]` Conceptual context: Northstar Commerce's business workflow produces independent records in the OMS, Payment Gateway, and Bank. Gateway Settlement Reports are produced by the Payment Gateway as part of the gateway settlement process. MIZAN sits beside this workflow as a read-only reconciliation and investigation layer.

- `[Verified Fact]` MIZAN observes and reconciles source records. It does not operate, control, or write to the source systems (`PD-11`, `CN-05`, `CN-06`).
- `[Verified Fact]` The OMS, Payment Gateway, and Bank are independent source systems. Settlement Reports are gateway-produced records, not a separate independent source system (`ASM-013`).
- `[Project Decision]` The initial data basis is synthetic CSV files (`PD-08`, `CN-03`). No production integration with OMS, gateway, or bank exists in current scope (`CN-04`).

---

## 4. External Actors and Stakeholders

`[Verified Fact]` In the fictional scenario, only **Finance Operations** and the **Data Team** are MIZAN user groups (`PD-03`, `PD-04`). The Customer, Payment Gateway, Bank, and Delivery Provider are not MIZAN application users.

| Actor / Stakeholder | Role in the Business Context | Relationship with MIZAN | Information Supplied or Consumed | Interaction with MIZAN | Source References |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Finance Operations** | Primary business user. Reviews financial consistency across the three boundaries and performs initial exception investigation. Does not hold assumed formal approval authority. | Direct user. Consumes MIZAN outputs and may supply investigation context where defined. | Consumes validation summaries, stage-level outcomes, boundary dispositions, evidence packets, and investigation support. May supply investigation status/notes only where later defined (`OQ-025`). | Direct (interface model unresolved: `OQ-006`) | `PD-03`, `ASM-010`, `BR-019` |
| **Data Team** | Secondary technical user. Owns technical input preparation, file validation, local run execution/support, and technical troubleshooting. | Direct user. Prepares and supplies synthetic CSV inputs; runs or supports local runs; reviews validation and technical conditions. | Supplies synthetic CSV input files. Consumes validation results, technical conditions, run history, and reprocessing comparisons. | Direct (interface model unresolved: `OQ-006`) | `PD-04`, `ASM-011`, `BR-021` |
| **Northstar Commerce** | Fictional business context for the case study. Owns the commercial process and source business records. | Indirect. Business context, not an application user or system component. | Provides scenario business context; does not send or receive MIZAN outputs directly. | Indirect | `PD-02`, `ASM-002` |
| **Customer** | Buyer in Northstar Commerce's B2C online sales. | Indirect. Does not interact with MIZAN. | No information flows to or from MIZAN. | Indirect | `ASM-004`, `business-context-and-operating-model.md` §5.3 |
| **Payment Gateway** | External financial party. Processes card payments and produces payment records and Gateway Settlement Reports. | Indirect. MIZAN does not integrate with or send commands to the Gateway. Gateway records reach MIZAN only as synthetic CSV inputs. | Payment records and Gateway Settlement Reports as source data through CSV exports; no direct channel. | Indirect (no direct integration) | `ASM-008`, `ASM-009`, `ASM-013`, `PD-07` |
| **Bank** | External financial party. Holds the corporate `EGP` account and records bank transactions and credits. | Indirect. MIZAN does not integrate with or send commands to the Bank. Bank statement records reach MIZAN only as synthetic CSV inputs. | Bank statement / transaction exports as source data through CSV; no direct channel. | Indirect (no direct integration) | `ASM-013`, `PD-06` |
| **Delivery Provider** | Participates in physical goods delivery and delivery status reporting in the baseline scenario. Does not collect cash or perform settlement duties. | Indirect. Outside the initial Online Card Payment reconciliation scope. | No financial record flow to or from MIZAN; its delivery role is business context only. | Indirect | `ASM-012`, `PD-07`, `OQ-008` |

`[Verified Fact]` The Delivery Provider's business role is preserved without introducing Cash on Delivery capabilities. COD and Direct Bank Transfers remain deferred (`OQ-008`, `CN-01`).

---

## 5. External Systems and Source Records

`[Verified Fact]` Source systems remain authoritative for their own records. MIZAN reads synthetic CSV exports and does not write to source systems (`PD-11`, `ASM-013`, `CN-05`).

| Source System / Record | Business Ownership or Authority | Record Types Supplied | Relevant Identifiers and References | Known Limitations | MIZAN Can Infer | MIZAN Must Not Infer |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Order Management System (OMS) / Order exports** | Northstar Commerce owns order records. OMS is a commercial source, not proof of payment or bank receipt. | Order records: commercial purchase, status, amounts, timestamps as supplied. | Source-supplied order identifiers and references, where present. No universal cross-system key is assumed (`ASM-013`). | Field availability and status detail depend on the synthetic CSV export design (`OQ-003`, `OQ-005`). Eligibility milestone and checkout sequence remain open (`OQ-010`, `OQ-024`). Order source of truth remains open (`OQ-015`). | What the supplied order record states: its own values, status, and timestamps. | That an order is paid, captured, settled, or received in the bank. |
| **Payment Gateway records** | Payment Gateway produces payment activity records. Not proof of settlement or bank receipt. | Payment Attempt, Authorization, Capture, Refund, and Gateway Transaction records/references as supplied. | Gateway-side identifiers and references where provided; exact semantics depend on the source export (`ASM-013`). | Authorization is not capture. Attempts, captures, refunds, and statuses may be represented differently by export (`ASM-008`, `OQ-003`). Refund/adjustment event scope remains open (`OQ-012`). | Which payment events the supplied records show, including whether a capture record exists. | That an Authorization is a Capture; that a Capture proves settlement or bank receipt; that every payment has a universal identifier. |
| **Gateway Settlement Reports** | Produced by the Payment Gateway as part of its settlement process. Not a separate independent source system (`ASM-013`). | Settlement batches, settlement dates, gross totals, net payouts, documented components, and line-level details where supplied. | Batch identifiers and references where supplied; may not propagate to bank narratives. | Gross-to-net components depend on supplied detail. Fee, timing, and adjustment parameters are not invented (`CN-08`, `OQ-014`). Multi-record batching is `N:1` (`ASM-009`). | That a batch exists in the supplied report, its supplied totals/components, and what the report states about membership where supported by evidence. | That a payout reached the bank; that an unexplained gap is a specific fee; that a report is a bank record. |
| **Bank Statements / Bank transaction exports** | Bank is authoritative for bank-recorded transactions and postings on the corporate `EGP` account. | Bank transactions, bank credits, posting dates, optional value dates where supplied, and reference narratives. | Bank-side transaction references and narratives as supplied; may be missing, generic, truncated, or insufficient (`ASM-013`). | Bank narratives may lack settlement batch identifiers. Posting dates may differ from settlement dates (`ASM-009`). | What the supplied bank statement record shows: amount, posting date, and supplied narrative. | That a bank credit matches a payout without adequate evidence; that a missing bank record proves loss or fraud; the cause of a difference. |

### 5.1 Required Distinctions

- `[Verified Fact]` **Payment Gateway and Gateway Settlement Reports are not automatically two independent source systems.** Settlement Reports are produced by the Payment Gateway (`ASM-013`).
- `[Verified Fact]` **No universal cross-system identifier is guaranteed** (`ASM-013`).
- `[Verified Fact]` **Bank references may be missing, generic, truncated, or insufficient** (`ASM-013`).
- `[Verified Fact]` **Authorization is not Capture** (`ASM-008`, `reconciliation-domain-model.md` §6.2).
- `[Verified Fact]` **Capture is not bank receipt** (`reconciliation-domain-model.md` §6.2).
- `[Verified Fact]` **Settlement and bank credit are separate financial events** (`ASM-009`, `reconciliation-domain-model.md` §6.3).
- `[Verified Fact]` Vendor names, APIs, field schemas, fee terms, and source-system capabilities are not invented (`CN-08`).

---

## 6. System Boundary

`[Assumption]` The table below is a conceptual boundary based on approved Product Scope and Requirements. It does not define internal components.

| Capability or Responsibility | Inside / Outside | Explanation | Source |
| :--- | :---: | :--- | :--- |
| **Synthetic CSV intake** | Inside | Accept the four source categories as synthetic CSV files and record source category and file reference. | `PR-001`, `CAP-001` |
| **Input validation** | Inside | File-level and record-level validation, completeness evidence recording, and explicit technical conditions without deleting records. | `PR-002`–`PR-004`, `PR-007`, `CAP-002`–`CAP-005` |
| **Canonical representation** | Inside | Source-faithful records, absent-field marking, comparison units, match groups, and provenance. | `PR-005`, `PR-008`–`PR-016`, `CAP-006`–`CAP-012` |
| **Three-boundary reconciliation** | Inside | Evaluate Orders ↔ Payments, Payments ↔ Gateway Settlements, and Gateway Settlements ↔ Bank Transactions. | `BR-001`, `PR-017`–`PR-020`, `CAP-013`–`CAP-015` |
| **Conservative Matching** | Inside | Evidence-based confirmation; preserve ambiguity; no forced match. Exact rules remain open. | `PD-10`, `CN-07`, `PR-021`–`PR-034`, `CAP-016`–`CAP-019` |
| **Discrepancy and exception classification** | Inside | Surface financial conditions and technical conditions distinctly; separate documented components from unexplained residuals; mark unresolved conditions. | `PR-036`–`PR-046`, `CAP-020`–`CAP-025` |
| **Evidence and investigation support** | Inside | Evidence packets, source traceability, available/missing evidence visibility, and human investigation support without automatic decisions. | `PR-047`–`PR-055`, `CAP-026`–`CAP-033` |
| **Run history and controlled reprocessing** | Inside | Run identity bound to snapshot and rules, run history, controlled reprocessing, and comparison. | `BR-018`, `PR-056`–`PR-062`, `CAP-035`–`CAP-039` |
| **Reporting and interpretation guardrails** | Inside | Boundary/stage outcome reporting, amount/residual reporting, validation/evidence reporting, and no unsupported conclusions. | `PR-063`–`PR-070` |
| **Operating source systems** | Outside | MIZAN does not operate the OMS, Payment Gateway, or Bank. | `PD-11`, `ASM-013` |
| **Processing card payments** | Outside | MIZAN does not process, authorize, capture, or decline payments. | `PD-07`, `PD-11` |
| **Moving funds** | Outside | MIZAN does not move funds or initiate transfers. | `PD-11`, `CN-05` |
| **Refund execution** | Outside | MIZAN never issues refunds. | `PD-11`, `CN-06`, `PR-006` |
| **Journal entries** | Outside | MIZAN never posts journal entries. | `PD-11`, `CN-06`, `PR-006` |
| **Financial adjustments** | Outside | MIZAN never adjusts balances or values. | `PD-11`, `CN-06`, `PR-006` |
| **Source record correction** | Outside | MIZAN preserves source records and does not repair or overwrite them. Corrections remain outside MIZAN under human governance. | `PD-11`, `BR-020`, `CN-05` |
| **Production bank/gateway integrations** | Outside | Initial scope uses synthetic CSV inputs only; no production integration. | `PD-08`, `PD-09`, `CN-04` |
| **Accounting/ERP replacement** | Outside | MIZAN is not an ERP or accounting system. | Product Vision §9; `PD-01` |
| **COD and Direct Bank Transfers** | Outside | Deferred future channels. | `PD-07`, `CN-01`, `OQ-008` |
| **FX and multi-currency** | Outside | `EGP` only in current scope. | `PD-06`, `CN-02`, `OQ-009` |
| **Automatic discrepancy closure** | Outside | MIZAN does not close, approve, or resolve discrepancies automatically. | `BR-019`, `PR-052`, `OQ-016` |
| **Unsupported root-cause determination** | Outside | MIZAN must not assert a cause or loss without adequate evidence. | `BR-014`, `BR-022`, `PR-070` |
| **Report export outside the local tool** | Deferred (Outside MVP) | `CAP-034` is Deferred and has no MVP requirement. | `product-scope-and-mvp.md` §5; `CAP-034` |

`[Verified Fact]` No capability beyond the approved Product Scope is introduced (`PD-05`–`PD-11`, `CN-01`–`CN-04`).

---

## 7. Context Diagram

`[Assumption]` This is a logical context diagram, not a deployment diagram. Solid arrows into MIZAN show synthetic CSV inputs read-only. Dashed arrows show indirect business relationships or gateway production of settlement reports. There is **no command path from MIZAN to OMS, Payment Gateway, or Bank**.

```mermaid
flowchart LR
    NC["Northstar Commerce\n(fictional business context)"]

    FO["Finance Operations\n(primary business user)"]
    DT["Data Team\n(secondary technical user)"]
    M["MIZAN\nReconciliation & Investigation Engine\n(read-only · local tool)"]

    subgraph SRC["Source Systems (business context)"]
        OMS["Order Management System\nOrder exports"]
        PG["Payment Gateway\nPayment records"]
        GSR["Gateway Settlement Reports\n(produced by Payment Gateway)"]
        BK["Bank\nBank statements / transaction exports"]
    end

    CUST["Customer"]

    OMS -. "order exports\n(prepared as synthetic CSV)" .-> DT
    PG -. "payment records\n(prepared as synthetic CSV)" .-> DT
    PG -. "produces" .-> GSR
    GSR -. "settlement report CSV" .-> DT
    BK -. "bank statement CSV" .-> DT
    CUST -. "places orders / pays" .-> NC

    DT -->|"synthetic CSV inputs\n(Orders · Payments · Settlements · Bank)"| M

    M -->|"validation results · technical conditions\nrun history · reprocessing comparison"| DT
    M -->|"stage outcomes · boundary dispositions\nevidence packets · investigation support"| FO

    FO -. "business review & investigation\n(feedback where defined)" .-> M

    NC -. "business context" .-> M

    M -.-|"read-only: no financial commands / no writes to source systems"| SRC
```

### 7.1 Diagram Notes

- `[Verified Fact]` Source records flow into MIZAN only as synthetic CSV inputs supplied locally (`PD-08`, `PR-001`).
- `[Verified Fact]` MIZAN returns validation and reconciliation outputs to Finance Operations and the Data Team (`PR-047`–`PR-070`).
- `[Verified Fact]` The diagram has no financial command path from MIZAN to the Gateway, Bank, or OMS (`PD-11`, `CN-05`, `CN-06`).
- `[Verified Fact]` Gateway Settlement Reports originate from the Payment Gateway (`ASM-013`).
- `[Assumption]` The dashed "read-only: no financial commands" line records a boundary constraint, not an integration.
- `[Open Question]` The interaction surface for Finance Operations and the Data Team remains unresolved (`OQ-006`).

---

## 8. Input and Output Boundary Contracts — Conceptual Only

`[Verified Fact]` The contracts below are conceptual only. They do not define file schemas, APIs, CLI commands, or UI formats.

### 8.1 Conceptual Input Boundary

| Input Category | Source | Information Expected at a Conceptual Level | Known Limitations | Validation Responsibility |
| :--- | :--- | :--- | :--- | :--- |
| **Orders input** | OMS / Order exports as synthetic CSV | Order records with supplied identifiers, amounts, status, and timestamps. | Export field design is provisional (`OQ-003`, `OQ-005`). Eligibility milestone and checkout sequence are open (`OQ-010`, `OQ-024`). Source of truth is open (`OQ-015`). | MIZAN validates file structure, records, required fields, `EGP` format, and timestamps; it does not repair source values (`PR-002`–`PR-005`). |
| **Payments input** | Payment Gateway records as synthetic CSV | Payment attempts, authorizations, captures, refunds, and gateway references as supplied. | Export representation and status detail depend on the scenario (`ASM-008`, `OQ-003`). Event scope is open (`OQ-012`). | MIZAN validates files and records and records technical conditions separately (`PR-002`–`PR-004`). |
| **Gateway Settlements input** | Gateway Settlement Reports as synthetic CSV | Settlement batches, dates, gross/net amounts, documented components, and line detail where supplied. | Fee, timing, and adjustment parameters are not invented (`CN-08`, `OQ-014`). Missing line detail is marked unavailable (`PR-012`). | MIZAN validates files and records and marks absent fields unavailable (`PR-002`–`PR-005`, `PR-012`). |
| **Bank Transactions input** | Bank statements / transaction exports as synthetic CSV | Bank credits with amounts, posting dates, narratives, and supplied references. | References may be missing, generic, or truncated (`ASM-013`). Account scope is open (`OQ-011`). | MIZAN validates files and records and records missing narratives as unavailable (`PR-002`–`PR-005`, `PR-014`). |
| **Completeness context** | Supplied input sets and run request | What each input set covers and what period it represents, where supplied. | Formal sign-off is unresolved (`OQ-021`). Period cutoff handling is open (`OQ-023`). | MIZAN records completeness evidence and does not claim formal sign-off (`PR-007`). |

### 8.2 Conceptual Output Boundary

| Output Category | Intended Recipient | Purpose | Evidence Limitations | Represents a Financial Action? |
| :--- | :--- | :--- | :--- | :---: |
| **Validation results** | Data Team; Finance Operations where relevant | Show file-level and record-level pass/fail results and technical conditions. | Reflects supplied inputs; does not prove source data is complete or correct. | No |
| **Stage-level processing outcomes** | Both | Show processing status/outcomes per stage separately from boundary dispositions. | Does not by itself establish reconciliation quality or correctness. | No |
| **Boundary dispositions** | Finance Operations | Record one disposition per eligible unit at each evaluated boundary: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`. | Applies only to the evaluated boundary and declared rules; depends on open matching and eligibility rules (`OQ-004`, `OQ-010`). Timing-exception classification separately depends on `OQ-022`; it does not govern general boundary disposition assignment. | No |
| **Confirmed matches** | Finance Operations | Show relationships supported by evidence under declared rules. | Does not prove financial correctness, bank receipt beyond the evaluated boundary, or absence of source error. | No |
| **Ambiguous candidates** | Finance Operations | Preserve the candidate set and evidence when candidates cannot be distinguished. | Ambiguity remains unresolved; no candidate is selected. | No |
| **Unmatched / Exception outcomes** | Finance Operations | Record unmatched units with a reason category or unresolved marker. | Does not prove loss, fraud, root cause, or missing money. | No |
| **Evidence packets** | Finance Operations | Give traceable evidence for each outcome, including available and missing evidence. | Packet completeness is not evidence sufficiency or correctness (`PR-050`). | No |
| **Investigation support** | Finance Operations | Support human review and initial assessment without automatic decisions. | No cause asserted, no closure, no adjustment; governance authority remains open (`OQ-016`–`OQ-021`). | No |
| **Run history and reprocessing comparison** | Both | Preserve run context (snapshot, period, rule version) and show added, dropped, changed, or regrouped outcomes across runs. | Repeatability and consistency do not prove correctness (`BR-018`, `BR-022`). | No |

`[Verified Fact]` No output represents a financial action, and no output modifies source records (`PD-11`, `BR-020`, `PR-006`).

---

## 9. Trust Boundaries and Data Integrity

- `[Verified Fact]` **Source systems remain authoritative** for their own records (`ASM-013`).
- `[Verified Fact]` **MIZAN preserves source values and provenance.** Original source field values and file/snapshot references are retained, and absent fields are marked unavailable (`BR-002`, `PR-005`, `PR-008`–`PR-016`).
- `[Verified Fact]` **MIZAN must not silently repair or overwrite source data.** Defective rows are surfaced as technical conditions and are not deleted or repaired (`PR-004`, `CN-05`).
- `[Verified Fact]` **Missing or unavailable evidence remains explicitly missing.** Missing evidence must not read as clean data (`BR-022`, `PR-049`, `PR-050`).
- `[Verified Fact]` **MIZAN's derived outcomes are reconciliation assessments, not replacements for source records.** A Confirmed Match applies only to the evaluated boundary and comparison unit (`PD-10`, `BR-013`).
- `[Verified Fact]` **MIZAN must not claim a financial cause without adequate evidence.** Missing records do not prove loss, and differences are not assigned unsupported causes (`BR-014`, `BR-022`, `PR-070`).
- `[Project Decision]` **Read-only source integrity:** MIZAN never issues refunds, posts journal entries, modifies source records, or makes financial adjustments (`PD-11`, `CN-05`, `CN-06`).
- `[Verified Fact]` No authentication, encryption, network security, or access-control guarantee is defined or invented here. Those are not established in current sources.

---

## 10. Responsibility and Ownership Boundaries

| Party | Responsibility Inside and Outside the Boundary | Source |
| :--- | :--- | :--- |
| **Finance Operations** | Owns business review and initial exception investigation. Does not own technical file preparation or pipeline execution. Formal approval and closure authority is not assumed. | `ASM-010`, `PD-03`, `BR-019` |
| **Data Team** | Owns technical input preparation, file validation, local run execution/support, and technical pipeline troubleshooting. Not assigned financial decision, accounting judgment, or correction approval. | `ASM-011`, `PD-04`, `BR-021` |
| **MIZAN** | Performs intake, validation, canonical representation, comparison, Conservative Matching, discrepancy/exception surfacing, evidence assembly, and run history/reprocessing. It does not make financial decisions, execute financial actions, or modify source records. | `PD-11`, `PD-12`, `PD-13`, Product Scope §3 |
| **Source systems and external parties** | Remain authoritative for their records and own payment processing, bank posting, and settlement production. MIZAN does not operate or control them. | `ASM-013`, `PD-11` |

### 10.1 Preserved Governance Open Questions

All below remain `[Open Question]` and unresolved:

| OQ | Preserved Meaning |
| :--- | :--- |
| `OQ-016` | Discrepancy resolution and closure authority. |
| `OQ-017` | Cross-team disagreement ownership. |
| `OQ-018` | Source financial record change approval. |
| `OQ-019` | Delayed payout confirmation and escalation. |
| `OQ-020` | Refund and chargeback review ownership. |
| `OQ-021` | Formal data completeness sign-off. |

`[Verified Fact]` No organizational authority or approval role is assigned by this document.

---

## 11. Boundary Scenarios and Non-Goals

`[Assumption]` The examples below are designed scenario illustrations, not verified real-world incidents (`ASM-002`).

| # | Scenario | What MIZAN Observes | What MIZAN May Report | What MIZAN Must Not Conclude | Responsibility Remaining Outside MIZAN |
| :---: | :--- | :--- | :--- | :--- | :--- |
| 1 | **A captured payment absent from available settlement evidence** | A capture exists in supplied payment records; no matching settlement evidence is found in available settlement input. | The capture is eligible and no settlement evidence supports it; report the unmatched/exception outcome with available and missing evidence. | That the capture was lost, that the gateway failed, or the specific cause. | Finance Operations investigates; final resolution/closure authority is open (`OQ-016`); delayed payout confirmation is open (`OQ-019`). |
| 2 | **A settlement payout absent from bank statement evidence** | A settlement payout exists in supplied settlement reports; no supported bank credit mapping is found in available bank input. | Report no supported bank mapping with the evidence evaluated and the missing evidence. | That funds were not received, that loss occurred, or that the bank is at fault. | Finance Operations investigates; delayed payout confirmation/escalation ownership is open (`OQ-019`). |
| 3 | **A documented gateway fee with an unexplained residual** | A settlement report shows a documented fee component and a gross-to-net difference that remains after documented components. | Report the documented component separately and leave the residual visible as unexplained. | That the residual is another fee, a specific charge, or a vendor error (`CN-08`). | Finance Operations reviews and may seek gateway clarification outside MIZAN. |
| 4 | **A bank reference that is truncated or generic** | A bank credit has a supplied narrative that is incomplete or does not identify a settlement batch. | Report the credit with its supplied narrative and record the reference as limited/unavailable for disambiguation. | A confirmed relationship to a batch from amount or date alone; that the narrative proves a match. | Finance Operations reviews candidate evidence; matching criteria remain open (`OQ-004`). |
| 5 | **An authorization with no capture** | A payment authorization record exists; no capture record exists. | Report the authorization as distinct from a capture; no captured payment is treated as present. | That the customer was charged; that a capture occurred; that an order was paid. | Finance Operations reviews the commercial/payment status; refund and chargeback review ownership is open (`OQ-020`). |
| 6 | **A duplicate source export row** | Two identical or repeated rows appear in a source CSV input. | Report the duplicate row(s) as a technical input condition with source location; keep original rows intact. | That a duplicate capture or duplicate financial event occurred; that financial discrepancy exists from the row alone (`PR-039`, `PR-040`). | Data Team reviews technical export issues; cross-team disagreement ownership is open (`OQ-017`). |
| 7 | **A delayed payout with no approved timing threshold** | A payout exists and timing observations are recorded from available evidence; no approved threshold exists to classify a breach. | Report timing observation(s) from available dates; do not classify a delay breach without an approved rule. | That the payout is late under a business rule, that money is missing, or a specific cause. | Finance Operations reviews; business-approved timing tolerances remain open (`OQ-022`); delayed payout confirmation is open (`OQ-019`). |

### 11.1 Non-Goals at the Boundary

`[Out of Scope]` MIZAN does not:

- operate source systems;
- process payments or move funds;
- issue refunds, post journal entries, or make adjustments;
- correct source records;
- integrate directly with production Gateway, Bank, or OMS;
- replace an ERP or accounting system;
- support COD, Direct Bank Transfers, FX, or multi-currency in current scope;
- close discrepancies automatically;
- determine root cause without adequate evidence.

---

## 12. Open Questions and Constraints

### 12.1 Preserved Open Questions

All remain `[Open Question]` and unchanged.

| OQ | Preserved Meaning | Relevance to Context and Boundaries |
| :--- | :--- | :--- |
| `OQ-003` | Fictional workflow operational details | Affects source record field/status expectations; not yet fixed. |
| `OQ-004` | Exact Conservative Matching rules, tolerance boundaries, ambiguity criteria | Affects what evidence can confirm relationships at boundaries. |
| `OQ-005` | Synthetic dataset volume, schema shapes, discrepancy patterns | Affects input contracts and validation depth. |
| `OQ-006` | Finance Operations interaction model | Affects the user interaction surface; no UI or CLI format assumed. |
| `OQ-008` | Future-scope payment channels | COD and Direct Bank Transfers remain outside current scope. |
| `OQ-009` | Future-scope multi-currency support | FX and multi-currency remain outside current scope. |
| `OQ-010` | Order recognition milestone | Affects eligible orders at the first boundary. |
| `OQ-011` | Number of gateways and bank accounts | Affects source/account scope and grouping complexity. |
| `OQ-012` | Refunds and adjustment event scope | Affects represented record types and expected settlement components. |
| `OQ-014` | Gateway settlement timing and fee parameters | Affects expected settlement behavior without inventing vendor terms. |
| `OQ-015` | Order source of truth system | Affects whether an extra Orders source exists. |
| `OQ-016` | Discrepancy resolution and closure authority | Outside MIZAN; human governance remains open. |
| `OQ-017` | Cross-team disagreement ownership | Outside MIZAN; routing ownership remains open. |
| `OQ-018` | Source financial record change approval | Outside MIZAN; MIZAN never changes source records. |
| `OQ-019` | Delayed payout confirmation and escalation | Outside MIZAN; ownership remains open. |
| `OQ-020` | Refund and chargeback review ownership | Outside MIZAN; ownership remains open. |
| `OQ-021` | Data completeness sign-off | Outside MIZAN; MIZAN records completeness evidence but does not sign off. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds | Constrains delay-breach classification only; timing observations remain possible. |
| `OQ-023` | Period cutoff and in-flight transaction handling | Affects input period boundaries and in-flight treatment. |
| `OQ-024` | Order confirmation vs. payment capture sequence | Affects expected order/capture relationship. |
| `OQ-025` | Investigation status and evidence retention scope | Affects retained investigation context across runs. |

### 12.2 Constraints Preserved

| Constraint | Effect on System Boundary | Source |
| :--- | :--- | :--- |
| Local Developer Tool | No production deployment or external integration in current scope. | `PD-09`, `CN-04` |
| Modular Monolith | Internal design stays in one application; no microservices boundary is introduced here. | `PD-12` |
| Synthetic CSV inputs | Inputs are synthetic CSV files; no live source connection. | `PD-08`, `CN-03` |
| `EGP` only | No FX or multi-currency. | `PD-06`, `CN-02` |
| Online Card Payments only | No COD or Direct Bank Transfers. | `PD-07`, `CN-01` |
| Read-only source integrity | No write or financial action toward source systems. | `PD-11`, `CN-05`, `CN-06` |
| Conservative Matching | No forced confirmation; ambiguity preserved. | `PD-10`, `CN-07` |
| No unsupported vendor assumptions | No invented fees, schedules, formats, or cutoffs. | `CN-08` |
| No real-world performance claims | No empirical performance, ROI, or harm claims. | `CN-09` |

`[Verified Fact]` No Open Question is resolved, downgraded, or closed by this document. Existing meanings are preserved.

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

### Architecture Documentation

- [architecture-overview.md](./architecture-overview.md)

### Governing Standards

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

---

## 14. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/04-architecture/system-context-and-boundaries.md` covering document metadata, purpose and scope, system context, external actors and stakeholders, external systems and source records, system boundary, context diagram, conceptual input/output boundary contracts, trust boundaries, responsibility and ownership boundaries, boundary scenarios and non-goals, open questions and constraints, and references. |
| `2026-12-17` | `Draft / Pending Review` | Documentation / Coding Agent | Refined boundary disposition dependencies to separate matching and eligibility rules (`OQ-004`, `OQ-010`) from timing-exception classification (`OQ-022`). No other content changed. |
