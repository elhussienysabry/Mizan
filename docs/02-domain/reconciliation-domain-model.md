# MIZAN — Reconciliation Domain Model

## 2. Purpose

This document defines MIZAN's **conceptual reconciliation domain model** for the baseline **Orders → Payments → Gateway Settlements → Bank Transactions** workflow. It explains the main domain entities and their responsibilities, how records and concepts relate across the four financial stages, the documented relationship cardinalities and their limitations, and how reconciliation runs, stages, boundaries, comparison units, dispositions, evidence, and human investigation fit together.

The model is a business/domain foundation for later product and technical design. It is **not** a physical data model, database schema, architecture specification, matching algorithm, exception taxonomy, or implementation design. It does not resolve any Open Question or modify the approved business baseline.

## 3. Scope

**In Scope:**

- `[Project Decision]` The baseline workflow **Orders → Payments → Gateway Settlements → Bank Transactions** in `EGP` only for **Online Card Payments through a Payment Gateway** only, as the conceptual domain covered by this model (`PD-05`, `PD-06`, `PD-07`).
- The three adjacent reconciliation boundaries:
  - **Orders ↔ Payments**
  - **Payments ↔ Gateway Settlements**
  - **Gateway Settlements ↔ Bank Transactions**
- Conceptual entities and responsibilities for:
  - **Orders and Payments:** Order, Payment, Payment Attempt, Gateway Transaction, Authorization, Capture, Refund.
  - **Gateway Settlements:** Gateway Settlement, Settlement Batch, Settlement Line, Gross Amount, Net Payout, Gateway Fee, Refund Deduction, Adjustment.
  - **Banking:** Bank Transaction, Bank Credit, Bank Posting Date, and optional distinct Value Date where a source export separately provides it.
  - **Reconciliation:** Reconciliation Run, Reconciliation Stage, Reconciliation Boundary, Comparison Unit, Matching, Match Group, Confirmed Match, Unmatched Record, Ambiguous Candidate, Discrepancy, Exception.
  - **Evidence and Investigation:** Evidence, Evidence Packet, Investigation.
- Conceptual entity relationships, relationship cardinalities, lifecycle/state relationships, and domain invariants and guardrails.
- Distinct treatment of General Domain Principles, Project Decisions, Northstar-specific Assumptions, and unresolved Open Questions.

**Out of Scope:**

- `[Out of Scope]` Physical database tables, columns, data types, indexes, constraints, ORM entities, Python classes, implementation-level ERDs, file formats, or persistence design.
- `[Out of Scope]` APIs, CLI contracts, screens, dashboards, UI wireframes, or presentation design (`OQ-006`).
- `[Out of Scope]` Matching algorithms, rules, weights, scores, thresholds, tolerance values, or ambiguity criteria (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Formal discrepancy and exception taxonomies, severity classes, closure procedures, or approval/escalation governance (`OQ-016`–`OQ-020`; planned `discrepancy-and-exception-taxonomy.md`).
- `[Out of Scope]` Vendor-specific payment lifecycle statuses, gateway behavior, fee rates or percentages, VAT treatment, reserve terms, cutoff hours, or payout schedules (`CN-08`, `OQ-014`).
- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **multi-currency / FX** workflows (`OQ-008`, `OQ-009`).
- `[Out of Scope]` Resolving, downgrading, or rewriting any Open Question; introducing a new project-wide identifier convention or domain-rule prefix such as `DR-NNN` (`OQ-001` remains unresolved); or modifying any other document.

## 4. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-28` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (`Pending Review`) |

This document is **not** `Approved`. Only the Project Owner has approval authority for this document and the MIZAN project baseline.

## 5. Context and Modeling Principles

### 5.1 Baseline Context

`[Verified Fact]` *(Project Discovery State)* **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce company used as the MIZAN case study. No real stakeholder interviews, historical financial records, vendor contracts, or verified operational incidents exist. All processes, problems, exceptions, and scenario data are designed case-study material (`ASM-002`, `PD-02`, `PD-08`).

`[Project Decision]` MIZAN is a proposed **Financial Reconciliation & Investigation Engine**. The baseline workflow is **Orders → Payments → Gateway Settlements → Bank Transactions** in `EGP` only, with **Online Card Payments through a Payment Gateway** as the only active payment channel (`PD-05`, `PD-06`, `PD-07`). MIZAN initially operates as a **Local Developer Tool** on **Synthetic Financial Data**, applies **Conservative Matching**, and preserves **read-only source integrity** (`PD-08`, `PD-09`, `PD-10`, `PD-11`, `CN-05`, `CN-06`).

This model builds on the governing and business documents:

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) and [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md);
- approved [company-profile.md](../01-business/company-profile.md);
- the business context, stakeholder, current-state workflow, problem, goals/KPIs, requirements, and assumptions/constraints documents under `docs/01-business/`;
- the working draft [domain-glossary.md](./domain-glossary.md).

The glossary is used consistently as a working draft. It is not treated as approved, and issues or conflicts recorded in it are preserved rather than silently resolved. The business baseline and approved project decisions take precedence over draft interpretations.

### 5.2 Modeling Principles

1. **Business concepts before implementation.** Entities here represent business/domain concepts and responsibilities, not physical tables, classes, or interface contracts.
2. **Distinguish source records, business events, settlement groupings, and reconciliation concepts.**
   - **Business events** are things that happen in the commercial/payment/banking process (for example, a customer places an order, a card payment is authorized or captured, a bank posts funds).
   - **Source records** are independent-system representations of those events or their outcomes (OMS order records, gateway records, gateway settlement reports, bank statement records).
   - **Settlement groupings** are gateway-produced batches/reports that aggregate multiple payment components into payout summaries.
   - **Reconciliation concepts** are MIZAN analytical constructs—runs, stages, boundaries, comparison units, dispositions, match groups, and evidence packets—not source financial facts.
