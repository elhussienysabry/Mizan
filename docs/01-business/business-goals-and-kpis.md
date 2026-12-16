# Northstar Commerce — Business Goals & KPIs

## 1. Purpose

This document defines the business outcomes **MIZAN** is intended to support for the fictional **Northstar Commerce** case study and explains how those outcomes will be evaluated. It connects the approved Business Problem Register (`BP-001` through `BP-017`) to a coherent set of Business Goals, proposed KPIs, exact measurement definitions, and synthetic-scenario evaluation criteria:

```mermaid
flowchart LR
    BP["Business Problems\n(BP-001 .. BP-017)"] --> BG["Business Goals\n(BG-001 .. BG-006)"]
    BG --> KPI["Proposed KPIs\n(KPI-001 .. KPI-012)"]
    KPI --> MD["Measurement Definitions\n& Required Data"]
    MD --> ST["Proposed Scenario Targets\n& Synthetic Evaluation"]
```

The document explains business value for **Finance Operations** and technical stakeholders. It does not report actual results, does not assert that MIZAN already measures or achieves any outcome, and does not define Business Requirements (`BR-NNN`) or Product Requirements (`PR-NNN`).

> **Identifier Note:** [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) defines identifier prefixes for Business Problems (`BP-NNN`), Business Requirements (`BR-NNN`), Product Requirements (`PR-NNN`), Architecture Decisions (`ADR-NNN`), Technical Design (`TD-NNN`), Tests (`TC-NNN`), Assumptions (`ASM-NNN`), and Open Questions (`OQ-NNN`), but does not yet define a prefix for Business Goals or KPIs. This draft therefore uses **provisional document-local labels** `BG-001`–`BG-006` and `KPI-001`–`KPI-012` solely for traceability within this document. They are not claimed as an approved project-wide convention; adoption of an official prefix is recorded as an Open Question (`OQ-026`).

## 2. Scope

**In Scope:**
- Business Goals derived from the Business Problem Register (`BP-001`–`BP-017`).
- Proposed business outcome, operational efficiency, data quality, and reconciliation quality/safety KPIs.
- Exact measurement definitions, units, formulas, required source data, and interpretation limits for each KPI.
- Mandatory measurement-integrity and safety rules preventing misleading interpretation.
- Proposed synthetic-scenario targets and evaluation criteria.
- A baseline and evaluation strategy using synthetic datasets with ground-truth labels.
- Traceability between Business Goals, Business Problems, KPIs, measurement data, and evaluation scenarios.

**Out of Scope:**
- Business Requirements (`BR-NNN`) and Product Requirements (`PR-NNN`).
- Domain-level exception taxonomies and final matching algorithms (`02-domain/`).
- Software architecture, database schemas, API/CLI design, dashboard design, or application code.
- Actual implementation results, test outputs, real-world business baselines, or claims of achieved performance.
- Real-world financial benchmarks, industry metrics, or vendor comparisons.
- Deferred payment channels (**Cash on Delivery (COD)** and **Direct Bank Transfers**) and multi-currency / FX workflows.
- Changing stakeholder governance, approval responsibilities, or read-only source-integrity rules.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Pending Review) |

## 4. Context

This document builds on the project baseline: [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md), [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md), [company-profile.md](./company-profile.md), [business-context-and-operating-model.md](./business-context-and-operating-model.md), [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md), [current-state-financial-workflow.md](./current-state-financial-workflow.md), and [pain-points-and-business-problems.md](./pain-points-and-business-problems.md).

`[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce enterprise modeled in `EGP` only for **Online Card Payments** along **Orders → Payments → Gateway Settlements → Bank Transactions**. MIZAN is initially scoped as a **Local Developer Tool** operating on **Synthetic Financial Data** with **Conservative Matching**, serving **Finance Operations** (primary business user) and the **Data Team** (secondary technical user), built as a **Modular Monolith**.

`[Project Decision]` **Read-Only Source Integrity:** MIZAN must never automatically modify source financial records, issue refunds, post journal entries, or make financial adjustments. Any corrections remain under human governance outside MIZAN (`OQ-018`).

`[Verified Fact]` *(Project Discovery State)* Northstar Commerce is not a real company. There are no real stakeholder interviews, historical company records, verified business incidents, or empirical performance baselines. Therefore:

- Every Business Goal and KPI in this document is a **proposed synthetic-scenario outcome or evaluation criterion**, not a verified business baseline or real-world performance claim.
- All target values are explicitly marked as proposed or unresolved; no KPI target is presented as already achieved by Northstar Commerce or MIZAN.
- Business Problems remain designed scenario cases (`ASM-002`), and all existing Open Questions remain unresolved.

---

## 5. Business Goals

The six goals below consolidate overlapping themes from the Business Problem Register without claiming that every Business Problem requires a separate goal or KPI. Each goal describes an **intended business outcome**, not a proven capability.

### 5.1 BG-001 — End-to-End Financial Visibility Across Four Workflow Stages

- **Stable ID (provisional document-local):** `BG-001`
- **Desired Business Outcome:** Enable Finance Operations to see how commercial orders, payment attempts and captures, gateway settlement batches, and bank credits relate across the full `Orders → Payments → Gateway Settlements → Bank Transactions` flow, including `1:N` attempts/captures, `N:1` settlement batches, refunds, order-to-capture amount differences, and split or grouped bank deposits.
- **Why It Matters:** Without cross-stage visibility, Finance Operations cannot reliably determine whether an order was paid, whether a capture reached settlement, or whether a payout reached the bank. This affects cash visibility, revenue-to-cash confidence, and investigation focus for **Northstar Commerce** and **Finance Operations**.
- **Linked Business Problems:** `BP-001`, `BP-002`, `BP-003`, `BP-004`, `BP-005`, `BP-006`, `BP-007`, `BP-008`, `BP-009`, `BP-010`, `BP-017`.
- **How Success Is Evaluated:** Evaluate whether eligible source records receive explicit, traceable stage-level processing outcomes and whether eligible comparison units receive explicit boundary-level reconciliation dispositions across all in-scope boundaries, without relying on a single universal identifier (`KPI-001`, `KPI-002`, `KPI-003`, `KPI-004`).

### 5.2 BG-002 — Reliable and Explainable Reconciliation Outcomes

- **Stable ID (provisional document-local):** `BG-002`
- **Desired Business Outcome:** Produce reconciliation outcomes that follow explicit, repeatable rules, prefer an unresolved ambiguous case over an incorrect match under **Conservative Matching**, and distinguish confirmed matches from unexplained differences using traceable evidence.
- **Why It Matters:** Finance Operations needs to trust why a transaction was matched, left unmatched, or flagged as ambiguous. False-positive matches created by aggressive amount/date pairing could hide missing records or duplicate captures, making financial conclusions unsafe.
- **Linked Business Problems:** `BP-002`, `BP-003`, `BP-004`, `BP-006`, `BP-007`, `BP-013`, `BP-017`.
- **How Success Is Evaluated:** Measure confirmed matches alongside unmatched and ambiguous cases, duplicate-capture detection coverage on labeled synthetic fixtures, unexplained financial variance, and evidence completeness (`KPI-002`, `KPI-004`, `KPI-008`, `KPI-009`, `KPI-010`, `KPI-011`, `KPI-012`). A high match rate alone is never treated as success.

### 5.3 BG-003 — Reduced Manual Investigation Effort

- **Stable ID (provisional document-local):** `BG-003`
- **Desired Business Outcome:** Reduce repetitive manual cross-file tracing so Finance Operations can focus investigation effort on genuine exceptions rather than assembling records across separate OMS, gateway, settlement, and bank exports.
- **Why It Matters:** Fragmented sources with different IDs, timestamps, and cardinalities increase operational workload and delay identification of real discrepancies. Improved efficiency is intended to support faster, more consistent review without bypassing human judgement.
- **Linked Business Problems:** `BP-005`, `BP-008`, `BP-010`, `BP-011`, `BP-014`, `BP-015`.
- **How Success Is Evaluated:** In controlled synthetic evaluations, measure exception investigation effort per case, file-level and record-level input validation failures, input completeness evidence separately from formal sign-off coverage, and stable-outcome rerun consistency (`KPI-005`, `KPI-006`, `KPI-007`, `KPI-012`). No real-world time savings are claimed.

### 5.4 BG-004 — Distinguish Genuine Discrepancies from Timing, Batching, and Data Differences

- **Stable ID (provisional document-local):** `BG-004`
- **Desired Business Outcome:** Help Finance Operations separate genuine financial discrepancies from normal clearing or posting lags, period-end cutoff effects, settlement netting (fees, refunds, adjustments), split/grouped deposits, incomplete/malformed exports, and ambiguous candidates.
- **Why It Matters:** Treating normal timing differences or export defects as financial losses creates false alarms and erodes trust; treating genuine exceptions as noise hides real issues. Clear classification supports escalation and investigation discipline.
- **Linked Business Problems:** `BP-001`, `BP-005`, `BP-010`, `BP-011`, `BP-012`, `BP-013`, `BP-014`, `BP-017`.
- **How Success Is Evaluated:** Evaluate unmatched and ambiguous rates, unexplained financial variance after accounting for documented components, data validation failures, completeness evidence coverage, and accurate separation of expected vs. exceptional cases in labeled synthetic scenarios (`KPI-004`, `KPI-006`, `KPI-007`, `KPI-008`, `KPI-009`).

### 5.5 BG-005 — Traceable Evidence and Explainable Investigation History

- **Stable ID (provisional document-local):** `BG-005`
- **Desired Business Outcome:** Preserve traceable links to source records, matching rules, and run context so reconciliation outcomes and unresolved exceptions can be reviewed, explained, and reproduced later.
- **Why It Matters:** Without preserved evidence, past outcomes cannot be defended, unresolved cases are repeatedly re-investigated, and confidence in reconciliation outputs is weakened for **Finance Operations**, **Data Team**, and **Northstar Commerce**.
- **Linked Business Problems:** `BP-015`, `BP-016`.
- **How Success Is Evaluated:** Measure evidence packet completeness of match/exception outputs and stable-outcome reprocessing consistency on identical inputs and rule versions (`KPI-011`, `KPI-012`). Evidence packet completeness measures presence of required packet elements (or explicit unavailable markers), not evidence sufficiency, correctness, or audit compliance; evidence sufficiency is assessed separately and qualitatively. Reprocessing consistency is not correctness.

### 5.6 BG-006 — Controlled Human Investigation and Source Financial Integrity

- **Stable ID (provisional document-local):** `BG-006`
- **Desired Business Outcome:** Support controlled human investigation and resolution without allowing MIZAN to alter source financial records or make financial adjustments, while keeping unresolved cases transparent and escalating work to appropriate human roles.
- **Why It Matters:** Finance Operations remains responsible for business assessment, and formal approval boundaries remain open (`OQ-016`–`OQ-021`). Preserving source integrity protects auditability and prevents automation from silently rewriting financial reality.
- **Linked Business Problems:** `BP-012`, `BP-015`, `BP-016` (with governance boundaries affecting all problems).
- **How Success Is Evaluated:** Verify that evaluation outputs expose explicit dispositions and evidence for human review, that no MIZAN workflow mutates source records, and that unresolved cases are not auto-closed (`KPI-011`; structural acceptance checks recorded in evaluation reports). Formal approval ownership remains an Open Question.

---

## 6. KPI Framework

### 6.1 KPI Categories

KPIs are grouped by the kind of business or process question they inform. A KPI is never interpreted in isolation; reconciliation safety measures must always accompany match-rate measures.

| Category | Purpose | KPIs |
| :--- | :--- | :--- |
| **Business Outcome** | Whether MIZAN supports end-to-end visibility and financially meaningful reconciliation results. | `KPI-001`, `KPI-002`, `KPI-003`, `KPI-004` |
| **Operational Efficiency** | Whether investigation work and input handling become more practical and controlled. | `KPI-005` |
| **Data Quality** | Whether inputs are structurally valid and whether completeness-check execution and results are recorded before outputs are relied upon. | `KPI-006`, `KPI-007` |
| **Reconciliation Quality & Safety** | Whether outcomes are conservative, explainable, complete in evidence, and repeatable. | `KPI-008`, `KPI-009`, `KPI-010`, `KPI-011`, `KPI-012` |

### 6.2 Shared Measurement Units and Conventions

To keep formulas precise, this document uses the following measurement concepts. Their final definitions depend on unresolved business rules (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-022`, `OQ-023`, `OQ-024`). In synthetic evaluations, expected populations and outcomes must be declared in the dataset's ground-truth labels before comparing them with MIZAN outputs.

