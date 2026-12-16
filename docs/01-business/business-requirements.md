# Northstar Commerce — Business Requirements

## 1. Purpose

This document translates the MIZAN business problems (`BP-001`–`BP-017`) and business goals (`BG-001`–`BG-006`, provisional document-local labels) into testable **Business Requirements (`BR-NNN`)** for the fictional **Northstar Commerce** case study.

It defines what MIZAN must be able to do at a business level so that **Finance Operations** can reconcile **Orders → Payments → Gateway Settlements → Bank Transactions** conservatively, traceably, and without modifying source financial records. It does not define Product Requirements (`PR-NNN`), domain matching rules, exception taxonomies, system architecture, data schemas, APIs, user interfaces, or implementation details.

This document is a **Draft** submitted for Project Owner review. It does not approve itself, resolve any Open Question, or claim that any requirement is implemented.

## 2. Scope

**In Scope:**

- Testable business requirements (`BR-001`–`BR-023`) derived from `BP-001`–`BP-017` and aligned with `BG-001`–`BG-006` and proposed measurement concepts `KPI-001`–`KPI-012`.
- End-to-end four-stage visibility across **Orders → Payments → Gateway Settlements → Bank Transactions** in `EGP` for **Online Card Payments through a Payment Gateway** only.
- Traceability across independent source systems without assuming a universal identifier.
- Adjacent-stage reconciliation for `Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, and `Gateway Settlements ↔ Bank Transactions`.
- Explicit handling of documented `1:N` and `N:1` relationships, ambiguous candidates, unmatched items, timing differences, gross-to-net components, structural validation, completeness-check recording, evidence traceability, human investigation boundaries, run history, and read-only source integrity.
- BP → BR, BG → BR, BR → KPI, and BR → Open Questions/Constraints traceability.

**Out of Scope:**

- Product Requirements (`PR-NNN`), user stories, UI/UX specifications, or interaction designs.
- Domain matching rules, ambiguity criteria, exception taxonomies, and financial allocation rules (planned in `02-domain/`).
- Data schemas, canonical data models, data contracts, API/CLI designs, dashboard designs, application architecture, components, or technology implementation.
- Application code, tests, configuration, or deployment artifacts.
- Quantitative service levels, performance thresholds, time-savings targets, accuracy guarantees, fee percentages, settlement schedules, cutoff hours, or delay thresholds.
- **Cash on Delivery (COD)**, **Direct Bank Transfers**, and **multi-currency / FX** workflows.
- Resolving any Open Question, changing approved decisions, modifying source documents, or claiming defined approval authority for discrepancy closure, source-record corrections, refund/chargeback review, or data-completeness sign-off.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |

This document is not `Approved`. Only the Project Owner can approve it.

## 4. Context

This document builds on the approved and draft business-discovery baselines:

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`)
- [company-profile.md](./company-profile.md) (`Approved`)
- [business-context-and-operating-model.md](./business-context-and-operating-model.md)
- [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md)
- [current-state-financial-workflow.md](./current-state-financial-workflow.md)
- [pain-points-and-business-problems.md](./pain-points-and-business-problems.md)
- [business-goals-and-kpis.md](./business-goals-and-kpis.md)
- [assumptions-and-constraints.md](./assumptions-and-constraints.md)

`[Project Decision]` **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce enterprise modeled in `EGP` only for **Online Card Payments through a Payment Gateway** along **Orders → Payments → Gateway Settlements → Bank Transactions**. MIZAN is initially a **Local Developer Tool** operating on **Synthetic Financial Data** under **Conservative Matching**, serving **Finance Operations** (primary user) and the **Data Team** (secondary technical user), with **read-only source integrity** (`PD-05`–`PD-11`).

`[Verified Fact]` *(Project Discovery State)* Northstar Commerce is not a real company. All `BP-001`–`BP-017` business problems are designed scenario cases (`ASM-002`), not verified real-world incidents. No empirical company baseline, stakeholder interview, vendor contract, or financial statement exists.

> **Identifier Note:** `BG-001`–`BG-006` and `KPI-001`–`KPI-012` are **provisional document-local labels** inherited from [business-goals-and-kpis.md](./business-goals-and-kpis.md) under unresolved `OQ-026`. They are cited here for internal traceability only and are not claimed as approved project-wide identifiers. `BR-001`–`BR-023` follow the `BR-NNN` convention in [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md).

---

## 5. Main Content

### 5.1 Requirement Conventions

- Each `BR-NNN` is stable and immutable; identifiers are not renumbered or reused.
- Normative obligations use **shall**. Explanatory rationale and acceptance criteria do not introduce additional obligations beyond the stated requirement.
- Each requirement cites at least one upstream `BP-NNN`, its supporting `BG-NNN`/`KPI-NNN` links where applicable, and its governing dependencies, constraints, and unresolved Open Questions.
- Business-observable acceptance criteria describe verifiable behavior or outputs from a Finance Operations, Data Team, or audit perspective; they do not prescribe implementation.
- Unresolved rules are not invented. Where a requirement depends on an unresolved decision, the requirement states the obligation and marks the affected parameter/scope as rule-dependent.

#### Priority and Classification Convention

No numeric priority score, severity score, frequency estimate, or loss ranking is assigned because `OQ-007` and `OQ-013` remain unresolved. Every requirement in this document is classified as **`Required — Baseline`**, meaning it is necessary within the approved baseline scope and cannot be silently omitted. Qualifiers describe dependency, not optionality:

| Classification | Meaning |
| :--- | :--- |
| `Required — Baseline` | Baseline-scope obligation that can be stated without resolving a missing business parameter; exact acceptance data may still depend on listed Open Questions. |
| `Required — Baseline (rule-dependent)` | Required obligation whose exact eligibility, threshold, scope, or taxonomy parameter awaits the named Open Questions; unresolved parameters must not be invented. |
| `Required — Baseline (safety/governance)` | Required safety, integrity, or human-governance boundary; failure is not mitigated by a lower match rate. |
| `Required — Baseline (integrity guardrail)` | Required reporting/interpretation guardrail preventing misleading conclusions. |

**Owner convention:** "Primary Stakeholder / Owner" identifies the business beneficiary or technical operator responsible for the requirement's business intent in this case study. It does **not** invent formal approval or closure authority; approval ownership for discrepancies (`OQ-016`), source changes (`OQ-018`), refunds/chargebacks (`OQ-020`), data completeness sign-off (`OQ-021`), and related boundaries remains unresolved.

### 5.2 Requirement Register

| ID | Requirement Title | Primary Stakeholder / Owner | Classification & Priority | Primary BP(s) |
| :--- | :--- | :--- | :--- | :--- |
| `BR-001` | End-to-End Four-Stage Reconciliation Coverage | Finance Operations / Data Team | Required — Baseline (rule-dependent) | `BP-001`–`BP-010`, `BP-014`, `BP-017` |
| `BR-002` | Traceable Record Linkage Without a Universal Identifier | Finance Operations / Data Team | Required — Baseline | `BP-002`, `BP-008`, `BP-012`, `BP-015` |
| `BR-003` | Orders-to-Payments Reconciliation and Payment-Event Distinction | Finance Operations | Required — Baseline (rule-dependent) | `BP-001`, `BP-002`, `BP-003` |
| `BR-004` | Multiple Payment Attempts and Duplicate Capture Identification | Finance Operations | Required — Baseline | `BP-003`, `BP-004` |
| `BR-005` | Order-to-Capture Amount Comparison Including Partial and Multiple Captures | Finance Operations | Required — Baseline (rule-dependent) | `BP-004`, `BP-017` |
| `BR-006` | Payments-to-Gateway Settlements Reconciliation | Finance Operations | Required — Baseline (rule-dependent) | `BP-005`, `BP-006` |
| `BR-007` | Refund and Settlement-Deduction Traceability | Finance Operations | Required — Baseline (rule-dependent) | `BP-006` |
| `BR-008` | Gross-to-Net Settlement Decomposition Using Documented Components | Finance Operations | Required — Baseline (rule-dependent) | `BP-006`, `BP-007` |
| `BR-009` | Settlement-to-Bank Payout Identification With Limited Bank References | Finance Operations | Required — Baseline | `BP-008` |
| `BR-010` | Settlement-to-Bank Mapping Patterns (`1:1`, `1:N`, `N:1`) | Finance Operations | Required — Baseline (rule-dependent) | `BP-009` |
| `BR-011` | Timing Differences versus Unexplained Variances | Finance Operations | Required — Baseline (rule-dependent) | `BP-005`, `BP-010`, `BP-014` |
| `BR-012` | Period Cutoff and In-Flight Transaction Handling | Finance Operations / Data Team | Required — Baseline (rule-dependent) | `BP-014` |
| `BR-013` | Conservative Handling of Ambiguous Candidates | Finance Operations | Required — Baseline (rule-dependent; safety) | `BP-002`, `BP-013` |
| `BR-014` | Explicit Unmatched and Exception Outcomes | Finance Operations | Required — Baseline (safety) | `BP-001`, `BP-005`, `BP-008`, `BP-010`, `BP-014`, `BP-017` |
| `BR-015` | Structural Input File and Record Validation | Data Team | Required — Baseline | `BP-011`, `BP-012` |
| `BR-016` | Input Completeness Check Execution and Result Recording | Data Team / Finance Operations | Required — Baseline (rule-dependent for formal sign-off) | `BP-011`, `BP-012`, `BP-014` |
| `BR-017` | Traceable Evidence Packets and Consolidated Investigation View | Finance Operations | Required — Baseline | `BP-015`, `BP-016` |
| `BR-018` | Run History, Repeatability, and Controlled Reprocessing | Data Team / Finance Operations | Required — Baseline | `BP-011`, `BP-014`, `BP-015`, `BP-016` |
| `BR-019` | Human Investigation Support and Unresolved Case Transparency | Finance Operations | Required — Baseline (safety/governance) | `BP-015`, `BP-016` |
| `BR-020` | Read-Only Source Financial Integrity | Finance Operations / Data Team | Required — Baseline (safety/governance) | `BP-012`, `BP-016` |
| `BR-021` | Separation of Finance Operations and Data Team Responsibilities | Finance Operations / Data Team | Required — Baseline (governance) | `BP-011`, `BP-012`, `BP-015`, `BP-016` |
| `BR-022` | Reporting Limitations, Evidence Gaps, and Interpretation Guardrails | Finance Operations | Required — Baseline (integrity guardrail) | `BP-002`, `BP-006`, `BP-007`, `BP-011`, `BP-012`, `BP-013`, `BP-016`, `BP-017` |
| `BR-023` | Preservation of Documented `1:N` and `N:1` Relationships | Finance Operations / Data Team | Required — Baseline | `BP-003`–`BP-006`, `BP-009`, `BP-013`, `BP-015` |

