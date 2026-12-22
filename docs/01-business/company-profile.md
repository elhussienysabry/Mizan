# Northstar Commerce — Company Profile

## 1. Purpose

This document introduces **Northstar Commerce**, the fictional Egyptian B2C e-commerce enterprise used as the business case study for the **MIZAN** Financial Reconciliation & Investigation Engine. It establishes the company's fictional operating profile, business model, sales and payment channels, illustrative scale, financial and operational actors, conceptual systems context, and relationship to MIZAN so that downstream Business Discovery documents share a coherent, clearly bounded baseline.

## 2. Scope

**In Scope:**
- High-level company overview, fictional case-study boundaries, and Egyptian B2C e-commerce context.
- Conceptual business model distinguishing revenue events, cash collection, and payment settlement.
- Plausible product portfolio, sales channels, payment channel lifecycles, and illustrative operating scale.
- Identification of key financial and operational actors and conceptual financial record system categories.
- Explanation of how the scenario supports MIZAN reconciliation discovery, along with explicit Project Decisions, Scenario Assumptions, and Open Questions.

**Out of Scope:**
- Detailed business operating model procedures (planned in `docs/01-business/business-context-and-operating-model.md`).
- Detailed stakeholder job descriptions, workflows, or RACI matrices (planned in `docs/01-business/stakeholders-and-responsibilities.md`).
- Step-by-step current-state workflows, pain points (`BP-NNN`), business goals/KPIs, or business requirements (`BR-NNN`).
- Product feature specifications (`03-product/`), software architecture (`04-architecture/`), technical schemas (`06-technical-design/`), vendor selection, or application code.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-22` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

## 4. Context

`[Project Decision]` **Northstar Commerce** is defined for the **MIZAN** project as a fictional Egyptian B2C e-commerce enterprise—not a representation of any real-world operating company. It serves strictly as a realistic case-study scenario for exploring financial reconciliation and investigation workflows.

`[Verified Fact]` *(Project Discovery State)* In accordance with [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) and [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md):
- No stakeholder interviews, real financial statements, or empirical company metrics have been collected.
- Northstar Commerce's operational processes and potential financial discrepancies have not yet been fully defined or verified.
- All scenario characteristics introduced in this profile are explicitly labeled as `Project Decision`, `Scenario Assumption` (`Assumption`), or `Open Question` and must never be treated as verified real-world facts.

---

## 5. Main Content

### 5.1 Company Overview

- **Company Name:** `[Project Decision]` **Northstar Commerce** (fictional enterprise case study; not an actual operating business).
- **Country & Operating Market:** `[Project Decision]` Egypt — operating in the domestic Egyptian B2C online retail market.
- **Initial Scenario Currency:** `[Project Decision]` Egyptian Pounds (`EGP`) only for the initial scenario; multi-currency support is deferred to future scope (`OQ-009`).
- **Business Type:** `[Project Decision]` Mid-sized Business-to-Consumer (B2C) e-commerce retailer.
- **General Business Description:** `[Assumption]` Northstar Commerce sells consumer physical goods online directly to individual shoppers across Egypt, processes customer orders through digital commerce channels, relies on external payment processors and banking institutions for fund collection and settlement, and coordinates fulfillment to retail customers.
- **Intended Customer Segments:** `[Assumption]` Individual retail consumers across Egypt purchasing everyday consumer goods online for personal or household use (predominantly urban and metropolitan retail shoppers, without introducing specialized B2B wholesale accounts or corporate credit terms).

### 5.2 Business Model

#### How Northstar Commerce Sells and Generates Revenue
- `[Assumption]` **Direct Online Retail Model:** Northstar Commerce operates as a direct retail merchant (buying/holding inventory and selling directly to end consumers rather than operating a multi-vendor third-party marketplace).
- `[Assumption]` **Revenue Generation:** Revenue is generated through the retail sale of physical merchandise to consumers (item selling price plus any customer-billed delivery fees, reduced by order cancellations, customer returns, refunds, and promotional discounts).

#### Relationships with Customers, Payment Providers, and Operational Parties
- **Customers:** Place online orders, submit electronic card payments at checkout via a payment gateway (baseline channel), and may cancel or return orders.
- **Payment Providers / Gateways:** Process online customer payment authorizations, captures, and refunds; deduct agreed processing fees or commissions (or bill separately); and remit net settlement payouts in `EGP` to Northstar Commerce's bank accounts according to settlement schedules.
- **Banks:** Hold Northstar Commerce's merchant operating accounts, receive incoming gateway settlement payouts, process bank charges/reversals, and produce authoritative bank statement entries.
- **Delivery / Logistics Providers:** Fulfill physical shipments to retail customers. *(Note: Cash-collection and remittance intermediation for Cash on Delivery is deferred to future scope and is not part of the active baseline reconciliation flow.)*

#### Revenue vs. Cash Collection vs. Payment Settlement

**General Domain Principle (Conceptual Distinction):** In financial reconciliation domain modeling, commercial sales activity, customer cash collection, and bank settlement are distinct economic events that occur at different times, in different systems, and often at different granularities or net amounts *(general domain framing rather than verified empirical claims about Northstar Commerce)*:

| Financial Concept | What It Represents | Typical Timing & Granularity | Primary System Perspective |
| :--- | :--- | :--- | :--- |
| **Revenue / Order Value** | Commercial value of a customer order (merchandise + shipping less discounts, subject to cancellation/return policies). | Recorded at order/fulfillment lifecycle milestones; **1 record per order**. *(Exact accounting recognition trigger remains an Open Question — `OQ-010`.)* | Order Management / Commercial Ledger |
| **Cash Collection / Payment Capture** | Actual payment capture from the customer via online card processing by a payment gateway in the baseline scenario. | Occurs at checkout/authorization-capture; **1 or more payment attempts per order**. *(Other collection mechanisms such as COD or bank transfers are deferred to future scope.)* | Payment Gateway |
| **Payment Settlement (Bank Deposit)** | Net `EGP` cash funds actually deposited into Northstar Commerce's corporate bank account after intermediary holding windows and deductions. | Delayed (`T+N` business days), **frequently batched** across multiple orders/payments, and **net of fees, refunds, or adjustments**. | Settlement Reports & Banking Records |

### 5.3 Products and Sales Channels

#### Plausible Product Category and Portfolio
- `[Assumption][ASM-004]` To keep the case study realistic for a mid-sized Egyptian B2C retailer without introducing unnecessary domain complexity (such as software subscriptions, multi-vendor commission splits, or regulated financial products), Northstar Commerce is modeled as selling **standard physical consumer retail goods**—for example, everyday electronics accessories, home & living items, and personal lifestyle products.
- `[Assumption][ASM-004]` Orders typically contain one or a small number of tangible retail items at moderate consumer basket values, which naturally exercise common reconciliation scenarios such as multi-item orders, cancellations prior to shipment, full or partial returns/refunds, and shipping fee adjustments.

#### Assumed Sales Channels
- `[Assumption]` **Direct Web Storefront (and Companion Mobile Web / App Channel):** Customer orders originate from Northstar Commerce's unified digital storefront feeding a central Order Management System.
- `[Out of Scope]` **Excluded Channel Complexity:** Physical brick-and-mortar Point-of-Sale (POS) stores, third-party marketplace seller payouts, and B2B wholesale invoicing are excluded from this baseline scenario unless explicitly added later by the Project Owner.

### 5.4 Payment Channels

`[Project Decision]` MIZAN's baseline business workflow is **Orders → Payments → Gateway Settlements → Bank Transactions** in `EGP` only.

#### Baseline Payment Channel (Active Initial Scope)

1. **Online Card Payments (via Payment Gateway):** `[Project Decision]` *(Only active baseline payment channel)*
   - *Mechanism:* Customers pay online at checkout in `EGP` using debit or credit cards processed through a third-party payment gateway.
   - *Financial Records Created:* Order record in the Order Management System → Authorization, capture, and refund transaction logs in the Payment Gateway → Periodic batched Gateway Settlement Report (grouping multiple captured payments/refunds and deducting gateway processing fees) → Aggregate net settlement credit entry on the corporate Bank Statement.

#### Deferred / Future-Scope Payment Channels (`[Out of Scope]` for Initial Baseline)

The channels below are **not active baseline workflows** for the initial MIZAN scenario (`[Out of Scope]` for baseline MVP; see `OQ-008`). Their lifecycles are summarized briefly solely to document why they cannot be merged into a single uniform reconciliation model if introduced in future phases:

2. **Cash on Delivery (COD) *(Deferred / Future Scope)*:** `[Out of Scope]` / `[Open Question][OQ-008]`
   - *Lifecycle Summary:* Customers pay cash upon parcel delivery to a courier rather than paying online at checkout, introducing an additional courier collection log and delayed courier remittance cycle (deducting delivery/COD fees and undelivered parcel returns) instead of a payment gateway settlement.
3. **Direct Bank Transfers *(Deferred / Future Scope)*:** `[Out of Scope]` / `[Open Question][OQ-008]`
   - *Lifecycle Summary:* Customers transfer funds directly from their bank account to Northstar Commerce's bank account, appearing directly as credit lines on Banking Records with unstructured transfer narratives and **bypassing Payment Gateway and Gateway Settlement records entirely**.

#### Lifecycle Comparison Across Payment Channels

**General Domain Principle:** Different e-commerce payment channels exhibit distinct intermediaries, timing profiles, and matching structures, so MIZAN must not assume a uniform lifecycle when future channels are evaluated *(conceptual domain comparison, not verified empirical data about Northstar Commerce)*:

| Payment Channel | Scenario Scope Status | Intermediary | Typical Matching Cardinality | Timing Lag to Bank | Fee / Adjustment Behavior |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Online Card Payments** | **Active Baseline** (`Project Decision`) | Payment Gateway | Order ↔ Payment (1:1 or 1:N); Payments → Settlement Batch (N:1); Settlement → Bank Credit (1:1 or N:1) | Short settlement cycle (`T+N` business days) | Gateway commissions/fees, refunds, and chargebacks may be netted from settlements. |
| **Cash on Delivery (COD)** | **Deferred / Future Scope** (`Out of Scope`) | Delivery / 3PL Courier | Order ↔ Delivery Collection (1:1); Collections → Courier Remittance (N:1); Remittance → Bank Credit (1:1) | Longer cycle (delivery lead time + courier remittance cycle) | Delivery fees, COD handling fees, and undelivered/returned parcel adjustments may be netted. |
| **Direct Bank Transfers** | **Deferred / Future Scope** (`Out of Scope`) | None (Customer Bank → Merchant Bank) | Order ↔ Bank Credit directly (1:1, or partial/split transfers) | Transfer clearing time; **no gateway settlement step** | Bank transfer fees may appear separately or reduce received amount; customer references may be noisy. |

### 5.5 Operating Scale

> **Important Epistemic Notice:** `[Assumption][ASM-005]` All scale indicators below are **illustrative scenario assumptions** representing a plausible mid-sized Egyptian B2C e-commerce company. They are **scenario assumptions—not verified company facts or empirical company statistics**—and intentional order-of-magnitude ranges are used to avoid false precision.

| Dimension | Illustrative Mid-Sized Scenario Range (`Assumption`) | Relevance to MIZAN Discovery |
| :--- | :--- | :--- |
| **Daily / Monthly Order Volume** | Hundreds to low thousands of orders per day (low tens of thousands of orders per month) | High enough that manual spreadsheet matching across systems becomes brittle and time-consuming, while remaining practical for local synthetic dataset execution (`Local Developer Tool`). |
| **Average Order Value (AOV)** | Hundreds to low thousands of `EGP` per order | Creates realistic monetary values in the `EGP` baseline where fee deductions, partial refunds, and rounding behavior matter. |
| **Active Product Catalog** | Hundreds to a few thousand active consumer SKUs | Provides realistic order variety without excessive catalog complexity. |
| **Payment & Banking Footprint** | Baseline Payment Gateway and merchant bank account(s) (`OQ-011`) | Supports studying multi-source reconciliation and batched settlement timing across independent records. |
| **Internal Team Scale** | A small Finance Operations team and a small Data / Engineering team | Aligns with MIZAN's primary and secondary user groups without assuming enterprise-scale finance headcount. |

### 5.6 Financial and Operational Actors

The table below identifies the main parties participating in the baseline Northstar Commerce scenario and their high-level financial role. Detailed stakeholder job descriptions, workflows, and responsibilities are intentionally deferred to `docs/01-business/stakeholders-and-responsibilities.md` (`Planned`).

| Actor | Category | High-Level Role in Scenario | Classification |
| :--- | :--- | :--- | :--- |
| **Customers** | External | Place retail orders, submit online card payments via the payment gateway, and trigger cancellations or returns. | `Assumption` |
| **Finance Operations** | Internal *(Primary MIZAN User)* | Review reconciliation outcomes and investigate unmatched, partial, delayed, or inconsistent financial records. | `Project Decision` |
| **Data Engineers / Data Teams** | Internal *(Secondary Technical User)* | Operate local ingestion pipelines, validate data quality, and maintain synthetic/reconciliation tooling. | `Project Decision` |
| **Payment Gateway(s)** | External | Process online card payments, manage refunds/chargebacks, deduct processing fees, and issue settlement payouts/reports (`OQ-011`). | `Project Decision` / `Assumption` |
| **Banks** | External | Maintain Northstar Commerce's corporate `EGP` bank accounts, execute fund postings, and issue authoritative bank transaction records. | `Project Decision` |
| **Delivery / 3PL Couriers** *(COD cash-collection intermediary)* | External *(Deferred / Future Scope)* | Excluded from active baseline financial reconciliation; relevant only if Cash on Delivery (COD) is adopted in a future phase (`OQ-008`). | `Out of Scope` |

### 5.7 Systems Context

In the baseline Northstar Commerce scenario, financial records originate across four **conceptual system categories**. These represent logical data domains for reconciliation study—**not confirmed real-world vendor products or live integrations**.

```mermaid
flowchart LR
    OMS["Order Management System\n(Commercial Order Records)"]
    PG["Payment Gateway\n(Electronic Card Payment Events)"]
    SR["Settlement Records\n(Gateway Payout Batches)"]
    BR["Banking Records\n(Authoritative Bank Statements)"]

    OMS -->|"Orders → Payments"| PG
    PG -->|"Payments → Gateway Settlements"| SR
    SR -->|"Gateway Settlements → Bank Transactions"| BR
