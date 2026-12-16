# MIZAN — Discrepancy and Exception Taxonomy

## 2. Purpose

This document defines a conceptual taxonomy for financial **discrepancies** and reconciliation **exceptions** in **MIZAN — Financial Reconciliation & Investigation Engine**. It establishes what constitutes a discrepancy versus an exception, how cases may be classified by reconciliation boundary and observable condition, how symptoms, potential causes, confirmed root causes, and business impacts remain separate, what evidence supports classification, and how unresolved and ambiguous cases are represented without inventing explanations.

This is a **domain classification document**, not an implementation specification, approved operational investigation policy, severity policy, or case-management model. All taxonomy categories in this document are **proposed domain taxonomy categories pending Project Owner review** and do not represent approved production classifications, a validated industry standard, or a real-world operating policy.

## 3. Scope

**In Scope:**

- **Baseline-scope derived (from `PD-05`, `PD-06`, `PD-07`; not a new independent Project Decision):** Proposed conceptual classification dimensions and categories for discrepancies and exceptions across the baseline **Orders → Payments → Gateway Settlements → Bank Transactions** workflow in `EGP` only, using **Online Card Payments through a Payment Gateway** only (`PD-05`, `PD-06`, `PD-07`).
- The three adjacent reconciliation boundaries: **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions**.
- Separation of observable symptoms, discrepancy conclusions, cause status (potential versus confirmed causes), business impact, timing observations versus timing exceptions/delay breaches, investigation status, and evidence state.
- Proposed discrepancy categories across the three boundaries and cross-boundary/data-quality conditions, with supporting evidence needs and guardrails.
- Proposed exception categories distinguishing boundary-level reconciliation dispositions (`BR-001`) from investigation/classification cases.
- Conceptual severity and business-impact considerations without numeric thresholds, scores, or approved policy levels.
- Evidence and explainability requirements supporting Finance Operations (primary business user, `PD-03`) and the Data Team (secondary technical user, `PD-04`), traceable to the business baseline and existing Business Requirements (`BR-001`–`BR-023`).
- Consistency with the working drafts [domain-glossary.md](./domain-glossary.md), [reconciliation-domain-model.md](./reconciliation-domain-model.md), and [conservative-matching-rules.md](./conservative-matching-rules.md), without treating those drafts as approved decisions.

**Out of Scope:**

- `[Out of Scope]` Physical database schemas, implementation entities, data models, code, APIs, CLI contracts, or UI screens (`CN-11`).
- `[Out of Scope]` Automated investigation or case-management workflows, mandatory investigation lifecycle, or retention policies (`OQ-006`, `OQ-025`).
- `[Out of Scope]` Matching algorithms, scoring systems, numerical severity or financial thresholds, tolerance values, or confidence scores (`OQ-004`, `OQ-022`).
- `[Out of Scope]` Approved SLA timelines, escalation deadlines, automatic closure rules, or financial write-off policies (`OQ-016`, `OQ-019`).
- `[Out of Scope]` Vendor-specific payment behavior, gateway fee rates, VAT rules, payout schedules, or reserve terms (`CN-08`, `OQ-014`).
- `[Out of Scope]` New financial adjustments, source-system modifications, refunds, or journal entries (`PD-11`, `CN-05`, `CN-06`).
- `[Out of Scope]` Real-world operational statistics, empirical impact claims, frequency/severity estimates, or online performance claims (`CN-03`, `CN-09`; `OQ-007`, `OQ-013`).
- `[Out of Scope]` **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **multi-currency / FX** workflows (`OQ-008`, `OQ-009`).
- `[Out of Scope]` Resolving, downgrading, or rewriting any Open Question; introducing new project-wide identifier conventions or a domain-rule prefix (`OQ-001`); or modifying any other document.

## 4. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (`Pending Review`) |

This document is **not** `Approved`. Only the Project Owner has approval authority for this document and the MIZAN project baseline.

## 5. Context and Classification Principles

### 5.1 Baseline Context

`[Verified Fact]` *(Project Discovery State)* **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce company used as the MIZAN case study. No real stakeholder interviews, historical financial records, vendor contracts, or verified operational incidents exist. All processes, business problems (`BP-001`–`BP-017`), scenarios, and data are **designed synthetic case-study material**, not verified incidents at a real company (`ASM-002`, `PD-02`, `PD-08`).

**Baseline-derived (from existing approved baseline and requirements; not a new independent Project Decision):** The baseline context is:

- **Workflow:** Orders → Payments → Gateway Settlements → Bank Transactions (`PD-05`), comprising four workflow stages and three adjacent reconciliation boundaries.
- **Currency:** `EGP` only (`PD-06`).
- **Payment channel:** Online Card Payments through a Payment Gateway only; COD and Direct Bank Transfers are deferred (`PD-07`).
- **Data:** Synthetic Financial Data only (`PD-08`).
- **Matching philosophy:** Conservative Matching (`PD-10`), under which MIZAN prefers an unresolved or ambiguous result over an unsupported confirmed match.
- **Source financial integrity:** Read-only sources; MIZAN never automatically modifies source financial records, issues refunds, posts journal entries, or makes financial adjustments (`PD-11`, `CN-05`, `CN-06`).
- **Users:** Finance Operations is the primary business user (`PD-03`); the Data Team is the secondary technical user (`PD-04`, `ASM-011`).
- **Reconciliation outcome scheme:** `BR-001` defines separate stage-level processing outcomes and three boundary-level dispositions per eligible Comparison Unit: **Confirmed Match**, **Unmatched / Exception**, and **Ambiguous Candidate**.

The three domain documents [domain-glossary.md](./domain-glossary.md), [reconciliation-domain-model.md](./reconciliation-domain-model.md), and [conservative-matching-rules.md](./conservative-matching-rules.md) are **working drafts, not approved**. This document uses their terminology consistently but does not treat their interpretations as approved decisions. The approved business baseline takes precedence.

### 5.2 Fundamental Classification Principles

The following principles govern every classification in this taxonomy:

1. **An observed difference is not automatically a financial loss.**
2. **An exception is not automatically a confirmed discrepancy.**
3. **A discrepancy does not establish its root cause.**
4. **A suspected cause is not a confirmed root cause.**
5. **A potential business impact is not a measured financial impact.**
6. **Missing evidence must remain visible.**
7. **Ambiguous candidates must remain unconfirmed.**
8. **Classification must be traceable to source evidence and reconciliation outcomes.**
9. **The taxonomy must not force a cause or severity where evidence is insufficient.**

`[General Domain Principle]` These principles follow from Conservative Matching (`PD-10`, `CN-07`) and the evidence/reporting guardrails in `BR-002`, `BR-013`, `BR-014`, `BR-017`, `BR-022`, and `BR-023`. Proposed categories describe observable conditions and investigation classification lenses; they do not assert financial truth, root cause, or impact.

---

## 6. Core Classification Concepts

### 6.1 Core Concepts and Distinctions

- **Discrepancy:** An observed difference or inconsistency between records, stages, or expected values that is **not explained by documented or evidenced components under declared rules**. A discrepancy may be identified during reconciliation or investigation and may remain unresolved; it does not automatically constitute financial loss, error, fraud, or a confirmed root cause. Conversely, normal netting or timing differences supported by documented components under declared rules are not unexplained discrepancies (`BR-008`, `BR-011`).
- **Exception:** A condition or reconciliation outcome **surfaced for human review** because it is unmatched, ambiguous, unresolved, or otherwise requires investigation. An exception is a review/classification condition; it is not automatically a confirmed discrepancy, error, or loss, and it may reflect timing, source-data limitations, eligibility rules, or insufficient evidence rather than a financial anomaly (`BR-013`, `BR-014`, `BR-019`).
- **Timing Observation:** A directly observable difference between relevant timestamps or dates across stages—for example, a difference between `Settlement Date` and `Bank Posting Date`. A Timing Observation can be recorded from available source evidence **without** an approved timing threshold and is not automatically a discrepancy, timing exception, or delay breach.
- **Timing Exception / Delay Breach:** A condition requiring investigation because a timing observation or delayed counterpart is assessed against an **established expected timing rule, cutoff, or approved tolerance**. Whether a delay constitutes a breach remains unresolved under `OQ-022` and `OQ-023`; no timing tolerance, cutoff, or SLA is invented here.
- **Symptom:** What can be directly observed in source records or reconciliation results—for example, a missing counterpart, an amount difference, a timing gap, an unavailable field, or multiple plausible candidates. A symptom is an observation, not an explanation.
- **Potential Cause:** A plausible explanation for an observed symptom that has **not yet been confirmed by sufficient evidence**. Potential causes may be documented as hypotheses to guide investigation, but must not be presented as established facts.
- **Confirmed Root Cause:** An explanation supported by **sufficient investigation evidence and an authorized review process**. This document does **not** define or invent who holds authority to confirm or approve a root cause; closure/approval authority remains unresolved (`OQ-016`–`OQ-020`) and is subject to separate Project Owner governance decisions. Automated detection or symptom classification alone does not establish a confirmed root cause.
- **Cause Status:** A conceptual classification state describing the state of causal explanation—**Confirmed Cause**, **Suspected / Potential Cause**, **Unknown / Undetermined Cause**, or **Not Assessed**. It is independent from whether a discrepancy is established and is not an implementation enum or approved workflow.
- **Discrepancy Conclusion:** A conceptual classification state describing whether an observed difference is established as a discrepancy—**Discrepancy Established**, **No Discrepancy Established**, or **Unresolved**. It is independent from cause status: an established discrepancy may have an unknown cause, and a suspected cause does not establish a discrepancy.
- **Verified Amount Variance:** An observed, evidenced `EGP` amount difference between records, stages, or expected values under defined context. It is an observed financial measurement, not automatically a financial loss, error, or verified negative business impact.
- **Business Impact:** A consequence or risk associated with a discrepancy or exception. Business Impact must distinguish **possible/potential**, **estimated**, and **verified** impact; it is not automatically a measured financial loss, and no monetary value, severity, or frequency may be invented (`OQ-007`, `OQ-013`, `CN-09`). It is conceptually separate from a **Verified Amount Variance**.
- **Investigation Status:** The current state of human review, **if such a status is recorded**. This document does not define a mandatory status lifecycle, status enum, or retention policy; how Finance Operations retains investigation status and notes alongside MIZAN outputs remains subject to `OQ-025` and the interaction model under `OQ-006`.