### 5.3 Detailed Business Requirements

#### BR-001 — End-to-End Four-Stage Reconciliation Coverage

- **Requirement:** MIZAN **shall** account for eligible in-scope source records across all four workflow stages—**Orders**, **Payments**, **Gateway Settlements**, and **Bank Transactions**—and for eligible comparison units at all three adjacent boundaries—**Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions**—by recording exactly one stage-level processing outcome per eligible in-scope source record (processed successfully, rejected with reason, or marked not applicable by a declared processing rule) and exactly one boundary-level reconciliation disposition per eligible comparison unit (Confirmed Match, Unmatched / Exception, or Ambiguous Candidate), reported separately for each stage and boundary.
- **Business Rationale:** Prevents eligible records or comparison units from being silently ignored and provides the end-to-end visibility required by `BG-001`. Separating stage-level processing from boundary-level disposition avoids imposing one global reconciliation state on intermediate records such as Payments.
- **Primary Stakeholder / Owner:** Finance Operations (business review); Data Team (input/run support).
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly required by `PD-05` and `BG-001`; eligibility, comparison-unit definition, and period scope depend on `OQ-010`, `OQ-011`, `OQ-023`, `OQ-024`, and matching rules under `OQ-004`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-001`–`BP-010`, `BP-014`, `BP-017`; BG: `BG-001`; KPI: `KPI-001`.
- **Business-Observable Acceptance Criteria:**
  1. For declared complete-input synthetic fixtures, every eligible in-scope record at each of the four stages appears with exactly one recorded stage-level processing outcome.
  2. Every eligible comparison unit at each declared adjacent boundary appears with exactly one recorded boundary-level disposition.
  3. Stage Record Coverage and Comparison Unit Coverage are reported separately; stage and boundary denominators are never combined into one blended score.
  4. Out-of-scope records are excluded from the eligible population and are never counted as covered solely because an exclusion label was recorded; in-scope rejected or not-applicable records remain in the eligible population with their stage-level processing outcome.
  5. One source record may have one stage-level processing outcome and participate in zero, one, or multiple boundary-level dispositions without contradiction.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-010`, `OQ-011`, `OQ-023`, `OQ-024`; `PD-05`–`PD-07`, `PD-10`; `CN-01`, `CN-02`, `CN-04`, `CN-11`; `ASM-008`, `ASM-009`, `ASM-013`, `ASM-014`.

#### BR-002 — Traceable Record Linkage Without a Universal Identifier

- **Requirement:** MIZAN **shall** preserve traceable references between every match, exception, or ambiguous output and the originating source record(s) and linked counterpart record(s) using the identifiers, source references, timestamps, amounts, and batch membership available under approved evidence rules; MIZAN **shall not** require, assume, or fabricate a universal cross-system identifier across stages, and **shall** explicitly mark a required reference field as unavailable with its source reference when the source export lacks it rather than silently omitting it or inventing a link.
- **Business Rationale:** The OMS, Payment Gateway, and Bank are independent systems whose identifiers and timestamps differ (`ASM-013`), and bank narratives may truncate or omit settlement batch references (`BP-008`). Traceability to the actual source records is necessary for investigation and auditability even without a shared universal key.
- **Primary Stakeholder / Owner:** Finance Operations (evidence review); Data Team (source export/reference handling).
- **Priority and Classification:** `Required — Baseline` — directly implements `BG-001`/`BG-005` traceability within `ASM-013`; required regardless of unresolved matching criteria. No numeric priority score is assigned.
- **Traceability:** BP: `BP-002`, `BP-008`, `BP-012`, `BP-015`; BG: `BG-001`, `BG-005`; KPI: `KPI-011`.
- **Business-Observable Acceptance Criteria:**
  1. Every evaluated output packet identifies the relevant source record(s) and stage(s) it relied on, or explicitly records the field as unavailable with its source reference.
  2. No outcome requires or claims a universal cross-system identifier; links rely only on available source evidence and declared rules.
  3. Missing, truncated, or malformed references produce traceable unresolved/unavailable evidence rather than an inferred specific record link.
  4. Output links can be followed back to the exact source record IDs, amounts, and timestamps when those values exist in source exports.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-011`, `OQ-023`, `OQ-025`; `PD-11`; `CN-01`, `CN-02`, `CN-08`; `ASM-013`.

#### BR-003 — Orders-to-Payments Reconciliation and Payment-Event Distinction

- **Requirement:** MIZAN **shall** compare eligible Orders against Payments while preserving the distinction among payment attempts, authorizations, captures, and refunds; **shall** surface orders that lack a successful captured payment, payment records that lack a reliable order link, and multiple payment attempts associated with one order; and **shall not** treat an attempt, authorization, or refund as a captured payment or as proof of settled cash.
- **Business Rationale:** Addresses `BP-001`, `BP-002`, and `BP-003`. Abandoned checkouts, declined attempts, expired authorizations, and legitimately uncollected orders look similar unless payment event statuses are kept distinct and order eligibility rules are declared.
- **Primary Stakeholder / Owner:** Finance Operations.
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly supports `BG-001`/`BG-002` Orders↔Payments visibility; eligible order milestone and checkout capture sequence depend on `OQ-010` and `OQ-024`, and matching/candidate criteria depend on `OQ-004`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-001`, `BP-002`, `BP-003`; BG: `BG-001`, `BG-002`, `BG-004`; KPI: `KPI-002`, `KPI-008`, `KPI-009`.
- **Business-Observable Acceptance Criteria:**
  1. Under declared eligibility and sequence rules, orders with no captured payment are surfaced separately from non-eligible or abandoned/non-active orders.
  2. Payment attempts, authorizations, captures, and refunds are distinguishable in outputs; authorization-only attempts are never counted as captured money.
  3. Gateway payment records that cannot be reliably linked to an order are surfaced for review rather than assigned to a guessed order.
  4. Multiple attempts for one order do not, by themselves, misstate the order's captured payment status.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-010`, `OQ-012`, `OQ-015`, `OQ-024`; `PD-05`, `PD-10`; `CN-01`, `CN-02`, `CN-07`, `CN-08`; `ASM-007`, `ASM-008`, `ASM-013`.

#### BR-004 — Multiple Payment Attempts and Duplicate Capture Identification

- **Requirement:** MIZAN **shall** preserve the linked `1:N` history of payment attempts for an order and **shall** surface, for human review, cases where more than one successful capture is recorded for a single order; it **shall not** equate multiple attempts with duplicate capture and **shall not** automatically assert fraud, issue a refund, or make a financial adjustment when duplicate captures are suspected.
- **Business Rationale:** Addresses `BP-003` and `BP-004`. Distinct gateway transaction IDs and timestamps can hide duplicate captures from naive one-to-one comparisons, while failed retries must not be misread as duplicate charges.
- **Primary Stakeholder / Owner:** Finance Operations (business review); Payment Gateway / Northstar Commerce follow-up outside MIZAN where applicable.
- **Priority and Classification:** `Required — Baseline` — baseline visibility and review obligation under `PD-05`, `PD-10`, and `PD-11`; candidate criteria and duplicate-capture labels remain subject to `OQ-004` and `OQ-012`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-003`, `BP-004`; BG: `BG-001`, `BG-002`; KPI: `KPI-010`.
- **Business-Observable Acceptance Criteria:**
  1. The complete attempt history linked to an order remains visible, including declines, timeouts, retries, authorizations, and captures where represented in source data.
  2. A fixture with multiple failed attempts and one successful capture is not surfaced as a duplicate capture.
  3. A fixture with two or more successful captures for one order surfaces the duplicate-capture case for human review with all relevant capture IDs, timestamps, and settlement context where available.
  4. Suspected duplicate captures are never automatically refunded, written off, or closed; false-positive duplicate flags are separately reportable.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-012`, `OQ-020`; `PD-10`, `PD-11`; `CN-06`, `CN-07`; `ASM-008`.

#### BR-005 — Order-to-Capture Amount Comparison Including Partial and Multiple Captures

- **Requirement:** MIZAN **shall** compare the total captured `EGP` amount associated with an order against the order total or other declared expected amount, examining multiple captures for the same order together and surfacing under-capture, over-capture, partial capture, and multiple-partial-capture differences; it **shall** distinguish differences supported by documented order, fulfillment, or adjustment evidence from unexplained differences and **shall** report unexplained residual amounts without inventing a cause or rule.
- **Business Rationale:** Addresses `BP-017` and related duplicate-capture amount effects in `BP-004`. Partial captures and documented adjustments can be legitimate, while unexplained variance may reflect data or capture defects; comparing only a single capture or assuming every difference is an error produces unsafe conclusions.
- **Primary Stakeholder / Owner:** Finance Operations (business review); Data Team (data inconsistency investigation).
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly supports `BG-001`/`BG-002`/`BG-004`; approved partial-capture, refund, and adjustment scope remains unresolved under `OQ-012`, and eligible matching criteria under `OQ-004`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-004`, `BP-017`; BG: `BG-001`, `BG-002`, `BG-004`; KPI: `KPI-002`, `KPI-004`, `KPI-008`.
- **Business-Observable Acceptance Criteria:**
  1. For each evaluated order, outputs show order total, associated captured amount(s), and the difference; multiple captures are summed and examined together.
  2. Partial-capture and multiple-partial-capture cases preserve each capture's amount and the combined comparison against the order.
  3. Documented order changes or fulfillment evidence are shown separately from unexplained variance; no undocumented adjustment is assumed to explain a difference.
  4. Unexplained order-to-capture variance is surfaced with evidence status and is not automatically labeled an error, loss, unpaid order, or duplicate-paid order.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-012`; `PD-10`; `CN-07`, `CN-08`; `ASM-007`, `ASM-008`.

#### BR-006 — Payments-to-Gateway Settlements Reconciliation

