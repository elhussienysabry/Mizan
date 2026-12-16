# MIZAN — Domain Glossary

## 1. Purpose

This document establishes a precise, shared reconciliation vocabulary for the **MIZAN** project. It defines the core business, settlement, banking, and reconciliation terms used across **Orders → Payments → Gateway Settlements → Bank Transactions** so that Finance Operations, the Data Team, and downstream product and technical documents interpret the same words consistently.

The glossary records and distinguishes existing terms; it does not create new project decisions, resolve any Open Question, define matching rules or tolerances, define an exception taxonomy, or specify data schemas, classes, APIs, or code.

## 2. Scope

**In Scope:**

- **Document Scope Requirement:** The **34 required domain terms** organized into four groups:
  - **Core Business Entities:** `Order`, `Payment`, `Payment Attempt`, `Gateway Transaction`, `Authorization`, `Capture`, `Refund`.
  - **Settlement and Banking Concepts:** `Gateway Settlement`, `Settlement Batch`, `Settlement Line`, `Bank Transaction`, `Bank Credit`, `Gross Amount`, `Net Payout`, `Gateway Fee`, `Refund Deduction`, `Adjustment`, `Settlement Date`, `Bank Posting Date`.
  - **Reconciliation Concepts:** `Reconciliation`, `Reconciliation Run`, `Reconciliation Stage`, `Reconciliation Boundary`, `Comparison Unit`, `Matching`, `Match Group`, `Confirmed Match`, `Unmatched Record`, `Ambiguous Candidate`, `Discrepancy`, `Exception`, `Investigation`, `Evidence`, `Evidence Packet`.
  - **Lifecycle and Relationship Terminology:** explicit clarifications for key term pairs and groups.
- `[Project Decision]` The baseline scenario scope: **Northstar Commerce**, a fictional mid-sized Egyptian B2C e-commerce company, using **synthetic financial data** in `EGP` only, **Online Card Payments through a Payment Gateway** only, along **Orders → Payments → Gateway Settlements → Bank Transactions**.
- Preservation of the ten required domain rules, existing `ASM-NNN` and `OQ-NNN` references, and existing distinctions among Project Decisions, Assumptions, Constraints, Open Questions, Out-of-Scope items, and General Domain Principles.

**Out of Scope:**

- `[Out of Scope]` Resolving, downgrading, or rewriting any Open Question, including `OQ-001` through `OQ-027`.
- `[Out of Scope]` Introducing a new project-wide identifier convention, including any domain-rule prefix such as `DR-NNN` (`OQ-001` remains unresolved).
- `[Out of Scope]` Formal matching rules, tolerance boundaries, scoring, ambiguity criteria, or timing thresholds (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Formal discrepancy and exception taxonomies, severity classifications, or closure/approval procedures (`OQ-016`).
- `[Out of Scope]` Database schemas, canonical data models, classes, API/CLI contracts, user interfaces, code, or implementation decisions.
- `[Out of Scope]` Vendor-specific behavior, fee rates or percentages, VAT treatment, settlement schedules, cutoff hours, or reserve terms (`CN-08`, `OQ-014`).
- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **multi-currency / FX** workflows (`OQ-008`, `OQ-009`).

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (`Pending Review`) |

This document is **not** `Approved`. Only the Project Owner has approval authority for this document and for the MIZAN project baseline.

## 4. Context

`[Verified Fact]` *(Project Discovery State)* **Northstar Commerce** is a fictional case study, not a real company. No stakeholder interviews, real financial statements, vendor contracts, or verified operational incidents exist. All business processes, problems, exceptions, and data described for Northstar Commerce are designed scenario material (`ASM-002`, `PD-02`, `PD-08`). Current data and evaluation use **Synthetic Financial Data**.

`[Project Decision]` The baseline workflow is **Orders → Payments → Gateway Settlements → Bank Transactions** in `EGP` only, using **Online Card Payments through a Payment Gateway** only (`PD-05`, `PD-06`, `PD-07`). Cash on Delivery, Direct Bank Transfers, and multi-currency support are deferred.

`[Project Decision]` MIZAN applies **Conservative Matching** and has **read-only source integrity**: it must never automatically modify source financial records, issue refunds, post journal entries, or make financial adjustments (`PD-10`, `PD-11`, `CN-05`, `CN-06`).

This glossary builds on the existing documentation baseline:

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) and [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md);
- approved [company-profile.md](../01-business/company-profile.md);
- the business context, stakeholder, workflow, problem, goals/KPIs, requirements, and assumptions/constraints documents under `docs/01-business/`.

Where the source documents distinguish a **General Domain Principle** (for example, the distinction between authorization and capture, or between capture and bank receipt) from a **Northstar-specific Assumption**, that distinction is preserved here.

## 5. Main Content

### 5.1 Reading Conventions

- Each defined term uses the same fields: **Term**, **Definition**, **Context in MIZAN**, **Related Terms**, and, where useful, **Example or Important Distinction**.
- Existing epistemic labels are used inline where needed: `[Project Decision]`, `[Assumption]`, `[General Domain Principle]`, `[Open Question]`, and `[Out of Scope]`. Baseline scope and integrity statements remain `[Project Decision]`; scenario lifecycle details referenced through `ASM-NNN` remain `[Assumption]`; payment-domain distinctions remain `[General Domain Principle]`; unresolved matters remain `[Open Question]`; and deferred channels/features remain `[Out of Scope]`.
- Definitions summarize existing source documents rather than extending them. Source references are included in **Context in MIZAN** and **References**.
- Existing `ASM-NNN`, `OQ-NNN`, `PD-NN`, `CN-NN`, `BP-NNN`, `BR-NNN`, and provisional `BG-NNN`/`KPI-NNN` labels are cited only as already used in source documents. No new project-wide identifier prefix is introduced (`OQ-001` remains unresolved).
- Terms are referenced by their term name and this document's section headings, not by invented domain-rule identifiers.

---

### 5.2 Core Business Entities

#### Order

