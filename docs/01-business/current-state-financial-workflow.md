# Northstar Commerce — Current State Financial Workflow

## 1. Purpose

This document describes the end-to-end current-state financial workflow for **Northstar Commerce**, from initial customer order creation through online card payment processing, gateway settlement batching, bank statement posting, and downstream **MIZAN** reconciliation review. It gives Finance Operations and technical teams a clear, shared operational picture of what happens at each stage, which financial records are produced, and how information moves between independent stakeholders and systems before domain matching rules (`02-domain/`) or technical designs (`04-architecture/`, `06-technical-design/`) are specified.

## 2. Scope

**In Scope:**
- End-to-end baseline financial workflow for **Northstar Commerce**: **Orders → Payments → Gateway Settlements → Bank Transactions**.
- Active baseline payment channel: **Online Card Payments** through a payment gateway only.
- Active scenario currency: **Egyptian Pounds (`EGP`) only**.
- Business activities, record creation, handoffs, normal variations/exceptions, timestamps, and MIZAN / Finance Operations / Data Team workflow interactions.

**Out of Scope:**
- Deferred payment channels (**Cash on Delivery (COD)** and **Direct Bank Transfers**) and multi-currency / foreign-exchange (FX) workflows.
- Formal discrepancy or exception classification taxonomies (planned in `docs/02-domain/discrepancy-and-exception-taxonomy.md`).
- Business pain-point severity estimates, KPIs, or formal requirements (`BP-NNN`, `BR-NNN`, `PR-NNN`).
- Exact matching windows, numeric delay thresholds, fee percentages, or vendor-specific settlement schedules.
- System architecture, database schemas, canonical technical models, APIs, matching algorithms, or application code.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-22` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

## 4. Context

This workflow builds on the five baseline documents approved by the Project Owner for MIZAN: [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), [company-profile.md](./company-profile.md), [business-context-and-operating-model.md](./business-context-and-operating-model.md), and [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md).

`[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce enterprise. Its initial MIZAN scenario uses **Synthetic Financial Data**, runs initially as a **Local Developer Tool**, follows **Conservative Matching**, serves **Finance Operations** (primary user) and the **Data Team** (secondary technical user), and must never automatically modify source financial records.

`[Verified Fact]` *(Project Discovery State)* This workflow describes a **fictional case-study process built from scenario assumptions—not verified operations or observed real-world incidents of an actual company.** Unresolved operational rules, timing thresholds, and approval authorities are explicitly preserved as Open Questions.

---

## 5. Main Content

### 5.1 Workflow Overview

`[Assumption]` In the baseline Northstar Commerce scenario, an end-to-end online purchase passes through four sequential financial stages—**Orders → Payments → Gateway Settlements → Bank Transactions**—alongside two separate supporting flows: **physical goods delivery** (handled by the Delivery Provider) and **data preparation & reconciliation review** (handled by the Data Team, MIZAN, and Finance Operations):

1. **Stage 1 — Order Creation and Processing (`Orders`):** The **Customer** browses and submits an `EGP` order. **Northstar Commerce** records the order, handles confirmation or cancellation (the timing between order confirmation and payment capture remains unresolved under `OQ-024`), hands off checkout payment details, and coordinates physical shipment via the **Delivery Provider** (which handles parcel delivery only, not financial settlement).
2. **Stage 2 — Online Card Payment Processing (`Payments`):** The **Customer** submits card details at checkout. The **Payment Gateway** receives and processes the request, routes authorization through the **Card Network** to the **Card Issuer** (external participants in the card payment processing flow, not additions to the seven established Northstar stakeholders), and communicates and records the issuer's approval or decline. When authorized, capture may occur (before or after order confirmation per `OQ-024`), and captured funds proceed to clearing and settlement.
3. **Stage 3 — Gateway Settlement (`Gateway Settlements`):** The **Payment Gateway** groups eligible captured payments, refunds, gateway fees, and any applicable adjustments into periodic **settlement batches**, produces a **settlement report**, and calculates the net `EGP` payout.
4. **Stage 4 — Bank Posting (`Bank Transactions`):** The **Payment Gateway** initiates the net payout transfer through banking channels. Northstar's **Bank** processes the incoming transfer, credits Northstar's corporate `EGP` account, and records the transaction on the official bank statement.
5. **Reconciliation & Investigation (`Data Team`, `MIZAN`, `Finance Operations`):** The **Data Team** prepares and validates exported records (initially synthetic financial data) and runs **MIZAN** locally. MIZAN applies **Conservative Matching** across the four stages and presents matched results, unmatched records, ambiguous candidates, and traceable evidence to **Finance Operations** for human investigation, while escalating any technical input or processing issues back to the **Data Team**.

```mermaid
flowchart TB
    subgraph FIN["Baseline Financial & Operational Flow (EGP Online Card Payments)"]
        C["Customer"] -->|"1. Places Order"| NC["Northstar Commerce\n(Order Management:\nConfirmation/Capture Sequence OQ-024)"]
        C -->|"2. Submits Card Payment"| PG["Payment Gateway\n(Routes Request & Records Outcome)"]
        PG <-->|"3. Routes Auth Request /\nCommunicates Issuer Outcome"| NET["Card Network & Card Issuer\n(External Card-Flow Participants:\nAuthorize or Decline)"]
        PG -->|"4. Records Capture / Refund\n& Sends Payment Status\n(Before or After Order Confirmation: OQ-024)"| NC
        PG -->|"5. Groups Captures, Refunds, Fees\n& Any Included Adjustments (OQ-012)\ninto Settlement Batch & Report"| SR["Settlement Report\n(Gateway Settlements)"]
        SR -->|"Delivered to Merchant"| NC
        PG -->|"6. Initiates Net EGP Payout"| B["Bank\n(Corporate EGP Account)"]
        B -->|"7. Posts Credit & Issues\nBank Statement"| BS["Bank Statement\n(Bank Transactions)"]
        BS -->|"Delivered to Merchant"| NC
    end

    subgraph PHYS["Physical Delivery Flow (Non-Financial)"]
        NC -->|"Dispatches Physical Parcel"| DP["Delivery Provider"]
        DP -->|"Delivers Physical Goods\n(No Cash Collection)"| C
    end

    subgraph REC["Data Preparation, MIZAN & Investigation Flow"]
        NC -.->|"Order Exports"| DT["Data Team\n(Prepares & Validates Inputs)"]
        PG -.->|"Payment & Settlement Exports"| DT
        BS -.->|"Bank Statement Exports"| DT
        DT -->|"Validated Synthetic / Source Datasets"| MIZ["MIZAN Engine\n(Local Developer Tool:\nConservative Matching)"]
        MIZ -->|"Matches, Unmatched Items,\nAmbiguous Cases & Evidence"| FO["Finance Operations\n(Primary User: Investigates Exceptions)"]
        FO -.->|"Technical Data / File Issues"| DT
    end
```

---

### 5.2 Stage 1: Order Creation and Processing

`[Assumption][ASM-007]` Stage 1 covers commercial order capture and physical fulfillment orchestration by Northstar Commerce. **Not every created order results in a successful payment or delivery** (for instance, checkouts may be abandoned, payments may be declined, or orders may be cancelled).

| Step | Business Activity | Responsible Stakeholder | Record or Information Created | Next Handoff | Possible Variations |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Browse Products** | Customer browses catalog and `EGP` prices on storefront. | **Customer** (browses), **Northstar Commerce** (displays catalog) | Temporary browsing/cart session only (no financial order record yet). | Customer proceeds to checkout. | Customer exits without placing an order. |
| **2. Submit Order** | Customer reviews basket, shipping details, and total `EGP` amount and submits checkout. | **Customer** | Checkout submission payload (items, quantities, `EGP` total, shipping details). | Submitted to Northstar Commerce to create an order record. | Customer abandons checkout before submission or modifies basket items. |
| **3. Record Order** | Northstar Commerce creates the internal order entry with status `Order Created`. | **Northstar Commerce** | Internal **Order record** (unique Order ID, `Order Created At` timestamp, line items, discounts, shipping, `EGP` order total, initial status). | Order awaits confirmation / payment handoff. | Order created as unpaid pending checkout payment; duplicate click attempts may create duplicate orders if not prevented. |
| **4. Confirm or Cancel Order** | Northstar confirms order validity (`Order Confirmed`) or cancels it (`Order Cancelled`) according to business rules. | **Northstar Commerce** | Updated order status (`Order Confirmed` or `Order Cancelled`) and status timestamp. | Confirmed orders move toward fulfillment and/or payment capture depending on sequence (`OQ-024`); cancelled orders stop fulfillment or trigger void/refund if authorized or captured. | Payment may be captured before order confirmation, or order confirmation may happen after authorization and before a later capture; neither sequence is finalized yet (`OQ-024`). Pre-fulfillment cancellation may also occur. |
| **5. Proceed to Payment Processing** | Order reference and `EGP` amount due are handed off for online card payment processing (before or alongside confirmation/fulfillment per `OQ-024`). | **Northstar Commerce** (initiates handoff), **Customer** (enters payment flow) | Payment checkout session / merchant order reference passed to Payment Gateway. | Handed off to Stage 2 (**Online Card Payment Processing**). | Order may have zero payment attempts (abandoned), one attempt, or multiple retry attempts; not every created order gets paid. |
| **6. Fulfillment & Delivery** | Northstar packs physical items and hands parcel to Delivery Provider (`Order Fulfilled`), which delivers parcel (`Order Delivered`). | **Northstar Commerce** (packs & dispatches), **Delivery Provider** (delivers physical goods) | Fulfillment dispatch note and delivery confirmation / failed-delivery return status (**physical logistics only**). | Physical parcel delivered to **Customer**; delivery status returned to **Northstar Commerce**. | Partial shipment, delivery failure/return to warehouse, or post-delivery return triggering a commercial refund request (`OQ-012`). |

**Unresolved Order Rules (`OQ-010` and `OQ-024`):**
- `[Open Question][OQ-010]` **Reconciliation Eligibility Milestone:** Which order lifecycle milestone (`Order Created`, `Order Confirmed`, `Payment Captured`, `Order Fulfilled`, or `Order Delivered`) makes an order commercially active and eligible for reconciliation remains unresolved.
- `[Open Question][OQ-024]` **Order Confirmation vs. Payment Capture Sequence:** The exact sequence between `Order Confirmed` and `Payment Captured` is unresolved. Specifically, payment may be captured **before** order confirmation, or order confirmation may happen **after authorization and before a later capture**—neither sequence has been selected as the final Northstar Commerce business rule yet.
- *Relationship:* `OQ-010` (eligibility milestone for reconciliation) and `OQ-024` (checkout/confirmation-to-capture sequence) are distinct, related decisions and must not be merged.

---

### 5.3 Stage 2: Online Card Payment Processing

`[Assumption][ASM-008]` Stage 2 tracks how an `EGP` online card payment moves from customer submission through authorization and capture before entering clearing and settlement:

1. **Customer submits a payment request:** At checkout, the customer enters card details and submits a payment request for the order's `EGP` amount.
2. **Payment Gateway receives the request:** The **Payment Gateway** creates a payment attempt record tagged with the merchant order reference and a gateway attempt/transaction ID.
3. **Gateway routes authorization through the card network:** The **Payment Gateway** sends the authorization request over the relevant **Card Network** to the customer's **Card Issuer**.
4. **Card Issuer returns an authorization or decline outcome:** The **Card Issuer** (an external participant in the card payment processing flow, alongside the Card Network—not one of the seven established Northstar stakeholders) evaluates card validity, available limit/funds, and risk checks, and returns either an **Authorization** (approved) or **Decline** (rejected).
5. **Gateway communicates and records the outcome:** The **Payment Gateway** remains responsible for routing the request, communicating the issuer's decision back to Northstar Commerce and the Customer, and recording the status and timestamp.
6. **Authorized payment may be captured:** For an authorized payment, a **Capture** step confirms the `EGP` amount to be collected through the payment processing flow (before order confirmation, or after confirmation when authorization precedes delayed capture—subject to `OQ-024`).
7. **Captured funds proceed to clearing and settlement:** Once captured, the payment enters card-network/gateway clearing and waits to be grouped into a settlement batch in Stage 3.

#### Payment Concepts and Possible Scenario Cases

**General Domain Principle:** The four payment concepts below serve distinct purposes in card processing—**neither Authorization nor Capture means money has reached Northstar's bank account**:

| Concept | What Happens | Bank Account Impact | Possible Scenario Cases |
| :--- | :--- | :--- | :--- |
| **Payment Attempt** | Customer initiates a card payment effort for an order. | **None.** | **Failed attempts & retries:** Card declined (insufficient funds, expired card, security block) or network timeout leads to **multiple attempts** for one order before success or abandonment. |
| **Authorization** | Card Issuer approves and reserves the requested `EGP` amount on the cardholder's card. | **None.** Not proof that funds are collected or settled; an authorization can expire or be voided without capture. | Order waits for capture at fulfillment, or an authorization expires before capture happens. |
| **Capture** | Confirms the authorized `EGP` amount to be collected through the payment processing flow. | **None yet.** Funds must still go through **clearing and settlement** before reaching Northstar's bank. | **Full capture**, **partial capture** (capturing less than authorized/ordered, e.g., partial shipment), or accidental **duplicate capture**. |
| **Refund** | Returns previously captured `EGP` funds back to the customer's card. | **Reduces future net settlement** (or creates a settlement deduction/adjustment). | **Full refund** (complete order cancellation/return) or **partial refund** (single-item return or fee/shipping adjustment). |

---

### 5.4 Stage 3: Gateway Settlement

`[Assumption][ASM-009]` Stage 3 explains how individual captured card payments and refunds are aggregated into bulk merchant payouts by the **Payment Gateway**:

- **Captured payments:** Eligible captured `EGP` transactions that have cleared cutoff rules enter the pending settlement pool as positive amounts.
- **Refunds:** Processed full or partial refunds in the same settlement cycle are subtracted from the settlement pool.
- **Gateway fees:** Merchant processing fees/commissions (and any applicable fee charges deducted at source) reduce the payout when netted by the gateway.
- **Adjustments:** Other gateway balance adjustments—such as, as possible examples only, chargeback holds, dispute reversals, reserve holds, or reserve releases—may increase or decrease a settlement total. Not every adjustment type is confirmed in the initial baseline; which adjustment types apply remains subject to `OQ-012`.
- **Settlement batch creation:** Periodically, the **Payment Gateway** locks the eligible items into a **Settlement Batch** identified by a unique batch ID.
- **Gross amount:** The sum of positive captured transaction amounts included in the batch before subtracting refunds, fees, or adjustments.
- **Net payout amount:** The final `EGP` payout figure calculated after subtracting refunds, deducted fees, and adjustments from the gross captured amount.
- **Settlement report:** A structured statement/file issued by the gateway listing the batch summary (`Gross Amount`, `Fees`, `Refunds`, `Adjustments`, `Net Payout Amount`, `Settlement Date`) and the itemized constituent payment/refund transactions.
- **Settlement date:** The business date assigned by the gateway when the settlement batch is finalized or payout is initiated.

**Why One Settlement Batch Contains Many Payment Transactions:**
Settling every individual online order via a separate interbank transfer would incur excessive banking transaction costs and create unmanageable bank statements. Grouping dozens or thousands of eligible captures and refunds into periodic settlement batches consolidates cash movement into bulk payouts accompanied by an itemized settlement report.

*(Boundary Note: Per Project Rules, exact gateway fee percentages, VAT rates, cutoff hours, reserve terms, and `T+N` settlement schedules are **not invented** here and remain open under `OQ-014`.)*

---

### 5.5 Stage 4: Bank Posting

`[Assumption][ASM-009]` Stage 4 tracks the actual arrival of net settlement cash into Northstar Commerce's corporate `EGP` bank account:

1. **Gateway initiates the net payout:** The **Payment Gateway** instructs its settlement bank to transfer the batch's net `EGP` payout amount to Northstar's corporate bank account.
2. **Transfer moves through the banking process:** Funds travel across interbank clearing/settlement rails subject to Egyptian banking cutoff times, weekends, and holidays.
3. **Bank receives and processes the transfer:** Northstar's **Bank** receives the incoming funds and validates account details.
4. **Bank posts a credit to Northstar's corporate account:** The **Bank** credits the received `EGP` amount to Northstar's account balance on a specific **Bank Posting Date**.
5. **Bank statement records the transaction:** The **Bank** emits a bank statement entry (**Bank Transaction**) containing the credit amount, posting date, bank transaction ID, and transfer reference narrative.

#### Key Bank Posting Considerations
- **Bank Transaction References:** The reference text or transfer ID appearing on a corporate bank statement is generated by banking systems—it may differ from, truncate, or omit the Payment Gateway's internal settlement batch ID, and almost never lists individual customer Order IDs.
- **Settlement Date vs. Bank Posting Date:** A gateway settlement finalized on Day X may not post on Northstar's bank statement until Day X+1 or later due to clearing cutoffs, interbank transit times, weekends, or holidays.
- **Possible Delays:** Delayed interbank clearing or bank holiday schedules can legitimately widen the gap between `Settlement Date` and `Bank Posting Date`.
- **Typical vs. Non-Typical Settlement-to-Bank Relationships:** While a **typical** gateway settlement payout maps **one-to-one (`1:1`)** to a single bank statement credit, **this is not a universal rule**:
  - A single settlement payout may occasionally be **split into multiple bank credits (`1:N`)**.
  - Multiple settlement payouts (for example, consecutive daily batches clearing together after a weekend) may sometimes be **grouped into one bank credit (`N:1`)**.

---

### 5.6 Exceptions and Alternative Paths

`[Assumption][ASM-002]` The scenarios below represent **designed case-study situations** that can occur along Northstar Commerce's baseline workflow—**not verified real-world incidents**, and **not a formal discrepancy taxonomy** (which belongs to `02-domain/discrepancy-and-exception-taxonomy.md`):

| Scenario Case | Stage Where It Can Happen | Record or Event Affected | Stakeholder(s) Who May Investigate | Evidence Needed for Investigation |
| :--- | :--- | :--- | :--- | :--- |
| **1. Payment declined** | Stage 2 (`Payments`) | Gateway Payment Attempt (declined status); Order remains unpaid unless retried. | **Northstar Commerce** (order status) / **Finance Operations** (if unpaid order appears fulfilled) | Gateway attempt log showing decline outcome, timestamp, and Order ID link. |
| **2. Multiple payment attempts** | Stage 2 (`Payments`) | Multiple Gateway Payment records linked to one Order ID (e.g., failed attempts + eventual capture). | **Finance Operations** | All payment attempt records for the Order ID showing distinct attempt IDs and final capture count. |
| **3. Duplicate captures** | Stage 2 (`Payments`) & Stage 3 (`Settlements`) | More than one successful capture recorded and/or settled for a single Order ID. | **Finance Operations** (business review); **Northstar Commerce** / **Payment Gateway** (refund/reversal follow-up) | OMS Order total vs. multiple Gateway Capture IDs, timestamps, and settlement batch inclusion lines. |
| **4. Order cancellation** | Stage 1 (`Orders`) & Stage 2/3 (`Payments` / `Settlements`) | Order marked `Order Cancelled`, potentially after authorization or capture occurred. | **Northstar Commerce** (cancellation record); **Finance Operations** (verifying void or refund) | Order cancellation timestamp vs. Gateway void/refund event and settlement deduction line (`OQ-012`). |
| **5. Full refund** | Stage 2 (`Payments`) & Stage 3 (`Settlements`) | Negative Gateway Refund transaction reducing a current or subsequent Settlement Batch payout. | **Finance Operations** | Original Capture ID, Refund ID, Order cancellation/return record, and Settlement Report refund line. |
| **6. Partial refund** | Stage 2 (`Payments`) & Stage 3 (`Settlements`) | Refund amount smaller than original captured Order amount, creating a partial deduction in Settlement. | **Finance Operations** | Order line-item/return record, original Capture amount, Partial Refund amount, and Settlement line. |
| **7. Partial capture** | Stage 2 (`Payments`) & Stage 3 (`Settlements`) | Captured `EGP` amount is less than original Order total (or authorized amount). | **Finance Operations** | OMS Order amount vs. Gateway Capture amount and fulfillment/partial-shipment details. |
| **8. Delayed settlement** | Stage 3 (`Gateway Settlements`) | Captured payment does not appear in expected settlement batches within normal timing expectations. | **Finance Operations** (initial assessment; gateway escalation ownership open under `OQ-019`) | Capture timestamp, gateway payout status, and subsequent settlement batch reports (`OQ-014`). |
| **9. Missing bank credit** | Stage 4 (`Bank Transactions`) | Finalized Gateway Settlement Batch has no corresponding credit on Bank Statements. | **Finance Operations** (business review; escalation ownership open under `OQ-019`); **Data Team** (verify bank file completeness) | Settlement Report net payout, settlement date, gateway transfer reference, and full bank statement export. |
| **10. Delayed bank posting** | Stage 4 (`Bank Transactions`) | Bank credit appears later than `Settlement Date` (crossing cutoffs, weekends, or clearing lags). | **Finance Operations** | Gateway `Settlement Date`, Bank `Posting Date`, bank holiday calendar context, and matching net amount/reference. |
| **11. Settlement amount differs due to fees or adjustments** | Stage 3 (`Gateway Settlements`) & Stage 4 (`Bank Transactions`) | Net payout / bank credit differs from sum of gross captured payments. | **Finance Operations** | Settlement Report breakdown showing Gross Captured Total, Gateway Fees, Refunds, any included Adjustments (possible examples such as chargebacks, dispute reversals, or reserve holds/releases remain subject to `OQ-012`), and Net Payout. |
| **12. Missing or duplicated exported records** | Data Prep / Ingestion (Pre-MIZAN) | Source export files omit valid records, include overlapping date exports twice, or contain malformed rows. | **Data Team** (technical root cause & pipeline fix); **Finance Operations** (flags suspicious gap during review) | Source export filenames, row counts, validation logs, source record IDs, and relevant transaction references (`OQ-021`). |

---

### 5.7 Data and Record Handoffs

**Independent Source Systems, Identifiers, and Timestamps:** `[Assumption][ASM-013]` Northstar Commerce's Order Management System (`OMS`), the external Payment Gateway, and the Bank are three **independent source systems** (whereas **Settlement Reports** are settlement records produced by the Payment Gateway rather than a separate independent system). IDs and timestamps may differ across these records, and no universal cross-system identifier is guaranteed in the scenario—making explicit cross-stage reference tracking essential.

| Workflow Stage | Source Stakeholder / System | Record or Data Produced | Receiving Stakeholder / System | Important Identifiers or Timestamps *(Conceptual)* | Why the Handoff Matters |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Orders** | **Northstar Commerce** (`Order Management System`) | Order records (`EGP` totals, status, items, shipping/discounts) | **Data Team** (export prep) → **MIZAN** → **Finance Operations** | Merchant `Order ID`; `Order Created At` and status-change timestamps | Establishes the commercial sale baseline that downstream payments must account for. |
| **2. Payments** | **Payment Gateway** | Payment transaction records (attempts, relayed issuer auth/decline, captures, refunds) | **Northstar Commerce** (status sync) & **Data Team** → **MIZAN** → **Finance Operations** | `Gateway Transaction ID`, linked `Merchant Order Reference`; `Payment Captured At` / attempt timestamp | Proves whether an order actually resulted in a captured payment (or refund/decline) vs. an uncollected order. |
| **3. Gateway Settlements** | **Payment Gateway** (`Settlement Records`) | Periodic Settlement Reports (batch summaries + itemized payment/refund/fee lines) | **Northstar Commerce** / **Data Team** → **MIZAN** → **Finance Operations** | `Settlement Batch ID`, constituent `Gateway Transaction ID`s; `Settlement Date` | Connects individual captured payments and refunds to bulk net payout amounts and explains fee/adjustment deductions. |
| **4. Bank Transactions** | **Bank** (`Banking Records`) | Corporate `EGP` Bank Statements (credits, debits, balances, narratives) | **Northstar Commerce** / **Data Team** → **MIZAN** → **Finance Operations** | `Bank Transaction ID`, `Bank Reference` / transfer narrative; `Bank Posting Date` | Provides independent, authoritative cash evidence that settlement funds actually arrived in Northstar's bank account. |
| **Fulfillment (Non-Financial)** | **Northstar Commerce** ↔ **Delivery Provider** | Physical dispatch instruction & delivery confirmation / return status | **Delivery Provider** / **Northstar Commerce** | Shipment tracking ID, `Order ID`; delivery status timestamp | Tracks physical custody of goods; separated from financial settlement (`OQ-010`). |
| **Reconciliation Prep & Results** | **Data Team** → **MIZAN** → **Finance Operations** | Validated input datasets → Reconciliation run outputs & traceable evidence | **MIZAN** → **Finance Operations** (and technical escalations back to **Data Team**) | `Data Ingestion Time`, run identifier, matched/unmatched/ambiguous group links | Ensures Finance Operations evaluates reliable inputs and inspects traceable evidence across all four stages. |

---

### 5.8 Finance Operations Workflow

`[Assumption][ASM-014]` **Finance Operations** (primary MIZAN user) reviews financial consistency across all three adjacent stage comparisons to preserve end-to-end visibility (without implying that these comparisons must always be executed in a strict chronological sequence):

1. **Orders ↔ Payments:** Checks that active commercial orders (`OQ-010`) have matching valid `EGP` captures, and identifies unpaid orders, multiple/duplicate captures, or unlinked payments.
2. **Payments ↔ Gateway Settlements:** Checks that captured payments and processed refunds appear inside gateway settlement batches, verifies timing from capture to settlement, and checks gross-to-net fee and adjustment differences.
3. **Gateway Settlements ↔ Bank Transactions:** Checks that closed gateway settlement net payouts match `EGP` credits posted on corporate bank statements (accounting for `1:1`, split `1:N`, or grouped `N:1` bank deposits).

#### Initial Investigation Process
1. **Review reconciliation results:** Inspect run summaries showing matched groups, unmatched records across each stage boundary, and ambiguous candidates held back by **Conservative Matching**.
2. **Inspect source evidence:** Follow traceable links back to the underlying Order, Gateway Payment, Settlement Batch line, and Bank Transaction records (comparing IDs, amounts, statuses, and timestamps).
3. **Distinguish possible timing differences from unresolved discrepancies:** Evaluate whether an unmatched item is likely an in-flight transaction across stage boundaries (for example, a recent capture awaiting batching or a payout crossing a bank weekend) versus a potential duplicate capture, missing settlement, unexplained fee variance, or missing bank deposit.
4. **Record findings:** Document initial investigation observations cleanly, keeping genuinely unexplained discrepancies marked as unresolved rather than forcing an unsupported explanation.
5. **Escalate when needed:** Route suspected file-export, formatting, or ingestion errors to the **Data Team**; flag business/external exceptions for operational follow-up with Northstar Commerce, the Payment Gateway, or the Bank.

*(Governance Boundary: Formal discrepancy closure/acceptance approval (`OQ-016`), cross-team dispute tie-breaking (`OQ-017`), source-record modification approval (`OQ-018`), delayed payout escalation ownership (`OQ-019`), and refund/chargeback review ownership (`OQ-020`) remain Open Questions.)*

---

### 5.9 MIZAN and Data Team Workflow

At a business and operational level (without specifying software architecture, APIs, schemas, or matching algorithms), the technical preparation and reconciliation loop runs as follows:

1. **Source Data Preparation:** The **Data Team** gathers or generates source files representing `Orders`, `Payments`, `Gateway Settlements`, and `Bank Transactions`—using **Synthetic Financial Data** in the initial **Local Developer Tool** phase.
2. **Input File Validation:** The **Data Team** checks that input files are readable, structurally valid, non-corrupted, and complete prior to execution (`OQ-021`).
3. **Conservative Matching Execution:** **MIZAN** processes the validated inputs under **Conservative Matching**, refusing to guess or auto-link uncertain records.
4. **Evidence & Exception Presentation:** **MIZAN** presents confirmed matches, unmatched records, ambiguous candidate groups, and traceable links to the original source rows.
5. **Dual-Track Issue Review:**
   - **Finance Operations** reviews financial/business exceptions (`5.8`).
   - **Data Team** investigates technical input or processing issues (such as missing export slices, broken delimiters, duplicate file loads, or encoding/timestamp errors).
6. **Read-Only Source Boundary:** `[Project Decision]` **MIZAN must not automatically alter source financial records or make financial adjustments.** Any confirmed upstream record errors require human governance outside MIZAN (`OQ-018`).

---

### 5.10 Timing and Reconciliation Windows

#### Five Distinct Timestamps

Every end-to-end transaction spans five distinct timestamps that must be tracked separately:

| Timestamp | Meaning |
| :--- | :--- |
| **Order Created At** | When the customer submitted the order on Northstar Commerce's storefront. |
| **Payment Captured At** | When the Payment Gateway confirmed the card capture amount. |
| **Settlement Date** | When the Payment Gateway finalized the settlement batch containing the transaction. |
| **Bank Posting Date** | When the Bank officially posted the net payout credit onto Northstar's corporate account statement. |
| **Data Ingestion Time** | When source exports were loaded into MIZAN (or data pipelines) for reconciliation processing. |

#### Why Comparing Records Only by Calendar Date Creates False Discrepancies
- An order created late at night may be captured on the next calendar day (or retried days later).
- A payment captured near a gateway cutoff time may enter the next day's settlement batch.
- A gateway settlement initiated before a weekend or public holiday in Egypt may post to the bank statement one or more business days later.
- Exporting and loading data (`Data Ingestion Time`) happens after financial events occur and reflects file extraction timing, not business transaction timing.
- Matching solely on equal calendar dates (`Order Date == Settlement Date == Bank Posting Date`) would falsely classify normal clearing lags as missing money.

*(Boundary Note: Exact numeric matching windows, allowable day offsets, and delayed-payout alert thresholds are deliberately **not** defined here and remain Open Questions for future domain and business rules — `OQ-022`, which is distinct from gateway operating behavior under `OQ-014`.)*

---

## 6. Assumptions, Decisions, and Open Questions

### 6.1 Project Decisions (Inherited Baseline)

- `[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce enterprise (`EGP` only).
- `[Project Decision]` **Online Card Payments through a Payment Gateway** is the sole active baseline payment channel; **COD** and **Direct Bank Transfers** are deferred.
- `[Project Decision]` Baseline workflow: **Orders → Payments → Gateway Settlements → Bank Transactions**.
- `[Project Decision]` **Finance Operations** is the primary MIZAN user; **Data Team** (`Data Engineers and Data Teams`) is the secondary technical user.
- `[Project Decision]` MIZAN is initially a **Local Developer Tool** using **Synthetic Financial Data**, structured as a **Modular Monolith**, enforcing **Conservative Matching**.
- `[Project Decision]` **Read-Only Source Integrity:** MIZAN must not automatically alter source financial records or make financial adjustments.

### 6.2 Scenario Assumptions

| ID | Statement | Rationale | Impact if Invalidated |
| :--- | :--- | :--- | :--- |
| `ASM-002` | *(Reused)* Northstar Commerce has no verified operational problems; reconciliation gaps are designed scenario cases used to test MIZAN. | Anchors Section `5.6` exception paths without fabricating real-world incidents. | Designed scenario test cases would change if different test scenarios were requested. |
| `ASM-004` | *(Reused)* Northstar Commerce sells physical B2C retail goods online (no B2B, POS, or marketplace payouts). | Keeps Stage 1 order creation and fulfillment focused on direct B2C retail. | Additional commercial flows would expand Stage 1 states. |
| `ASM-007` | *(Reused)* Baseline order processing covers creation, confirmation/cancellation, payment processing/capture, fulfillment, and delivery, with non-linear variations. | Defines Stage 1 steps and non-linear cancellations/declines. | Checkout workflow variations (`OQ-024`) shift which orders await payment. |
| `ASM-008` | *(Reused)* Synthetic gateway data represents Payment Attempt, Authorization, Capture, and Refund events/statuses distinctly. | Supports Stage 2 lifecycle separation and Stage 3 refund deductions. | Combined auth-capture exports would collapse two intermediate statuses. |
| `ASM-009` | *(Reused)* Gateways bundle eligible captures, refunds, fees, and any included adjustments (`OQ-012`) into periodic net `EGP` settlement batches deposited into Northstar's bank after clearing lag. | Explains Stages 3 and 4, batching (`N:1`), and date lag without assuming every possible adjustment type is in scope. | Non-netted 1:1 payouts would eliminate batch-level gross-to-net differences. |
| `ASM-010` | *(Reused)* Finance Operations performs human reconciliation review and initial exception investigation across the three adjacent stage pairs. | Defines Section `5.8` investigation activities. | Automated investigation tracking or workflow changes would expand `03-product/` scope. |
| `ASM-011` | *(Reused)* Data Team prepares and validates input files, runs MIZAN locally, and investigates technical data issues, separate from business decisions. | Defines Section `5.9` technical workflow. | Role separation remains conceptual even if operated by one developer locally. |
| `ASM-012` | *(Reused)* Delivery Provider handles physical parcel delivery only, with no cash collection or settlement role. | Preserves strict boundary between physical delivery and financial flows in `5.1`–`5.2`. | Re-introducing COD later adds courier cash-remittance steps (`OQ-008`). |
| `ASM-013` | The Order Management System (`OMS`), Payment Gateway, and Bank are independent source systems (whereas Settlement Reports are records produced by the Payment Gateway rather than a separate independent system); IDs and timestamps may differ across records, and no universal cross-system identifier is guaranteed in the scenario. | Reflects realistic cross-system independence motivating multi-stage reconciliation and Section `5.7` handoffs without misclassifying gateway reports as a separate fourth source system. | If a single universal reference propagated cleanly through every bank narrative, cross-stage matching would simplify substantially. |
| `ASM-014` | Finance Operations reviews financial consistency across the three adjacent comparisons (`Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, `Gateway Settlements ↔ Bank Transactions`) using traceable evidence to preserve visibility across all adjacent stages, without requiring those comparisons to be executed in a strict chronological sequence. | Preserves stage-by-stage accountability for declines, captures, fees, and bank clearing lags while allowing flexible investigation review order. | Direct Order-to-Bank comparison without intermediate settlement visibility would obscure gateway fees and batching. |