3. **Preserve epistemic distinctions.** Statements are labeled where needed as `[Project Decision]`, `[Assumption]`, `[General Domain Principle]`, `[Open Question]`, or `[Out of Scope]`.
4. **Conservative Matching and no invented certainty.** Ambiguous candidates remain unconfirmed; missing records do not prove loss or root cause; unresolved cases remain transparent.
5. **No universal identifier or vendor data model.** OMS, Payment Gateway, and Bank are independent source systems; Settlement Reports are gateway-produced records rather than a separate independent system (`ASM-013`). Identifier meaning, availability, and event representation depend on the source export.
6. **Adjacent boundaries remain distinct.** Stage-level processing outcomes and boundary-level reconciliation dispositions are separate dimensions (`BR-001`).
7. **Evidence must remain traceable.** Outcomes refer back to source records and unavailable fields are marked explicitly rather than fabricated (`BR-002`, `BR-017`).
8. **Read-only sources.** MIZAN never alters source financial records, issues refunds, posts journal entries, or makes financial adjustments (`PD-11`, `CN-05`, `CN-06`, `BR-020`).
9. **No new identifiers.** Existing `ASM`, `OQ`, `PD`, `CN`, `BP`, `BR`, `BG`, and `KPI` references are cited only as already used in source documents; no domain-rule prefix is introduced (`OQ-001`).

---

## 6. Main Domain Model

### 6.1 Domain Overview

#### 6.1.1 Four Financial Stages

The baseline workflow has four distinct financial record/process areas:

| Stage | Process / Source Area | Primary Records or Outputs | Core Responsibility | Independence / Qualification |
| :--- | :--- | :--- | :--- | :--- |
| **1. Orders** | Order Management System (OMS) | Order records | Capture the commercial purchase, total `EGP` value, order status, and order timestamps | Commercial source record; does not confirm payment capture or bank receipt (`ASM-013`) |
| **2. Payments** | Payment Gateway | Payment Attempt, Authorization, Capture, Refund, Gateway Transaction records | Record gateway-side payment activity and outcomes for an Order | Independent gateway records; does not confirm bank deposit (`ASM-008`, `ASM-013`) |
| **3. Gateway Settlements** | Payment Gateway settlement process and settlement reports | Gateway Settlement, Settlement Batch, Settlement Line where provided, Gross Amount, Gateway Fee, Refund Deduction, Adjustment, Net Payout | Aggregate eligible captures, refunds, fees, and adjustments into batch payout summaries | Settlement Reports are produced by the Payment Gateway, not a separate independent source system (`ASM-013`); not proof of bank receipt |
| **4. Bank Transactions** | Bank / corporate `EGP` bank statement | Bank Transaction, Bank Credit, Bank Posting Date, optional distinct Value Date where present | Record authoritative bank postings and cash movement on the corporate account | Independent bank evidence; establishes bank-recorded receipt where present (`ASM-013`) |

#### 6.1.2 Three Adjacent Reconciliation Boundaries

The **three boundaries** are comparisons between adjacent stages, not additional workflow stages:

| Boundary | Compared Stages | Core Business Question | Key Qualification |
| :--- | :--- | :--- | :--- |
| **Orders ↔ Payments** | Stage 1 ↔ Stage 2 | Does an eligible Order correspond to valid captured payment evidence, and how do attempts, authorizations, captures, refunds, and amounts relate? | Order eligibility milestone (`OQ-010`) and confirmation/capture sequence (`OQ-024`) unresolved; attempts/authorizations are not captures |
| **Payments ↔ Gateway Settlements** | Stage 2 ↔ Stage 3 | Do captured payments and refunds appear in gateway settlement batches, and do documented components explain gross-to-net differences? | Batch aggregation is `N:1`; exact timing/fee/adjustment parameters unresolved (`OQ-011`, `OQ-012`, `OQ-014`, `OQ-022`) |
| **Gateway Settlements ↔ Bank Transactions** | Stage 3 ↔ Stage 4 | Do finalized gateway settlement payouts correspond to bank statement credits, and what evidence supports the mapping? | Settlement-to-bank mapping includes `1:1`, split `1:N`, and grouped `N:1`; settlement date and bank posting date may differ (`ASM-009`, `BR-010`, `OQ-022`, `OQ-023`) |

Finance Operations reviews all three adjacent boundaries; the source assumptions do not require those comparisons to be executed in a strict chronological sequence (`ASM-014`).

#### 6.1.3 Conceptual Overview Diagram

```mermaid
flowchart LR
    subgraph S1["Stage 1 — Orders (OMS)"]
        O["Order\nCommercial record"]
    end

    subgraph S2["Stage 2 — Payments (Gateway)"]
        P["Payment activity\nAttempts · Authorizations · Captures · Refunds\nGateway Transaction records/references"]
    end

    subgraph S3["Stage 3 — Gateway Settlements"]
        G["Gateway Settlement process\nSettlement Batch\nSettlement Lines where provided\nGross Amount · Deductions · Net Payout"]
    end

    subgraph S4["Stage 4 — Bank Transactions"]
        B["Bank Transaction\nBank Credit (incoming funds)\nBank Posting Date"]
    end

    O --> B1{{"Boundary 1\nOrders ↔ Payments"}}
    B1 --> P
    P --> B2{{"Boundary 2\nPayments ↔ Gateway Settlements"}}
    B2 --> G
    G --> B3{{"Boundary 3\nGateway Settlements ↔ Bank Transactions"}}
    B3 --> B

    R["MIZAN Reconciliation\nRuns · Stages · Boundaries · Comparison Units\nDispositions · Match Groups · Evidence Packets"]
    R -. "reads source records (read-only)" .-> S1
    R -.-> S2
    R -.-> S3
    R -.-> S4
```

The diagram shows the conceptual flow and boundary context; arrows do not prescribe exact cardinality, identifier linkage, or a physical schema.

---

### 6.2 Core Business and Payment Entities

Entity roles below summarize responsibilities and relationships; term definitions are maintained in [domain-glossary.md](./domain-glossary.md).

