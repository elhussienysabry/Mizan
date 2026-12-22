# Northstar Commerce — Business Context & Operating Model

## 1. Purpose

This document explains how **Northstar Commerce** operates as a business within the MIZAN case study and how commercial orders turn into payments, gateway settlements, and corporate bank deposits. It gives both Finance Operations and technical readers a shared, plain-language business baseline before downstream documents define detailed stakeholder responsibilities, pain points, domain matching rules, product features, or technical schemas.

## 2. Scope

**In Scope:**
- High-level operating model for Northstar Commerce's baseline **Online Card Payments** workflow (`Orders → Payments → Gateway Settlements → Bank Transactions`) in `EGP`.
- High-level participation of business actors, without detailed job descriptions.
- Conceptual lifecycles for orders, online card payments, gateway settlements, and bank deposits.
- Distinction between business events, financial records, timestamps, and transaction relationships.
- Normal business variations that can arise in this baseline workflow and where MIZAN fits conceptually.
- Separated baseline Project Decisions, Scenario Assumptions, Open Questions, and Out-of-Scope items.

**Out of Scope:**
- Detailed stakeholder roles, responsibilities, or handoff matrices (planned in `docs/01-business/stakeholders-and-responsibilities.md`).
- Formal discrepancy or exception classification taxonomies (planned in `docs/02-domain/discrepancy-and-exception-taxonomy.md`).
- Business pain-point severity estimates, KPIs, or formal business/product requirements (`BP-NNN`, `BR-NNN`, `PR-NNN`).
- Deferred payment channels (**Cash on Delivery (COD)** and **Direct Bank Transfers**) and multi-currency / foreign-exchange workflows.
- Database schemas, software architecture, matching algorithms, synthetic data generation scripts, or application code.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-22` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

## 4. Context

`[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce company created solely as the case-study scenario for **MIZAN**. Its initial active reconciliation baseline covers **Online Card Payments** processed through a payment gateway in Egyptian Pounds (`EGP`) along the workflow **Orders → Payments → Gateway Settlements → Bank Transactions**.

`[Verified Fact]` *(Project Discovery State)* In accordance with [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) and the approved [company-profile.md](./company-profile.md), **all business processes, lifecycle steps, and operational variations described in this document are designed scenario assumptions, not verified facts about any real company.** No real-world interviews, vendor contracts, or historical financial statements exist.

---

## 5. Main Content

### 5.1 Business Operating Model Overview

`[Assumption][ASM-007]` In the baseline Northstar Commerce scenario, everyday B2C e-commerce operations follow seven connected steps:

1. **Customers browse products:** Retail shoppers in Egypt visit Northstar Commerce's online storefront and select physical consumer items priced in `EGP`.
2. **Customers place orders:** A shopper completes checkout and creates an order specifying the items, quantities, delivery details, and total `EGP` amount due.
3. **Northstar processes orders:** Northstar Commerce records the order, prepares the items for fulfillment, and coordinates dispatch.
4. **Customers pay online:** Using the baseline **Online Card Payments** channel, the customer submits card payment details through an external payment gateway.
5. **Orders are delivered:** A delivery provider transports the physical parcel from Northstar Commerce to the customer.
6. **The payment gateway sends settlement reports:** Periodically, the payment gateway groups eligible captured card transactions and refunds, deducts gateway fees or adjustments, and prepares a net `EGP` settlement payout with a settlement report.
7. **The bank receives the settlement money:** The payment gateway transfers the net payout amount to Northstar Commerce's corporate `EGP` bank account, where the bank records the deposit on an official bank statement.

```mermaid
flowchart LR
    C["Customer\n(Browses, Orders, Pays Online)"] -->|"1. Places EGP Order"| NC["Northstar Commerce\n(Processes & Fulfills Order)"]
    C -->|"2. Submits Card Payment"| PG["Payment Gateway\n(Processes & Settles Payments)"]
    NC -->|"3. Dispatches Parcel"| DP["Delivery Provider\n(Delivers Physical Order)"]
    DP -->|"4. Delivers Goods"| C
    PG -->|"5. Sends Settlement Report"| NC
    PG -->|"6. Transfers Net EGP Payout"| B["Bank\n(Credits Merchant Account)"]
    B -->|"7. Issues Bank Statement"| NC
```

### 5.2 Main Business Actors

The table below explains how each main actor participates in the baseline scenario. Detailed job descriptions and organizational responsibilities are intentionally deferred to `docs/01-business/stakeholders-and-responsibilities.md` (`Planned`).

| Actor | Participation in the Baseline Business Process | Classification |
| :--- | :--- | :--- |
| **Customer** | Browses products, places online orders in `EGP`, initiates online card payments at checkout, receives delivered merchandise, and may request cancellations, returns, or refunds. | `Assumption` |
| **Northstar Commerce** | Operates the fictional B2C storefront, records customer orders, manages fulfillment handoff, and maintains internal commercial records. | `Project Decision` / `Assumption` |
| **Finance Operations** | Primary user of MIZAN; reviews reconciliation results across internal and external records and investigates unmatched, delayed, or inconsistent transactions. | `Project Decision` |
| **Payment Gateway** | Receives online card payment requests, returns authorization/decline outcomes, captures funds, processes refunds, calculates fees/adjustments, and issues periodic settlement reports and payouts. | `Project Decision` / `Assumption` |
| **Bank** | Holds Northstar Commerce's corporate `EGP` bank account(s), receives settlement funds from the payment gateway, records account credits/debits, and provides official bank statements. | `Project Decision` |
| **Delivery Provider** | Collects packed merchandise from Northstar Commerce and completes physical parcel delivery to customers. *(In the active baseline, delivery providers handle physical fulfillment only; COD cash collection is deferred out of baseline scope.)* | `Assumption` |
| **Data Team** | Secondary technical user of MIZAN (`Data Engineers and Data Teams`); prepares and validates financial data inputs, runs local reconciliation tooling, and supports pipeline reliability. | `Project Decision` |

### 5.3 Order Lifecycle

`[Assumption][ASM-007]` A typical successful order in the Northstar Commerce scenario passes through six main business stages:

1. **Order Created:** The customer submits checkout. Northstar records the order intent, line items, shipping charges, discounts, and expected `EGP` total. *(At this stage, payment has not necessarily succeeded yet.)*
2. **Order Confirmed:** Northstar accepts the order as valid for processing after initial order and payment checks pass.
3. **Payment Processing:** The order is linked to a card payment request sent to the payment gateway.
4. **Payment Captured:** The payment gateway confirms that the customer's card funds have been captured (claimed for collection).
5. **Order Fulfilled:** Northstar picks, packs, and hands the physical goods over to the delivery provider for shipment.
6. **Order Delivered:** The delivery provider confirms the parcel reached the customer.

**Important Scenario Caveats:**
- **Orders do not always follow one identical linear path.** `[Assumption]` Depending on checkout design and business rules, payment capture may occur before order confirmation, or authorization may happen at checkout while capture happens at dispatch. Likewise, failed payments or pre-shipment cancellations stop an order before fulfillment, while post-delivery returns trigger refunds after `Order Delivered`.
- `[Open Question][OQ-010]` Which exact order lifecycle milestone makes an order eligible as the commercial baseline for reconciliation comparisons remains an Open Question.
- `[Open Question][OQ-012]` Exact cancellation, return, and refund boundaries for the initial scenario remain Open Questions.

### 5.4 Payment Lifecycle

`[Assumption][ASM-008]` Within the baseline **Online Card Payments** channel, the fictional scenario and synthetic gateway data represent customer card payments through six sequential steps and distinct transaction events/statuses:

1. **Customer starts payment:** At checkout, the customer enters card details and submits a request to pay for an order in `EGP`.
2. **Payment gateway receives the request:** The gateway creates a payment attempt record linked to the merchant order reference.
3. **Payment may be authorized or declined:** The card network and issuing bank either approve (**authorize**) the request or reject (**decline**) it due to reasons such as insufficient funds, expired cards, or security checks.
4. **An authorized payment may be captured:** For an authorized payment, the gateway performs a **capture** to confirm the amount to be collected through the payment processing flow (either immediately upon authorization or as a separate step). Capture does **not** mean the money has reached Northstar's bank account.
5. **The gateway records the transaction:** The gateway logs the payment attempt, authorization outcome, capture status, captured amount, and timestamp.
6. **Captured funds go through clearing and settlement:** After capture, funds must still go through clearing and the gateway's settlement process before a payout is deposited into Northstar's bank account.

#### Key Payment Terms Explained

**General Domain Principle:** In card payment processing, the terms below represent distinct payment-domain concepts and must never be treated as interchangeable *(general payment-domain explanation, not a Northstar-specific assumption or verified vendor behavior)*:

| Term | Plain-Language Meaning | Has Money Reached Northstar's Bank Account? |
| :--- | :--- | :--- |
| **Payment Attempt** | Any individual effort by a customer to pay for an order (including failed, timed-out, or retried attempts). One order may have several payment attempts. | **No.** An attempt may fail or be abandoned before authorization or capture. |
| **Authorization** | Approves or reserves the requested card amount on the customer's card. | **No.** **Authorization is NOT proof that money was captured or settled.** An authorization can expire, be voided, or never be captured. |
| **Capture** | Confirms the authorized amount (in full or partially) to be collected through the payment processing flow. | **No.** **Capture does NOT mean that money has reached Northstar's bank account.** Funds must still pass through clearing and settlement before bank deposit. |
| **Refund** | A reversal returning previously captured funds (in full or partially) back to the customer's card. | **Outgoing reduction.** Reduces the net amount owed to Northstar in settlement (or creates a debit/adjustment). |

### 5.5 Gateway Settlement Lifecycle

`[Assumption][ASM-009]` A **settlement** is the process by which a payment gateway calculates what it owes Northstar Commerce and prepares a bulk payout to Northstar's bank account. Rather than transferring money one order at a time, gateways typically group transactions into a **settlement batch**:

- **Captured payments:** Successful card captures eligible for that payout window are summed as positive incoming funds.
- **Refunds:** Processed customer refunds in that window are subtracted from the payout total.
- **Gateway fees:** Processing commissions, per-transaction fees, or related fee charges deducted by the gateway are subtracted (when fees are netted from payouts rather than invoiced separately).
- **Adjustments:** Other gateway balance movements—such as chargeback holds, dispute reversals, reserve holds, or reserve releases—may decrease or increase the payout.
- **Settlement batch creation:** The gateway locks the group of included transactions under a **settlement batch ID** and generates a settlement report listing constituent transactions and summary totals.
- **Net payout amount:** The final `EGP` amount transferred to the merchant after subtracting refunds, deducted fees, and adjustments from gross captured payments.
- **Settlement date:** The business date assigned by the gateway when the settlement batch is finalized or payout is initiated.

**Why One Settlement Batch Contains Many Payment Transactions:**
Processing and wiring hundreds or thousands of individual customer payments one by one through the banking system would create excessive bank fees and statement clutter. Grouping many captured transactions (and any related refunds) into one periodic settlement batch creates a single net transfer and a structured breakdown report.

*(Boundary Note: Exact gateway fee formulas, VAT handling, reserve percentages, cutoff hours, and `T+N` settlement schedules are intentionally NOT invented here and remain Open Questions — `OQ-014`.)*

### 5.6 Bank Deposit Lifecycle

`[Assumption][ASM-009]` Once the payment gateway releases a settlement payout, money reaches Northstar Commerce through the corporate banking system:

- **Gateway payout:** The gateway sends the net `EGP` settlement amount toward Northstar Commerce's designated merchant bank account.
- **Bank transaction:** Northstar's bank receives the incoming transfer and records a line item on the corporate bank account statement.
- **Credit amount:** The actual `EGP` amount credited to Northstar's account balance. In clean cases this equals the gateway's net payout amount, though intermediary bank charges or combined/split transfers could create differences.
- **Posting date:** The calendar/value date when the bank officially posts the funds to Northstar's statement.
- **Bank reference:** The transfer reference ID or narrative text generated on the bank statement, which may differ from the gateway's internal settlement batch ID and typically omits individual order IDs.

**Why Settlement Date and Bank Posting Date Differ:**
A gateway settlement batch finalized on a given day (for example, late in the day, across interbank clearing rails, or before an Egyptian banking weekend/public holiday) may not appear on Northstar's bank statement until one or more business days later. Therefore, **settlement date** and **bank posting date** cannot be assumed to match identically.

**Why One Bank Transaction Represents Multiple Payments:**
Because the bank receives the gateway's **aggregated net settlement payout** rather than separate wires for each customer checkout, a single credit line on the bank statement typically corresponds to a settlement batch (or occasionally part of a split payout or multiple grouped payouts) covering dozens or hundreds of underlying customer orders and payments.

### 5.7 End-to-End Financial Flow

The diagram below illustrates the approved baseline financial flow across the four reconciliation stages: **Orders → Payments → Gateway Settlements → Bank Transactions** (`EGP` only, Online Card Payments).

```mermaid
flowchart LR
    O["1. Orders\n(Order Management System)\nGross EGP order amounts\n1 record per order"]
    P["2. Payments\n(Payment Gateway)\nAttempts, authorizations,\ncaptures & refunds\n1:N attempts per order"]
    S["3. Gateway Settlements\n(Settlement Records)\nBatched captures minus\nrefunds, fees & adjustments\nN payments -> 1 batch"]
    B["4. Bank Transactions\n(Banking Records)\nNet EGP bank credits\non corporate statement\nTypically 1:1 with payout;\nmay split or group"]

    O -->|"Order reference\ntriggers checkout"| P
    P -->|"Eligible captures & refunds\ngrouped into payout"| S
    S -->|"Net EGP payout deposited\n(1:1 typical; 1:N or N:1 possible)"| B
```

In the final step above, a typical gateway payout maps one-to-one (`1:1`) to a bank credit—however, this is **not a universal rule**. A single settlement payout may also be split into multiple bank credits, or multiple settlement payouts may sometimes be grouped into one bank credit.

### 5.8 Business Events and Financial Records

**General Domain Principle:** A **business event** is something that happens in real operations (such as a shopper clicking "Pay" or a bank receiving funds). A **financial record** is the data entry saved by a software system to represent that event *(conceptual distinction, not a claim about specific Northstar software tools)*.

| Business Event | Possible Financial Record | Typical Originating System Category |
| :--- | :--- | :--- |
| Customer places an order | Order record | Order Management System |
| Payment is captured | Gateway transaction | Payment Gateway |
| Gateway creates a payout | Settlement record | Settlement Records |
| Bank receives money | Bank transaction | Banking Records |

**Why Independent Systems Use Different IDs and Timestamps:**
Each stage above is recorded by an independent business or external system (Northstar's order platform, an external payment gateway, and a corporate bank). Each system generates its own primary identifier (for example, an Order ID vs. a Gateway Transaction ID vs. a Settlement Batch ID vs. a Bank Reference) and records its own local timestamp when its event occurs. Without consistent cross-references across stages, tracing one customer purchase all the way to a bank statement line requires careful multi-stage reconciliation.

### 5.9 Normal Business Variations

In an online card-payment e-commerce scenario, transactions do not always complete cleanly on the first try. The list below captures **possible baseline scenario variations**—explicitly framed as **plausible business cases to explore, NOT verified problems at Northstar Commerce** (and without establishing a formal discrepancy taxonomy, which belongs to `02-domain/discrepancy-and-exception-taxonomy.md`):

- **Payment declined:** A customer's card attempt is rejected by the gateway or card issuer; no funds are captured for that attempt.
- **Multiple payment attempts:** A customer retries payment after a decline or browser timeout, leaving multiple failed/abandoned attempts alongside (or instead of) one successful capture for the same order.
- **Duplicate payment attempts:** Double submissions, network retries, or repeated callbacks result in more than one payment attempt or capture associated with a single order.
- **Order cancellation:** An order is cancelled before fulfillment or capture (or voided afterward), meaning no captured settlement should ultimately be retained.
- **Full refund:** The entire captured `EGP` amount is returned to the customer after cancellation or return, offsetting a later settlement batch.
- **Partial refund:** Only part of a captured order amount is refunded (for example, when one item out of a multi-item order is returned or out of stock).
- **Partial payment capture:** The gateway captures a smaller amount than originally ordered or authorized (for instance, partial fulfillment).
- **Delayed settlement:** A captured payment takes longer than usual to be included in a gateway settlement batch (for example, crossing a cutoff window or temporary hold).
- **Bank posting delay:** A gateway completes a settlement batch, but the corresponding bank credit posts later due to interbank clearing windows, weekends, or holidays.
- **Settlement amount differs from gross captured amount because of fees or adjustments:** The net payout deposited into the bank is lower (or different) than the sum of gross captured payments because gateway fees, refunds, or adjustments were netted before payout.

### 5.10 Time and Transaction Relationships

#### Why Different Timestamps Matter

Financial reconciliation spans multiple days and systems, producing at least five distinct timestamps that **must never be treated as the same point in time**:

| Timestamp | Business Meaning | Why It Differs From Others |
| :--- | :--- | :--- |
| **Order Created At** | When the customer placed the order on the storefront. | Precedes payment capture (especially if payment is retried or delayed). |
| **Payment Captured At** | When the payment gateway confirmed fund capture from the card. | May occur minutes or hours after order creation (or later if capture is deferred). |
| **Settlement Date** | When the payment gateway finalized the settlement batch containing the payment. | Typically lags capture by gateway clearing cycles and batch cutoffs. |
| **Bank Posting Date** | When Northstar's bank officially credited the settlement payout to the bank account. | Typically lags settlement date due to interbank clearing, weekends, and bank cutoffs. |
| **Data Ingestion Time** | When financial export records are loaded into MIZAN (or data pipelines) for reconciliation. | Reflects when data was collected/imported—not when any financial event occurred. |

Treating these timestamps as identical (for example, expecting every order placed on Day 1 to appear in Day 1 bank credits) creates false mismatches across normal operational delays.

#### Cardinality and Multi-Stage Relationships

Across the four baseline stages, records do not follow simple one-to-one (`1:1`) links (`[Assumption]`):
- **One order may have multiple payment attempts** (`1:N`), such as failed retries followed by one successful capture.
- **One order may have one or more successful captures** (`1:1` or `1:N`), such as partial captures or accidental duplicate captures.
- **One settlement batch may contain many payment transactions** (`1:N` batching), combining captures, refunds, fees, and adjustments into one net payout.
- **Settlement payouts and bank transactions do not always follow a 1:1 mapping:** While a typical payout may have a one-to-one (`1:1`) relationship with a bank credit, a single payout may also be split into multiple bank credits (`1:N`), and multiple payouts may sometimes be grouped into one bank credit (`N:1`). Consequently, one bank transaction may indirectly represent part of a batch, one full batch, or multiple settlement batches.

*(Note: Logical schemas, primary keys, and deterministic matching logic are intentionally deferred to `02-domain/` and `06-technical-design/`.)*

### 5.11 MIZAN Business Context

#### Where MIZAN Fits
Within Northstar Commerce's operating model, **MIZAN** sits downstream of the four conceptual financial data sources (Order Management System, Payment Gateway, Settlement Records, and Banking Records). Initially built as a **Local Developer Tool** operating on **Synthetic Financial Data**, MIZAN reads records from each independent stage and checks whether commercial, payment, settlement, and banking records agree under **Conservative Matching** rules.

#### What Finance Operations Needs to Compare
To verify financial completeness and accuracy along the baseline workflow, Finance Operations needs to compare records across three adjacent pairs:
1. **Orders against payments:** Confirming whether active/fulfilled orders have valid captured payments (and flagging unpaid, underpaid, overpaid, or duplicate-paid orders).
2. **Payments against settlement records:** Confirming whether captured payments and processed refunds appear in gateway settlement batches, and verifying why net amounts differ due to fees or adjustments.
3. **Settlement records against bank transactions:** Confirming whether finalized gateway net payouts actually arrived in Northstar's `EGP` corporate bank account for the expected amount and within expected timing windows.

#### Expected Business Value
`[Project Decision]` / `[Assumption]` Without claiming that verified operational discrepancies already exist at Northstar Commerce, identifying **missing**, **delayed**, **duplicated**, or **unmatched** records is intended to give Finance Operations:
- Early visibility into uncollected sales, delayed gateway payouts, or missing bank deposits.
- Clear evidence explaining why settled cash differs from gross order sales (e.g., refunds, gateway fees, timing cutoffs).
- Safe escalation of ambiguous records—under **Conservative Matching**, MIZAN avoids guessing on uncertain matches and instead preserves traceable source records so Finance Operations analysts can investigate efficiently.

---

## 6. Assumptions, Decisions, and Open Questions

Per [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), established decisions, scenario assumptions, unresolved questions, and exclusions are separated below.

### 6.1 Project Decisions

All decisions below align with [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) and the approved [company-profile.md](./company-profile.md):

- `[Project Decision]` **Fictional Enterprise Scenario:** Northstar Commerce is a fictional mid-sized Egyptian B2C e-commerce company.
- `[Project Decision]` **Initial Currency:** Egyptian Pounds (`EGP`) only.
- `[Project Decision]` **Active Baseline Payment Channel:** Online Card Payments through a Payment Gateway only.
- `[Project Decision]` **Deferred Payment Channels:** Cash on Delivery (COD) and Direct Bank Transfers are deferred out of initial baseline scope.
- `[Project Decision]` **Core Baseline Workflow:** **Orders → Payments → Gateway Settlements → Bank Transactions**.
- `[Project Decision]` **Users, Data & Deployment Direction:** Primary user is **Finance Operations** (secondary: **Data Engineers and Data Teams**); initial data is **Synthetic Financial Data**; initial deployment is a **Local Developer Tool** (`Modular Monolith`); matching policy is **Conservative Matching**.

### 6.2 Scenario Assumptions

| ID | Statement | Rationale | Impact if Invalidated |
| :--- | :--- | :--- | :--- |
| `ASM-002` | *(Reused from `DOCUMENTATION_INDEX.md`)* Northstar Commerce has **no verified operational problems** and no real-world incidents have been observed; reconciliation gaps and discrepancies are **designed scenario cases** used within the fictional scenario to test MIZAN's reconciliation and investigation workflows. | Provides concrete synthetic test cases and business context without implying verified incidents at a real company. | Designed pain-point scenarios (`BP-NNN`) and synthetic discrepancy cases would need reframing if different test scenarios were chosen. |
| `ASM-004` | *(Reused from `company-profile.md`)* Northstar Commerce sells standard physical retail goods directly online (excluding B2B, POS, and third-party marketplace payouts). | Keeps order and payment lifecycles focused on B2C merchant settlements. | Adding marketplace or POS flows would add new actors and settlement mechanics. |
| `ASM-005` | *(Reused from `company-profile.md`)* Illustrative volume is hundreds to low thousands of orders per day in `EGP` (scenario assumption, not empirical company statistics). | Justifies automated reconciliation over spreadsheets while fitting local synthetic testing. | Extreme enterprise scale would alter batching and performance assumptions. |
| `ASM-007` | Northstar Commerce's baseline operational flow follows the order and delivery stages described in Sections 5.1 and 5.3 (`Order Created` through `Order Delivered`), with non-linear variations (declines, cancellations, retries). | Gives a concrete baseline operating narrative for Finance Operations and downstream workflow documents. | Changing checkout capture timing (e.g., authorize-only vs. auto-capture) changes which unpaid orders are anomalous (`OQ-010`). |
| `ASM-008` | In the Northstar Commerce scenario, synthetic payment gateway data is assumed to contain separate transaction records or explicit statuses for Payment Attempt, Authorization, Capture, and Refund events. | Enables scenario modeling and synthetic data generation for declined attempts, uncaptured authorizations, captures, and refunds without flattening payments into a single "paid" flag. *(The distinction between those terms itself is a general payment-domain concept, not a Northstar-specific assumption.)* | If simplified gateway exports only emit final capture/refund rows without attempt or authorization events, reconciliation rules will have fewer intermediate signals. |
| `ASM-009` | Payment gateways aggregate eligible captures, refunds, fees, and adjustments into periodic net `EGP` settlement batches deposited into Northstar's corporate bank account after clearing lag. | Explains `N:1` settlement cardinality, gross-to-net variance, and settlement-vs-bank date differences. | If individual orders settled 1:1 with zero netted fees, batch reconciliation complexity would be absent. |

### 6.3 Open Questions

| ID | Question | Context / Dependency | Target Discovery Document |
| :--- | :--- | :--- | :--- |
| `OQ-010` | *(Reviewed from `company-profile.md`)* **Order Recognition Milestone:** At which lifecycle stage (`Order Created`, `Order Confirmed`, `Payment Captured`, `Order Fulfilled`, or `Order Delivered`) should an order be treated as commercially active and expected to have matching payment and settlement records? | Prevents flagging abandoned checkouts or pre-capture cancellations identically to genuinely missing payments. | `01-business/current-state-financial-workflow.md`, `02-domain/reconciliation-domain-model.md` |
| `OQ-011` | *(Reviewed from `company-profile.md`)* **Number of Gateways and Bank Accounts:** Within the Online Card Payments baseline, does the initial Northstar Commerce scenario model a single payment gateway and single corporate `EGP` bank account, or multiple gateways and bank accounts? | Determines whether settlements and bank deposits must be matched across multiple gateway formats and bank account sources. | `01-business/current-state-financial-workflow.md`, `03-product/synthetic-data-requirements.md` |
| `OQ-012` | *(Reviewed from `company-profile.md`)* **Refunds and Adjustment Events:** Which reverse and adjustment events—such as cancellations, full refunds, partial refunds, partial captures, chargebacks, or dispute holds—must be included in the initial scenario boundary? | Determines which negative/adjustment flows must be represented in `02-domain/` rules and synthetic test cases. | `01-business/current-state-financial-workflow.md`, `02-domain/discrepancy-and-exception-taxonomy.md` |
| `OQ-014` | **Gateway Settlement Timing & Fee Parameters:** What illustrative gateway cutoff cadence, payout delay range, and fee/adjustment structure (e.g., netted fees vs. separately billed fees) should be designed for the fictional scenario without inventing real vendor claims? | Needed before specifying expected settlement delay windows and fee-variance validation in downstream workflows and synthetic datasets. | `01-business/current-state-financial-workflow.md`, `03-product/synthetic-data-requirements.md` |
| `OQ-015` | **Order Source of Truth System:** In the fictional scenario, does the Order Management System serve as the single internal record source for `Orders`, or is there also a separate accounting/ERP sales ledger? | Clarifies whether baseline reconciliation compares 4 system stages or introduces an additional internal accounting comparison. | `01-business/current-state-financial-workflow.md`, `04-architecture/system-architecture-overview.md` |

*(Note: Previously logged foundation questions `OQ-001`–`OQ-009` and `OQ-013` remain tracked in [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), and [company-profile.md](./company-profile.md).)*

### 6.4 Out of Scope

- `[Out of Scope]` **Cash on Delivery (COD)** courier collection and remittance workflows (deferred to future phases — `OQ-008`).
- `[Out of Scope]` **Direct Bank Transfers** bypassing payment gateways (deferred to future phases — `OQ-008`).
- `[Out of Scope]` **Multi-currency / FX** transactions and foreign-currency settlement conversions (deferred — `OQ-009`).
- `[Out of Scope]` Detailed job responsibilities and organizational matrices (deferred to `docs/01-business/stakeholders-and-responsibilities.md`).
- `[Out of Scope]` Formal discrepancy/exception taxonomy (deferred to `docs/02-domain/discrepancy-and-exception-taxonomy.md`).
- `[Out of Scope]` Technical schemas, database design, matching algorithms, and application code (`04-architecture/`, `06-technical-design/`, implementation phases).

---

## 7. References

- [company-profile.md](./company-profile.md) (`Approved`) — Baseline company profile, fictional case-study boundaries, payment channel scope, actors, and conceptual systems context (`ASM-002`–`ASM-006`, `OQ-008`–`OQ-013`).
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Central workspace navigation, documentation roadmap, and baseline project decisions (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Governance rules, epistemic classification, standard document structure, traceability conventions, and approval lifecycle (`OQ-001`–`OQ-002`).
- Downstream `01-business/` documents (`Planned` — not yet created):
  - `docs/01-business/stakeholders-and-responsibilities.md`
  - `docs/01-business/current-state-financial-workflow.md`
  - `docs/01-business/pain-points-and-business-problems.md`
  - `docs/01-business/business-goals-and-kpis.md`
  - `docs/01-business/business-requirements.md`
  - `docs/01-business/assumptions-constraints-and-open-questions.md`

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/01-business/business-context-and-operating-model.md` covering Northstar Commerce's baseline operating model, business actors, order/payment/settlement/bank deposit lifecycles, end-to-end financial flow, business events vs. financial records, normal variations, timestamps/relationships, MIZAN business context, and separated decisions, assumptions, open questions, and exclusions. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Clarified authorization vs. capture vs. clearing/settlement in Section 5.4; updated Sections 5.6, 5.7, and 5.10 so settlement-to-bank relationships clearly reflect typical `1:1` plus split (`1:N`) and grouped (`N:1`) payouts; redefined `ASM-008` around synthetic gateway event/status data rather than a general domain principle; refined `ASM-002` so reconciliation gaps are explicitly described as designed scenario cases rather than verified operational incidents; and updated reference statuses for `DOCUMENTATION_INDEX.md` and `DOCUMENTATION_STANDARDS.md` to `Approved`. |
| `2026-12-22` | `Draft` | Documentation / Coding Agent | Documentation reconciliation: corrected stale `05-technical-design/` folder references in §5 and §7 to `06-technical-design/`. No scope, decision, assumption, identifier, Open Question, or status changed. |