```

| Conceptual System Category | Representative Financial Records Generated | Typical Structural Characteristics |
| :--- | :--- | :--- |
| **Order Management System (OMS)** | Order ID, order timestamp, order status (placed, fulfilled, cancelled, returned), gross merchandise total (`EGP`), shipping/discounts, payment method. | Commercial source of truth for what customers ordered; does not confirm bank receipt of funds. |
| **Payment Gateway** | Gateway transaction ID, linked merchant/order reference, authorization/capture/refund status, gross amount (`EGP`), payment timestamp. | Independent processor record of electronic card payment attempts and captures; excludes bank deposit confirmation. |
| **Settlement Records** | Settlement batch ID, payout date, constituent payment/refund references, gross captured total (`EGP`), fee/commission deductions, adjustments, net payout amount. | Bridges individual gateway payments to aggregate bank deposits; introduces batching (`N:1`) and gross-to-net fee differences. |
| **Banking Records** | Bank transaction ID, posting/value date, credit/debit amount (`EGP`), bank account identifier, unstructured/semi-structured transaction narrative or reference. | Authoritative cash movement record; often lacks granular order-level IDs when deposits arrive as batched gateway settlements. |

### 5.8 Relationship to MIZAN

#### Why This Company Scenario Is Useful for Studying Financial Reconciliation
- `[Assumption]` Northstar Commerce provides a grounded, understandable B2C retail context where commercial records, payment processor records, settlement batches, and bank statements are produced by **independent systems** with different identifiers, timestamps, batching rules, and fee deductions.
- `[Project Decision]` Pairing this scenario with **Synthetic Financial Data** and a **Local Developer Tool** allows the project team to design and test **Conservative Matching** behavior—ensuring MIZAN avoids false-positive matches on ambiguous records—before handling sensitive real-world financial records.

#### Relevant Financial Data Flows
- `[Project Decision]` **Core Baseline Flow:** **Orders → Payments → Gateway Settlements → Bank Transactions** (Online Card Payments via Payment Gateway, `EGP` only).
- `[Assumption]` **Baseline Reverse & Adjustment Flows:** Refunds, cancellations, partial captures, split settlements, and gateway fee adjustments within the card-gateway lifecycle (`OQ-012`).
- `[Out of Scope]` **Deferred Future-Scope Flows:** Cash on Delivery (COD) courier remittances and Direct Bank Transfers (`OQ-008`), as well as multi-currency / FX settlements (`OQ-009`).

#### What MIZAN Is Expected to Help Finance Operations Investigate
`[Project Decision]` / `[Assumption]` Without asserting that verified operational problems already exist at Northstar Commerce, MIZAN is intended to support Finance Operations in investigating scenarios such as:
- **Missing Downstream Records:** Orders without corresponding payment captures, captured payments omitted from expected settlement batches, or settlements not reflected in banking records.
- **Unlinked Upstream Records:** Bank deposits or gateway settlements that cannot be linked back to known orders or payment captures.
- **Amount & Fee Discrepancies:** Differences between expected order/payment amounts and net settled or banked amounts (e.g., potential fee over-deductions, partial captures, or unlinked refunds).
- **Timing & Lifecycle Anomalies:** Delayed settlements exceeding expected payout windows, duplicate transaction references, or status conflicts across systems.
- **Ambiguous Candidates:** Transactions that share partial attributes (such as identical amounts on the same date) where **Conservative Matching** intentionally refuses automatic matching and routes the group—with traceable source evidence—for Finance Operations review, including cases that remain genuinely unexplained pending human investigation.

---

## 6. Assumptions and Open Questions

Per [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), baseline decisions, working scenario assumptions, and unresolved questions are strictly separated below.

### 6.1 Project Decisions (Baseline Reference)

The following items are derived from the established baseline project decisions in [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) and explicit scope refinements for this Company Profile:

- `[Project Decision]` MIZAN is a documentation-first **Financial Reconciliation & Investigation Engine**.
- `[Project Decision]` **Northstar Commerce** is the fictional mid-sized Egyptian B2C e-commerce scenario.
- `[Project Decision]` Primary user: **Finance Operations**; secondary technical users: **Data Engineers and Data Teams**.
- `[Project Decision]` Initial baseline workflow: **Orders → Payments → Gateway Settlements → Bank Transactions**.
- `[Project Decision]` Initial baseline payment channel: **Online Card Payments through a Payment Gateway** only (**Cash on Delivery (COD)** and **Direct Bank Transfers** are deferred to future scope).
- `[Project Decision]` Initial scenario currency: **`EGP` only** (multi-currency support is deferred to future scope).
- `[Project Decision]` Initial data & deployment targets: **Synthetic Financial Data** and **Local Developer Tool** (`Modular Monolith`, `Conservative Matching`).

### 6.2 Scenario Assumptions

| ID | Statement | Rationale | Impact if Invalidated |
| :--- | :--- | :--- | :--- |
| `ASM-002` | *(Inherited from `DOCUMENTATION_INDEX.md`)* In the fictional Northstar Commerce scenario, specific operational reconciliation gaps and discrepancies occur across independent financial records and motivate investigation tooling. | Needed to frame the fictional business problem pending formal definition in `01-business/`. | Pain points and scenario test cases would need reframing if another scenario premise were chosen. |
| `ASM-003` | *(Superseded / Promoted to Project Decision)* Initial scenario currency (`EGP` only) is now classified as an explicit `Project Decision` in Section 6.1 rather than a scenario assumption; ID `ASM-003` is preserved and not reassigned. | Avoids ambiguity between currency baseline choice and unverified assumptions while preserving immutable ID history. | Re-evaluating single-currency scope is tracked under `OQ-009`. |
| `ASM-004` | Northstar Commerce sells standard physical consumer retail goods directly through digital storefronts (excluding B2B wholesale, POS stores, and multi-vendor marketplace commissions). | Keeps initial reconciliation flows focused on B2C merchant settlement lifecycles without unrelated marketplace payout rules. | Adding marketplace or POS channels would require additional source system types and settlement rules. |
| `ASM-005` | Northstar Commerce's illustrative operating scale is in the hundreds to low thousands of orders per day (low tens of thousands monthly) at moderate `EGP` basket values—explicitly illustrative rather than empirical company statistics. | Establishes plausible mid-sized B2C scale sufficient to justify automated reconciliation while remaining practical for local synthetic execution. | Significantly higher volumes or enterprise multi-entity structures would shift performance and batching requirements. |
| `ASM-006` | Deferred future payment channels (COD and Direct Bank Transfers) follow fundamentally different financial lifecycles, intermediaries, and timing rules than the baseline Online Card Payments flow. | Prevents future phases from forcing heterogeneous payment methods into a uniform 1:1 gateway settlement template. | Only affects post-baseline expansion if additional channels are later approved under `OQ-008`. |

### 6.3 Open Questions

| ID | Question | Context / Dependency | Target Discovery Document |
| :--- | :--- | :--- | :--- |
| `OQ-008` | **Future-Scope Payment Channels:** Under what phase criteria and priorities should deferred payment channels—specifically **Cash on Delivery (COD)** and **Direct Bank Transfers**—be introduced after the baseline **Online Card Payments** (`Orders → Payments → Gateway Settlements → Bank Transactions`) scenario is completed? | Baseline scope is fixed on Online Card Payments only; deferred channels introduce distinct courier or gateway-bypass lifecycles. | `01-business/business-context-and-operating-model.md`, `03-product/product-vision-and-scope.md` |
| `OQ-009` | **Future-Scope Multi-Currency Support:** What future business or technical triggers would justify expanding MIZAN beyond the initial **`EGP`-only** scenario to support multi-currency transactions or foreign-currency card settlement conversions? | Initial scenario currency is fixed as `EGP` only (`Project Decision`); multi-currency FX rules remain deferred. | `01-business/business-context-and-operating-model.md`, `02-domain/reconciliation-domain-model.md` |
| `OQ-010` | At what lifecycle milestone (order placement, payment capture, shipment, or delivery) should Northstar Commerce treat an order as commercially active/recognized for reconciliation comparison? | Distinguishes expected open/in-flight orders from genuine missing-payment exceptions. | `01-business/current-state-financial-workflow.md`, `02-domain/reconciliation-domain-model.md` |
| `OQ-011` | Within the Online Card Payments baseline, should the initial scenario model a single payment gateway and single corporate `EGP` bank account, or multiple gateways and bank accounts? | Affects settlement batching complexity, account mapping, and synthetic dataset generation. | `01-business/business-context-and-operating-model.md`, `03-product/synthetic-data-requirements.md` |
| `OQ-012` | Which reverse or adjustment events (cancellations, full/partial refunds, chargebacks, split captures) must be covered in the initial Online Card Payments scenario boundary? | Determines how negative/reversal records interact with Conservative Matching. | `01-business/current-state-financial-workflow.md`, `02-domain/discrepancy-and-exception-taxonomy.md` |
| `OQ-013` | What explicit fictional scenario parameters should later define discrepancy frequency, severity, and target KPIs without inventing real-world empirical claims? *(Links to `OQ-007` in `DOCUMENTATION_INDEX.md`.)* | Required before defining scenario pain points (`BP-NNN`) and business goals/KPIs. | `01-business/pain-points-and-business-problems.md`, `01-business/business-goals-and-kpis.md` |

---

## 7. References

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) — Central navigation index, documentation roadmap, baseline project decisions, and seed registers (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) — Documentation principles, integrity rules, epistemic classifications, standard document structure, traceability rules, and approval lifecycle (`OQ-001`–`OQ-002`).
- Downstream `01-business/` documents (all now authored; status as shown):
  - [business-context-and-operating-model.md](./business-context-and-operating-model.md) (`Draft`) — Operating model, lifecycles, timestamps, and business context
  - [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) (`Draft`) — Stakeholder roles and handoffs
  - [current-state-financial-workflow.md](./current-state-financial-workflow.md) (`Draft`) — Current-state financial workflow
  - [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) (`Draft`) — Pain points and business problems (`BP-NNN`)
  - [business-goals-and-kpis.md](./business-goals-and-kpis.md) (`Draft`) — Goals and provisional KPIs
  - [business-requirements.md](./business-requirements.md) (`Draft`) — Business requirements (`BR-NNN`)
  - [assumptions-and-constraints.md](./assumptions-and-constraints.md) (`Draft`) — Project Decisions, Assumptions, Constraints, and Open Questions registers

`[Verified Fact]` The register file exists at `docs/01-business/assumptions-and-constraints.md`. `DOCUMENTATION_INDEX.md` previously listed a different planned filename for it. The canonical naming decision remains `OQ-027` and is not resolved here; this reference points to the file that exists.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/01-business/company-profile.md` introducing Northstar Commerce, fictional scenario boundaries, business model, sales/payment channels, illustrative scale, financial/operational actors, conceptual systems context, relationship to MIZAN, and separated decisions, assumptions, and open questions. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined payment channel scope to establish Online Card Payments via Payment Gateway as the sole active baseline channel while marking COD and Direct Bank Transfers as deferred/future scope; classified `EGP`-only initial currency as a `Project Decision` and deferred multi-currency to `OQ-009`; removed `[Verified Fact]` labels from fictional scenario characteristics and general domain principles; removed non-baseline edges from the Systems Context diagram; and updated `OQ-008` and `OQ-009`. |
| `2026-12-16` | `Approved` | Project Owner | Approved `docs/01-business/company-profile.md` as the baseline Company Profile for Northstar Commerce. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: replaced the stale `Planned` reference list in §7 with links to the documents that now exist, and replaced the non-existent path `assumptions-constraints-and-open-questions.md` with the existing `assumptions-and-constraints.md`, keeping `OQ-027` unresolved. No scenario content, decision, assumption, or Open Question status changed. Project Owner re-review required. |
| `2026-12-22` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Documentation reconciliation: corrected the stale technical design folder reference in §2 from `05-technical-design/` to `06-technical-design/`. No scenario content, decision, assumption, Open Question, or approval status changed. Project Owner re-review required. |
