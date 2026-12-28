# MIZAN — Conservative Matching Rules

## 2. Purpose

This document defines the business and domain-level principles that govern **Conservative Matching** in **MIZAN — Financial Reconciliation & Investigation Engine**. It explains what evidence is required before a confirmed match may be produced, how multiple plausible candidates are handled, when a comparison unit remains unmatched, how `1:N`/`N:1` relationships and source limitations affect matching decisions, and how matching outcomes remain explainable and traceable.

This document records matching **policy and decision semantics**. It does **not** define a matching algorithm, technical implementation, numerical thresholds, scoring model, exception taxonomy, or physical data model. Exact matching rules, tolerances, and ambiguity criteria remain unresolved under `OQ-004`; no such parameters are invented here.

## 3. Scope

**In Scope:**

- `[Project Decision]` Conservative Matching principles under `PD-10`, applied across the baseline workflow **Orders → Payments → Gateway Settlements → Bank Transactions** in `EGP` only using **Online Card Payments through a Payment Gateway** only (`PD-05`, `PD-06`, `PD-07`).
- Evidence and decision semantics for the three boundary-level reconciliation dispositions defined in `BR-001`: **Confirmed Match**, **Unmatched / Exception**, and **Ambiguous Candidate**.
- Treatment of `1:N` and `N:1` relationships across **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions** (`BR-010`, `BR-023`).
- Conceptual treatment of difficult matching scenarios involving failed or multiple attempts, multiple or partial captures, uncaptured authorizations, settlement batch membership, refunds and deductions, gross-to-net differences, split or grouped bank credits, limited bank references, timing differences, duplicate records, and incomplete source data.
- Evidence, explainability, traceability, and safety guardrails consistent with `BR-002`, `BR-013`, `BR-014`, `BR-017`, `BR-018`, `BR-019`, `BR-020`, and `BR-022`.
- Consistency with terminology in the working drafts [domain-glossary.md](./domain-glossary.md) and [reconciliation-domain-model.md](./reconciliation-domain-model.md), without treating those drafts as approved decisions.

**Out of Scope:**

