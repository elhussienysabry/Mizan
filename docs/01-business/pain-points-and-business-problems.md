# Northstar Commerce — Pain Points & Business Problems

## 1. Purpose

This document explains the financial reconciliation and investigation problems that **MIZAN** is intended to address within the fictional **Northstar Commerce** case study. It connects the documented baseline workflow to concrete reconciliation pain points, operational consequences, potential business impacts, and the business rationale for a dedicated reconciliation and investigation engine:

```mermaid
flowchart LR
    CW["Current Workflow\n(Orders -> Payments ->\nSettlements -> Bank)"] --> BP["Business Problem\n(BP-001 .. BP-017)"]
    BP --> OC["Operational Consequence\n(Manual Effort & Ambiguity)"]
    OC --> BI["Potential Business Impact\n(Delayed Visibility & Weak Auditability)"]
    BI --> MZ["Why MIZAN Is Needed\n(Conservative Matching & Evidence)"]
```

Specifically, this document shows why a complete, traceable reconciliation and investigation workflow provides greater business reliability than a basic script that merely compares two CSV files.

## 2. Scope

**In Scope:**
- Problem context explaining why reconciling independent financial records along **Orders → Payments → Gateway Settlements → Bank Transactions** (`EGP` only, Online Card Payments only) is difficult in the Northstar Commerce scenario.
- Seventeen designed scenario pain points (`BP-001` through `BP-017`) across the four financial stages, pre-reconciliation data inputs, cross-stage matching, timing cutoffs, and investigation workflows.
- Clear separation between root causes/contributing conditions, observable symptoms, investigation challenges, and potential business consequences.
- Qualitative potential business impacts, stakeholder-specific impacts, scenario limitations of manual spreadsheet reconciliation, and business justification for MIZAN's capabilities.
- Traceable Business Problem Register (`BP-NNN`) for downstream Business Requirements (`BR-NNN`) and Product Requirements (`PR-NNN`).