- **Requirement:** MIZAN **shall** compare captured payments and settlement-report constituent items across the **Payments ↔ Gateway Settlements** boundary and **shall** surface captured payments not found in expected settlement batches as well as settlement items that cannot be traced to a payment or refund record; it **shall** preserve the distinction between capture and settlement and **shall** present missing or delayed-settlement candidates for investigation without concluding financial loss or root cause.
- **Business Rationale:** Addresses `BP-005` and supports `BP-006`. A capture is not settled cash until it enters a gateway settlement batch, and exact gateway cutoffs and delay parameters remain unresolved (`OQ-014`, `OQ-022`).
- **Primary Stakeholder / Owner:** Finance Operations (initial assessment); Payment Gateway escalation ownership remains under `OQ-019`.
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly required by `BG-001`/`BG-004` and baseline workflow `PD-05`; exact expected-settlement eligibility and timing interpretation depend on `OQ-011`, `OQ-014`, and `OQ-022`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-005`, `BP-006`; BG: `BG-001`, `BG-004`; KPI: `KPI-001`, `KPI-002`, `KPI-008`, `KPI-011`.
- **Business-Observable Acceptance Criteria:**
  1. Captured payments appearing in settlement batches are linked with traceable evidence; captures absent from expected settlement batches are surfaced explicitly as unmatched/delayed candidates.
  2. Settlement batch lines that lack a traceable payment or refund source are surfaced rather than ignored.
  3. Settlement batch membership is represented as a grouping of many payment/refund lines (`N:1`) rather than assumed one-to-one.
  4. Outputs do not label a captured payment as missing due to export omission versus gateway delay without evidence; unresolved causes remain unresolved.
- **Dependencies, Constraints, and Open Questions:** `OQ-011`, `OQ-014`, `OQ-019`, `OQ-022`; `PD-05`, `PD-10`; `CN-07`, `CN-08`; `ASM-009`, `ASM-013`.

#### BR-007 — Refund and Settlement-Deduction Traceability

- **Requirement:** MIZAN **shall** trace each represented full or partial refund from its refund record to the original capture/order where linking evidence exists and to the settlement batch deduction in which it appears, including later batches; it **shall** preserve refund identifier, amount, timing, and batch context, and where link evidence or scope is insufficient **shall** surface the refund or deduction as unmatched or ambiguous rather than forcing a link or financial adjustment.
- **Business Rationale:** Addresses `BP-006`. Refunds may appear as negative offsets in a later settlement batch with a separate `Refund ID` and partial amount, making commercial returns difficult to align with settlement deductions. Refund and adjustment scope and review ownership remain open under `OQ-012` and `OQ-020`.
- **Primary Stakeholder / Owner:** Finance Operations; review ownership for refunds/chargebacks remains under `OQ-020`.
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — required wherever refunds are in approved scope; the exact refund/adjustment boundary depends on `OQ-012`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-006`; BG: `BG-001`, `BG-002`; KPI: `KPI-004`, `KPI-011`, `KPI-008`.
- **Business-Observable Acceptance Criteria:**
  1. For same-batch and later-batch full refund fixtures, outputs link the refund record to the original capture/order evidence where available and to the batch deduction.
  2. Partial refunds show the refund amount relative to the original captured amount without forcing full-amount equivalence.
  3. Unlinked or ambiguous refund deductions are surfaced for human review and are not assigned to an arbitrary capture or order.
  4. No refund is issued or modified, and no undocumented refund or adjustment is invented to explain a settlement difference.
- **Dependencies, Constraints, and Open Questions:** `OQ-012`, `OQ-020`; `PD-10`, `PD-11`; `CN-06`, `CN-07`, `CN-08`; `ASM-008`, `ASM-009`.

#### BR-008 — Gross-to-Net Settlement Decomposition Using Documented Components

- **Requirement:** MIZAN **shall** present, for each evaluated settlement batch, the gross captured amount, documented refunds, documented gateway fees, documented adjustments where included in approved scope, and net payout separately; it **shall** account for gross-to-net differences only using documented or evidenced components and approved rules and **shall** report any remaining residual as unexplained or insufficient evidence rather than assuming an error, loss, or undocumented fee.
- **Business Rationale:** Addresses `BP-007` and `BP-006`. Settlement net payouts normally differ from gross captures because of netted fees, refunds, and possible adjustments (`ASM-009`), but fee structures and adjustment scope are unresolved (`OQ-012`, `OQ-014`); undocumented deductions must not be invented.
- **Primary Stakeholder / Owner:** Finance Operations; Payment Gateway provides settlement-report breakdown outside MIZAN.
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly required by `BG-002`/`BG-004`; component types, fee rules, and adjustment scope depend on `OQ-012` and `OQ-014`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-006`, `BP-007`; BG: `BG-001`, `BG-002`, `BG-004`; KPI: `KPI-004`.
- **Business-Observable Acceptance Criteria:**
  1. Batch summaries show gross captured amount, documented refunds, documented fees, documented adjustments (when in scope), and net payout as distinct values.
  2. Differences explained by documented/evidenced components are separated from residuals that remain unexplained.
  3. Gross-to-net difference is not automatically labeled an error, loss, or missing cash.
  4. No fee percentage, fee type, reserve rule, adjustment type, or settlement schedule is invented when absent from approved parameters and source evidence.
- **Dependencies, Constraints, and Open Questions:** `OQ-012`, `OQ-014`; `CN-08`, `CN-09`; `ASM-009`.

#### BR-009 — Settlement-to-Bank Payout Identification With Limited Bank References

- **Requirement:** MIZAN **shall** compare finalized gateway settlement batch net payouts against bank transactions using available references, amounts, dates, and account context under approved evidence rules; it **shall not** require bank narratives to contain the gateway settlement batch ID or individual order IDs and **shall** surface settlement payouts and bank credits that cannot be reliably linked for investigation.
- **Business Rationale:** Addresses `BP-008`. Bank statement references may be truncated, altered, formatted differently, or omit the gateway batch ID (`ASM-013`); demanding a shared textual reference would create false unmatched results.
- **Primary Stakeholder / Owner:** Finance Operations; Bank/Payment Gateway follow-up remains subject to unresolved escalation ownership (`OQ-019`).
- **Priority and Classification:** `Required — Baseline` — directly required by `BG-001`/`BG-004` and baseline workflow `PD-05`; gateway/account scope depends on `OQ-011`, matching evidence on `OQ-004`, and timing on `OQ-022`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-008`; BG: `BG-001`, `BG-004`; KPI: `KPI-003`, `KPI-008`, `KPI-011`.
- **Business-Observable Acceptance Criteria:**
  1. A fixture with a bank narrative that differs from, truncates, or omits the settlement batch ID is evaluated using available evidence without requiring the missing batch ID.
  2. Finalized settlement payouts with no corresponding bank transaction are surfaced as unmatched exceptions.
  3. Bank credits with no traceable settlement payout are surfaced as unmatched for review.
  4. Missing or ambiguous bank references are explicitly recorded; no bank narrative or reference is fabricated, and a missing bank record is not labeled financial loss.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-011`, `OQ-019`, `OQ-022`; `PD-05`, `PD-10`; `CN-07`, `CN-08`; `ASM-013`, `ASM-009`.

#### BR-010 — Settlement-to-Bank Mapping Patterns (`1:1`, `1:N`, `N:1`)

- **Requirement:** MIZAN **shall** evaluate settlement-to-bank relationships across `1:1`, split (`1:N`), and grouped (`N:1`) deposit patterns using approved evidence and rules; it **shall not** fail solely because a bank credit does not equal one settlement payout or a settlement payout does not equal one bank credit, and it **shall** leave unsupported or ambiguous combinations unconfirmed.
- **Business Rationale:** Addresses `BP-009`. Simple one-to-one checks produce false missing-deposit flags when a payout is split into multiple bank credits or multiple settlement payouts are grouped into one bank credit.
- **Primary Stakeholder / Owner:** Finance Operations.
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly required by `BG-001`/`BG-004`; exact combination/evidence criteria and account scope depend on `OQ-004`, `OQ-011`, and related approved rules. No numeric priority score is assigned.
- **Traceability:** BP: `BP-009`; BG: `BG-001`, `BG-004`; KPI: `KPI-002`, `KPI-003`, `KPI-004`, `KPI-009`.
- **Business-Observable Acceptance Criteria:**
  1. Designed `1:1`, `1:N`, and `N:1` settlement-to-bank fixtures are each evaluated under declared rules and reported by mapping pattern.
  2. A split payout can be matched to multiple bank credits and grouped settlement batches to one bank credit only when supporting evidence and declared rules confirm the mapping.
  3. Outputs preserve the composition of each mapping group (which settlement batch(es) relate to which bank credit(s)).
  4. Candidate mappings that cannot be disambiguated are assigned Ambiguous Candidate and never counted as Confirmed Match.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-011`, `OQ-022`; `PD-10`; `CN-07`; `ASM-009`, `ASM-013`. See source-gap note in Section `6.4` regarding the summary wording in `company-profile.md` §5.4.

#### BR-011 — Timing Differences versus Unexplained Variances

- **Requirement:** MIZAN **shall** track the distinct stage timestamps—`Order Created At`, `Payment Captured At`, `Settlement Date`, `Bank Posting Date`, and `Data Ingestion Time`—separately and **shall** classify a difference as a timing-related condition only under declared timing tolerances or cutoff rules; it **shall** distinguish differences within declared timing expectations from unexplained or delayed exceptions and **shall not** equate calendar-date differences with missing money.
- **Business Rationale:** Addresses `BP-005`, `BP-010`, and `BP-014`. Orders, captures, settlement batches, and bank postings occur on different dates across cutoffs, clearing lags, and Egyptian weekends/holidays; exact gateway parameters and business timing tolerances remain unresolved (`OQ-014`, `OQ-022`, `OQ-023`).
- **Primary Stakeholder / Owner:** Finance Operations.
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly supports `BG-003`/`BG-004`; timing tolerances depend on `OQ-022` and gateway parameters on `OQ-014`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-005`, `BP-010`, `BP-014`; BG: `BG-003`, `BG-004`; KPI: `KPI-003`, `KPI-004`, `KPI-008`.
- **Business-Observable Acceptance Criteria:**
  1. Outputs display the relevant stage timestamps separately and never collapse them into a single date.
  2. Timing classifications reference a declared, versioned timing/cutoff rule or an explicitly labeled provisional synthetic expectation.
  3. A difference inside a declared timing expectation is distinguishable from one that exceeds it or cannot be assessed; the label does not assert real-world delay policy where rules are provisional.
  4. Data Ingestion Time is not treated as a financial event timestamp, and equal calendar dates are not required for a match or used alone to declare a missing record.
- **Dependencies, Constraints, and Open Questions:** `OQ-014`, `OQ-019`, `OQ-022`, `OQ-023`; `CN-08`; `ASM-009`, `ASM-014`.

#### BR-012 — Period Cutoff and In-Flight Transaction Handling

- **Requirement:** MIZAN **shall** retain declared evaluation-period, input-snapshot, and cutoff context for each run and **shall** identify records near period boundaries whose downstream counterpart may fall in a later period; where approved cutoff rules or declared cross-period data support it, MIZAN **shall** surface such items as in-flight candidates rather than declaring them missing, and otherwise **shall** preserve them as unresolved.
- **Business Rationale:** Addresses `BP-014`. Transactions near day-end or month-end can appear in an earlier-stage export while settlement or bank posting appears in the following period; isolated single-period checks create recurring false discrepancies. Cutoff handling remains unresolved under `OQ-023`.
- **Primary Stakeholder / Owner:** Finance Operations; Data Team (period/export preparation).
- **Priority and Classification:** `Required — Baseline (rule-dependent)` — directly supports `BG-003`/`BG-004`; cutoff and cross-period alignment depend on `OQ-023` and timing tolerances on `OQ-022`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-014`; BG: `BG-003`, `BG-004`; KPI: `KPI-001`, `KPI-003`, `KPI-008`.
- **Business-Observable Acceptance Criteria:**
  1. Each run/output identifies its declared period, input snapshot, and cutoff/scope context.
  2. A period-edge capture that settles or posts in a declared next period is not mislabeled missing when cross-period evidence establishes the continuation.
  3. When cross-period data or approved cutoff rules are unavailable, the item remains explicitly unresolved rather than forced into a missing-record conclusion.
  4. Period-edge conditions are separated from unrelated unexplained variance in reporting.