- **Term:** Order
- **Definition:** A commercial customer purchase record created when a shopper submits checkout in Northstar Commerce's storefront. An Order records the ordered items, quantities, discounts, shipping details, expected `EGP` total, order status, and relevant order timestamps.
- **Context in MIZAN:** The Order is the **Stage 1 (`Orders`)** commercial record created in the Order Management System (OMS). It is the commercial baseline that downstream payment captures must account for, although the exact lifecycle milestone at which an order becomes eligible for reconciliation is unresolved (`OQ-010`), and the sequence between Order Confirmation and Payment Capture is unresolved (`OQ-024`). An Order does not confirm payment capture or bank receipt.
- **Related Terms:** Payment, Payment Attempt, Capture, Reconciliation Stage, Comparison Unit.
- **Important Distinction:** Order value is the commercial amount of the purchase; it is not the same as captured amount, settled amount, or banked amount.

#### Payment

- **Term:** Payment
- **Definition:** The payment-domain concept and workflow stage (`Payments`) representing a customer's card-payment activity associated with an Order, as recorded by the Payment Gateway. Payment is understood through distinct gateway events and statuses—Payment Attempt, Authorization, Capture, and Refund—rather than a single binary "paid" flag.
- **Context in MIZAN:** `Payments` is **Stage 2** of the baseline workflow. Synthetic gateway data is assumed to represent payment attempts, authorizations, captures, and refunds distinctly (`ASM-008`), supporting reconciliation at the **Orders ↔ Payments** and **Payments ↔ Gateway Settlements** boundaries. The source documents do not define a separate implementation entity for "Payment"; this glossary uses the term as the umbrella payment-domain concept covering those gateway events.
- **Related Terms:** Order, Payment Attempt, Gateway Transaction, Authorization, Capture, Refund, Reconciliation Stage.
- **Important Distinction:** Payment is not synonymous with Payment Attempt, Authorization, or Capture, and neither a payment record nor a capture proves that funds reached Northstar's bank account.

#### Payment Attempt

- **Term:** Payment Attempt
- **Definition:** Any individual customer effort to pay for an Order through the payment gateway, including failed, declined, timed-out, abandoned, or retried attempts. One Order may have several Payment Attempts (`1:N`).
- **Context in MIZAN:** Recorded by the Payment Gateway in **Stage 2 (`Payments`)**, typically linked to a merchant order reference. Preserving the full `1:N` attempt history prevents failed retries from being misread as duplicate captures and prevents attempts from being treated as captured money (`BR-004`, `ASM-008`).
- **Related Terms:** Payment, Authorization, Capture, Gateway Transaction, Order.
- **Example or Important Distinction:** A declined attempt followed by a successful retry comprises two Payment Attempts; only the successful capture is captured money.

#### Gateway Transaction

- **Term:** Gateway Transaction
- **Definition:** A gateway-originated source record or reference representing gateway-side payment activity or outcomes—such as a payment attempt, an authorization outcome, a capture, or a refund—as provided by the Payment Gateway export. The gateway reference associated with a Gateway Transaction, and the exact meaning and availability of any gateway identifier, depend on the actual source export.
- **Context in MIZAN:** Gateway records originate from the external Payment Gateway and contain payment attempts, authorization outcomes, captures, refunds, and gateway references, but the approved business documents do not establish exact identifier semantics for each event or status (`ASM-008`, `ASM-013`). Gateway references and timestamps are generated independently of OMS Order references, Settlement Batch references, and bank references, and no universal cross-system identifier is assumed (`ASM-013`). Gateway records belong to **Stage 2 (`Payments`)**, with capture and refund records feeding into **Stage 3 (`Gateway Settlements`)**.
- **Related Terms:** Payment, Payment Attempt, Authorization, Capture, Refund, Settlement Line, Bank Transaction.
- **Important Distinction:** A Gateway Transaction is a gateway-originated source record or reference, not an Order record, not a settlement batch, and not a Bank Transaction.

#### Authorization

- **Term:** Authorization
- **Definition:** Approval by the card issuer—communicated through the payment gateway—to reserve or approve the requested card amount for a payment attempt. An Authorization may expire or be voided and may never be captured.
- **Context in MIZAN:** A payment-domain event within **Stage 2 (`Payments`)** (`ASM-008`). Authorization timing relative to order confirmation and capture remains subject to `OQ-024`. **Authorization does not prove capture, settlement, or bank receipt.**
- **Related Terms:** Payment Attempt, Capture, Gateway Transaction, Order.
- **Important Distinction:** Authorization is a reservation/approval signal; Capture is the confirmation of an amount to be collected. An authorized-only payment is never counted as captured money.

#### Capture

- **Term:** Capture
- **Definition:** The payment-gateway step that confirms an authorized amount (in full or partially) to be collected through the payment processing flow. Captured funds must still pass through clearing and gateway settlement before any bank deposit occurs.
- **Context in MIZAN:** A payment-domain event within **Stage 2 (`Payments`)** (`ASM-008`). Multiple or partial captures for one Order are possible (`1:N`), and capture timing relative to order confirmation is unresolved (`OQ-024`). Partial-capture and adjustment scope remains subject to `OQ-012`. **Capture does not prove that money has reached Northstar's bank account.**
- **Related Terms:** Authorization, Payment Attempt, Gateway Transaction, Refund, Gateway Settlement, Comparison Unit.
- **Important Distinction:** Capture is not settlement and not a bank credit. An order may have one or more captures, including partial or duplicate captures.

#### Refund

- **Term:** Refund
- **Definition:** A reversal returning previously captured funds—in full or partially—back to the customer's card. A Refund reduces the net amount owed to Northstar in a settlement batch or appears as a settlement deduction/adjustment.
- **Context in MIZAN:** Recorded by the Payment Gateway in **Stage 2 (`Payments`)** and reflected as an offset in a settlement batch in **Stage 3 (`Gateway Settlements`)**, possibly in a later batch than the original capture (`BP-006`, `BR-007`). Which refund and adjustment events are within the initial scenario boundary remains unresolved (`OQ-012`), as does review ownership (`OQ-020`). MIZAN never issues refunds (`PD-11`).
- **Related Terms:** Capture, Refund Deduction, Settlement Batch, Settlement Line, Adjustment.
- **Important Distinction:** A Refund is a customer-funds reversal event; a Refund Deduction is its representation as a deduction inside a settlement batch. A partial refund does not imply full-amount equivalence with the original capture.

---

### 5.3 Settlement and Banking Concepts

#### Gateway Settlement