**Out of Scope:**
- Business Requirements (`BR-NNN`), Business Goals/KPIs, and Product Requirements (`PR-NNN`).
- Deferred payment channels (**Cash on Delivery (COD)** and **Direct Bank Transfers**) and multi-currency / foreign-exchange (FX) workflows.
- Formal discrepancy classification taxonomies (planned in `docs/02-domain/discrepancy-and-exception-taxonomy.md`).
- Numerical severity scores, frequency estimates, financial loss claims, fee schedules, SLA thresholds, or vendor claims.
- Software architecture, database schemas, API/CLI design, matching algorithms, or application code.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-22` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

## 4. Context

This document builds directly on the six approved MIZAN foundation and business discovery documents: [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), [company-profile.md](./company-profile.md), [business-context-and-operating-model.md](./business-context-and-operating-model.md), [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md), and [current-state-financial-workflow.md](./current-state-financial-workflow.md).

`[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce enterprise modeled in `EGP` only for **Online Card Payments** along **Orders → Payments → Gateway Settlements → Bank Transactions**. MIZAN is initially scoped as a **Local Developer Tool** operating on **Synthetic Financial Data**, following **Conservative Matching**, serving **Finance Operations** (primary user) and the **Data Team** (secondary technical user), with strict **read-only source integrity** (MIZAN must never automatically modify source financial records or make financial adjustments).

`[Verified Fact]` *(Project Discovery State)* Northstar Commerce is not a real company. No real stakeholder interviews, historical operational records, vendor contracts, financial statements, or verified company incidents exist. **All business problems documented below are designed case-study problems (`Designed Scenario Problem`) or scenario assumptions—never verified facts about a real-world business.** All previously logged Open Questions remain unresolved until Project Owner review.

---

## 5. Main Content

### 5.1 Problem Context

In the Northstar Commerce scenario, reconciling end-to-end `EGP` card sales from customer checkout to corporate bank deposit is inherently challenging because four financial stages (`Orders`, `Payments`, `Gateway Settlements`, `Bank Transactions`) span three independent source systems (**Order Management System (`OMS`)**, **Payment Gateway**, and **Bank**) plus gateway-generated **Settlement Reports**.

Key structural drivers of complexity include:

- **Independent source systems (`ASM-013`):** Northstar's OMS, the external Payment Gateway, and the Bank each maintain their own records and identifiers. Their independence does not guarantee a shared identifier or complete cross-system reconciliation, so records from one stage may require additional evidence to be linked reliably to another stage.
- **Different identifiers and timestamps (`ASM-013`):** Each system generates its own local IDs (`Order ID`, `Gateway Transaction ID`, `Settlement Batch ID`, `Bank Transaction ID` / narrative) and records its own local timestamps (`Order Created At`, `Payment Captured At`, `Settlement Date`, `Bank Posting Date`), with no universal key guaranteed across all four stages.
- **Different transaction lifecycles (`ASM-007`, `ASM-008`):** Orders can be created, confirmed, cancelled, fulfilled, or returned; payments involve distinct `Payment Attempt`, `Authorization`, `Capture`, and `Refund` events (`OQ-024`). Neither order creation nor card authorization confirms cash settlement.
- **Settlement batching (`ASM-009`):** Gateways consolidate many individual captures and refunds into periodic bulk settlement batches (`N:1`), disconnecting individual order totals from individual bank statement lines.
- **Net payouts after fees, refunds, and adjustments (`ASM-009`, `OQ-012`):** Gateway payouts deposit **net** `EGP` amounts rather than gross captured totals, because refunds, gateway processing fees, and any applicable adjustments are deducted before payout.
- **Differences between financial events and bank cash movement:** Commercial sales recognition (`OQ-010`), card capture confirmation, gateway batch finalization, and bank account posting happen on different dates across clearing cutoffs and Egyptian banking weekends/holidays. Moreover, a settlement payout typically maps `1:1` to a bank credit, but may also split (`1:N`) or group (`N:1`).
- **Export and data completeness challenges (`OQ-021`, `OQ-023`):** Financial records arrive via periodic exports prepared for analysis; missed period slices, overlapping re-exports, missing reference fields, or period-end cutoff shifts can distort reconciliation views before matching even begins.

*(Scope Note: These structural conditions explain why discrepancies can arise across runs—not that every problem occurs in every reconciliation run.)*

---

### 5.2 Business Pain Points

The seventeen pain points below describe designed case-study scenarios grounded in [current-state-financial-workflow.md](./current-state-financial-workflow.md). Each entry addresses what happens, where it occurs, affected stakeholders, why investigation is difficult, and what operational or business consequence may result.

#### Stage 1 & Stage 2 (`Orders ↔ Payments`)

1. **Orders Without Successful Captured Payments (`BP-001`)**
   - *What happens:* An order exists in the OMS (for example, `Order Confirmed` or `Order Fulfilled` depending on `OQ-010`), yet no matching captured `EGP` payment exists in Payment Gateway records.
   - *Where it occurs:* Between **Stage 1 (`Orders`)** and **Stage 2 (`Payments`)**.
   - *Affected stakeholders:* **Finance Operations**, **Northstar Commerce**.
   - *Why it is difficult to identify or investigate:* Without clear eligibility boundaries (`OQ-010`) and checkout sequence rules (`OQ-024`), abandoned checkouts, expired authorizations, declined cards, and legitimately uncollected orders look identical at surface level to genuinely unlinked or failed-capture orders.
   - *Potential consequence:* Goods could be fulfilled or counted commercially without confirmed payment capture, or Finance Operations spends unnecessary time reviewing non-eligible abandoned carts.

2. **Payments Without Clearly Linked Orders (`BP-002`)**
   - *What happens:* A payment record in Payment Gateway data (such as a capture or another payment event) cannot be reliably matched to an OMS Order record, for example because the merchant order reference is missing, malformed, or mismatched.
   - *Where it occurs:* Between **Stage 1 (`Orders`)** and **Stage 2 (`Payments`)**.
   - *Affected stakeholders:* **Finance Operations**, **Data Team**, **Northstar Commerce**.
   - *Why it is difficult to identify or investigate:* When order references are missing or formatted inconsistently across systems (`ASM-013`), analysts cannot tell from a payment line alone whether the customer order failed to record in OMS, was recorded under another reference, or reflects an export omission; candidate orders identified only by amount and date may also be ambiguous, with Conservative Matching ambiguity criteria still unresolved (`OQ-004`).
   - *Potential consequence:* Customer payment funds cannot be traced cleanly to commercial sales, delaying fulfillment validation, payment attribution, or refund investigation.

3. **Multiple Payment Attempts Obscuring Order Payment Status (`BP-003`)**
   - *What happens:* A single order accumulates multiple gateway payment attempts (declines, timeouts, and retries) alongside or instead of a final capture (`1:N`).
   - *Where it occurs:* **Stage 2 (`Payments`)** and **`Orders ↔ Payments`**.
   - *Affected stakeholders:* **Finance Operations**, **Customer** *(indirectly in scenario)*, **Northstar Commerce**.
   - *Why it is difficult to identify or investigate:* Simple order-to-payment comparisons that do not separate `Payment Attempt`, `Authorization`, and `Capture` statuses (`ASM-008`) risk treating failed retries as duplicate payment issues or miscounting authorized-only attempts as captured money.
   - *Potential consequence:* Analysts waste investigation time filtering noisy attempt histories and risk misinterpreting true payment status.

4. **Duplicate Captures for a Single Order (`BP-004`)**
   - *What happens:* More than one successful capture occurs (and potentially enters settlement) for a single OMS Order ID.
   - *Where it occurs:* **Stage 2 (`Payments`)** propagating into **Stage 3 (`Gateway Settlements`)**.
   - *Affected stakeholders:* **Finance Operations**, **Northstar Commerce**, **Customer**, **Payment Gateway**.
   - *Why it is difficult to identify or investigate:* Duplicate captures may have distinct gateway transaction IDs and slightly different timestamps from retries/double submissions; basic total-matching scripts or ungrouped comparisons may link one capture and ignore the second.
   - *Potential consequence:* Potential over-collection from customers, downstream refund/dispute exposure, and inaccurate revenue-to-cash reconciliation if unnoticed.

5. **Order-to-Capture Amount Differences Including Partial Captures (`BP-017`)**
   - *What happens:* The captured `EGP` amount on a gateway payment differs from the OMS order total or expected amount—for example a partial capture, a capture spread across more than one partial capture, or an unexplained under-capture or over-capture.
   - *Where it occurs:* Between **Stage 1 (`Orders`)** and **Stage 2 (`Payments`)**, with downstream effects in **Stage 3 (`Gateway Settlements`)**.
   - *Affected stakeholders:* **Finance Operations**, **Northstar Commerce**, **Data Team** *(for possible data inconsistencies)*.
   - *Why it is difficult to identify or investigate:* Some amount differences are normal (for example partial fulfillment or documented order adjustments), while others may indicate missing or erroneous capture data; the approved scope of partial captures and related adjustments remains open (`OQ-012`), and multiple partial captures must be examined together.
   - *Potential consequence:* An order may be misclassified as unpaid or duplicate-paid, or Finance Operations may form an inaccurate view of ordered value versus captured value.

#### Stage 2 & Stage 3 (`Payments ↔ Gateway Settlements`)

6. **Captured Payments Delayed or Missing From Settlement Batches (`BP-005`)**
   - *What happens:* A payment shows `Captured` in Stage 2, yet does not appear in expected Gateway Settlement Reports within typical settlement timing expectations.
   - *Where it occurs:* Between **Stage 2 (`Payments`)** and **Stage 3 (`Gateway Settlements`)**.
   - *Affected stakeholders:* **Finance Operations**, **Payment Gateway**.
   - *Why it is difficult to identify or investigate:* Because exact gateway cutoffs and settlement delay parameters are external (`OQ-014`) and business tolerance thresholds are separate (`OQ-022`), Finance Operations cannot easily distinguish an in-flight capture waiting for the next batch from a held or dropped transaction—especially when ownership for confirming delayed payouts is undefined (`OQ-019`).
   - *Potential consequence:* Delayed visibility into unsettled receivables and stalled follow-up with the Payment Gateway.

7. **Refunds Difficult to Trace Through Settlement Deductions (`BP-006`)**
   - *What happens:* A full or partial refund issued for a cancelled or returned order may appear as a negative offset in a settlement batch—potentially a later batch—rather than cancelling the original payment line directly.
   - *Where it occurs:* **Stage 2 (`Payments`)** and **Stage 3 (`Gateway Settlements`)**.
   - *Affected stakeholders:* **Finance Operations**, **Northstar Commerce**, **Payment Gateway**.
   - *Why it is difficult to identify or investigate:* A refund may appear in a later settlement batch than the original capture, may carry its own `Refund ID`, and in partial-refund cases may represent only a fraction of the original order amount. The approved scope of refunds and related adjustments remains unresolved (`OQ-012`), as does ownership for reviewing refunds and chargebacks (`OQ-020`).
   - *Potential consequence:* Difficulty verifying whether commercial returns properly align with settlement deductions, creating unverified net payout gaps.

8. **Gross-to-Net Settlement Amount Differences (`BP-007`)**
   - *What happens:* The net `EGP` payout of a settlement batch differs from the sum of gross captured payments included in that batch because of gateway fees, refunds, and any included adjustments (`OQ-012`).
   - *Where it occurs:* **Stage 3 (`Gateway Settlements`)** and **`Payments ↔ Gateway Settlements`**.
   - *Affected stakeholders:* **Finance Operations**, **Payment Gateway**.
   - *Why it is difficult to identify or investigate:* Comparing gross order or payment totals directly against net bank deposits fails whenever fees, refunds, and possible adjustments (e.g., potential dispute/reserve entries subject to `OQ-012`) are netted inside a multi-transaction batch without itemized reconciliation.
   - *Potential consequence:* Unexplained differences between gross captured sales and settled cash, masking unexpected fee deductions or unlinked adjustments.

#### Stage 3 & Stage 4 (`Gateway Settlements ↔ Bank Transactions`)

9. **Settlement Payouts Difficult to Identify in Bank Statements (`BP-008`)**
   - *What happens:* A finalized Gateway Settlement Batch payout has a corresponding bank credit, but bank statement references may be truncated, changed, formatted differently, or omit the gateway's `Settlement Batch ID`.
   - *Where it occurs:* Between **Stage 3 (`Gateway Settlements`)** and **Stage 4 (`Bank Transactions`)**.
   - *Affected stakeholders:* **Finance Operations**, **Bank**, **Payment Gateway**.
   - *Why it is difficult to identify or investigate:* Bank statement references are generated by banking systems and generally do not contain individual Order IDs; references may differ from, truncate, or omit the gateway's `Settlement Batch ID` (`ASM-013`). Without structured evidence linking batch amounts, dates, and gateway references, identifying the corresponding bank credit manually may be difficult and error-prone.
   - *Potential consequence:* Settled payouts may appear temporarily "unmatched" in bank reconciliation and require manual cross-checking across statements and gateway records.

10. **Split or Grouped Bank Credits (`BP-009`)**
   - *What happens:* A single gateway settlement payout arrives as multiple bank statement credits (`1:N`), or multiple settlement batches arrive combined into a single bank credit (`N:1`).
   - *Where it occurs:* Between **Stage 3 (`Gateway Settlements`)** and **Stage 4 (`Bank Transactions`)**.
   - *Affected stakeholders:* **Finance Operations**, **Bank**, **Payment Gateway**.
   - *Why it is difficult to identify or investigate:* Simple `1:1` matching checks fail immediately when one payout is split or multiple batches are grouped; verifying whether a bank credit covers two specific settlement batches requires multi-record aggregation and careful ambiguity checking.
   - *Potential consequence:* False missing-deposit flags or false unmatched settlement alerts, increasing manual investigation overhead.

11. **Delayed Bank Postings (`BP-010`)**
    - *What happens:* A gateway finalizes a settlement payout on `Settlement Date`, but the bank credit appears one or more business days later on `Bank Posting Date` (or appears missing altogether within a short export window).
    - *Where it occurs:* **Stage 4 (`Bank Transactions`)** and **`Gateway Settlements ↔ Bank Transactions`**.
    - *Affected stakeholders:* **Finance Operations**, **Bank**, **Payment Gateway**.
    - *Why it is difficult to identify or investigate:* Interbank clearing lags, Egyptian weekends/holidays, and cutoff boundaries cause normal date differences; without explicit timing rules (`OQ-022`), normal posting lag looks identical to a missing bank credit until later statements arrive.
    - *Potential consequence:* Inability to quickly separate expected clearing delays from truly unposted settlement payouts (`OQ-019`).

#### Data Preparation, Cross-Stage Matching & Investigation Workflow

12. **Missing or Duplicated Exported Records (`BP-011`)**
    - *What happens:* Periodic exports extracted from OMS, Payment Gateway, or Bank Statements omit valid transactions (e.g., partial date extraction) or include overlapping records twice across consecutive files.
    - *Where it occurs:* Pre-reconciliation data export & ingestion (**Data Team** input preparation).
    - *Affected stakeholders:* **Data Team** (technical cause investigation), **Finance Operations** (misleading exceptions during review).
    - *Why it is difficult to identify or investigate:* From Finance Operations' perspective, an omitted export row looks indistinguishable from a missing payment or missing bank deposit, while a duplicated export row mimics a duplicate capture or duplicate settlement unless export logs and row completeness are checked (`OQ-021`).
    - *Potential consequence:* Business analysts spend time chasing phantom financial discrepancies caused by upstream file-export defects (`OQ-017`).

13. **Incomplete or Inconsistent Source Data (`BP-012`)**
    - *What happens:* Exported records contain missing reference fields, inconsistent status labels, varying date/timezone representations, or partial attributes across independent sources.
    - *Where it occurs:* Across exports from **OMS**, **Payment Gateway**, **Settlement Reports**, and **Bank Statements**.
    - *Affected stakeholders:* **Data Team**, **Finance Operations**.
    - *Why it is difficult to identify or investigate:* When merchant order references are blank or timestamps reflect different system timezones/formats, deterministic linking breaks down and technical validation errors can blur into business exceptions (`OQ-017`). Periodic data-completeness sign-off also remains unresolved (`OQ-021`).
    - *Potential consequence:* Higher volumes of unmatched records and fragile manual cleanups that risk altering original source meaning if not controlled; any correction to source records lies outside MIZAN under open governance (`OQ-018`).

14. **Ambiguous Matching Candidates (`BP-013`)**
    - *What happens:* Two or more unrelated transactions share identical `EGP` amounts and close timestamps without unique cross-system reference IDs (for example, multiple orders of the same basket price or two equal-value settlement batches).
    - *Where it occurs:* Cross-stage matching (**`Orders ↔ Payments`**, **`Payments ↔ Settlements`**, **`Settlements ↔ Bank`**).
    - *Affected stakeholders:* **Finance Operations**, **Data Team**.
    - *Why it is difficult to identify or investigate:* Weak automated scripts or rushed human checks may arbitrarily link the first matching amount ("false positive match"), hiding a real missing record alongside an unrelated match. Under **Conservative Matching**—whose exact ambiguity criteria remain unresolved (`OQ-004`)—such candidates must remain unlinked until disambiguated.
    - *Potential consequence:* Either silent reconciliation corruption (if matched aggressively) or growing queues of ambiguous items needing careful human review.

15. **Period Cutoff and In-Flight Transaction Complications (`BP-014`)**
    - *What happens:* Transactions occurring near the boundary of a reconciliation period (such as day-end or month-end) appear in an earlier stage export (e.g., `Orders` or `Payments`) while their downstream settlement or bank posting falls into the following period's export (`OQ-023`).
    - *Where it occurs:* Cross-stage boundaries across all four stages (`Orders → Payments → Gateway Settlements → Bank Transactions`).
    - *Affected stakeholders:* **Finance Operations**, **Data Team**.
    - *Why it is difficult to identify or investigate:* Looking at a single period's isolated files makes normal in-flight transactions look missing; reconciling across periods requires preserving run state and comparing across period boundaries.
    - *Potential consequence:* Recurring period-end false discrepancies and repeated manual re-checking across consecutive cycles.

16. **High Manual Investigation Effort Across Multiple Records and Sources (`BP-015`)**
    - *What happens:* To investigate a single exception, Finance Operations must manually inspect OMS order details, multiple gateway attempt/capture/refund rows, settlement batch breakdowns, and bank statement lines across separate files and IDs.
    - *Where it occurs:* Downstream investigation workflow (**Finance Operations**).
    - *Affected stakeholders:* **Finance Operations**, **Northstar Commerce**.
    - *Why it is difficult to identify or investigate:* Because relationships are `1:N` and `N:1` across independent IDs and timestamps, tracing one exception requires assembling evidence across multiple independent exports rather than checking one lookup table.
    - *Potential consequence:* Slow investigation turnaround, analyst fatigue, and delayed resolution of unresolved discrepancies.

17. **Difficulty Preserving Evidence and Explaining Investigation Outcomes (`BP-016`)**
    - *What happens:* When reconciliations and follow-ups happen manually or via ad-hoc files, the link between a matched/unmatched conclusion, the exact source records inspected, and why an item was classified as timing lag vs. unresolved discrepancy is easily lost.
    - *Where it occurs:* Investigation review, audit trail, and cross-run repeatability (**Finance Operations**, **Data Team**).
    - *Affected stakeholders:* **Finance Operations**, **Data Team**, **Northstar Commerce**.
    - *Why it is difficult to identify or investigate:* Without structured evidence links and reproducible run history, repeating an investigation later or explaining why an exception remained unresolved (or was escalated under `OQ-016`–`OQ-020`) depends on informal notes or memory.
    - *Potential consequence:* Weak auditability, repeated re-investigation of previously checked cases, and lower confidence in reconciliation reporting.

---

### 5.3 Root Causes vs. Symptoms

In reconciliation analysis, **an observable symptom must never be treated as a confirmed root cause.** A single symptom (such as an unsettled capture or an unmatched bank credit) can arise from multiple distinct contributing conditions—or remain unexplained until investigation provides evidence.

The four categories below are kept distinct throughout this document:

- **Root causes or contributing conditions:** Structural or operational factors that may explain why records differ—such as independent source systems, settlement batching, net payouts, lifecycle timing differences, export defects, or undefined business rules. Naming one as a possible cause does **not** confirm that it caused a particular discrepancy.
- **Observable symptoms:** What appears in the records or reconciliation results, such as an order with no captured payment, an unmatched settlement batch, a validation error, or a difference between gross captures and net payout.
- **Investigation challenges:** Why the symptom is difficult to resolve—for example absent shared identifiers, `1:N` / `N:1` relationships, ambiguous candidates, incomplete exports, or unclear timing tolerances.
- **Business consequences:** The potential operational or business effects of leaving the symptom unresolved, such as delayed visibility, increased manual effort, or reduced traceability.

| Observable Symptom | Possible Contributing Conditions / Root Causes *(Unconfirmed Until Investigated)* | Investigation Challenge | Potential Business Consequence |
| :--- | :--- | :--- | :--- |
| Order exists in OMS with no captured payment (`BP-001`) | Customer abandoned checkout; card declined (`BP-003`); authorization expired uncaptured (`OQ-024`); OMS/Gateway export missing (`BP-011`); order recognition cutoff mismatch (`OQ-010`). | Multiple valid commercial states look identical to a missing payment without inspecting gateway attempts and order confirmation rules. | Potential uncollected shipments or wasted review of abandoned carts. |
| Order total differs from captured payment amount (`BP-017`) | Legitimate partial fulfillment or partial capture; documented adjustment; order/payment entry inconsistency; incomplete export capture data. | Requires comparing order composition, fulfillment records, and all captures for the order; partial-capture scope remains unresolved (`OQ-012`). | Misclassification of unpaid or duplicate-paid orders and unclear ordered-versus-captured value. |
| Captured payment absent from Settlement Report (`BP-005`) | Normal gateway cutoff/clearing lag (`OQ-014`); gateway risk hold; settlement export omitted (`BP-011`); period cutoff boundary (`BP-014`). | Requires checking subsequent settlement files and gateway statuses across timing boundaries (`OQ-022`). | Delayed cash visibility and uncertain payout tracking. |
| Bank credit amount differs from gross captured sales (`BP-007`) | Netted gateway fees; included full/partial refunds (`BP-006`); possible adjustments (`OQ-012`); split/grouped bank deposit (`BP-009`); missing/duplicate export rows (`BP-011`). | Aggregate net deposits cannot be explained without decomposing settlement batch items (`Gross - Refunds - Fees +/- Adjustments`). | Unexplained cash variances and inability to verify fee accuracy. |
| Finalized settlement missing or not readily identifiable on Bank Statement (`BP-008`, `BP-010`) | Interbank clearing lag across cutoffs/weekends; split or grouped bank deposit (`BP-009`); bank narrative that omits or alters the batch reference (`BP-008`); missing bank export slice (`BP-011`); genuine unposted payout. | Bank narratives may omit or alter gateway batch IDs and generally do not contain individual Order IDs; posting lag can resemble a missing payout until later statements or gateway confirmations arrive (`OQ-019`). | Delayed escalation of truly missing funds or false alarms over normal delays. |
| Two records share amount/date without unique link (`BP-013`) | Identical product prices on same day; missing merchant reference in gateway/bank export (`BP-012`); duplicate export (`BP-011`). | Forced matching risks hiding a genuine error behind a coincidental match; root cause cannot be assumed without disambiguating evidence. | Risk of false-positive reconciliation or manual review backlog. |

*(Epistemic Principle: Where the true underlying cause of an exception cannot be determined from available records, MIZAN and Finance Operations must preserve it honestly as **unresolved / requires investigation** rather than inventing a cause.)*

---

### 5.4 Business Impact

Without inventing numerical figures, loss percentages, or unverified regulatory claims, the scenario pain points create the following **potential business impacts** (explicitly distinguished from verified real-world impacts):

| Potential Business Impact | Connection to Scenario Pain Points | Why It Matters |
| :--- | :--- | :--- |
| **Delayed Financial Visibility** | `BP-005`, `BP-006`, `BP-010`, `BP-014` | Finance Operations cannot quickly confirm which captured `EGP` sales have settled and arrived in the corporate bank account. |
| **Unexplained Cash vs. Sales Differences** | `BP-007`, `BP-008`, `BP-009`, `BP-017` | Differences between OMS order values, captured gateway amounts, and net bank deposits remain unclear without order-level capture inspection and batch-level breakdown. |
| **Increased Manual Reconciliation Effort** | `BP-003`, `BP-009`, `BP-015` | Analysts spend excessive time cross-referencing multiple exports (`1:N` and `N:1`) instead of investigating genuine anomalies. |
| **Delayed Exception Investigation** | `BP-001`, `BP-002`, `BP-011`, `BP-012` | Missing references, period-end in-flight items, and technical export issues slow down isolation of real exceptions (`OQ-017`). |
| **Reduced Traceability and Auditability** | `BP-015`, `BP-016` | Informal manual checks fail to preserve source lineage, matching rationale, and evidence explaining unresolved cases. |
| **Risk of Overlooking Duplicate Captures or Missing Payouts** | `BP-004`, `BP-005`, `BP-010`, `BP-013` | Without structured multi-stage checks and conservative tie-breaking, duplicate customer charges or missing payouts may go unnoticed longer. |
| **Difficulty Separating Timing Lag From Genuine Discrepancies** | `BP-005`, `BP-010`, `BP-014` | Normal gateway/bank clearing windows (`OQ-014`, `OQ-022`) are easily confused with missing money if calendar-date comparisons are used. |
| **Reduced Confidence in Reconciliation Results** | `BP-011`, `BP-012`, `BP-013`, `BP-016` | If source data completeness is unverified (`OQ-021`) or ambiguous candidates are forced into matches, stakeholders cannot trust reported reconciliation totals. |

*(Scope Clarification: Potential impacts above are qualitative scenario consequences—**no financial loss amounts, fraud incidents, regulatory violations, or quantified cost savings are claimed**.)*

---

### 5.5 Stakeholder Impact

Consistent with [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md), these problems affect stakeholders strictly along their established boundaries:

- **Finance Operations *(Primary User)*:** Bears the direct operational burden of reviewing fragmented records across `Orders ↔ Payments ↔ Gateway Settlements ↔ Bank Transactions`, performing initial investigation (`ASM-010`), distinguishing timing lag from exceptions, and compiling escalation evidence while formal approval rules remain open (`OQ-016`–`OQ-020`).
- **Data Team *(Secondary Technical User)*:** Faces technical disruption when source exports have missing slices (`BP-011`), inconsistent formats (`BP-012`), or failed runs (`ASM-011`), and must isolate technical data defects from business discrepancies without crossing into financial decision-making (`OQ-017`).
- **Northstar Commerce *(Business)*:** Experiences slower financial clarity across its `EGP` online card revenue and cash cycle, potential friction from unspotted duplicate captures, partial-capture or amount mismatches, or refund traceability and settlement-deduction issues (`BP-004`, `BP-006`, `BP-017`), and weaker internal audit evidence (`BP-016`).
- **External Payment Gateway & Bank *(Relevant External Parties)*:** Receive fragmented or delayed exception inquiries when Finance Operations cannot pinpoint specific `Gateway Transaction ID`s, `Settlement Batch ID`s, or `Bank Reference` gaps (`BP-005`, `BP-008`, `BP-010`, `OQ-019`).

---

### 5.6 Limitations of Manual Approaches

`[Assumption][ASM-015]` As a **fictional scenario working premise**—and not a verified claim about any real company's tools, spreadsheet usage, or operational practices—this case study assumes that relying solely on manual spreadsheet cross-checks or simple ad-hoc comparison scripts may introduce practical limitations:

- **Repeated manual comparisons:** Re-running the same lookup or join checks across four independent exports each period may be repetitive and may become brittle whenever column formats or export slices shift.
- **Inconsistent investigation practices:** Different analysts (or separate runs) may apply ad-hoc date offsets or matching shortcuts unless rules are explicit and repeatable.
- **Difficulty handling `1:N` and `N:1` relationships:** Spreadsheet-based or simple two-file CSV approaches may struggle to trace one order across multiple payment attempts/captures, group many captures and refunds into one settlement batch, and handle split (`1:N`) or grouped (`N:1`) bank deposits simultaneously.
- **Limited cross-stage traceability:** Comparing only `Orders` directly against `Bank Transactions` may skip `Payments` and `Gateway Settlements`, reducing visibility into declined attempts, authorizations without capture, gateway fees, and refund deductions.
- **Weak reproducibility of previous investigations:** Ad-hoc manual edits to working spreadsheets may make it difficult to re-run historical periods identically or verify what source input version produced a past conclusion.
- **Difficulty preserving source evidence:** Copying rows into scratch tabs may disconnect conclusions from immutable source exports, timestamps, and explicit matching rules.
- **Risk of treating ambiguous candidates as confirmed matches:** Under pressure to clear unmatched queues manually, ad-hoc matching may pair transactions solely on identical `EGP` amounts and nearby dates (`BP-013`), creating false-positive matches.

*(Scenario qualification: `ASM-015` is a hypothetical scenario assumption only. These are limitations that may arise under the Northstar scenario's volume, batching, and cross-system structure. They do not claim that spreadsheets or existing reconciliation platforms cannot solve these problems in general, nor do they describe any verified tooling practice of a real company.)*

---

### 5.7 Why MIZAN Is Needed

The combination of `BP-001`–`BP-017` explains why Northstar Commerce needs a dedicated **Financial Reconciliation & Investigation Engine** rather than a minimal script comparing two CSV files. The table below describes **intended business qualities and planned capabilities** for the proposed MIZAN system; none are presented as already implemented or verified behavior.

| Intended MIZAN Business Capability | Pain Points Addressed | Business Rationale (Intended Quality) |
| :--- | :--- | :--- |
| **Validation of input data** | `BP-011`, `BP-012` | Intended to surface missing fields, malformed records, and export completeness issues early so technical defects are not mistaken for financial discrepancies. |
| **Repeatable reconciliation runs & run history** | `BP-014`, `BP-015`, `BP-016` | Intended to support repeatable runs with preserved run history, so identical inputs and rules are expected to produce consistent reconciliation outcomes across periods. |
| **Idempotent reprocessing** | `BP-011`, `BP-014` | Intended to allow overlapping exports or re-executed runs to be processed without duplicating reconciliation records or match outcomes. |
| **Traceable multi-stage relationships** | `BP-001`–`BP-010`, `BP-015`, `BP-017` | Intended to preserve traceable links across `Orders ↔ Payments ↔ Gateway Settlements ↔ Bank Transactions`—supporting `1:N` attempts/captures, `N:1` settlement batches, split/grouped bank deposits, and order-to-capture amount comparisons. |
| **Conservative Matching** | `BP-003`, `BP-004`, `BP-013` | Intended to refuse to guess on ambiguous candidates, preferring explicit escalation over false-positive matches, subject to unresolved matching criteria (`OQ-004`). |
| **Explicit unmatched & ambiguous cases** | `BP-001`, `BP-005`, `BP-008`, `BP-013`, `BP-014`, `BP-017` | Intended to surface unmatched, delayed, amount-mismatched, and ambiguous transactions for targeted investigation rather than burying them. |
| **Exception investigation evidence** | `BP-006`, `BP-007`, `BP-015`, `BP-016` | Intended to present relevant source record IDs, timestamps, amounts, and rule context for matches or exceptions to support human review. |
| **Human review & resolution support** | `BP-015`, `BP-016` | Intended to support Finance Operations' human judgement and auditability (`OQ-016`–`OQ-020`) while keeping unresolved cases transparent rather than hiding outcomes in a black box. |
| **Read-only protection of source financial records** | `BP-012`, `BP-016` | `[Project Decision]` Project constraint: MIZAN must never automatically alter original source records or make financial adjustments; corrections remain under human governance outside MIZAN (`OQ-018`). |

*(Honesty Boundary: MIZAN is not intended to eliminate all discrepancies—operational exceptions and external data gaps may still occur—and it is not expected to automatically determine every discrepancy's root cause, particularly where human business context or external gateway/bank confirmation is required.)*

---

### 5.8 Business Problem Register

All entries below carry `Evidence Status: Designed Scenario Problem` (with `Potential Impact` and `Unresolved / Requires Discovery` dependencies noted per entry). **No numeric severity, frequency, financial loss, or priority scores are invented.**

| Problem ID | Problem Title | Workflow Stage | Problem Description | Contributing Conditions or Possible Causes | Observable Symptoms | Affected Stakeholders | Potential Business Impact | Investigation Difficulty | Related Assumptions / Open Questions | Evidence Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `BP-001` | Orders without successful captured payments | `Orders ↔ Payments` | Commercial order exists in OMS without a matching captured gateway payment. | Abandoned checkout; declined card; expired authorization; export omission; order recognition cutoff difference. | Order marked active/fulfilled in OMS with no linked `Captured` payment row. | Finance Operations, Northstar Commerce | Uncollected revenue risk; wasted investigation on non-eligible orders. | Distinguishing non-eligible carts/auths from missing captures without `OQ-010`/`OQ-024` rules. | `ASM-007`, `ASM-008`, `OQ-010`, `OQ-024` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-002` | Payments without clearly linked orders | `Orders ↔ Payments` | Gateway payment record (such as a capture or other payment event) lacks a reliable link to an OMS Order record. | Missing/malformed merchant order reference; OMS export omission; divergent local IDs; ambiguous amount/date candidates. | Gateway payment row with blank or unmatched Order reference. | Finance Operations, Data Team, Northstar Commerce | Unallocated payment funds; delayed order, fulfillment, or refund traceability; risk of misattribution. | Unclear whether cause is OMS omission (`BP-011`) or broken reference (`ASM-013`); candidates by amount/date may be ambiguous. | `ASM-013`, `OQ-015`, `OQ-021`, `OQ-004` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-003` | Multiple payment attempts obscuring payment status | `Payments` / `Orders ↔ Payments` | Single order accumulates multiple failed/retried attempts alongside or without a capture. | Card declines, issuer rejections, or customer checkout timeouts prompting retries. | Many `1:N` payment rows per Order ID with mixed decline/auth/capture states. | Finance Operations, Northstar Commerce, Customer | Extra review effort; risk of misreading failed attempts as unpaid or duplicate charges. | Naive joins across attempts misrepresent final capture count. | `ASM-008` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-004` | Duplicate captures for a single order | `Payments → Gateway Settlements` | More than one successful capture is recorded and/or settled for one Order ID. | Double checkout submission; network retry; repeated capture trigger. | Multiple distinct `Captured` gateway transactions referencing the same Order ID. | Finance Operations, Northstar Commerce, Customer, Payment Gateway | Over-collection from customers; refund/dispute exposure; distorted sales-to-cash matching. | Distinct gateway IDs/timestamps hide duplicates from naive `1:1` matching. | `ASM-008`, `OQ-012`, `OQ-020` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-005` | Captured payments delayed or missing from settlement | `Payments ↔ Gateway Settlements` | Captured payment does not appear in expected gateway settlement batches. | Normal gateway cutoff/clearing lag; gateway risk hold; missing settlement export; period boundary. | `Captured` payment lacks corresponding itemized line in Settlement Reports. | Finance Operations, Payment Gateway | Delayed cash visibility; stalled payout follow-up. | Cannot separate normal lag from missing settlement without `OQ-014`, `OQ-019`, `OQ-022`. | `ASM-009`, `OQ-014`, `OQ-019`, `OQ-022` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-006` | Refunds difficult to trace through settlement | `Payments ↔ Gateway Settlements` | Full or partial refunds may be offset in a settlement batch—including a later batch—rather than cancelling the original capture in place. | Post-capture cancellations or returns; partial item returns; refund clearing or batching timing. | Negative refund lines in settlement batches (possibly later than the original capture), separate `Refund ID`, or partial amounts. | Finance Operations, Northstar Commerce, Payment Gateway | Unclear alignment between commercial returns and cash deductions. | Requires linking `Refund ID` → original `Capture ID` → `Order ID` across batches. | `ASM-008`, `ASM-009`, `OQ-012`, `OQ-020` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-007` | Gross-to-net settlement amount differences | `Gateway Settlements` | Settlement net `EGP` payout differs from sum of gross captured payments in that batch. | Netted gateway fees; deducted refunds; possible adjustments (`OQ-012`). | Batch `Net Payout` < (or ≠) `Gross Captured Total`. | Finance Operations, Payment Gateway | Unexplained gap between captured sales and settled bank cash. | Requires batch-level decomposition of fees, refunds, and any adjustments. | `ASM-009`, `OQ-012`, `OQ-014` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-008` | Settlement payouts hard to identify in bank statements | `Gateway Settlements ↔ Bank Transactions` | A bank credit may be difficult to associate with a gateway settlement batch because statement references may be truncated, changed, or omit the gateway `Settlement Batch ID`. | Bank-generated transfer narratives may differ from, truncate, or omit gateway batch IDs (`ASM-013`); references generally do not include individual Order IDs. | Bank statement credit with a generic or unstructured narrative that is not textually aligned with a batch ID. | Finance Operations, Bank, Payment Gateway | Manual effort matching deposits; temporary unmatched settlement alerts. | Absence of a reliable shared reference may require reliance on amount, date, and account context. | `ASM-013`, `OQ-011` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-009` | Split or grouped bank credits | `Gateway Settlements ↔ Bank Transactions` | One payout arrives as multiple bank credits (`1:N`), or multiple batches group into one bank credit (`N:1`). | Interbank clearing behavior or gateway payout consolidation/splitting. | Bank credit `EGP` amount does not equal any single `Settlement Batch` net payout `1:1`. | Finance Operations, Bank, Payment Gateway | False missing-deposit flags; complex manual arithmetic during reconciliation. | Breaks strict `1:1` matching assumptions; requires multi-record combination checks. | `ASM-009`, `OQ-011` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-010` | Delayed bank postings | `Gateway Settlements ↔ Bank Transactions` | Bank posts settlement credit after `Settlement Date` across cutoffs, weekends, or holidays. | Interbank clearing transit; Egyptian banking weekends/holidays; cutoff timings. | `Settlement Date` precedes `Bank Posting Date` (or credit missing in same-day window). | Finance Operations, Bank, Payment Gateway | Difficulty telling normal bank lag from genuinely missing bank deposits. | Calendar-date comparisons fail; tolerances unresolved (`OQ-022`). | `ASM-009`, `OQ-014`, `OQ-019`, `OQ-022` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-011` | Missing or duplicated exported source records | Pre-Reconciliation Data Prep | Source export files omit transactions or duplicate records across overlapping date extracts. | Manual/scripted extraction cutoffs; overlapping re-exports; failed file generation. | Phantom unmatched gaps or apparent duplicate rows not caused by payment events. | Data Team, Finance Operations | Wasted Finance investigation time chasing technical extraction bugs. | Looks identical to financial exceptions without completeness validation (`OQ-021`). | `ASM-011`, `OQ-017`, `OQ-021`, `OQ-023` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-012` | Incomplete or inconsistent source data | Pre-Reconciliation Data Prep / Cross-Stage | Exported records contain blank reference IDs, mismatched date formats/timezones, or inconsistent statuses. | Independent system export schemas; incomplete upstream metadata capture. | Parsing errors, unlinked references, or status/timestamp contradictions across files. | Data Team, Finance Operations | Reduced auto-match confidence; manual data cleanup risks. | Blurs technical validation defects vs. upstream system issues (`OQ-017`); completeness sign-off remains unresolved (`OQ-021`). | `ASM-011`, `ASM-013`, `OQ-017`, `OQ-018`, `OQ-021` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-013` | Ambiguous matching candidates | Cross-Stage Matching | Multiple records share equal `EGP` amounts and nearby dates without unique shared identifiers. | Common consumer price points; missing references (`BP-012`); concurrent batches. | Multiple plausible candidate pairs for one transaction. | Finance Operations, Data Team | False-positive match corruption if forced, or growing exception queue if held. | Cannot safely auto-match under Conservative Matching without unique disambiguators (`OQ-004`). | `ASM-013`, `ASM-014`, `OQ-004` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-014` | Period cutoff and in-flight transaction complications | Cross-Stage Timing Boundaries | Transactions near period-end appear in upstream files while downstream settlement/posting falls in the next period. | Multi-day capture → settlement → bank lag crossing midnight/month-end cutoffs. | Unmatched captures or settlements at period edges that clear in the subsequent run. | Finance Operations, Data Team | Recurring period-end false discrepancies; repeated manual re-checks. | Single-period static checks lack cross-period state (`OQ-023`). | `ASM-009`, `OQ-022`, `OQ-023` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-015` | High manual investigation effort across fragmented sources | Investigation Workflow | Finance Operations must manually assemble records across OMS, Gateway, Settlement, and Bank exports for each exception. | Independent IDs, distinct timestamps, and `1:N` / `N:1` relationships across four stages. | Slow multi-file manual tracing across separate spreadsheets or portals. | Finance Operations, Northstar Commerce | High operational workload; delayed identification of genuine discrepancies. | No unified linked view of orders, attempts, captures, settlements, and bank credits. | `ASM-010`, `ASM-013`, `ASM-014`, `ASM-015` | `Designed Scenario Problem` / `Potential Impact` |
| `BP-016` | Difficulty preserving evidence and explaining outcomes | Investigation & Audit Trail | Ad-hoc manual reconciliations fail to preserve exact source links, matching rules, and unresolved reasoning across runs. | Informal spreadsheet tabs, overwritten notes, non-reproducible manual checks. | Inability to prove why past runs matched items or explain unresolved discrepancies later. | Finance Operations, Data Team, Northstar Commerce | Weak auditability; repeated re-investigation; reduced trust in reconciliation outputs. | Manual scratch work lacks deterministic run history and immutable source lineage. | `ASM-010`, `ASM-015`, `OQ-016`, `OQ-025` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |
| `BP-017` | Order-to-capture amount differences including partial captures | `Orders ↔ Payments` (effects into `Gateway Settlements`) | Captured `EGP` amount differs from the OMS order total or expected amount, including partial captures and mismatches across multiple captures. | Partial fulfillment or partial capture; documented order adjustments; entry inconsistency; incomplete capture or export data; unresolved scope of partial captures (`OQ-012`). | Captured total below or above order total; multiple partial captures for one order; unexplained order-to-capture variance. | Finance Operations, Northstar Commerce, Data Team | Misclassified unpaid or duplicate-paid orders; inaccurate view of ordered versus captured value; investigation overhead. | Distinguishing legitimate partial capture or documented adjustment from unexplained variance requires order, fulfillment, and capture evidence. | `ASM-007`, `ASM-008`, `OQ-012` | `Designed Scenario Problem` / `Potential Impact` / `Unresolved / Requires Discovery` |

---

### 5.9 Relationship to Future Requirements

In accordance with the traceability chain defined in [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Business Problems → Business Requirements → Product Requirements → Architecture Decisions → Technical Design → Tests`), the Business Problem Register above (`BP-001` through `BP-017`) serves as the upstream foundation for:

- **Business Requirements (`BR-NNN`):** Planned in `docs/01-business/business-requirements.md`, where each Business Requirement will explicitly cite the `BP-NNN` problem(s) it addresses alongside Project Owner decisions on unresolved Open Questions.
- **Business Goals and KPIs:** Planned in `docs/01-business/business-goals-and-kpis.md`, which will define measurable scenario targets aligned with `BP-001`–`BP-017` without inventing empirical company baselines.
- **Product Requirements (`PR-NNN`):** Planned in `docs/03-product/product-requirements.md`, translating approved `BR-NNN` entries into Local Developer Tool product capabilities—**noting explicitly that not every pain point equates directly to an automated software feature** (some require operational governance under `OQ-016`–`OQ-021`, or human investigation workflows rather than automated matching).

*(Per task scope, no `BR-NNN` or `PR-NNN` requirements are drafted in this document.)*

---

## 6. Assumptions and Open Questions

### 6.1 Project Decisions (Inherited Baseline)

- `[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce enterprise (`EGP` only).
- `[Project Decision]` **Online Card Payments through a Payment Gateway** is the sole active baseline payment channel; **COD** and **Direct Bank Transfers** are deferred.
- `[Project Decision]` Core workflow: **Orders → Payments → Gateway Settlements → Bank Transactions**.
- `[Project Decision]` **Finance Operations** is the primary MIZAN user; **Data Team** (`Data Engineers and Data Teams`) is the secondary technical user.
- `[Project Decision]` MIZAN is initially a **Local Developer Tool** using **Synthetic Financial Data**, structured as a **Modular Monolith**, enforcing **Conservative Matching**.
- `[Project Decision]` **Read-Only Source Integrity:** MIZAN must never automatically modify source financial records or make financial adjustments.

### 6.2 Scenario Assumptions

| ID | Statement | Rationale | Impact if Invalidated |
| :--- | :--- | :--- | :--- |
| `ASM-002` | *(Reused)* Northstar Commerce has no verified operational problems; reconciliation gaps (`BP-001`–`BP-017`) are designed scenario cases used to study and test MIZAN. | Anchors problem discovery honestly without inventing verified company incidents. | Scenario problem definitions and synthetic test cases would change if different fictional cases were adopted. |
| `ASM-004` | *(Reused)* Northstar Commerce sells physical retail goods directly online (no B2B, POS, or marketplace payouts). | Keeps business problems centered on direct B2C card reconciliation. | Additional sales channels would introduce new problem types. |
| `ASM-005` | *(Reused)* Illustrative operating scale is hundreds to low thousands of `EGP` orders/day (scenario assumption, not empirical statistics). | Motivates automated reconciliation over manual spreadsheets without claiming real company figures. | Much smaller volumes might remain manageable manually; much larger volumes would shift scale concerns. |
| `ASM-007` – `ASM-014` | *(Reused from `business-context-and-operating-model.md`, `stakeholders-and-responsibilities.md`, and `current-state-financial-workflow.md`)* Baseline order/payment/settlement/bank lifecycles, synthetic event granularity, independent system IDs/timestamps, Finance Operations vs. Data Team role separation, physical-only delivery scope, and adjacent-stage review assumptions apply. | Ensures complete consistency between the documented current workflow and the pain points in Section `5.2`. | Any change to upstream workflow or stakeholder assumptions directly updates the corresponding `BP-NNN` entries. |
| `ASM-015` | Within the fictional Northstar Commerce scenario—and not as a verified claim about any real company's tools or practices—manual spreadsheet or basic two-file CSV comparisons are assumed to lack persistent cross-stage lineage, multi-stage `1:N`/`N:1` evidence tracking, and repeatable run history. | Provides a hypothetical scenario premise explaining why manual/ad-hoc workflows may struggle across `BP-003`, `BP-009`, `BP-013`, `BP-015`, `BP-016`, and `BP-017`, without making universal claims about spreadsheets in general. | If the fictional scenario instead assumed an existing reconciliation platform or more capable manual tooling, this limitation assumption would provide a weaker rationale for MIZAN. |

### 6.3 Open Questions

All existing Open Questions remain preserved and unresolved pending Project Owner evaluation:

- **Order Eligibility & Checkout Sequence:**
  - `OQ-010` (`company-profile.md`): Which order lifecycle milestone makes an order eligible for reconciliation? *(Directly affects `BP-001`.)*
  - `OQ-024` (`current-state-financial-workflow.md`): Exact sequence between Order Confirmation and Payment Capture. *(Directly affects `BP-001`.)*
- **Refunds, Adjustments & Gateway / Bank Scope:**
  - `OQ-011` (`company-profile.md`): Single vs. multiple payment gateways and `EGP` corporate bank accounts. *(Directly affects `BP-008`, `BP-009`.)*
  - `OQ-012` (`company-profile.md`): Scope of cancellations, refunds, partial captures, and adjustment examples (chargebacks, dispute reversals, reserve holds/releases). *(Directly affects `BP-004`, `BP-006`, `BP-007`, `BP-017`.)*
  - `OQ-014` (`business-context-and-operating-model.md`): Gateway operating parameters (settlement cadence, cutoff rules, fee structure, payout delays). *(Directly affects `BP-005`, `BP-007`, `BP-010`.)*
  - `OQ-015` (`business-context-and-operating-model.md`): Whether OMS is the sole internal `Orders` source or a separate accounting/ERP ledger exists. *(Directly affects `BP-001`, `BP-002`.)*
- **Timing Tolerances & Period Cutoffs:**
  - `OQ-022` (`current-state-financial-workflow.md`): Business-approved timing tolerances and delay thresholds distinguishing normal clearing lag from delayed exceptions. *(Directly affects `BP-005`, `BP-010`, `BP-014`.)*
  - `OQ-023` (`current-state-financial-workflow.md`): Period cutoff alignment and in-flight transaction handling across consecutive exports. *(Directly affects `BP-011`, `BP-014`.)*
- **Responsibility, Governance & Completeness Boundaries:**
  - `OQ-016` (`stakeholders-and-responsibilities.md`): Who approves a financial discrepancy resolution or acceptable closure. *(Directly affects `BP-016`.)*
  - `OQ-017` (`stakeholders-and-responsibilities.md`): Ownership when Finance Operations and the Data Team disagree on whether an issue is a technical data defect or a genuine financial anomaly. *(Directly affects `BP-011`, `BP-012`.)*
  - `OQ-018` (`stakeholders-and-responsibilities.md`): Who approves changes or adjustments to source financial records. *(Directly affects `BP-012` and the read-only boundary in Section `5.7`.)*
  - `OQ-019` (`stakeholders-and-responsibilities.md`): Who confirms delayed gateway payouts and escalates unresolved settlement or deposit delays. *(Directly affects `BP-005`, `BP-010`.)*
  - `OQ-020` (`stakeholders-and-responsibilities.md`): Who owns review of refunds, partial refunds, and chargebacks. *(Directly affects `BP-004`, `BP-006`.)*
  - `OQ-021` (`stakeholders-and-responsibilities.md`): Who signs off on periodic data completeness before Finance Operations relies on a reconciliation run. *(Directly affects `BP-011`, `BP-012`.)*
- **Matching Semantics & Scenario Parameters:**
  - `OQ-004` (`DOCUMENTATION_INDEX.md`): Exact business rules, tolerance boundaries (if any), and ambiguity criteria constituting **Conservative Matching**. *(Directly affects `BP-002`, `BP-013`.)*
  - `OQ-007` (`DOCUMENTATION_INDEX.md`) and `OQ-013` (`company-profile.md`): Scenario frequency, severity, financial impact, and KPI parameters remain open; this document intentionally records no numeric severity, frequency, loss, or priority scores. *(Directly affects the interpretation of all `BP-001`–`BP-017` potential impacts.)*
- **Other Carried Foundation Questions:** `OQ-001`–`OQ-003`, `OQ-005`–`OQ-006`, and `OQ-008`–`OQ-009` remain tracked in their source documents; none are resolved here.

#### New Open Question Introduced Here

| ID | Question | Context / Dependency | Target Discovery Document |
| :--- | :--- | :--- | :--- |
| `OQ-025` | **Unresolved Exception Tracking & Evidence Retention Scope:** For discrepancies whose root cause cannot be established from exported records alone (`5.3`, `BP-016`), what business-level investigation status and supporting notes should Finance Operations retain alongside MIZAN outputs across runs? | Ensures genuinely unexplained cases remain preserved without inventing root causes or prematurely designing database audit schemas. | `01-business/business-requirements.md`, `03-product/product-requirements.md` |

### 6.4 Out of Scope

- `[Out of Scope]` Business Requirements (`BR-NNN`), Business Goals/KPIs, and Product Requirements (`PR-NNN`).
- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **Multi-currency / FX** pain points.
- `[Out of Scope]` Formal discrepancy/exception taxonomy (`02-domain/discrepancy-and-exception-taxonomy.md`).
- `[Out of Scope]` Numeric severity/frequency/loss estimates, priority scores, matching algorithms, database schemas, and application code.

---

## 7. References

1. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Master documentation index, roadmap, and project decision baseline (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
2. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Governance principles, epistemic classifications, standard structure, `BP-NNN` traceability convention, and approval rules (`OQ-001`–`OQ-002`).
3. [company-profile.md](./company-profile.md) (`Approved`) — Fictional Northstar Commerce profile, `EGP` Online Card Payments baseline, actors, and conceptual systems (`ASM-002`–`ASM-006`, `OQ-008`–`OQ-013`).
4. [business-context-and-operating-model.md](./business-context-and-operating-model.md) (`Approved` by Project Owner; file metadata header on disk left unmodified) — Baseline operating model, lifecycles, normal variations, timestamps, and MIZAN context (`ASM-007`–`ASM-009`, `OQ-014`–`OQ-015`).
5. [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) (`Approved` by Project Owner; file metadata header on disk left unmodified) — Stakeholder boundaries, handoffs, Finance Operations vs. Data Team separation, and boundary Open Questions (`ASM-010`–`ASM-012`, `OQ-016`–`OQ-021`).
6. [current-state-financial-workflow.md](./current-state-financial-workflow.md) (`Approved` by Project Owner; file metadata header on disk left unmodified) — End-to-end fictional baseline workflow (`Orders → Payments → Gateway Settlements → Bank Transactions`), stage details, and timing windows (`ASM-013`–`ASM-014`, `OQ-022`–`OQ-024`).
7. Planned Downstream Documents *(not yet created)*:
   - `docs/01-business/business-goals-and-kpis.md`
   - `docs/01-business/business-requirements.md`
   - `docs/02-domain/discrepancy-and-exception-taxonomy.md`
   - `docs/03-product/product-requirements.md`

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/01-business/pain-points-and-business-problems.md` (`Pending Review`), establishing the problem context, 17 designed scenario pain points (`BP-001`–`BP-017`), root-cause vs. symptom separation, qualitative potential business and stakeholder impacts, manual approach limitations (`ASM-015`), MIZAN business rationale, structured Business Problem Register, and traceability linkage to future `BR-NNN` / `PR-NNN` documents (`OQ-025`). |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined under Project Owner review: qualified independent-source-system wording in Section `5.1`; qualified refund timing in `BP-006` and bank-statement reference wording in `BP-008`; audited and corrected Open Question references in the Business Problem Register and Section `6.3` (removed `OQ-012` from `BP-003` and `OQ-010` from `BP-017`; retained valid dependencies and added `OQ-004` to `BP-013`, `OQ-018`/`OQ-021` to `BP-012`); reframed Section `5.7` capabilities as intended/planned qualities rather than implemented guarantees; and made `ASM-015` explicitly hypothetical. All 17 `BP-NNN` IDs preserved; status remains `Draft` / `Pending Review`. |
| `2026-12-22` | `Draft` | Documentation / Coding Agent | Documentation reconciliation: corrected `OQ-025` target-resolution path to `03-product/product-requirements.md`. The question remains open and unchanged. |