| Entity | Domain Responsibility | Key Relationships and Constraints |
| :--- | :--- | :--- |
| **Order** | Commercial customer purchase record created in the OMS. Establishes what was ordered and the expected `EGP` value. | One Order may have zero, one, or multiple Payment Attempts (`1:N`) and may have one or more Captures (`1:1` or `1:N` where applicable, including partial/duplicate captures). Order value is not captured, settled, or banked amount. Eligibility milestone remains unresolved (`OQ-010`, `OQ-024`). |
| **Payment** | Umbrella payment-domain concept and workflow stage representing gateway-recorded payment activity for an Order, understood through attempts, authorizations, captures, and refunds. | **Not an assumed separate implementation entity.** Do not flatten payment activity into a single "paid" flag (`ASM-008`). A Payment concept does not itself prove capture or settlement. |
| **Payment Attempt** | One individual customer effort to pay for an Order through the payment gateway; may fail, be declined, time out, be abandoned, or be retried. | One Order may have multiple Payment Attempts (`1:N`). Attempts are not captures and are not captured money. Attempt history must remain visible (`BR-004`). |
| **Gateway Transaction** | A gateway-originated source record or reference representing gateway-side payment activity or outcomes as provided by the gateway export. | Identifier meaning and availability depend on the actual source export; exact per-event identifier semantics are not established by approved business documents (`ASM-008`, `ASM-013`). A Gateway Transaction is not an Order, Settlement Batch, or Bank Transaction. |
| **Authorization** | Card-issuer approval to reserve/approve the requested card amount for a payment attempt, communicated through the gateway. | An Authorization may expire, be voided, or never be captured; **Authorization does not prove Capture**. Timing relative to order confirmation/capture remains unresolved (`OQ-024`). |
| **Capture** | Gateway confirmation of an authorized amount—full or partial—to be collected through the payment processing flow. | May be full, partial, multiple, or duplicated where applicable (`OQ-012`); one Order may have multiple Captures (`1:N`). **Capture does not prove settlement or bank receipt**; captured funds still clear and settle. |
| **Refund** | Reversal returning previously captured funds—full or partial—to the customer's card. | Reduces net amount owed in settlement or appears as a settlement deduction, possibly in a later Settlement Batch (`BP-006`, `BR-007`). Linking to original capture/order requires evidence. Scope (`OQ-012`) and review ownership (`OQ-020`) remain unresolved; MIZAN never issues refunds (`PD-11`). |

**Events versus records:** Payment Attempt, Authorization, Capture, and Refund describe payment-domain events/outcomes; Gateway Transaction describes a gateway-originated source record or reference through which such activity is evidenced. This model does not assume one Gateway Transaction record or one unique identifier per event/status. Gateway exports may represent attempts, authorization outcomes, captures, refunds, and gateway references in source-dependent ways (`ASM-008`, `ASM-013`).

**Umbrella Payment concept:** "Payment" is retained as the analytical and workflow umbrella for the Payments stage and its gateway activity. It is not defined as a separate physical record or mandatory persisted object, and it must not be treated as equivalent to a Payment Attempt, an Authorization, or a Capture.

---

### 6.3 Settlement and Banking Entities

#### 6.3.1 Gateway Settlement Entities

- **Gateway Settlement** is the settlement **process/stage** performed by the payment gateway: aggregating eligible captures, refunds, fees, and applicable adjustments into settlement batches, producing settlement reports, and calculating net payouts. It is not a bank credit or proof of bank receipt.
- **Settlement Batch** is a **grouping and summary** produced by that process for a payout cycle, associated with a batch identifier where provided and with summary totals. One Settlement Batch may aggregate many captures, refunds, and documented deductions (`N:1` from payment/refund components to batch; `ASM-009`).
- **Settlement Line** is a **conceptual itemized component** of a settlement batch or report where the source provides line-level detail—for example a captured-payment, refund deduction, fee, or adjustment component. It supports membership traceability and gross-to-net explanation. This model does not assume every gateway export provides line-level detail or approve a specific line format or mandatory representation.
- **Gross Amount** and **Net Payout** are distinct financial measures within the settlement batch:
  - **Gross Amount** is the sum of positive captured transaction amounts included in the batch before deductions.
  - **Net Payout** is the gateway-calculated payout after applying documented refund deductions, gateway fees, and adjustments (which may reduce or increase the total).
  - Their difference may be explained only by documented/evidenced components under approved rules; unexplained residuals are not assumed to be fees, errors, or losses (`BR-008`).
- **Gateway Fee**, **Refund Deduction**, and **Adjustment** are settlement deductions/components that may contribute to gross-to-net differences only when supported by evidence and approved scope:
  - **Gateway Fee** reflects gateway processing charges; fee types, rates, VAT treatment, and netting/billing structure remain unresolved (`CN-08`, `OQ-014`).
  - **Refund Deduction** reflects a processed full or partial Refund within a settlement batch and may appear later than the original capture (`BR-007`, `OQ-012`).
  - **Adjustment** reflects other gateway balance movements that may increase or decrease payout. Possible examples only include chargeback holds, dispute reversals, reserve holds, or reserve releases; not every possible type is confirmed in initial scope (`OQ-012`, `ASM-009`).

A settlement batch/report is **not** a Bank Transaction and **not** proof of bank receipt. Gateway settlement outputs do not establish that funds actually reached Northstar's bank account.

#### 6.3.2 Banking Entities

- **Bank Transaction** is a **bank-originated statement record** representing a line item posted to Northstar's corporate `EGP` bank statement. It includes amount and currency, account context, applicable bank-provided date field(s), and a bank-generated reference or narrative. A bank-provided identifier or reference may be present **where available**; no universal unique bank identifier is assumed (`ASM-013`, `BP-008`).
- **Bank Credit** is the **incoming-funds subset** of Bank Transactions relevant to gateway settlement payouts: the bank statement credit representing funds received into Northstar's corporate account. In clean cases it may equal the Net Payout, but bank charges, combined transfers, or split transfers can create differences. A missing Bank Credit is not automatically financial loss (`BR-009`, `BR-014`).
- **Bank Posting Date** is the date on which the bank records/posts the Bank Transaction to the statement. It is distinct from Settlement Date (`BR-011`, `BP-010`).
- **Value Date** is **not** synonymous with Bank Posting Date. If a source export separately provides a Value Date, this model treats it only as a **distinct optional bank-provided source field**; bank-specific value-date semantics and timing rules are not invented here.

**Bank evidence requirement:** Bank receipt is established through bank-originated evidence (a recorded Bank Transaction/Bank Credit on the statement), not merely by a gateway settlement report or Net Payout figure. Bank references and narratives may be incomplete, truncated, formatted differently, or different from gateway references, and generally do not contain individual Order IDs (`BP-008`, `BR-009`).

---

### 6.4 Reconciliation Concepts

#### 6.4.1 Run vs. Stage vs. Boundary

