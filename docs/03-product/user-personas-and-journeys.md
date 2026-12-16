# MIZAN — User Personas and Journeys

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — User Personas and Journeys |
| **Document Path** | `docs/03-product/user-personas-and-journeys.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Current Project Phase** | **`Product Definition`** |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Preceding Product Document** | [product-vision-and-principles.md](product-vision-and-principles.md) (`Draft / Pending Review`) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` No user research was conducted. The personas and journeys below are **conceptual representations** built from the approved Business and Domain documentation of the fictional Northstar Commerce scenario. They are not based on interviews, surveys, observation, or real individuals. They contain no demographic details, personal names, or experience levels.

`[Verified Fact]` No MIZAN application, interface, or measured user behavior exists at the time of this draft.

---

## 2. Purpose and Scope

### 2.1 Purpose

This is the second Product Documentation document. It defines:

- the two established MIZAN user groups;
- one conceptual persona for each group;
- the needs behind their current problems;
- conceptual end-to-end journeys through reconciliation and investigation;
- how the two groups work together;
- practical journey scenarios grounded in the Domain documentation;
- high-level implications for future product design.

The document helps the Project Owner understand the user experience **before** product requirements, interface design, or implementation decisions are made.

### 2.2 In Scope

- User groups: **Finance Operations** (primary) and **Data Team** (secondary technical user) only.
- Two conceptual personas with responsibilities, goals, frustrations, information needs, in-scope decisions, out-of-MIZAN activities, expectations, and authority limits.
- Document-local user needs (`UN-001`–`UN-015`).
- Journey A (Finance Operations) and Journey B (Data Team), each with nine conceptual steps.
- Cross-functional collaboration rules that preserve `OQ-016`–`OQ-021`.
- Three Mermaid diagrams: two journeys and one collaboration diagram.
- Seven journey scenarios grounded in Domain definitions.
- High-level UX and interaction implications.
- Traceability to `BP`, `BR`, `BG`, `KPI`, `PD`, `ASM`, `CN`, and `OQ` identifiers.

### 2.3 Out of Scope

- `[Out of Scope]` Additional user groups, departments, job titles, or organizational hierarchy.
- `[Out of Scope]` User research, interviews, surveys, usability testing, or claims of observed behavior.
- `[Out of Scope]` Product requirements (`PR-NNN`), feature lists, or acceptance criteria.
- `[Out of Scope]` UI screens, navigation, dashboard layouts, CLI commands, API endpoints, wireframes, or interaction technology.
- `[Out of Scope]` Architecture, data schemas, algorithms, thresholds, or implementation decisions.
- `[Out of Scope]` Any case-closure, escalation, approval, or sign-off workflow.
- `[Out of Scope]` Resolving any Open Question or renumbering any identifier.
- `[Out of Scope]` AI or machine-learning capabilities.
- `[Out of Scope]` Claims of implementation, real-world performance, or measured benefit.

---

## 3. User Groups Overview

`[Project Decision]` MIZAN has exactly two established user groups. No other group is added.