- **Eligible record:** A source record (order, payment event/capture, settlement line/batch, or bank transaction) that falls inside the approved evaluation scope and satisfies the declared eligibility rule for the relevant stage or evaluated boundary. Eligibility is determined before processing and must be applied identically to the numerator and denominator. Records outside the approved evaluation scope (for example, out-of-scope channels) are excluded from the eligible population and denominator. Records inside the declared evaluation scope that are rejected or marked not applicable by a declared processing rule remain in the eligible population and receive an appropriate stage-level processing outcome; they are not removed from the denominator.
- **Comparison unit:** The item evaluated at an adjacent stage boundary—for example, an eligible order-to-capture relationship, a settlement batch-to-bank credit relationship, or a selected boundary record. The unit type must be stated with every reported rate because `1:N` and `N:1` relationships prevent raw record counts from being compared naively across stages.
- **Stage-level processing outcomes vs. boundary-level dispositions:** Stage Record Coverage tracks one recorded **stage-level processing outcome** per eligible in-scope source record at its workflow stage: processed successfully, rejected (with reason), or marked not applicable by a declared processing rule. Records outside the approved evaluation scope are excluded from the eligible population and denominator and do not enter the numerator; merely recording an out-of-scope or exclusion label on such a record does not make it covered. Boundary comparison units receive one recorded **boundary-level reconciliation disposition** at their declared adjacent boundary from the approved scheme: **Confirmed Match**, **Unmatched / Exception**, or **Ambiguous Candidate**. A single source record (for example, a Payment) may have one stage-level processing outcome and participate in multiple boundary-level comparison dispositions across adjacent boundaries; no single global reconciliation disposition is imposed on a source record. Adjacent informational labels (for example, `Delayed`, `Excluded`, `Validation Failure`) must be explicitly defined in the evaluation report. **Ambiguous Candidate is never counted as a Confirmed Match.**
- **Run / evaluation period:** A single execution of MIZAN against a declared immutable input snapshot and rule/configuration version, or an explicitly declared period when periodic evaluation is used.
- **Synthetic ground truth:** The pre-declared expected outcome and rationale for each designed synthetic case, established independently of MIZAN's output.
- **Provisional KPI formulas:** Numerators and denominators must use the same declared scope, currency (`EGP`), rule version, and dataset/period. Any missing or unavailable input must be reported explicitly rather than silently dropped.

### 6.3 KPI Summary

| KPI ID | KPI Name | Category | Supports Goal(s) | Primary Business Question |
| :--- | :--- | :--- | :--- | :--- |
| `KPI-001` | End-to-End Reconciliation Coverage | Business Outcome | `BG-001` | Separately: are eligible stage records processed per stage, and are eligible comparison units dispositioned per boundary? |
| `KPI-002` | Confirmed Match Rate | Business Outcome | `BG-001`, `BG-002` | What share of eligible comparison units is confirmed matched under approved rules? (Supporting synthetic measure: how precise are confirmed matches against ground truth?) |
| `KPI-003` | Settlement-to-Bank Reconciliation Coverage | Business Outcome | `BG-001`, `BG-004` | Are finalized settlement payouts accounted for against bank records? |
| `KPI-004` | Unexplained Financial Variance | Business Outcome | `BG-002`, `BG-004` | At each declared boundary, how much `EGP` difference remains unexplained after documented components are accounted for? |
| `KPI-005` | Exception Investigation Time | Operational Efficiency | `BG-003` | How much analyst effort does reviewing an exception require in controlled evaluation? |
| `KPI-006` | Source Data Validation Failure Rate | Data Quality | `BG-003`, `BG-004` | Separately: how often do submitted source files and parseable source records fail structural validation? |
| `KPI-007` | Data Completeness Evidence & Formal Sign-Off Coverage | Data Quality | `BG-003`, `BG-004` | Separately: is the declared completeness check executed and its result recorded (by result category), and does formal human sign-off exist? |
| `KPI-008` | Unmatched Record Rate | Reconciliation Quality & Safety | `BG-001`, `BG-002`, `BG-004` | What share of eligible comparison units remains explicitly unmatched? |
| `KPI-009` | Ambiguous Candidate Rate | Reconciliation Quality & Safety | `BG-002`, `BG-004` | What share of eligible comparison units has multiple plausible candidates and remains unconfirmed? |
| `KPI-010` | Duplicate Capture Detection Coverage | Reconciliation Quality & Safety | `BG-002` | What share of known synthetic duplicate-capture cases is surfaced for review? |
| `KPI-011` | Evidence Packet Completeness Rate | Reconciliation Quality & Safety | `BG-002`, `BG-005`, `BG-006` | Do match and exception outputs include the evidence elements needed for human review? |
| `KPI-012` | Reprocessing Consistency Rate | Reconciliation Quality & Safety | `BG-002`, `BG-003`, `BG-005` | Do repeated runs on identical inputs and rules produce identical outcomes? |

---

## 7. KPI Definitions and Formulas

Each KPI below is a **proposed evaluation definition** for MIZAN, not a currently instrumented or achieved measurement. Where a formula depends on an unresolved decision, the dependency is stated explicitly.

### 7.1 Business Outcome KPIs

#### KPI-001 — End-to-End Reconciliation Coverage

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-001` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-001` |
| **Business Meaning** | Shows whether MIZAN accounts for eligible source records and eligible comparison units with explicit recorded outcomes rather than silently ignoring them. It has **two distinct measurement views** with different units, semantics, and denominators: **Stage Record Coverage** (stage-level processing outcomes) and **Comparison Unit Coverage** (boundary-level reconciliation dispositions). Each view is reported separately and the two denominators are never combined into one KPI-001 percentage. |
| **Stage-level Processing Outcome** | Describes whether an eligible in-scope source record was processed successfully, rejected (with reason), or marked not applicable by a declared processing rule at its workflow stage. It is recorded once per source record for its stage and is not a boundary reconciliation disposition. Records outside the approved evaluation scope are not eligible and are excluded from the denominator; they are not counted as covered merely because an exclusion label was recorded. |
| **Boundary-level Reconciliation Disposition** | Describes the outcome of comparing eligible records or comparison units at one declared adjacent workflow boundary: **Confirmed Match**, **Unmatched / Exception**, or **Ambiguous Candidate**. A stage-level outcome does not prescribe a single global reconciliation disposition across all boundaries. |
| **View 1 — Stage Record Coverage** | Unit: an eligible source record at one workflow stage. Eligibility is determined before processing: records outside the approved evaluation scope are excluded from the eligible population and denominator, while records inside the declared evaluation scope that are rejected or marked not applicable by a declared processing rule remain in the eligible population and receive an appropriate stage-level processing outcome. Reported separately for each stage: **Orders**, **Payments**, **Gateway Settlements**, and **Bank Transactions**. Each eligible in-scope source record must receive exactly one recorded **stage-level processing outcome** for its stage: processed successfully, rejected (with reason), or marked not applicable by a declared processing rule. A record with no recorded stage-level processing outcome counts as uncovered. An out-of-scope record does not count as covered merely because it received an exclusion or out-of-scope label. Stage Record Coverage does **not** require or impose one global reconciliation disposition on a record across all boundaries; an intermediate-stage record (for example, Payments) may have one stage-level processing outcome and participate in boundary-level reconciliation outcomes at one or both adjacent boundaries, evaluated under View 2. Stage-level rates are not blended into a single cross-stage score. |
| **View 1 Numerator / Denominator** | **Numerator:** eligible in-scope source records at stage `S` with exactly one recorded stage-level processing outcome (processed successfully, rejected, or marked not applicable by a declared processing rule). **Denominator:** all eligible in-scope source records at stage `S` in the declared evaluation scope—the same eligibility definition used for the numerator—including in-scope records rejected or marked not applicable, and excluding records outside the approved evaluation scope. |
| **View 1 Formula** | `KPI-001(stage S) = (Eligible in-scope source records at stage S with exactly one recorded stage-level processing outcome per eligible in-scope source record ÷ Total eligible in-scope source records at stage S) × 100%`, reported separately for `S ∈ {Orders, Payments, Gateway Settlements, Bank Transactions}`, with numerator and denominator drawn from the same declared eligibility population. |
| **View 2 — Comparison Unit Coverage** | Unit: an eligible comparison unit at one declared adjacent workflow boundary. Reported separately for **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions**. Each eligible comparison unit at boundary `B` must receive exactly one recorded **boundary-level reconciliation disposition** for that boundary: **Confirmed Match**, **Unmatched / Exception**, or **Ambiguous Candidate**. A single source record may participate in comparison units at more than one adjacent boundary (or in multiple comparison units at the same boundary under `1:N`/`N:1` relationships), so it may have multiple boundary-level reconciliation dispositions—one per applicable comparison unit/boundary—while retaining its one stage-level processing outcome. Boundary rates are not blended across boundaries and are not combined with Stage Record Coverage. |
| **View 2 Numerator / Denominator** | **Numerator:** eligible comparison units at boundary `B` with a recorded boundary-level reconciliation disposition. **Denominator:** all eligible comparison units at boundary `B` in the declared evaluation scope. |
| **View 2 Formula** | `KPI-001(boundary B) = (Eligible comparison units at boundary B with a recorded boundary-level disposition ÷ Total eligible comparison units at boundary B) × 100%`, reported separately for each declared adjacent boundary `B`. |
| **Unit** | Percentage (`%`) for each separately reported view/stage/boundary, accompanied by raw counts and the declared unit definition. |
| **Measurement Scope** | Stage Record Coverage: each of the four stages separately. Comparison Unit Coverage: each of the three adjacent boundaries separately. `EGP` Online Card Payments only, per declared dataset or evaluation period. |
| **Required Source Data** | Synthetic or scenario input records from all four stages; declared eligibility rule version; declared comparison-unit definition and mapping per boundary; MIZAN stage-level processing-outcome logs; boundary-level reconciliation disposition outputs; run metadata identifying input snapshot and rule version. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run and per regression evaluation after rule, unit-definition, or input-scope changes; periodic operational evaluation only if later justified. |
| **Interpretation and Limitations** | Coverage measures whether eligible in-scope records/units were accounted for or explicitly dispositioned, not whether outcomes are correct. An Ambiguous Candidate counts as boundary coverage because it was explicitly examined, but it is **not** a match. An in-scope source record rejected or marked not applicable by a declared processing rule remains in the Stage Record Coverage eligible population and its recorded stage-level processing outcome counts toward coverage only; it is not a financial reconciliation disposition. Out-of-scope records are excluded from the eligible population and denominator and are not counted as covered merely because an exclusion label was recorded. A source record can have one stage-level processing outcome and multiple boundary-level dispositions; the two views are not a one-to-one mapping of records to outcomes. Denominators depend on unresolved eligibility and scope rules (`OQ-010`, `OQ-024`), comparison-unit definitions, gateway/account scope (`OQ-011`), and period cutoffs (`OQ-023`); results are not comparable across different eligibility or unit definitions. Comparison Unit Coverage is general across boundaries; `KPI-003` provides a specialized settlement-payout coverage measure. |
| **Related `BP-NNN` Entries** | `BP-001`–`BP-014`, `BP-017` |