| Concept | Responsibility | Basic Unit / Output | What It Is Not |
| :--- | :--- | :--- | :--- |
| **Reconciliation Run** | One execution of MIZAN against a declared immutable input snapshot, rules/configuration version, and declared scope/period. Preserves run history and repeatability context. | Run-level outcomes and evidence for the declared snapshot; spans the stages and boundaries in scope (`BR-018`). | Not one workflow stage, not one boundary, and not proof of correctness. |
| **Reconciliation Stage** | One of the four workflow areas: Orders, Payments, Gateway Settlements, Bank Transactions. | One **stage-level processing outcome** per eligible in-scope source record: processed successfully, rejected with reason, or marked not applicable by a declared processing rule (`BR-001`). | Not a boundary-level reconciliation disposition and not a global status imposed across boundaries. |
| **Reconciliation Boundary** | One of the three adjacent comparisons: Orders ↔ Payments, Payments ↔ Gateway Settlements, Gateway Settlements ↔ Bank Transactions. | One **boundary-level reconciliation disposition** per eligible Comparison Unit (`BR-001`, `BR-014`). | Not a workflow stage and not a source record. |

**Separate outcome dimensions:** Stage-level processing outcomes and boundary-level reconciliation dispositions are distinct:
- Each eligible in-scope source record receives **one stage-level processing outcome** for its stage.
- Each eligible Comparison Unit at a boundary receives **one boundary-level reconciliation disposition**: **Confirmed Match**, **Unmatched / Exception**, or **Ambiguous Candidate**.
- One intermediate source record (for example, a Payment-related record) may have one stage-level processing outcome and participate in zero, one, or multiple boundary-level dispositions across adjacent boundaries without contradiction (`BR-001`).
- Stage and boundary coverage are reported separately and are never blended into one score (`BR-001`, `KPI-001`). Out-of-scope records are excluded from the eligible population; in-scope rejected or not-applicable records remain eligible with their stage-level processing outcome.
- A boundary disposition also carries its **provenance**: `engine_evaluated` when MIZAN produced it by evaluating the unit, or `caller_declared` when an external caller supplied it (`ADR-011`). Only an evaluated disposition is a matching result. A declared disposition is recorded, but it is not a reconciliation coverage result and does not count as a Confirmed Match.

#### 6.4.2 Comparison Unit