- `[Out of Scope]` Matching algorithms, code, implementation architecture, database schemas, implementation entities, or data structures (`CN-11`).
- `[Out of Scope]` Exact matching priority, tie-breaking logic, candidate ranking, confidence scores, weights, amount/date tolerances, or exact candidate/ambiguity criteria (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Vendor-specific identifiers, payment lifecycle status enums, gateway schedules, fee rates, VAT treatment, reserve rules, or cutoff hours (`CN-08`, `OQ-014`).
- `[Out of Scope]` Formal discrepancy/exception categories, severity classification, closure policy, escalation authority, or investigation interface/workflow design (`OQ-006`, `OQ-016`–`OQ-020`; planned `discrepancy-and-exception-taxonomy.md`).
- `[Out of Scope]` Automated financial adjustments, refunds, journal entries, or source-system updates (`PD-11`, `CN-05`, `CN-06`).
- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **multi-currency / FX** workflows (`OQ-008`, `OQ-009`).
- `[Out of Scope]` Resolving, downgrading, or rewriting any Open Question, introducing new project-wide identifier conventions or a domain-rule prefix (`OQ-001`), or modifying any other document.

## 4. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-28` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (`Pending Review`) |

This document is **not** `Approved`. Only the Project Owner has approval authority for this document and for the MIZAN project baseline.

## 5. Context and Matching Philosophy

### 5.1 Baseline Context

`[Verified Fact]` *(Project Discovery State)* **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce company used as the MIZAN case study. All processes, scenario problems (`BP-001`–`BP-017`), and data are designed case-study material; no real stakeholder interviews, historical financial records, vendor contracts, or verified operational incidents exist (`ASM-002`, `PD-02`, `PD-08`).

`[Project Decision]` The founding matching decision is that MIZAN uses **Conservative Matching** (`PD-10`). The earlier approved baseline documents record the following context:

- Baseline workflow: **Orders → Payments → Gateway Settlements → Bank Transactions** (`PD-05`).
- Currency: **Egyptian Pounds (`EGP`) only** (`PD-06`).
- Initial payment channel: **Online Card Payments through a Payment Gateway only**; COD and Direct Bank Transfers are deferred (`PD-07`).
- Independent source systems: the Order Management System (OMS), Payment Gateway, and Bank are independent systems; Settlement Reports are produced by the Payment Gateway rather than a separate independent system; identifiers and timestamps may differ, and **no universal cross-system identifier is assumed** (`ASM-013`).
- Source financial integrity: **MIZAN is read-only** and must never automatically modify source financial records, issue refunds, post journal entries, or make financial adjustments (`PD-11`, `CN-05`, `CN-06`).
- Initial data and deployment: **Synthetic Financial Data** and a **Local Developer Tool** (`PD-08`, `PD-09`).

`[General Domain Principle]` The payment-domain distinctions between payment attempts, authorizations, captures, refunds, settlement, and bank receipt are conceptual payment/banking distinctions, not claims about any real vendor or real company.

This document uses the working drafts [domain-glossary.md](./domain-glossary.md) and [reconciliation-domain-model.md](./reconciliation-domain-model.md) for terminology. Those drafts are **not approved**; their interpretations do not override the approved business baseline, and any Open Questions or conflicts recorded in them remain unresolved.

### 5.2 Central Principle

> `[Project Decision]` **MIZAN must prefer an unresolved or ambiguous result over an unsupported confirmed match.**

Under Conservative Matching and its supporting constraint `CN-07`, when available evidence cannot support a relationship, MIZAN preserves the uncertainty transparently rather than guessing. A lower confirmed-match rate may be the correct result when disambiguating evidence is absent (also reflected in the business goals and KPI interpretation guardrails in [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) and `BR-013`).

### 5.3 Why False Positive Matches Are Harmful

`[General Domain Principle]` A **false positive match**—a confirmed relationship that is not supported by the evidence or that links the wrong records—can hide a real financial discrepancy. For example, matching records solely because amounts are equal or dates are close could conceal a missing bank credit, a duplicate capture, a settlement from another period, or a payment that was never actually settled. It could also mask an unlinked payment or an unrecorded refund deduction.

`[Project Decision]` For **Finance Operations** (primary user, `PD-03`), false confirmations undermine trust in reconciliation results and can divert investigation away from genuine issues. Conservative Matching therefore treats unsupported confirmation as a safety failure, not an acceptable trade-off for a higher match rate (`PD-10`, `CN-07`; `BR-013`, `BR-022`).

**No correctness guarantee.** Conservative Matching does **not** guarantee perfect reconciliation, correctness of outcomes, or zero false positives. It is a safety-oriented policy that reduces unsupported confirmation risk under declared rules and available evidence. Confirmed-match rate measures match coverage, not correctness; synthetic ground-truth evaluation and human investigation remain necessary (`BR-022`, `KPI-002` supporting Match Precision).

---

## 6. Conservative Matching Principles

### 6.1 Evidence Before Confirmation

`[Project Decision]` A **Confirmed Match** requires supporting evidence under declared matching rules (`PD-10`, `BR-001`, `BR-013`). The following are explicitly **insufficient on their own**:

- **Equal amounts alone** are insufficient. Equal `EGP` amounts can occur across unrelated transactions, repeated amounts, split/grouped payouts, or duplicate records.
- **Nearby or equal dates alone** are insufficient. Settlement dates and bank posting dates may legitimately differ; unrelated transactions can occur on the same date (`BR-011`).
- **A shared reference alone** is insufficient when the meaning, reliability, or uniqueness of that reference is not established. References may be absent, duplicated, truncated, reused, or formatted differently across sources (`ASM-013`, `BR-002`, `BR-009`).

Evidence must be evaluated together with financial meaning, record type, status/eligibility, timing context, batch membership, documented components, and relationship composition as applicable under the declared rules. No single evidence dimension is universally decisive (see Section 7).

### 6.2 No Arbitrary Candidate Selection

`[Project Decision]` When multiple plausible candidates remain and available evidence cannot distinguish them:

- Preserve the candidate set and its supporting evidence.
- Assign **Ambiguous Candidate** at the boundary-level outcome.
- Do not select the first, closest, highest-ranked, or otherwise arbitrary candidate without approved disambiguating rules.
- Keep the relationship unconfirmed for human review by Finance Operations (`PD-03`, `ASM-010`).

Exact candidate criteria and ambiguity thresholds remain unresolved (`OQ-004`). No priority order, ranking, or tie-breaking heuristic is approved by this document (`BR-013`).

### 6.3 No Universal Identifier Assumption

`[Assumption]` `ASM-013` establishes that source identifiers and references are independent across the OMS, Payment Gateway, Settlement Reports, and Bank statements:

- References may be absent, duplicated, truncated, or formatted differently.
- Identifier meaning and availability depend on the actual source export. For example, bank narratives may differ from, truncate, or omit a settlement batch reference and generally do not contain individual order references (`BP-008`, `BR-009`); gateway reference semantics for each event or status are also source-dependent.
- Never assume or require a common key exists across sources.
- Missing, truncated, or malformed references must be recorded as unavailable or unresolved evidence rather than fabricated or used to infer a specific link (`BR-002`).

### 6.4 Financial and Temporal Context

`[General Domain Principle]` / `[Assumption]` Matching may consider, under declared rules and available source evidence:

- Amount and currency (`EGP`), including combined or partial components.
- Source identifiers and references where available.
- Transaction or event type.
- Relevant statuses and lifecycle eligibility.
- Relevant timestamps and business dates, tracked separately across stages.
- Settlement batch membership and line-level detail where provided.
- Documented fees, refunds, deductions, or adjustments.
- Relationship composition (`1:1`, `1:N`, `N:1`) and available source evidence.

**This document does not define numerical thresholds, tolerance values, date windows, delay thresholds, weights, scores, or exact scoring rules.** Those remain subject to `OQ-004`, `OQ-014`, `OQ-022`, and later owner-approved policy or technical design work.

### 6.5 Preserve Financial Meaning

`[General Domain Principle]` Matching must not treat the following as equivalent:

- **Order value** and **captured amount** (partial captures, multiple captures, discounts, or documented adjustments can cause differences).
- **Authorization** and **capture** (authorization may expire or be voided without capture).
- **Capture** and **settlement** (captured funds still clear and enter settlement).
- **Settlement** and **bank receipt** (a settlement payout or net payout figure is not bank evidence).
- **Gross Amount** and **Net Payout** (refunds, gateway fees, and adjustments may explain differences when documented).
- **Refund** and **Refund Deduction** (the underlying reversal event versus its settlement-batch deduction, which may appear in a later batch).

A financially plausible amount does not by itself prove the underlying business relationship (`BR-003`, `BR-005`, `BR-006`, `BR-008`, `BR-013`).

---

## 7. Matching Evidence and Dimensions

`[General Domain Principle]` The table below is a conceptual evidence framework. It describes what each dimension can support and its limitations; it does not assign numerical weights or rank dimensions.

| Evidence Dimension | What It Can Support | Limitations |
| :--- | :--- | :--- |
| Source identifiers and references | Traceability between source records | May be missing, duplicated, truncated, reused, formatted differently, or source-specific; a shared reference alone may not establish uniqueness or meaning (`ASM-013`, `BR-002`, `BR-009`) |
| Amount and currency | Financial consistency in `EGP` | Equal amounts can occur across unrelated transactions, split/grouped payouts, partial captures, refunds, or duplicate records; amounts may legitimately differ across stages (`BR-005`, `BR-008`, `BR-010`) |
| Transaction/event type | Semantic compatibility (for example, attempt vs. authorization vs. capture vs. refund vs. credit) | Similar labels may have different source meanings; source exports and status vocabularies are source-dependent (`ASM-008`, `OQ-003`) |
| Status and lifecycle | Whether a record represents an eligible event for the comparison | Exact statuses and mappings remain source-dependent; order eligibility and confirmation/capture sequence remain unresolved (`OQ-010`, `OQ-024`; `BR-003`) |
| Timestamps and dates | Temporal plausibility across stages | Settlement and bank posting dates may differ; order, capture, settlement, bank posting, and data ingestion timestamps are distinct and should not be collapsed (`BR-011`, `ASM-009`, `ASM-013`) |
| Batch membership | Relationship between payment/refund components and a settlement batch | Line-level detail may not be provided by the source export; batch composition and adjustment scope remain subject to `OQ-012`, `OQ-014` (`BR-006`, `BR-008`) |
| Documented deductions | Explanation of gross-to-net differences | Undocumented fees, refunds, or adjustments cannot be inferred or invented; fee structures and adjustment types remain unresolved (`CN-08`, `OQ-012`, `OQ-014`; `BR-008`) |
| Relationship composition | Support for `1:N` or `N:1` matching without forcing one-to-one pairing | Exact comparison-unit rules remain unresolved (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-023`, `OQ-024`; `BR-023`) |

### 7.1 Distinguishing Roles of Evidence

`[General Domain Principle]` When evaluating a comparison unit, evidence must be classified conceptually by its role:

- **Evidence that supports a candidate:** Information consistent with a plausible relationship between the records under evaluation (for example, compatible amount, compatible event type, plausible timing, or a matching available reference). Supporting evidence makes a candidate plausible; it does not by itself disambiguate among multiple plausible candidates.
- **Evidence that disambiguates candidates:** Information that distinguishes one candidate from others or establishes the specific relationship and composition with sufficient specificity under declared rules (for example, a unique, meaning-established reference or corroborating batch-membership evidence). Disambiguating evidence must itself be reliable and available.
- **Evidence that is missing or contradictory:** Required fields or references unavailable in the source export, or information that conflicts with a proposed relationship. Missing evidence is recorded as unavailable with its source reference; contradictory evidence prevents confirmation until resolved (`BR-002`, `BR-017`).
- **Evidence that is insufficient to confirm a relationship:** Available information that leaves multiple plausible candidates, lacks required disambiguation, or does not establish the relationship under the declared rules. Insufficient evidence leads to **Ambiguous Candidate** (when multiple candidates remain under declared criteria) or **Unmatched / Exception** (when no supported counterpart is confirmed and the unit is not ambiguous), never to a forced confirmation (`BR-013`, `BR-014`).

**No universal decisive dimension.** No single dimension—including amounts, dates, references, statuses, or batch membership—is universally decisive. Evidence sufficiency is a qualitative determination under declared rules and must remain separate from evidence packet completeness (`BR-017`, `BR-022`).

---

## 8. Matching Decision Outcomes

`[Project Decision]` Consistent with `BR-001`, every eligible **Comparison Unit** at a declared adjacent **Reconciliation Boundary** receives **exactly one** boundary-level reconciliation disposition:

- **Confirmed Match**
- **Unmatched / Exception**
- **Ambiguous Candidate**

Stage-level processing outcomes per eligible source record (processed successfully, rejected with reason, or marked not applicable by a declared processing rule) are a separate dimension and must not be conflated with boundary-level dispositions (`BR-001`).

`[Project Decision]` The three dispositions below describe results that MIZAN produced by evaluating a Comparison Unit under declared rules. Such a result carries the provenance value `engine_evaluated`. A disposition supplied by an external caller carries `caller_declared`, and it is **not** a Conservative Matching result, even when it uses the same value (`ADR-011`).

### 8.1 Confirmed Match

Use **Confirmed Match** only when all of the following hold:

- The records or comparison elements satisfy the declared matching rules.
- Supporting evidence establishes the relationship with sufficient disambiguation under those rules.
- The relationship composition is preserved (`1:1`, `1:N`, or `N:1` as applicable) rather than forced into an incorrect pairing.
- No unresolved contradiction or missing required evidence prevents confirmation.

**Limitations.** A Confirmed Match applies to the evaluated boundary and comparison unit only. It does **not** prove financial correctness beyond that boundary, prove that funds were settled or received in the bank, or prove that a source record is free of error (`BR-001`, `BR-022`). Confirmed Match counts toward match coverage (`KPI-002`), which is distinct from synthetic ground-truth Match Precision and from financial correctness.

### 8.2 Ambiguous Candidate

Use **Ambiguous Candidate** when:

- Two or more plausible candidates remain under declared candidate criteria.
- Available evidence does not sufficiently distinguish them.
- The candidate set can be preserved for human review.

An Ambiguous Candidate:

- Is **never** a Confirmed Match.
- Must not be arbitrarily selected or resolved by MIZAN.
- Counts toward boundary coverage because it was explicitly examined, but **not** toward confirmed match counts (`KPI-002` numerator excludes it; it is reported under `KPI-009`).
- Does not prove financial loss, error, fraud, or a confirmed root cause.
- Remains unconfirmed for Finance Operations review; the case references the declared candidate/ambiguity rule version where applicable (`BR-013`).

Exact candidate and ambiguity criteria remain unresolved (`OQ-004`).

### 8.3 Unmatched / Exception

Use **Unmatched / Exception** when:

- No supported counterpart can be confirmed.
- The comparison unit is not ambiguous under declared candidate criteria.
- The outcome is recorded with a reason category or explicit unresolved marker under declared rules.

An Unmatched / Exception outcome does **not** automatically establish:

- Missing money or financial loss.
- Fraud.
- A failed payment.
- A gateway error.
- A bank processing failure.
- A confirmed root cause.

Unresolved cases remain open for human investigation; MIZAN does not auto-close, write off, or financially adjust them (`BR-014`, `CN-05`, `CN-06`). This document does **not** create the formal discrepancy/exception taxonomy; categories, severity, closure, and escalation ownership belong to the planned `discrepancy-and-exception-taxonomy.md` and the unresolved governance Open Questions (`OQ-016`–`OQ-020`).

---

## 9. Relationship and Cardinality Handling

`[Assumption]` / `[Project Decision]` Cross-stage relationships are not universally one-to-one (`ASM-008`, `ASM-009`, `ASM-013`; `BR-023`). Matching must evaluate documented relationship compositions using declared comparison units and must not force one-to-one matching or compare raw record counts across stages as if the units were equivalent.

### 9.1 Orders ↔ Payments

- `[Assumption]` One Order may have multiple Payment Attempts (`1:N`, `ASM-007`, `ASM-008`). Failed, declined, timed-out, abandoned, or retried attempts must not be confused with successful captures or counted as captured money (`BR-003`, `BR-004`).
- One Order may have one or more successful Captures (`1:1` or `1:N` where applicable), including partial or duplicate captures (`ASM-007`, `ASM-008`; `BR-004`, `BR-005`, `BR-023`). Their scope remains subject to `OQ-012`; order eligibility and confirmation/capture sequence remain subject to `OQ-010` and `OQ-024`.
- Authorization does not prove Capture; an authorization-only attempt must not be treated as captured money (`BR-003`).
- Order value is not automatically equal to captured amount. Multiple captures should be examined together against the order total or other declared expected amount; documented differences must be separated from unexplained residuals (`BR-005`, `BP-017`).
- The comparison unit for an order-to-capture relationship must account for the documented multiplicity rather than matching a single capture arbitrarily; exact comparison-unit definitions remain unresolved (`OQ-004`, `OQ-010`, `OQ-024`).

### 9.2 Payments ↔ Gateway Settlements

- `[Assumption]` One Settlement Batch may aggregate multiple captures, refunds, and documented deductions (`N:1` from payment/refund components to batch; `ASM-009`, `BR-006`, `BR-023`).
- Refunds may appear in the same or a later settlement batch than the original capture and may be full or partial. Tracing a refund to its original capture/order and batch deduction requires available linking evidence; insufficient evidence produces an unmatched or ambiguous outcome rather than a forced link (`BR-007`, `BP-006`, `OQ-012`).
- Gross-to-net differences require documented/evidenced components (for example, documented Gateway Fee, Refund Deduction, or in-scope Adjustment); unexplained residuals must not be assumed to be fees or losses (`BR-008`, `CN-08`).
- Settlement Line is a conceptual itemized component where the source report provides line-level detail. **Missing settlement lines must not be invented** when the source export does not provide them; matching must rely on available settlement-report evidence and explicitly record unavailable detail (`BR-002`, `BR-008`, `BR-017`).
- Exact expected-settlement rules, gateway/account scope, timing, and fee/adjustment parameters remain unresolved (`OQ-011`, `OQ-012`, `OQ-014`, `OQ-022`).

### 9.3 Gateway Settlements ↔ Bank Transactions

`[Project Decision]` Consistent with `BR-010` and `BR-023`, matching must preserve all documented mapping possibilities:

- **`1:1` — typical payout-to-bank-credit relationship:** one finalized settlement net payout corresponds to one bank credit.
- **`1:N` — split payout:** one settlement payout is split across multiple bank credits.
- **`N:1` — grouped payout:** multiple settlement batches are grouped into one bank credit.

Matching must preserve the composition of multi-record relationships rather than forcing one-to-one matching. A Confirmed Match for a multi-record relationship uses the **Match Group** concept to preserve which settlement batch(es) relate to which bank credit(s) and all constituent links in evidence (`BR-010`, `BR-023`). This document does not define implementation-specific grouping structures or exact grouping limits; exact combination/evidence criteria remain subject to unresolved rules (`OQ-004`, `OQ-011`, `OQ-022`).

Unsupported or ambiguous combinations remain unconfirmed. A bank credit that does not equal one settlement payout, or a settlement payout that does not equal one bank credit, must not automatically produce a missing-deposit flag or a failure solely because of cardinality.

### 9.4 Preserved Source Conflict — Settlement-to-Bank Cardinality Wording

As recorded in [domain-glossary.md](./domain-glossary.md) and [reconciliation-domain-model.md](./reconciliation-domain-model.md), a wording inconsistency exists in the source baseline:

- [company-profile.md](../01-business/company-profile.md) §5.4, *Lifecycle Comparison Across Payment Channels*, summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1`, omitting split `1:N`.
- The detailed statements in [company-profile.md](../01-business/company-profile.md) §5.6–§5.7, [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) §5.6–§5.7 and §5.10, [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) §5.5, and `BR-010` explicitly include **`1:1`, `1:N` (split), and `N:1` (grouped)**.

This document follows the detailed statements (`1:1`, `1:N`, `N:1`) and preserves the conflict for Project Owner review. No source document is modified and no Open Question is resolved by this note.

---

## 10. Difficult Matching Scenarios

`[Assumption]` The scenarios below are **illustrative designed scenario cases** (`ASM-002`), not verified Northstar Commerce incidents or confirmed company behavior. They illustrate how the principles in this document apply without creating a synthetic scoring system, numerical thresholds, or a formal exception taxonomy. Where a rule remains unresolved, the conservative treatment preserves the uncertainty rather than inventing a definitive rule.

| Scenario | Matching Risk | Conservative Treatment | What Must Not Be Assumed |
| :--- | :--- | :--- | :--- |
| **1. Multiple failed Payment Attempts followed by one successful Capture** | Failed, declined, timed-out, or retried attempts may be mistaken for duplicate captures or counted as captured money; one-to-one selection could match the wrong attempt. | Preserve the full `1:N` attempt history; distinguish attempts from captures; associate the successful capture using available evidence and declared rules; do not flag retries as duplicate captures merely because attempts exceed one. Evidence needed: attempt/capture identifiers or statuses and available order link (`BR-003`, `BR-004`; `ASM-008`). | That multiple attempts mean multiple captures, that failed attempts represent money, or that a selected attempt/capture is uniquely linked without sufficient evidence. |
| **2. Multiple Captures for one Order** | Multiple successful captures may be mistaken for duplicates, split into arbitrary matches, or ignored in amount comparison. | Represent the `1:N` capture relationship composition; examine captures together against the order total; surface multiple successful captures for human review where duplicate-capture suspicion exists without auto-refunding or auto-asserting fraud. Evidence needed: capture records, amounts, timestamps, settlement context, and order total (`BR-004`, `BR-005`, `BR-023`). | That multiple captures are automatically duplicate charges, errors, or refunds; or that every difference is explained. |
| **3. Partial Capture versus full Order value** | Difference between order value and captured amount may be labeled unpaid, an error, or a loss, or matched by assuming equality is required. | Compare total captured amount against the order total or other declared expected amount; distinguish documented partial-capture/fulfillment/adjustment evidence from unexplained variance; report unexplained residual transparently. Evidence needed: order amount, capture amount(s), and documented partial-shipment/order-change or adjustment evidence (`BR-005`, `BP-017`; `OQ-012`). | That partial capture is necessarily an error, unpaid order, or loss; that scope of partial captures is settled (`OQ-012`); or that undocumented adjustments explain the gap. |
| **4. Authorization without Capture** | An authorization-only attempt could be treated as captured money or as a settled payment. | Do not treat authorization as capture; distinguish the authorized record from captures under declared rules; surface expected-payment absence according to eligibility rules without claiming capture occurred. Evidence needed: authorization/capture statuses and timestamps, plus order eligibility rules (`OQ-010`, `OQ-024`; `BR-003`; `ASM-008`). | That authorization proves capture or settlement, that expired/voided authorizations represent money, or that the order is definitely unpaid without eligibility rules. |
| **5. Captured payment missing from an expected Settlement Batch** | Capture may be labeled settled, lost, or a gateway error; export omission may be confused with genuine delay or absence. | Keep capture distinct from settlement; surface the capture as an explicit unmatched/delayed candidate for investigation; record unavailable or missing evidence; do not conclude loss or root cause. Evidence needed: capture timestamp, settlement-report/batch contents, available gateway payout status, and full export coverage context (`BR-006`, `BR-014`, `BR-022`; `OQ-014`, `OQ-022`, `OQ-023`). | That the capture is settled, that it is missing money, that a gateway error is confirmed, or that delay expectations are known (`OQ-014`, `OQ-022`). |
| **6. Refund appearing in a later Settlement Batch** | Refund record, original capture/order, and later-batch deduction may be forced into a same-batch or full-amount match. | Trace the refund record to its original capture/order where linking evidence exists and to the later-batch deduction; preserve refund identifier, amount, timing, and batch context; partial refunds do not require full-amount equivalence. Evidence needed: refund record, original capture/order evidence, and settlement deduction line where available (`BR-007`, `BP-006`; `OQ-012`, `OQ-020`). | That the refund must appear in the original batch, that partial refunds equal the full capture, or that an unlinked deduction can be assigned to an arbitrary order/capture. |
| **7. Gross-to-net difference with documented Gateway Fee** | Documented fee may be ignored when comparing gross to net, or the fee may be assumed to have a fixed rate or vendor rule. | Present gross captured amount, documented refunds, documented gateway fees, documented in-scope adjustments, and net payout separately; explain the gross-to-net difference using the documented component without inventing fee rules. Evidence needed: settlement-report breakdown identifying the documented fee and net payout (`BR-008`, `BP-007`; `OQ-014`). | That fee percentages, fee types, VAT rules, or netting conventions are known or universal; that other residuals are also explained by this fee. |
| **8. Gross-to-net residual with no supporting documentation** | An unexplained residual may be assumed to be an undocumented fee, error, loss, or missing cash, or matched by adjusting the amount. | Report the residual as unexplained or insufficient evidence; do not infer undocumented fees, refunds, or adjustments; keep the difference transparent for investigation without labeling it an error or loss. Evidence needed: documented/evidenced settlement components or source evidence that accounts for the difference (`BR-008`, `BR-022`; `CN-08`, `OQ-012`, `OQ-014`). | That any undocumented residual is a fee, adjustment, error, or financial loss; that MIZAN may adjust the amount to force agreement. |
| **9. One Settlement Batch split across multiple Bank Credits** | Forcing one-to-one matching would mark either the batch or credits as missing; partial matching could lose composition. | Evaluate the documented `1:N` split mapping under declared rules using available evidence; if confirmed, preserve the full composition in a Match Group and evidence; if not confirmable and multiple candidates exist, assign Ambiguous Candidate. Evidence needed: supporting bank-credit/batch evidence and declared mapping criteria (`BR-010`, `BR-023`; `OQ-004`, `OQ-011`, `OQ-022`). | That one settlement payout must equal one bank credit, that credits may be arbitrarily selected, or that split mappings are always confirmed without evidence. |
| **10. Multiple Settlement Batches grouped into one Bank Credit** | Forcing one-to-one matching would create false missing-deposit flags; partial pairing would misrepresent composition. | Evaluate the documented `N:1` grouped mapping under declared rules; preserve constituent links and composition in a Match Group and evidence if confirmed; leave unsupported combinations unconfirmed. Evidence needed: net payouts, bank credit evidence, and supporting mapping evidence under declared rules (`BR-010`, `BR-023`; `OQ-004`, `OQ-011`, `OQ-022`). | That a bank credit can correspond only to one batch, that multiple batches can be linked by assumption, or that unsupported grouping is confirmed. |
| **11. Incomplete or truncated bank references** | Requiring a shared textual reference would create false unmatched results; assuming truncated text uniquely identifies a batch risks a false match. | Evaluate available references, amounts, dates, and account context under declared rules without requiring the bank narrative to contain the settlement batch ID or order IDs; record missing/truncated references explicitly; surface unreliable links for investigation. Evidence needed: available bank reference/narrative, amount, dates, account context, and any corroborating evidence (`BR-009`, `BR-002`, `BP-008`; `ASM-013`). | That the bank narrative must contain the batch ID, that a truncated/absent reference may be fabricated, or that incomplete references alone establish a specific link. |
| **12. Multiple candidates with equal amounts and similar dates** | Equal amounts and nearby dates may motivate picking the first, closest, or highest-ranked candidate, creating an unsupported match. | Preserve all plausible candidates and supporting evidence; assign **Ambiguous Candidate**; do not select arbitrarily; leave unconfirmed for Finance Operations review. Evidence needed: disambiguating source evidence under declared candidate rules (such as a reliable unique reference or corroborating composition evidence) (`BR-013`, `BP-013`; `PD-10`, `CN-07`, `OQ-004`). | That equal amounts or nearby dates disambiguate candidates, that a candidate has been selected by default, or that ambiguity proves loss or error. |
| **13. Different Settlement Date and Bank Posting Date** | Equal calendar dates may be required or a legitimate lag may be labeled missing money; matching only on date equality risks false unmatched results. | Track Settlement Date and Bank Posting Date separately; evaluate timing under declared timing tolerances or cutoff rules when available, or preserve the item as unresolved without declaring loss; do not require equal dates for confirmation. Evidence needed: stage dates and declared timing/cutoff rules or provisional synthetic expectations (`BR-011`, `BR-012`; `OQ-022`, `OQ-023`). | That dates should be equal, that a difference is missing money, or that a specific delay threshold/tolerance is approved (`OQ-022`). |
| **14. Duplicate or repeated source records** | Repeated exports or duplicated rows may be mistaken for duplicate captures/payments, producing phantom matches or duplicates; or duplicates may be silently ignored. | Distinguish technical duplicate/repeated export records from financial duplicate captures; preserve the full record history and apply declared validation/reprocessing controls; do not silently collapse or fabricate links. Evidence needed: source export/validation context, record identifiers and timestamps, and declared reprocessing/validation rules (`BR-015`, `BR-018`, `BR-004`; `BP-011`, `ASM-011`). | That a repeated source row is a duplicate financial capture, that duplicate records are legitimate, or that deduplication may silently alter source evidence (`PD-11`). |
| **15. Missing source fields or incomplete exports** | Missing fields or incomplete files may be treated as absent records, zero values, or confirmed gaps; matching may fabricate links to fill gaps. | Record unavailable fields explicitly with their source reference; surface incomplete exports as validation/completeness issues; preserve unresolved outcomes rather than inferring missing values or creating links; separate technical input issues from financial exception outcomes where appropriate. Evidence needed: explicit source references and unavailable-field records, plus validation/completeness results and any subsequent complete exports (`BR-002`, `BR-015`, `BR-016`, `BR-017`, `BR-021`, `BR-022`; `ASM-011`). | That a missing field means zero/absent, that an incomplete export proves missing money or complete data, or that MIZAN may fabricate or alter source values (`CN-05`, `PD-11`). |

**Cross-scenario note:** In all scenarios, unresolved scope, eligibility, tolerance, cutoff, fee/adjustment, or ownership questions remain open (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-024`). Where evidence is unavailable or insufficient, the conservative outcome is **Ambiguous Candidate** or **Unmatched / Exception**, never an unsupported Confirmed Match.

---

## 11. Evidence and Explainability Requirements

`[Project Decision]` Every matching outcome must be explainable through traceable evidence (`BR-002`, `BR-017`, `BR-022`). Using the existing **Evidence** and **Evidence Packet** concepts from [domain-glossary.md](./domain-glossary.md) and [reconciliation-domain-model.md](./reconciliation-domain-model.md), each outcome should support a reviewer in understanding at minimum:

1. **Which source records were considered:** the relevant Order, Payment-related, Settlement, and/or Bank source record(s) or comparison elements, with available identifiers/references (`BR-002`, `BR-017`).
2. **Which comparison boundary and comparison unit were evaluated:** the declared adjacent boundary and the declared comparison unit/relationship composition (`BR-001`, `BR-023`).
3. **Which evidence supported the decision:** the source-grounded information relevant to the relationship (for example, amounts, statuses, available references, relevant stage timestamps, batch membership, documented components), without fabricating absent evidence (`BR-017`).
4. **Which relevant fields were unavailable:** explicit unavailable-field markers with their source reference rather than silent omission or invented values (`BR-002`, `BR-017`).
5. **Whether multiple candidates remained:** for Ambiguous Candidate outcomes, the preserved candidate set and supporting evidence for each candidate; for other outcomes, the evidence supporting the disposition (`BR-013`).
6. **Why the outcome was Confirmed, Ambiguous, or Unmatched:** the disposition/reason code or explicit unresolved marker, referencing the declared rules/version that governed the decision (`BR-001`, `BR-014`, `BR-017`).
7. **Which run and rule/configuration context produced the outcome:** the declared input snapshot/period context and rule/configuration version, preserving run history and repeatability context (`BR-018`).

**Evidence Packet elements.** Consistent with `BR-017`, an Evidence Packet includes the required traceable elements for each match, unmatched exception, or ambiguous candidate output—relevant source record identifier(s), `EGP` amount(s), relevant stage timestamp(s), input snapshot/run/rule-version reference, and disposition/reason code or explicit unresolved marker—with unavailable source fields explicitly marked and referenced.

### 11.1 Availability vs. Sufficiency

`[Project Decision]` Evidence availability, evidence packet completeness, evidence sufficiency, coverage, and correctness are distinct and must not be conflated (`BR-017`, `BR-022`):

- **Evidence availability** is whether relevant source fields/records exist and can be inspected. Missing or unavailable evidence is explicitly marked and is never treated as complete or sufficient evidence.
- **Evidence packet completeness** measures whether required packet elements or explicit unavailable markers are present. It does **not** prove evidence sufficiency, correctness, or audit compliance.
- **Evidence sufficiency** is whether the available evidence establishes the relationship with sufficient disambiguation under declared rules. A complete packet may still contain insufficient evidence to confirm a match.
- **Coverage** measures whether eligible units were dispositioned (including Ambiguous Candidate as boundary coverage); it is not correctness and Ambiguous Candidate is never counted as a Confirmed Match.

This document does not invent a user interface, investigation workflow, approval process, or mandatory source fields beyond the business baseline (`OQ-006`, `OQ-016`–`OQ-020`, `OQ-025`). Human investigation observations, where retained, remain separate from MIZAN-generated outcomes (`BR-019`).

---

## 12. Safety Guardrails

`[Project Decision]` The following guardrails apply to Conservative Matching and must not be weakened by later design:

1. **Never confirm a match based only on equal amounts.**
2. **Never confirm a match based only on dates or temporal proximity.**
3. **Never assume a universal cross-system identifier.**
4. **Never arbitrarily select among unresolved plausible candidates.**
5. **Never treat Authorization as Capture.**
6. **Never treat Capture as Settlement or bank receipt.**
7. **Never infer undocumented Gateway Fees, Refunds, or Adjustments.**
8. **Never force one-to-one matching when documented relationships allow `1:N` or `N:1`.**
9. **Never treat unmatched records as proof of financial loss.**
10. **Never count Ambiguous Candidates as Confirmed Matches.**
11. **Never modify source financial records or perform financial adjustments.** (MIZAN is read-only; `PD-11`, `CN-05`, `CN-06`, `BR-020`.)
12. **Never treat repeatability as proof of correctness.** (Reprocessing consistency is repeatability only; `BR-018`, `BR-022`.)
13. **Never present a declared disposition as a matching result.** A `caller_declared` outcome is not an evaluated result, and it never counts as evaluated coverage or a Confirmed Match. Never infer provenance from the disposition value (`ADR-011`).

---

## 13. Assumptions and Open Questions

### 13.1 Inherited Decisions, Constraints, and Assumptions Preserved

This document introduces no new project-wide decisions, assumptions, constraints, or identifiers. It applies the existing baseline references:

- **Project Decisions:** `PD-10` (Conservative Matching), `PD-11` (read-only source integrity); supporting baseline decisions `PD-02`, `PD-03`, `PD-05`, `PD-06`, `PD-07`, `PD-08`, `PD-09`.
- **Constraints:** `CN-05`, `CN-06`, `CN-07`, `CN-08`; supporting scope/governance constraints `CN-01`, `CN-02`, `CN-03`, `CN-04`, `CN-09`, `CN-10`, `CN-11`.
- **Assumptions:** `ASM-002`, `ASM-007`, `ASM-008`, `ASM-009`, `ASM-013`, `ASM-014`; supporting scenario assumptions referenced through source documents where applicable (for example, `ASM-010`, `ASM-011`, `ASM-015` for human review/data preparation context).
- **Business Requirements:** `BR-001`, `BR-002`, `BR-003`, `BR-004`, `BR-005`, `BR-006`, `BR-007`, `BR-008`, `BR-009`, `BR-010`, `BR-011`, `BR-012`, `BR-013`, `BR-014`, `BR-015`, `BR-016`, `BR-017`, `BR-018`, `BR-019`, `BR-020`, `BR-021`, `BR-022`, `BR-023`.
- **Business Problems:** `BP-001`–`BP-017` as referenced throughout the business baseline (particularly `BP-002`, `BP-003`, `BP-004`, `BP-005`, `BP-006`, `BP-007`, `BP-008`, `BP-009`, `BP-011`, `BP-012`, `BP-013`, `BP-014`, `BP-015`, `BP-016`, `BP-017`).
- **Provisional Goal/KPI labels:** Any `BG-NNN`/`KPI-NNN` references (for example, `KPI-002`, `KPI-009`, `KPI-011`) remain provisional document-local labels under unresolved `OQ-026`; they are not claimed as approved project-wide identifiers.

### 13.2 Open Questions Preserved (Unresolved)

All existing Open Questions remain **unresolved**; none is downgraded, converted into an assumption, or resolved by this document. Those most directly relevant to Conservative Matching are:

| Open Question | Preserved Relevance to Matching Policy |
| :--- | :--- |
| `OQ-001` | Domain traceability identifier convention remains unresolved. No `DR-NNN` or similar domain-rule prefix is introduced; this document is referenced by section. |
| `OQ-003` | Specific fictional scenario details (source structures, event/status fields, bank statement details) remain to be confirmed and affect available matching evidence. |
| `OQ-004` | Exact business rules, tolerance boundaries (if any), and ambiguity criteria constituting Conservative Matching remain unresolved; this document defines principles and decision semantics only. |
| `OQ-010` | Order reconciliation eligibility milestone remains unresolved and affects eligible Orders and comparison units. |
| `OQ-011` | Single vs. multiple payment gateways and corporate bank accounts remains unresolved and affects source scope and matching evidence. |
| `OQ-012` | Scope of refunds, partial captures, adjustments (for example, chargebacks, dispute holds, reserves), and other reverse events remains unresolved. |
| `OQ-014` | Illustrative gateway settlement cadence, payout delay range, and fee/adjustment structure remain unresolved; no vendor behavior is assumed. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds remain unresolved; no amount/date tolerance or delay threshold is invented. |
| `OQ-023` | Period cutoff and in-flight transaction handling remain unresolved and affect period-edge matching. |
| `OQ-024` | Order Confirmation vs. Payment Capture sequence remains unresolved and affects order-to-payment expectations. |

Additionally, governance and interaction questions that constrain but do not resolve matching behavior remain open: `OQ-006` (Finance Operations interaction model), `OQ-016`–`OQ-020` (discrepancy closure, tie-breaking, source-change approval, delayed payout escalation, refund/chargeback review ownership), `OQ-021` (data completeness sign-off), and `OQ-025` (retained investigation notes/status). `OQ-026` (official Goal/KPI identifier convention) and `OQ-027` (business register path alignment) are unaffected by this document and remain unresolved.

### 13.3 Source Conflict and Draft-Status Notes (For Project Owner Review)

1. **Settlement-to-bank cardinality wording conflict:** Preserved in Section 9.4. `company-profile.md` §5.4 summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1` (omitting split `1:N`), while detailed statements in `company-profile.md` §5.6–§5.7, `business-context-and-operating-model.md` §5.6–§5.7 and §5.10, `current-state-financial-workflow.md` §5.5, and `BR-010` explicitly include `1:1`, `1:N`, and `N:1`. This document follows the detailed statements and does not modify or silently resolve the source documents.
2. **Working-draft domain documents:** [domain-glossary.md](./domain-glossary.md) and [reconciliation-domain-model.md](./reconciliation-domain-model.md) are working drafts, not approved documents. This document uses their terminology consistently but does not treat their interpretations as approved decisions; the approved business baseline takes precedence.
3. **Hypothetical scenario cases:** Scenario examples in Section 10 and throughout the baseline are designed synthetic scenario cases (`ASM-002`), not verified Northstar Commerce behavior or empirical evidence. No fee percentages, settlement schedules, cutoff hours, tolerance values, score thresholds, or financial impact claims are invented (`CN-08`, `CN-09`).

---

## 14. References

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) — Project baseline, roadmap, status lifecycle, and established decisions.
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) — Documentation principles, epistemic classifications, standard structure, traceability, and approval rules.
- [company-profile.md](../01-business/company-profile.md) — Fictional Northstar Commerce profile, payment channel scope, actors, systems context, and scenario assumptions.
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) — Operating model, order/payment/settlement/bank lifecycles, timestamps, and relationship cardinalities.
- [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md) — Stakeholder roles, handoffs, and Finance Operations vs. Data Team boundaries.
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) — Four-stage current-state workflow, exception scenarios, handoffs, and timing.
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) — Designed scenario problems (`BP-001`–`BP-017`), root-cause/symptom distinctions, and investigation challenges.
- [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) — Goals, provisional KPIs, measurement definitions, and interpretation guardrails.
- [business-requirements.md](../01-business/business-requirements.md) — Business requirements (`BR-001`–`BR-023`), boundaries, evidence, and governance obligations.
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) — Project Decisions (`PD-01`–`PD-13`), Assumptions (`ASM-001`–`ASM-015`), Constraints (`CN-01`–`CN-11`), and Open Questions (`OQ-001`–`OQ-027`).
- [domain-glossary.md](./domain-glossary.md) — Working draft domain terminology and glossary distinctions; not approved.
- [reconciliation-domain-model.md](./reconciliation-domain-model.md) — Working draft conceptual reconciliation domain model; not approved.

---

## 15. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/02-domain/conservative-matching-rules.md` defining Conservative Matching evidence and decision semantics: central principle preferring unresolved/ambiguous results over unsupported confirmed matches; evidence-before-confirmation, no arbitrary candidate selection, no universal identifier assumption, financial/temporal context, and preservation of financial meaning; conceptual evidence dimensions and evidence roles; Confirmed Match, Ambiguous Candidate, and Unmatched / Exception outcome definitions consistent with `BR-001`; relationship/cardinality handling for Orders ↔ Payments, Payments ↔ Gateway Settlements, and Gateway Settlements ↔ Bank Transactions including `1:1`, `1:N`, and `N:1` mappings; 15 difficult matching scenarios; evidence and explainability requirements distinguishing availability from sufficiency; twelve safety guardrails; preserved Open Questions, references, and the Settlement-to-Bank cardinality wording conflict. Status remains `Draft` / `Pending Review`; no other files were modified. |
| `2026-12-28` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model: the §8 opening now states that these dispositions are evaluated results, and guardrail 13 states that a declared disposition is never a matching result. No matching rule, criterion, tolerance, outcome definition, or Open Question changed. |