#### KPI-002 — Confirmed Match Rate

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-002` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-001`, `BG-002` |
| **Business Meaning** | **Confirmed Match Rate** measures the share of all eligible comparison units that MIZAN confirms as matches under approved rules. It measures **match coverage, not correctness**: a confirmation counts here regardless of whether it agrees with ground truth. |
| **Exact Measurement Definition** | Number of eligible comparison units receiving a **Confirmed Match** disposition, divided by the total number of eligible comparison units evaluated at the declared boundary. The denominator is **always** all eligible comparison units evaluated; expected-match units are **never** used as an alternative denominator for `KPI-002`. |
| **Numerator** | Eligible comparison units with Confirmed Match disposition. Ambiguous Candidates and Unmatched / Exception units are excluded from the numerator. |
| **Denominator** | All eligible comparison units in the declared evaluation scope and boundary. Report the boundary (`Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, or `Gateway Settlements ↔ Bank Transactions`) and comparison-unit definition. |
| **Formula** | `KPI-002 = (Confirmed Match comparison units ÷ All eligible comparison units evaluated) × 100%` |
| **Unit** | Percentage (`%`), with raw counts per boundary and per comparison-unit type. |
| **Measurement Scope** | One declared adjacent boundary, or boundaries reported separately and never blended without showing the breakdown. |
| **Required Source Data** | Eligible populations for both stages; MIZAN match outputs and rule version; exception/ambiguity classification outputs; synthetic ground-truth labels for the separate Match Precision evaluation measure. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run and regression run; optional periodic reporting only after eligibility and matching rules are approved. |
| **Interpretation and Limitations** | **A high match rate is not inherently good.** Aggressive matching on equal amounts and nearby dates could inflate `KPI-002` while creating false-positive matches and hiding real gaps (`BP-013`). Match coverage must always be read alongside the supporting ground-truth Match Precision measure, `KPI-004`, `KPI-008`, `KPI-009`, and `KPI-011`. Eligibility and ambiguity rules are unresolved (`OQ-004`, `OQ-010`, `OQ-024`), so the eligible denominator may change. A lower match rate may reflect appropriate conservative restraint rather than poor performance. |
| **Supporting Ground-Truth Evaluation Measure** | **Match Precision** (a supporting synthetic evaluation measure under `KPI-002`, **not** a separate project-wide KPI identifier). It evaluates the correctness of confirmed matches against pre-declared synthetic ground truth and is reported separately from Confirmed Match Rate. |
| **Match Precision Definition** | Among all **Confirmed Match** comparison units produced by MIZAN on the evaluated synthetic fixture set, the share that are **Correct Confirmed Matches** according to independently declared ground truth. A confirmed match is correct only when the ground-truth label confirms the same counterpart relationship, grouping, and match classification; a match to a wrong counterpart, or a match where ground truth requires unresolved/ambiguous/unmatched handling, is a **false positive**. |
| **Match Precision Formula** | `Match Precision = (Correct Confirmed Matches ÷ All Confirmed Matches produced on the evaluated synthetic fixtures) × 100%`. Also report raw counts of correct matches, false positives, and total confirmed matches. If MIZAN produces zero confirmed matches, precision is reported as `Not Applicable (0 confirmed matches)` rather than 0% or 100%. |
| **False-Positive Reporting** | Each false positive is reported individually or by case ID with the produced match, the expected ground-truth outcome, and the conflicting evidence (for example, wrong counterpart, ignored ambiguity, or unsupported grouping). False positives are never hidden inside aggregate rates and are not counted as correct matches. Ground truth must be authored independently of MIZAN output. |
| **Related `BP-NNN` Entries** | `BP-002`, `BP-003`, `BP-004`, `BP-006`, `BP-008`, `BP-009`, `BP-013`, `BP-017` |

#### KPI-003 — Settlement-to-Bank Reconciliation Coverage

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-003` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-001`, `BG-004` |
| **Business Meaning** | Shows whether finalized gateway settlement payouts can be traced to bank records, including normal `1:1`, split (`1:N`), and grouped (`N:1`) deposit patterns, with explicit outcomes for anything not confirmed. |
| **Exact Measurement Definition** | Number of eligible finalized settlement batch payouts in the declared scope that receive a recorded MIZAN outcome (Confirmed Match to one or more bank credits, Unmatched / Exception, or Ambiguous Candidate), divided by the total number of eligible finalized settlement batch payouts in scope. A settlement batch counted as covered may match a single credit or a validated group/split mapping as defined by approved rules. |
| **Numerator** | Eligible finalized settlement batch payouts with a recorded outcome against bank records. |
| **Denominator** | All eligible finalized settlement batch payouts in the declared scope and period. |
| **Formula** | `KPI-003 = (Eligible finalized settlement payouts with a recorded Bank outcome ÷ Total eligible finalized settlement payouts) × 100%` |
| **Unit** | Percentage (`%`), with counts by mapping pattern (`1:1`, `1:N`, `N:1`) and exception outcomes. |
| **Measurement Scope** | `Gateway Settlements ↔ Bank Transactions` boundary for eligible finalized batches; grouped or split patterns must be reported separately. |
| **Required Source Data** | Settlement batch reports and payout metadata; bank transaction records; eligibility and period cutoff definitions; MIZAN bank-boundary matching outcomes. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run and per evaluation period defined by the dataset; repeated after timing/cutoff rule changes. |
| **Interpretation and Limitations** | Coverage does not prove payout correctness or bank truth. Normal clearing/postings lags must be handled using approved timing rules (`OQ-022`, `OQ-023`); without them, delayed postings may appear as unmatched coverage gaps. Bank reference limitations (`BP-008`) and multiple gateway/account scope (`OQ-011`) affect matching feasibility. A missing bank record is not evidence of financial loss. |
| **Related `BP-NNN` Entries** | `BP-008`, `BP-009`, `BP-010`, `BP-014` |

#### KPI-004 — Unexplained Financial Variance

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-004` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-002`, `BG-004` |
| **Business Meaning** | Quantifies, **at one clearly declared comparison boundary at a time**, the `EGP` value of differences that remain unexplained after documented refunds, fees, adjustments, settlement batching, and approved timing effects are accounted for. It focuses attention on genuine unexplained gaps rather than normal gross-to-net mechanics, and permits `EGP` aggregation only after exposure-level double counting is ruled out within the boundary or across boundaries. |
| **Exact Measurement Definition** | The **primary measurement unit is a declared comparison boundary `b`** (one of `Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, or `Gateway Settlements ↔ Bank Transactions`) and a declared scenario category. For each evaluated comparison case `c` at boundary `b`, compute the residual `r_{b,c} = abs(Observed_{b,c} − Explained_Expected_{b,c})`, where `Explained_Expected_{b,c}` is the expected flow after applying only documented/evidenced components permitted by approved scope (for example evidenced fees, refunds, adjustments, batching, and approved timing exclusions). Case-level residuals remain the required reporting unit unless within-boundary exposure deduplication is established under the rules below. **Do not sum absolute residuals merely because the same underlying financial exposure appears in multiple cases at the same boundary or in multiple adjacent comparisons.** Report residuals separately by boundary and scenario category. A summed boundary or consolidated total is permitted only under the exposure assignment and verification rules below; otherwise no summed total is reported. |
| **Underlying Financial Exposure** | The specific source-supported financial amount or financial event whose difference is measured at boundary `b`, identified from documented source records/evidence at the most granular level available in the evaluation fixtures (for example, an order/capture amount, a settlement payout amount, or an evidenced fee/refund/adjustment component). It is an exposure to explain, not a comparison case; one exposure may appear in multiple comparison cases under `1:N` or `N:1` relationships. This definition does not create a domain matching rule or a financial allocation rule. |
| **Within-Boundary Assignment and Overlap** | Before aggregation at boundary `b`, the evaluation methodology must explicitly assign each underlying financial exposure to exactly one primary measurement unit—the comparison case or declared unit designated to carry that exposure—using documented source identities/amounts and the declared comparison-unit definition. Overlapping cases that reference the same exposure are reported as case-level residuals with explicit overlap notes and are not summed independently. No pro-rata, sequential, or other financial allocation rule is invented; if the documented evidence does not identify a single primary measurement unit unambiguously, exposure-level assignment is not established. |
| **Deduplication Verification and Fallback** | A summed boundary total is permitted only after verification demonstrates that the exposure-to-primary-unit mapping accounts for every included exposure at most once (no shared exposure counted in multiple included cases) and lists every excluded/overlapping case separately. If within-boundary exposure-level deduplication cannot be established—for example, because of ambiguous `1:N`/`N:1` sharing or undocumented amounts—report only case-level residuals separately by boundary and scenario category and do not report a summed boundary total or claim it is free of double counting. Cross-boundary consolidation requires the same verified mapping across boundaries and remains prohibited without it. |
| **Numerator** | **Aggregated numerator at boundary `b` (only if within-boundary exposure deduplication is verified):** sum of absolute unresolved residuals for each unique underlying financial exposure assigned to exactly one primary measurement unit, `Σ_u abs(r_{b,u})`, for unique exposures `u` classified as unexplained financial variance after excluding documented/approved components. If deduplication is not established, no boundary numerator is summed; report each unresolved case-level residual `r_{b,c}` separately with overlap notes. |
| **Denominator** | Not applicable to the primary `EGP` measure at boundary `b`. If a normalized ratio is reported for boundary `b`, the denominator is total gross captured `EGP` in the **same declared boundary scope and period**, and the ratio is reported only when its numerator has passed the same deduplication verification; it is shown separately and never substituted for the `EGP` value. No ratio is reported from mixed boundary scopes. |
| **Formula** | Conditional aggregated per boundary (only after verified within-boundary exposure deduplication): `KPI-004(b) = Σ_u abs(Observed_{b,u} − Explained_Expected_{b,u})` over unique unexplained exposures `u`, each assigned to exactly one primary measurement unit, reported separately by scenario category. If within-boundary deduplication is not verified, report case-level residuals `r_{b,c} = abs(Observed_{b,c} − Explained_Expected_{b,c})` separately and report no summed boundary total. Optional per-boundary companion ratio (only if its scope is declared and deduplication is verified): `(KPI-004(b) ÷ Total gross captured EGP in the same boundary scope) × 100%`. A cross-boundary consolidated total is reported only after the same verified exposure mapping proves each underlying exposure is counted once across boundaries. |
| **Unit** | Egyptian Pounds (`EGP`) per declared boundary or case-level residual; optional companion ratio in `%` per same boundary scope. |
| **Measurement Scope** | Primary reporting is separately per declared boundary, scenario category, and case within the synthetic dataset/period; refunds, fees, adjustments, batching, and timing items shown separately. Within-boundary aggregation requires verified exposure-level deduplication; otherwise only case-level residuals are reported. Cross-boundary aggregation is excluded unless separately proven deduplicated. |
| **Required Source Data** | Amounts from all four stages; documented refund, fee, adjustment, and batch composition records; approved timing rules; case-level evidence and final disposition; synthetic ground-truth expected amounts where applicable; explicit exposure-to-primary-unit and exposure-to-case mapping with deduplication verification whenever within-boundary aggregation is attempted; explicit exposure-to-boundary mapping when any cross-boundary consolidation is attempted. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run and per declared period/snapshot; before/after rule changes affecting fees, refunds, adjustments, or timing. |
| **Interpretation and Limitations** | Gross captures and net payouts are expected to differ because of netted fees, refunds, adjustments, and settlement batching; those normal differences must **not** be counted as errors. Undocumented fees, refunds, or adjustments must **never be invented or assumed** to explain a difference; components without documented/evidenced support are reported as unexplained/insufficient evidence, not guessed as loss or as a known deduction. Summing absolute residuals within one boundary avoids positive and negative differences hiding one another, but is valid only after verified exposure-level deduplication; overlapping cases sharing an exposure are not independently summed. Because one financial exposure can appear in multiple cases within a boundary or in adjacent comparisons, summing without verified exposure-level deduplication would double-count it; therefore case-level reporting remains the default when deduplication cannot be established. Adjustment and refund scope (`OQ-012`), fee/settlement parameters (`OQ-014`), and timing tolerances (`OQ-022`) remain unresolved, limiting interpretation. Absence of evidence of a discrepancy is not proof of correctness, and this KPI does not claim fraud detection or financial correctness. |
| **Related `BP-NNN` Entries** | `BP-004`, `BP-006`, `BP-007`, `BP-009`, `BP-010`, `BP-012`, `BP-014`, `BP-017` |

### 7.2 Operational Efficiency KPIs

#### KPI-005 — Exception Investigation Time

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-005` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-003` |
| **Business Meaning** | Represents the analyst effort required to investigate an exception case with MIZAN's available evidence in a controlled evaluation setting, indicating whether the intended workflow reduces manual cross-file tracing. |
| **Exact Measurement Definition** | For each exception case in a controlled synthetic evaluation, record analyst active investigation time `t_i` in minutes from opening the exception to recording an initial investigation disposition/note. The KPI is the **median** of `t_i` across evaluated exception cases, accompanied by the number of cases `N`, total time, and interquartile range where available. Time spent waiting for external parties or collecting missing source data outside MIZAN is recorded separately and excluded from active investigation time. |
| **Numerator** | Not a fraction; reported statistic is the median active investigation time across cases. For transparency also report `Σ t_i` as total active minutes. |
| **Denominator** | Number of evaluated exception cases `N` (used for total/mean context and median calculation). |
| **Formula** | `KPI-005 = median(t_1, t_2, …, t_N)` where each `t_i` is active analyst investigation minutes for exception case `i`; also report `N` and `Σ t_i`. |
| **Unit** | Minutes per exception case (median, plus count and total minutes). |
| **Measurement Scope** | Controlled evaluation sessions using designed synthetic exception scenarios (for example missing settlement, bank reference mismatch, duplicate capture, ambiguous candidate, refund deduction, timing lag); excluded are ordinary matched records and cases with no recorded investigation. |
| **Required Source Data** | Designed exception fixture set with labels; analyst session start/stop or effort log; case IDs; listed evidence used; initial disposition notes; sequence/order of cases. |
| **Measurement Frequency / Evaluation Point** | Controlled synthetic usability/workflow evaluation after implementation is available; repeated when investigation workflow changes. Not a production SLA measure in the current MVP. |
| **Interpretation and Limitations** | Synthetic scenarios and timing conditions may not reflect real operational complexity. Timing depends on task familiarity, fixture complexity, and interaction mechanism (`OQ-006`), which remains unresolved. No historical company baseline exists, and this KPI must not be used to claim real-world efficiency savings. If a manual/basic-script comparison baseline is measured, it must use the same fixtures and be reported separately. |
| **Related `BP-NNN` Entries** | `BP-005`, `BP-008`, `BP-010`, `BP-011`, `BP-015` |

### 7.3 Data Quality KPIs