### 6.2 Concepts Are Related but Not Interchangeable

| Concept | What It Describes | Typical Epistemic Status | Must Not Be Treated As |
| :--- | :--- | :--- | :--- |
| **Discrepancy** | An observed difference or inconsistency not explained by documented/evidenced components under declared rules | Observed and rule-evaluated condition; may be unresolved | Proof of loss, error, fraud, or root cause |
| **Exception** | A condition or reconciliation outcome surfaced for human review (unmatched, ambiguous, unresolved, or requiring investigation) | Review/classification condition | Automatically a confirmed discrepancy or financial problem |
| **Timing Observation** | Directly observed date/time difference across stages | Observable from source evidence without an approved threshold; not automatically a discrepancy or exception | Timing Exception / Delay Breach or proof of loss |
| **Timing Exception / Delay Breach** | Timing condition requiring investigation under an established expected timing rule, cutoff, or approved tolerance | Rule-dependent; timing tolerances/thresholds remain unresolved (`OQ-022`, `OQ-023`) | Automatically established by any date difference; an approved tolerance, cutoff, or SLA |
| **Symptom** | Observable fact in source records or reconciliation output | Directly observable (with source evidence) | Root cause, impact, or complete explanation |
| **Potential Cause** | Plausible explanation—possibly partially evidenced—not yet confirmed by sufficient evidence | Hypothesis / suspected cause | Confirmed root cause or fact |
| **Confirmed Root Cause** | Explanation supported by sufficient investigation evidence and an authorized review process | Confirmed through evidence and authorized process; authority unresolved | Assumed cause inferred from a symptom; automated classification |
| **Cause Status** | Conceptual state of causal explanation (confirmed, suspected/potential, unknown/undetermined, or not assessed) | Independent conceptual dimension | Discrepancy conclusion, implementation enum, or approved workflow |
| **Discrepancy Conclusion** | Conceptual state of whether a discrepancy is established (established, not established, or unresolved) | Independent conceptual dimension | Cause status, severity, or financial loss conclusion |
| **Verified Amount Variance** | Evidence-backed observed `EGP` amount difference under defined context | Observed financial measurement; not automatically loss or negative impact | Financial loss, error, fraud, or verified negative business impact |
| **Business Impact** | Consequence or risk; may be possible, estimated, or verified | Potential/estimated/verified as classified; measured values require evidence | Automatically a measured loss, verified negative impact, or invented monetary value |
| **Investigation Status** | Current state of human review, if recorded | Human-recorded state where defined; scope unresolved (`OQ-025`) | Mandatory workflow lifecycle, approval, or closure outcome |

**Relationship summary:** A symptom may lead to an exception for review; investigation may establish that the condition is explained (for example, a documented fee or legitimate timing lag) or that a discrepancy exists; a discrepancy may remain unexplained with a potential cause; a confirmed root cause and verified business impact require sufficient evidence and authorized review. A Timing Observation is not automatically a Timing Exception / Delay Breach. A Verified Amount Variance is not automatically financial loss or verified negative business impact. Cause Status and Discrepancy Conclusion are independent conceptual states. None of these steps is automatic.

---

## 7. Taxonomy Structure

This taxonomy organizes classification along six conceptual dimensions. These dimensions are **not** implementation-specific case fields, implementation enums, or a mandated data model; they are the conceptual dimensions a classification must be able to explain. Multiple dimensions may apply to one case, and one case may involve multiple observed conditions; the **primary classification** and **related observations** must remain distinguishable. In particular, **Cause Status** and **Discrepancy Conclusion** are independent dimensions and must not be collapsed into one another.

### A. Reconciliation Boundary

Classify the exception by the relevant boundary (`BR-001`, `ASM-014`):

1. **Orders ↔ Payments** — Stage 1 (`Orders`) compared with Stage 2 (`Payments`).
2. **Payments ↔ Gateway Settlements** — Stage 2 (`Payments`) compared with Stage 3 (`Gateway Settlements`).
3. **Gateway Settlements ↔ Bank Transactions** — Stage 3 (`Gateway Settlements`) compared with Stage 4 (`Bank Transactions`).

**Multi-boundary rule:** Do not force an exception into exactly one boundary if evidence shows it affects or is observed across multiple boundaries (for example, an order-to-capture difference with downstream settlement effects, or a cross-boundary data-quality issue). Preserve the relationship between observations and identify the primary boundary where appropriate without discarding related observations (`BR-001`, `BR-023`).

### B. Observable Condition

Classify **what was actually observed**, using categories understandable to Finance Operations:

- **Missing counterpart** — an expected record or relationship counterpart is not found in the compared stage/evidence.
- **Amount variance** — amounts differ between records, stages, or expected values.
- **Duplicate or repeated record** — more than one record appears to represent the same event, or repeated rows appear in exports.
- **Status or lifecycle inconsistency** — statuses, event types, or lifecycle ordering conflict with expected or compared states.
- **Timing observation or delayed counterpart** — dates/timestamps differ across stages, or a downstream counterpart is not observed within the compared period/evidence. A **Timing Observation** is recordable directly from available source evidence without an approved timing threshold; it becomes a **Timing Exception / Delay Breach** only when assessed against an established expected timing rule, cutoff, or approved tolerance and found to require investigation (`OQ-022`, `OQ-023`).
- **Incomplete or invalid source data** — required fields/records are unavailable, malformed, structurally invalid, or export coverage is incomplete.
- **Ambiguous candidate relationship** — two or more plausible candidate counterparts exist and available evidence does not disambiguate them.
- **Unsupported or unexplained settlement component** — a settlement gross-to-net difference, deduction, or adjustment is not supported by documented/evidenced components under declared rules.
- **Relationship/cardinality mismatch** — observed relationship composition (`1:1`, `1:N`, `N:1`) does not align with expected composition or is not accounted for in the comparison unit.
- **Unresolved source evidence** — available evidence is incomplete, contradictory, or insufficient to resolve the condition.

### C. Evidence State

Distinguish the state of evidence supporting a classification:

- **Evidence available and supportive** — source evidence exists and supports the classification/relationship under declared rules.
- **Evidence incomplete** — some required evidence is missing or partial.
- **Evidence unavailable** — required source fields/records are not provided by the source export or are explicitly unavailable.
- **Evidence contradictory** — available evidence conflicts across records/sources.
- **Evidence insufficient to disambiguate** — available evidence does not distinguish among multiple plausible candidates or establish the relationship.

**Missing evidence is not evidence of absence.** Unavailable or incomplete evidence must remain visible and must not be interpreted as proof that a record, payment, or deposit does not exist or that loss occurred (`BR-002`, `BR-014`, `BR-022`).

### D. Cause Status

Use conceptual **Cause Status** values, independent from **Discrepancy Conclusion**. These are classification states, not implementation enums or an approved workflow:

- **Confirmed Cause** — root cause supported by sufficient investigation evidence and an authorized review process (authority unresolved; `OQ-016`–`OQ-020`).
- **Suspected / Potential Cause** — plausible or partially evidenced explanation not yet confirmed by sufficient evidence and authorized review. An evidenced settlement component can support this classification without being a confirmed root cause; "suspected/potential" does not mean unsupported speculation.
- **Unknown / Undetermined Cause** — no cause established by available evidence.
- **Not Assessed** — no cause assessment has been performed, or cause assessment is not applicable because no discrepancy requiring cause classification is established.

Do not invent root causes when only a symptom is visible. Automated detection and proposed classification do not establish a confirmed cause.

### E. Discrepancy Conclusion

Use conceptual **Discrepancy Conclusion** values, independent from **Cause Status**. These are classification states, not implementation enums or an approved workflow:

- **Discrepancy Established** — an observed difference or inconsistency between records, stages, or expected values is established as not explained by documented or evidenced components under declared rules.
- **No Discrepancy Established** — the observed condition is explained under declared rules (for example, documented netting or supported timing), or no difference requiring discrepancy classification is established. This does not prove absence of error or loss beyond the declared scope.
- **Unresolved** — available evidence or unresolved scope/rules do not establish whether a discrepancy exists; the conclusion remains explicitly unresolved rather than forced into established or not established.

An observed difference is not automatically an established discrepancy; an established discrepancy does not establish its cause; an evidenced explanation may support **No Discrepancy Established** only under declared rules; an unknown root cause can coexist with an established discrepancy or an unresolved conclusion.

### F. Business Impact

Use conceptual impact classifications, kept separate from **Discrepancy Conclusion**, **Cause Status**, and **Verified Amount Variance**:

- **Potential financial exposure** — a possible financial consequence/risk not yet verified.
- **Verified financial impact** — a consequence or negative impact verified by sufficient evidence; only where evidence supports it, not automatically from an amount variance.
- **Operational investigation effort** — workload/effort consequence for Finance Operations or the Data Team.
- **Reporting or reconciliation reliability risk** — risk that outputs/reports could be misunderstood, incomplete, or relied upon unsupported.
- **No demonstrated impact** — no business impact demonstrated by available evidence (not the same as proof of no real-world impact).
- **Impact unknown** — impact cannot be determined from available evidence.

**Verified Amount Variance** is an observed, evidenced `EGP` difference between records, stages, or expected values under defined context—an observed financial measurement, not automatically a financial loss or verified negative business impact. Business impact requires evidence of a consequence or risk and appropriate context. Do not invent monetary impact, severity, or frequency values. Potential impact must not be reported as verified loss (`BR-022`; `OQ-007`, `OQ-013`).

---

## 8. Discrepancy Categories

> **Proposed domain taxonomy categories pending Project Owner review.** These categories are a conceptual starting set for Finance Operations and Data Team classification; they are not approved production classifications. Categories are intended to be as non-overlapping as practical, but some overlap is unavoidable because one observed case may involve multiple conditions (for example, a missing counterpart with a timing difference, or an amount variance with an unsupported deduction). Where overlap occurs, preserve the primary classification plus related observations rather than forcing a single label.

Sections 8.1–8.4 present proposed discrepancy-related categories; an observed condition does not by itself prove a discrepancy, loss, root cause, or impact. Section 8.5 separately presents **Documented Settlement Component / Variance Explanation Evidence**: documented settlement components are variance-explanation evidence, **not discrepancy categories**, and are not classified as discrepancies merely because they exist. A Timing Observation is not automatically a discrepancy or Timing Exception / Delay Breach.

### 8.1 Orders ↔ Payments

| Category | Observable Definition | Relevant Boundary | Example Symptom | Evidence Needed | What Must Not Be Assumed | Related BR / BP References |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Order without confirmed captured payment** | An eligible-in-scope Order exists with no confirmed captured payment linked under declared rules. | Orders ↔ Payments | An Order is present in OMS data with no linked successful Capture record. | Order status and eligibility context, payment attempt/authorization/capture records, available order reference links, and rule/version context. | That the Order is unpaid, cancelled, abandoned, or a loss; eligibility depends on unresolved `OQ-010`/`OQ-024` rules. | `BR-003`, `BR-014`; `BP-001`; `OQ-010`, `OQ-024` |
| **Captured amount differs from expected order amount** | Total captured `EGP` amount associated with an Order differs from the order total or other declared expected amount. | Orders ↔ Payments (possible downstream settlement effects) | Captured total below or above the OMS order total, including multiple or partial captures. | Order total and order-change/fulfillment evidence, all capture records linked to the Order, any documented adjustments, and available partial-capture context. | That the difference is an error, loss, unpaid order, duplicate-paid order, or explained by undocumented adjustments; partial-capture scope remains subject to `OQ-012`. | `BR-005`, `BR-014`, `BR-022`; `BP-017`, `BP-004`; `OQ-012` |
| **Multiple or potentially duplicate captures** | More than one successful Capture is recorded for an Order, or capture patterns raise a duplicate-capture review condition. | Orders ↔ Payments (effects into Payments ↔ Gateway Settlements) | Multiple distinct successful Capture records associated with one Order. | Capture identifiers/references where available, amounts, timestamps, settlement context where available, and full capture/attempt history. | That multiple captures are automatically duplicates, fraud, overpayment, or refundable errors; attempts are not captures; do not auto-refund or auto-assert fraud. | `BR-004`, `BR-005`, `BR-023`; `BP-004`, `BP-003`; `OQ-012`, `OQ-020` |
| **Authorization without capture** | An Authorization outcome exists without a corresponding Capture under declared rules. | Orders ↔ Payments | An authorization record is present for a payment attempt with no capture record. | Authorization and capture records/statuses, attempt history, timestamps, and order eligibility/sequence rules where declared. | That Authorization proves Capture or settlement; that an authorization-only attempt is captured money; that the attempt indicates loss or fraud. | `BR-003`; `BP-001`, `BP-003`; `ASM-008`, `OQ-024` |
| **Payment attempt/status inconsistency** | Payment attempt, authorization, capture, refund, or status labels conflict with each other or with expected source semantics under declared rules. | Orders ↔ Payments | A record labeled capture appears alongside attempt statuses that are contradictory, or source status labels do not map cleanly to expected events. | Source export status definitions, full attempt/authorization/capture/refund history, timestamps, and validation/rule context. | That status labels mean the same thing across sources or exports; exact source statuses and mappings remain source-dependent. | `BR-003`, `BR-015`; `BP-002`, `BP-003`; `ASM-008`, `OQ-003` |
| **Unclear order eligibility or lifecycle sequence** | The applicable order eligibility milestone or order-confirmation/capture sequence needed to evaluate the comparison is not established. | Orders ↔ Payments | An Order's commercial eligibility or capture timing cannot be determined because eligibility/sequence rules are unresolved. | Applicable declared rules (once approved), order lifecycle status/timestamps, and capture/authorization timing context. | That a specific eligibility milestone or capture sequence is approved; `OQ-010` and `OQ-024` remain unresolved and distinct. | `BR-001`, `BR-003`, `BR-023`; `BP-001`; `OQ-010`, `OQ-024` |

### 8.2 Payments ↔ Gateway Settlements

| Category | Observable Definition | Relevant Boundary | Example Symptom | Evidence Needed | What Must Not Be Assumed | Related BR / BP References |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Captured payment not found in expected settlement evidence** | A Capture exists but is not found in expected settlement-report evidence under declared rules. | Payments ↔ Gateway Settlements | A captured payment has no corresponding itemized entry or batch evidence in the available settlement export. | Capture record and timestamp, settlement report/batch contents, available gateway payout status, export coverage/period context, and declared expected-settlement rules. | That the capture is settled, lost, or a confirmed gateway error; export omission versus genuine delay cannot be concluded without evidence. | `BR-006`, `BR-014`, `BR-022`; `BP-005`; `OQ-011`, `OQ-014`, `OQ-019`, `OQ-022` |
| **Refund not traceable to its settlement deduction** | A represented Refund record or a settlement deduction cannot be reliably linked under declared rules. | Payments ↔ Gateway Settlements | A refund record has no traceable settlement deduction, or a refund deduction line lacks a clear refund/capture/order link. | Refund record identifier/amount/timing, original capture/order evidence, settlement report and deduction detail where provided, and batch context. | That the refund must be in the same batch as the capture; that partial refunds equal the full capture; that unlinked deductions may be assigned to an arbitrary capture or order. | `BR-002`, `BR-007`, `BR-014`; `BP-006`; `OQ-012`, `OQ-020` |
| **Unexplained gross-to-net variance** | Gross Amount and Net Payout differ and the difference is not accounted for by documented/evidenced components under declared rules. | Payments ↔ Gateway Settlements | A settlement batch shows Net Payout below Gross Amount with a residual not explained by available report components. | Settlement-report summary/component detail, gross captured total, documented refunds/fees/adjustments where included, and declared rule/version context. | That the residual is an error, loss, missing cash, or undocumented fee; do not invent components or adjust amounts. | `BR-008`, `BR-022`; `BP-007`; `OQ-012`, `OQ-014`; `CN-08` |
| **Unsupported settlement adjustment** | A settlement batch includes a deduction/addition presented as an adjustment without adequate documentation/evidence under declared rules. | Payments ↔ Gateway Settlements | A batch includes an adjustment-like amount with no documented type/evidence, or a possible adjustment type not confirmed in scope. | Settlement report detail, source evidence documenting the adjustment, approved adjustment scope/rules, and batch context. | That the adjustment is valid, a fee, an error, or within initial scope; possible adjustment examples are not confirmed in-scope types (`OQ-012`, `OQ-014`). | `BR-008`, `BR-022`; `BP-007`; `OQ-012`, `OQ-014`, `CN-08` |
| **Settlement batch composition inconsistency** | Settlement batch summary, constituent items, or expected batching composition do not align under available evidence and declared rules. | Payments ↔ Gateway Settlements | Batch totals do not reconcile with available constituent evidence, or expected capture/refund membership cannot be confirmed. | Batch summary, constituent settlement lines where provided, captures/refunds evidence, batch identifiers/references, and rule context. | That missing/inconsistent items are missing money or errors; line-level detail may not exist in the export; do not invent missing lines. | `BR-006`, `BR-007`, `BR-008`, `BR-017`, `BR-023`; `BP-005`, `BP-006`, `BP-007` |
| **Settlement line detail unavailable** | Expected itemized settlement line detail is not present or explicitly available in the source export. | Payments ↔ Gateway Settlements | Settlement export provides batch summaries only, with no line-level detail for constituent captures/refunds. | Source export structure/documentation, available summary evidence, batch membership evidence where present, and explicit unavailable-field markers. | That line detail exists, must be invented, or proves a discrepancy or loss; a missing field is not evidence of absence. | `BR-002`, `BR-006`, `BR-008`, `BR-017`, `BR-022`; `BP-005`, `BP-007` |

### 8.3 Gateway Settlements ↔ Bank Transactions