- **Term:** Gateway Settlement
- **Definition:** The payment-gateway process of calculating what it owes Northstar Commerce and preparing a bulk payout to Northstar's bank account. It groups eligible captured payments, refunds, gateway fees, and applicable adjustments into one or more settlement batches, issues a settlement report, and determines the net payout.
- **Context in MIZAN:** **Stage 3 (`Gateway Settlements`)** of the baseline workflow. Settlement reports are produced by the Payment Gateway rather than by a separate independent source system (`ASM-013`). Settlement is neither capture nor bank receipt, and exact cadence, cutoffs, fee structure, and payout delays are unresolved (`OQ-014`, `ASM-009`).
- **Related Terms:** Settlement Batch, Settlement Line, Gross Amount, Net Payout, Gateway Fee, Refund Deduction, Adjustment, Settlement Date.
- **Example or Important Distinction:** Gateway Settlement is the process/stage; a Settlement Batch is one batch produced by that process.

#### Settlement Batch

- **Term:** Settlement Batch
- **Definition:** A group of eligible transactions—captured payments, refunds, fees, and any included adjustments—locked by the Payment Gateway under a Settlement Batch ID for a payout cycle, with a settlement report listing constituent lines and summary totals.
- **Context in MIZAN:** A **Stage 3 (`Gateway Settlements`)** record. One batch typically contains many payment/refund transactions (`N:1` from payments to batch) and may include documented fees and adjustments (`ASM-009`). Batch composition, fee rules, and adjustment types remain dependent on `OQ-012` and `OQ-014`.
- **Related Terms:** Gateway Settlement, Settlement Line, Gross Amount, Net Payout, Bank Credit, Settlement Date.
- **Important Distinction:** A Settlement Batch is a group and summary; a Settlement Line is one constituent item inside it. One settlement batch is not necessarily one bank credit.

#### Settlement Line

- **Term:** Settlement Line
- **Definition:** A conceptual itemized component of a settlement batch or settlement report, where such detail is provided—for example, a captured-payment entry, refund deduction entry, fee entry, or adjustment entry—that identifies the component and supports traceability to its batch and underlying source record where evidence exists.
- **Context in MIZAN:** A **Stage 3 (`Gateway Settlements`)** concept used to link individual captures and refunds to a Settlement Batch and to decompose gross-to-net differences (`BR-006`, `BR-007`, `BR-008`). The exact representation, format, or mandatory structure of settlement lines—and whether a given source export provides line-level detail—is not specified or approved by this glossary.
- **Related Terms:** Settlement Batch, Gateway Settlement, Gateway Transaction, Refund Deduction, Gateway Fee, Adjustment, Gross Amount.
- **Important Distinction:** A Settlement Line is a conceptual itemized component within a batch where provided; it is not a Bank Transaction and not itself a payout.

#### Bank Transaction

- **Term:** Bank Transaction
- **Definition:** A line item recorded by Northstar's bank on the corporate `EGP` bank statement, including amount and currency, account context, applicable bank-provided date field(s), and a bank-generated reference or narrative. A bank-provided identifier or reference may be present where available.
- **Context in MIZAN:** A **Stage 4 (`Bank Transactions`)** record from the Bank, which is an independent source system (`ASM-013`). In the baseline flow, the relevant bank transaction is the credit representing a gateway settlement payout, though the bank statement may also contain debits or bank charges. Bank narratives and bank-provided references may be incomplete, truncated, or different from gateway references, may omit the gateway Settlement Batch ID, and generally do not contain individual Order IDs (`BP-008`, `BR-009`).
- **Related Terms:** Bank Credit, Bank Posting Date, Gateway Settlement, Settlement Batch, Reconciliation Boundary.
- **Important Distinction:** A Bank Transaction is authoritative bank-recorded cash movement; it is not a gateway transaction, settlement batch, or order.

#### Bank Credit

- **Term:** Bank Credit
- **Definition:** A Bank Transaction representing incoming funds credited to Northstar Commerce's corporate `EGP` bank account. In the baseline Online Card Payments flow, it represents a gateway settlement payout (in clean cases equal to the Net Payout, though intermediary bank charges or combined/split transfers may create differences).
- **Context in MIZAN:** The **Stage 4 (`Bank Transactions`)** outcome at the **Gateway Settlements ↔ Bank Transactions** boundary. Settlement payouts and bank credits typically map `1:1`, but may also split (`1:N`) or group (`N:1`); this relationship is not strictly one-to-one (`ASM-009`, `BR-010`). Bank credits with no traceable settlement payout are surfaced for review, and a missing bank record is not proof of financial loss (`BR-009`, `BR-014`).
- **Related Terms:** Bank Transaction, Bank Posting Date, Net Payout, Settlement Batch, Unmatched Record.
- **Important Distinction:** A Bank Credit is evidence of bank receipt on the statement; it is not itself proof that every underlying order was validly captured, nor is a missing Bank Credit proof of loss.

#### Gross Amount

- **Term:** Gross Amount
- **Definition:** In the settlement context, the sum of positive captured transaction amounts included in a settlement batch before subtracting refunds, gateway fees, or adjustments.
- **Context in MIZAN:** A **Stage 3 (`Gateway Settlements`)** batch summary component used to explain gross-to-net differences (`BR-008`, `BP-007`). It is distinct from Order value, from net payout, and from the bank credit.
- **Related Terms:** Settlement Batch, Settlement Line, Net Payout, Refund Deduction, Gateway Fee, Adjustment.
- **Important Distinction:** Gross Amount is the pre-deduction batch total of positive captures; it is not the amount deposited into the bank account.

#### Net Payout

- **Term:** Net Payout
- **Definition:** The final `EGP` payout amount calculated by the payment gateway for a settlement batch after applying documented refund deductions, gateway fees, and adjustments (which may reduce or increase the total) to the Gross Amount.
- **Context in MIZAN:** A **Stage 3 (`Gateway Settlements`)** settlement-report value. It is the amount expected to be transferred to Northstar's corporate bank account and compared against Stage 4 bank credits at the **Gateway Settlements ↔ Bank Transactions** boundary (`BR-008`, `BR-009`). Net Payout differences must be explained only with documented/evidenced components; fee and adjustment scope remains subject to `OQ-012` and `OQ-014`.
- **Related Terms:** Gross Amount, Gateway Fee, Refund Deduction, Adjustment, Settlement Batch, Bank Credit.
- **Important Distinction:** Net Payout is gateway-calculated; it is not itself proof of bank receipt until matched to authoritative bank evidence.

#### Gateway Fee