- **Dependencies, Constraints, and Open Questions:** `OQ-022`, `OQ-023`; `CN-08`; `ASM-009`, `ASM-011`.

#### BR-013 — Conservative Handling of Ambiguous Candidates

- **Requirement:** MIZAN **shall** apply **Conservative Matching**: when two or more plausible candidate counterparts satisfy declared candidate criteria and available evidence does not disambiguate them, MIZAN **shall** assign **Ambiguous Candidate** and leave the case unconfirmed for human review; it **shall** preserve the candidate set and supporting evidence, **shall never** count an Ambiguous Candidate as a Confirmed Match, and **shall not** select a candidate arbitrarily.
- **Business Rationale:** Addresses `BP-013` and unlinked payment risk in `BP-002`. Forced matches based only on equal amounts and nearby dates can hide missing records or duplicate captures; a lower match rate may reflect correct conservative restraint. Exact ambiguity criteria remain open under `OQ-004`.
- **Primary Stakeholder / Owner:** Finance Operations (human review).
- **Priority and Classification:** `Required — Baseline (rule-dependent; safety)` — required safety principle under `PD-10` and `CN-07`; candidate criteria and tolerances depend on `OQ-004`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-002`, `BP-013`; BG: `BG-002`, `BG-004`; KPI: `KPI-002`, `KPI-009`.
- **Business-Observable Acceptance Criteria:**
  1. A fixture with two or more plausible candidates and no sufficient disambiguating evidence receives Ambiguous Candidate with all candidate relationships listed.
  2. No arbitrary first-match selection occurs, and ambiguous cases are excluded from Confirmed Match counts and `KPI-002` numerator.
  3. The ambiguity decision references the declared candidate/ambiguity rule version.
  4. Candidate sets and their supporting evidence remain available to Finance Operations for review.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`; `PD-10`; `CN-07`; `ASM-013`, `ASM-014`.

#### BR-014 — Explicit Unmatched and Exception Outcomes

- **Requirement:** MIZAN **shall** record every eligible comparison unit that is not a Confirmed Match and not an Ambiguous Candidate as **Unmatched / Exception** with an explicit reason category or unresolved marker under declared rules; it **shall** preserve unresolved cases transparently, **shall** not automatically classify an unmatched record or missing bank record as a loss or a confirmed root cause, and **shall** not auto-close or write off exceptions.
- **Business Rationale:** Addresses `BP-001`, `BP-005`, `BP-008`, `BP-010`, `BP-014`, and `BP-017`. Unmatched items require human investigation and may reflect timing, export gaps, eligibility, or genuine anomalies; formal closure and escalation ownership remain under `OQ-016`–`OQ-020`.
- **Primary Stakeholder / Owner:** Finance Operations.
- **Priority and Classification:** `Required — Baseline (safety)` — directly required by `BG-006` and measurement integrity rules; reason taxonomy and closure approval depend on unresolved `OQ-004`, `OQ-016`, and related questions. No numeric priority score is assigned.
- **Traceability:** BP: `BP-001`, `BP-005`, `BP-008`, `BP-010`, `BP-014`, `BP-017`; BG: `BG-001`, `BG-002`, `BG-004`, `BG-006`; KPI: `KPI-008`, `KPI-011`.
- **Business-Observable Acceptance Criteria:**
  1. No eligible comparison unit is silently omitted: each has a Confirmed Match, Unmatched / Exception, or Ambiguous Candidate disposition.
  2. Every Unmatched / Exception output includes an explicit reason category or unresolved marker plus supporting evidence.
  3. Missing records, unmatched records, and timing differences are not automatically labeled financial loss or confirmed root cause.
  4. Unresolved exceptions remain open for human investigation and are never automatically closed, accepted, or adjusted by MIZAN.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-016`, `OQ-019`, `OQ-022`; `PD-10`, `PD-11`; `CN-05`, `CN-06`, `CN-07`; `ASM-010`, `ASM-014`.

#### BR-015 — Structural Input File and Record Validation

- **Requirement:** MIZAN **shall** structurally validate each submitted source file declared in the run input manifest and each parseable source record under declared validation rules, covering file readability/parseability/required top-level structure/header and record required fields, valid `EGP` numeric format, parseable timestamps, and valid status values; it **shall** report file-level and record-level validation results separately, record an unparseable file as a file-level failure, and never silently treat it as zero records or a 0% record failure rate.
- **Business Rationale:** Addresses `BP-011` and `BP-012`. Export omissions, duplicated rows, malformed files, and inconsistent fields can otherwise look like financial discrepancies; technical validation defects must be separated from financial exceptions (dispute ownership remains `OQ-017`).
- **Primary Stakeholder / Owner:** Data Team (technical validation); Finance Operations receives separated technical issue signals.
- **Priority and Classification:** `Required — Baseline` — required by `BG-003`/`BG-004` and Data Team responsibility `ASM-011`; exact declared validation rules may depend on scenario configuration (`OQ-003`, `OQ-005`). No numeric priority score is assigned.
- **Traceability:** BP: `BP-011`, `BP-012`; BG: `BG-003`, `BG-004`; KPI: `KPI-006`.
- **Business-Observable Acceptance Criteria:**
  1. Deliberately unreadable/corrupted/unparseable fixture files are surfaced as file-level validation failures; they are never reported as zero submitted records or a 0% record failure rate.
  2. Deliberately malformed parseable records (missing required fields, invalid `EGP` amounts, unparseable timestamps, invalid statuses) are surfaced as record-level validation failures with rule and source context.
  3. File-level and record-level results are reported separately with clear denominators; when a file fails parsing, the record-level result is marked partial/incomplete relative to the manifest.
  4. Duplicate exported rows are recorded as a technical export/validation condition and are not classified as financial duplicate captures.
  5. Validation failures are distinguishable from financial exception outcomes.
- **Dependencies, Constraints, and Open Questions:** `OQ-003`, `OQ-005`, `OQ-017`; `PD-04`; `CN-08`, `CN-11`; `ASM-011`, `ASM-013`.

#### BR-016 — Input Completeness Check Execution and Result Recording

- **Requirement:** MIZAN **shall** support execution of a declared input completeness check for each run or declared period and **shall** record whether the check was executed and its assessment result in one of three separate categories—**Complete according to declared checks**, **Incomplete / gaps identified**, or **Unable to determine / insufficient input**—or else explicitly record that the check was not performed/evidence is unavailable; it **shall** report completeness evidence coverage separately from formal human sign-off and **shall not** equate an automated check, a `Complete` result, or a missing-evidence record with proof of complete source data or human approval.
- **Business Rationale:** Addresses `BP-011`, `BP-012`, and period/export gaps related to `BP-014`. Finance Operations needs to know whether an assessment occurred and what it found before relying on outputs, while formal completeness sign-off responsibility remains unresolved under `OQ-021` and must not be invented.
- **Primary Stakeholder / Owner:** Data Team (technical completeness check execution/support); Finance Operations (relies on recorded evidence); formal sign-off owner unresolved (`OQ-021`).
- **Priority and Classification:** `Required — Baseline (rule-dependent for formal sign-off)` — provisional completeness-check execution and evidence recording are required under `BG-003`/`BG-004`; formal sign-off role/procedure is blocked by `OQ-021`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-011`, `BP-012`, `BP-014`; BG: `BG-003`, `BG-004`; KPI: `KPI-007`.
- **Business-Observable Acceptance Criteria:**
  1. For each evaluated run/period, the completeness check is either executed with a recorded result in one of the three result categories, or explicitly recorded as not performed/evidence unavailable.
  2. Only executed checks with a recorded result count toward Input Completeness Evidence Coverage; recording absence does not count as coverage.
  3. Result categories are reported separately and never collapsed into a single completeness-success rate; a `Complete` result is described as no identified exception under declared checks, not proof that every transaction is present.
  4. Formal Sign-Off Coverage is reported as `Not measured — blocked by OQ-021` until the role and procedure are approved; no sign-off role or approval is invented, and the automated/provisional check is not described as human sign-off.
- **Dependencies, Constraints, and Open Questions:** `OQ-021`, `OQ-023`; `PD-04`; `CN-09`, `CN-10`; `ASM-011`.

#### BR-017 — Traceable Evidence Packets and Consolidated Investigation View