A **Comparison Unit** is the item evaluated at a declared adjacent boundary. It is **not always a single source record**:
- An Order with multiple Captures may require an order-to-capture comparison unit that accounts for the combined capture relationship (`1:N`).
- A Settlement Batch mapping to split bank credits (`1:N`) or multiple settlement batches grouped into one bank credit (`N:1`) requires a comparison unit reflecting that composition rather than naive record-to-record pairing.
- The exact comparison-unit definitions are not finalized and remain subject to unresolved rules (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`).

Every reported rate or outcome must state the boundary and comparison-unit type; raw record counts from different stages are not treated as directly comparable denominators (`BR-023`).

#### 6.4.3 Matching and Match Group

- **Matching** is the rule-governed evaluation activity that determines whether records or comparison units at a boundary correspond under declared rules and available evidence. Exact matching rules, tolerance boundaries, and ambiguity criteria remain unresolved (`OQ-004`). Under Conservative Matching (`PD-10`, `CN-07`), MIZAN does not guess or arbitrarily select among candidates, and does not rely solely on equal amounts or calendar dates (`ASM-013`).
- **Match Group** preserves the composition of a **confirmed multi-record relationship** at a boundary. For example, it records which settlement batch(es) correspond to which bank credit(s) under `1:1`, split `1:N`, or grouped `N:1` mappings (`BR-010`, `BR-023`). A Match Group is associated with a Confirmed Match; an Ambiguous Candidate's candidate set is not a Match Group. The exact representation or grouping limits are not defined by this model.

#### 6.4.4 Three Boundary Dispositions

Every eligible Comparison Unit at a declared boundary receives **exactly one** boundary-level disposition, consistent with `BR-001`. The disposition states what was decided. A separate value, `disposition_provenance`, states who decided it (`ADR-011`). The three dispositions below describe evaluated results. A caller-declared outcome uses the same three values but is not an evaluated result, even when it carries a Match Group or a candidate set.

| Disposition | Meaning | Evidence and Guardrails |
| :--- | :--- | :--- |
| **Confirmed Match** | The comparison unit's records are linked under declared rules and available supporting evidence, with the relationship and composition supported by that evidence. | Counts toward match coverage, not correctness; confirmation at one boundary does not prove bank receipt or correctness at another boundary. Match correctness against synthetic ground truth is evaluated separately. |
| **Unmatched / Exception** | The comparison unit is neither a Confirmed Match nor an Ambiguous Candidate; recorded with an explicit reason category or unresolved marker and supporting evidence. | Missing or unmatched does not prove financial loss or a confirmed root cause; remains open for human investigation and is not auto-closed or written off (`BR-014`). |
| **Ambiguous Candidate** | Two or more plausible candidate counterparts satisfy declared candidate criteria and available evidence does not disambiguate them; the candidate set and supporting evidence are preserved. | **Never counted as a Confirmed Match**, never arbitrarily resolved, and remains unconfirmed for human review (`BR-013`). Exact ambiguity criteria remain unresolved (`OQ-004`). |

An **Ambiguous Candidate is never a Confirmed Match**. It counts as boundary coverage because it was explicitly examined, but it is excluded from Confirmed Match counts and must not be forced into an arbitrary link.

**Declared versus evaluated.** A `caller_declared` outcome is not the result of examining evidence. It carries a declared composition when one is supplied, and that composition is not an evaluated relationship. It is never converted into an `engine_evaluated` outcome; a later evaluation needs a new Reconciliation Run and its own Comparison Unit.

#### 6.4.5 Discrepancy and Exception

- A **Discrepancy** is an observed difference or inconsistency between records, stages, or expected values that is not explained by documented/evidenced components under declared rules (for example, an unexplained order-to-capture variance, gross-to-net residual, unexpected missing counterpart, or status/timing inconsistency). A discrepancy is not automatically an error, financial loss, or fraud.
- An **Exception** is a condition or reconciliation outcome surfaced for human review because it is not a confirmed match or requires investigation—for example an unmatched record, unresolved discrepancy, or escalation case. Ambiguous candidates are also held for human review while remaining a distinct boundary disposition.
- Not every difference is a discrepancy; normal documented netting or timing differences are not discrepancies. Formal discrepancy/exception categories, severity, closure approval, and escalation ownership remain deferred to the planned taxonomy and unresolved Open Questions (`OQ-016`–`OQ-020`).

---

#### 6.4.6 Cross-Run Comparison (Conceptual)

- **Comparison** is a MIZAN analytical activity that pairs the recorded boundary outcomes of two runs by a declared stable outcome identity and reports differences. It does not create, change, or re-derive a disposition (`PR-060`, `PR-068`).
- **Identity versus attributes:** the identity of an outcome across runs is the boundary plus a declared comparison-unit key. Disposition, reason category, compared amounts, and the composition of a Match Group or Candidate Set are attributes that comparison reports, not identity (`PR-060`; `reconciliation-domain-model.md` §6.4.2).
- **Four difference categories:** **Added Outcome**, **Dropped Outcome**, **Changed Outcome** (a recorded attribute changed), and **Regrouped Outcome** (the composition of a matched or ambiguous relationship changed while the identity and disposition did not). Each identity receives exactly one category, so they do not overlap (`PR-060`, `PR-068`).
- **Guardrails:** comparison of identical inputs and rules may produce a run-level reprocessing inconsistency, which is a technical condition, not a financial discrepancy (`PR-061`). No comparison result proves correctness, resolves ambiguity, or establishes loss; unpaired outcomes are reported, never guessed (`BR-018`, `BR-022`; domain invariant 9). Detailed semantics belong to the Technical Design phase.

---

### 6.5 Evidence and Investigation Concepts

- **Evidence** is source-grounded information used to support or explain a reconciliation outcome or investigation—such as source record identifiers/references where available, `EGP` amounts, statuses, relevant stage timestamps, batch membership, and run/rule references. Evidence must remain traceable to original source records; unavailable fields are explicitly marked with their source reference rather than fabricated (`BR-002`, `BR-017`, `PD-11`).
- An **Evidence Packet** is the structured set of traceable elements accompanying each boundary-level match, unmatched exception, or ambiguous candidate output: relevant source record identifier(s) where available, `EGP` amount(s), relevant stage timestamp(s), input snapshot/run/rule-version reference, and disposition/reason code or explicit unresolved marker, with unavailable source fields explicitly marked and referenced (`BR-017`). Exact presentation mechanism remains unresolved (`OQ-006`), as does retained investigation notes/status scope (`OQ-025`).
- **Investigation** is the human-driven review performed primarily by Finance Operations, examining reconciliation outputs and linked evidence to assess unmatched, ambiguous, delayed, or inconsistent records, distinguish likely timing or data differences from unresolved discrepancies, record observations, and escalate suspected technical export/data issues to the Data Team (`ASM-010`, `ASM-011`, `BR-019`, `BR-021`). MIZAN supports investigation but does not replace human judgment, force closure, or assert unsupported root causes. Formal closure/approval, dispute tie-breaking, source-change approval, delayed-payout escalation, and refund/chargeback review ownership remain unresolved (`OQ-016`–`OQ-020`).

**Key distinctions:**
- **Evidence vs. Evidence Packet:** Evidence is the underlying source-grounded information; an Evidence Packet is the structured output artifact assembled for a specific boundary outcome.
- **Packet completeness vs. evidence sufficiency:** A complete Evidence Packet contains the required elements or explicit unavailable markers, but does not prove that the available evidence is sufficient, correct, or approved (`BR-017`, `BR-022`).
- **Automated output vs. human investigation/approval:** MIZAN outputs dispositions and evidence; Finance Operations performs human investigation. No closure authority, approval process, UI, or workflow is invented by this model.

---

## 7. Entity Relationships and Cardinalities

The register below summarizes conceptual relationships across the domain. Cardinalities are used only where supported by the business baseline; relationships not explicitly established are marked **Unspecified / Source-dependent**. Qualification/source entries distinguish General Domain Principles and Northstar scenario assumptions and cite existing source references.

| Relationship | Cardinality | Explanation | Qualification / Source |
| :--- | :--- | :--- | :--- |
| **Order → Payment Attempts** | `1:N` | One Order may have multiple payment attempts, including failed, declined, timed-out, or retried attempts. | General payment-domain pattern reflected in Northstar scenario assumptions (`ASM-007`, `ASM-008`; `BR-004`). Not every Order must have a Payment Attempt (abandoned checkouts possible). |
| **Order → Captures** | `1:1` or `1:N` where applicable | One Order may have one or more successful Captures, including partial captures and duplicate captures where present. | `[Assumption]` `ASM-007`, `ASM-008`; partial/duplicate/refund scope remains subject to `OQ-012`; order eligibility and sequence remain subject to `OQ-010`, `OQ-024` (`BR-005`, `BR-023`). |
| **Payment Attempts → Authorization outcomes** | **Unspecified / Source-dependent** | A payment attempt may result in an authorization or decline outcome, but approved business documents do not establish exact record representation, identifier semantics, or event/cardinality mapping for authorization outcomes. | `[General Domain Principle]` authorization/capture distinction; source representation assumed distinct event/status records (`ASM-008`, `BR-003`); confirmation/capture sequencing unresolved (`OQ-024`). |
| **Gateway activity/events → Gateway Transaction records/references** | **Unspecified / Source-dependent** | Gateway exports may represent attempts, authorization outcomes, captures, refunds, and gateway references in source-dependent ways. No one-to-one mapping between an event/status and a unique Gateway Transaction identifier is assumed. | `ASM-008`, `ASM-013`; `domain-glossary.md` Gateway Transaction clarification. |
| **Captures → Settlement Batches / Settlement Lines** | `N:1` at batch aggregation (many payment/refund components to one batch); capture-to-line mapping **Unspecified / Source-dependent** | One Settlement Batch may aggregate many captures, refunds, and documented deductions. Whether a given capture is itemized on a Settlement Line, and how it maps across batches, depends on source export detail and scope. | `[Assumption]` `ASM-009`; settlement report constituent details (`BR-006`, `BR-007`, `BR-008`); gateway/account scope `OQ-011`; refund/adjustment scope `OQ-012`; timing/fee parameters `OQ-014`. |
| **Settlement Batch → Settlement Lines** | `1:N` (conceptual, where line-level detail is provided) | A Settlement Batch may contain multiple conceptual itemized components (captured-payment, refund deduction, fee, or adjustment components) when the source report provides line-level detail. Line-level detail is not guaranteed in every export, and no specific format or mandatory representation is approved. | `[Assumption]` `ASM-009`; `BR-006`, `BR-007`, `BR-008`; `domain-glossary.md` Settlement Line clarification. |
| **Settlement Batch → Bank Credits** | `1:1` typical; `1:N` split; `N:1` grouped possible | One settlement payout typically maps to one bank credit; a single payout may be split across multiple bank credits (`1:N`), or multiple payout batches may be grouped into one bank credit (`N:1`). | Detailed baseline statements include all three patterns (`ASM-009`, `BR-010`, `business-context-and-operating-model.md` §5.6–§5.7, §5.10; `current-state-financial-workflow.md` §5.5). See document conflict note in §10.2 regarding summary-table wording. |
| **Bank Credits → Settlement Batches** | `1:1` typical; `1:N` grouped; `N:1` split possible (inverse view) | Viewed from the bank credit side: one credit may correspond to one batch typically, one bank credit may correspond to multiple grouped settlement batches (`1:N`), or multiple bank credits may correspond to one split settlement batch (`N:1`). | Same mapping patterns as above viewed from the bank side (`ASM-009`, `BR-010`); bank references may be incomplete or unavailable (`ASM-013`, `BP-008`, `BR-009`); conflict note in §10.2 preserved. |
| **Bank Transaction → Bank Credit** | Subset relationship; `1:1` when a Bank Transaction is an incoming credit | A Bank Credit is a Bank Transaction representing incoming funds. Bank statements may also contain other transactions such as debits or bank charges. | `[General Domain Principle]` banking distinction reflected in baseline (`ASM-013`, `BR-009`); `domain-glossary.md` Bank Transaction / Bank Credit. |
| **Reconciliation Run → Stages and Boundaries** | `1:N` / descriptive (one run covers the declared stages and boundaries in scope; baseline model has four stages and three adjacent boundaries) | A run spans the stages and adjacent boundaries within its declared input snapshot, rules/configuration version, and scope/period. | `[Project Decision]` baseline workflow (`PD-05`); `BR-001`, `BR-018`; eligibility/period scope unresolved (`OQ-010`, `OQ-023`, `OQ-024`). |
| **Boundary → Comparison Units** | `1:N` (a boundary is evaluated across many eligible comparison units) | Each declared adjacent boundary contains the eligible comparison units evaluated for that boundary. Unit definitions depend on unresolved rules. | `BR-001`, `BR-023`, `KPI-001`; exact unit definitions depend on `OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`. |
| **Comparison Unit → Disposition** | `1:1` | Each eligible comparison unit at a boundary receives exactly one boundary-level reconciliation disposition: Confirmed Match, Unmatched / Exception, or Ambiguous Candidate. | `BR-001`, `BR-013`, `BR-014`; Conservative Matching safety (`PD-10`, `CN-07`). |
| **Confirmed Match → Match Group** | `1:1` conceptually | One confirmed matched relationship is represented by a Match Group preserving the composition of the related record(s)/comparison elements. Group composition may span multiple source elements under `1:N` or `N:1` relationships. | `BR-010`, `BR-019`, `BR-023`; `domain-glossary.md` Match Group; exact representation not defined. |
| **Boundary Outcome → Evidence Packet** | `1:1` | Each match, unmatched exception, or ambiguous candidate output is accompanied by an Evidence Packet containing its required traceable elements and explicit unavailable markers. | `BR-017`, `BR-022`, `KPI-011`; presentation mechanism unresolved (`OQ-006`); retained notes/status scope unresolved (`OQ-025`). |

**Cardinality qualification summary:**

- **Settlement batching (`N:1`)** is a Northstar scenario assumption (`ASM-009`), reflecting the general settlement pattern that gateways aggregate multiple captures/refunds into periodic batches.
- **Settlement-to-bank mapping (`1:1`, `1:N`, `N:1`)** is explicitly documented in detailed workflow/operating-model sections and `BR-010`; it is not a generalization from a single synthetic example.
- **Source-dependent relationships** (Gateway activity to Gateway Transaction records, Payment Attempt to Authorization outcome representation, capture-to-Settlement Line detail, and bank identifier/reference availability) are not invented or forced into fixed cardinalities.
- **Comparison-unit definitions** and **order/capture eligibility** remain unresolved and are not converted into fixed matching cardinalities here (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`).