| Attribute | Finance Operations | Data Team |
| :--- | :--- | :--- |
| **Priority** | **Primary business user** | **Secondary technical user** |
| **Source decision** | `PD-03`, `ASM-010` | `PD-04`, `ASM-011` |
| **Core responsibility** | Financial reconciliation review and initial exception investigation | Technical input preparation, validation, local run execution/support, and technical troubleshooting |
| **Main boundaries compared** | `Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, `Gateway Settlements ↔ Bank Transactions` (`PD-05`, `BR-001`) | Same four sources, as data inputs only |
| **Interaction with MIZAN** | Consumes reconciliation outcomes and evidence (`OQ-006` leaves the interaction mechanism open) | Prepares inputs, supports runs, reviews technical outcomes |
| **Does not do** | Does not repair source data files; does not hold unresolved formal approval authority | Does not make financial judgements or decide financial outcomes |
| **Primary governance gaps** | `OQ-016`–`OQ-020`, `OQ-025` | `OQ-017`, `OQ-021` |

**Boundary note:** The Customer, Northstar Commerce operations, Payment Gateway, Bank, and Delivery Provider are **not** MIZAN users (`stakeholders-and-responsibilities.md` §5.2). They are record sources or external parties and do not interact with the product.

---

## 4. User Personas

> `[Assumption]` Both personas are **conceptual role-based representations** of the fictional Northstar Commerce scenario. They are not real people. They are not derived from interviews or research.

### 4.1 Persona FO — Finance Operations Reviewer

| Persona Attribute | Description |
| :--- | :--- |
| **Persona Name** | **Persona FO — Finance Operations Reviewer** (generic role label, not an individual) |
| **User Group and Priority** | Finance Operations — **Primary** (`PD-03`, `ASM-010`) |
| **Main Responsibilities** | Reviews financial completeness and consistency across orders, gateway payments, settlement batches, and corporate bank deposits; performs initial exception investigation; traces supporting evidence across source records; assesses whether a gap looks like timing, documented fee/refund activity, or an unresolved anomaly; prepares investigation notes and follow-up requests outside MIZAN. |
| **Primary Goals** | Confirm that eligible orders have captured payments, that captures and refunds reached settlement, that gross-to-net differences are explained by documented components, and that net payouts reached the bank; keep genuinely unexplained differences visible and honestly unresolved; spend effort on real exceptions, not manual cross-checking (`BG-001`, `BG-002`, `BG-003`, `BG-004`). |
| **Main Frustrations and Pain Points** | Records are fragmented across four independent sources with different identifiers, timestamps, and granularities (`BP-001`, `BP-002`, `BP-008`, `BP-012`); multiple attempts and duplicate captures obscure status (`BP-003`, `BP-004`); refunds are hard to trace (`BP-006`); gross-to-net differences are hard to explain (`BP-007`); split and grouped bank credits resist one-to-one pairing (`BP-009`); normal delays look like missing money (`BP-010`, `BP-014`); evidence and outcomes are hard to preserve and explain later (`BP-015`, `BP-016`). |
| **Information They Need** | Which boundary and comparison unit was evaluated; the source records considered; available and missing evidence; stage timestamps kept separate (`Order Created At`, `Payment Captured At`, `Settlement Date`, `Bank Posting Date`, `Data Ingestion Time`); batch membership; documented settlement components; the run, input snapshot, and rule version; explicit unresolved markers. |
| **Decisions They May Make (Established Responsibility)** | Perform initial investigation and business assessment of flagged exceptions; recommend next follow-up steps; request technical investigation from the Data Team for suspected export or ingestion defects (`ASM-010`, `BR-021`). |
| **Activities Outside MIZAN** | Recording investigation notes and assessment findings; preparing escalation notes; following up with Northstar Commerce operations, the Payment Gateway, or the Bank; keeping a personal or team record of open items. |
| **What They Expect From MIZAN** | Explicit separation of confirmed, ambiguous, and unmatched outcomes; traceable evidence for each outcome; clear run context and limitations; no forced matches; no invented explanations; no changes to source records; understandable difference between a technical data issue and a financial exception. |
| **What MIZAN Must Not Assume About Their Authority** | Must not assume they can approve a discrepancy resolution or close a case (`OQ-016`); break a cross-team disagreement (`OQ-017`); approve a source-record change (`OQ-018`); confirm or escalate a delayed payout (`OQ-019`); own refund/chargeback review (`OQ-020`); or sign off data completeness (`OQ-021`). Must not treat their investigation note as an approved financial decision. |

### 4.2 Persona DT — Data Team Engineer

| Persona Attribute | Description |
| :--- | :--- |
| **Persona Name** | **Persona DT — Data Team Engineer** (generic role label, not an individual) |
| **User Group and Priority** | Data Team — **Secondary technical user** (`PD-04`, `ASM-011`) |
| **Main Responsibilities** | Prepares source input files (initially synthetic datasets); validates file structure and record quality; supports local reconciliation runs; investigates ingestion, parsing, and processing failures; supports reproducibility and controlled reprocessing; helps ensure Finance Operations receives technically understandable outputs. |
| **Primary Goals** | Provide structurally valid, complete, non-corrupted inputs; make runs repeatable and traceable to an input snapshot and rule version; surface technical data defects clearly and early; keep technical problems separate from financial questions (`BG-003`, `BG-004`, `BG-005`). |
| **Main Frustrations and Pain Points** | Exports omit records or duplicate rows across overlapping extracts (`BP-011`); records carry blank references, inconsistent date formats or timezones, and inconsistent statuses (`BP-012`); period cutoffs make in-flight transactions look missing (`BP-014`); a reprocessing run can change outcomes if the input or rule identity is not controlled (`BR-018`); technical defects can be mistaken for financial discrepancies (`BP-015`, `BP-016`). |
| **Information They Need** | Input file structure expectations; validation results at file and record level; completeness evidence; the input snapshot identity and rule version for each run; run history; explicit technical reason codes; the comparison of outcomes across runs; the distinction between stage-level processing outcomes and boundary-level dispositions (`BR-001`, `BR-015`, `BR-016`, `BR-018`). |
| **Decisions They May Make (Established Responsibility)** | Technical choices about input validation checks, local run troubleshooting, and reporting technical data defects — without accounting judgements or changes to financial facts (`ASM-011`). |
| **Activities Outside MIZAN** | Generating or curating synthetic source exports; maintaining local files and folders; keeping technical logs; diagnosing encoding, delimiter, or timestamp parsing errors; writing technical notes for Finance Operations. |
| **What They Expect From MIZAN** | Clear validation feedback; explicit technical outcomes; stable run and input identity; controlled reprocessing with visible added, dropped, changed, or regrouped outcomes; no silent input mutation; no financial conclusions drawn from technical conditions. |
| **What MIZAN Must Not Assume About Their Authority** | Must not assume they decide whether a variance is acceptable or closed (`OQ-016`); break a technical-versus-financial dispute (`OQ-017`); approve or perform source-record corrections (`OQ-018`); own delayed payout confirmation or escalation (`OQ-019`); govern refund/chargeback review (`OQ-020`); or formally sign off data completeness (`OQ-021`). |

---

## 5. User Needs

> **`UN-NNN` labels are provisional and document-local.** They exist only inside this document for readability. They are not an approved global identifier convention, and they do not create a requirement register.

| Need ID | User Group | Need Statement | Business Problems | Business Requirements | Related Goals / KPIs | Priority Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `UN-001` | Finance Operations | See outcomes across all three adjacent reconciliation boundaries in one coherent view, without losing the boundary each outcome belongs to. | `BP-001`, `BP-005`, `BP-008`, `BP-010` | `BR-001` | `BG-001`; `KPI-001`, `KPI-003` | The four-stage workflow is the baseline scope. A partial view cannot show whether money moved end to end. |
| `UN-002` | Finance Operations | Follow each outcome back to the actual source records, even when no universal identifier exists across sources. | `BP-002`, `BP-008`, `BP-012`, `BP-015` | `BR-002` | `BG-005`; `KPI-011` | No cross-system key is assumed. Without traceable linkage the user cannot verify anything. |
| `UN-003` | Finance Operations | Tell stage-level processing outcomes apart from boundary-level dispositions, so a rejected input row is not read as an unmatched payment. | `BP-011`, `BP-015` | `BR-001`, `BR-022` | `BG-002`; `KPI-006`, `KPI-008` | Mixing the two dimensions creates false financial conclusions. |
| `UN-004` | Finance Operations | See ambiguous candidates as their own explicit outcome, with the full candidate set preserved. | `BP-002`, `BP-013` | `BR-013` | `BG-002`; `KPI-002`, `KPI-009` | An arbitrary pick would hide a possible duplicate or missing link. Safety takes priority over match rate. |
| `UN-005` | Finance Operations | Review a consolidated evidence view for each unresolved case instead of assembling records by hand. | `BP-015`, `BP-016` | `BR-017` | `BG-005`; `KPI-011` | Investigation is the main product use. Evidence assembly is the largest manual cost. |
| `UN-006` | Finance Operations | Separate documented settlement components (fees, refund deductions) from the unexplained residual. | `BP-006`, `BP-007` | `BR-008`, `BR-022` | `BG-004`; `KPI-004` | Normal netting must not count as a discrepancy, and a real residual must not be hidden by a fee label. |
| `UN-007` | Finance Operations | Distinguish a recorded timing observation from a real delay breach or discrepancy. | `BP-005`, `BP-010`, `BP-014` | `BR-011`, `BR-012` | `BG-004`; `KPI-003`, `KPI-008` | Equal dates are not required. Timing rules are unresolved, so the user must see the observation without an invented verdict. |
| `UN-008` | Finance Operations | Understand the run context and its limits: input snapshot, period, rule version, and known evidence gaps. | `BP-016` | `BR-018`, `BR-022` | `BG-005`; `KPI-012` | An outcome without context cannot be interpreted or defended later. |
| `UN-009` | Finance Operations | Keep an item visibly unresolved when evidence or authority is insufficient, and retain investigation context across runs where supported. | `BP-015`, `BP-016` | `BR-019` | `BG-006`; `KPI-011` | Forced closure is a safety failure. Retained-status scope stays open (`OQ-025`). |
| `UN-010` | Finance Operations | Clearly identify which issues are technical data problems, so they can be routed to the Data Team instead of investigated as financial anomalies. | `BP-011`, `BP-012` | `BR-021` | `BG-003`, `BG-006`; `KPI-006` | Wrong routing wastes effort and misattributes accountability. |
| `UN-011` | Data Team | Receive clear file-level and record-level validation results, with reason codes, before and after a run. | `BP-011`, `BP-012` | `BR-015` | `BG-003`; `KPI-006` | Valid inputs are the precondition for any trustworthy outcome. |
| `UN-012` | Data Team | Record and review completeness evidence for each input set, without claiming formal sign-off. | `BP-011`, `BP-014` | `BR-016` | `BG-004`; `KPI-007` | Missing export slices would make every downstream conclusion unreliable. Sign-off stays open (`OQ-021`). |
| `UN-013` | Data Team | Reprocess under a controlled input snapshot and rule version, and see added, dropped, changed, or regrouped outcomes. | `BP-011`, `BP-014`, `BP-015`, `BP-016` | `BR-018` | `BG-003`, `BG-005`; `KPI-012` | Repeatability is required to trust results across runs, and changed outcomes must never be hidden. |
| `UN-014` | Data Team | Produce technically understandable outputs and limitations that Finance Operations can act on. | `BP-015`, `BP-016` | `BR-021`, `BR-022` | `BG-003`, `BG-006`; `KPI-005` | Handoff quality decides whether Finance Operations trusts the run. |
| `UN-015` | Data Team | Work with a product that never changes source records, so source evidence stays intact. | `BP-012`, `BP-016` | `BR-020` | `BG-006` | Source integrity protects auditability and makes reruns meaningful. |

**Note:** These needs are problem statements, not product requirements. They do not set interface behavior, thresholds, priorities for release, or acceptance criteria.

---

## 6. Finance Operations Journey

### 6.1 Journey A — Reconciliation and Investigation (Conceptual)

| # | Step | User Goal | Information Needed | Expected Product Support | Possible Friction or Failure | Expected Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Receives or accesses reconciliation results** | Get the outcomes of a completed run for the period in question. | Run identity, period, which boundaries were evaluated, and the outcome counts by boundary. | Present results grouped by boundary and comparison unit, with explicit counts of confirmed, ambiguous, and unmatched outcomes. | Results arrive without clear run or period identity; counts are blended across boundaries. | User knows which run they are looking at and which boundaries it covers. |
| 2 | **Understands run context and its limitations** | Judge how far the results can be trusted before investigating them. | Input snapshot, period coverage, rule/configuration version, evidence gaps, and any validation or completeness conditions. | Show run context and limitations next to the results, with missing evidence stated rather than omitted (`BR-018`, `BR-022`). | Limitations are hidden or buried; evidence gaps look like clean data. | User understands what the run could and could not evaluate. |
| 3 | **Reviews the three adjacent boundaries** | Confirm each boundary was evaluated and see where problems concentrate. | Per-boundary coverage, outcome counts, and relationship compositions (`1:1`, `1:N`, `N:1`). | Report the three boundaries separately, with stage-level processing outcomes kept separate from boundary dispositions (`BR-001`). | Boundaries are merged, so a settlement gap is read as a bank gap. | User forms a boundary-level picture before opening any single case. |
| 4 | **Inspects confirmed, ambiguous, and unmatched outcomes** | Understand what is settled, what is uncertain, and what needs work. | Outcome labels, reason categories or unresolved markers, and candidate sets for ambiguous cases. | Keep the three dispositions distinct; never count an ambiguous candidate as confirmed (`BR-013`, `BR-014`). | Ambiguous cases are silently resolved or ranked; unmatched items are labelled as loss. | User has a worklist of genuinely unresolved cases. |
| 5 | **Opens an unresolved case for investigation** | Focus on one case and see why it was surfaced. | Case identity, boundary, comparison unit, reason category, and related observations. | Provide a consolidated case view that keeps related observations separate from the primary condition (`BR-017`). | Related conditions are collapsed into one invented cause. | User has a clear starting point and knows what is in question. |
| 6 | **Reviews source records and available evidence** | Verify the condition against actual records instead of a summary. | Source identifiers and references where available, amounts, stage timestamps, batch membership, and explicit unavailable-field markers. | Provide traceable links to the underlying source records with unavailable fields marked, not filled in (`BR-002`, `BR-017`). | Links are missing; unavailable fields are blank with no marker; values are repaired silently. | User can see what evidence exists and what does not. |
| 7 | **Distinguishes documented components from unexplained residuals** | Decide whether a difference is normal or still unexplained. | Gross and net amounts, documented fee/refund/adjustment components, and the residual after those components. | Show documented components as variance explanation, and keep any residual separately visible and unexplained (`BR-008`, `BR-022`). | A fee label is applied to an unmatched residual; a documented refund is treated as a discrepancy. | User knows exactly how much remains unexplained. |
| 8 | **Performs human assessment and records or communicates findings where supported** | Apply business judgement and keep a usable record of it. | Case evidence, timing observations, run context, and a place to note findings where the product supports it. | Support investigation without asserting a cause; where retained status or notes exist, keep them attached to the case and run (`BR-019`). | Findings are lost between runs; the product asserts a root cause the user did not confirm. | User has an assessment they can act on and explain. |
| 9 | **Leaves unresolved items explicitly unresolved when evidence or authority is insufficient** | Avoid a false closure. | Explicit unresolved status, recorded evidence gaps, and the authority limits that apply. | Keep the case open and visible with its evidence; never auto-close, write off, or adjust (`BR-019`, `CN-05`, `CN-06`). | The product forces closure or drops the case from view on reprocessing. | The case stays open and traceable for the correct owner. |

**Governance boundary:** Formal discrepancy approval or closure (`OQ-016`), cross-team tie-breaking (`OQ-017`), source-record change approval (`OQ-018`), delayed payout confirmation and escalation (`OQ-019`), and refund/chargeback review ownership (`OQ-020`) remain unresolved. This journey does not define a case-closure workflow, an escalation authority, or a formal approval process.

### 6.2 Diagram A — Finance Operations Journey

```mermaid
flowchart TD
    A["Receive reconciliation results<br/>run identity and period"] --> B["Understand run context<br/>snapshot, rules, evidence gaps"]
    B --> C["Review three boundaries<br/>Orders-Payments, Payments-Settlements, Settlements-Bank"]
    C --> D{"Outcome per<br/>comparison unit"}
    D -->|"Confirmed Match"| E["Accept boundary-level confidence<br/>no further action needed here"]
    D -->|"Ambiguous Candidate"| F["Review preserved candidate set<br/>no candidate selected by MIZAN"]
    D -->|"Unmatched / Exception"| G["Open unresolved case<br/>reason category recorded"]
    F --> G
    G --> H["Review source records<br/>and available evidence"]
    H --> I["Separate documented components<br/>from unexplained residual"]
    I --> J["Human assessment<br/>record or communicate findings"]
    J --> K{"Evidence and authority<br/>sufficient?"}
    K -->|"Yes, within user responsibility"| L["Assessment recorded<br/>follow-up recommended"]
    K -->|"No"| M["Item stays explicitly unresolved<br/>left for the correct owner"]
    M -.->|"Governance questions remain open<br/>OQ-016 to OQ-021"| N["No closure, escalation,<br/>or adjustment by MIZAN"]