- **Requirement:** MIZAN **shall** provide for each match, unmatched exception, and ambiguous candidate an evidence packet containing the required traceable elements—relevant source record identifier(s), `EGP` amount(s), relevant stage timestamp(s), input snapshot/run/rule-version reference, and disposition/reason code or explicit unresolved marker—with unavailable source fields explicitly marked and referenced; MIZAN **shall** make the linked source evidence across the four stages inspectable together for Finance Operations without requiring manual assembly from separate exports.
- **Business Rationale:** Addresses `BP-015` and `BP-016` (and evidence needs in `BP-006`, `BP-007`, `BP-012`). Relationships span independent IDs and `1:N`/`N:1` structures; consolidated traceable evidence reduces manual tracing and preserves why an outcome occurred. Packet completeness measures documentation presence, not evidence sufficiency or correctness.
- **Primary Stakeholder / Owner:** Finance Operations.
- **Priority and Classification:** `Required — Baseline` — directly required by `BG-003`/`BG-005`; exact presentation mechanism is not assumed (`OQ-006`), and retained investigation notes/status scope remains open (`OQ-025`). No numeric priority score is assigned.
- **Traceability:** BP: `BP-006`, `BP-007`, `BP-012`, `BP-015`, `BP-016`; BG: `BG-003`, `BG-005`; KPI: `KPI-011`.
- **Business-Observable Acceptance Criteria:**
  1. Every evaluated output packet contains all required elements for its outcome type, or explicitly records a source field as unavailable with its source reference.
  2. A Finance Operations reviewer can follow an output to the exact relevant Order, Payment, Settlement, and Bank source records and inspect their IDs, amounts, statuses, timestamps, and batch membership where present.
  3. Evidence packet completeness is reported separately from evidence sufficiency; an unavailable marker is never presented as sufficient evidence.
  4. No missing required field is silently omitted or fabricated to complete a packet.
- **Dependencies, Constraints, and Open Questions:** `OQ-006`, `OQ-025`; `PD-03`, `PD-11`; `CN-10`; `ASM-010`, `ASM-013`, `ASM-015`.

#### BR-018 — Run History, Repeatability, and Controlled Reprocessing