| Category | Observable Definition | Relevant Boundary | Example Symptom | Evidence Needed | What Must Not Be Assumed | Related BR / BP References |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Settlement payout without confirmed bank credit** | A finalized settlement payout lacks a confirmed corresponding Bank Credit under available evidence and declared rules. | Gateway Settlements ↔ Bank Transactions | A Settlement Batch Net Payout has no linked/confirmed bank statement credit. | Settlement batch net payout/date/reference context, bank statement evidence for the account/period, available transfer references, and completeness/export coverage context. | That the payout was not received, that funds are lost, or that a bank/gateway failure occurred; a missing bank record is not proof of loss. | `BR-009`, `BR-014`, `BR-022`; `BP-008`, `BP-010`; `OQ-019`, `OQ-022`, `OQ-023` |
| **Bank credit without traceable settlement batch** | A Bank Credit exists but cannot be reliably linked to a settlement batch under available evidence and declared rules. | Gateway Settlements ↔ Bank Transactions | A bank statement credit has no traceable settlement batch match, or its reference does not identify a batch. | Bank transaction evidence (amount, dates, account context, reference/narrative where available), settlement batch/net payout evidence, and declared matching rules. | That the credit is an error, duplicate, or unexplained gain; do not force a link or treat bank references as universally reliable. | `BR-002`, `BR-009`, `BR-014`; `BP-008`, `BP-009`; `OQ-004`, `OQ-011` |
| **Bank amount differs from expected net payout** | A Bank Credit amount differs from the expected Net Payout of the related settlement batch(es) under available evidence. | Gateway Settlements ↔ Bank Transactions | Bank Credit `EGP` amount does not equal one settlement batch net payout. | Settlement net payout(s), bank credit amount/date/reference/account context, documented bank charges or other evidence where available, and relationship composition context. | That the difference is a loss, bank error, or gateway error; differences may relate to split/grouped mappings or documented charges, but no cause is assumed without evidence. | `BR-009`, `BR-010`, `BR-022`; `BP-009`; `OQ-004`, `OQ-011` |
| **Split or grouped payout relationship unresolved** | A settlement-to-bank relationship may be split (`1:N`) or grouped (`N:1`), but available evidence does not resolve the specific composition under declared rules. | Gateway Settlements ↔ Bank Transactions | One payout does not match one bank credit on a one-to-one basis and candidate mapping composition cannot be confirmed. | Settlement batch net payouts, candidate bank credits, evidence supporting composition, available references, and declared comparison-unit/mapping rules. | That strict `1:1` mapping is required; that a split/grouped combination is confirmed without sufficient evidence, or that candidate components may be arbitrarily selected. Detailed baseline permits `1:1`, `1:N`, and `N:1`. | `BR-010`, `BR-013`, `BR-023`; `BP-009`; `OQ-004`, `OQ-011`, `OQ-022` |
| **Timing Observation — Settlement Date and Bank Posting Date** | Settlement Date and Bank Posting Date/timing differ for a related or potentially related payout and credit. This is directly recordable as a **Timing Observation** from available source evidence without an approved timing threshold. It becomes a **Timing Exception / Delay Breach** only when evaluated under an established expected timing rule, cutoff, or approved tolerance and found to require investigation; whether a delay constitutes a breach remains unresolved (`OQ-022`, `OQ-023`). | Gateway Settlements ↔ Bank Transactions | A Bank Credit posts later than the Settlement Date across clearing/bank cutoffs or weekends/holidays. | Relevant stage timestamps, source records, bank holiday/cutoff context where available, and any established timing/cutoff rules or provisional expectations. | That the dates must be equal, that a Timing Observation proves missing money or a Timing Exception / Delay Breach, or that a timing tolerance, cutoff, or SLA is approved (`OQ-022`, `OQ-023`). | `BR-011`, `BR-012`; `BP-010`; `OQ-014`, `OQ-022`, `OQ-023` |
| **Incomplete or ambiguous bank reference** | Bank reference or narrative is truncated, altered, missing, or ambiguous, preventing reliable identification under available evidence. | Gateway Settlements ↔ Bank Transactions | A bank statement credit has a generic narrative or truncated reference that does not match a batch ID. | Available bank reference/narrative, amount, dates, account context, settlement details, and any corroborating evidence. | That the bank narrative must contain the settlement batch ID; that a missing/truncated reference can be fabricated or treated as proof of no relationship or loss. | `BR-002`, `BR-009`, `BR-013`; `BP-008`; `ASM-013` |

### 8.4 Cross-Boundary / Data Quality

| Category | Observable Definition | Relevant Boundary | Example Symptom | Evidence Needed | What Must Not Be Assumed | Related BR / BP References |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Duplicate source records** | Repeated rows or records appear in source exports or across overlapping extracts in a manner that may be technical duplication rather than duplicate financial events. | Cross-boundary / Data preparation | Identical rows appear in repeated/overlapping export files or duplicate row counts appear in export validation. | Export filenames/snapshots, row identifiers/timestamps, validation/deduplication context, and comparison with financial capture/event evidence. | That repeated source rows are duplicate financial captures or payments; technical duplicate export records must remain distinguishable from financial duplicate events. | `BR-015`, `BR-018`; `BP-011`; `ASM-011` |
| **Incomplete source export** | Source file/snapshot omits expected records/period coverage or fails to provide declared inputs. | Cross-boundary / Data preparation | Missing period slice, absent file, truncated export, or explicit completeness gap in submitted inputs. | Input manifest/snapshot context, file/record counts, validation/completeness-check results, and available source references. | That missing source records mean missing money, absence of transactions, or a confirmed financial discrepancy; completeness sign-off authority remains unresolved (`OQ-021`). | `BR-015`, `BR-016`, `BR-022`; `BP-011`, `BP-014`; `OQ-021`, `OQ-023` |
| **Invalid or inconsistent source fields** | Parseable records contain missing required fields, invalid formats, invalid statuses, or inconsistent values under declared validation rules. | Cross-boundary / Data preparation | Unparseable timestamps, invalid `EGP` numeric format, blank required references, or inconsistent status representations. | Source record and field context, validation rule/version results, and available source/reference evidence. | That invalid/inconsistent fields establish financial error, missing payment, or source-system root cause; technical validation failures remain distinct from financial exception outcomes. | `BR-015`, `BR-017`; `BP-012`; `OQ-003`, `OQ-017` |
| **Conflicting evidence across sources** | Available source records or fields disagree in a way relevant to a relationship or condition. | Cross-boundary | Order/payment status, amount, or reference evidence conflicts between source exports. | All conflicting source evidence, source context, relevant timestamps, and any clarifying documentation or authorized follow-up evidence. | That one conflicting source is automatically correct or that the conflict proves loss/error; preserve both sides and unresolved status. | `BR-002`, `BR-015`, `BR-017`, `BR-022`; `BP-012` |

**Operational / run-level condition outside discrepancy categories:** **Reprocessing inconsistency**—identical inputs and rules producing added, dropped, changed, or regrouped outcomes across runs—is classified separately as a **Run-Level Processing / Repeatability Exception** in Section 9.2. It is not automatically a financial discrepancy, a source-data discrepancy, or a boundary-level reconciliation disposition; its relationship to `BR-018` and the guardrail that repeatability does not prove correctness are preserved.

### 8.5 Documented Settlement Components / Variance Explanation Evidence (Not Discrepancy Categories)

**Documented Settlement Components are variance-explanation evidence, not discrepancy categories.** Documented fees, refunds, and adjustments are **not classified as discrepancies merely because they exist**. They are recorded here separately from discrepancy categories so their explanatory role and evidentiary requirements remain distinct from an unexplained discrepancy. Any residual not explained by documented components remains separately classifiable as a discrepancy under Section 8.2 (**Unexplained gross-to-net variance**) and must remain separately visible and unexplained.

| Variance-Explanation Evidence | Observable Definition | Relevant Boundary | Example Symptom | Evidence Needed | What Must Not Be Assumed | Related BR / BP References |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Documented Settlement Component / Variance Explanation Evidence** | A documented settlement-report component (for example, a Gateway Fee or Refund Deduction) is present and supported by source evidence. It is **variance-explanation evidence, not a discrepancy category and not by itself a discrepancy**. Its amount must be evaluated against the gross-to-net difference; if it fully explains the difference under declared rules, no unexplained discrepancy remains. Any residual must remain separately visible and unexplained. A documented component cannot explain unrelated differences. Scope remains subject to `OQ-012` and `OQ-014`. | Payments ↔ Gateway Settlements | Settlement report identifies a documented Gateway Fee or Refund Deduction corresponding to part or all of the difference between Gross Amount and Net Payout. | Settlement-report breakdown showing the documented component and net payout, source evidence supporting the component, amount reconciliation against the gross-to-net difference, and approved rule/scope context. | That the component is a discrepancy, that it automatically explains the full difference or unrelated differences, that fee rates/types or adjustment scope are approved or universal, or that any unexplained remainder is also a fee/refund. | `BR-007`, `BR-008`; `BP-006`, `BP-007`; `OQ-012`, `OQ-014`, `CN-08` |

---

## 9. Exception Categories

### 9.1 Boundary Dispositions vs. Investigation Cases

**Requirement-derived (from `BR-001`; not a new independent Project Decision):** `BR-001` establishes three **boundary-level reconciliation dispositions** for every eligible Comparison Unit at a declared adjacent boundary:

- **Confirmed Match**
- **Unmatched / Exception**
- **Ambiguous Candidate**

These dispositions remain unchanged. The **exception categories** below are conceptual **investigation/classification lenses** for cases surfaced for human review; they do **not** replace, rename, or redefine the `BR-001` dispositions. **Confirmed Match is not an exception category.** An Ambiguous Candidate remains a distinct boundary disposition even when it is also held for human review or investigation, and an Unmatched / Exception disposition can be associated with different exception categories depending on the observed condition and evidence.