```

---

## 7. Data Team Journey

### 7.1 Journey B — Input Preparation and Reconciliation Run Support (Conceptual)

| # | Step | User Goal | Required Information | Expected Product Support | Possible Friction or Failure | Expected Outcome |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | **Receives the synthetic source datasets** | Know which files belong to the period and which sources they represent. | File names, source category (Orders, Payments, Settlements, Bank), period coverage, and export context. | Accept the four source categories and report which inputs were found (`BR-001`, `BR-015`). | Files are ambiguous by name; overlapping extracts are not distinguishable. | The input set is identified before any check begins. |
| 2 | **Prepares the input files** | Assemble a complete, consistent input set for the run. | Expected structure, required fields, `EGP` amount format, timestamp format, and encoding expectations. | State input expectations clearly and treat inputs as read-only (`BR-015`, `BR-020`). | The product silently repairs values instead of reporting them. | Inputs are prepared without changing source values. |
| 3 | **Checks file structure and record quality** | Confirm the files can be parsed and used. | File-level and record-level validation results with reason codes (`BR-015`). | Report structural failures separately from financial outcomes. | Validation messages are vague or combined with financial labels. | Technical condition is known and explainable. |
| 4 | **Identifies incomplete, malformed, duplicated, or inconsistent inputs** | Decide what to fix before running, and what to report. | Row-level findings: missing fields, invalid formats, duplicated rows across extracts, inconsistent statuses, completeness gaps (`BP-011`, `BP-012`). | Surface each condition with a technical reason and preserve the original values. | Duplicate export rows are mistaken for duplicate financial captures; ownership of a technical-versus-financial disagreement is not assigned (`OQ-017`). | Each condition is visible and routed as a technical issue; the final owner of a disputed classification and the completeness sign-off authority remain open (`OQ-017`, `OQ-021`). |
| 5 | **Supports a local reconciliation run** | Run against a declared, fixed input snapshot. | Snapshot identity, rule/configuration version, and run initiation context. | Keep each run bound to one snapshot and rule version (`BR-018`, `PD-09`). | The snapshot changes between attempts, so runs are not comparable. | A run exists with a traceable identity. |
| 6 | **Reviews technical validation and processing outcomes** | See what the run processed, rejected, or marked not applicable. | Stage-level processing outcomes with reason codes, separate from boundary dispositions (`BR-001`). | Report the two dimensions separately and never merge them. | A rejected row is read as an unmatched financial event. | Technical outcomes are understood and reportable. |
| 7 | **Supports controlled reprocessing when needed** | Repeat the run without hidden changes. | Same snapshot and rule version, plus the previous run history. | Preserve run history and compare outcomes across runs (`BR-018`). | The previous run is overwritten or lost. | A second run is comparable to the first. |
| 8 | **Compares run results and identifies changed, added, dropped, or regrouped outcomes** | Understand exactly what changed and why. | Stable outcome identity, union denominator, and per-outcome comparison (`BR-018`, `BR-022`). | Surface added, dropped, changed, and regrouped outcomes visibly rather than hiding them. | Differences are summarised without detail, or stable identity is missing. | The difference set is explicit and can be explained. |
| 9 | **Communicates technical limitations to Finance Operations** | Make sure financial review is not based on a known technical weakness. | Validation summary, completeness evidence, run limitations, and unresolved technical conditions. | Provide an understandable technical summary with explicit limitations (`BR-021`, `BR-022`). | The handoff is a raw log; Finance Operations cannot tell what is missing. | Finance Operations knows what the run could not guarantee. |

### 7.2 Diagram B — Data Team Journey

```mermaid
flowchart TD
    A["Receive synthetic source datasets<br/>Orders, Payments, Settlements, Bank"] --> B["Prepare input files<br/>structure and formats preserved"]
    B --> C["Check file structure<br/>and record quality"]
    C --> D{"Validation<br/>condition found?"}
    D -->|"Yes"| E["Identify incomplete, malformed,<br/>duplicated, or inconsistent inputs"]
    E --> F["Report technical condition<br/>original values preserved"]
    D -->|"No"| G["Support local reconciliation run<br/>fixed input snapshot and rule version"]
    F --> G
    G --> H["Review technical validation<br/>and processing outcomes"]
    H --> I{"Reprocessing<br/>needed?"}
    I -->|"Yes"| J["Rerun on same snapshot<br/>and rule version"]
    J --> K["Compare run results<br/>added, dropped, changed, regrouped"]
    I -->|"No"| L["Communicate technical limitations<br/>to Finance Operations"]
    K --> L
    L --> M["Finance Operations reviews<br/>financial outcomes"]