#### KPI-006 — Source Data Validation Failure Rate

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-006` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-003`, `BG-004` |
| **Business Meaning** | Shows how often submitted source data fails structural validation, separating **file-level failures** from **record-level failures** so technical defects are caught before being confused with financial discrepancies. The two rates have different denominators and are reported separately. |
| **View 1 — File Validation Failure Rate** | **Supporting file-level breakdown under `KPI-006` (not a new project-wide KPI identifier).** Unit: a submitted source file declared in the input manifest. File-level validation checks include whether the file is readable, non-corrupted, has a parseable file structure/format, and contains the required top-level source/header structure under the declared validation rules. Each file receives exactly one validation result and failure reasons. |
| **File-Level Numerator / Denominator** | **Numerator:** submitted source files failing at least one declared file-level validation rule. **Denominator:** all source files declared in the submitted input manifest for that run, including files that cannot be opened or parsed. |
| **File-Level Formula** | `File Validation Failure Rate = (Submitted source files failing file-level validation ÷ Total submitted source files in the declared input manifest) × 100%`. Report raw counts by source. |
| **View 2 — Record Validation Failure Rate** | **Record-level measure under `KPI-006`.** Unit: a submitted source record extracted from a file that can be opened and parsed into record rows. Record-level validation checks include missing required fields, invalid `EGP` numeric format, unparseable timestamp, and invalid status value under declared rules. If the same record is duplicated in the submitted extract, both submitted rows are counted; export duplication is a separate technical condition and is not a financial duplicate capture. A file that cannot be parsed produces no records for this view and must **never** be silently treated as zero submitted records or as a 0% record failure rate. |
| **Record-Level Numerator / Denominator** | **Numerator:** parseable submitted source records failing at least one declared record-level structural validation rule. **Denominator:** all submitted source records extracted from parseable files across the four inputs in the declared run/period, including rejected and duplicated export rows. If any submitted file failed parsing, the record-level denominator is incomplete relative to the input manifest and the result must be reported as **partial/incomplete evidence** alongside the file-level failure, never as complete coverage. |
| **Record-Level Formula** | `Record Validation Failure Rate = (Parseable submitted source records failing record-level validation ÷ Total parseable submitted source records) × 100%`. Report raw counts by source and rule; if any file failed parsing, mark the record-level rate partial and report the unparsed file separately. |
| **Unit** | Percentage (`%`) separately for file-level and record-level rates, with raw file/record counts by source and validation rule. Do not collapse the two into one blended percentage. |
| **Measurement Scope** | Pre-reconciliation ingestion/validation stage across `Orders`, `Payments`, `Gateway Settlements`, and `Bank Transactions` exports submitted to MIZAN; evaluate file-level and record-level views separately. |
| **Required Source Data** | Submitted source files from the declared input manifest; parse/open logs; validation rule set/version; file-level and record-level validation logs; declared input manifest. |
| **Measurement Frequency / Evaluation Point** | Every validation execution/run in synthetic evaluation; per declared test dataset with intentionally valid, malformed, and unparseable files/records. |
| **Interpretation and Limitations** | A low failure rate is not inherently good if validation rules are too weak; a high rate is not a business loss metric. These measures cover structural conformance only, not financial accuracy, business meaning, or source completeness. An unparseable file is a file-level failure and must never disappear from reporting or make the record-level denominator look complete. Missing values that are structurally allowed but financially required for matching must be tracked separately and linked to completeness evidence (`KPI-007`, `OQ-021`). Validation failure can be caused by technical ingestion/export issues (`BP-011`) rather than financial events. |
| **Related `BP-NNN` Entries** | `BP-011`, `BP-012` |

#### KPI-007 — Data Completeness Evidence & Formal Sign-Off Coverage

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-007` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-003`, `BG-004` |
| **Business Meaning** | Shows whether the declared input completeness check was executed and its assessment result recorded, what that result was, and separately whether formal human sign-off exists for reconciliation inputs before Finance Operations relies on outputs. **Recording that evidence is missing is not proof that completeness evidence exists, and automated or provisional checks are not equivalent to human approval.** These states are reported separately and never treated as interchangeable. |
| **View 1 — Input Completeness Evidence Coverage (Completeness Check Execution / Assessment)** | Measures whether a declared completeness check was performed for a run/period before relying on outputs **and** whether its assessment result was recorded in a declared result category. The check may be an automated check record (for example, input manifest vs. submitted file/record counts, validation completion, recorded gaps/omissions) or a provisional synthetic-evaluation check. A run/period with no executed check or no recorded result—including merely recording that evidence is missing or that no check was performed—does **not** count as covered. It records that the check was executed and assessed; it does **not** mean the inputs are complete, every transaction is present, or a human approved them. |
| **Completeness Check Result** | Recorded separately for each assessed run/period as one of three distinct result categories: **(1) Complete according to declared checks**, **(2) Incomplete / gaps identified**, or **(3) Unable to determine / insufficient input**. Result categories are reported as separate counts and percentages among assessed runs/periods; they are never collapsed into a single completeness-success rate. A `Complete` result means only that the declared checks found no identified exception—it does not prove all source transactions are present. |
| **Evidence Coverage Numerator / Denominator** | **Numerator:** evaluated runs/periods where the declared completeness check was executed and a result was recorded in one of the three declared result categories. **Denominator:** all evaluated runs/periods in scope. Recording merely that evidence is absent, that a check was not performed, or that inputs are unavailable without an executed assessment does not enter the numerator. |
| **Evidence Coverage Formula** | `Input Completeness Evidence Coverage = (Runs/periods with executed completeness check and recorded result ÷ Total evaluated runs/periods) × 100%`. Report result-category counts (`Complete`, `Incomplete / gaps identified`, `Unable to determine / insufficient input`) separately alongside the coverage percentage. |
| **View 2 — Formal Sign-Off Coverage** | Measures whether documented formal human sign-off by the authorized role designated under the approved governance procedure exists for a run/period. The responsible role, procedure, and exact runs requiring formal sign-off remain **unresolved under `OQ-021`**; this document does not invent a person or role. Until `OQ-021` is resolved, Formal Sign-Off Coverage cannot be validly computed as 0% or 100%; it is reported as **`Not measured — blocked by OQ-021`**. `OQ-021` blocks definition and measurement of Formal Human Sign-Off only; it does **not** block provisional synthetic completeness-check execution/assessment evaluation in View 1. |
| **Sign-Off Coverage Numerator / Denominator** | To be defined only after Project Owner approval under `OQ-021`: **Numerator:** runs/periods with documented formal sign-off by the authorized role under the approved procedure. **Denominator:** runs/periods required to have formal sign-off under that approved procedure. |
| **Sign-Off Coverage Formula** | `Formal Sign-Off Coverage = (Runs/periods with documented formal sign-off by the authorized role ÷ Runs/periods required to have formal sign-off under the approved procedure) × 100%` — **definition pending `OQ-021`; not currently measured**. |
| **Unit** | Percentage (`%`) per view plus separate result-category counts; Formal Sign-Off Coverage currently reported as `Not measured — blocked by OQ-021`. |
| **Measurement Scope** | Input preparation and pre-reliance completeness controls for the four source exports; evaluate each run or declared period separately for View 1 and View 2. Synthetic evaluation can evaluate View 1 under an explicitly labelled provisional check; View 2 requires an approved governance decision under `OQ-021`. |
| **Required Source Data** | Run metadata and declared period/input manifest; declared completeness check definition/version and result records for View 1, including execution status and one of the three result categories or explicit absence/unavailable record separately; formal sign-off records and approved sign-off procedure/authorized role for View 2 once defined under `OQ-021`. |
| **Measurement Frequency / Evaluation Point** | Per run/period in synthetic evaluation for View 1; View 2 evaluated only after `OQ-021` defines the sign-off role/procedure. |
| **Interpretation and Limitations** | **Executing a check, recording its result, or having sign-off does not prove completeness.** Neither view shows that every real transaction was captured or that outputs are financially correct. Input Completeness Evidence Coverage records whether the declared check was executed and a result recorded; recording missing evidence/absence does not count as completeness evidence, and an automated `Complete` result does not prove all source transactions are present. It is not human approval and must not be described as formal sign-off. Formal Sign-Off Coverage is not measurable until the Project Owner resolves `OQ-021`; do not invent the sign-off role or claim compliance. `OQ-021` does not block provisional completeness-check execution/assessment evaluation. A 100% recorded coverage rate in View 1 can still include incomplete or undetermined results and incomplete exports. Must be read with `KPI-006` and data-quality exception outcomes. |
| **Related `BP-NNN` Entries** | `BP-011`, `BP-012`, `BP-014` |

### 7.4 Reconciliation Quality & Safety KPIs

#### KPI-008 — Unmatched Record Rate

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-008` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-001`, `BG-002`, `BG-004` |
| **Business Meaning** | Shows the share of eligible comparison units that remain explicitly unmatched after MIZAN's conservative evaluation, highlighting items needing investigation without assuming they represent loss. |
| **Exact Measurement Definition** | Number of eligible comparison units assigned the **Unmatched / Exception** disposition (no confirmed match and not left as an unresolved ambiguous candidate set) divided by the total number of eligible comparison units evaluated in the declared scope and boundary. Units with Ambiguous Candidate disposition are counted under `KPI-009`, not here. |
| **Numerator** | Eligible comparison units with Unmatched / Exception disposition. |
| **Denominator** | Total eligible comparison units evaluated at the same boundary/scope. |
| **Formula** | `KPI-008 = (Unmatched / Exception units ÷ Eligible comparison units evaluated) × 100%` |
| **Unit** | Percentage (`%`), with counts by boundary and exception category where available. |
| **Measurement Scope** | Declared adjacent boundary/boundaries within the synthetic evaluation dataset or period; `EGP` Online Card Payments only. |
| **Required Source Data** | Eligible populations; MIZAN disposition outputs with exception labels; approved eligibility and matching rule version; synthetic ground-truth labels for validation of expected vs. unexpected unmatched cases. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run and regression run; by boundary and by scenario category. |
| **Interpretation and Limitations** | **An unmatched record is not automatically a financial loss.** It may be a normal timing lag, an ineligible/abandoned order, a missing export slice, a genuine missing settlement/deposit, or a conservative refusal to guess. Unresolved eligibility (`OQ-010`, `OQ-024`) and timing rules (`OQ-022`) can change the rate. Do not target zero blindly; compare against ground truth and pair with `KPI-002`, `KPI-004`, `KPI-009`, `KPI-011`, `KPI-006`. |
| **Related `BP-NNN` Entries** | `BP-001`, `BP-002`, `BP-005`, `BP-006`, `BP-008`, `BP-010`, `BP-011`, `BP-014`, `BP-017` |

#### KPI-009 — Ambiguous Candidate Rate

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-009` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-002`, `BG-004` |
| **Business Meaning** | Shows how often multiple plausible candidate matches exist and MIZAN conservatively leaves them unresolved for human investigation instead of guessing. |
| **Exact Measurement Definition** | Number of eligible comparison units for which MIZAN identifies two or more plausible candidate counterparts meeting the declared candidate criteria and assigns **Ambiguous Candidate** disposition, divided by the total number of eligible comparison units evaluated in the declared scope and boundary. |
| **Numerator** | Eligible comparison units with Ambiguous Candidate disposition. |
| **Denominator** | Total eligible comparison units evaluated at the same boundary/scope. |
| **Formula** | `KPI-009 = (Ambiguous Candidate units ÷ Eligible comparison units evaluated) × 100%` |
| **Unit** | Percentage (`%`), with counts and candidate-set size where helpful. |
| **Measurement Scope** | Declared boundary/boundaries and evaluation dataset/period; candidate criteria version must be stated. |
| **Required Source Data** | Eligible populations; candidate-set records generated by MIZAN; declared candidate/ambiguity rule version (`OQ-004`); disposition outputs; synthetic ground-truth labels for designed ambiguous cases. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run and regression run; after any candidate-criteria change (`OQ-004`). |
| **Interpretation and Limitations** | Ambiguous Candidate is **never** counted as a Confirmed Match and is not evidence of loss. Exact ambiguity criteria and tolerances remain unresolved (`OQ-004`); changing candidate windows or criteria will change this rate, so results are only comparable under the same declared criteria. A low rate may indicate improved disambiguation evidence or overly aggressive matching; a high rate may be appropriate caution. For synthetic evaluation, distinguish true ambiguity from missing-rule ambiguity using ground truth. |
| **Related `BP-NNN` Entries** | `BP-002`, `BP-012`, `BP-013`, `BP-017` |

#### KPI-010 — Duplicate Capture Detection Coverage

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-010` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-002` |
| **Business Meaning** | Shows whether MIZAN surfaces known duplicate-capture patterns for human review, supporting detection of over-collection or duplicate settlement exposure without automatically asserting fraud or making adjustments. |
| **Exact Measurement Definition** | Number of synthetic evaluation cases labeled in ground truth as duplicate-capture cases that MIZAN surfaces with a suspected/identified duplicate-capture outcome or explicit duplicate-related exception, divided by the total number of ground-truth-labeled duplicate-capture cases in the evaluated synthetic dataset. False-positive duplicate flags and outcome details are reported separately and do not enter the numerator or denominator; they do not alter duplicate-capture coverage. If the declared synthetic fixture contains **no** ground-truth duplicate-capture cases (denominator zero), report `Not Applicable — No Ground-Truth Duplicate Cases`; do not report 0% or 100%. |
| **Numerator** | Ground-truth duplicate-capture cases surfaced by MIZAN for investigation under the declared duplicate-capture outcome criteria. |
| **Denominator** | All ground-truth-labeled duplicate-capture cases in the declared synthetic evaluation dataset. If this count is zero, `KPI-010` is reported as `Not Applicable — No Ground-Truth Duplicate Cases`. |
| **Formula** | When the denominator is greater than zero: `KPI-010 = (Labeled duplicate-capture cases surfaced ÷ Total labeled duplicate-capture cases evaluated) × 100%`. When the denominator is zero: `Not Applicable — No Ground-Truth Duplicate Cases`. |
| **Unit** | Percentage (`%`) when denominator > 0; otherwise the exact status `Not Applicable — No Ground-Truth Duplicate Cases`; raw counts and separate false-positive report are included in either case. |
| **Measurement Scope** | Designed synthetic duplicate-capture fixtures spanning `Orders ↔ Payments` and the `Payments ↔ Gateway Settlements` boundary; not real-world fraud detection. |
| **Required Source Data** | Synthetic dataset with pre-declared duplicate-capture ground-truth labels; payment attempt/capture/status records; settlement records where applicable; MIZAN exception outputs and rule version. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run on the designed duplicate-capture fixture set; regression runs after matching rule changes. |
| **Interpretation and Limitations** | Coverage on labeled synthetic fixtures does not establish real-world duplicate detection capability. Labels are designed by scenario authors; false positives must be evaluated alongside coverage because over-flagging ordinary retries as duplicates creates noise—and false-positive reporting remains separate even when there are zero ground-truth duplicate-capture cases. When no ground-truth duplicate-capture cases exist, the measure is `Not Applicable — No Ground-Truth Duplicate Cases`, not perfect or zero coverage. Detection is for human review only; MIZAN cannot issue refunds or make adjustments, and no fraud-prevention claim is made. |
| **Related `BP-NNN` Entries** | `BP-003`, `BP-004` |