- **Term:** Gateway Fee
- **Definition:** A processing commission, per-transaction charge, or related fee charged by the Payment Gateway and deducted from a settlement payout when netted at source (or possibly billed separately, depending on unresolved scenario parameters).
- **Context in MIZAN:** A documented component in **Stage 3 (`Gateway Settlements`)** that may explain part of the difference between Gross Amount and Net Payout (`BR-008`, `BP-007`). MIZAN must not invent fee percentages, fee types, VAT treatment, or vendor rules; these remain unresolved (`CN-08`, `OQ-014`). A fee requires documented/evidenced support to explain a variance.
- **Related Terms:** Gross Amount, Net Payout, Adjustment, Settlement Line.
- **Important Distinction:** Gateway Fee is a potential documented deduction; an unexplained gross-to-net residual must not be assumed to be a fee.

#### Refund Deduction

- **Term:** Refund Deduction
- **Definition:** The negative offset within a settlement batch representing a processed full or partial Refund, reducing the payout; a refund may appear as a deduction in a later settlement batch than its original capture.
- **Context in MIZAN:** A **Stage 3 (`Gateway Settlements`)** component tied to a Refund record in **Stage 2 (`Payments`)** (`BP-006`, `BR-007`). Where link evidence is insufficient, the refund deduction must be surfaced as unmatched or ambiguous rather than forced to an arbitrary capture or order. Refund and adjustment scope remains subject to `OQ-012`.
- **Related Terms:** Refund, Settlement Batch, Settlement Line, Gross Amount, Net Payout, Adjustment.
- **Important Distinction:** Refund Deduction is the settlement-batch deduction; Refund is the underlying reversal event. A partial refund deduction does not require full-amount equivalence to the original capture.

#### Adjustment

- **Term:** Adjustment
- **Definition:** Another gateway balance movement included in a settlement batch that may decrease or increase the payout. Possible examples only include chargeback holds, dispute reversals, reserve holds, or reserve releases; not every example is confirmed within the initial baseline.
- **Context in MIZAN:** A **Stage 3 (`Gateway Settlements`)** component whose inclusion in baseline scope remains unresolved (`OQ-012`, `ASM-009`). Adjustments must be documented or evidenced to explain settlement differences; MIZAN must not invent undocumented adjustments (`BR-008`, `CN-08`).
- **Related Terms:** Gateway Fee, Refund Deduction, Net Payout, Settlement Batch, Settlement Line.
- **Important Distinction:** Adjustment is a gateway settlement component, not automatically an error, loss, or fee. Its exact approved types remain an Open Question.

#### Settlement Date

- **Term:** Settlement Date
- **Definition:** The business date assigned by the payment gateway when a settlement batch is finalized or its payout is initiated.
- **Context in MIZAN:** The **Stage 3 (`Gateway Settlements`)** date used in timing comparisons with `Bank Posting Date` (`BR-011`). It must be tracked separately from capture date, bank posting date, and data ingestion time. Exact timing tolerances and delay thresholds remain unresolved (`OQ-022`), as do gateway timing parameters (`OQ-014`).
- **Related Terms:** Settlement Batch, Bank Posting Date, Gateway Settlement, Reconciliation Run.
- **Important Distinction:** Settlement Date need not equal Bank Posting Date; clearing cutoffs, weekends, and holidays can create a lag.

#### Bank Posting Date

- **Term:** Bank Posting Date
- **Definition:** The date on which Northstar's bank records/posts a Bank Transaction—such as a settlement credit—to Northstar's corporate account statement.
- **Context in MIZAN:** The **Stage 4 (`Bank Transactions`)** date. It typically lags the Settlement Date due to interbank clearing, bank cutoffs, weekends, or holidays (`BR-011`, `BP-010`). If a source export separately provides a Value Date, it is a distinct bank-provided date field and must not be treated as interchangeable with Bank Posting Date; this glossary does not define bank-specific value-date semantics or timing rules. Business-approved timing tolerances remain unresolved (`OQ-022`). Data ingestion time is separate and reflects when exports are loaded into MIZAN, not when the bank posted the funds.
- **Related Terms:** Bank Transaction, Bank Credit, Settlement Date, Reconciliation Run.
- **Important Distinction:** Bank Posting Date is the date the bank records/posts the transaction. It need not equal Settlement Date, and equal calendar dates across stages are not required for a valid relationship or used alone to declare missing money. Where a source export separately provides a Value Date, it remains a distinct bank-provided field.

---

### 5.4 Reconciliation Concepts

#### Reconciliation

- **Term:** Reconciliation
- **Definition:** The business activity of comparing financial records across independent sources and adjacent workflow stages to determine whether and how they correspond, and to surface confirmed matches, unmatched records/exceptions, and ambiguous candidates with traceable evidence.
- **Context in MIZAN:** MIZAN performs reconciliation across the three adjacent boundaries—**Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions**—under **Conservative Matching** (`PD-10`, `BR-001`, `ASM-014`). Reconciliation supports Finance Operations' review; it does not prove financial correctness, eliminate all discrepancies, or replace human investigation.
- **Related Terms:** Reconciliation Run, Reconciliation Stage, Reconciliation Boundary, Matching, Discrepancy, Exception, Evidence Packet.
- **Important Distinction:** Reconciliation is broader than matching: matching produces boundary-level dispositions, while reconciliation also includes stage processing, evidence traceability, exception surfacing, and investigation support.

#### Reconciliation Run

- **Term:** Reconciliation Run
- **Definition:** A single execution of MIZAN against a declared immutable input snapshot, rule/configuration version, and declared scope/period, producing outcomes and evidence for that snapshot.
- **Context in MIZAN:** Each run is associated with run history, input snapshot/period context, and rule version so outcomes can be reviewed and reproduced (`BR-018`). Controlled re-execution on identical inputs and rules must not duplicate reconciliation records or match outcomes. **Run consistency/repeatability is not correctness.**
- **Related Terms:** Reconciliation, Reconciliation Stage, Reconciliation Boundary, Evidence Packet, Match Group.
- **Important Distinction:** A Reconciliation Run is one execution; a Reconciliation Stage is a workflow stage. A run spans stages and boundaries and does not impose one global disposition on a source record.

#### Reconciliation Stage