```

---

## 8. Cross-Functional Collaboration

### 8.1 Established Division of Responsibility

| Area | Finance Operations | Data Team | Source |
| :--- | :--- | :--- | :--- |
| Business and financial review | **Owns** | No role | `ASM-010`, `BR-021` |
| Initial exception investigation | **Owns** | No role | `ASM-010`, `BR-019` |
| Technical input preparation | Consumes the result | **Owns** | `ASM-011`, `BR-015` |
| Input validation and completeness evidence | Receives the evidence | **Owns execution** | `ASM-011`, `BR-016` |
| Local run execution and support | No role | **Owns** | `ASM-011`, `BR-018` |
| Technical troubleshooting | Requests it | **Owns** | `ASM-011`, `BR-021` |
| Financial outcome classification | **Owns assessment** | No role | `BR-021` |
| Read-only source integrity | Bound by it | Bound by it | `BR-020`, `CN-05` |
| Formal approval, closure, sign-off | Not established | Not established | `OQ-016`–`OQ-021` |

### 8.2 Collaboration Rules

1. **A technical data-quality issue does not automatically become a financial discrepancy.** A malformed row, duplicate export row, or blank field is a technical condition until evidence shows a financial event (`BR-015`, `BR-021`).
2. **A financial investigation is not a technical decision.** The Data Team does not assess whether a variance is acceptable, and does not change amounts to force a match (`ASM-011`, `BR-020`).
3. **Both groups must understand the same evidence.** Issue context and evidence must be readable by both groups, not only by one (`BR-017`, `BR-022`).
4. **Routing is two-way.** Finance Operations can send a suspected export or ingestion defect to the Data Team; the Data Team can report an unresolved technical limitation that affects financial review (`BR-021`, `BR-022`).
5. **No merged decision authority.** When the two groups disagree about whether a case is technical or financial, the product must keep the case visible and unresolved (`OQ-017`). It must not pick a side.

### 8.3 Preserved Governance Questions

| Open Question | Preserved Meaning | Effect on Collaboration |
| :--- | :--- | :--- |
| `OQ-016` | Who approves a financial discrepancy resolution or accepts a discrepancy for closure. | No closure action is defined for either group. |
| `OQ-017` | Who owns the final decision when Finance Operations and the Data Team disagree on technical defect versus financial anomaly. | Disagreement stays explicit; no tie-break is assigned. |
| `OQ-018` | Who approves changes or adjustments to source financial records. | Corrections stay outside MIZAN for both groups. |
| `OQ-019` | Who confirms a delayed gateway payout and escalates settlement or deposit delays. | Delayed payouts remain open items without an assigned owner. |
| `OQ-020` | Who owns review of refunds, partial refunds, and chargebacks. | Refund review ownership is not assigned to either group. |
| `OQ-021` | Who signs off periodic data completeness before Finance Operations relies on a run. | Completeness evidence is recorded, but no sign-off is claimed. |

### 8.4 Diagram C — Collaboration

```mermaid
flowchart LR
    subgraph FO["Finance Operations - Primary user"]
        FO1["Business and financial review"]
        FO2["Initial exception investigation"]
        FO3["Assessment and follow-up notes<br/>outside MIZAN"]
    end

    subgraph MZ["MIZAN - Read-only reconciliation support"]
        M1["Boundary-level dispositions<br/>Confirmed, Ambiguous, Unmatched"]
        M2["Traceable evidence packets<br/>and run context"]
        M3["Technical validation results<br/>kept separate"]
    end

    subgraph DT["Data Team - Secondary technical user"]
        DT1["Input preparation"]
        DT2["Validation and completeness evidence"]
        DT3["Local run execution and reprocessing"]
        DT4["Technical troubleshooting"]
    end

    DT1 --> DT2
    DT2 --> M3
    DT3 --> M1
    DT4 --> M3
    M1 --> FO1
    M2 --> FO2
    M3 -.->|"Technical issue routed to Data Team"| DT4
    DT2 -.->|"Completeness evidence shared"| FO1
    FO2 --> FO3
    FO3 -.->|"Suspected export or ingestion defect"| DT4

    M1 --- G["No financial decisions by MIZAN<br/>No source changes<br/>OQ-016 to OQ-021 remain open"]
    M2 --- G