---

## 8. Lifecycle and State Relationships

This section describes lifecycle relationships conceptually. It does **not** prescribe a universal state machine, exact status enum, vendor-specific statuses, or mandatory event sequence. Source exports and status labels are source-dependent (`ASM-008`, `OQ-003`).

### 8.1 Order Creation and Payment Attempts

- A customer checkout may create an Order record in the OMS. The baseline scenario includes Order Created, Order Confirmed, order cancellation, fulfillment, and delivery contexts, with non-linear variations (`ASM-007`).
- Not every created Order results in payment or delivery: checkouts may be abandoned, payments declined, or Orders cancelled. An Order may have zero, one, or multiple Payment Attempts.
- The exact Order lifecycle milestone that makes an Order commercially active/eligible for reconciliation is unresolved (`OQ-010`). The sequence between Order Confirmation and Payment Capture is also unresolved (`OQ-024`). These are distinct questions and are not merged.

### 8.2 Authorization and Possible Capture

- A Payment Attempt may be authorized or declined by the card issuer through the gateway, or may fail/time out before an authorization outcome.
- An Authorization approves/reserves the requested amount on the customer's card and may expire, be voided, or never proceed to Capture. **Authorization may never become a Capture, and Authorization does not prove Capture** (`BR-003`).
- Authorization timing relative to order confirmation and capture is not fixed in the baseline (`OQ-024`).

### 8.3 Capture and Subsequent Settlement

