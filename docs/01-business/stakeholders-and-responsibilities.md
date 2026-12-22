# Northstar Commerce — Stakeholders & Responsibilities

## 1. Purpose

This document identifies the stakeholders participating in **Northstar Commerce's** baseline business operations and **MIZAN** reconciliation workflows, defines their responsibilities at a business level, specifies what information or items move between them, and establishes clear boundaries between **Finance Operations** (primary MIZAN users) and the **Data Team** (secondary technical users).

## 2. Scope

**In Scope:**
- Overview of internal and external stakeholders established in the approved MIZAN project documents.
- Stakeholder profiles covering purpose, responsibilities, records/items produced and received, decision scope, and relationship to MIZAN.
- Stakeholder responsibilities mapped across the baseline workflow **Orders → Payments → Gateway Settlements → Bank Transactions**.
- Business handoffs and information flows, explicitly separating financial data handoffs from physical goods delivery.
- Separation between Finance Operations' business investigation responsibilities and the Data Team's technical responsibilities.
- Undefined responsibility boundaries preserved as Open Questions.

**Out of Scope:**
- Creating new departments, job titles, or organizational hierarchy levels.
- Creating a RACI matrix (excluded unless explicitly requested by the Project Owner).
- Deferred payment channels (**Cash on Delivery (COD)** and **Direct Bank Transfers**) and multi-currency / foreign-exchange workflows.
- Detailed step-by-step current-state operational procedures (planned in `docs/01-business/current-state-financial-workflow.md`).
- System architecture, database schemas, application UI/CLI design, or application code.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-22` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

## 4. Context

This document builds directly on the four approved baseline documents: [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), [company-profile.md](./company-profile.md), and [business-context-and-operating-model.md](./business-context-and-operating-model.md).

`[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce company modeled in `EGP` only for **Online Card Payments** along **Orders → Payments → Gateway Settlements → Bank Transactions**. MIZAN is initially a **Local Developer Tool** operating on **Synthetic Financial Data** with **Conservative Matching**.

`[Verified Fact]` *(Project Discovery State)* No real-world organizational charts, job descriptions, or stakeholder interviews exist. All operational responsibilities described below are designed scenario assumptions built from existing baseline documents unless marked as an approved `Project Decision` or `Open Question`.

---

## 5. Main Content

### 5.1 Stakeholder Overview

All established stakeholders in the Northstar Commerce baseline scenario fall into two groups:

| Group | Stakeholder | Role Summary in Scenario | Classification |
| :--- | :--- | :--- | :--- |
| **Internal Stakeholders** | **Northstar Commerce** | Fictional B2C merchant entity operating the storefront, recording commercial orders, and coordinating physical fulfillment. | `Project Decision` / `Assumption` |
| **Internal Stakeholders** | **Finance Operations** | **Primary MIZAN user.** Reviews reconciliation outcomes and investigates unmatched, delayed, duplicated, or inconsistent financial records. | `Project Decision` |
| **Internal Stakeholders** | **Data Team** *(Data Engineers and Data Teams)* | **Secondary technical MIZAN user.** Prepares and validates input files, runs local reconciliation pipelines, and investigates technical data issues. | `Project Decision` |
| **External Stakeholders** | **Customer** | Individual retail shopper placing `EGP` orders, initiating online card payments, and receiving physical deliveries. | `Assumption` |
| **External Stakeholders** | **Payment Gateway** | Receives and processes online card payment requests, relays/records issuer authorization outcomes, processes captures and refunds, computes fees/adjustments, and produces settlement reports and payouts. | `Project Decision` / `Assumption` |
| **External Stakeholders** | **Bank** | Holds Northstar Commerce's corporate `EGP` bank account(s), posts incoming settlement credits, and issues bank statements. | `Project Decision` |
| **External Stakeholders** | **Delivery Provider** | Delivers physical merchandise from Northstar Commerce to the Customer in the baseline scenario *(physical delivery only; no cash collection)*. | `Assumption` |

*(Boundary Note: No additional internal departments, job titles, or management tiers are introduced beyond these seven established stakeholders.)*

---

### 5.2 Stakeholder Profiles

#### 1. Customer (`External` — `Assumption`)
- **Main Purpose in Business Process:** Purchases consumer goods online from Northstar Commerce in `EGP`.
- **Main Responsibilities:** Browses products, provides accurate order/delivery details, submits card payment details at checkout, receives delivered parcels, and initiates cancellations or return requests when needed.
- **Information / Records Created or Provided:** Order checkout selections, card payment submission at checkout, and cancellation/return requests.
- **Information Received or Used:** Product pricing, order confirmation updates, payment status feedback (approved/declined), delivery updates, and physical goods.
- **Decisions They Can Make:** Whether to place an order, whether to retry after a declined payment attempt, and whether to request an order cancellation or return within merchant terms.
- **Relationship with MIZAN:** The Customer does **not** interact directly with MIZAN. In the initial project scope, customer activity is represented strictly through synthetic order and payment records (`Synthetic Financial Data`), not real personal data.

#### 2. Northstar Commerce (`Internal` — `Project Decision` / `Assumption`)
- **Main Purpose in Business Process:** Operates the fictional Egyptian B2C e-commerce storefront, manages commercial orders, and coordinates parcel dispatch to customers.
- **Main Responsibilities:** Publishes product catalog and `EGP` pricing, records customer orders, initiates checkout handoff to the payment gateway, updates operational order statuses, handles operational cancellation/return intake, and hands packed parcels to the delivery provider.
- **Information / Records Created or Provided:** Commercial **Order records** (order IDs, timestamps, item totals, shipping/discounts, order status, and operational cancellation/return records) and fulfillment dispatch instructions.
- **Information Received or Used:** Customer order requests, payment status updates from the payment gateway, delivery completion updates, and settlement/bank reports for business visibility.
- **Decisions They Can Make:** Operational order-processing decisions (such as accepting, confirming, or dispatching customer orders and logging cancellation or return requests). Formal approval authority for commercial refunds, chargebacks, and source-record financial adjustments is **not** assumed here and remains open (`OQ-018`, `OQ-020`).
- **Relationship with MIZAN:** Originating source of internal **Orders** data (`Order Management System` category). Does not act as the primary reconciliation investigator (that role belongs to Finance Operations).

#### 3. Finance Operations (`Internal` — **Primary MIZAN User** — `Project Decision`)
- **Main Purpose in Business Process:** Reviews financial completeness and consistency across Northstar Commerce's commercial sales, gateway payments, settlement batches, and corporate bank deposits, and conducts initial exception investigation.
- **Main Responsibilities:** Reviews reconciliation comparisons across stages, inspects unmatched or inconsistent transactions, traces supporting evidence across source records, assesses whether gaps appear to reflect timing differences, expected fee/refund activity, or unresolved anomalies, and prepares escalation or follow-up notes.
- **Information / Records Created or Provided:** Initial investigation notes, assessment findings, and escalation requests to external parties or internal teams *(created outside MIZAN unless investigation-tracking features are later specified)*.
- **Information Received or Used:** MIZAN reconciliation summaries, matched transaction groups, flagged discrepancies, traceable source evidence (`Orders`, `Payments`, `Gateway Settlements`, `Bank Transactions`), and Data Team pipeline readiness confirmations.
- **Decisions They Can Make:** Performing initial investigation and business assessment of flagged exceptions and recommending next follow-up steps. Formal approval authority—including whether a discrepancy is acceptable or closed (`OQ-016`), cross-team dispute tie-breaking (`OQ-017`), source-record corrections (`OQ-018`), delayed payout confirmation (`OQ-019`), and refund/chargeback governance (`OQ-020`)—is not assumed and remains unresolved.
- **Relationship with MIZAN:** **Primary business user.** Consumes MIZAN's reconciliation results and traceable evidence to investigate exceptions (`OQ-006` leaves the exact interface mechanism open for Product Discovery).

#### 4. Data Team (`Internal` — **Secondary Technical User** — `Project Decision`)
- **Main Purpose in Business Process:** Enables reliable, repeatable ingestion and processing of financial data across independent source formats into MIZAN.
- **Main Responsibilities:** Prepares financial input files (initially synthetic financial datasets), validates file structure and data quality, executes or supports local reconciliation runs, troubleshoots ingestion/parsing/technical pipeline errors, and maintains reproducibility.
- **Information / Records Created or Provided:** Prepared/validated input datasets, technical validation logs, local run execution logs, and technical diagnostic reports on data-quality or pipeline failures.
- **Information Received or Used:** Raw or synthetic data exports (`Orders`, `Payments`, `Gateway Settlements`, `Bank Transactions`), pipeline error outputs, and technical data-issue reports flagged during Finance Operations reviews.
- **Decisions They Can Make:** Technical choices regarding input file validation checks, local run execution troubleshooting, and reporting technical data defects—without making accounting judgements or altering underlying financial facts.
- **Relationship with MIZAN:** **Secondary technical user.** Operates and validates the Local Developer Tool and data inputs so Finance Operations receives trustworthy reconciliation outputs.

#### 5. Payment Gateway (`External` — `Project Decision` / `Assumption`)
- **Main Purpose in Business Process:** Processes Northstar Commerce's online `EGP` card payment requests and settles captured funds in bulk batches.
- **Main Responsibilities:** Receives and processes card payment requests, routes authorization requests through card networks to the relevant card issuer, communicates and records the issuer's authorization or decline outcome, processes captures and refunds, tracks transaction statuses, computes processing fees and adjustments, generates periodic settlement reports, and initiates net `EGP` payouts to Northstar Commerce's bank.
- **Information / Records Created or Provided:** **Payment records** (attempts, relayed authorization/decline outcomes, captures, refunds, gateway transaction IDs, timestamps) and **Gateway Settlement records** (batch IDs, settlement dates, included payments/refunds, gross-to-net fee deductions, adjustments, net payout amounts).
- **Information Received or Used:** Checkout payment requests, merchant order references, and capture/refund instructions.
- **Decisions They Can Make:** Operational gateway processing controls (such as gateway validation checks, risk holds, and settlement batch timing or fee calculations under applicable merchant agreements). **Card authorization decisions themselves are made by the relevant card issuer through the card network—the gateway is not the independent authority that approves every card payment; it communicates and records the issuer's outcome.**
- **Relationship with MIZAN:** External source of **Payments** and **Gateway Settlements** records; has no direct interaction with MIZAN.

#### 6. Bank (`External` — `Project Decision`)
- **Main Purpose in Business Process:** Maintains Northstar Commerce's corporate `EGP` bank account(s) and records incoming settlement deposits and account movements.
- **Main Responsibilities:** Operates Northstar Commerce's corporate account(s) under applicable banking rules, receives incoming net settlement transfers from the payment gateway, executes interbank clearing and account posting, records `EGP` credits/debits, and issues official corporate bank statements.
- **Information / Records Created or Provided:** **Bank Transactions** (corporate bank statement lines with bank transaction IDs, `EGP` credit/debit amounts, posting dates, and transfer reference narratives).
- **Information Received or Used:** Incoming interbank payout instructions from the payment gateway's settlement bank.
- **Decisions They Can Make:** Operational banking execution governed by institutional banking rules and agreements (such as applying interbank clearing cutoffs, determining bank posting dates, and processing or returning transfers under banking schedules). Does not exercise financial approval authority over Northstar's internal reconciliation exceptions.
- **Relationship with MIZAN:** External source of authoritative **Bank Transactions**; has no direct interaction with MIZAN.

#### 7. Delivery Provider (`External` — `Assumption`)
- **Main Purpose in Business Process:** Transports physical merchandise from Northstar Commerce to the Customer in the baseline Online Card Payments scenario.
- **Main Responsibilities:** Collects fulfilled parcels from Northstar Commerce, delivers goods to customers, and reports parcel delivery or return status. *(Explicitly handles physical logistics only; does **not** collect cash or process financial settlements because COD is deferred out of baseline scope.)*
- **Information / Records Created or Provided:** Shipment tracking statuses and delivery confirmation or failed-delivery return notices.
- **Information Received or Used:** Fulfillment pickup requests, customer delivery address details, and physical parcels.
- **Decisions They Can Make:** Operational delivery routing, delivery attempt scheduling, and returning undeliverable parcels to Northstar Commerce.
- **Relationship with MIZAN:** **No direct financial record feed in the active baseline** (`Orders → Payments → Gateway Settlements → Bank Transactions`), unless delivery confirmation is later chosen as the order recognition milestone (`OQ-010`).

---

### 5.3 Responsibilities Across the Business Workflow

The table below maps stakeholder responsibilities across the four approved baseline stages plus MIZAN reconciliation support:

| Workflow Stage | Operational Activity | Responsible Actor(s) | Financial / Operational Records Provided | Related MIZAN Role |
| :--- | :--- | :--- | :--- | :--- |
| **1. Orders** | Customer places `EGP` order; Northstar Commerce records, confirms/cancels, and arranges fulfillment; Delivery Provider delivers physical goods. | **Customer** (orders), **Northstar Commerce** (order processing/fulfillment), **Delivery Provider** (physical parcel delivery) | **Order records** (from Northstar Commerce); delivery confirmation (from Delivery Provider, operational only). | **Data Team** prepares/validates Order inputs; **Finance Operations** uses Order records as commercial baseline (`OQ-010`). |
| **2. Payments** | Customer submits online card payment; Payment Gateway receives/processes request, relays card-issuer authorization outcome via card network, and processes captures and refunds. | **Customer** (submits payment), **Payment Gateway** (processes request, relays issuer outcome, executes captures/refunds) | **Gateway Payment records** (attempts, authorization/capture statuses, refunds, timestamps from Payment Gateway). | **Data Team** prepares/validates Payment inputs; **Finance Operations** compares `Orders ↔ Payments`. |
| **3. Gateway Settlements** | Payment Gateway groups eligible captures and refunds, deducts gateway fees/adjustments, closes a settlement batch, and issues a settlement report. | **Payment Gateway** | **Gateway Settlement records** (batch ID, constituent transactions, gross total, fees, adjustments, net `EGP` payout, settlement date). | **Data Team** prepares/validates Settlement inputs; **Finance Operations** compares `Payments ↔ Gateway Settlements`. |
| **4. Bank Transactions** | Payment Gateway sends net `EGP` payout; Bank clears and posts funds to Northstar's corporate account and issues bank statements. | **Payment Gateway** (initiates payout), **Bank** (posts credit & issues statement) | **Bank Transactions** (bank transaction ID, `EGP` credit amount, posting date, bank reference from Bank). | **Data Team** prepares/validates Bank inputs; **Finance Operations** compares `Gateway Settlements ↔ Bank Transactions`. |
| **Reconciliation & Investigation** | Loading validated exports into MIZAN, running Conservative Matching, and investigating exceptions. | **Data Team** (technical input prep & run execution), **Finance Operations** (business review & exception investigation) | Validated input datasets & technical logs (**Data Team**); investigation notes & escalation decisions (**Finance Operations**). | **MIZAN** surfaces deterministic matches, discrepancies, and traceable source evidence; humans retain business decisions. |

---

### 5.4 Business Handoffs and Information Flow

The table below tracks key handoffs across the baseline scenario, explicitly separating **financial data/fund handoffs** from **physical goods delivery**.

| From Whom? | To Whom? | What Information or Item Is Transferred? | Workflow Stage | Handoff Type | Why This Handoff Is Important? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Customer** | **Northstar Commerce** | Order request (items, quantities, `EGP` total, customer/shipping details) | `Orders` | Commercial Data | Establishes the commercial order record that downstream payments must satisfy. |
| **Customer** | **Payment Gateway** | Online card payment details & checkout payment request | `Payments` | Payment Instruction | Initiates card authorization and capture outside Northstar's direct card handling. |
| **Payment Gateway** | **Northstar Commerce** | Payment attempt outcome (authorized, declined, captured, or refunded) + gateway transaction reference | `Payments` | Financial Event Data | Signals whether an order has a captured payment vs. failed/unpaid status and links order IDs to gateway IDs. |
| **Northstar Commerce** | **Delivery Provider** | Packed physical parcel + customer delivery instructions *(no cash-collection instruction)* | Fulfillment *(Operational)* | **Physical Goods Delivery** *(Non-Financial)* | Transfers physical custody of goods for customer delivery; **must not be confused with payment settlement**. |
| **Delivery Provider** | **Customer** | Physical merchandise parcel | Delivery *(Operational)* | **Physical Goods Delivery** *(Non-Financial)* | Completes physical order fulfillment; generates no bank or gateway settlement entry in the baseline flow. |
| **Delivery Provider** | **Northstar Commerce** | Delivery completion or failed-delivery return status | Delivery *(Operational)* | Operational Status | Informs merchant order completion or potential cancellation/refund need (`OQ-010`). |
| **Payment Gateway** | **Northstar Commerce** | Periodic Gateway Settlement Report (batch ID, included payments/refunds, gross total, fees, adjustments, net `EGP` payout) | `Gateway Settlements` | Financial Record Data | Explains which individual captures/refunds make up a bulk payout and accounts for fee/adjustment deductions. |
| **Payment Gateway** | **Bank** | Net `EGP` settlement payout funds + interbank transfer reference | `Gateway Settlements` → `Bank Transactions` | **Settlement Funds Transfer** | Moves actual cash from the gateway into Northstar's corporate bank account. |
| **Bank** | **Northstar Commerce** | Corporate bank statement (`Bank Transactions`: credit amounts, posting dates, bank references) | `Bank Transactions` | Authoritative Financial Data | Provides independent bank proof that settlement funds actually arrived in Northstar's account. |
| **Northstar Commerce / Gateway / Bank Exports** | **Data Team** | Source exports (initially Synthetic Financial Data representing Orders, Payments, Settlements, Bank Transactions) | Reconciliation Prep | Technical Data Input | Consolidates raw records from independent systems for validation prior to reconciliation. |
| **Data Team** | **MIZAN** *(Local Developer Tool)* | Validated, formatted financial input datasets | Reconciliation Execution | Technical Data Input | Ensures MIZAN receives structurally valid inputs for repeatable Conservative Matching runs. |
| **MIZAN** | **Finance Operations** | Reconciliation results (confirmed matches, unmatched/delayed/duplicated/inconsistent flags, traceable source evidence) | Investigation | Reconciliation Output | Gives Finance Operations an auditable starting point to investigate discrepancies without guessing. |
| **Finance Operations** | **Data Team** | Suspected data-format, missing-export, or ingestion anomalies discovered during review | Investigation Support | Technical Escalation | Separates technical pipeline bugs (owned by Data Team) from genuine financial exceptions (investigated by Finance Operations). |

---

### 5.5 Finance Operations and MIZAN

`[Project Decision]` **Finance Operations** is MIZAN's primary user.

#### What Finance Operations Reviews and Compares
`[Assumption][ASM-010]` Finance Operations reviews MIZAN reconciliation outputs across the three consecutive links of the baseline flow:
1. **Orders vs. Payments:** Checking whether active/confirmed orders have valid captured `EGP` payments, and identifying declined, multiple, duplicate, cancelled, or missing payments.
2. **Payments vs. Gateway Settlements:** Checking whether captured payments and refunds appear in settlement batches, checking settlement timing lag, and confirming how gross captured amounts relate to net payouts after fees and adjustments.
3. **Gateway Settlements vs. Bank Transactions:** Checking whether finalized gateway net payouts appear as `EGP` credits on Northstar Commerce's bank statements (whether `1:1`, split `1:N`, or grouped `N:1`) for the expected net amounts.

#### How Finance Operations Handles Outcomes
- **When Records Match:** `[Assumption][ASM-010]` Finance Operations gains verified confidence across the matched stages (for example, confirming an order's payment was captured, included in a settlement batch, and deposited in the bank) and focuses investigation time on exceptions rather than manual spreadsheet cross-checking.
- **When Records Are Missing, Delayed, Duplicated, or Inconsistent:** `[Assumption][ASM-010]` Finance Operations performs initial investigation and business assessment using MIZAN's traceable evidence to evaluate whether a difference appears related to normal operational timing (such as clearing/posting delays across Egyptian weekends), expected gateway fee deductions or refunds, duplicate customer retries, or an unresolved discrepancy needing formal review or escalation. Unexplained discrepancies remain transparently documented as unresolved until evidence explains them.

#### What MIZAN Provides vs. What Remains Under Human Control
- **What MIZAN Provides:** Deterministic comparison under **Conservative Matching**, explicit separation of confirmed matches from ambiguous or unmatched items, and traceable links back to original record IDs, amounts, dates, and batch memberships.
- **What MIZAN Must Never Do:** `[Project Decision]` MIZAN **must not automatically alter source financial records**, post accounting journal entries, issue customer refunds, or make financial adjustments.
- **What Remains Under Human Control:** Operational investigation and initial assessment rest with Finance Operations (`ASM-010`), while formal approval authorities—discrepancy acceptance or resolution closure (`OQ-016`), cross-team dispute tie-breaking (`OQ-017`), source financial record corrections (`OQ-018`), delayed payout confirmation/escalation (`OQ-019`), and refund/chargeback review ownership (`OQ-020`)—remain under human governance and are open for Project Owner definition.

---

### 5.6 Data Team Responsibilities

`[Project Decision]` The **Data Team** (`Data Engineers and Data Teams`) serves as MIZAN's secondary technical user group.

`[Assumption][ASM-011]` The Data Team's responsibilities focus strictly on technical data readiness, pipeline execution, and reliability—kept separate from Finance Operations' financial investigation decisions:
1. **Preparing Financial Data Inputs:** Preparing and organizing export files from the four conceptual sources (`Orders`, `Payments`, `Gateway Settlements`, `Bank Transactions`)—initially generated or curated as **Synthetic Financial Data**.
2. **Validating Input Files:** Verifying that input files meet structural expectations (required fields present, valid `EGP` numeric formatting, readable timestamps, non-corrupted files) before running reconciliation.
3. **Supporting Local Reconciliation Runs:** Operating and maintaining the MIZAN **Local Developer Tool** runtime and executing scheduled or on-demand local reconciliation runs.
4. **Investigating Technical Data Issues:** Diagnosing technical anomalies such as failed file ingestion, truncated CSV/JSON exports, duplicate file imports caused by pipeline re-runs, encoding mismatches, or timestamp parsing errors.
5. **Supporting Reliability and Repeatability:** Ensuring reconciliation runs are reproducible, idempotent, and backed by intact source input logs so Finance Operations can trust the completeness and consistency of run outputs.

**Strict Role Boundary:** The Data Team does **not** perform financial exception assessments, decide whether a financial variance is acceptable or approved for closure (`OQ-016`), rewrite financial amounts to force matches, or govern refund/chargeback reviews (`OQ-020`).

---

### 5.7 Responsibility Boundaries and Open Questions

Because Northstar Commerce is a fictional discovery scenario without real-world governance charters, several ownership and approval boundaries remain intentionally undefined. Rather than guessing, these gaps are preserved below as Open Questions for future discovery and Project Owner decision:

| Open Question ID | Undefined Responsibility Boundary | Why It Matters | Target Resolution Document |
| :--- | :--- | :--- | :--- |
| `OQ-016` | **Who approves a financial discrepancy resolution or decides that a discrepancy is acceptable for closure?** (For example, Finance Operations analyst initial assessment vs. formal senior approval for variance acceptance or write-off closure.) | Separates initial investigation assessment from formal discrepancy approval and audit/sign-off controls. | `01-business/business-requirements.md`, `03-product/product-requirements.md` |
| `OQ-017` | **Who owns the final decision when Finance Operations and the Data Team disagree** on whether a discrepancy is a technical data defect versus a genuine business/financial anomaly? | Prevents stalled investigations when source data quality vs. external processor error is disputed. | `01-business/business-requirements.md`, `09-decisions/risk-assessment.md` |
| `OQ-018` | **Who approves changes or adjustments to source financial records** (for example, correcting an erroneous internal Order status or recording an adjustment entry when an upstream error is confirmed)? | Protects source financial integrity and ensures clear change-authorization boundaries. | `01-business/business-requirements.md`, `07-reliability-security/audit-and-operational-traceability-design.md` |
| `OQ-019` | **Who is responsible for confirming a delayed gateway payout** and escalating unresolved settlement or deposit delays to the Payment Gateway or Bank? | Establishes operational ownership for aging unsettled captures and unposted payouts. | `01-business/current-state-financial-workflow.md`, `01-business/business-requirements.md` |
| `OQ-020` | **Who owns the process for reviewing refunds, partial refunds, and chargebacks** across Northstar Commerce's commercial operations and Finance Operations? | Refund and dispute handling spans customer service/order operations and settlement deductions (`OQ-012`). | `01-business/current-state-financial-workflow.md`, `01-business/business-requirements.md` |
| `OQ-021` | **Who signs off on periodic data completeness before Finance Operations relies on a reconciliation run** (Data Team technical validation only, or joint Finance Operations confirmation)? | Ensures reconciliation gaps are not investigated on incomplete source exports. | `01-business/business-requirements.md`, `07-reliability-security/reliability-and-recovery-design.md` |

---

## 6. Assumptions, Decisions, and Open Questions

Per [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), established Project Decisions, Scenario Assumptions, Open Questions, and Out-of-Scope items are clearly separated below.

### 6.1 Project Decisions (Baseline & Project Rules)

- `[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce scenario (`EGP` only).
- `[Project Decision]` **Online Card Payments through a Payment Gateway** is the sole active baseline payment channel; **COD** and **Direct Bank Transfers** are deferred.
- `[Project Decision]` Baseline business workflow: **Orders → Payments → Gateway Settlements → Bank Transactions**.
- `[Project Decision]` **Finance Operations** is the primary MIZAN user; **Data Engineers and Data Teams** (`Data Team`) are secondary technical users.
- `[Project Decision]` MIZAN is initially a **Local Developer Tool** using **Synthetic Financial Data**, built as a **Modular Monolith** enforcing **Conservative Matching**.
- `[Project Decision]` **Read-Only Source Integrity Rule:** MIZAN **must not automatically change source financial records or make financial adjustments** *(separated from `ASM-010` so software boundary rules are classified as a Project Decision rather than an assumption)*.

### 6.2 Scenario Assumptions

| ID | Statement | Rationale | Impact if Invalidated |
| :--- | :--- | :--- | :--- |
| `ASM-002` | *(Reused from `DOCUMENTATION_INDEX.md`)* Northstar Commerce has no verified real-world operational problems; reconciliation gaps are designed scenario cases used to test MIZAN. | Preserves discovery honesty while giving Finance Operations realistic exception cases to investigate. | Scenario test cases would shift if different fictional failure conditions were chosen. |
| `ASM-004` | *(Reused from `company-profile.md`)* Northstar Commerce sells physical retail goods directly online (no B2B, POS, or marketplace payouts). | Keeps Northstar Commerce's commercial responsibilities focused on direct B2C order fulfillment. | Marketplace or B2B stakeholders would need to be added later. |
| `ASM-007` | *(Reused from `business-context-and-operating-model.md`)* Baseline order operations span order creation, confirmation, payment processing/capture, fulfillment, and delivery, with non-linear cancellations/returns. | Anchors handoffs between Customer, Northstar Commerce, Payment Gateway, and Delivery Provider. | Changing fulfillment/capture order changes handoff timing. |
| `ASM-008` | *(Reused from `business-context-and-operating-model.md`)* Synthetic gateway data represents Payment Attempt, Authorization, Capture, and Refund events/statuses distinctly. | Supports clear responsibility boundaries for failed attempts, uncaptured auths, captures, and refunds. | Simplified gateway feeds would reduce intermediate event handoffs. |
| `ASM-009` | *(Reused from `business-context-and-operating-model.md`)* Gateways bundle eligible captures, refunds, fees, and adjustments into periodic net `EGP` settlement batches posted by the Bank after clearing lag. | Explains why Payment Gateway and Bank handoffs differ in timing and granularity. | Direct 1:1 non-netted payouts would simplify settlement handoffs. |
| `ASM-010` | Finance Operations performs human reconciliation review and initial exception investigation across `Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, and `Gateway Settlements ↔ Bank Transactions`. | Defines Finance Operations' human investigation activity in the scenario without inventing formal approval powers (`OQ-016`–`OQ-020`). *(MIZAN's no-automatic-mutation rule is separated into Section 6.1 as a `Project Decision`.)* | Adjusting investigation workflows or introducing formal approval gates changes downstream product workflow rules (`03-product/`). |
| `ASM-011` | The Data Team owns technical input preparation, file validation, local reconciliation run execution, and technical pipeline troubleshooting, separate from Finance Operations' business decisions. | Prevents role ambiguity between engineering operations and financial governance. | In a single-person local developer context, one operator may wear both hats conceptually while preserving logical role separation. |
| `ASM-012` | Delivery Provider participates exclusively in physical goods delivery and parcel delivery status reporting in the baseline scenario, without cash collection or settlement duties. | Keeps physical delivery strictly distinct from financial settlement while COD remains deferred (`OQ-008`). | Adding COD later would introduce cash-collection and remittance responsibilities for couriers. |

### 6.3 Open Questions

Reused existing IDs (`OQ-006`, `OQ-010`–`OQ-015`) remain tracked in prior documents; new stakeholder-responsibility boundary questions introduced in this document are tracked in Section `5.7` (`OQ-016` through `OQ-021`):

- **Carried Open Questions Relevant to Stakeholder Scope:**
  - `OQ-006` (`DOCUMENTATION_INDEX.md`): How Finance Operations will interact with MIZAN (no Typer CLI assumption; no web dashboard approved).
  - `OQ-010` (`company-profile.md`): Which order lifecycle milestone establishes an active order baseline (determines whether Delivery Provider confirmation affects reconciliation eligibility).
  - `OQ-011` (`company-profile.md`): Single vs. multiple payment gateways and `EGP` corporate bank accounts.
  - `OQ-012` (`company-profile.md`): Exact scope of cancellations, refunds, partial captures, and chargebacks in the initial scenario.
  - `OQ-014` (`business-context-and-operating-model.md`): Illustrative gateway settlement timing cadence and fee/adjustment structure.
  - `OQ-015` (`business-context-and-operating-model.md`): Whether OMS is the sole internal source for `Orders` or whether a separate accounting/ERP ledger exists.
- **New Open Questions Introduced Here:** `OQ-016` (discrepancy resolution approval), `OQ-017` (cross-team disagreement ownership), `OQ-018` (source financial record change approval), `OQ-019` (delayed gateway payout confirmation/escalation ownership), `OQ-020` (refund & chargeback review ownership), and `OQ-021` (periodic data-completeness sign-off before Finance review).

### 6.4 Out of Scope

- `[Out of Scope]` RACI responsibility matrices (not created unless explicitly requested by the Project Owner).
- `[Out of Scope]` Job titles, staffing headcounts, reporting lines, or organizational sub-departments.
- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **Multi-currency / FX** stakeholder workflows.
- `[Out of Scope]` Technical architecture, database schemas, API/CLI specifications, or application code.

---

## 7. References

1. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Central workspace navigation, documentation roadmap, and baseline project decisions (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
2. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Documentation principles, epistemic classification, standard structure, traceability conventions, and review/approval rules (`OQ-001`–`OQ-002`).
3. [company-profile.md](./company-profile.md) (`Approved`) — Approved fictional company profile, payment channel baseline (`EGP` Online Card Payments), actor identification, and conceptual systems context (`ASM-002`–`ASM-006`, `OQ-008`–`OQ-013`).
4. [business-context-and-operating-model.md](./business-context-and-operating-model.md) (`Approved`) — Baseline business operating model, stage lifecycles, normal variations, timestamps, and MIZAN business context (`ASM-007`–`ASM-009`, `OQ-014`–`OQ-015`).

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/01-business/stakeholders-and-responsibilities.md` (`Pending Review`), defining internal/external stakeholder overview, profiles for all seven established actors, stage-by-stage workflow responsibilities, business vs. physical handoffs, separated Finance Operations and Data Team responsibilities, and boundary Open Questions (`OQ-016`–`OQ-021`). |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined Payment Gateway profile so card authorization decisions are attributed to card issuers via card networks rather than the gateway; separated MIZAN's non-mutation rule (`Project Decision`) from Finance Operations human review (`ASM-010`); updated Customer profile to remove unsupported anonymization wording and clarify synthetic data representation; clarified operational vs. initial investigation vs. formal approval boundaries across Northstar Commerce, Finance Operations, and Bank (`OQ-016`–`OQ-020`); and updated `business-context-and-operating-model.md` reference status to `Approved`. |
| `2026-12-22` | `Draft` | Documentation / Coding Agent | Documentation reconciliation: corrected stale target-resolution paths in §5.7 to existing documents (`03-product/product-requirements.md`, `09-decisions/risk-assessment.md`, `07-reliability-security/audit-and-operational-traceability-design.md`, `07-reliability-security/reliability-and-recovery-design.md`). All Open Questions remain open and unchanged in meaning. |