```

---

## 9. Journey Scenarios

> All scenarios use the fictional Northstar Commerce case study with synthetic data (`PD-02`, `PD-08`, `ASM-002`). **No financial amounts, date offsets, timing thresholds, fee rates, or vendor-specific rules are introduced.** Where a number or rule would be needed, the scenario stays conceptual and the rule stays open.

### 9.1 Scenario 1 — An Order With Multiple Payment Attempts

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Finance Operations (primary); Data Team only if the attempt history looks like a source defect. |
| **What They Observe** | One order shows several payment attempts, some declined, with one or more capture records. The status is not obvious from the order record alone. |
| **Evidence Needed** | Full attempt, authorization, capture, and refund history; capture identifiers where available; amounts; timestamps; order eligibility context. |
| **What MIZAN Should Help Them Understand** | That attempts are not captures; which capture, if any, is linked to the order; whether the capture pattern is a review condition for possible duplication. |
| **What Remains Unresolved** | Whether multiple captures are duplicates, a partial-capture case, or a refundable error; partial-capture scope (`OQ-012`); refund review ownership (`OQ-020`); order eligibility milestone (`OQ-010`). |
| **References** | `BP-003`, `BP-004`, `BR-003`, `BR-004`, `BR-005`, `BR-023`, `ASM-008`, `OQ-012`, `OQ-020` |

### 9.2 Scenario 2 — A Captured Payment Not Yet in a Settlement Batch

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Finance Operations; Data Team if the settlement export itself looks incomplete. |
| **What They Observe** | A capture exists with a capture timestamp, but no matching settlement line is found in the available settlement evidence. |
| **Evidence Needed** | Capture record and timestamp, settlement report coverage and period, batch contents, available payout status, and the declared expected-settlement rule. |
| **What MIZAN Should Help Them Understand** | That the capture is not confirmed at the settlement boundary, that this is not proof of loss, and whether the cause could be normal timing, an export gap, or a genuine settlement gap. |
| **What Remains Unresolved** | Whether the capture is delayed, omitted from the export, or missing from settlement; timing tolerances (`OQ-022`); gateway and account scope (`OQ-011`); paid-out status confirmation (`OQ-019`). |
| **References** | `BP-005`, `BR-006`, `BR-011`, `BR-014`, `BR-022`, `OQ-011`, `OQ-014`, `OQ-019`, `OQ-022` |

### 9.3 Scenario 3 — A Settlement Payout Split Across Multiple Bank Transactions

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Finance Operations. |
| **What They Observe** | One settlement net payout does not pair with one bank credit. Several bank credits appear to relate to it. |
| **Evidence Needed** | Settlement net payout and settlement date, candidate bank credits with amounts, posting dates, and references or narratives, and declared comparison-unit rules. |
| **What MIZAN Should Help Them Understand** | That split `1:N` mapping is a permitted baseline pattern; which composition is supported by evidence and which is not; that a candidate set is preserved rather than guessed. |
| **What Remains Unresolved** | Whether the specific composition is confirmed; whether a shared reference is reliable; exact candidate criteria (`OQ-004`); bank reference reliability (`ASM-013`). |
| **References** | `BP-009`, `BR-009`, `BR-010`, `BR-023`, `ASM-013`, `OQ-004`, `OQ-011` |

### 9.4 Scenario 4 — Multiple Plausible Matching Candidates

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Finance Operations. |
| **What They Observe** | Two or more records are plausible counterparts for the same comparison unit, with no evidence that separates them. |
| **Evidence Needed** | The candidate set, each candidate's amounts, dates, references, batch context, and the declared candidate criteria and rule version. |
| **What MIZAN Should Help Them Understand** | That the case is an Ambiguous Candidate, not a Confirmed Match; that no candidate was chosen; that the case counts toward coverage but not confirmed matches. |
| **What Remains Unresolved** | Exact candidate and ambiguity criteria (`OQ-004`); whether the user has authority to resolve the ambiguity (`OQ-016`). |
| **References** | `BP-002`, `BP-013`, `BR-013`, `CN-07`, `KPI-009`, `OQ-004`, `OQ-016` |

### 9.5 Scenario 5 — A Documented Gateway Fee With a Possible Unexplained Residual

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Finance Operations. |
| **What They Observe** | Gross and net settlement amounts differ. A documented component is present and explains part of the difference. A remainder is still unexplained. |
| **Evidence Needed** | Settlement report breakdown, documented component amount and type, gross captured total, net payout, and the arithmetic of the residual. |
| **What MIZAN Should Help Them Understand** | That a documented component is variance explanation, not a discrepancy; that it explains only the part it supports; that the residual stays visible and unexplained. |
| **What Remains Unresolved** | Whether the residual is an undocumented fee, an error, or a loss — none may be assumed; fee and adjustment scope (`OQ-012`, `OQ-014`); no fee rate may be invented (`CN-08`). |
| **References** | `BP-006`, `BP-007`, `BR-007`, `BR-008`, `BR-022`, `CN-08`, `OQ-012`, `OQ-014` |

### 9.6 Scenario 6 — An Incomplete Source CSV File

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Data Team (primary in this scenario); Finance Operations receives the limitation. |
| **What They Observe** | A source file is missing a period slice, or record counts are lower than expected, or the file cannot be parsed. |
| **Evidence Needed** | File identity, expected period coverage, record counts, validation results, and completeness evidence for the input set. |
| **What MIZAN Should Help Them Understand** | That this is a technical data-quality condition, not a financial discrepancy; which inputs were affected; that absent records are not proof that money is missing. |
| **What Remains Unresolved** | Whether Finance Operations may rely on the run; who signs off completeness (`OQ-021`); how period edges and in-flight items are handled (`OQ-023`). |
| **References** | `BP-011`, `BP-012`, `BP-014`, `BR-015`, `BR-016`, `BR-021`, `KPI-007`, `OQ-021`, `OQ-023` |

### 9.7 Scenario 7 — A Reprocessing Run That Produces Changed Outcomes

| Aspect | Description |
| :--- | :--- |
| **User Involved** | Data Team (run and comparison); Finance Operations (interprets the effect on open cases). |
| **What They Observe** | A rerun on the same input snapshot and rule version produces outcomes that were added, dropped, changed, or regrouped compared with the earlier run. |
| **Evidence Needed** | Both runs' identities, the shared snapshot and rule version, stable outcome identity, and the union comparison of outcomes. |
| **What MIZAN Should Help Them Understand** | Exactly which outcomes changed, and that a change is not automatically a financial discrepancy or a correctness proof. |
| **What Remains Unresolved** | Whether an open investigation kept its context across runs (`OQ-025`); how period edges affect the comparison (`OQ-023`); whether any change indicates a processing defect. |
| **References** | `BP-014`, `BP-015`, `BP-016`, `BR-018`, `BR-022`, `KPI-012`, `OQ-023`, `OQ-025` |

---

## 10. UX and Interaction Implications

> These are **conceptual implications for future design**, not interface decisions. `OQ-006` leaves the Finance Operations interaction model unresolved. No screens, navigation, layouts, commands, or endpoints are defined here.

| Implication | Why It Matters | What Is Not Decided |
| :--- | :--- | :--- |
| **Technical validation and financial outcomes must stay visibly separate.** | A rejected row and an unmatched payment are different conditions with different owners (`BR-021`). | How the separation is presented. |
| **Source evidence and missing evidence must both be visible.** | Missing evidence must never be shown as empty or clean data (`BR-002`, `BR-017`, `BR-022`). | How evidence is displayed or linked. |
| **Ambiguous and unmatched outcomes must be explicit.** | Users must see uncertainty, not a forced result (`BR-013`, `BR-014`). | How candidate sets are presented. |
| **Run context and limitations must be understandable.** | Outcomes cannot be interpreted without snapshot, period, rule version, and gaps (`BR-018`, `BR-022`). | Where context is shown. |
| **Investigation context must be traceable.** | The user needs to return to a case and see its earlier evidence and findings where supported (`BR-017`, `BR-019`, `OQ-025`). | Retention and status model. |
| **Stage-level processing outcomes and boundary-level dispositions must be distinct.** | Merging them creates false financial conclusions (`BR-001`). | Reporting structure. |
| **The two user groups need different but consistent views.** | Each group needs its own task focus on the same evidence (`BR-021`). | Whether views differ by role at all. |
| **The product must never look like an approval or closure system.** | Authority is unresolved (`OQ-016`–`OQ-020`). | Any case-closure interaction. |
| **Source records must always appear read-only.** | Any implied editing would break source integrity (`BR-020`, `CN-05`). | No editing behavior is considered. |
| **The product must not imply AI or automation of financial judgement.** | Outcomes are rule-governed and explainable (`CN-06`, `CN-07`). | No AI/ML capability is in scope. |

---

## 11. Assumptions and Open Questions

### 11.1 Inherited Assumptions Used Here

| ID | Preserved Meaning | Use in This Document |
| :--- | :--- | :--- |
| `ASM-002` | Scenario gaps and discrepancies are designed cases, not verified real-world incidents. | All personas, journeys, and scenarios are conceptual and scenario-based. |
| `ASM-008` | Baseline payment flow includes declines, cancellations, retries, and capture timing variation. | Scenario 1 (multiple attempts) and the Orders ↔ Payments boundary. |
| `ASM-010` | Finance Operations performs initial investigation and business assessment. | Persona FO responsibilities and Journey A. |
| `ASM-011` | Data Team handles technical data readiness, pipeline execution, and reliability. | Persona DT responsibilities and Journey B. |
| `ASM-013` | Source exports use differing identifiers and references; bank narratives may not carry batch IDs. | Traceability need `UN-002` and Scenario 3. |
| `ASM-015` | Manual investigation effort is high across fragmented sources. | Problem framing for both personas. |
| `CN-03`, `CN-09` | Evaluation uses synthetic data only; no real-world performance claims. | Scenario disclaimer. |
| `CN-05`, `CN-06` | No source mutation, refunds, journal entries, or adjustments. | Journey A step 9 and `UN-015`. |

### 11.2 Open Questions Preserved (Unresolved)

All questions remain open. None is answered or resolved by this document.

| ID | Preserved Question (short form) | Possible Effect on Personas or Journeys |
| :--- | :--- | :--- |
| `OQ-001` | Domain-rule traceability identifier prefix (for example `DR-NNN`) versus document-section references. | Traceability only; no journey effect. |
| `OQ-002` | Whether empty domain subdirectories remain untracked in Git until documents are authored. | Repository governance only; no persona or journey effect. |
| `OQ-003` | Fictional operational details that define Northstar Commerce's initial workflow (order capture, payment methods, gateway settlement cycles, bank statement structures). | Journey B validation expectations and Journey A evidence reading; scenario details remain provisional. |
| `OQ-004` | Exact Conservative Matching rules, tolerance boundaries, and ambiguity criteria. | Scenarios 3 and 4; `UN-004`. |
| `OQ-005` | Synthetic dataset volume, schema shapes, and discrepancy patterns. | Journey B steps 1 and 3–4; synthetic fixture design for all scenarios. |
| `OQ-006` | Finance Operations interaction model and interface. | All of Journey A; no interface is defined here. |
| `OQ-007` | Scenario problem frequency, severity, financial impact, and operational consequences. | No journey step changes; prevents severity, frequency, or impact claims about persona pain points. |
| `OQ-008` | Future payment channel scope (COD, Direct Bank Transfers). | Out of baseline for both personas. |
| `OQ-009` | Future currency and FX scope. | Out of baseline; `EGP` only. |
| `OQ-010` | Order eligibility and recognition milestone. | Scenario 1; Orders ↔ Payments eligibility. |
| `OQ-011` | Gateway, merchant account, and bank account scope. | Scenario 2 and settlement evidence coverage. |
| `OQ-012` | Refund, chargeback, fee, and adjustment scope. | Scenarios 1 and 5. |
| `OQ-013` | Fictional scenario parameters for discrepancy frequency, severity, and KPI targets. | Synthetic scenario design; prevents severity or KPI target claims. |
| `OQ-014` | Gateway fee and settlement timing parameters. | Scenario 5 and settlement timing. |
| `OQ-015` | Order source-of-truth system (OMS only or also an accounting/ERP ledger). | Journey A Orders ↔ Payments evidence reading; whether another comparison source exists is unknown. Timestamp semantics remain scenario details under `OQ-003`, not an authority question. |
| `OQ-016` | Discrepancy resolution approval and closure authority. | Journey A step 9; Persona FO authority limits. |
| `OQ-017` | Cross-team disagreement ownership. | Collaboration rule 5; both personas. |
| `OQ-018` | Source financial record change approval. | Persona FO and Persona DT authority limits. |
| `OQ-019` | Delayed payout confirmation and escalation. | Scenario 2; Persona FO authority limits. |
| `OQ-020` | Refund and chargeback review ownership. | Scenarios 1 and 5. |
| `OQ-021` | Data completeness sign-off. | Scenario 6; `UN-012`. |
| `OQ-022` | Timing tolerances and delay thresholds. | Scenarios 2 and 7; `UN-007`. |
| `OQ-023` | Period cutoff and in-flight handling. | Scenarios 6 and 7. |
| `OQ-024` | Order confirmation versus capture sequence. | Scenario 1. |
| `OQ-025` | Investigation status and evidence retention scope. | Journey A step 8; `UN-009`; Scenario 7. |
| `OQ-026` | Official `BG`/`KPI` identifier convention. | `BG`/`KPI` references stay provisional labels. |
| `OQ-027` | Assumptions register file path alignment. | Documentation navigation only. |

**No registered Open Question exists** for a User Need identifier convention, timestamp authority, or report export format. Those topics are not assigned to an unrelated OQ.

---

## 12. Traceability

### 12.1 Identifier Use

| Identifier Family | Used Here | Status |
| :--- | :--- | :--- |
| `BP-001`–`BP-017` | Yes, in needs and scenarios | Existing, unchanged |
| `BR-001`–`BR-023` | Yes, in needs and journeys | Existing, unchanged |
| `BG-001`–`BG-006` | Yes, in needs | Existing, provisional labels (`OQ-026`) |
| `KPI-001`–`KPI-012` | Yes, in needs and scenarios | Existing, provisional labels (`OQ-026`) |
| `PD-01`–`PD-13` | Yes, as context | Existing, unchanged |
| `ASM-001`–`ASM-015` | Selected entries preserved | Existing, unchanged |
| `CN-01`–`CN-11` | Selected entries preserved | Existing, unchanged |
| `OQ-001`–`OQ-027` | All preserved | Existing, unresolved |
| `UN-001`–`UN-015` | **New, document-local only** | Provisional, document-local; no registered OQ governs a user-need identifier convention |

### 12.2 Need-to-Reference Map

| Need | Problems | Requirements | Goals / KPIs |
| :--- | :--- | :--- | :--- |
| `UN-001` | `BP-001`, `BP-005`, `BP-008`, `BP-010` | `BR-001` | `BG-001`; `KPI-001`, `KPI-003` |
| `UN-002` | `BP-002`, `BP-008`, `BP-012`, `BP-015` | `BR-002` | `BG-005`; `KPI-011` |
| `UN-003` | `BP-011`, `BP-015` | `BR-001`, `BR-022` | `BG-002`; `KPI-006`, `KPI-008` |
| `UN-004` | `BP-002`, `BP-013` | `BR-013` | `BG-002`; `KPI-002`, `KPI-009` |
| `UN-005` | `BP-015`, `BP-016` | `BR-017` | `BG-005`; `KPI-011` |
| `UN-006` | `BP-006`, `BP-007` | `BR-008`, `BR-022` | `BG-004`; `KPI-004` |
| `UN-007` | `BP-005`, `BP-010`, `BP-014` | `BR-011`, `BR-012` | `BG-004`; `KPI-003`, `KPI-008` |
| `UN-008` | `BP-016` | `BR-018`, `BR-022` | `BG-005`; `KPI-012` |
| `UN-009` | `BP-015`, `BP-016` | `BR-019` | `BG-006`; `KPI-011` |
| `UN-010` | `BP-011`, `BP-012` | `BR-021` | `BG-003`, `BG-006`; `KPI-006` |
| `UN-011` | `BP-011`, `BP-012` | `BR-015` | `BG-003`; `KPI-006` |
| `UN-012` | `BP-011`, `BP-014` | `BR-016` | `BG-004`; `KPI-007` |
| `UN-013` | `BP-011`, `BP-014`, `BP-015`, `BP-016` | `BR-018` | `BG-003`, `BG-005`; `KPI-012` |
| `UN-014` | `BP-015`, `BP-016` | `BR-021`, `BR-022` | `BG-003`, `BG-006`; `KPI-005` |
| `UN-015` | `BP-012`, `BP-016` | `BR-020` | `BG-006` |

---

## 13. Source Documents

### 13.1 Product Source

1. [product-vision-and-principles.md](product-vision-and-principles.md) — product identity, vision, target users, ten Product Principles, boundaries, success direction, and current product context.

### 13.2 Business Sources

1. [company-profile.md](../01-business/company-profile.md) — fictional Northstar Commerce profile, `EGP` Online Card Payments baseline, and scenario boundaries.
2. [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) — four-stage operating model, lifecycles, timestamps, and cardinalities.
3. [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md) — Finance Operations and Data Team profiles, responsibilities, handoffs, and `OQ-016`–`OQ-021`.
4. [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) — current reconciliation and investigation practice, technical preparation loop, and timing windows.
5. [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) — `BP-001`–`BP-017` and stakeholder impact.
6. [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) — `BG-001`–`BG-006`, `KPI-001`–`KPI-012`, and measurement guardrails.
7. [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) — `PD`, `ASM`, `CN`, and `OQ` registers.
8. [business-requirements.md](../01-business/business-requirements.md) — `BR-001`–`BR-023`, their `BP` links, and their `KPI` links.

### 13.3 Domain Sources

1. [domain-glossary.md](../02-domain/domain-glossary.md) — shared terminology.
2. [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) — comparison units, boundaries, dispositions, and evidence concepts.
3. [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) — Confirmed Match, Ambiguous Candidate, and Unmatched / Exception definitions and guardrails.
4. [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) — discrepancy categories, exception categories, evidence requirements, and role boundaries.

### 13.4 Source Notes and Inconsistencies

1. **No user research exists.** Personas are conceptual. No interview, survey, or observation is claimed or implied.
2. **`UN-NNN` is document-local.** No global user-need identifier convention is created, and no registered Open Question assigns one.
3. **Settlement-to-bank cardinality wording conflict (preserved).** `company-profile.md` §5.4 lists `1:1 or N:1`, while `BR-010`/`BR-023` and the operating model also permit split `1:N`. This document follows `BR-010`/`BR-023`.
4. **Register path mismatch (`OQ-027`).** `DOCUMENTATION_INDEX.md` lists a different assumptions-register file path than the existing file. This document links to the existing file only.
5. **Document status variance.** Some business source headers show `Draft`, while later registers describe those documents as Project Owner-approved. This document uses them as the current source of truth without changing their status.
6. **No organizational hierarchy exists.** The Data Team is described as a technical user group only (`PD-04`, `ASM-011`). No titles, reporting lines, or team structures were invented.
7. **No interface, threshold, or workflow is defined.** `OQ-006` keeps the interaction model open. No case-closure, escalation, or approval interaction is described.

---

## 14. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Cross-document refinement: corrected `OQ-001`, `OQ-002`, `OQ-003`, `OQ-005`, `OQ-007`, `OQ-013`, and `OQ-015` to the authoritative register meanings; removed the false claim that `OQ-002` governs User Need identifiers; clarified Journey B Step 4 so technical-condition routing does not imply assigned ownership (`OQ-017`, `OQ-021`). Personas, 15 User Needs, journeys, scenarios, and diagrams unchanged. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/03-product/user-personas-and-journeys.md` as the second Product Documentation document. Defines the two established user groups, one conceptual persona per group, 15 document-local user needs (`UN-001`–`UN-015`), conceptual Journey A and Journey B with nine steps each, three Mermaid diagrams, seven scenarios grounded in the Domain documentation, collaboration rules that preserve `OQ-016`–`OQ-021`, UX implications, and traceability. No existing identifier was renumbered or resolved, no new organizational role or user research was invented, no interface or implementation decision was made, and no other file was modified. |