One case may involve more than one observed condition. Preserve the **primary classification** and list **related observations** separately; do not collapse multiple conditions into an invented compound cause. This document does not create an implementation-specific case-management model. Run-level processing/repeatability exceptions (Section 9.2) are operational conditions outside the three boundary dispositions. A Timing Observation is not automatically a Timing Exception / Delay Breach.

### 9.2 Proposed Exception Categories

> **Proposed domain taxonomy categories pending Project Owner review.**

| Exception Category | What It Represents | Relationship to `BR-001` Dispositions | Classification Notes and Guardrails | Related References |
| :--- | :--- | :--- | :--- | :--- |
| **Unmatched exception** | A comparison unit lacks a confirmed supported counterpart and is not treated as ambiguous under declared candidate criteria; surfaced with a reason category or explicit unresolved marker. | Corresponds to **Unmatched / Exception** boundary disposition when the unit is neither Confirmed Match nor Ambiguous Candidate. | Does not automatically establish missing money, fraud, failed payment, gateway error, bank processing failure, or confirmed root cause; remains open for human investigation. | `BR-014`; `BP-001`, `BP-005`, `BP-008`, `BP-010`, `BP-014`, `BP-017` |
| **Ambiguous candidate exception** | Two or more plausible candidates remain under declared candidate criteria and available evidence does not disambiguate them; candidate set and supporting evidence are preserved for human review. | Corresponds to **Ambiguous Candidate** boundary disposition. | Never a Confirmed Match; never arbitrarily selected; counts toward boundary coverage, not confirmed match counts; does not prove loss or error. Exact ambiguity criteria remain unresolved (`OQ-004`). | `BR-013`, `BR-001`; `BP-002`, `BP-013` |
| **Data-quality exception** | A technical input/export or validation condition (duplicate export rows, incomplete export, malformed/inconsistent fields) is surfaced that may affect reconciliation inputs or outcomes. | May underlie an **Unmatched / Exception** or **Ambiguous Candidate** disposition, or be reported outside a financial boundary disposition as a validation/completeness condition. | Technical validation/export issues must remain distinct from financial exception outcomes; may route to the Data Team within documented responsibilities (`ASM-011`, `BR-021`); do not label as financial discrepancy or loss without evidence. | `BR-015`, `BR-016`, `BR-018`, `BR-021`; `BP-011`, `BP-012` |
| **Timing Exception / Delay Breach** | A condition requiring investigation under an established expected timing rule, cutoff, or approved tolerance—for example, a delayed counterpart or timing difference that exceeds an expected timing expectation. A Timing Observation recordable from source evidence is not automatically a Timing Exception / Delay Breach. | May be associated with an **Unmatched / Exception** or **Ambiguous Candidate** boundary disposition where a counterpart is not confirmable; a Timing Observation may be recorded in evidence without an exception category. Does not replace the boundary dispositions. | Whether a delay constitutes a breach remains unresolved under `OQ-022` and `OQ-023`; no timing tolerance, cutoff, or SLA is invented here; equal calendar dates are not required; a timing difference is not proof of missing money. | `BR-011`, `BR-012`; `BP-005`, `BP-010`, `BP-014` |
| **Financial variance exception** | An unexplained or unresolved difference in amounts (order-to-capture, gross-to-net residual, expected net payout versus bank credit) is surfaced for review. | May correspond to **Unmatched / Exception** or be associated with a comparison unit whose amount relationship is not confirmed; must respect boundary comparison-unit definitions. | Does not automatically prove error, loss, or fraud; documented fees/refunds/adjustments may explain variance only within approved scope and with evidence; residuals remain unexplained (`OQ-012`, `OQ-014`). | `BR-005`, `BR-008`, `BR-010`, `BR-022`; `BP-007`, `BP-009`, `BP-017` |
| **Evidence insufficiency exception** | Required source fields/records/relationships are incomplete, unavailable, or contradictory, leaving the condition unresolved. | May accompany **Unmatched / Exception** or **Ambiguous Candidate**; where evidence does not confirm a counterpart and no ambiguity under candidate criteria applies, the outcome remains Unmatched / Exception with an explicit unresolved marker. | Missing evidence is not evidence of absence; packet completeness is not evidence sufficiency; preserve unavailable fields and unresolved status rather than forcing a conclusion. | `BR-002`, `BR-014`, `BR-017`, `BR-022`; `BP-008`, `BP-012`, `BP-016` |
| **Unresolved investigation case** | A case has been surfaced and remains under human review or unresolved after available classification, without a confirmed discrepancy conclusion, cause, or impact. | Cross-cutting investigation state; not a replacement for a boundary disposition. The underlying unit retains its recorded outcome (Unmatched / Exception or Ambiguous Candidate, as applicable). | Does not imply an approved closure/approval workflow or mandatory investigation status lifecycle (`OQ-016`–`OQ-020`, `OQ-025`); must not assert a root cause or impact without sufficient evidence. | `BR-014`, `BR-017`, `BR-019`, `BR-022`; `BP-015`, `BP-016` |
| **Run-Level Processing / Repeatability Exception** | A controlled re-execution on identical input snapshot and rule/configuration version produces added, dropped, changed, or regrouped outcomes under the declared stable outcome identity. | Operational/run-level exception; **not** a boundary-level reconciliation disposition and does not replace Confirmed Match, Unmatched / Exception, or Ambiguous Candidate for eligible comparison units. Underlying unit dispositions remain as recorded and differing outcomes are surfaced rather than hidden. | Not automatically a financial or source-data discrepancy; preserve run history and report added/dropped/changed/regrouped outputs visibly; repeatability or consistency does not prove correctness (`BR-018`, `BR-022`). | `BR-018`, `BR-022`; `BP-014`, `BP-015`, `BP-016`; `OQ-023`, `OQ-025` |

---

## 10. Severity and Business Impact Considerations

### 10.1 Conceptual Impact Dimensions

`[General Domain Principle]` Impact evaluation is contextual and evidence-dependent. This taxonomy recognizes conceptual dimensions without assigning numerical thresholds or approved severity levels:

- **Financial magnitude:** The size of an observed or potential `EGP` difference or exposure, where evidenced. Magnitude alone does not establish loss or severity.
- **Operational urgency:** Whether the condition affects current review, cash visibility, or downstream operations; no SLA or deadline is defined here.
- **Evidence confidence:** Whether relevant evidence is available, complete, contradictory, or insufficient; confidence is qualitative and must not be converted into an unbounded or invented score.
- **Potential business risk:** Possible consequence or risk (for example, delayed visibility, reporting reliability, customer/financial exposure) without claiming verified loss.
- **Time sensitivity:** Whether the condition relates to period boundaries, clearing cycles, or investigation timing; no threshold is implied.
- **Scope or number of affected records:** Whether the condition is isolated or affects many records/units; counts must be evidence-grounded and respect comparison-unit definitions (`BR-023`).

These dimensions may be described qualitatively in a classification so Finance Operations understands context. They do not constitute an approved severity model, and they must not be converted into a numeric score or policy level without Project Owner approval (`OQ-007`, `OQ-013`).

### 10.2 What Severity and Impact Must Not Assume

- **A high-value difference is not automatically confirmed loss.** Amount differences may reflect documented fees, refunds, partial captures, timing, or data issues, or remain unexplained pending evidence.
- **A verified amount variance is not automatically a verified financial loss or negative business impact.** An evidenced `EGP` amount difference is an observed financial measurement; financial impact requires evidence of a consequence or risk and appropriate context.
- **A low-value difference is not necessarily harmless.** Small differences may affect reporting reliability, evidence integrity, reconciliation coverage, or signal systematic conditions; no materiality threshold is approved.
- **An ambiguous case is not necessarily more severe than an unmatched case.** Disposition type is not an impact classification; an unresolved ambiguous case may reflect conservative restraint without financial loss, while an unmatched case may or may not involve financial exposure.
- **Severity cannot be inferred solely from match outcome.** Confirmed Match, Unmatched / Exception, and Ambiguous Candidate are boundary dispositions, not severity levels.
- **Business impact requires evidence and context.** Potential/possible impact must not be reported as verified loss or measured financial impact (`BR-022`, `CN-09`).

### 10.3 Explicitly Deferred Severity Policy

This document does not introduce numeric severity scores, `P0/P1/P2` or `Critical/High/Medium/Low` classifications as approved policy, monetary thresholds, SLA or escalation deadlines, automatic closure rules, or financial write-off rules. Severity model, thresholds, priority levels, and impact evaluation procedures remain subject to Project Owner decisions and relevant unresolved Open Questions, including `OQ-007`, `OQ-013`, `OQ-016`, `OQ-019`, and `OQ-022`.

---

## 11. Evidence and Investigation Requirements

### 11.1 Conceptual Evidence to Preserve for Each Classified Case

**Requirement-derived (from `BR-002`, `BR-017`, `BR-022`; not a new independent Project Decision):** Every classified case must remain traceable to source evidence and reconciliation context. Consistent with Evidence Packet requirements in `BR-017` and the working drafts, preserve conceptually:

- **Relevant source records and references where available:** the Order, Payment-related, Settlement, and/or Bank source record(s) relied on, with available identifiers/references; unavailable references explicitly marked with their source reference (`BR-002`).
- **Reconciliation boundary and comparison unit:** the declared adjacent boundary and comparison unit/relationship composition evaluated (`BR-001`, `BR-023`).
- **Observed condition and affected amounts:** the factual symptom(s) and relevant `EGP` amount(s), kept distinct from potential causes and impact (`BR-005`, `BR-008`, `BR-017`).
- **Relevant source timestamps and dates:** relevant stage timestamps/dates tracked separately (for example Order Created At, Payment Captured At, Settlement Date, Bank Posting Date, Data Ingestion Time; distinct bank-provided Value Date if present). They must not be collapsed into one date (`BR-011`).
- **Supporting and contradictory evidence:** both sides of conflicting evidence and the evidence supporting the classification (`BR-002`, `BR-017`).
- **Missing or unavailable fields:** explicit unavailable-field markers; missing evidence must remain visible (`BR-002`, `BR-017`).
- **Candidate relationships where ambiguous:** preserved candidate set and supporting evidence for each candidate (`BR-013`).
- **Potential cause versus confirmed root cause:** clear status labels distinguishing hypotheses/suspected causes from causes confirmed under authorized review (`BR-013`, `BR-022`).
- **Potential versus verified business impact:** distinguish potential/estimated impact from verified evidence; do not present potential impact as loss (`BR-022`, `CN-09`).
- **Reconciliation run and rule/configuration context:** declared input snapshot/period, rule/configuration version, and run context (`BR-018`).

### 11.2 Key Distinctions in Investigation and Evidence

**Requirement- and baseline-derived (from `BR-002`, `BR-013`, `BR-017`, `BR-019`, `BR-020`, `BR-022`; not a new independent Project Decision):** The following boundaries must remain distinct:

- **Classification from investigation:** Proposed taxonomy classification organizes observable conditions and evidence state; human investigation by Finance Operations evaluates and explains cases. Classification does not replace investigation or assert conclusions.
- **Investigation from approval:** Investigation is human review and assessment; formal approval/closure authority for discrepancies, source changes, delayed payouts, refunds/chargebacks, and data-completeness sign-off remains unresolved (`OQ-016`–`OQ-021`). Automated detection or classification is not human approval or closure.
- **Evidence packet completeness from evidence sufficiency:** Complete packets contain required elements or explicit unavailable markers, but packet completeness does not prove that available evidence is sufficient to confirm a match, discrepancy, cause, or impact (`BR-017`, `BR-022`).
- **Automated detection from human-confirmed root cause:** MIZAN may surface conditions and proposed classifications with evidence; a confirmed root cause requires sufficient investigation evidence and an authorized review process whose ownership is not defined here.

### 11.3 Role Boundaries

**Baseline- and requirement-derived (from `PD-03`, `PD-04`, `ASM-010`, `ASM-011`, `BR-021`; not a new independent Project Decision):** **Finance Operations** performs business/financial review and initial investigation (`PD-03`, `ASM-010`), and the **Data Team** owns technical input preparation, validation, run execution/support, and technical pipeline troubleshooting (`PD-04`, `ASM-011`) within documented responsibilities (`BR-021`). Suspected technical data/export issues and financial/business exceptions must remain distinguishable and routable accordingly. Disagreement ownership, closure authority, escalation deadlines, investigation UI, and retained investigation notes/status scope remain unresolved (`OQ-006`, `OQ-016`–`OQ-020`, `OQ-025`); no approval procedure or closure workflow is invented here.

---

## 12. Classification Examples and Scenarios

`[Assumption]` The scenarios below are **designed synthetic case examples** (`ASM-002`) illustrating how the proposed taxonomy may be applied. They are not verified Northstar Commerce incidents, established real-world operating behavior, or statements of financial impact or severity. Each scenario describes only an observable symptom; proposed classification does not assert a root cause.