### 6.3 Open Questions

#### Carried Open Questions Directly Affecting This Workflow
- `OQ-010` (`company-profile.md`): **Order Eligibility Milestone for Reconciliation** — Which order lifecycle milestone (`Order Created`, `Order Confirmed`, `Payment Captured`, `Order Fulfilled`, or `Order Delivered`) makes an order eligible for reconciliation? *(Related to, but distinct from, `OQ-024`.)*
- `OQ-011` (`company-profile.md`): **Number of gateways and bank accounts** (single vs. multiple payment gateways and corporate `EGP` bank accounts).
- `OQ-012` (`company-profile.md`): **Refund and adjustment event scope** (cancellations, full/partial refunds, partial captures, and whether adjustment examples such as chargebacks, dispute reversals, reserve holds, or reserve releases are included in the initial scenario).
- `OQ-014` (`business-context-and-operating-model.md`): **Gateway Operating Parameters** — What illustrative payment gateway settlement cadence, cutoff rules, fee structure, and payout delays should be modeled in the fictional scenario? *(Related to, but distinct from, `OQ-022`.)*
- `OQ-015` (`business-context-and-operating-model.md`): **Order source of truth** (OMS alone vs. OMS + separate accounting/ERP ledger).
- `OQ-016`–`OQ-021` (`stakeholders-and-responsibilities.md`): **Responsibility and approval boundaries** (discrepancy acceptance/closure approval `OQ-016`, Finance vs. Data Team tie-breaking `OQ-017`, source record correction approval `OQ-018`, delayed payout confirmation/escalation `OQ-019`, refund/chargeback review ownership `OQ-020`, and periodic data-completeness sign-off `OQ-021`).