- **Term:** Reconciliation Stage
- **Definition:** One of the four workflow stages whose source records enter MIZAN: **Orders**, **Payments**, **Gateway Settlements**, and **Bank Transactions**.
- **Context in MIZAN:** Each eligible in-scope source record at a stage receives exactly one **stage-level processing outcome**—processed successfully, rejected with reason, or marked not applicable by a declared processing rule—separate from boundary-level reconciliation dispositions (`BR-001`). Stage coverage and boundary coverage are reported separately and never blended. Order eligibility depends on `OQ-010` and `OQ-024`; gateway/account scope depends on `OQ-011`.
- **Related Terms:** Reconciliation Boundary, Comparison Unit, Order, Payment, Gateway Settlement, Bank Transaction.
- **Important Distinction:** A Reconciliation Stage is not a Reconciliation Boundary; an intermediate-stage record may have one stage-level processing outcome and participate in multiple boundary-level dispositions.

#### Reconciliation Boundary

- **Term:** Reconciliation Boundary
- **Definition:** One of the three declared adjacent stage-to-stage comparison boundaries: **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions**.
- **Context in MIZAN:** Each eligible **Comparison Unit** at a boundary receives one declared boundary-level reconciliation disposition: **Confirmed Match**, **Unmatched / Exception**, or **Ambiguous Candidate** (`BR-001`, `BR-014`). Finance Operations reviews all three adjacent boundaries without a required strict chronological order (`ASM-014`). Exact comparison-unit definitions and matching rules remain subject to `OQ-004` and related Open Questions.
- **Related Terms:** Reconciliation Stage, Comparison Unit, Matching, Confirmed Match, Unmatched Record, Ambiguous Candidate.
- **Important Distinction:** A boundary is between stages, not a stage itself; outcomes are reported separately per boundary and are not blended across boundaries.

#### Comparison Unit