#### KPI-011 — Evidence Packet Completeness Rate

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-011` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-002`, `BG-005`, `BG-006` |
| **Business Meaning** | **Evidence Packet Completeness:** shows whether each match outcome or exception packet contains the required traceable metadata and evidence fields (present, or explicitly marked unavailable with source reference) needed to document and review the outcome. It measures packet/documentation completeness, **not** whether the available financial evidence is sufficient to support a conclusion. |
| **Exact Measurement Definition** | Number of evaluated MIZAN output records (match outcomes and exceptions) whose evidence packet contains all required packet elements for their outcome type, divided by the total number of evaluated MIZAN output records. Required packet elements for evaluation are: (1) relevant source record identifier(s), (2) `EGP` amount(s), (3) relevant stage timestamp(s), (4) input snapshot/run/rule-version reference, and (5) disposition/reason code or explicit unresolved marker. Where a required source field is unavailable in the source export, the output must explicitly record the field as unavailable with its source reference rather than silently omit it. Such an explicit unavailable marker satisfies **packet completeness** only; it does not make the underlying evidence available or sufficient. |
| **Numerator** | Evaluated outputs containing every required packet element for their outcome type (including explicit "unavailable" markers where source data lacks a required value). |
| **Denominator** | All evaluated MIZAN output records (confirmed matches, unmatched exceptions, ambiguous candidates) in the declared run or audit sample. |
| **Formula** | `KPI-011 = (Outputs with complete required evidence packet ÷ Total evaluated output records) × 100%` |
| **Unit** | Percentage (`%`), with element-level counts of missing fields, explicit unavailable markers, and present values reported separately. |
| **Measurement Scope** | All evaluated match and exception outputs in the declared synthetic run/period; evaluate by boundary and outcome type. |
| **Required Source Data** | Run outputs with source links; input snapshot and rule-version metadata; evidence packet schema/required-element list; source exports to verify referenced IDs/timestamps/amounts and distinguish present from unavailable values; audit sample definition if sampling is used. |
| **Measurement Frequency / Evaluation Point** | Per synthetic evaluation run; audit/sampling review after output-format or rule changes. |
| **Distinction — Evidence Sufficiency (not measured by KPI-011)** | **Evidence Sufficiency** asks whether the evidence actually available (excluding unavailable markers) is adequate to support a stated human investigation conclusion or justify an unresolved outcome. It is a separate qualitative assessment, **not** a percentage under `KPI-011` and **not** a new project-wide KPI identifier. In synthetic evaluation it may be assessed case-by-case against a declared review rubric and designed expected-evidence sets; an explicit unavailable marker may be truthful packet documentation while available evidence remains insufficient. No numeric sufficiency target is proposed. |
| **Interpretation and Limitations** | Packet completeness does **not** prove that the matching decision or investigation conclusion is correct, does **not** demonstrate audit compliance, and does **not** establish that financial evidence is sufficient. An explicit unavailable marker can satisfy a documentation/traceability requirement while leaving a real evidence gap. This KPI measures packet traceability and explainability support only; evidence sufficiency must be reviewed separately. Required elements may evolve as domain and workflow rules mature (`OQ-025`); retained human notes and evidence-retention scope remain open (`OQ-025`, `OQ-016`). Source data may legitimately lack fields (`BP-012`); explicit unavailability markers prevent false completeness claims and must not be counted as verified or sufficient evidence. |
| **Related `BP-NNN` Entries** | `BP-006`, `BP-007`, `BP-012`, `BP-015`, `BP-016` |

#### KPI-012 — Reprocessing Consistency Rate

| Attribute | Definition |
| :--- | :--- |
| **KPI ID** | `KPI-012` (provisional document-local label) |
| **Business Goal(s) Supported** | `BG-002`, `BG-003`, `BG-005` |
| **Business Meaning** | Shows whether repeated processing of the same input snapshot under the same rule/configuration version yields stable reconciliation outcomes when compared using a defined stable unit identity that accounts for added, dropped, and regrouped outputs. |
| **Stable Outcome Identity** | Each MIZAN-generated outcome unit is keyed by a **stable outcome identity** derived from the canonical input record identifier(s), the declared boundary/comparison-unit definition, and the outcome-unit scope (for example confirmed match grouping, unmatched exception unit, or ambiguous candidate unit). The identity must be independent of output row order, run timestamp, run ID, and presentation formatting. A grouped match's identity must represent its canonical member set; if grouping changes between runs so no one-to-one identity aligns, the affected baseline and rerun units are treated as dropped and added respectively, not silently paired or omitted. |
| **Matching Output Units Between Runs** | For each rerun `r` on the identical declared input snapshot and rule/configuration version, align baseline and rerun outcome units by stable outcome identity. Matched identities are compared on outcome content: disposition/label, linked counterpart ID(s)/grouping, exception category, and ambiguous candidate set (set membership compared order-insensitively; an added, removed, or replaced candidate is a change). Identical identities with identical outcome content count as **identical**; identical identities with any changed content count as **changed**. Human-authored notes or status changes are excluded from comparison. |
| **Added, Dropped, and Changed Outputs** | **Added output:** a rerun identity absent from baseline counts in the denominator and **not** in the numerator (inconsistent). **Dropped output:** a baseline identity absent from rerun counts in the denominator and **not** in the numerator (inconsistent). **Changed output:** an identity present in both runs with different outcome content (including changed disposition, grouping, exception label, or candidate set) counts once in the denominator and **not** in the numerator. New and dropped output units must never disappear from the comparison. |
| **Exact Measurement Definition** | For each rerun `r`, form the union of baseline and rerun stable outcome identities after matching. The denominator is the number of unique outcome identities in that union: identical matched units + changed matched units + baseline-only dropped units + rerun-only added units. The numerator is the number of identical matched units. Report counts separately for identical, changed, added, and dropped categories. Report every rerun's rate and pooled counts across reruns. |
| **Numerator** | Unique outcome identities present in both baseline and rerun with identical outcome content for that rerun. |
| **Denominator** | Unique outcome identities in the union of baseline and rerun outputs for that rerun (identical matched + changed matched + baseline-only dropped + rerun-only added). |
| **Formula** | `KPI-012(r) = (Identical matched outcome units ÷ [Identical matched + Changed matched + Baseline-only dropped + Rerun-only added]) × 100%` per rerun `r`. Report per-rerun and pooled totals: `(Σ identical matched units ÷ Σ union denominator units) × 100%`. |
| **Unit** | Percentage (`%`), with raw counts of compared units and difference categories (changed, added, dropped, and affected grouping). |
| **Measurement Scope** | Controlled synthetic rerun/regression evaluation on identical immutable input snapshot and same rule/configuration version; evaluate per scenario set and overall. Stable identity mapping must be declared and validated for the fixture outputs before comparison. |
| **Required Source Data** | Declared immutable input snapshot identifier; rule/configuration version; baseline run outputs with stable identity keys; rerun outputs with stable identity keys; declared identity-mapping rule/version; deterministic run metadata. |
| **Measurement Frequency / Evaluation Point** | Regression/rerun evaluation after implementation; repeated whenever matching logic, validation, or input-processing behavior changes. |
| **Interpretation and Limitations** | This is an **intended repeatability requirement to be verified**, not a proven guarantee. Consistency does not equal correctness: a consistently wrong outcome is still wrong, so this KPI must be read with correctness/ground-truth measures such as Match Precision under `KPI-002`. Added, dropped, changed, or regrouped units increase the denominator as inconsistencies rather than disappearing; grouping changes that prevent one-to-one identity matching are reported explicitly. Results depend on frozen input snapshots, identical rule versions, validated stable identity definitions, and deterministic processing scope; environment or configuration differences must be controlled and reported. Do not claim identical inputs always produce consistent outputs until evaluation demonstrates it. |
| **Related `BP-NNN` Entries** | `BP-011`, `BP-014`, `BP-015`, `BP-016` |

---

## 8. Measurement Integrity and Safety

These rules are mandatory for how KPIs are defined, calculated, reported, and interpreted. They prevent attractive-sounding metrics from producing unsafe financial conclusions.

| Rule | Mandatory Measurement Rule | Practical Application |
| :--- | :--- | :--- |
| **1** | **Never count an ambiguous candidate as a confirmed match.** | `KPI-002` numerator includes only Confirmed Match outcomes. Ambiguous units are reported under `KPI-009` and remain unresolved for human investigation. |
| **2** | **Never treat an unmatched record as a financial loss without evidence.** | `KPI-008` reports unmatched outcomes as investigation items. Financial impact/loss labels require supporting evidence and remain subject to unresolved governance (`OQ-016`). |
| **3** | **Never assume every difference between gross captures and net payouts is an error.** | `KPI-004` subtracts only documented/evidenced fees, refunds, adjustments, batching effects, and approved timing exclusions. Undocumented components are never invented; unexplained residuals are reported with evidence status, not automatically as errors, and are reported per declared comparison boundary without unproven within-boundary or cross-boundary summation. |
| **4** | **Account for refunds, fees, adjustments, and settlement batching when measuring financial variance.** | Variance analysis decomposes gross-to-net components (subject to `OQ-012`, `OQ-014`) before labelling any residual unexplained. Missing or undocumented components are reported as insufficient evidence, never assumed. |
| **5** | **Distinguish normal timing delays from genuinely delayed or missing records using approved timing rules.** | Evaluation declares timing tolerance rules (`OQ-022`) and cutoff handling (`OQ-023`). Until approved, synthetic scenarios use explicitly labelled provisional expectations and avoid claiming real-world delay classifications. |
| **6** | **Do not measure reconciliation quality using match rate alone.** | Reporting combines `KPI-002` with `KPI-004`, `KPI-008`, `KPI-009`, `KPI-010`, `KPI-011`, and `KPI-012`. A high match rate with false positives or incomplete evidence is not reported as success. |
| **7** | **Do not count duplicate source-file ingestion as a financial duplicate capture.** | `KPI-006` tracks technical ingestion/duplication conditions separately. `KPI-010` counts only duplicate-capture cases defined at the payment/capture level with ground-truth labels. |
| **8** | **Preserve the distinction between technical data defects and genuine financial exceptions.** | Outcomes and reporting separate validation/export defects (`KPI-006`, `BP-011`, `BP-012`) from financial exceptions (`KPI-004`, `KPI-008`). Ownership of disputed classification remains unresolved (`OQ-017`). |
| **9** | **Do not claim that MIZAN prevents fraud or guarantees financial correctness.** | No KPI, target, or report may be described as fraud prevention, fraud detection assurance, or a correctness guarantee. Duplicate-capture coverage is limited to designed synthetic fixtures and human review support. |
| **10** | **Do not treat source data completeness as verified unless the relevant evidence or sign-off exists.** | `KPI-007` separates **Input Completeness Evidence Coverage** (whether a declared completeness check was executed and its result recorded, with `Complete`, `Incomplete / gaps identified`, and `Unable to determine / insufficient input` reported separately), and **Formal Sign-Off Coverage**. Recording that evidence is missing or that no check was performed is not completeness evidence; an automated/provisional check result does not prove every transaction is present or constitute human approval. `OQ-021` blocks formal sign-off role/procedure definition only, not provisional completeness-check evaluation; formal sign-off remains `Not measured — blocked by OQ-021`. |

### 8.1 Cross-KPI Interpretation Guardrails