- A Capture confirms an amount—full or partial—to be collected through the payment processing flow. An Order may have multiple or partial Captures where applicable; duplicate captures may exist and are surfaced for review rather than auto-refunded (`BR-004`, `BR-005`).
- **Capture does not equal Settlement.** Captured funds must still pass through clearing and gateway settlement before any bank deposit. Captured payments still clear and settle; a capture may be delayed or missing from expected settlement batches as a candidate for investigation (`BP-005`, `BR-006`).
- Settlement occurs when the gateway aggregates eligible captures, refunds, documented fees, and applicable adjustments into Settlement Batch(es), calculates Gross Amount and Net Payout, and issues a settlement report. Exact cadence, cutoff behavior, fee structure, and adjustment scope remain unresolved (`OQ-012`, `OQ-014`, `OQ-022`).

### 8.4 Refund and Possible Later Settlement Deduction

- A Refund returns previously captured funds (full or partial) to the customer's card. It may be reflected as a Refund Deduction in the same or a later Settlement Batch than the original capture (`BP-006`, `BR-007`).
- Tracing a Refund to its original capture/order and to a settlement deduction requires available linking evidence. Insufficient evidence leaves the refund or deduction unmatched/ambiguous rather than forcing an arbitrary link (`BR-007`).
- Refund/adjustment scope remains unresolved (`OQ-012`), as does refund/chargeback review ownership (`OQ-020`). MIZAN never issues refunds or financial adjustments (`PD-11`, `CN-06`).

### 8.5 Settlement Batch and Expected Bank Payout

- A finalized Settlement Batch carries summary values—Gross Amount, documented deductions/components, Net Payout, and Settlement Date—and may include itemized Settlement Lines where the source provides line-level detail.
- The Net Payout is the expected payout amount to compare with Stage 4 bank evidence. A Settlement Batch or Net Payout is **not proof of bank receipt** and is not a Bank Transaction.

### 8.6 Bank Posting and Evidence of Actual Receipt

- The gateway initiates the net payout transfer through banking channels. Northstar's bank processes incoming funds and records a Bank Transaction on the corporate `EGP` statement, including a Bank Credit for incoming funds and a Bank Posting Date.
- If a source export separately provides a Value Date, it is a distinct bank-provided date field and is not interchangeable with Bank Posting Date.
- Bank evidence establishes actual bank posting/receipt. Bank references/narratives may be incomplete, truncated, or different from gateway references; missing or ambiguous bank references are surfaced without fabricating a link (`BP-008`, `BR-009`).
- Settlement-to-bank mapping may be `1:1` typical, split `1:N`, or grouped `N:1`; all constituent links are preserved in a Match Group / Evidence Packet when confirmed (`BR-010`, `BR-023`).

### 8.7 Cross-Stage Timing and Missing Counterparts

- Dates across stages differ and must not be collapsed into one date: `Order Created At`, `Payment Captured At`, `Settlement Date`, `Bank Posting Date`, and `Data Ingestion Time` are distinct (`BR-011`). Where present, Value Date is an additional distinct bank-provided field.
- Equal calendar dates across stages are not required for a valid relationship and must not be used alone to declare a missing record (`BR-011`, `BR-012`). Exact timing tolerances and delay thresholds remain unresolved (`OQ-022`), as do gateway timing/fee parameters (`OQ-014`) and period-cutoff/in-flight handling (`OQ-023`).
- A missing counterpart does not automatically establish financial loss or a confirmed root cause. Unmatched records, delayed candidates, ambiguous candidates, and unresolved discrepancies remain explicit for human investigation (`BR-014`, `BR-019`).

---

## 9. Domain Invariants and Guardrails

The following invariants apply across this conceptual model and must not be weakened by later design:

1. **No universal cross-system identifier is assumed.** OMS, gateway, settlement, and bank references are independent; unavailable references are explicitly marked rather than fabricated (`ASM-013`, `BR-002`).
2. **Source records remain read-only.** MIZAN never automatically modifies, overwrites, or deletes source financial records, issues refunds, posts journal entries, or makes financial adjustments (`PD-11`, `CN-05`, `CN-06`, `BR-020`).
3. **Authorization does not prove capture.** An authorization may expire, be voided, or remain uncaptured (`ASM-008`, `BR-003`).
4. **Capture does not prove settlement or bank receipt.** Captured funds still clear and settle before any bank deposit (`ASM-009`, `BR-006`).
5. **Settlement does not prove bank receipt.** A finalized settlement batch/Net Payout is not authoritative bank evidence (`BR-009`, `BR-010`).
6. **Gross-to-net differences require documented/evidenced components.** Undocumented fees, refunds, or adjustments are never invented to explain a difference; unexplained residuals remain unexplained (`BR-008`, `CN-08`, `OQ-012`, `OQ-014`).
7. **Unmatched records do not prove financial loss.** Missing or unmatched records and timing differences are not automatically loss or confirmed root cause (`BR-009`, `BR-014`).
8. **Ambiguous candidates are never confirmed matches.** Conservative Matching preserves candidate sets, refuses arbitrary selection, and excludes ambiguous candidates from Confirmed Match counts (`PD-10`, `CN-07`, `BR-013`).
9. **Reprocessing consistency does not prove reconciliation correctness.** Repeatable runs on identical inputs/rules are not proof that outcomes are correct (`BR-018`, `BR-022`).
10. **Evidence packet completeness does not prove evidence sufficiency.** Packet elements or unavailable markers do not establish evidence sufficiency, correctness, or audit compliance (`BR-017`, `BR-022`).
11. **Stage-level processing outcomes and boundary-level dispositions remain separate.** Each eligible source record has one stage-level processing outcome; each eligible comparison unit has one boundary-level disposition (`BR-001`).
12. **Northstar Commerce is fictional and all scenario data is synthetic.** Designed scenario problems, processes, and data are not verified real-world facts or incidents (`ASM-002`, `PD-02`, `PD-08`, `CN-03`).
13. **Disposition provenance is explicit and never inferred.** A boundary disposition records whether the engine evaluated the unit (`engine_evaluated`) or a caller declared it (`caller_declared`). Only evaluated outcomes count as evaluated coverage or confirmed matches. A declared outcome is never presented as an evaluated result, is never converted into one, and its provenance is never derived from the disposition value (`ADR-011`).

---

## 10. Assumptions and Open Questions

### 10.1 Epistemic Distinctions Preserved