- **Term:** Comparison Unit
- **Definition:** The item evaluated at one declared adjacent stage boundary—for example, an eligible order-to-capture relationship, a settlement batch-to-bank credit relationship under `1:1`, `1:N`, or `N:1` mapping, or another declared boundary unit.
- **Context in MIZAN:** Each eligible Comparison Unit receives exactly one boundary-level disposition (`BR-001`, `BR-023`). The unit type and definition must be stated because `1:N` and `N:1` relationships prevent raw record counts from being compared naively across stages. Exact unit definitions depend on unresolved rules (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`).
- **Related Terms:** Reconciliation Boundary, Matching, Match Group, Confirmed Match, Unmatched Record, Ambiguous Candidate.
- **Important Distinction:** A Comparison Unit is not necessarily a single source record; one source record may participate in multiple comparison units across or within boundaries.

#### Matching

- **Term:** Matching
- **Definition:** The evaluation activity that determines whether records or comparison units across a boundary correspond under declared rules and available evidence, producing a boundary-level disposition (Confirmed Match, Unmatched / Exception, or Ambiguous Candidate).
- **Context in MIZAN:** MIZAN follows **Conservative Matching** (`PD-10`, `CN-07`): when multiple plausible candidates exist and evidence does not disambiguate them, MIZAN does not guess and assigns **Ambiguous Candidate**. Matching does not rely only on equal amounts or calendar dates and does not assume a universal identifier (`ASM-013`). Exact rules, tolerances, and ambiguity criteria remain unresolved (`OQ-004`). Matching must handle `1:N` and `N:1` relationships (`BR-023`).
- **Related Terms:** Reconciliation, Comparison Unit, Match Group, Confirmed Match, Ambiguous Candidate, Unmatched Record.
- **Important Distinction:** Matching is a rule-governed evaluation under evidence, not arbitrary first-match selection. **Ambiguous Candidate is never a Confirmed Match.**

#### Match Group

- **Term:** Match Group
- **Definition:** A grouping of the source record(s) or comparison elements that together form one confirmed matched relationship at a boundary, preserving the composition of the related records where `1:N` or `N:1` relationships exist.
- **Context in MIZAN:** Finance Operations reviews matched groups at a boundary with their linked source evidence (`BR-019`). Examples include a settlement payout matched to its bank credit, one payout matched to multiple split bank credits, or multiple settlement batches grouped into one bank credit (`BR-010`, `BR-023`). The exact representation or grouping limits are not defined by this glossary.
- **Related Terms:** Confirmed Match, Comparison Unit, Reconciliation Boundary, Evidence Packet.
- **Important Distinction:** A Match Group represents a confirmed relationship composition; an Ambiguous Candidate preserves a set of unconfirmed plausible candidates and is not a Match Group.

#### Confirmed Match

- **Term:** Confirmed Match
- **Definition:** A boundary-level reconciliation disposition in which a comparison unit's records are linked under declared rules and available supporting evidence, with the relationship and composition supported by that evidence.
- **Context in MIZAN:** One of the three boundary dispositions (`BR-001`, `BR-013`). Confirmed Match counts toward match coverage (`KPI-002`), but match coverage is not correctness; correctness is evaluated separately against synthetic ground truth where applicable. A Confirmed Match at a boundary does not prove downstream bank receipt for that boundary or financial correctness beyond the confirmed relationship.
- **Related Terms:** Matching, Match Group, Comparison Unit, Ambiguous Candidate, Unmatched Record, Evidence Packet.
- **Important Distinction:** A Confirmed Match requires sufficient disambiguating evidence under declared rules; equal amounts/nearby dates alone or an Ambiguous Candidate never produce a Confirmed Match.

#### Unmatched Record

- **Term:** Unmatched Record
- **Definition:** A record or comparison unit that is not a Confirmed Match and not an Ambiguous Candidate at a boundary, recorded as an **Unmatched / Exception** disposition with an explicit reason category or unresolved marker and supporting evidence.
- **Context in MIZAN:** Every eligible comparison unit not confirmed matched and not ambiguous receives this disposition (`BR-014`). Causes may include missing counterparts, timing differences, export gaps, eligibility effects, or unexplained anomalies; MIZAN does not assume a root cause. **Missing or unmatched records do not prove financial loss**, and unresolved exceptions remain open for human investigation rather than being auto-closed or written off.
- **Related Terms:** Confirmed Match, Ambiguous Candidate, Exception, Discrepancy, Evidence Packet, Investigation.
- **Important Distinction:** Unmatched is a boundary outcome, not proof of loss, error, or confirmed root cause. Ambiguous Candidate is a separate disposition and is not an Unmatched Record.

#### Ambiguous Candidate

- **Term:** Ambiguous Candidate
- **Definition:** A boundary-level reconciliation disposition assigned when two or more plausible candidate counterparts satisfy declared candidate criteria and available evidence does not disambiguate them. The candidate set and supporting evidence are preserved, and the case remains unconfirmed for human review.
- **Context in MIZAN:** Required by **Conservative Matching** (`PD-10`, `CN-07`, `BR-013`). MIZAN must not select a candidate arbitrarily. Ambiguous Candidate is counted as boundary coverage because it was explicitly examined, but **it is never counted as a Confirmed Match**. Exact candidate criteria and ambiguity thresholds remain unresolved (`OQ-004`).
- **Related Terms:** Matching, Confirmed Match, Unmatched Record, Comparison Unit, Evidence Packet, Investigation.
- **Important Distinction:** Ambiguous Candidate is not a Confirmed Match and not evidence of loss; a lower match rate may reflect correct conservative restraint.

#### Discrepancy

- **Term:** Discrepancy
- **Definition:** An observed difference or inconsistency between records, stages, or expected values—for example an order-to-capture amount variance, an unexplained gross-to-net residual, an unexpected missing counterpart, or a status/timing inconsistency—that is not explained by documented or evidenced components under declared rules.
- **Context in MIZAN:** A discrepancy may be resolved by additional evidence or remain unexplained for investigation; it must be reported without inventing a cause, fee, loss, or adjustment (`BR-008`, `BR-022`). Formal discrepancy categories and classification taxonomy are deferred to `docs/02-domain/discrepancy-and-exception-taxonomy.md`; closure/acceptance approval authority remains unresolved (`OQ-016`).
- **Related Terms:** Exception, Unmatched Record, Ambiguous Candidate, Evidence, Investigation.
- **Important Distinction:** A discrepancy is an observed difference or unresolved inconsistency; it is not automatically an error, financial loss, or fraud. Conversely, normal netting or timing differences supported by documented components are not discrepancies.

#### Exception

- **Term:** Exception
- **Definition:** A condition or reconciliation outcome surfaced for human review because it is not a confirmed match or requires investigation—such as an unmatched record, an unresolved discrepancy or difference, or a case requiring escalation. In business usage, ambiguous candidates are also held for human review, while remaining a distinct reconciliation disposition.
- **Context in MIZAN:** Exceptions are reviewed by Finance Operations (`PD-03`, `ASM-010`) using traceable evidence; MIZAN supports investigation without replacing human judgment or forcing closure (`BR-014`, `BR-019`). A missing or unmatched record is not automatically an exception indicating loss, and formal exception categories, severity, closure, and escalation ownership remain unresolved (`OQ-016`–`OQ-020`). The exact distinction between exception categories and dispositions will be refined in the planned exception taxonomy.
- **Related Terms:** Unmatched Record, Ambiguous Candidate, Discrepancy, Investigation, Evidence Packet, Reconciliation Boundary.
- **Important Distinction:** Discrepancy describes a difference/inconsistency; Exception describes a case surfaced for human investigation. Not every discrepancy becomes an exception in the same category, and an exception does not prove loss or error.

#### Investigation

- **Term:** Investigation
- **Definition:** The human-driven review process in which Finance Operations examines reconciliation outputs and linked source evidence to assess unmatched, ambiguous, delayed, or inconsistent records, distinguish likely timing or data differences from unresolved discrepancies, record observations, and escalate when appropriate.
- **Context in MIZAN:** Finance Operations performs initial investigation and routes suspected technical export/data issues to the Data Team (`ASM-010`, `ASM-011`, `BR-019`, `BR-021`). Formal closure/approval authority, cross-team tie-breaking, source-change approval, delayed-payout escalation ownership, refund/chargeback review ownership, and retained investigation notes/status scope remain unresolved (`OQ-016`–`OQ-020`, `OQ-025`). MIZAN must not force closure or assert unsupported root causes.
- **Related Terms:** Exception, Evidence, Evidence Packet, Unmatched Record, Ambiguous Candidate, Reconciliation Run.
- **Important Distinction:** Investigation is human review and judgment; it is not automatic matching, and MIZAN does not replace it or approve its outcomes for the Project Owner.

#### Evidence

- **Term:** Evidence
- **Definition:** Source-grounded information used to support or explain a reconciliation outcome or investigation—such as source record identifiers, `EGP` amounts, statuses, relevant stage timestamps, batch membership, and run/rule references—which must remain traceable to original source records.
- **Context in MIZAN:** Evidence is preserved without fabricating links or values; unavailable fields are explicitly marked with their source reference (`BR-002`, `BR-017`, `PD-11`). Absence of evidence, an unavailable-field marker, packet completeness, coverage, and reprocessing consistency do not prove evidence sufficiency, correctness, or financial truth (`BR-017`, `BR-022`).
- **Related Terms:** Evidence Packet, Investigation, Reconciliation Run, Confirmed Match, Unmatched Record, Ambiguous Candidate.
- **Important Distinction:** Evidence is the underlying traceable information; an Evidence Packet is the structured output record assembled for a specific outcome. Evidence sufficiency is distinct from packet completeness.

#### Evidence Packet

- **Term:** Evidence Packet
- **Definition:** The structured set of traceable elements accompanying each match, unmatched exception, or ambiguous candidate output, including relevant source record identifier(s), `EGP` amount(s), relevant stage timestamp(s), input snapshot/run/rule-version reference, and disposition/reason code or explicit unresolved marker, with unavailable source fields explicitly marked and referenced.
- **Context in MIZAN:** Required so Finance Operations can inspect linked source evidence across the four stages without manually assembling exports (`BR-017`). Exact interaction/presentation mechanism and retained investigation notes/status scope remain unresolved (`OQ-006`, `OQ-025`). Packet completeness measures presence of required elements (or explicit unavailable markers), **not evidence sufficiency, correctness, or audit compliance**.
- **Related Terms:** Evidence, Investigation, Reconciliation Run, Confirmed Match, Unmatched Record, Ambiguous Candidate.
- **Important Distinction:** A complete Evidence Packet can still contain insufficient or unavailable evidence; packet completeness must never be presented as proof of a valid financial conclusion.

---

### 5.5 Lifecycle and Relationship Terminology

#### Order Value vs. Captured Amount

- **Order value** is the commercial `EGP` amount of the Order (merchandise plus applicable shipping, less discounts, subject to cancellation/return policies). The exact order lifecycle milestone for reconciliation eligibility remains unresolved (`OQ-010`).
- **Captured amount** is the amount confirmed as captured through the payment gateway for that Order, across one or more captures, and may be partial or duplicated.
- A difference between them may reflect legitimate partial capture or a documented adjustment, or may be unexplained; it is not automatically an error, unpaid order, or duplicate-paid order (`BP-017`, `BR-005`, `OQ-012`). Neither amount proves settlement or bank receipt.

#### Payment Attempt vs. Payment

- **Payment Attempt** is one individual customer effort to pay, including failed, declined, timed-out, or retried attempts; one Order may have multiple attempts (`1:N`).
- **Payment** is the broader payment-domain concept and workflow stage covering the gateway payment activity for an Order, understood through distinct events—attempt, authorization, capture, refund—not a single "paid" flag (`ASM-008`).
- Multiple attempts do not by themselves indicate duplicate captures or captured money (`BR-004`).

#### Authorization vs. Capture

- **Authorization** approves/reserves the requested card amount on the customer's card and may expire, be voided, or never be captured.
- **Capture** confirms an authorized amount (in full or partially) to be collected through the payment processing flow.
- **Authorization does not prove capture**, and neither Authorization nor Capture proves settlement or bank receipt (`ASM-008`, `BR-003`). Timing between order confirmation, authorization, and capture remains subject to `OQ-024`.

#### Capture vs. Settlement

- **Capture** confirms funds to be collected from the customer through the payment gateway but they have not reached Northstar's bank account.
- **Settlement** is the gateway's later process of aggregating eligible captures, refunds, fees, and adjustments into settlement batches and calculating net payouts.
- **Capture does not prove settlement**, and **captured payments still clear and settle** before any bank deposit. **Settlement does not prove bank receipt** either.

#### Settlement vs. Bank Deposit

- **Settlement** is the gateway-side batch calculation and payout process (Stage 3), with a **Settlement Date** assigned by the gateway.
- A **Bank Deposit** (represented in the baseline by a **Bank Credit**) is the bank's posting of incoming funds to Northstar's corporate account (Stage 4). The **Bank Posting Date** is the date the bank records/posts that transaction; if a source export separately provides a **Value Date**, it is a distinct bank-provided field and not interchangeable with Bank Posting Date.
- **Settlement is not bank deposit**; the dates may differ due to clearing, cutoffs, weekends, or holidays (`BR-011`). Settlement-to-bank mapping is not strictly one-to-one: typical `1:1`, split `1:N`, or grouped `N:1` (`ASM-009`, `BR-010`). A missing bank record does not prove loss.

#### Settlement Batch vs. Settlement Line

- A **Settlement Batch** is the group/summary of transactions locked by the gateway under a Settlement Batch ID for one payout cycle, with gross, refunds, fees, adjustments, net payout, and settlement date.
- A **Settlement Line** is a conceptual itemized component within that batch or report (capture, refund deduction, fee, or adjustment) where such line-level detail is provided, supporting traceability of batch membership.
- Where line-level detail is provided, one batch can represent many payment and refund components (`N:1`); a batch is not a bank transaction, and a line is neither a separate payout nor a bank transaction.

#### Gross Amount vs. Net Payout

- **Gross Amount** is the sum of positive captured transactions included in a settlement batch before deductions.
- **Net Payout** is the gateway's final payout calculation after documented refunds, gateway fees, and adjustments are applied (adjustments may reduce or increase the total).
- The difference is normal when explained by documented/evidenced components; unexplained residuals must not be assumed to be fees, errors, or losses (`BP-007`, `BR-008`). Net Payout is still not proof of bank receipt. How documented adjustments and fees are approved remains subject to `OQ-012` and `OQ-014`.

#### Reconciliation Run vs. Reconciliation Stage

- A **Reconciliation Run** is a single MIZAN execution against a declared immutable input snapshot, rule version, and scope/period, with preserved run history and reproducibility.
- A **Reconciliation Stage** is one of the four workflow stages—Orders, Payments, Gateway Settlements, Bank Transactions—with stage-level processing outcomes per eligible source record.
- A run spans stages and boundaries; a stage is not a run, and stage-level processing outcomes do not impose one global reconciliation disposition across boundaries (`BR-001`, `BR-018`). **Run consistency is not correctness.**

#### Confirmed Match vs. Ambiguous Candidate vs. Unmatched Record

- **Confirmed Match:** boundary-level disposition where records/comparison units are linked under declared rules and sufficient disambiguating evidence.
- **Ambiguous Candidate:** boundary-level disposition where multiple plausible candidates exist and evidence does not disambiguate them; the candidate set is preserved for human review and is **never counted as a Confirmed Match**.
- **Unmatched Record:** boundary-level disposition recorded as Unmatched / Exception when a unit is neither Confirmed Match nor Ambiguous Candidate, with an explicit reason category or unresolved marker; it is not automatically loss or a confirmed root cause.
- Every eligible comparison unit at a boundary receives exactly one of these three dispositions (`BR-001`, `BR-013`, `BR-014`).

#### Discrepancy vs. Exception

- A **Discrepancy** is an observed difference or inconsistency between records/stages/expected values not explained by documented/evidenced components under declared rules.
- An **Exception** is a condition or outcome surfaced for human investigation—such as an unmatched record, unresolved discrepancy, or escalation case; ambiguous candidates are also held for human review while retaining their distinct disposition.
- A discrepancy is not automatically an error or loss; an exception is not proof of error or loss, and not every difference is a discrepancy. Formal discrepancy/exception taxonomy, severity, closure, and escalation authority remain to be defined in the planned taxonomy document and unresolved Open Questions (`OQ-016`–`OQ-020`).

---

### 5.6 Domain Rules Preserved in This Glossary

1. **Authorization does not prove capture.** An approved reservation may expire, be voided, or remain uncaptured (`BR-003`).
2. **Capture does not prove bank receipt.** Captured funds must still pass through clearing and gateway settlement before any bank posting (`ASM-009`, `BR-006`).
3. **Captured payments still clear and settle.** Capture is not settlement and is not bank deposit.
4. **Settlement batches can contain multiple payments.** One Settlement Batch typically aggregates many captured payments and refunds (`N:1`), plus documented fees and adjustments where in scope (`ASM-009`).
5. **Settlement-to-bank relationships are not strictly one-to-one.** Typical `1:1` mapping does not exclude split (`1:N`) or grouped (`N:1`) deposits (`BR-010`, `BR-023`).
6. **Fees, refunds, and adjustments require evidence.** Gross-to-net differences may be explained only by documented/evidenced components under approved rules; unexplained residuals are not assumed to be fees, errors, or losses (`BR-007`, `BR-008`, `CN-08`).
7. **Missing or unmatched does not prove loss.** Missing records, unmatched records, and timing differences are not automatically financial loss or confirmed root cause (`BR-009`, `BR-014`).
8. **Ambiguous candidates are not confirmed matches.** Conservative Matching preserves candidate sets and refuses arbitrary selection (`PD-10`, `CN-07`, `BR-013`).
9. **MIZAN is read-only for source financial records.** MIZAN never automatically modifies source records, issues refunds, posts journal entries, or makes financial adjustments (`PD-11`, `CN-05`, `CN-06`, `BR-020`).
10. **Northstar Commerce is fictional and uses synthetic data.** All scenario problems, processes, and data are designed case-study material, not verified real-world facts or incidents (`ASM-002`, `PD-02`, `PD-08`).

---

## 6. Assumptions and Open Questions

### 6.1 Document-Specific Assumptions

No new project-wide assumptions are introduced by this glossary. Terms restate existing General Domain Principles and existing Northstar Commerce scenario statements. The glossary adopts no new vendor behavior, fee rates, settlement schedules, timing thresholds, or financial parameter values.

### 6.2 Open Questions Preserved (Unresolved)

All existing Open Questions remain unresolved. Those most directly relevant to the glossary's terms are:

| Open Question | Relevance to Glossary Terms |
| :--- | :--- |
| `OQ-001` | Domain traceability identifier convention remains unresolved; terms are referenced by name and section, and no `DR-NNN` or similar prefix is introduced. |
| `OQ-004` | Exact Conservative Matching rules, tolerances, candidate criteria, and ambiguity boundaries behind Matching, Confirmed Match, and Ambiguous Candidate remain unresolved. |
| `OQ-006` | How Finance Operations interacts with MIZAN affects presentation of Evidence Packets and Investigation outputs; no interface assumption is made. |
| `OQ-010` | Which Order milestone makes an Order eligible for reconciliation remains unresolved. |
| `OQ-011` | Single vs. multiple payment gateways and corporate bank accounts remains unresolved. |
| `OQ-012` | Scope of refunds, partial captures, and adjustment events (including possible examples such as chargebacks, dispute holds, reserves) remains unresolved. |
| `OQ-014` | Illustrative gateway settlement cadence, payout delay range, and fee/adjustment structure remain unresolved; no vendor-specific behavior is assumed. |
| `OQ-016` | Authority to approve discrepancy resolution/closure remains unresolved. |
| `OQ-017`–`OQ-020` | Cross-team disagreement ownership, source-change approval, delayed-payout escalation, and refund/chargeback review ownership remain unresolved. |
| `OQ-021` | Formal data-completeness sign-off role and procedure remain unresolved. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds for Settlement Date / Bank Posting Date comparisons remain unresolved. |
| `OQ-023` | Period-cutoff and in-flight transaction handling remain unresolved. |
| `OQ-024` | Sequence between Order Confirmation and Payment Capture remains unresolved. |
| `OQ-025` | Scope of retained investigation status/notes alongside MIZAN outputs remains unresolved. |

`OQ-026` (official Business Goal/KPI identifier convention) and `OQ-027` (business register path alignment) are unaffected by this glossary; no `BG-NNN` or `KPI-NNN` label is claimed as an official project-wide identifier here, and no file path other than this glossary is addressed.

### 6.3 Documentation Conflict Note (For Project Owner Review)

A wording inconsistency exists in the source baseline concerning Settlement-to-Bank cardinality:

- `company-profile.md` §5.4, *Lifecycle Comparison Across Payment Channels*, summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1`, omitting split `1:N`.
- The detailed statements in `company-profile.md` §5.6–§5.7, `business-context-and-operating-model.md` §5.6–§5.7 and §5.10, `current-state-financial-workflow.md` §5.5, and `BR-010` explicitly include **`1:1`, `1:N` (split), and `N:1` (grouped)**.

This glossary follows the detailed statements (`1:1`, `1:N`, `N:1`) and preserves the discrepancy here for Project Owner review. This note does not resolve any Open Question or modify any source document.

---

## 7. References

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) — Project baseline, roadmap, status lifecycle, and established decisions.
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) — Documentation principles, epistemic classifications, standard structure, traceability, and approval rules.
- [company-profile.md](../01-business/company-profile.md) — Fictional Northstar Commerce profile, payment channel scope, actors, systems context, and scenario assumptions.
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) — Operating model, order/payment/settlement/bank lifecycles, timestamps, and relationship cardinalities.
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md) — Stakeholder roles, handoffs, and Finance Operations vs. Data Team boundaries.
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) — Four-stage current-state workflow, exception scenarios, handoffs, and timing.
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) — Designed scenario problems (`BP-001`–`BP-017`), root-cause/symptom distinctions, and investigation challenges.
- [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) — Goals, provisional KPIs, measurement definitions, and interpretation guardrails.
- [business-requirements.md](../01-business/business-requirements.md) — Business requirements (`BR-001`–`BR-023`), reconciliation boundaries, evidence, and governance obligations.
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) — Project Decisions, Assumptions, Constraints, and Open Questions registers.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/02-domain/domain-glossary.md` defining 34 terms across Core Business Entities, Settlement and Banking Concepts, and Reconciliation Concepts; adding lifecycle and relationship clarifications; preserving the ten required domain rules; referencing existing `ASM` and `OQ` identifiers without resolving them or introducing new identifier conventions; and noting the Settlement-to-Bank `1:N` summary-table wording conflict for Project Owner review. No other files were modified. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Applied targeted refinements: corrected the 34-term coverage statement to a document-scope requirement; clarified Gateway Transaction as a gateway-originated source record/reference without assuming per-event identifier semantics; clarified Bank Transaction identifiers/references as available where provided; clarified Settlement Line as a conceptual itemized component where detail is provided; and separated Bank Posting Date from an optional distinct bank-provided Value Date. Preserved all 34 terms, domain rules, references, Open Questions, and the cardinality conflict note. No other files were modified. |