- **Coverage vs. correctness:** `KPI-001` (Stage Record Coverage and Comparison Unit Coverage, reported separately) and `KPI-003` show whether eligible in-scope records/units were accounted for or examined; they do not show whether outcomes were right or financially complete. `KPI-001` Stage Record Coverage uses the same declared eligibility population for numerator and denominator: out-of-scope records are excluded and do not count as covered via an exclusion label, while in-scope rejected or not-applicable records remain in the denominator with their stage-level outcome. Neither view combines stage-record and comparison-unit denominators.
- **Match rate vs. precision and safety:** `KPI-002` Confirmed Match Rate measures match coverage, not correctness. Rising `KPI-002` is only favorable if the separate synthetic ground-truth Match Precision measure, `KPI-004` unexplained variance, `KPI-008` unmatched exceptions, `KPI-009` ambiguous candidates, and `KPI-011` packet completeness are acceptable and false positives are reported individually or by case.
- **Variance aggregation vs. double counting:** `KPI-004` case-level residuals are reported per declared comparison boundary and scenario category. Within a boundary, overlapping cases sharing one underlying financial exposure are not summed independently; a summed boundary `EGP` total is permissible only after a verified exposure-to-primary-unit mapping proves each exposure is counted at most once, otherwise only case-level residuals are reported. A consolidated total across boundaries requires the same proof across boundaries. Undocumented fee/refund/adjustment components are never invented.
- **Efficiency vs. rigor:** Lower `KPI-005` investigation time is not a success if it results from skipping evidence review, auto-closing unresolved cases, or weakening conservative handling of ambiguity.
- **File vs. record validation:** `KPI-006` reports File Validation Failure Rate and Record Validation Failure Rate separately. An unparseable file is a file-level failure and must never be silently treated as zero records or a 0% record failure rate.
- **Completeness check execution, result, and formal sign-off:** `KPI-007` reports Input Completeness Evidence Coverage (whether a declared check was executed and its result recorded, with `Complete`, `Incomplete / gaps identified`, and `Unable to determine / insufficient input` reported separately) and Formal Sign-Off Coverage separately. Merely recording missing evidence or an unperformed check does not count as executed completeness evidence; an automated check does not prove all transactions exist or constitute human approval. Formal sign-off is blocked by `OQ-021` and is not inferred; `OQ-021` does not block provisional completeness-check evaluation.
- **Packet completeness vs. evidence sufficiency:** `KPI-011` measures whether required metadata/evidence fields are present or explicitly marked unavailable. An unavailable marker counts for packet completeness but does not make evidence available, sufficient, correct, or audit-compliant; sufficiency requires separate qualitative review.
- **Consistency vs. correctness:** High `KPI-012` means repeated runs produced stable outputs under defined stable identity matching, with added, dropped, changed, or regrouped units counted as inconsistencies; it does not mean the stable outcome is right.
- **Synthetic vs. real-world:** Any result computed on designed synthetic fixtures demonstrates behavior only under those fixtures. It must never be presented as verified Northstar Commerce performance or universal effectiveness.

---

## 9. Proposed Scenario Targets

Every target below is a **`Proposed Scenario Target`**, `Target To Be Defined`, `Baseline Required`, or `Qualitative Acceptance Criterion` for synthetic evaluation. None is a verified baseline, industry benchmark, or claim that Northstar Commerce or MIZAN currently achieves it. Numerical precision is deliberately limited; where a target would require unresolved rules or synthetic baseline measurements, it remains unresolved rather than invented.

| KPI | Target Classification | Proposed Scenario Target / Criterion | Why Useful | How It Can Be Tested |
| :--- | :--- | :--- | :--- | :--- |
| `KPI-001` | `Proposed Scenario Target` | **On explicitly defined complete-input synthetic fixtures, 100% of eligible in-scope source records in each stage receive a recorded stage-level processing outcome, reported separately per stage; and 100% of eligible comparison units in each adjacent boundary receive a recorded boundary-level reconciliation disposition, reported separately per boundary.** Scope: only complete-input designed fixtures with pre-declared eligibility and comparison-unit mapping. Records outside approved scope are excluded from the eligible population and denominator and are not counted as covered via an exclusion label; in-scope records rejected or marked not applicable remain in the eligible population and denominator with their stage-level processing outcome. Limitation: structural accounting coverage, not match accuracy, financial correctness, or proof that stage-level and boundary-level outcomes map one-to-one; a single source record may have one stage-level processing outcome and multiple boundary-level reconciliation dispositions, and the two denominator sets must never be combined into one score. | Ensures no eligible in-scope stage record or comparison unit is silently ignored before deeper quality evaluation; fixture eligibility and unit mappings remain subject to `OQ-010`, `OQ-011`, `OQ-023`, and `OQ-024`. | Run MIZAN on synthetic fixtures with complete, well-formed inputs and declared eligibility/unit mappings; apply the same declared eligibility population to numerator and denominator; exclude out-of-scope records rather than counting exclusion labels as coverage; retain in-scope rejected/not-applicable records in the denominator; separately count eligible stage records lacking a stage-level processing outcome per stage and comparison units lacking a boundary-level disposition per boundary; do not impose one global disposition per source record. |
| `KPI-002` | `Target To Be Defined` | No numeric target is proposed for Confirmed Match Rate or the supporting Match Precision measure. A future target requires approved eligibility and Conservative Matching rules (`OQ-010`, `OQ-024`, `OQ-004`) and scenario parameters (`OQ-007`, `OQ-013`). Match Precision has no arbitrary threshold; false positives are reported individually or by case. | Avoids optimizing an arbitrary match rate or precision number before denominators, ground truth, and safe matching criteria exist. | Report Confirmed Match Rate against all eligible comparison units and, separately on synthetic fixtures, Match Precision against pre-declared ground truth with false-positive case review; define targets after baseline evaluation. |
| `KPI-003` | `Target To Be Defined` | No numeric target is proposed until gateway/account scope (`OQ-011`), refund/adjustment scope (`OQ-012`), settlement parameters (`OQ-014`), and timing rules (`OQ-022`, `OQ-023`) are approved. | Prevents setting an arbitrary settlement-bank coverage number that could misclassify normal clearing lags or split/grouped deposits. | Evaluate coverage by mapping pattern (`1:1`, `1:N`, `N:1`) on synthetic scenarios with declared timing expectations; establish baseline before target setting. |
| `KPI-004` | `Baseline Required` | Qualitative expectation: at each declared boundary, every unresolved `EGP` residual is surfaced at case level with evidence status and never auto-classified as a loss; no summed boundary total unless verified within-boundary exposure deduplication proves each underlying exposure is counted once, and no cross-boundary consolidated total unless cross-boundary deduplication is verified. A numerical threshold requires a synthetic baseline and approved interpretation of refunds, fees, adjustments, and timing (`OQ-012`, `OQ-014`, `OQ-022`). | Avoids inventing an arbitrary threshold or double-counting the same financial exposure within a boundary (`1:N`/`N:1` overlap) or across adjacent comparisons. | Run designed scenarios per boundary with known refund/fee/adjustment/timing components and verify residuals match introduced unexplained variances without counting normal components; include overlapping-case fixtures and test within-boundary and cross-boundary deduplication mappings separately. |
| `KPI-005` | `Baseline Required` | No numeric time target. A controlled synthetic baseline of analyst investigation effort must be measured first; real-world time savings targets are out of scope for the current MVP. | Investigation effort depends on scenario design, analyst familiarity, and the unresolved interface mechanism (`OQ-006`). | Time controlled synthetic exception investigations using a defined protocol; report median and distribution; compare only against identical-fixture baselines if created. |
| `KPI-006` | `Target To Be Defined` | No numeric target for either view. Evaluation verifies separately that deliberately malformed/unparseable files are surfaced as File Validation Failures (never zero-record passes) and that deliberately malformed parseable records are surfaced as Record Validation Failures; separate acceptance expectations remain unresolved pending validation rules and scenario parameters. | File and record failure rates depend on synthetic injection mix; what matters first is correct detection at each level without hiding unparseable files. | Run fixtures with known valid/malformed/unparseable files and known valid/malformed records; report file-level and record-level detection separately, flag partial record denominators when files fail parsing, and report false accepts/rejects. |
| `KPI-007` | `Qualitative Acceptance Criterion` | For every synthetic evaluation run whose outputs are relied upon, the declared provisional completeness check is either **(a)** executed (clearly labelled provisional, not approval) and its result recorded as `Complete according to declared checks`, `Incomplete / gaps identified`, or `Unable to determine / insufficient input`, or **(b)** explicitly recorded as not performed / evidence unavailable. Only **(a)** counts toward **Input Completeness Evidence Coverage**; recording absence does not count as completeness evidence, and a `Complete` automated result does not prove all transactions exist. Result categories are reported separately. **Formal Sign-Off Coverage** remains `Not measured — blocked by OQ-021` until the authorized role/procedure is approved; no numeric target or invented approver is assigned. | Ensures the coverage formula and acceptance criterion measure the same concept—executed check with recorded result—while separating result categories, evidence absence, and human approval. | Inspect run metadata, declared check execution records, and result categories for evidence coverage; report unexecuted/absent assessments separately; do not count absence as coverage and do not report formal sign-off coverage until `OQ-021` is resolved. |
| `KPI-008` | `Target To Be Defined` | No numeric target. Zero unmatched records is not a goal; unmatched exceptions should correspond to designed unmatched/timing/data scenarios and genuine exceptions without mislabelling ambiguous cases as unmatched. | Prevents hiding exceptions or pressuring conservative matching to force zero. | Compare MIZAN unmatched outcomes with synthetic ground-truth exception labels; inspect false unmatched positives and negatives. |
| `KPI-009` | `Target To Be Defined` | No numeric target; zero ambiguity is not a goal. Desired directional expectation: known ambiguous fixtures remain unresolved rather than falsely matched, while unambiguous fixtures do not become ambiguous solely due to missing rules. | Conservative Matching should prefer unresolved ambiguity over incorrect matches; target depends on final ambiguity criteria (`OQ-004`). | Evaluate declared ambiguous fixtures vs. unambiguous fixtures; inspect candidate sets and verify no ambiguous fixture is counted as Confirmed Match. |
| `KPI-010` | `Proposed Scenario Target` | **On the explicitly defined synthetic duplicate-capture fixture set, 100% of ground-truth-labeled duplicate-capture cases are surfaced for review** with either a duplicate-capture outcome or explicit duplicate-related exception. Scope: only the designed fixture set with pre-declared labels; false-positive duplicate flags are reported separately with no numeric threshold yet. If the fixture has zero ground-truth duplicate-capture cases, report `Not Applicable — No Ground-Truth Duplicate Cases`, not 0% or 100%. Limitation: fixture recall, not real-world detection or fraud-prevention coverage. | Provides a concrete, testable coverage criterion on designed fixtures without claiming real-world detection performance; duplicate-capture and related scenario definitions remain subject to `OQ-004` and `OQ-013`. | Run labeled duplicate-capture fixtures through MIZAN; compare surfaced cases to labels; report fixture coverage and list false positives individually; handle zero ground-truth cases as `Not Applicable — No Ground-Truth Duplicate Cases`. |
| `KPI-011` | `Qualitative Acceptance Criterion` | Every evaluated match or exception packet contains all required evidence elements for its outcome type, or explicitly marks a source field as unavailable with its source reference. This is **Evidence Packet Completeness only**; Evidence Sufficiency is assessed separately and qualitatively and is not awarded a numeric score or inferred from unavailable markers. | Traceability supports human review, but packet fields or unavailable markers do not establish evidence sufficiency, correctness, or audit compliance. | Audit output packets against the required-element checklist and source records; verify unavailable fields are marked rather than omitted/fabricated; assess evidence sufficiency separately with case-level qualitative review against a declared rubric where designed scenarios allow. |
| `KPI-012` | `Proposed Scenario Target` | **On explicitly defined frozen synthetic fixtures with identical input snapshot and same rule/configuration version, 100% of outcome identities in the union of baseline and rerun are identical under the defined stable outcome identity and content comparison.** Scope: output identities aligned by stable key independent of ordering/timestamps; added, dropped, changed, or regrouped units cannot be excluded and appear in the union denominator as inconsistencies. Limitation: controlled repeatability criterion only; does not establish correctness or a universal consistency guarantee. | Tests the intended repeatability requirement on controlled data while ensuring additions, drops, and regrouping are visible, without asserting a universal guarantee; stable identity and comparison-unit definitions remain subject to `OQ-004`, `OQ-010`, and `OQ-024`. | Execute baseline and repeat runs on frozen snapshots; build union of stable outcome identities; classify identical, changed, added, dropped, and grouping differences; report every difference and investigate cause. |

---

## 10. Baseline and Evaluation Strategy

### 10.1 Evaluation Without Real Company Data

Because Northstar Commerce is fictional and has no verified operational records or performance baseline, MIZAN evaluation will rely on **synthetic financial datasets with declared expected outcomes**. Evaluation must distinguish:

- **Synthetic test performance:** How MIZAN behaves on designed datasets with known labels, known exception patterns, and controlled inputs.
- **Real-world business effectiveness:** How MIZAN might perform on actual company financial records. This is **not established** by synthetic evaluation and must not be claimed from it.

No actual results are reported or invented in this document; results will exist only after implementation and evaluation are performed.

### 10.2 Synthetic Dataset Design

Synthetic evaluation fixtures should be designed to include both normal flows and specific exception patterns derived from `BP-001`–`BP-017`. Planned scenario families include:

| Scenario Family | Designed Purpose | Related BPs / KPIs |
| :--- | :--- | :--- |
| Clean normal order-to-bank flows | Baseline confirmed matches across all four stages, including `1:1` settlement-to-bank mapping. | `BP-001`–`BP-010`; `KPI-001`, `KPI-002`, `KPI-003`, `KPI-012` |
| Retries and multiple payment attempts | Distinguish failed attempts/authorizations from a single valid capture (`1:N`). | `BP-003`; `KPI-002`, `KPI-008`, `KPI-010` |
| Duplicate capture scenarios | Known duplicate successful captures for a single order, with distinct gateway IDs/timestamps. | `BP-004`, `BP-017`; `KPI-004`, `KPI-010` |
| Order-to-capture amount differences | Partial captures, multiple partial captures, and unexplained under/over-capture cases with order/fulfillment evidence. | `BP-017`; `KPI-004`, `KPI-008` |
| Refunds and partial refunds | Refund lines in same or later settlement batches, with separate `Refund ID` and partial amounts. | `BP-006`, `BP-007`; `KPI-004`, `KPI-008`, `KPI-011` |
| Gross-to-net settlement deductions | Netted fees, refunds, and documented adjustments; distinguish expected netting from unexplained variance. | `BP-007`; `KPI-004` |
| Settlement payout identification and banking patterns | Truncated/altered/omitted bank references; split (`1:N`) and grouped (`N:1`) bank credits. | `BP-008`, `BP-009`; `KPI-003`, `KPI-004` |
| Timing lags and period cutoffs | Normal clearing/posting delays across weekends/cutoffs and in-flight period-end transactions. | `BP-005`, `BP-010`, `BP-014`; `KPI-003`, `KPI-008`, `KPI-012` |
| Data defects and incomplete exports | Missing/duplicated export rows, blank references, inconsistent statuses, malformed formats. | `BP-011`, `BP-012`; `KPI-006`, `KPI-007`, `KPI-008` |
| Ambiguous candidates | Equal `EGP` amounts and close timestamps without unique cross-system references. | `BP-002`, `BP-013`; `KPI-002`, `KPI-009` |
| Unresolved evidence cases | Cases lacking enough evidence to determine root cause, testing preservation of unresolved status. | `BP-015`, `BP-016`; `KPI-005`, `KPI-011`, `KPI-012` |

### 10.3 Ground-Truth Labeling

- Each synthetic scenario should be authored with **pre-declared ground-truth labels** for expected dispositions (for example expected match relationship, expected unmatched exception, expected ambiguous candidate set, expected duplicate capture, expected timing-only difference) and expected variance components.
- Labels must be defined independently of MIZAN output so evaluation is not circular.
- Ground-truth labels should distinguish designed **genuine discrepancies** from **normal timing/data/netting conditions** and from cases intentionally left unresolved.
- Where a scenario intentionally tests missing evidence or unknown root cause, the expected label is an unresolved/insufficient-evidence outcome—not an invented cause.
- Label counts and scenario composition are synthetic design choices; they are not frequency or severity claims about a real company (`OQ-007`, `OQ-013`).

### 10.4 Repeatable Evaluation Procedure

1. Freeze the synthetic input snapshot, rule/configuration version, and declared evaluation scope/eligibility.
2. For fixture inputs, determine whether the declared completeness check was executed and record its result category (`Complete`, `Incomplete / gaps identified`, or `Unable to determine / insufficient input`), or separately record that it was not performed/evidence unavailable (`KPI-007`); never count absence as executed evidence, and record any intentional omission as part of the scenario design.
3. Run MIZAN and record every output disposition and evidence packet.
4. Compare actual outcomes with synthetic ground truth, reporting false positives (including case-level Match Precision findings under `KPI-002`), false negatives, ambiguous handling, and packet completeness/evidence-sufficiency gaps—not only aggregate rates.
5. Re-run on the identical snapshot and rule version to evaluate `KPI-012` using stable outcome identities and a union denominator that includes added, dropped, changed, and regrouped outputs.
6. Record and report results by KPI category, stage, and workflow boundary; report `KPI-004` case-level residuals separately by boundary unless within-boundary exposure-level deduplication is verified, and do not aggregate across boundaries unless cross-boundary deduplication is also verified; never present synthetic outcomes as achieved real-world performance.
7. Repeat the evaluation when rules, scope, or inputs change, preserving the previous baseline for comparison.

### 10.5 Baseline Principles

- **No pre-existing business baseline exists** for Northstar Commerce. A baseline is created only by measuring the declared synthetic evaluation fixtures after implementation.
- Synthetic baseline measurements establish comparability across MIZAN versions and rule changes; they do not establish real-world effectiveness.
- Where a KPI classification is `Baseline Required` or `Target To Be Defined`, no numerical target is invented before that baseline and the relevant Open Questions are resolved.
- If a manual or basic-script comparison baseline is later added, it must use the same fixtures, labels, and timing rules and must not be described as Northstar's actual historical performance.

---

## 11. Traceability

### 11.1 Business Goal → Business Problems

| Business Goal | Goal Title | Linked Business Problems |
| :--- | :--- | :--- |
| `BG-001` | End-to-End Financial Visibility Across Four Workflow Stages | `BP-001`, `BP-002`, `BP-003`, `BP-004`, `BP-005`, `BP-006`, `BP-007`, `BP-008`, `BP-009`, `BP-010`, `BP-017` |
| `BG-002` | Reliable and Explainable Reconciliation Outcomes | `BP-002`, `BP-003`, `BP-004`, `BP-006`, `BP-007`, `BP-013`, `BP-017` |
| `BG-003` | Reduced Manual Investigation Effort | `BP-005`, `BP-008`, `BP-010`, `BP-011`, `BP-014`, `BP-015` |
| `BG-004` | Distinguish Genuine Discrepancies from Timing, Batching, and Data Differences | `BP-001`, `BP-005`, `BP-010`, `BP-011`, `BP-012`, `BP-013`, `BP-014`, `BP-017` |
| `BG-005` | Traceable Evidence and Explainable Investigation History | `BP-015`, `BP-016` |
| `BG-006` | Controlled Human Investigation and Source Financial Integrity | `BP-012`, `BP-015`, `BP-016` |

*Note: All `BP-001`–`BP-017` are linked to at least one goal, but not every Business Problem requires a separate KPI. Some problems are addressed through governance boundaries and business requirements rather than direct automated measurement.*

### 11.2 KPI → Business Goals

| KPI ID | KPI Name | Supported Business Goal(s) |
| :--- | :--- | :--- |
| `KPI-001` | End-to-End Reconciliation Coverage | `BG-001` |
| `KPI-002` | Confirmed Match Rate | `BG-001`, `BG-002` |
| `KPI-003` | Settlement-to-Bank Reconciliation Coverage | `BG-001`, `BG-004` |
| `KPI-004` | Unexplained Financial Variance | `BG-002`, `BG-004` |
| `KPI-005` | Exception Investigation Time | `BG-003` |
| `KPI-006` | Source Data Validation Failure Rate | `BG-003`, `BG-004` |
| `KPI-007` | Data Completeness Evidence & Formal Sign-Off Coverage | `BG-003`, `BG-004` |
| `KPI-008` | Unmatched Record Rate | `BG-001`, `BG-002`, `BG-004` |
| `KPI-009` | Ambiguous Candidate Rate | `BG-002`, `BG-004` |
| `KPI-010` | Duplicate Capture Detection Coverage | `BG-002` |
| `KPI-011` | Evidence Packet Completeness Rate | `BG-002`, `BG-005`, `BG-006` |
| `KPI-012` | Reprocessing Consistency Rate | `BG-002`, `BG-003`, `BG-005` |

### 11.3 KPI → Measurement Data

| KPI ID | Primary Required Data Sources |
| :--- | :--- |
| `KPI-001` | Four-stage source records; declared eligibility rule and defined approved scope boundaries (used identically for numerator and denominator); declared comparison-unit definitions and boundary mapping; MIZAN stage-level processing-outcome logs (including rejection/not-applicable outcomes for in-scope records); boundary-level reconciliation disposition outputs; run input/rule metadata. |
| `KPI-002` | Eligibility populations; all eligible comparison units; MIZAN confirmed-match outputs; rule version; ambiguous/unmatched outputs; independent synthetic ground-truth labels for the supporting Match Precision measure. |
| `KPI-003` | Finalized settlement batch reports/payout metadata; bank transaction records; timing/cutoff rules; bank-boundary outcomes. |
| `KPI-004` | All-stage amounts; documented refund/fee/adjustment/batch records; approved timing exclusions; case evidence; ground-truth expected amounts; exposure-to-primary-unit/case mapping with verification for any within-boundary aggregation; exposure-to-boundary mapping only if cross-boundary consolidation is attempted. |
| `KPI-005` | Synthetic exception fixtures; analyst timing/effort logs; case IDs; evidence used; initial disposition notes. |
| `KPI-006` | Submitted source files from declared input manifest; open/parse logs; validation rule set/version; file-level and record-level validation logs. |
| `KPI-007` | Run metadata/input manifest; declared completeness check definition/version; check execution and result-category records (`Complete`, `Incomplete / gaps identified`, `Unable to determine / insufficient input`) or explicit absence/unavailable records; formal sign-off records and approved role/procedure only once defined under `OQ-021`. |
| `KPI-008` | Eligible populations; MIZAN exception outputs; rule version; ground-truth unmatched/exception labels. |
| `KPI-009` | Eligible populations; candidate sets; ambiguity criteria version (`OQ-004`); disposition outputs; ground-truth ambiguity labels. |
| `KPI-010` | Labeled duplicate-capture fixtures; capture/attempt/settlement records; MIZAN duplicate-related outputs. |
| `KPI-011` | Match/exception output packets; source links; input/rule metadata; packet element checklist; source records for verification; separate qualitative sufficiency rubric/review notes. |
| `KPI-012` | Frozen input snapshot identifier; rule/configuration version; baseline and rerun outputs with stable outcome-identity keys; identity-mapping rule/version; deterministic run metadata. |

### 11.4 KPI → Evaluation Method / Scenario

| KPI ID | Evaluation Method / Designed Scenario |
| :--- | :--- |
| `KPI-001` | Complete-input synthetic fixture runs; apply the declared eligible in-scope population identically to numerator and denominator, excluding out-of-scope records without counting exclusion labels as coverage and retaining in-scope rejected/not-applicable records in the denominator; report Stage Record Coverage from stage-level processing outcomes separately for each of four stages and Comparison Unit Coverage from boundary-level reconciliation dispositions separately for each of three adjacent boundaries; allow one stage-level outcome and multiple boundary-level dispositions per intermediate record; never combine denominators. |
| `KPI-002` | Per-boundary Confirmed Match Rate over all eligible comparison units; separately compute synthetic ground-truth Match Precision with case-level false-positive review. |
| `KPI-003` | Settlement-to-bank fixtures including `1:1`, split (`1:N`), grouped (`N:1`), reference mismatches, and timing lags. |
| `KPI-004` | Designed fee/refund/adjustment/batching/timing scenarios with declared components plus deliberate unexplained variances, calculated and reported separately per declared boundary and scenario category; include overlapping `1:N`/`N:1` case fixtures; test within-boundary exposure deduplication and report case-level residuals if unverified; test cross-boundary deduplication only if explicitly defined. |
| `KPI-005` | Controlled timed investigation of designed exception cases with documented protocol and separate waiting time. |
| `KPI-006` | Validation fixture runs containing known valid records and deliberately malformed/unparseable files and malformed records; report File Validation Failure Rate and Record Validation Failure Rate separately, with partial-record denominators flagged when files fail parsing. |
| `KPI-007` | Inspect run/period records for Input Completeness Evidence Coverage (executed provisional check and recorded result in one of three result categories) and report result categories separately from unexecuted/absent checks; report Formal Sign-Off Coverage separately and mark it `Not measured — blocked by OQ-021` until governance is approved; provisional completeness-check evaluation is not blocked by `OQ-021`. |
| `KPI-008` | Compare unmatched outputs against labeled normal, timing-only, data-defect, and genuine-exception scenarios. |
| `KPI-009` | Ambiguous vs. unambiguous fixtures with declared candidate criteria; verify ambiguous units remain unconfirmed. |
| `KPI-010` | Duplicate-capture fixture set with pre-declared labels; report fixture coverage and separate false-positive duplicate flags; if zero ground-truth duplicate-capture cases, report `Not Applicable — No Ground-Truth Duplicate Cases`. |
| `KPI-011` | Evidence-packet audit against required-element checklist; verify unavailable fields are explicitly marked; assess Evidence Sufficiency separately and qualitatively rather than inferring it from packet completeness. |
| `KPI-012` | Repeated runs on frozen snapshot and identical rule version; align outcome units by stable identity, take union including added/dropped/changed/regrouped units, and compare exact outcome content. |

---

## 12. Assumptions and Open Questions

### 12.1 Project Decisions and Scenario Assumptions (Inherited)

- `[Project Decision]` **Northstar Commerce** is fictional and modeled as a mid-sized Egyptian B2C e-commerce enterprise (`EGP` only).
- `[Project Decision]` **Online Card Payments through a Payment Gateway** is the sole active baseline channel; **COD** and **Direct Bank Transfers** are deferred.
- `[Project Decision]` Core workflow: **Orders → Payments → Gateway Settlements → Bank Transactions**.
- `[Project Decision]` **Finance Operations** is the primary business user; **Data Team** (`Data Engineers and Data Teams`) is the secondary technical user.
- `[Project Decision]` MIZAN is initially a **Local Developer Tool** using **Synthetic Financial Data**, structured as a **Modular Monolith**, enforcing **Conservative Matching**.
- `[Project Decision]` **Read-Only Source Integrity:** MIZAN must never automatically modify source financial records, issue refunds, post journal entries, or make financial adjustments.
- `[Assumption][ASM-002]` Northstar Commerce has no verified operational problems; all `BP-001`–`BP-017` are designed scenario cases, and all KPI results are synthetic-scenario evaluations.
- `[Assumption]` Reused assumptions `ASM-004`, `ASM-005`, and `ASM-007`–`ASM-015` from the approved business documents remain in force (physical retail goods only, illustrative order scale, baseline lifecycles, independent source systems/IDs/timestamps, completed-versus-events distinction in gateway data, net settlement batching, Finance Operations investigation role, Data Team technical role, delivery-only scope, and the hypothetical manual-tooling limitation). No new assumption IDs are introduced in this document.