- **General Domain Principles:** Payment-domain distinctions such as Authorization ≠ Capture, Capture ≠ Settlement/bank receipt, Settlement ≠ bank deposit, and the need for traceable evidence across independent systems are general domain framing, not claims about a real vendor or real company.
- **Project Decisions:** Baseline workflow and scope (`PD-05`, `PD-06`, `PD-07`), fictional company and synthetic data (`PD-02`, `PD-08`), Local Developer Tool (`PD-09`), Conservative Matching (`PD-10`), read-only source integrity (`PD-11`), and related constraints (`CN-01`–`CN-08`, `CN-10`, `CN-11`).
- **Northstar Scenario Assumptions:** Operational baseline details remain assumptions: order/delivery lifecycle and non-linear variations (`ASM-007`), distinct gateway event/status data representation (`ASM-008`), settlement batch aggregation and net payouts (`ASM-009`), Finance Operations investigation role (`ASM-010`), Data Team role separation (`ASM-011`), independent source systems and differing identifiers/timestamps (`ASM-013`), and flexible adjacent-stage review order (`ASM-014`). Designed scenario problems are not verified incidents (`ASM-002`).
- **No new assumptions or identifiers:** This document introduces no new project-wide identifier convention or domain-rule prefix (`OQ-001` remains unresolved) and no new product requirements or architecture decisions.

### 10.2 Preserved Source Conflict — Settlement-to-Bank Cardinality Wording

A wording inconsistency exists in the source baseline, as recorded in [domain-glossary.md](./domain-glossary.md):

- `company-profile.md` §5.4, *Lifecycle Comparison Across Payment Channels*, summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1`, omitting split `1:N`.
- The detailed statements in `company-profile.md` §5.6–§5.7, `business-context-and-operating-model.md` §5.6–§5.7 and §5.10, `current-state-financial-workflow.md` §5.5, and `BR-010` explicitly include **`1:1`, `1:N` (split), and `N:1` (grouped)**.

This domain model follows the detailed statements (`1:1`, `1:N`, `N:1`) and preserves the conflict for Project Owner review. No source document is modified, and no Open Question is resolved by this note.

### 10.3 Unresolved Cardinalities, Lifecycle Details, and Source-Field Availability

| Area | Existing Open Question(s) | What Remains Unresolved in This Model |
| :--- | :--- | :--- |
| **Order eligibility and sequencing** | `OQ-010`, `OQ-024` | Which Order milestone makes an Order eligible for reconciliation; exact sequence between Order Confirmation, Authorization, and Capture; how non-linear order paths affect comparison units. |
| **Source representation and identifiers** | `OQ-001`, `OQ-003`, `OQ-004`, `OQ-011` | Actual source export shapes; exact Gateway Transaction record/identifier semantics per event/status; authorization-outcome representation; occurrence of bank-provided identifiers/references; single vs. multiple gateways and bank accounts; matching/ambiguity criteria. |
| **Captures, refunds, and adjustments** | `OQ-012`, `OQ-020` | Approved scope for partial captures, duplicate captures, full/partial refunds, chargeback/adjustment examples, reserves, and review ownership; affects cardinalities and recorded settlement components. |
| **Settlement structure and timing** | `OQ-014`, `OQ-022`, `OQ-023` | Gateway fee/adjustment structure, payout cadence, cutoff behavior, and delay parameters; whether exports provide Settlement Line detail; business timing tolerances; period-cutoff and in-flight handling; availability of optional bank Value Date fields. |
| **Reconciliation governance and evidence** | `OQ-006`, `OQ-016`–`OQ-021`, `OQ-025` | Interaction model for Finance Operations; authority for discrepancy closure/acceptance, cross-team tie-breaking, source-record change approval, delayed-payout escalation, refund/chargeback review, data-completeness sign-off; retained investigation notes/status scope. |
| **Traceability conventions** | `OQ-001`, `OQ-026` | Domain traceability identifier convention and official Business Goal/KPI identifier convention remain unresolved; this model uses existing document sections and references only. |
| **Scenario severity/KPI parameters** | `OQ-007`, `OQ-013` | No severity, frequency, financial impact, loss, or KPI targets are asserted; scenario parameters remain unresolved. |

All existing Open Questions remain unresolved and none is downgraded or converted into an assumption by this document.

---

## 11. References

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) — Project baseline, roadmap, status lifecycle, and established decisions.
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) — Documentation principles, epistemic classifications, structure, traceability, and approval rules.
- [company-profile.md](../01-business/company-profile.md) — Fictional Northstar Commerce profile, payment channel scope, actors, systems context, and scenario assumptions.
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) — Operating model, order/payment/settlement/bank lifecycles, timestamps, and relationship cardinalities.
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md) — Stakeholder roles, handoffs, and Finance Operations vs. Data Team boundaries.
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) — Four-stage workflow, exception scenarios, handoffs, and timing.
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) — Designed scenario problems (`BP-001`–`BP-017`), root-cause/symptom distinctions, and investigation challenges.
- [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) — Goals, provisional KPIs, measurement definitions, and interpretation guardrails.
- [business-requirements.md](../01-business/business-requirements.md) — Business requirements (`BR-001`–`BR-023`), boundaries, evidence, and governance obligations.
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) — Project Decisions, Assumptions, Constraints, and Open Questions registers.
- [domain-glossary.md](./domain-glossary.md) — Working draft domain terminology and glossary distinctions; not treated as approved.
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md) — Technical semantics of cross-run comparison referenced by §6.4.6.

---

## 12. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/02-domain/reconciliation-domain-model.md` defining the conceptual reconciliation domain model: four workflow stages and three adjacent boundaries, core business/payment, settlement/banking, reconciliation, evidence/investigation concepts, relationship and cardinality register (including unspecified/source-dependent relationships), lifecycle relationships, twelve domain invariants and guardrails, epistemic distinctions, preserved Open Questions, and the Settlement-to-Bank cardinality wording conflict for Project Owner review. No other files were modified. |
| `2026-12-19` | `Draft` / `Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: added §6.4.6 stating the conceptual cross-run comparison activity, the identity-versus-attribute distinction, the four non-overlapping categories, and the guardrails. No invariant, Open Question, or status changed. |
| `2026-12-28` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model: a provenance bullet in §6.4.1, declared-versus-evaluated wording in §6.4.4, and a new invariant 13 that leaves invariants 1–12 in their existing positions. No existing invariant was weakened, no disposition changed, and no Open Question was resolved. |