#### New Workflow Open Questions

| ID | Question | Context / Dependency | Target Discovery Document |
| :--- | :--- | :--- | :--- |
| `OQ-022` | **Business-Approved Timing Tolerance & Delay Thresholds:** What business-approved timing tolerances and thresholds should distinguish normal clearing or payout delays from delayed-settlement or delayed-bank-posting exceptions? | Distinct from `OQ-014`: gateway operating behavior (cadence, cutoffs, fees, payout delays) and business-approved delay tolerances are related but separate decisions. | `01-business/pain-points-and-business-problems.md`, `02-domain/conservative-matching-rules.md` |
| `OQ-023` | **Period Cutoff & In-Flight Transaction Handling:** How should periodic financial data exports (`Orders`, `Payments`, `Settlements`, `Bank Statements`) align at cutoff boundaries so legitimate in-flight transactions across period-end are distinguished from missing records? | Exports cut at midnight or month-end naturally leave recent captures unsettled or recent settlements unposted. | `01-business/pain-points-and-business-problems.md`, `02-domain/reconciliation-domain-model.md` |
| `OQ-024` | **Order Confirmation vs. Payment Capture Sequence:** What is the exact sequence between Order Confirmation and Payment Capture in Northstar Commerce's baseline checkout flow (for example, capture before confirmation vs. confirmation after authorization and before delayed capture)? | Distinct from `OQ-010`: `OQ-024` determines the operational order-vs-capture sequence, whereas `OQ-010` determines which order milestone makes an order eligible for reconciliation. | `01-business/business-requirements.md`, `02-domain/reconciliation-domain-model.md` |