### 12.2 Existing Open Questions Affecting Measurement

All existing Open Questions remain **unresolved** and are preserved with their IDs. None is marked resolved by this document. The table highlights those that materially affect KPI definitions, denominators, classification, or targets; the remaining carried questions are listed afterward.

| Open Question ID | Existing Meaning (Preserved) | Effect on Measurement / KPIs |
| :--- | :--- | :--- |
| `OQ-004` | Exact business rules, tolerance boundaries (if any), and ambiguity criteria constituting **Conservative Matching**. | Defines candidate sets, ambiguity classification, and synthetic ground-truth correctness criteria for Match Precision (`KPI-002`, `KPI-008`, `KPI-009`, `KPI-012`); numeric targets and ambiguity expectations cannot be fixed before it is resolved. |
| `OQ-006` | How Finance Operations interacts with MIZAN to review outputs and investigate exceptions. | Affects how `KPI-005` investigation sessions are conducted and how evidence packets are presented for `KPI-011`; no interface assumption is made. |
| `OQ-007`, `OQ-013` | Scenario frequency, severity, financial impact, operational consequences, and KPI parameters remain open. | Prevent inventing numeric severity/frequency/impact or KPI targets; all targets in Section 9 remain proposed/undefined as classified. |
| `OQ-010` | Which order lifecycle milestone makes an order eligible for reconciliation comparisons. | Defines the eligible order baseline and separate denominators for `KPI-001` Stage Record Coverage and Comparison Unit Coverage, `KPI-002`, `KPI-008`, and `KPI-009`; distinguishes eligible orders from abandoned/non-active ones. |
| `OQ-011` | Single vs. multiple payment gateways and `EGP` corporate bank accounts. | Affects source scope and matching complexity for `KPI-001`, `KPI-002`, and `KPI-003`. |
| `OQ-012` | Scope of cancellations, refunds, partial captures, chargebacks, and adjustment events in the initial scenario. | Affects documented components in `KPI-004` variance decomposition, expected match populations in `KPI-002`, and scenario design for partial captures/refunds. |
| `OQ-014` | Illustrative gateway settlement cadence, cutoff rules, fee structure, and payout delays. | Affects `KPI-003` and `KPI-004` by defining expected settlement/fee behavior; distinct from business timing tolerances (`OQ-022`). |
| `OQ-015` | Whether OMS is the sole internal `Orders` source or a separate accounting/ERP ledger exists. | Affects whether an additional comparison source exists and therefore the eligible populations/denominators for `KPI-001` and `KPI-002`. |
| `OQ-017` | Ownership when Finance Operations and Data Team disagree whether an issue is a technical data defect or genuine financial anomaly. | Affects accurate separation of `KPI-006` technical validation issues (file vs. record) from financial exception measures (`KPI-004`, `KPI-008`); does not resolve measurement ownership. |
| `OQ-021` | Who signs off on periodic data completeness before Finance Operations relies on a reconciliation run. | Directly governs role/procedure definition for `KPI-007` Formal Sign-Off Coverage only; it does not block provisional completeness-check execution/assessment evaluation in View 1. The formal approver and procedure cannot be assumed, so formal sign-off remains `Not measured — blocked by OQ-021`. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds distinguishing normal clearing/posting lag from delayed exceptions. | Governs timing classification in `KPI-003`, `KPI-004`, and `KPI-008`; without it, delay-related rates use declared provisional synthetic expectations only. |
| `OQ-023` | Period cutoff alignment and in-flight transaction handling across consecutive exports. | Affects coverage and unmatched rates at period edges (`KPI-001`, `KPI-003`, `KPI-008`) and evaluation period definitions. |
| `OQ-024` | Exact sequence between Order Confirmation and Payment Capture in baseline checkout. | Affects which orders/captures are expected to match and therefore denominators for `KPI-001`, `KPI-002`, `KPI-008`, and `KPI-009`; distinct from `OQ-010`. |
| `OQ-025` | Business-level investigation status and supporting notes Finance Operations should retain alongside MIZAN outputs across runs. | Affects evidence packet/reporting scope for `KPI-011` and evaluation of investigation history; no audit schema or evidence sufficiency standard is presumed. |

**Additional existing Open Questions affecting measurement indirectly:**

- `OQ-005` (synthetic dataset volume, schema shapes, and discrepancy patterns) affects synthetic fixture size, composition, and baseline sampling; no numeric target depends on it yet.
- `OQ-016` (discrepancy resolution/closure approval), `OQ-018` (source financial record change approval), `OQ-019` (delayed payout confirmation/escalation ownership), and `OQ-020` (refund/chargeback review ownership) affect human workflow and accountability around outputs but do not resolve any KPI formula; they remain preserved and unresolved.
- `OQ-003` (initial scenario operational details) and `OQ-001` (domain traceability convention) remain carried governance/discovery questions in their source documents; this document does not rely on resolving them beyond the approved foundation baseline.

**Other carried Open Questions preserved but not directly used in KPI definitions:**

- `OQ-002` (empty domain directory tracking) — documentation repository governance only.
- `OQ-008` (future payment channels COD/Direct Bank Transfers) and `OQ-009` (future multi-currency FX) — out of current MVP scope; excluded from KPI denominators.
- `OQ-001`–`OQ-003` and `OQ-004`–`OQ-025` remain tracked in `DOCUMENTATION_STANDARDS.md`, `DOCUMENTATION_INDEX.md`, `company-profile.md`, `business-context-and-operating-model.md`, `stakeholders-and-responsibilities.md`, `current-state-financial-workflow.md`, and `pain-points-and-business-problems.md`. None is resolved here.

### 12.3 New Open Question Introduced Here

| ID | Question | Context / Dependency | Target Discovery Document |
| :--- | :--- | :--- | :--- |
| `OQ-026` | **Official Identifier Convention for Business Goals and KPIs:** Which identifier prefixes and register format should govern Business Goals and KPIs project-wide? `DOCUMENTATION_STANDARDS.md` defines prefixes for `BP`, `BR`, `PR`, `ADR`, `TD`, `TC`, `ASM`, and `OQ`, but none for Business Goals or KPIs. This draft uses provisional document-local labels `BG-001`–`BG-006` and `KPI-001`–`KPI-012` solely for internal traceability, without claiming an approved project convention. | Prevents silently inventing or promoting an unapproved project-wide identifier convention; required before downstream requirements/tests cite goals or KPIs as official IDs. | `DOCUMENTATION_STANDARDS.md`, `DOCUMENTATION_INDEX.md` |

## 13. Out of Scope

- `[Out of Scope]` Business Requirements (`BR-NNN`) and Product Requirements (`PR-NNN`).
- `[Out of Scope]` Final domain reconciliation model, discrepancy taxonomy, and approved matching algorithms (`02-domain/`).
- `[Out of Scope]` Technology architecture, database schema, API/CLI/interface implementation, dashboards, or code.
- `[Out of Scope]` Implemented functionality claims, actual evaluation results, real-world Northstar Commerce baselines, industry benchmarks, or vendor comparisons.
- `[Out of Scope]` Fraud prevention, fraud assurance, or guarantees of financial correctness.
- `[Out of Scope]` **Cash on Delivery (COD)** and **Direct Bank Transfers** payment channels, and multi-currency/FX measurement.
- `[Out of Scope]` Modifying stakeholder responsibilities, approval authority, source-integrity rules, or existing decisions.

---

## 14. References

1. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Master documentation index, roadmap, project decisions, status lifecycle, and baseline assumptions/open questions (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
2. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Documentation principles, integrity rules, epistemic classifications, required structure, identifier conventions, traceability rules, and approval lifecycle (`OQ-001`–`OQ-002`).
3. [company-profile.md](./company-profile.md) (`Approved`) — Fictional Northstar Commerce profile, `EGP` Online Card Payments scope, actors, systems context, and assumptions (`ASM-002`–`ASM-006`, `OQ-008`–`OQ-013`).
4. [business-context-and-operating-model.md](./business-context-and-operating-model.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval recorded in project history and later project references; source header was not modified) — Baseline operating model, lifecycles, settlement/bank timings, and context (`ASM-007`–`ASM-009`, `OQ-010`–`OQ-015`).
5. [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval recorded in project history and later project references; source header was not modified) — Stakeholders, responsibilities, workflow handoffs, and governance boundaries (`ASM-010`–`ASM-012`, `OQ-016`–`OQ-021`).
6. [current-state-financial-workflow.md](./current-state-financial-workflow.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval recorded in project history and later project references; source header was not modified) — End-to-end baseline workflow, exceptions, timing windows, and assumptions (`ASM-013`–`ASM-014`, `OQ-022`–`OQ-024`).
7. [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) (file metadata header shows `Draft` / `Pending Review`; explicitly approved by the Project Owner in project history; source header was not modified) — Business Problem Register `BP-001`–`BP-017`, scenario assumptions including `ASM-015`, and carried `OQ-025`.
8. Planned Downstream Documents *(not yet created)*:
   - `docs/01-business/business-requirements.md`
   - `docs/02-domain/reconciliation-domain-model.md`
   - `docs/02-domain/conservative-matching-rules.md`
   - `docs/03-product/product-requirements.md`

---

## 15. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/01-business/business-goals-and-kpis.md` (`Draft` / `Pending Review`), establishing six Business Goals (`BG-001`–`BG-006`), twelve proposed KPIs (`KPI-001`–`KPI-012`) across business outcome, operational efficiency, data quality, and reconciliation quality/safety categories; exact measurement definitions, units, formulas, required data, and limitations; mandatory measurement integrity and safety rules; proposed scenario targets and classifications; synthetic baseline and evaluation strategy; traceability tables; preserved existing Open Questions; and new Open Question `OQ-026` for official Business Goal/KPI identifier conventions. No other files were modified. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Refined under Project Owner review: separated `KPI-001` Stage Record Coverage and Comparison Unit Coverage with distinct units/denominators and no blended score; clarified `KPI-002` Confirmed Match Rate denominator over all eligible comparison units and added synthetic ground-truth Match Precision as a supporting measure; scoped `KPI-004` per declared boundary to prevent cross-boundary double counting and disallowed unproven consolidation; split `KPI-006` into File Validation Failure Rate and Record Validation Failure Rate with unparseable files never treated as zero records; split `KPI-007` into Input Completeness Evidence Coverage and Formal Sign-Off Coverage with formal sign-off blocked by `OQ-021`; distinguished `KPI-011` Evidence Packet Completeness from evidence sufficiency; defined `KPI-012` stable outcome identity, added/dropped/changed unit counting, and union denominator; reviewed scenario targets for `KPI-001`, `KPI-010`, and `KPI-012`; updated traceability tables and approval-state wording in references. Preserved all `BG-001`–`BG-006`, `KPI-001`–`KPI-012`, `BP-001`–`BP-017`, assumption IDs, and Open Question IDs including `OQ-026`. Status remains `Draft` / `Pending Review`. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final consistency refinement: clarified `KPI-001` stage-level processing outcome versus boundary-level reconciliation disposition and revised View 1 numerator/denominator/formula while keeping stage and boundary views separate; extended `KPI-004` with underlying financial exposure definition, within-boundary primary-unit assignment, overlapping-case handling, deduplication verification, and case-level fallback; clarified `KPI-007` completeness-check execution/assessment, three result categories, evidence absence, and formal sign-off blocked only for definition by `OQ-021`; added `KPI-010` zero-denominator handling as `Not Applicable — No Ground-Truth Duplicate Cases`; aligned targets, traceability, integrity rules, evaluation procedure, and pain-points reference approval-state wording. Preserved all existing IDs and unresolved Open Questions. Status remains `Draft` / `Pending Review`. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final `KPI-001` eligibility consistency fix: clarified the shared `Eligible Record` definition and `KPI-001` Stage Record Coverage so records outside the approved evaluation scope are excluded from the eligible population and denominator and are not counted as covered via an exclusion label, while in-scope records rejected or marked not applicable by a declared processing rule remain in the eligible population and denominator with a recorded stage-level processing outcome. Ensured numerator and denominator use the same declared eligibility definition, preserved the distinction from boundary-level reconciliation dispositions, and aligned the `KPI-001` formula, interpretation, proposed target, traceability rows, and guardrail. No other KPI, identifier, Open Question, or file was changed. Status remains `Draft` / `Pending Review`. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | `KPI-001` formula precision fix: updated View 1 Formula numerator to explicitly require exactly one recorded stage-level processing outcome per eligible in-scope source record, matching the Section 7.1 Numerator / Denominator definition. Preserved eligibility rules, stage-level vs. boundary-level distinction, identifiers, targets, Open Questions, and all other KPIs. Status remains `Draft` / `Pending Review`. |