| Scenario | Observed Symptom | Proposed Classification | Evidence Needed | Cause Status | Discrepancy Conclusion | What Must Not Be Assumed |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. Order exists but no captured payment is found** | An Order record exists and no successful Capture record is linked under available evidence. | Discrepancy category: **Order without confirmed captured payment**; boundary **Orders ↔ Payments**; exception lens: **Unmatched exception** (subject to eligibility rules). | Order status/eligibility context, attempt/authorization/capture history, available order references, and declared eligibility/sequence rules. | **Unknown / Undetermined Cause** — eligibility and capture state may depend on unresolved `OQ-010`/`OQ-024` rules; no cause established. | **Unresolved** — eligibility and whether a discrepancy exists cannot be established without declared rules and evidence. | That the Order is unpaid, abandoned, cancelled, or a loss; that an attempt or authorization is a capture; that the order is eligible without rules. |
| **2. Multiple failed attempts followed by a successful capture** | One Order has several failed/declined/retried attempts and one successful Capture; no other successful capture observed. | Classification note: **Payment attempt/status distinction — no duplicate capture established**; boundary **Orders ↔ Payments**. | Full attempt/authorization/capture history with available statuses, timestamps, and order link evidence. | **Not Assessed** — no duplicate-capture discrepancy requiring cause assessment is established for the stated question under available evidence. | **No Discrepancy Established** for the duplicate-capture question, subject to declared rules; final status known from records. | That multiple attempts mean duplicate captures, fraud, or captured money for failed attempts. |
| **3. Captured amount differs from order value** | Total captured `EGP` amount differs from the OMS order total or expected amount. | Discrepancy category: **Captured amount differs from expected order amount**; boundary **Orders ↔ Payments**; exception lens: **Financial variance exception** (or unresolved if evidence insufficient). | Order total, all capture records/amounts, documented partial-fulfillment/order-change/adjustment evidence, and declared scope rules. | **Suspected / Potential Cause** — partial capture or a documented adjustment only if supported by declared scope and evidence; otherwise no cause established. | **Unresolved** — difference observed; whether it is an unexplained discrepancy depends on the declared expected amount, scope, and supporting evidence. | That difference means error, loss, unpaid order, duplicate-paid order, or that partial-capture scope is approved (`OQ-012`). |
| **4. Capture is absent from an expected settlement batch** | A Capture record exists; no corresponding settlement-batch membership evidence is found in available settlement data. | Discrepancy category: **Captured payment not found in expected settlement evidence**; boundary **Payments ↔ Gateway Settlements**; exception lens: **Unmatched exception**; a **Timing Exception / Delay Breach** applies only under an established expected timing rule, cutoff, or approved tolerance (`OQ-022`, `OQ-023`). | Capture record/timestamp, settlement exports/batch contents, export coverage/period context, available gateway status, and declared expected-settlement/timing rules. | **Suspected / Potential Cause** — export omission or settlement delay are unconfirmed possibilities; no confirmed root cause. | **Unresolved** — absence from expected settlement evidence does not establish a discrepancy or loss without declared rules and evidence. | That the payment is settled, lost, or a confirmed gateway error; that missing export data proves absence. |
| **5. Gross amount differs from net payout with a documented fee component** | Settlement batch Gross Amount and Net Payout differ; settlement report includes a documented Gateway Fee component. | **Documented Settlement Component / Variance Explanation Evidence** (Gateway Fee) — **not a discrepancy category and not automatically a discrepancy** (Section 8.5); boundary **Payments ↔ Gateway Settlements**; variance explanation remains subject to declared rules and amount reconciliation. | Settlement-report breakdown showing documented fee and net payout, supporting fee evidence, amount reconciliation against the gross-to-net difference, and approved fee/scope context. | **Suspected / Potential Cause** — the Gateway Fee component is explicitly evidenced in the settlement report (not merely speculative), but a confirmed root cause requires amount reconciliation within approved scope, sufficient evidence, and authorized review; authority unresolved. | **Unresolved** — whether the evidenced fee fully explains the gross-to-net variance remains subject to amount reconciliation, approved scope, and sufficient evidence; if it fully explains under declared rules, **No Discrepancy Established**; any residual remains separately unexplained and separately classifiable as a discrepancy under Section 8.2. | That the fee component itself is a discrepancy, that it is valid under approved policy, that fee rates/types/VAT are known, that the entire difference is explained if residual remains, or that any residual is another fee. |
| **6. Gross-to-net residual has no documented explanation** | Gross Amount and Net Payout differ; available settlement report does not document components fully explaining the difference. | Discrepancy category: **Unexplained gross-to-net variance**; boundary **Payments ↔ Gateway Settlements**; exception lens: **Financial variance exception** / **Unsupported or unexplained settlement component**. | Settlement-report detail, gross captured total, documented refunds/fees/adjustments, and rule/version context. | **Unknown / Undetermined Cause** — no cause established. | **Discrepancy Established** — unexplained gross-to-net residual under declared rules; not automatically an error, loss, or missing cash. | That the residual is a fee, adjustment, error, loss, or missing cash; that undocumented components may be inferred or amounts adjusted. |
| **7. Refund appears in a later settlement batch** | A Refund record exists for an earlier capture; a corresponding refund deduction appears in a settlement batch later than capture. | Observation/classification: **Refund traceability condition — later-batch Refund Deduction**; boundary **Payments ↔ Gateway Settlements**; if linking evidence is sufficient, **Documented Settlement Component / Variance Explanation Evidence** (Refund Deduction; variance-explanation evidence, Section 8.5, not a discrepancy category); if not, **Refund not traceable to its settlement deduction**. | Refund record/ID, original capture/order evidence, later-batch deduction line/detail where provided, amounts/timing, and batch context. | **Unknown / Undetermined Cause** — later-batch timing itself is not a discrepancy if evidence explains it; unlinked condition cause unknown. | **Unresolved** — depends on linking evidence and approved refund scope; if evidenced explanation suffices, **No Discrepancy Established** for timing; otherwise remains unresolved or unexplained. | That refund must appear in the original batch, that partial refund equals full capture, that an unlinked deduction can be assigned arbitrarily, or that refund explains unrelated residual. |
| **8. Settlement payout has no traceable bank credit** | A finalized Settlement Batch Net Payout is recorded; no corresponding Bank Credit is found in available bank evidence. | Discrepancy category: **Settlement payout without confirmed bank credit**; boundary **Gateway Settlements ↔ Bank Transactions**; exception lens: **Unmatched exception** (or evidence-insufficiency if indicated); **Timing Exception / Delay Breach** only under an established timing rule/cutoff/tolerance. | Settlement net payout/date/reference, bank statement evidence for account/period, available transfer references, export coverage context, and declared timing rules. | **Unknown / Undetermined Cause** — delay, missing bank record, or export gap are not concluded without evidence. | **Unresolved** — missing counterpart observed, not automatically a discrepancy or loss. | That the payout was not received, that money is lost, or that a bank/gateway failure is confirmed; settlement is not bank receipt. |
| **9. Bank credit cannot be linked to a settlement batch** | A Bank Credit appears on the statement with no reliably identified settlement batch link under available evidence. | Discrepancy category: **Bank credit without traceable settlement batch** (or **Incomplete or ambiguous bank reference**); boundary **Gateway Settlements ↔ Bank Transactions**; exception lens: **Unmatched exception** or **Ambiguous candidate exception** as applicable. | Bank transaction amount/dates/reference/account context, settlement batch/net payout evidence, candidate batch evidence, and declared matching rules. | **Unknown / Undetermined Cause** — link absence is not proof of root cause. | **Unresolved** — cannot conclude a discrepancy, gain, or loss from link absence alone. | That the credit is an error, duplicate, or gain; that a bank narrative uniquely identifies a batch; that an arbitrary batch link is valid. |
| **10. One settlement batch is split across multiple bank credits** | One Settlement Batch Net Payout corresponds in total amount to multiple Bank Credits (or candidate credits), while no single credit equals the payout. | Observation/classification: **Relationship/cardinality condition — split (`1:N`) payout candidate**; boundary **Gateway Settlements ↔ Bank Transactions**; if confirmed under rules, Match Group composition; if unconfirmed, **Split or grouped payout relationship unresolved** and Ambiguous Candidate where candidate criteria apply. | Settlement net payout, candidate bank credits/amounts/dates/references, evidence supporting composition, and declared comparison-unit/mapping rules. | **Unknown / Undetermined Cause** until composition is confirmed; split is a possible relationship pattern, not a discrepancy by itself. | **Unresolved** — if composition is confirmed under declared rules, **No Discrepancy Established** for the relationship; otherwise unresolved. | That `1:1` is required, that split mapping is confirmed without evidence, that candidate credits may be chosen arbitrarily, or that the payout is missing. |
| **11. Multiple settlement batches are grouped into one bank credit** | One Bank Credit corresponds in amount to multiple Settlement Batch Net Payouts (or candidate batches), while no single batch equals the credit. | Observation/classification: **Relationship/cardinality condition — grouped (`N:1`) payout candidate**; boundary **Gateway Settlements ↔ Bank Transactions**; if confirmed, Match Group composition; if unconfirmed, **Split or grouped payout relationship unresolved** and Ambiguous Candidate where applicable. | Settlement net payouts for candidate batches, bank credit evidence, supporting composition evidence, and declared rules. | **Unknown / Undetermined Cause** until composition is confirmed; grouping is a documented possible relationship pattern, not automatically a discrepancy. | **Unresolved** — if composition is confirmed under declared rules, **No Discrepancy Established** for the relationship; otherwise unresolved. | That one credit must correspond to one batch, that grouping is confirmed by amount alone, or that unconfirmed relationships prove loss or error. |
| **12. Settlement and bank posting dates differ** | Settlement Date precedes Bank Posting Date (or vice versa) for a related or potentially related payout/credit. | **Timing Observation — Settlement Date and Bank Posting Date difference**; boundary **Gateway Settlements ↔ Bank Transactions**; **Timing Exception / Delay Breach** only if evaluated under an established expected timing rule, cutoff, or approved tolerance and found to require investigation (`OQ-022`, `OQ-023`). | Stage dates/timestamps, source records, bank holiday/cutoff context where available, and any established timing/cutoff rules or provisional expectations. | **Suspected / Potential Cause** — normal clearing/posting lag is a potential explanation, not confirmed without declared timing rules and evidence; no timing policy assumed. | **Unresolved** — a Timing Observation is not automatically a discrepancy or breach; whether a delay constitutes a breach remains unresolved under `OQ-022` and `OQ-023`. | That dates must be equal, that the lag is missing money or a confirmed Timing Exception / Delay Breach, or that an approved tolerance/threshold/cutoff exists (`OQ-022`, `OQ-023`). |
| **13. Bank reference is truncated or unavailable** | A Bank Credit's reference/narrative is truncated, missing, generic, or does not align with a settlement batch ID textually. | Discrepancy/evidence category: **Incomplete or ambiguous bank reference**; boundary **Gateway Settlements ↔ Bank Transactions**; exception lens: **Evidence insufficiency exception** or **Ambiguous candidate exception** where candidates remain. | Available bank reference/narrative, amount, dates, account context, settlement details, and any corroborating evidence. | **Unknown / Undetermined Cause** — missing/truncated reference is an evidence condition, not a confirmed financial cause. | **Unresolved** — evidence condition does not establish a financial discrepancy or loss. | That a bank narrative must contain the batch ID, that the missing reference may be fabricated, or that the credit is unexplained loss or unrelated. |
| **14. Duplicate source rows appear in repeated exports** | Identical rows or repeated records appear in overlapping/repeated export files. | Data-quality category: **Duplicate source records**; boundary **Cross-boundary / Data preparation**; exception lens: **Data-quality exception**; distinct from **Reprocessing inconsistency** (a run-level repeatability exception). | Export filenames/snapshots, row identifiers/timestamps, validation/deduplication evidence, and comparison with financial capture/event evidence. | **Unknown / Undetermined Cause** — whether technical duplication or financial duplication is not confirmed without evidence; technical export duplication remains a potential explanation. | **Unresolved** — repeated rows alone do not establish a financial or source-data discrepancy. | That repeated rows are duplicate financial captures, payments, or fraud; that duplicate export rows may be silently treated as financial duplicate events or discarded without evidence. |
| **15. Source export is incomplete or fails validation** | An input file/snapshot omits expected records/coverage or contains malformed/invalid records or fails parse validation. | Data-quality categories: **Incomplete source export** and/or **Invalid or inconsistent source fields**; boundary **Cross-boundary / Data preparation**; exception lens: **Data-quality exception** and, where unresolved comparisons remain, **Evidence insufficiency exception**. | Input manifest/snapshot, file/record validation and completeness results, source references, and available upstream evidence. | **Unknown / Undetermined Cause** — financial cause unknown; export/validation failure is a technical data condition, not proof of financial anomaly. | **Unresolved** — technical condition does not establish a financial discrepancy; any financial consequence requires evidence. | That missing records mean missing money or loss, that invalid files mean zero records or 0% failure, or that an automated check/sign-off proves complete source data (`OQ-021`). |
| **16. Multiple plausible matching candidates remain** | Two or more candidate counterparts satisfy available candidate criteria, while evidence does not distinguish them. | Discrepancy/observation category: **Ambiguous candidate relationship**; boundary as applicable to the evaluated boundary; exception lens: **Ambiguous candidate exception**; boundary-level disposition **Ambiguous Candidate**. | Candidate set and supporting evidence for each candidate, source records/references available, amounts/dates/composition context, and declared candidate/ambiguity rule version. | **Unknown / Undetermined Cause** — no discrepancy cause established; ambiguity remains unresolved and unconfirmed. | **Unresolved** — Ambiguous Candidate is not a confirmed discrepancy, loss, or Confirmed Match. | That one candidate may be selected arbitrarily or by first/closest/highest-ranked heuristic; that Ambiguous Candidate is a Confirmed Match, proves loss, or indicates greater severity than an unmatched case. |
| **17. Reprocessing inconsistency across runs** | Controlled re-execution on identical input snapshot and rule/configuration version produces added, dropped, changed, or regrouped outcomes. | **Run-Level Processing / Repeatability Exception** — operational/run-level, not a financial or source-data discrepancy category and not a `BR-001` boundary-level disposition; underlying comparison-unit dispositions remain distinct. | Recorded input snapshot/rule version, outcome identity mapping, run comparison report, and evidence for each differing unit. | **Unknown / Undetermined Cause** — cause of inconsistent processing is not established from the difference alone. | **Unresolved** — operational repeatability inconsistency, not automatically a financial discrepancy; underlying boundary outcomes are not redefined. | That reprocessing consistency or inconsistency proves correctness; that this run-level exception replaces or overrides the boundary disposition; that outcomes may be silently changed, dropped, or hidden (`BR-018`, `BR-022`). |

**Cross-scenario note:** Scenario examples illustrate classification logic only. They do not define numeric thresholds, severity scores, financial impact amounts, root causes, or approved operational policies; unresolved rules and Open Questions remain preserved in Section 14. A Timing Observation is not automatically a Timing Exception / Delay Breach, and reprocessing inconsistency is a run-level exception rather than a boundary disposition. Scenario 14 (duplicate source rows) is preserved separately from Scenario 17 (reprocessing inconsistency across runs).

---

## 13. Domain Guardrails

**Baseline- and requirement-derived (from `PD-10`, `PD-11`, `CN-05`–`CN-08`, `BR-013`, `BR-014`, `BR-018`, `BR-020`, `BR-022`, and related approved requirements; not new independent Project Decisions):** The following guardrails apply to all classifications in this taxonomy:

1. **A discrepancy is not automatically a loss.**
2. **An exception is not automatically a discrepancy.**
3. **A symptom is not a root cause.**
4. **A potential cause is not a confirmed cause.**
5. **Potential financial exposure is not verified financial loss.**
6. **Missing evidence is not evidence of absence.**
7. **Ambiguous candidates are never confirmed matches.**
8. **Unmatched records do not prove financial loss.**
9. **Documented settlement components (fees, refunds, adjustments) are variance-explanation evidence, not automatically discrepancies; they may explain variances only within approved scope and with evidence.**
10. **Settlement is not bank receipt.**
11. **Classification must preserve source traceability.**
12. **MIZAN remains read-only.** (No automatic source modifications, refunds, journal entries, or financial adjustments; `PD-11`, `CN-05`, `CN-06`, `BR-020`.)
13. **Reprocessing consistency does not prove correctness.** (`BR-018`, `BR-022`.)
14. **No invented severity thresholds or automatic case closure.** (Severity/closure policy remains subject to Project Owner decisions and unresolved Open Questions.)

---

## 14. Assumptions and Open Questions

### 14.1 Inherited Decisions, Constraints, Assumptions, and Business References

This document introduces no new project-wide decisions, assumptions, constraints, or identifiers. It preserves and applies existing baseline references, including:

- **Project Decisions:** `PD-03` (Finance Operations primary user), `PD-10` (Conservative Matching), `PD-11` (read-only source financial integrity); supporting baseline context `PD-02`, `PD-04`, `PD-05`, `PD-06`, `PD-07`, `PD-08`, `PD-09`.
- **Constraints:** `CN-05` (no automatic source-system modification), `CN-06` (no refunds/journal entries/financial adjustments), `CN-07` (Conservative Matching and human review for ambiguous cases), `CN-08` (no unsupported vendor-specific assumptions); supporting governance and scope constraints `CN-01`–`CN-04`, `CN-09`–`CN-11`.
- **Assumptions:** `ASM-002`, `ASM-007`, `ASM-008`, `ASM-009`, `ASM-010`, `ASM-011`, `ASM-013`, `ASM-014`; supporting scenario/data context where referenced (`ASM-015`).
- **Business Problems:** `BP-001`–`BP-017` (designed synthetic scenario problems, not verified incidents).
- **Business Requirements:** `BR-001`–`BR-023`, particularly the evidence, disposition, cardinality, timing, validation, completeness, human investigation, read-only integrity, role separation, and reporting-guardrail requirements referenced in this taxonomy.
- **Provisional Goal/KPI labels:** Any `BG-NNN`/`KPI-NNN` references remain provisional document-local labels under unresolved `OQ-026` and are not claimed as official project-wide identifiers.

All proposed taxonomy categories in Sections 7–9 and 12 are **working proposals pending Project Owner review**; they are not approved classifications, validated industry standards, or production policy.

### 14.2 Open Questions Preserved (Unresolved)

All existing Open Questions remain **unresolved**; none is resolved, downgraded, or converted into an assumption by this document. The following are especially relevant:

| Open Question | Preserved Relevance to This Taxonomy |
| :--- | :--- |
| `OQ-004` | Exact Conservative Matching rules, candidate criteria, tolerances, and ambiguity criteria remain unresolved; taxonomy does not invent them. |
| `OQ-006` | Finance Operations interaction model with MIZAN remains unresolved; no UI, CLI, dashboard, or case-management workflow is assumed. |
| `OQ-007` | Scenario problem frequency, severity, financial impact, and operational consequences remain unresolved; no severity/frequency values or impact claims are invented. |
| `OQ-012` | Refund, partial-capture, and adjustment event scope (for example, chargebacks, dispute holds, reserves) remains unresolved; categories preserve scope uncertainty. |
| `OQ-013` | Explicit fictional scenario parameters and KPI targets remain unresolved; no numeric severity thresholds or impact values are invented. |
| `OQ-014` | Gateway settlement cadence, payout delay range, fee/adjustment structure, VAT, and cutoff parameters remain unresolved; no vendor-specific behavior is assumed. |
| `OQ-016` | Discrepancy resolution/closure approval authority remains unresolved; this taxonomy does not name or invent an approval authority. |
| `OQ-017` | Cross-team disagreement ownership (technical data defect vs. financial anomaly) remains unresolved. |
| `OQ-018` | Source financial record change approval remains unresolved; any correction occurs outside MIZAN under human governance. |
| `OQ-019` | Delayed payout confirmation and escalation ownership remain unresolved. |
| `OQ-020` | Refund and chargeback review ownership remains unresolved. |
| `OQ-021` | Data completeness sign-off role and procedure remain unresolved; automated completeness checks are not sign-off. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds remain unresolved; no tolerance/threshold is invented. |
| `OQ-023` | Period cutoff and in-flight transaction handling remain unresolved; period-edge treatment preserves uncertainty. |
| `OQ-025` | Retained investigation status and notes scope alongside MIZAN outputs remain unresolved; no mandatory status lifecycle or retention policy is defined here. |

Additional Open Questions affecting source scope, eligibility, sequencing, traceability, and path governance also remain preserved and unresolved where referenced in the baseline, including `OQ-001` (domain identifier convention; no new prefix introduced), `OQ-003`, `OQ-010`, `OQ-011`, `OQ-024`, `OQ-026`, and `OQ-027`.

### 14.3 Source Conflict and Draft-Status Notes (For Project Owner Review)

1. **Settlement-to-bank cardinality wording conflict:** Preserved. [company-profile.md](../01-business/company-profile.md) §5.4 summarizes Online Card Payments **Settlement → Bank Credit** as `1:1 or N:1`, omitting split `1:N`; the detailed statements in [company-profile.md](../01-business/company-profile.md) §5.6–§5.7, [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) §5.6–§5.7 and §5.10, [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) §5.5, and `BR-010` explicitly include **`1:1`, `1:N`, and `N:1`**. This taxonomy recognizes all documented patterns (`1:1`, `1:N`, `N:1`) without modifying or silently resolving the source wording conflict.
2. **Working-draft domain documents:** [domain-glossary.md](./domain-glossary.md), [reconciliation-domain-model.md](./reconciliation-domain-model.md), and [conservative-matching-rules.md](./conservative-matching-rules.md) are working drafts, not approved. This taxonomy uses their terminology consistently but does not treat draft interpretations as approved decisions; the approved business baseline takes precedence.
3. **Proposed taxonomy status:** The classification dimensions, categories, examples, and conceptual severity considerations in this document are proposed for Project Owner review and are not approved policy or validated industry standard.
4. **Synthetic scenario limitation:** All examples and scenario cases are designed synthetic cases (`ASM-002`, `CN-03`). No empirical Northstar Commerce statistics, financial losses, severity levels, frequency estimates, or real-world claims are asserted (`CN-09`).

---

## 15. References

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
- [conservative-matching-rules.md](./conservative-matching-rules.md) — Working draft Conservative Matching principles and decision semantics; not approved.

---

## 16. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/02-domain/discrepancy-and-exception-taxonomy.md` defining proposed conceptual discrepancy and exception taxonomy pending Project Owner review: baseline context and fundamental classification principles; core concepts (Discrepancy, Exception, Symptom, Potential Cause, Confirmed Root Cause, Business Impact, Investigation Status) with non-interchangeability; five taxonomy dimensions (Reconciliation Boundary, Observable Condition, Evidence State, Cause Classification, Business Impact); proposed discrepancy categories across Orders ↔ Payments, Payments ↔ Gateway Settlements, Gateway Settlements ↔ Bank Transactions, and Cross-Boundary/Data Quality with observable definitions, evidence needed, must-not-assume guardrails, and BP/BR references; proposed exception categories preserving `BR-001` dispositions (Confirmed Match, Unmatched / Exception, Ambiguous Candidate); conceptual severity and business-impact considerations with no numeric thresholds or approved severity levels; evidence/investigation requirements and role boundaries; 16 classification scenario examples; 14 domain guardrails; preserved decisions, constraints, assumptions, 27 Open Questions statuses, provisional labels, and the Settlement-to-Bank cardinality wording conflict. Status remains `Draft` / `Pending Review`; no other files were modified. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Targeted refinement after Project Owner review: separated **Timing Observation** from **Timing Exception / Delay Breach** across core concepts, Observable Condition, discrepancy category, exception category, and Scenario 12; separated **Cause Status** from **Discrepancy Conclusion** as independent conceptual dimensions; reclassified **Reprocessing inconsistency** as a separate **Run-Level Processing / Repeatability Exception** outside financial/source-data discrepancy categories and boundary dispositions (clarified Scenario 14 and added Scenario 17); renamed and clarified **Verified Amount Variance** versus Business Impact; reclassified documented fee/refund deduction as **Documented Settlement Component / Variance Explanation Evidence**; corrected Scenario 2 wording and Scenario 5 evidenced-fee classification; corrected requirement-derived epistemic labels; preserved all unresolved Open Questions and the Settlement-to-Bank cardinality wording conflict. Status remains `Draft` / `Pending Review`; no other files were modified. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final structural refinement after Project Owner review: moved **Documented Settlement Component / Variance Explanation Evidence** out of the Section 8.2 discrepancy category table into new Section 8.5 as variance-explanation evidence explicitly distinct from discrepancy categories; preserved its evidence, gross-to-net amount-reconciliation, residual-visibility, unrelated-difference, and `OQ-012`/`OQ-014` scope requirements; updated Section 8 introductory wording, Scenarios 5 and 7, and confirmed unexplained residuals remain separately classifiable under **Unexplained gross-to-net variance** in Section 8.2. Status remains `Draft` / `Pending Review`; no other files were modified. |