- **Requirement:** MIZAN **shall** preserve run history identifying the input snapshot, rule/configuration version, and declared scope/period for each run; MIZAN **shall** support controlled re-execution on identical inputs and rule versions under a declared stable outcome identity, **shall** prevent overlapping exports or re-executed runs from duplicating reconciliation records or match outcomes, and **shall** report added, dropped, changed, or regrouped outputs as visible inconsistencies rather than hiding them.
- **Business Rationale:** Addresses `BP-011`, `BP-014`, `BP-015`, and `BP-016`. Repeatable run history preserves prior conclusions and evidence; overlapping re-exports and re-runs must be idempotent without creating phantom duplicates or silently dropping outcomes. Consistency does not establish correctness.
- **Primary Stakeholder / Owner:** Data Team (run execution/reproducibility); Finance Operations (investigation history).
- **Priority and Classification:** `Required — Baseline` — directly supports `BG-003`/`BG-005` and repeatable Local Developer Tool operation; cross-period alignment and retained notes remain under `OQ-023` and `OQ-025`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-011`, `BP-014`, `BP-015`, `BP-016`; BG: `BG-003`, `BG-005`; KPI: `KPI-012`.
- **Business-Observable Acceptance Criteria:**
  1. Each run is associated with a recorded input snapshot, rule/configuration version, and declared period/scope.
  2. Re-running identical inputs under identical rules produces comparable outcome units aligned by a declared stable outcome identity, independent of output ordering or timestamps.
  3. Overlapping exports or re-executed runs do not create duplicate reconciliation records or duplicate match outcomes.
  4. Comparison reports identical, changed, added, dropped, and regrouped outcome categories explicitly; added/dropped/changed units are counted as inconsistencies rather than omitted.
  5. Reprocessing consistency is reported as repeatability only and is never presented as proof that an outcome is correct.
- **Dependencies, Constraints, and Open Questions:** `OQ-023`, `OQ-025`; `PD-04`, `PD-09`; `CN-04`, `CN-09`; `ASM-011`.

#### BR-019 — Human Investigation Support and Unresolved Case Transparency

- **Requirement:** MIZAN **shall** present confirmed matches, unmatched exceptions, timing/delay candidates, and ambiguous candidates together with their source evidence so that **Finance Operations** can perform human investigation and record its own initial investigation observations separately from MIZAN-generated outputs where investigation tracking is defined; MIZAN **shall** keep unresolved cases transparent and **shall** not force closure, assert unsupported root causes, or replace human judgment or formal approval.
- **Business Rationale:** Addresses `BP-015` and `BP-016` and preserves the boundary in `BG-006`. Finance Operations owns business review and initial investigation (`ASM-010`), while formal closure/approval authorities remain under `OQ-016`; interaction mechanism (`OQ-006`) and retained notes/status scope (`OQ-025`) remain unresolved.
- **Primary Stakeholder / Owner:** Finance Operations; Data Team receives technical escalations.
- **Priority and Classification:** `Required — Baseline (safety/governance)` — required by `PD-03`, `ASM-010`, and `BG-006`; exact interaction design and investigation-status scope are deferred (`OQ-006`, `OQ-025`). No numeric priority score is assigned.
- **Traceability:** BP: `BP-015`, `BP-016`; BG: `BG-003`, `BG-006`; KPI: `KPI-005`, `KPI-011`.
- **Business-Observable Acceptance Criteria:**
  1. Finance Operations can review matched groups, unmatched items, ambiguous candidates, and their linked source evidence for a given run.
  2. Unexplained items remain explicitly unresolved unless evidence and an approved rule support a conclusion.
  3. Suspected technical input/export issues and suspected financial/business exceptions are distinguishable and routable to the Data Team or Finance Operations respectively.
  4. Human-entered investigation observations/status, where retained, are separate from MIZAN-generated outcomes and do not silently alter source or outcome records.
  5. No formal approval, closure, or escalation authority is invented beyond unresolved `OQ-016`–`OQ-020`.
- **Dependencies, Constraints, and Open Questions:** `OQ-006`, `OQ-016`, `OQ-017`, `OQ-018`, `OQ-019`, `OQ-020`, `OQ-025`; `PD-03`, `PD-11`; `CN-05`, `CN-06`, `CN-10`; `ASM-010`, `ASM-014`.

#### BR-020 — Read-Only Source Financial Integrity

- **Requirement:** MIZAN **shall** treat all source financial records as read-only and **shall never** automatically modify, overwrite, delete, or alter original source records, issue customer refunds, post journal entries, or make financial adjustments; it **shall not** hide, overwrite, or rewrite source evidence to force a match or conclusion, and any correction to source financial records occurs outside MIZAN under human governance.
- **Business Rationale:** Addresses source-integrity concerns in `BP-012` and `BP-016` and enforces `PD-11`. Preserving original financial records protects auditability and prevents automation from silently rewriting financial reality; source-record change approval remains under `OQ-018`.
- **Primary Stakeholder / Owner:** Finance Operations and Data Team (shared respect for the integrity boundary); external human governance owns any actual correction.
- **Priority and Classification:** `Required — Baseline (safety/governance)` — binding project constraint under `PD-11` and `CN-05`/`CN-06`; not optional and not dependent on matching rules. No numeric priority score is assigned.
- **Traceability:** BP: `BP-012`, `BP-016`; BG: `BG-006`; KPI: None directly — verified by structural acceptance checks recorded in evaluation reports under `BG-006`, not by a KPI.
- **Business-Observable Acceptance Criteria:**
  1. No MIZAN workflow mutates, deletes, or overwrites a source financial record or source input file.
  2. All outputs reference original source values and records; no corrected or fabricated amount replaces a source value.
  3. Any discrepancy resolution output is an exception/evidence artifact only; MIZAN never issues a refund, posts a journal entry, or changes a balance.
  4. Any corrected source data used in a later run originates from a separate authorized human-governed source process, not from MIZAN rewriting prior inputs.
- **Dependencies, Constraints, and Open Questions:** `OQ-018`; `PD-08`, `PD-11`; `CN-05`, `CN-06`, `CN-10`; `ASM-010`.

#### BR-021 — Separation of Finance Operations and Data Team Responsibilities

- **Requirement:** MIZAN **shall** support the established separation of responsibilities in which the **Data Team** prepares and validates source inputs, executes or supports local runs, and investigates technical input/pipeline issues while **Finance Operations** reviews business/financial exceptions and performs initial investigation; MIZAN **shall** distinguish technical validation/export issues from financial exception outcomes and **shall not** assign financial decision authority to the Data Team or invent a technical/completeness approval authority for Finance Operations.
- **Business Rationale:** Addresses technical-vs-financial confusion in `BP-011`, `BP-012`, `BP-015`, and `BP-016` and enforces `ASM-011`/`PD-03`/`PD-04`. Separating roles prevents Data Team technical actions from becoming accounting judgments and keeps technical export defects from being mistaken for financial anomalies; disputed classification ownership remains under `OQ-017`.
- **Primary Stakeholder / Owner:** Finance Operations (business investigation); Data Team (technical readiness/pipeline execution).
- **Priority and Classification:** `Required — Baseline (governance)` — required role boundary under `PD-03`, `PD-04`, and `ASM-011`; interaction design (`OQ-006`), disputed-classification ownership (`OQ-017`), and completeness sign-off (`OQ-021`) remain unresolved. No numeric priority score is assigned.
- **Traceability:** BP: `BP-011`, `BP-012`, `BP-015`, `BP-016`; BG: `BG-003`, `BG-004`, `BG-006`; KPI: `KPI-005`, `KPI-006`.
- **Business-Observable Acceptance Criteria:**
  1. Technical validation and export/pipeline failures are clearly separated from financial exception outputs.
  2. Data Team responsibilities in outputs center on input validation, run execution/support, and technical issue diagnosis; no financial assessment or accounting judgment is attributed to the Data Team.
  3. Finance Operations can review financial exceptions and route suspected data/format/ingestion issues back to the Data Team.
  4. No formal cross-team tie-breaking, sign-off, or approval role is invented where `OQ-017` and `OQ-021` remain open.
- **Dependencies, Constraints, and Open Questions:** `OQ-006`, `OQ-017`, `OQ-021`; `PD-03`, `PD-04`, `PD-11`; `CN-05`, `CN-06`, `CN-10`; `ASM-010`, `ASM-011`.

#### BR-022 — Reporting Limitations, Evidence Gaps, and Interpretation Guardrails

- **Requirement:** MIZAN **shall** present outputs and any evaluation reporting with the declared scope, eligibility population, comparison-unit definition, boundary, `EGP` currency, rule/snapshot version, and source-evidence limitations; it **shall** explicitly distinguish unavailable or missing evidence, unresolved outcomes, packet completeness, evidence sufficiency, coverage, match rate, reprocessing consistency, and correctness, and **shall not** present unsupported financial-loss, fraud-prevention, accuracy, real-world-effectiveness, or performance claims.
- **Business Rationale:** Addresses reporting and epistemic concerns across `BP-002`, `BP-006`, `BP-007`, `BP-012`, `BP-013`, `BP-016`, and `BP-017`. Prevents attractive-looking metrics or incomplete evidence from being misread as financial truth, completeness, or approval; preserves `CN-03`, `CN-08`, and `CN-09`.
- **Primary Stakeholder / Owner:** Finance Operations; Data Team (evaluation reporting).
- **Priority and Classification:** `Required — Baseline (integrity guardrail)` — required by measurement integrity rules in [business-goals-and-kpis.md](./business-goals-and-kpis.md) and `CN-09`; no numeric priority score is assigned.
- **Traceability:** BP: `BP-002`, `BP-006`, `BP-007`, `BP-011`, `BP-012`, `BP-013`, `BP-016`, `BP-017`; BG: `BG-002`, `BG-004`, `BG-005`, `BG-006`; KPI: Cross-cutting reporting guardrails for `KPI-001`–`KPI-012`, especially `KPI-004`, `KPI-007`, `KPI-008`, `KPI-011`, and `KPI-012`.
- **Business-Observable Acceptance Criteria:**
  1. Reports state declared scope, eligibility/unit/boundary definitions, `EGP` currency, and rule/snapshot/period context.
  2. Missing or unavailable evidence and unresolved/insufficient-evidence outcomes are explicitly marked; they are not treated as complete, sufficient, or approved evidence.
  3. Evidence packet completeness is reported separately from evidence sufficiency; coverage is not presented as correctness; a confirmed match rate is not presented as success by itself; reprocessing consistency is not presented as correctness.
  4. Synthetic evaluation outputs are labeled as synthetic-scenario results and never presented as verified Northstar Commerce performance or real-world savings.
  5. No output claims fraud prevention, financial correctness guarantees, unsupported loss amounts, invented fee/settlement rules, or performance/service-level thresholds.
  6. KPI-target, threshold, and severity/frequency claims are omitted or marked unresolved where `OQ-007` and `OQ-013` are unresolved.
- **Dependencies, Constraints, and Open Questions:** `OQ-007`, `OQ-013`, `OQ-016`, `OQ-025`; `CN-03`, `CN-08`, `CN-09`, `CN-11`; `ASM-002`, `ASM-015`.

#### BR-023 — Preservation of Documented `1:N` and `N:1` Relationships

- **Requirement:** MIZAN **shall** represent and evaluate the documented relationship patterns across stages—an order with multiple payment attempts/captures (`1:N`), many payments/refunds grouped into one settlement batch (`N:1`), and settlement payouts mapping to bank credits as `1:1`, split `1:N`, or grouped `N:1`—using declared comparison units; it **shall not** force one-to-one matching or compare raw record counts across stages as if units were equivalent.
- **Business Rationale:** Addresses `BP-003`, `BP-004`, `BP-005`, `BP-006`, `BP-009`, and investigation difficulty in `BP-015`. Relationships across the four stages are not universally one-to-one (`ASM-008`, `ASM-009`, `ASM-013`); ignoring cardinality creates false duplicate, missing, or unmatched outcomes.
- **Primary Stakeholder / Owner:** Finance Operations and Data Team.
- **Priority and Classification:** `Required — Baseline` — directly required by baseline operating model and `BG-001`/`BG-002`; exact comparison-unit definitions depend on `OQ-010`, `OQ-011`, `OQ-012`, `OQ-024`, and `OQ-004`. No numeric priority score is assigned.
- **Traceability:** BP: `BP-003`, `BP-004`, `BP-005`, `BP-006`, `BP-009`, `BP-013`, `BP-015`; BG: `BG-001`, `BG-002`; KPI: `KPI-001`, `KPI-002`, `KPI-003`, `KPI-004`.
- **Business-Observable Acceptance Criteria:**
  1. Designed fixtures for `1:N` attempts/captures, `N:1` settlement batching, and `1:N`/`N:1` bank mappings are represented with their full composition.
  2. Multiple payment attempts/captures for one order are not automatically treated as duplicate captures, over-payments, or unmatched items solely because cardinality is greater than one.
  3. A settlement batch containing many payments/refunds and a bank credit mapping to multiple batches or vice versa retain all constituent links in evidence.
  4. Coverage and match reporting states comparison-unit type and boundary; raw record counts from different stages are not presented as directly comparable coverage denominators.
- **Dependencies, Constraints, and Open Questions:** `OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-024`; `PD-05`, `PD-10`; `CN-07`, `CN-08`; `ASM-008`, `ASM-009`, `ASM-013`.

---

### 5.4 Traceability

#### 5.4.1 BP → BR Coverage

| Business Problem | Problem Title | Addressed By BR(s) | Coverage Explanation |
| :--- | :--- | :--- | :--- |
| `BP-001` | Orders without successful captured payments | `BR-001`, `BR-003`, `BR-014` | `BR-003` compares eligible Orders to Payments and separates abandoned/declined/auth-only states; `BR-001` ensures eligible records are accounted for; `BR-014` keeps unmatched orders explicit and unresolved without assuming loss. |
| `BP-002` | Payments without clearly linked orders | `BR-001`, `BR-002`, `BR-003`, `BR-013`, `BR-022` | `BR-002` preserves traceability without assuming a universal ID; `BR-003` surfaces payment records lacking a reliable order link; `BR-013` prevents guessing among candidates. |
| `BP-003` | Multiple payment attempts obscuring order payment status | `BR-001`, `BR-003`, `BR-004`, `BR-023` | `BR-003` distinguishes attempts, authorizations, captures, and refunds; `BR-004` preserves the `1:N` attempt history without equating retries to duplicate captures; `BR-023` preserves cardinality. |
| `BP-004` | Duplicate captures for a single order | `BR-001`, `BR-004`, `BR-005`, `BR-023` | `BR-004` surfaces multiple successful captures for human review without auto-refund; `BR-005` compares amounts across multiple captures; `BR-023` preserves `1:N` capture relationships. |
| `BP-005` | Captured payments delayed or missing from settlement batches | `BR-001`, `BR-006`, `BR-011`, `BR-014`, `BR-023` | `BR-006` evaluates Payments↔Settlements membership and surfaces missing/delayed captures; `BR-011` separates timing expectations from unexplained gaps; `BR-014` keeps unmatched items explicit; `BR-023` preserves batch grouping. |
| `BP-006` | Refunds difficult to trace through settlement deductions | `BR-001`, `BR-006`, `BR-007`, `BR-008`, `BR-017`, `BR-022`, `BR-023` | `BR-007` traces refund records to captures/orders and batch deductions; `BR-008` separates documented refund components from unexplained residuals; `BR-006`/`BR-023` preserve batch membership; `BR-022` limits unsupported conclusions. |
| `BP-007` | Gross-to-net settlement amount differences | `BR-001`, `BR-008`, `BR-017`, `BR-022` | `BR-008` decomposes settlement batches using only documented components; `BR-017` preserves batch evidence; `BR-022` forbids invented fees or automatic error labels. |
| `BP-008` | Settlement payouts difficult to identify in bank statements | `BR-001`, `BR-002`, `BR-009`, `BR-014` | `BR-001` ensures the stage is covered; `BR-002` marks unavailable bank references explicitly; `BR-009` links payouts to bank transactions without requiring a batch ID in the narrative; `BR-014` surfaces unresolved items explicitly. |
| `BP-009` | Split or grouped bank credits | `BR-001`, `BR-010`, `BR-023` | `BR-010` evaluates `1:1`, `1:N`, and `N:1` settlement-to-bank mappings conservatively; `BR-023` preserves documented cardinality and group composition. |
| `BP-010` | Delayed bank postings | `BR-001`, `BR-011`, `BR-014` | `BR-011` separates settlement/bank timing differences using declared rules and distinct timestamps; `BR-014` keeps unmatched or unresolved bank postings explicit rather than labeling loss. |
| `BP-011` | Missing or duplicated exported source records | `BR-015`, `BR-016`, `BR-018`, `BR-021`, `BR-022` | `BR-015` validates files/records and distinguishes duplicate export rows from duplicate captures; `BR-016` records completeness-check execution/results; `BR-018` controls reprocessing without duplicate outcomes; `BR-021` routes technical issues to the Data Team; `BR-022` prevents overstating completeness. |
| `BP-012` | Incomplete or inconsistent source data | `BR-002`, `BR-015`, `BR-016`, `BR-017`, `BR-020`, `BR-021`, `BR-022` | `BR-002` records unavailable references explicitly; `BR-015` reports structural validation failures; `BR-017` preserves evidence gaps; `BR-020` forbids altering source records; `BR-021` separates technical and financial review; `BR-022` distinguishes unavailable evidence from completeness. |
| `BP-013` | Ambiguous matching candidates | `BR-013`, `BR-022`, `BR-023` | `BR-013` applies Conservative Matching and preserves ambiguous candidate sets unconfirmed; `BR-023` ensures `1:N`/`N:1` relationships are not forced into arbitrary pairings. |
| `BP-014` | Period cutoff and in-flight transaction complications | `BR-001`, `BR-011`, `BR-012`, `BR-014`, `BR-016`, `BR-018` | `BR-012` retains cutoff/period context and surfaces in-flight candidates; `BR-011` applies declared timing rules; `BR-014` keeps unresolved period-edge items open; `BR-016` records completeness context; `BR-018` preserves run history across periods. |
| `BP-015` | High manual investigation effort across fragmented sources | `BR-002`, `BR-017`, `BR-018`, `BR-019`, `BR-021`, `BR-023` | `BR-017` consolidates traceable source evidence; `BR-002`/`BR-023` preserve links and cardinalities; `BR-018` preserves repeatable history; `BR-019` supports human review; `BR-021` clarifies escalation routes. |
| `BP-016` | Difficulty preserving evidence and explaining outcomes | `BR-017`, `BR-018`, `BR-019`, `BR-020`, `BR-021`, `BR-022` | `BR-017` preserves evidence packets; `BR-018` preserves run/rule history and repeatability; `BR-019` keeps human investigation transparent; `BR-020` protects read-only source integrity; `BR-021`/`BR-022` preserve role and interpretation boundaries. |
| `BP-017` | Order-to-capture amount differences including partial captures | `BR-001`, `BR-005`, `BR-014`, `BR-022` | `BR-005` compares total captures against order amounts, including multiple/partial captures and documented adjustments; `BR-014` keeps unexplained variance explicit; `BR-022` prevents unsupported error/loss labels. |

**Coverage result:** Every `BP-001`–`BP-017` is addressed by at least one `BR-NNN`. Some problems are addressed through shared requirements, human-governance boundaries, and evidence/validation obligations rather than a dedicated automated matching feature; no Business Problem is left without a requirement or explanation.

#### 5.4.2 BG → BR Coverage

| Business Goal *(provisional label)* | Goal Title | Addressed By BR(s) |
| :--- | :--- | :--- |
| `BG-001` | End-to-End Financial Visibility Across Four Workflow Stages | `BR-001`, `BR-002`, `BR-003`, `BR-004`, `BR-005`, `BR-006`, `BR-007`, `BR-008`, `BR-009`, `BR-010`, `BR-014`, `BR-023` |
| `BG-002` | Reliable and Explainable Reconciliation Outcomes | `BR-003`, `BR-004`, `BR-005`, `BR-007`, `BR-008`, `BR-013`, `BR-014`, `BR-022`, `BR-023` |
| `BG-003` | Reduced Manual Investigation Effort | `BR-011`, `BR-012`, `BR-015`, `BR-016`, `BR-017`, `BR-018`, `BR-019`, `BR-021` |
| `BG-004` | Distinguish Genuine Discrepancies from Timing, Batching, and Data Differences | `BR-003`, `BR-005`, `BR-006`, `BR-008`, `BR-009`, `BR-010`, `BR-011`, `BR-012`, `BR-013`, `BR-014`, `BR-015`, `BR-016`, `BR-021`, `BR-022` |
| `BG-005` | Traceable Evidence and Explainable Investigation History | `BR-002`, `BR-017`, `BR-018`, `BR-022` |
| `BG-006` | Controlled Human Investigation and Source Financial Integrity | `BR-014`, `BR-019`, `BR-020`, `BR-021`, `BR-022` |

#### 5.4.3 BR → KPI Coverage

| BR | Related KPI(s) *(provisional labels)* | Notes |
| :--- | :--- | :--- |
| `BR-001` | `KPI-001` | Stage Record Coverage and Comparison Unit Coverage reported separately; no blended denominator. |
| `BR-002` | `KPI-011` | Source identifiers/references and unavailable-field markers are evidence-packet elements. |
| `BR-003` | `KPI-002`, `KPI-008`, `KPI-009` | Orders↔Payments outcomes affect match coverage, unmatched, and ambiguity reporting. |
| `BR-004` | `KPI-010` | Duplicate-capture surfacing is evaluated on labeled synthetic fixtures; false positives reported separately. |
| `BR-005` | `KPI-002`, `KPI-004`, `KPI-008` | Order-to-capture amount comparison contributes variance and unmatched/match evidence. |
| `BR-006` | `KPI-001`, `KPI-002`, `KPI-008`, `KPI-011` | Settlement boundary coverage, matches, unmatched candidates, and evidence traceability. |
| `BR-007` | `KPI-004`, `KPI-008`, `KPI-011` | Refund traceability and documented components affect variance and evidence reporting. |
| `BR-008` | `KPI-004` | Documented gross-to-net components prevent normal netting from counting as unexplained variance. |
| `BR-009` | `KPI-003`, `KPI-008`, `KPI-011` | Settlement-to-bank payout coverage, unmatched items, and reference evidence. |
| `BR-010` | `KPI-002`, `KPI-003`, `KPI-004`, `KPI-009` | Mapping pattern coverage, match confirmation, variance treatment, and ambiguity. |
| `BR-011` | `KPI-003`, `KPI-004`, `KPI-008` | Timing separation affects settlement-to-bank coverage, unexplained variance, and unmatched classification. |
| `BR-012` | `KPI-001`, `KPI-003`, `KPI-008` | Period/cutoff handling affects eligible populations and period-edge outcomes. |
| `BR-013` | `KPI-002`, `KPI-009` | Ambiguous candidates are excluded from Confirmed Match and reported under ambiguity. |
| `BR-014` | `KPI-008`, `KPI-011` | Unmatched/exception outputs and their evidence packets. |
| `BR-015` | `KPI-006` | File-level and record-level structural validation failure rates reported separately. |
| `BR-016` | `KPI-007` | Input Completeness Evidence Coverage and result categories; formal sign-off blocked by `OQ-021`. |
| `BR-017` | `KPI-011` | Evidence packet completeness; evidence sufficiency assessed separately and qualitatively. |
| `BR-018` | `KPI-012` | Stable outcome identity, union denominator, and reprocessing consistency. |
| `BR-019` | `KPI-005`, `KPI-011` | Human investigation support, investigation effort, and evidence availability. |
| `BR-020` | None directly | Verified by structural acceptance checks recorded in evaluation reports under `BG-006`; not a KPI and not a substitute for other KPIs. |
| `BR-021` | `KPI-005`, `KPI-006` | Role separation supports technical/financial investigation and validation reporting. |
| `BR-022` | Cross-cutting guardrails for `KPI-001`–`KPI-012` (especially `KPI-004`, `KPI-007`, `KPI-008`, `KPI-011`, `KPI-012`) | Reporting limitations and interpretation rules apply across KPI reporting; no separate KPI is created. |
| `BR-023` | `KPI-001`, `KPI-002`, `KPI-003`, `KPI-004` | Declared comparison units and mapping patterns prevent raw record-count comparisons. |

#### 5.4.4 BR → Open Questions and Constraints

| BR | Open Questions | Constraints / Decisions |
| :--- | :--- | :--- |
| `BR-001` | `OQ-004`, `OQ-010`, `OQ-011`, `OQ-023`, `OQ-024` | `PD-05`–`PD-07`, `PD-10`; `CN-01`, `CN-02`, `CN-04`, `CN-11` |
| `BR-002` | `OQ-004`, `OQ-011`, `OQ-023`, `OQ-025` | `PD-11`; `CN-01`, `CN-02`, `CN-08` |
| `BR-003` | `OQ-004`, `OQ-010`, `OQ-012`, `OQ-015`, `OQ-024` | `PD-05`, `PD-10`; `CN-01`, `CN-02`, `CN-07`, `CN-08` |
| `BR-004` | `OQ-004`, `OQ-012`, `OQ-020` | `PD-10`, `PD-11`; `CN-06`, `CN-07` |
| `BR-005` | `OQ-004`, `OQ-012` | `PD-10`; `CN-07`, `CN-08` |
| `BR-006` | `OQ-011`, `OQ-014`, `OQ-019`, `OQ-022` | `PD-05`, `PD-10`; `CN-07`, `CN-08` |
| `BR-007` | `OQ-012`, `OQ-020` | `PD-10`, `PD-11`; `CN-06`, `CN-07`, `CN-08` |
| `BR-008` | `OQ-012`, `OQ-014` | `CN-08`, `CN-09` |
| `BR-009` | `OQ-004`, `OQ-011`, `OQ-019`, `OQ-022` | `PD-05`, `PD-10`; `CN-07`, `CN-08` |
| `BR-010` | `OQ-004`, `OQ-011`, `OQ-022` | `PD-10`; `CN-07` |
| `BR-011` | `OQ-014`, `OQ-019`, `OQ-022`, `OQ-023` | `CN-08` |
| `BR-012` | `OQ-022`, `OQ-023` | `CN-08` |
| `BR-013` | `OQ-004` | `PD-10`; `CN-07` |
| `BR-014` | `OQ-004`, `OQ-016`, `OQ-019`, `OQ-022` | `PD-10`, `PD-11`; `CN-05`, `CN-06`, `CN-07` |
| `BR-015` | `OQ-003`, `OQ-005`, `OQ-017` | `PD-04`; `CN-08`, `CN-11` |
| `BR-016` | `OQ-021`, `OQ-023` | `PD-04`; `CN-09`, `CN-10` |
| `BR-017` | `OQ-006`, `OQ-025` | `PD-03`, `PD-11`; `CN-10` |
| `BR-018` | `OQ-023`, `OQ-025` | `PD-04`, `PD-09`; `CN-04`, `CN-09` |
| `BR-019` | `OQ-006`, `OQ-016`, `OQ-017`, `OQ-018`, `OQ-019`, `OQ-020`, `OQ-025` | `PD-03`, `PD-11`; `CN-05`, `CN-06`, `CN-10` |
| `BR-020` | `OQ-018` | `PD-08`, `PD-11`; `CN-05`, `CN-06`, `CN-10` |
| `BR-021` | `OQ-006`, `OQ-017`, `OQ-021` | `PD-03`, `PD-04`, `PD-11`; `CN-05`, `CN-06`, `CN-10` |
| `BR-022` | `OQ-007`, `OQ-013`, `OQ-016`, `OQ-025` | `CN-03`, `CN-08`, `CN-09`, `CN-11` |
| `BR-023` | `OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-024` | `PD-05`, `PD-10`; `CN-07`, `CN-08` |

---

## 6. Assumptions and Open Questions

### 6.1 Inherited Decisions, Assumptions, and Constraints Applied

This document applies the baseline established in [assumptions-and-constraints.md](./assumptions-and-constraints.md) without creating new decisions, assumptions, or constraints:

- **Project Decisions applied:** `PD-03`/`PD-04` (Finance Operations primary user; Data Team secondary technical user), `PD-05` (four-stage workflow), `PD-06` (`EGP` only), `PD-07` (Online Card Payments only), `PD-08` (Synthetic Financial Data), `PD-09` (Local Developer Tool), `PD-10` (Conservative Matching), `PD-11` (read-only source integrity).
- **Assumptions applied:** `ASM-002` (designed scenario problems), `ASM-007`–`ASM-009` (order/payment/settlement lifecycles and net settlement batching), `ASM-010`–`ASM-011` (human investigation and Data Team role separation), `ASM-013`–`ASM-014` (independent source systems/identifiers and adjacent-stage review), and `ASM-015` (hypothetical manual-tooling limitation). `ASM-003` remains superseded by `PD-06`.
- **Constraints applied:** `CN-01`–`CN-11`, including scope boundaries, no automatic source modification or financial adjustments, Conservative Matching safety, no invented vendor/parameter assumptions, no real-world performance claims, approval governance, and current phase boundary.
- **No new identifiers:** This document introduces no `ASM-NNN`, `PD-NNN`, `CN-NNN`, or `OQ-NNN` identifiers. Existing `BG-NNN`/`KPI-NNN` labels remain provisional under `OQ-026`.

### 6.2 Open Questions Preserved and Requirement Dependencies

All existing Open Questions remain **unresolved**. No question is marked resolved, downgraded, or converted into an assumption by this document.

| Open Question | Preserved Status | Affected BR(s) / Effect on This Document |
| :--- | :--- | :--- |
| `OQ-001` | Unresolved | Downstream `02-domain/` traceability convention only; no direct change to BR obligations, but future domain rule references in PR/domain traceability remain open. |
| `OQ-002` | Unresolved | Documentation repository tracking governance only; no BR effect. |
| `OQ-003` | Unresolved | `BR-015`; scenario operational details used to define declared validation rules and acceptance fixtures remain to be confirmed. |
| `OQ-004` | Unresolved | `BR-001`, `BR-002`, `BR-003`, `BR-004`, `BR-005`, `BR-009`, `BR-010`, `BR-013`, `BR-014`, `BR-023`; exact Conservative Matching rules, tolerances, and ambiguity criteria cannot be invented. |
| `OQ-005` | Unresolved | `BR-015`; synthetic dataset volume/schema/discrepancy patterns for acceptance fixtures remain to be defined. |
| `OQ-006` | Unresolved | `BR-017`, `BR-019`, `BR-021`; how Finance Operations interacts with MIZAN remains open, with no CLI or dashboard assumption. |
| `OQ-007` | Unresolved | `BR-022`; no severity, frequency, financial impact, or numeric priority score is invented. |
| `OQ-008` | Unresolved | Out of current scope (`PD-07`, `CN-01`); COD and Direct Bank Transfers have no active BR. |
| `OQ-009` | Unresolved | Out of current scope (`PD-06`, `CN-02`); multi-currency/FX has no active BR. |
| `OQ-010` | Unresolved | `BR-001`, `BR-003`, `BR-023`; order eligibility milestone remains rule-dependent. |
| `OQ-011` | Unresolved | `BR-001`, `BR-002`, `BR-006`, `BR-009`, `BR-010`, `BR-023`; single vs. multiple gateways/bank accounts remains ruled open. |
| `OQ-012` | Unresolved | `BR-003`, `BR-004`, `BR-005`, `BR-007`, `BR-008`, `BR-023`; refund, partial-capture, and adjustment scope remains ruled open. |
| `OQ-013` | Unresolved | `BR-022`; scenario parameters and KPI targets remain unresolved, with no invented thresholds. |
| `OQ-014` | Unresolved | `BR-006`, `BR-008`, `BR-011`; gateway settlement timing/fee parameters cannot be assumed. |
| `OQ-015` | Unresolved | `BR-003`; whether OMS is the sole Orders source or an accounting/ERP ledger also exists remains open. |
| `OQ-016` | Unresolved | `BR-014`, `BR-019`, `BR-022`; discrepancy closure/acceptance approval authority is not defined. |
| `OQ-017` | Unresolved | `BR-015`, `BR-019`, `BR-021`; ownership for technical-defect versus financial-anomaly disagreement remains open. |
| `OQ-018` | Unresolved | `BR-019`, `BR-020`; source-record correction approval remains outside MIZAN and unresolved. |
| `OQ-019` | Unresolved | `BR-006`, `BR-009`, `BR-011`, `BR-014`, `BR-019`; delayed-payout confirmation and escalation ownership remains open. |
| `OQ-020` | Unresolved | `BR-004`, `BR-007`, `BR-019`; refund/chargeback review ownership remains open. |
| `OQ-021` | Unresolved | `BR-016`, `BR-021`; formal completeness sign-off role/procedure is blocked; provisional completeness-check execution/recording in `BR-016` is not blocked. |
| `OQ-022` | Unresolved | `BR-006`, `BR-009`, `BR-010`, `BR-011`, `BR-012`, `BR-014`; timing tolerances and delay thresholds cannot be invented. |
| `OQ-023` | Unresolved | `BR-001`, `BR-002`, `BR-011`, `BR-012`, `BR-016`, `BR-018`; period cutoff and cross-period/in-flight handling remain open. |
| `OQ-024` | Unresolved | `BR-001`, `BR-003`, `BR-023`; Order Confirmation vs. Payment Capture sequence remains open and distinct from `OQ-010`. |
| `OQ-025` | Unresolved | `BR-002`, `BR-017`, `BR-018`, `BR-019`, `BR-022`; investigation status/notes retention scope remains open. |
| `OQ-026` | Unresolved | All `BG-NNN` and `KPI-NNN` citations in this document remain provisional document-local labels; no official prefix/convention is claimed. |
| `OQ-027` | Unresolved | Register path alignment for `assumptions-and-constraints.md` only; no BR effect. |

### 6.3 Source Conflict and Gap Notes for Project Owner Review

These notes do not resolve source material, alter any source document, or create a new Open Question identifier:

1. **Settlement-to-bank cardinality summary wording — review requested:** [company-profile.md](./company-profile.md) §5.4's lifecycle comparison table describes Online Card Payments settlement-to-bank cardinality as "`1:1 or N:1`", while §5.6 and §5.7 of the same document and [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.5 explicitly describe typical `1:1` plus possible split (`1:N`) and grouped (`N:1`) deposits. `BR-010` and `BR-023` follow the explicit `1:1`, `1:N`, and `N:1` statements in the detailed workflow and operating-model sections. The summary-table wording is flagged for Project Owner review rather than silently treated as authoritative.
2. **Baseline file metadata headers — inherited governance note:** Several baseline documents (`business-context-and-operating-model.md`, `stakeholders-and-responsibilities.md`, `current-state-financial-workflow.md`, and `pain-points-and-business-problems.md`) show `Draft` / `Pending Review` in their on-disk status headers while downstream references record Project Owner approval in project history. They were used as baseline inputs in accordance with existing references; source headers were not modified. This metadata inconsistency is reported for Project Owner review and does not change any BR.
3. **Assumptions register path alignment (`OQ-027`):** The approved index lists `docs/01-business/assumptions-constraints-and-open-questions.md` while the register exists at `docs/01-business/assumptions-and-constraints.md`. This is already tracked by `OQ-027`; this document references the actual current file path and does not rename or reconcile either path.
4. **Unquantified scenario baseline — inherited limitation:** No empirical Northstar Commerce baseline, service level, fee schedule, cutoff threshold, or accuracy target exists. All acceptance criteria in this document are structural/qualitative or use explicitly declared synthetic fixtures; no performance, time-savings, or correctness guarantee is claimed (`CN-03`, `CN-09`).
5. **Partial-capture, refund, and adjustment scope:** Inclusion boundaries remain open under `OQ-012`; `BR-005`, `BR-007`, and `BR-008` state the obligation to handle represented events conservatively and report unresolved scope rather than treating all such events as confirmed in-scope or inventing rules.

---

## 7. References

1. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Navigation, roadmap, project baseline decisions, status lifecycle, and seed registers.
2. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Documentation principles, epistemic classifications, standard structure, identifier conventions, traceability mapping rules, and approval governance.
3. [company-profile.md](./company-profile.md) (`Approved`) — Fictional Northstar Commerce profile, `EGP` Online Card Payments baseline, actors, systems context, and scenario assumptions.
4. [business-context-and-operating-model.md](./business-context-and-operating-model.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval recorded in project history and later project references; source header not modified) — Baseline operating model, lifecycles, settlement/bank cardinalities, timestamps, and scenario questions.
5. [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval recorded in project history and later project references; source header not modified) — Stakeholders, handoffs, Finance Operations and Data Team boundaries, and governance questions `OQ-016`–`OQ-021`.
6. [current-state-financial-workflow.md](./current-state-financial-workflow.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval recorded in project history and later project references; source header not modified) — End-to-end four-stage workflow, exception scenarios, timestamps, and workflow questions `OQ-022`–`OQ-024`.
7. [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) (file metadata header shows `Draft` / `Pending Review`; explicitly approved by the Project Owner in project history; source header not modified) — Business Problem Register `BP-001`–`BP-017`, scenario assumptions including `ASM-015`, and `OQ-025`.
8. [business-goals-and-kpis.md](./business-goals-and-kpis.md) (`Draft` / `Pending Review`) — Provisional `BG-001`–`BG-006` and `KPI-001`–`KPI-012` labels, measurement definitions, integrity guardrails, and `OQ-026`.
9. [assumptions-and-constraints.md](./assumptions-and-constraints.md) (`Draft` / `Pending Review`) — `PD-01`–`PD-13`, `ASM-001`–`ASM-015`, `CN-01`–`CN-11`, `OQ-001`–`OQ-027`, and impact analysis.
10. Planned downstream documents *(not yet created)*:
    - `docs/02-domain/reconciliation-domain-model.md`
    - `docs/02-domain/conservative-matching-rules.md`
    - `docs/03-product/product-requirements.md`

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/01-business/business-requirements.md` (`Draft` / `Pending Review`) with 23 testable Business Requirements (`BR-001`–`BR-023`) covering end-to-end four-stage visibility, cross-source traceability without a universal identifier, all three adjacent reconciliation boundaries, documented `1:N`/`N:1` relationships, Conservative Matching and ambiguous candidates, explicit unmatched/exception handling, timing versus unexplained variance, gross-to-net decomposition, structural validation, completeness-check recording, evidence packets, run history/reprocessing, human investigation boundaries, read-only source integrity, Finance Operations/Data Team role separation, and reporting limitations. Added BP→BR (`BP-001`–`BP-017` all covered), BG→BR, BR→KPI, and BR→Open Questions/Constraints traceability; preserved all provisional `BG-001`–`BG-006`/`KPI-001`–`KPI-012` labels and all 27 unresolved Open Questions; introduced no new identifiers; documented source conflict/gap notes for Project Owner review. No other files were modified. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Refined traceability, classification, and dependencies: removed the unsupported `BR-010` reference from the `BP-008` coverage explanation to preserve the distinction between limited bank-reference identification (`BR-009`) and split/grouped deposit cardinality (`BR-010`/`BP-009`); reclassified `BR-006` as `Required — Baseline (rule-dependent)` in the Requirement Register and detailed requirement because exact expected-settlement eligibility and timing interpretation depend on unresolved `OQ-011`, `OQ-014`, and `OQ-022`; and removed irrelevant `OQ-021` references from `BR-006`, `BR-012`, and `BR-015` (including Section 5.4.4 and Section 6.2), retaining `OQ-021` only where formal completeness sign-off applies (`BR-016`, `BR-021`). All 23 `BR-NNN` IDs, all source IDs, scope, acceptance criteria, source-conflict notes, and `Draft` / `Pending Review` status are preserved. No other files were modified. |