### 6.4 Out of Scope

- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **Multi-currency / FX** workflows.
- `[Out of Scope]` Formal discrepancy/exception taxonomy (`02-domain/discrepancy-and-exception-taxonomy.md`).
- `[Out of Scope]` Exact matching tolerances, delay thresholds, fee percentages, or vendor-specific gateway schedules.
- `[Out of Scope]` Database schemas, canonical data models, APIs, CLI commands, system architecture, and application code.

---

## 7. References

1. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Master documentation navigation, roadmap, and project decision baseline (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
2. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Governance principles, epistemic classifications, standard structure, traceability rules, and approval workflow (`OQ-001`–`OQ-002`).
3. [company-profile.md](./company-profile.md) (`Approved`) — Fictional Northstar Commerce profile, baseline scope (`EGP` Online Card Payments), actors, and conceptual systems context (`ASM-002`–`ASM-006`, `OQ-008`–`OQ-013`).
4. [business-context-and-operating-model.md](./business-context-and-operating-model.md) (`Approved` by Project Owner; file metadata header on disk not modified in this task) — Baseline operating model, lifecycles, normal variations, timestamps, and MIZAN context (`ASM-007`–`ASM-009`, `OQ-014`–`OQ-015`).
5. [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) (`Approved` by Project Owner; file metadata header on disk not modified in this task) — Stakeholder profiles, workflow responsibilities, handoffs, Finance Operations vs. Data Team separation, and boundary Open Questions (`ASM-010`–`ASM-012`, `OQ-016`–`OQ-021`).

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/01-business/current-state-financial-workflow.md` (`Pending Review`), documenting Northstar Commerce's fictional baseline workflow (`Orders → Payments → Gateway Settlements → Bank Transactions`), stage-by-stage details, exceptions/alternative paths, record handoffs, Finance Operations & Data Team/MIZAN workflows, timing windows, and separated decisions, assumptions (`ASM-013`–`ASM-014`), and open questions (`OQ-022`–`OQ-024`). |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Clarified unresolved Order Confirmation vs. Payment Capture sequence (`OQ-024`) across prose, table, and Mermaid diagram; clarified Card Network and Card Issuer as external card-flow participants rather than additional Northstar stakeholders; qualified adjustment examples as subject to `OQ-012`; removed premature technical hash references from Section `5.6`; refined `ASM-013` (identifying OMS, Payment Gateway, and Bank as independent source systems while Settlement Reports come from the Payment Gateway) and `ASM-014` (removing strict chronological comparison sequence requirement); made `OQ-014` vs. `OQ-022` and `OQ-010` vs. `OQ-024` explicitly distinct; and updated reference status wording for `business-context-and-operating-model.md` and `stakeholders-and-responsibilities.md` to reflect Project Owner approval. |
| `2026-12-22` | `Draft` | Documentation / Coding Agent | Documentation reconciliation: corrected the stale technical design folder reference in the introduction from `05-technical-design/` to `06-technical-design/`. No workflow content, decision, assumption, identifier, Open Question, or status changed. |
