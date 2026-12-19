# MIZAN — Product Scope and MVP Definition

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Product Scope and MVP Definition |
| **Document Path** | `docs/03-product/product-scope-and-mvp.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Current Project Phase** | **`Product Definition`** |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-19` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Preceding Product Documents** | [product-vision-and-principles.md](product-vision-and-principles.md); [user-personas-and-journeys.md](user-personas-and-journeys.md) — both `Draft / Pending Review` |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, interface, deployment, or measured result exists at the time of this draft. This document defines a **product scope**, not an implementation plan.

---

## 2. Purpose and Scope

### 2.1 Purpose

This is the third Product Documentation document. It converts the approved Business Requirements, the Product Vision and Principles, and the Product User Needs into a coherent first product scope. It states:

- what the initial MVP must support;
- which capabilities are essential and which can be staged;
- what is explicitly excluded;
- which Open Questions block final behavior;
- how scope will be evaluated against the approved business goals and KPIs;
- which scope risks must be guarded against.

### 2.2 In Scope

- One product scope statement for the initial MVP.
- Thirteen MVP objectives tied to approved Business Requirements.
- Six capability groups with document-local capability labels (`CAP-001`–`CAP-039`).
- A four-level priority model (`P0`, `P1`, `Deferred`, `Out of Scope`).
- Fourteen explicit MVP exclusions.
- A scope dependency register that maps capabilities to unresolved Open Questions.
- Product-level acceptance directions, without numeric targets.
- MVP success evaluation using the existing `BG` and `KPI` definitions, unchanged.
- Nine product scope risks with their guardrails.

### 2.3 Out of Scope

- `[Out of Scope]` Product requirements (`PR-NNN`), detailed functional specifications, or acceptance criteria.
- `[Out of Scope]` Architecture, modules, database schemas, APIs, UI screens, CLI commands, or technology choices.
- `[Out of Scope]` Matching algorithms, tolerances, thresholds, scoring, or timing rules.
- `[Out of Scope]` Delivery plans, estimates, sprint structures, or release dates.
- `[Out of Scope]` New business requirements, new goals, new KPIs, or new product capabilities without source justification.
- `[Out of Scope]` Resolving any Open Question `OQ-001`–`OQ-027`.
- `[Out of Scope]` AI or machine-learning capabilities.
- `[Out of Scope]` Any claim that MIZAN exists, works, or delivers measured benefit.

---

## 3. Product Scope Statement

> **MVP scope statement (draft, pending Project Owner review):** The initial MIZAN MVP is intended to provide a **local, repeatable, evidence-backed financial reconciliation and investigation workflow** for **synthetic, `EGP`-denominated Online Card Payment records**. It covers the four-stage workflow **Orders → Payments → Gateway Settlements → Bank Transactions** and the three adjacent reconciliation boundaries: **Orders ↔ Payments**, **Payments ↔ Gateway Settlements**, and **Gateway Settlements ↔ Bank Transactions**. The MVP supports reconciliation and investigation. It does not perform financial execution and does not replace any source system.

### 3.1 Scope Anchors

| Scope Element | MVP Position | Source |
| :--- | :--- | :--- |
| **Workflow stages** | `Orders`, `Payments`, `Gateway Settlements`, `Bank Transactions` — four stages, no more. | `PD-05`, `BR-001` |
| **Reconciliation boundaries** | Three adjacent boundaries only. | `BR-001`, `BR-023` |
| **Currency** | `EGP` only. No FX. | `PD-06`, `CN-02`, `OQ-009` |
| **Payment channel** | Online Card Payments through a Payment Gateway only. | `PD-07`, `CN-01`, `OQ-008` |
| **Data** | Synthetic Financial Data; source exports are CSV files. | `PD-08`, `ASM-002` |
| **Deployment** | Local Developer Tool direction. | `PD-09`, `CN-04` |
| **Matching philosophy** | Conservative Matching. | `PD-10`, `CN-07` |
| **Source integrity** | Read-only; no mutation, refunds, journal entries, or adjustments. | `PD-11`, `CN-05`, `CN-06` |
| **Users** | Finance Operations (primary), Data Team (secondary technical). | `PD-03`, `PD-04` |
| **What it is not** | Not an accounting/ERP replacement, payment gateway, banking system, refund system, journal-entry system, or source of truth. | Product Vision §9; `CN-05`, `CN-06` |

---

## 4. MVP Objectives

The MVP must demonstrate the following thirteen objectives. The right-hand columns show the approved requirements and the setup each objective depends on.

| # | MVP Objective | Business Requirements | Dependencies and Open Questions |
| :--- | :--- | :--- | :--- |
| 1 | Represent and process the four in-scope financial record stages. | `BR-001`, `BR-023` | Stage scope (`OQ-011`); Order source of truth (`OQ-015`) |
| 2 | Validate input files and records before reconciliation. | `BR-015`, `BR-016` | Workflow details and fixture shape (`OQ-003`, `OQ-005`) |
| 3 | Preserve source record values and provenance. | `BR-002`, `BR-020` | None blocking; integrity is a `PD-11`/`CN-05` constraint |
| 4 | Represent the domain with consistent canonical concepts. | `BR-002`, `BR-023` | Event scope (`OQ-012`); identifier convention (`OQ-001`) |
| 5 | Support evidence-backed comparisons across all three boundaries. | `BR-003`, `BR-006`, `BR-009` | Matching criteria (`OQ-004`) |
| 6 | Handle supported `1:1`, `1:N`, and `N:1` relationships without forced one-to-one matching. | `BR-010`, `BR-023` | Candidate criteria (`OQ-004`); account scope (`OQ-011`) |
| 7 | Apply Conservative Matching. | `BR-013`, `CN-07` | Exact rules unresolved (`OQ-004`) |
| 8 | Distinguish `Confirmed Match`, `Ambiguous Candidate`, and `Unmatched / Exception`. | `BR-001`, `BR-013`, `BR-014` | Candidate and ambiguity criteria (`OQ-004`) |
| 9 | Surface discrepancies and technical data-quality conditions distinctly. | `BR-015`, `BR-021`, `BR-022` | Fixture and validation depth (`OQ-005`); routing ownership (`OQ-017`) |
| 10 | Provide traceable evidence for reconciliation outcomes. | `BR-017`, `BR-022` | Interaction model (`OQ-006`); packet creation and unresolved marking are not blocked by retention questions |
| 11 | Support human investigation without automatic financial decisions. | `BR-019`, `BR-020` | Approval and closure authority (`OQ-016`, `OQ-018`) |
| 12 | Preserve run history and support controlled reprocessing. | `BR-018` | Period-edge coverage (`OQ-023`); investigation-note retention applies only where later staged (`OQ-025`) |
| 13 | Produce results that can be evaluated against the approved synthetic KPI framework. | `BR-001`–`BR-023`; `KPI-001`–`KPI-012` | Synthetic targets (`CN-03`, `CN-09`) |

**Dependency rule:** Every objective above is stated at the level the approved sources support. Where final behavior depends on an unresolved rule, the objective is limited to what can be demonstrated under declared, provisional rules. The document does not promise the blocked behavior.

---

## 5. MVP Capability Groups

> **`CAP-NNN` labels are provisional and document-local to this file.** They are not an approved global identifier convention and do not create a requirement register. No registered Open Question establishes a capability identifier convention; `CN-10` governs identifier stability.

**Priority legend**

| Priority | Meaning |
| :--- | :--- |
| **P0 — Essential for MVP** | Required to demonstrate the core reconciliation and investigation workflow. |
| **P1 — Important but potentially staged** | Valuable supporting capability that can follow the core, provided MVP integrity is not compromised. |
| **Deferred** | Intentionally postponed beyond the initial MVP. |
| **Out of Scope** | Not part of the current product direction. |

### A. Input and Data Readiness

| ID | Capability | Description | Priority | Primary User | BR | UN | Dependencies | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAP-001` | Synthetic CSV input intake | Accept the four source categories as synthetic CSV inputs. | P0 | Data Team | `BR-001`, `BR-015` | `UN-011` | Dataset volume and schema (`OQ-005`) | No reconciliation exists without inputs. |
| `CAP-002` | File-level structural validation | Check files for readability, integrity, and expected structure. | P0 | Data Team | `BR-015` | `UN-011` | Validation rules (`OQ-005`) | Unreadable input invalidates the whole run. |
| `CAP-003` | Record-level validation and required fields | Check each record for required fields, valid amount format, and parseable timestamps. | P0 | Data Team | `BR-015`, `BR-005` | `UN-011` | Validation rules (`OQ-005`); status mappings (`OQ-003`) | Record defects must be found before matching. |
| `CAP-004` | Completeness evidence and result recording | Record what each input set covers and which records were checked, without claiming sign-off. | P0 | Data Team | `BR-016` | `UN-012` | Formal sign-off (`OQ-021`); period cutoff (`OQ-023`) | Missing slices would silently distort every conclusion. |
| `CAP-005` | Explicit handling of defective inputs | Surface malformed, incomplete, duplicate, or inconsistent inputs as named technical conditions. | P0 | Data Team | `BR-015`, `BR-021` | `UN-010`, `UN-011` | Routing ownership (`OQ-017`) | Silent repair would destroy evidence and hide defects. |
| `CAP-006` | Source value and provenance preservation | Keep original source values and file/snapshot reference for every retained record. | P0 | Both | `BR-002`, `BR-020` | `UN-002`, `UN-015` | None blocking (`PD-11`, `CN-05`) | Evidence value depends on untouched source values. |

### B. Canonical Domain Representation

| ID | Capability | Description | Priority | Primary User | BR | UN | Dependencies | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAP-007` | Order representation | Represent order records with identifiers, amounts, status, and timestamps as supplied. | P0 | Finance Operations | `BR-001`, `BR-002` | `UN-002` | Eligibility milestone (`OQ-010`); sequence (`OQ-024`) | Orders are the commercial baseline for the first boundary. |
| `CAP-008` | Payment event representation | Represent attempts, authorizations, captures, and refunds as distinct payment events. | P0 | Finance Operations | `BR-003`, `BR-004` | `UN-002`, `UN-003` | Event scope (`OQ-012`); status mappings (`OQ-003`) | Mixing attempts and captures produces false conclusions. |
| `CAP-009` | Refund record representation | Represent refund records that appear in the approved scenario, including settlement deductions. | P0 | Finance Operations | `BR-002`, `BR-007` | `UN-002` | Refund event scope (`OQ-012`) | Refund deductions affect gross-to-net explanation. |
| `CAP-010` | Settlement representation | Represent settlement batches, net payouts, and available line-level details. | P0 | Finance Operations | `BR-006`, `BR-008` | `UN-001` | Gateway/account scope (`OQ-011`); fee parameters (`OQ-014`) | The middle boundary cannot be evaluated without settlement evidence. |
| `CAP-011` | Bank transaction representation | Represent bank credits with amounts, posting dates, and reference narratives as supplied. | P0 | Finance Operations | `BR-009` | `UN-002` | Account scope (`OQ-011`); reference reliability (`ASM-013`) | Bank evidence is the last confirmation point in the workflow. |
| `CAP-012` | Comparison units, match groups, evidence references | Represent comparison units, match groups, and evidence references as consistent domain concepts. | P0 | Both | `BR-001`, `BR-002`, `BR-023` | `UN-001`, `UN-003` | `OQ-004` (comparison and matching semantics only; `OQ-001` concerns the domain-rule traceability prefix and does not block representing comparison units or match groups) | Consistent concepts prevent raw record-count comparisons. |

### C. Reconciliation and Matching

| ID | Capability | Description | Priority | Primary User | BR | UN | Dependencies | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAP-013` | Orders ↔ Payments comparison | Compare orders against payment events, including amount differences and event distinction. | P0 | Finance Operations | `BR-003`, `BR-005` | `UN-001`, `UN-003` | Eligibility (`OQ-010`); sequence (`OQ-024`) | First of the three required boundaries. |
| `CAP-014` | Payments ↔ Gateway Settlements comparison | Compare captures and refunds against settlement batch evidence. | P0 | Finance Operations | `BR-006`, `BR-007` | `UN-001` | Gateway scope (`OQ-011`); settlement timing and fee parameters (`OQ-014`); timing observations and boundary comparison do not require approved timing thresholds | Second required boundary; links capture to payout. |
| `CAP-015` | Gateway Settlements ↔ Bank Transactions comparison | Compare net payouts against bank credits under supported mapping patterns. | P0 | Finance Operations | `BR-009`, `BR-010` | `UN-001` | Account scope (`OQ-011`); candidate criteria (`OQ-004`); timing observations and boundary comparison do not require approved timing thresholds | Third required boundary; links payout to money received. |
| `CAP-016` | Evidence-based composite matching | Confirm relationships only when declared rules and available evidence support them. | P0 | Finance Operations | `BR-013`, `BR-017` | `UN-002`, `UN-004` | Matching criteria (`OQ-004`) | Amount or date equality alone is not sufficient evidence. |
| `CAP-017` | Multi-record relationship preservation | Preserve `1:1`, `1:N`, and `N:1` compositions where evidence supports them. | P0 | Finance Operations | `BR-010`, `BR-023` | `UN-002` | Structure representation follows the approved domain model (`BR-010`, `BR-023`); grouping determination uses candidate criteria (`OQ-004`) and account scope (`OQ-011`) | Forced one-to-one pairing creates false matches. |
| `CAP-018` | Ambiguous candidate preservation | Preserve the full candidate set when evidence cannot separate candidates. | P0 | Finance Operations | `BR-013`, `BR-014` | `UN-004` | Candidate and ambiguity criteria (`OQ-004`) | Safety depends on never guessing between plausible candidates. |
| `CAP-019` | Unmatched outcome recording | Record unmatched outcomes with a reason category or an explicit unresolved marker. | P0 | Finance Operations | `BR-014` | `UN-003`, `UN-009` | Criteria (`OQ-004`); closure authority (`OQ-016`) | Unmatched is a first-class outcome, not a failure to report. |

### D. Discrepancy and Exception Handling

| ID | Capability | Description | Priority | Primary User | BR | UN | Dependencies | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAP-020` | Duplicate-related conditions | Surface multiple capture patterns and duplicate export rows as review conditions. | P0 | Finance Operations | `BR-004`, `BR-015` | `UN-003`, `UN-010` | Refund/adjustment scope (`OQ-012`); fixture patterns (`OQ-005`) | Duplicate captures distort amount and settlement comparisons. |
| `CAP-021` | Amount difference conditions | Surface order-to-capture, gross-to-net, and payout-to-bank amount differences. | P0 | Finance Operations | `BR-005`, `BR-008`, `BR-010` | `UN-006` | Fee and adjustment scope (`OQ-012`, `OQ-014`) | Amount gaps are the central financial signal. |
| `CAP-022` | Timing observations and timing exceptions | Record timing observations from available evidence; classify a delay breach only under an approved timing rule. | P0 for observation; P1 for breach classification | Finance Operations | `BR-011`, `BR-012` | `UN-007` | Workflow timestamp details (`OQ-003`); breach rules (`OQ-022`); period cutoff (`OQ-023`) | Normal clearing lags must not look like missing money. Breach rules are unresolved. |
| `CAP-023` | Documented components vs. unexplained residual | Explain gross-to-net differences only with documented components; keep the residual visible. | P0 | Finance Operations | `BR-007`, `BR-008` | `UN-006` | Fee/adjustment scope (`OQ-012`, `OQ-014`); no invented fees (`CN-08`) | A fee label must never be applied to an unexplained gap. |
| `CAP-024` | Technical validation and processing exceptions | Report technical conditions with reason codes, separate from financial outcomes. | P0 | Data Team | `BR-015`, `BR-016`, `BR-021` | `UN-010`, `UN-011` | Fixture and validation depth (`OQ-005`) | Technical and financial conditions need different owners. |
| `CAP-025` | Explicit unresolved condition marking | Mark cases unresolved when evidence or authority is insufficient. | P0 | Finance Operations | `BR-014`, `BR-019`, `BR-022` | `UN-009` | Ambiguity criteria (`OQ-004`); closure authority (`OQ-016`) | Forced closure is a safety failure. |

### E. Evidence and Investigation Support

| ID | Capability | Description | Priority | Primary User | BR | UN | Dependencies | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAP-026` | Source record traceability | Link each outcome to the source records considered, by identifier or reference where available. | P0 | Finance Operations | `BR-002` | `UN-002` | Reference availability (`ASM-013`); none blocking | Without traceability no outcome can be verified. |
| `CAP-027` | Evidence packets | Assemble the evidence elements for each boundary outcome into one reviewable packet. | P0 | Finance Operations | `BR-017` | `UN-005` | Candidate criteria (`OQ-004`); interaction model (`OQ-006`) | Investigation is manual record assembly today. |
| `CAP-028` | Available and missing evidence visibility | Show which evidence exists and which is unavailable or insufficient, with explicit markers. | P0 | Both | `BR-017`, `BR-022` | `UN-005`, `UN-008` | None blocking | Missing evidence must not read as clean data. |
| `CAP-029` | Run and rule/configuration context | Attach the input snapshot, period, and rule/configuration version to every outcome. | P0 | Both | `BR-018`, `BR-022` | `UN-008` | None blocking; period-edge interpretation is handled in `CAP-022` | An outcome without context cannot be interpreted or defended. |
| `CAP-030` | Explainable outcome reporting | Explain each outcome through evidence, boundary, comparison unit, and rule context. | P0 | Finance Operations | `BR-017`, `BR-022` | `UN-005`, `UN-008` | Candidate criteria (`OQ-004`); interaction model (`OQ-006`); severity and impact claims are outside this capability | Explainability is a core product principle. |
| `CAP-031` | Human investigation support without automatic decisions | Support review and initial assessment; never assert a cause, close a case, or adjust a value. | P0 | Finance Operations | `BR-019`, `BR-020` | `UN-009` | Closure and correction authority (`OQ-016`, `OQ-018`) | Financial judgement stays with people. |
| `CAP-032` | Technical and financial separation in outputs | Keep technical data conditions and financial exceptions distinguishable in reports. | P0 | Both | `BR-021` | `UN-010`, `UN-014` | Routing ownership (`OQ-017`) | Mixed reporting causes wrong routing and misattribution. |
| `CAP-033` | Investigation status and note retention | Retain an investigation status and notes alongside outcomes across runs. | P1 | Finance Operations | `BR-019`, `BR-018` | `UN-009`, `UN-013` | Investigation status and evidence retention scope (`OQ-025`) | Valuable for long-running cases, but the retention model is unresolved. |
| `CAP-034` | Report export | Export reconciliation results and evidence outside the local tool. | Deferred | Finance Operations | `BR-017`, `BR-022` | `UN-005`, `UN-014` | No registered OQ defines export format or expectations | Export format and scope are not established. |

### F. Run Management and Reprocessing

| ID | Capability | Description | Priority | Primary User | BR | UN | Dependencies | Rationale |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `CAP-035` | Repeatable run execution | Execute a reconciliation run repeatedly under the same declared conditions. | P0 | Data Team | `BR-018` | `UN-013` | Deployment direction (`PD-09`, `CN-04`) | Repeatability is required to trust any result. |
| `CAP-036` | Run identity: snapshot and rule version | Bind each run to one input snapshot and one rule/configuration version. | P0 | Data Team | `BR-018` | `UN-013` | None blocking | Without fixed identity, runs are not comparable. |
| `CAP-037` | Run history | Preserve prior runs with their identity and outcome summary. | P0 | Data Team | `BR-018` | `UN-013` | None blocking; ordinary run history is distinct from investigation-note retention | Cancelled or overwritten history destroys comparability. |
| `CAP-038` | Controlled reprocessing | Rerun on the same snapshot and rule version, without hidden input change. | P0 | Data Team | `BR-018` | `UN-013` | None blocking | Reprocessing must be deliberate and traceable. |
| `CAP-039` | Reprocessing comparison and inconsistency reporting | Show added, dropped, changed, and regrouped outcomes, and report the run-level condition. Behavior is designed in `run-comparison-design.md`. | P0 | Data Team | `BR-018`, `BR-022` | `UN-013`, `UN-008` | None blocking; `OQ-004` limits only the identity component list | Hidden differences would look like changed financial facts. |

---

## 6. MVP Prioritization

### 6.1 How the Priorities Were Assigned

The approved Business Requirements register marks almost every requirement as `Required — Baseline`, with some marked `rule-dependent` or `safety/governance`. The `P0` set therefore follows the approved requirement baseline. It is **not** based on effort estimates, business-impact guesses, or delivery preference, and this document makes no claim about implementation cost.

| Priority | Capability Count | Basis |
| :--- | :--- | :--- |
| **P0** | 37 | Directly required by the `BR-001`–`BR-023` baseline or by a `CN` safety constraint. |
| **P1** | 1 (`CAP-033`) | Supports investigation continuity, but the investigation status and evidence retention scope is unresolved (`OQ-025`). |
| **Deferred** | 1 (`CAP-034`) | Useful, but no registered Open Question defines export format or expectations; deferred pending a Project Owner decision. |
| **Out of Scope** | See §7 | Outside the approved product direction. |

### 6.2 Staging Rule

`P1` and `Deferred` items may be sequenced after the core **only if** MVP integrity is preserved:

- no ambiguity is counted as a confirmed match;
- no unmatched record is presented as loss;
- no source record is changed;
- no technical condition is reported as a financial discrepancy;
- no outcome is shown without run context.

`CAP-022` is split by priority on purpose: recording a **timing observation** is `P0`, because evidence supports it directly; classifying a **delay breach** is `P1`, because the timing rule is unresolved (`OQ-022`).

---

## 7. Explicit MVP Exclusions

| # | Excluded Item | Exclusion Basis | Status of Any Future Work |
| :--- | :--- | :--- | :--- |
| 1 | Cash on Delivery (COD) | `PD-07`, `CN-01`, `OQ-008` | Deferred; different financial lifecycle. Not a commitment. |
| 2 | Direct Bank Transfers | `PD-07`, `CN-01`, `OQ-008` | Deferred. Not a commitment. |
| 3 | Multi-currency and FX | `PD-06`, `CN-02`, `OQ-009` | Deferred. `EGP` only. |
| 4 | Production banking or payment gateway integrations | `PD-09`, `CN-04` | Out of Scope. Local Developer Tool only. |
| 5 | Automatic refunds | `PD-11`, `CN-06`, `OQ-012` | Out of Scope; never a MIZAN action. |
| 6 | Journal-entry posting | `PD-11`, `CN-06` | Out of Scope; never a MIZAN action. |
| 7 | Financial adjustments or balance mutation | `PD-11`, `CN-05`, `CN-06` | Out of Scope; never a MIZAN action. |
| 8 | Automatic discrepancy closure | `BR-019`, `OQ-016` | Out of Scope. Closure authority is unresolved. |
| 9 | Unsupported root-cause automation | `BR-022`, `CN-09` | Out of Scope. Causes are never asserted without evidence. |
| 10 | AI/ML-based matching | Product Vision §9; `CN-09` | Out of Scope. Outcomes stay rule-governed and explainable. |
| 11 | Multi-company SaaS | `PD-02`, `ASM-002` | Out of Scope. One fictional company, one scenario. |
| 12 | Enterprise user management and permissions | `PD-09`, `CN-04`, `OQ-006` | Out of Scope. No role or permission model is established. |
| 13 | Production deployment and operational SLA guarantees | `PD-09`, `CN-04`, `CN-09` | Out of Scope. No performance or availability claim. |
| 14 | Replacing OMS, payment gateway, bank, or accounting systems | Product Vision §9; `CN-05` | Out of Scope. Source systems stay authoritative. |

**Exclusion rule:** An excluded item is not a future promise. Deferred items may be reconsidered only through a Project Owner decision that changes `PD-06`, `PD-07`, `PD-09`, or the relevant constraint. This document makes no commitment about any excluded item.

---

## 8. Scope Boundaries and Dependencies

### 8.1 Scope Dependency Register

| Open Question | Preserved Meaning | Capabilities Affected | Scope Effect |
| :--- | :--- | :--- | :--- |
| `OQ-001` | Domain-rule traceability identifier prefix (for example `DR-NNN`) versus document-section references | None directly | Domain rules are referenced by document section until decided; no MVP capability behavior is blocked. |
| `OQ-002` | Whether empty domain subdirectories remain untracked in Git until documents are authored | None | Repository governance only; no scope effect. `UN`/`CAP` labels stay document-local by this document's convention, not by an OQ. |
| `OQ-003` | Fictional operational details defining Northstar Commerce's initial workflow (order capture, payment methods, gateway settlement cycles, bank statement structures) | `CAP-003`, `CAP-007`, `CAP-008`, `CAP-010`, `CAP-011`, `CAP-022` | Scenario field, status, and source-structure expectations remain provisional. |
| `OQ-004` | Exact Conservative Matching rules, tolerance boundaries, and ambiguity criteria | `CAP-012`, `CAP-016`, `CAP-017`, `CAP-018`, `CAP-019`, `CAP-025`, `CAP-027`, `CAP-030` | Final matching behavior blocked, including which records belong in a `CAP-017` group; only declared provisional rules can be demonstrated. |
| `OQ-005` | Synthetic dataset volume, schema shapes, and discrepancy patterns | `CAP-001`–`CAP-005`, `CAP-020`, `CAP-024` | Fixture shape, volume, and discrepancy patterns are not defined; validation depth stays provisional. Fixture-dependent KPI evaluation also touches capabilities through `PR-069`. |
| `OQ-006` | Finance Operations interaction model | `CAP-027`, `CAP-030` | Presentation of outcomes blocked; no interface is defined. |
| `OQ-007` | Scenario problem frequency, severity, financial impact, and operational consequences | None directly | No severity, frequency, or impact is asserted in prioritization or outcomes; no MVP capability behavior is blocked. |
| `OQ-008` | Future payment channel scope | None | COD and Direct Bank Transfers stay outside current scope; no baseline card-payment capability depends on this question. |
| `OQ-009` | Future currency and FX scope | None | `EGP` only; no FX handling; no baseline `EGP` capability depends on this question. |
| `OQ-010` | Order eligibility and recognition milestone | `CAP-007`, `CAP-013` | Eligible population for boundary 1 blocked. |
| `OQ-011` | Gateway, merchant account, and bank account scope | `CAP-010`, `CAP-011`, `CAP-014`, `CAP-015`, `CAP-017` | Multi-account behavior blocked. |
| `OQ-012` | Refund, chargeback, fee, and adjustment scope | `CAP-008`, `CAP-009`, `CAP-010`, `CAP-020`, `CAP-021`, `CAP-023` | Event scope blocked; only represented events can be compared. |
| `OQ-013` | Fictional scenario parameters for discrepancy frequency, severity, and KPI targets | None directly | No scenario severity, frequency, or KPI targets are set; no MVP capability behavior is blocked. |
| `OQ-014` | Gateway settlement timing and fee parameters | `CAP-010`, `CAP-014`, `CAP-021`, `CAP-023` | Fee and settlement explanation limited to documented components. |
| `OQ-015` | Order source-of-truth system (OMS only or also an accounting/ERP ledger) | `CAP-007`, `CAP-013` | Whether an additional Orders comparison source exists remains unknown; no extra source is assumed. |
| `OQ-016` | Discrepancy resolution approval and closure authority | `CAP-019`, `CAP-025`, `CAP-031` | No closure interaction; unresolved marking only. |
| `OQ-017` | Cross-team disagreement ownership | `CAP-005`, `CAP-032` | Routing stays a report, not a decision. |
| `OQ-018` | Source financial record change approval | `CAP-006`, `CAP-031` | Corrections stay outside the product. |
| `OQ-019` | Delayed payout confirmation and escalation | None directly | Delayed payout evidence can be represented and surfaced; authority to confirm or escalate remains unassigned and blocks no comparison capability. |
| `OQ-020` | Refund and chargeback review ownership | None directly | Refund evidence can be represented and surfaced; review ownership remains unassigned and blocks no representation or surfacing capability. |
| `OQ-021` | Formal data completeness sign-off | `CAP-004` | Completeness evidence is recorded in scope; formal sign-off is not claimed and remains unresolved. |
| `OQ-022` | Timing tolerances and delay thresholds | `CAP-022` | Only delay-breach classification is constrained; it is staged as `P1`. Timing observations and boundary comparisons (`CAP-014`, `CAP-015`, `CAP-022`) remain possible without approved timing thresholds. |
| `OQ-023` | Period cutoff and in-flight transaction handling | `CAP-004`, `CAP-022` | Period-edge treatment and in-flight classification blocked; run identity and run comparison do not depend on it. |
| `OQ-024` | Order confirmation versus payment capture sequence | `CAP-007`, `CAP-013` | Expected relationship sequence blocked. |
| `OQ-025` | Unresolved exception tracking and evidence retention scope | `CAP-033` | Retained investigation status and notes across runs are staged as `P1`. Evidence packets, unresolved marking, ordinary run history, and reprocessing comparison do not depend on it. |
| `OQ-026` | Official `BG`/`KPI` identifier convention | §10 only | Labels stay provisional. |
| `OQ-027` | Assumptions register file path alignment | §14 only | Documentation navigation only. |

### 8.2 Three-Way Scope Classification

| Class | Definition | Capabilities |
| :--- | :--- | :--- |
| **A. Definable now** | Behavior follows an approved decision, requirement, or constraint and needs no unresolved rule. | `CAP-002`, `CAP-006`, `CAP-011`, `CAP-017` (structure representation only), `CAP-025`, `CAP-028`, `CAP-029`, `CAP-031`, `CAP-032`, `CAP-035`–`CAP-039` |
| **B. Evaluable with provisional synthetic fixtures** | Behavior can be demonstrated under declared provisional rules and labelled synthetic fixtures, without claiming final rules. | `CAP-001`, `CAP-003`, `CAP-004`, `CAP-005`, `CAP-007`–`CAP-010`, `CAP-012`–`CAP-016`, `CAP-017` (grouping determination), `CAP-018`–`CAP-024`, `CAP-026`, `CAP-027`, `CAP-030` |
| **C. Final business behavior blocked** | The final rule cannot be stated until the Project Owner resolves the linked Open Question. | `CAP-004` (sign-off), `CAP-016`–`CAP-018` (criteria), `CAP-022` (breach rules), `CAP-033` (retention); `CAP-034` is Deferred and no registered OQ defines export format |
| **Split classification: `CAP-017`** | **Structure representation:** representing and preserving documented `1:1`, `1:N`, and `N:1` relationship structures follows the approved domain model (`BR-010`, `BR-023`) and is definable now. **Grouping determination:** deciding which records belong together under final Conservative Matching criteria depends on `OQ-004` (and account scope `OQ-011`) and is evaluable only under declared provisional rules until resolved. The capability keeps one ID and one priority (`P0`); this split is a scope clarification, not a resolution of matching rules. | `CAP-017` |

**Rule:** Class B is not permission to invent a rule. A provisional rule must be declared, versioned, and visibly labelled as provisional, and its synthetic results must never be presented as real-world proof (`CN-03`, `CN-09`).

---

## 9. MVP Acceptance Direction

These are **product-level acceptance directions**, not test cases and not numeric thresholds. The approved Business Requirements and KPI definitions remain the source of truth.

| # | Acceptance Direction | Business Requirements | Evaluation Signal |
| :--- | :--- | :--- | :--- |
| 1 | All four source categories can be represented and validated from synthetic CSV inputs. | `BR-001`, `BR-015`, `BR-016` | `KPI-001`, `KPI-006`, `KPI-007` |
| 2 | All three adjacent boundaries can produce an explicit outcome for each eligible comparison unit. | `BR-001`, `BR-003`, `BR-006`, `BR-009` | `KPI-001`, `KPI-003` |
| 3 | Every outcome carries exactly one boundary disposition: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`. | `BR-001`, `BR-014` | `KPI-002`, `KPI-008`, `KPI-009` |
| 4 | Ambiguous candidates are never counted as confirmed matches and are never arbitrarily selected. | `BR-013` | `KPI-002`, `KPI-009` |
| 5 | Supported `1:1`, `1:N`, and `N:1` relationships are preserved, not forced into one-to-one pairing. | `BR-010`, `BR-023` | `KPI-001`, `KPI-002`, `KPI-003` |
| 6 | Documented settlement components are separated from any unexplained residual, and the residual stays visible. | `BR-008`, `BR-022` | `KPI-004` |
| 7 | Technical data-quality conditions remain distinct from financial discrepancies and are reportable separately. | `BR-015`, `BR-021`, `BR-022` | `KPI-006`, `KPI-008` |
| 8 | Each outcome can be traced to source records and to the run and rule/configuration context. | `BR-002`, `BR-017`, `BR-018` | `KPI-011` |
| 9 | Available and missing evidence are both visible; completeness is not presented as sufficiency. | `BR-017`, `BR-022` | `KPI-011` |
| 10 | Reprocessing on the same snapshot and rule version shows added, dropped, changed, and regrouped outcomes visibly. | `BR-018` | `KPI-012` |
| 11 | Source records remain unchanged and no automatic financial action occurs. | `BR-020`, `BR-019` | `BG-006` structural check; `BR-020` has no direct KPI |
| 12 | No outcome asserts a root cause, a loss amount, or a closure that the evidence does not support. | `BR-014`, `BR-019`, `BR-022` | `KPI-004`, `KPI-011` |
| 13 | Results can be evaluated against the approved synthetic KPI definitions without redefining any KPI. | `KPI-001`–`KPI-012` | Full KPI set |

---

## 10. MVP Success Evaluation

### 10.1 Evaluation Foundation

The existing `BG-001`–`BG-006` and `KPI-001`–`KPI-012` are the evaluation foundation. This document does not change a goal, a KPI definition, a formula, or a target.

| Goal ID | Goal Name | Contributing Capability Groups |
| :--- | :--- | :--- |
| `BG-001` | End-to-End Financial Visibility Across Four Workflow Stages | A, B, C, F |
| `BG-002` | Reliable and Explainable Reconciliation Outcomes | C, D, E |
| `BG-003` | Reduced Manual Investigation Effort | A, E, F |
| `BG-004` | Distinguish Genuine Discrepancies from Timing, Batching, and Data Differences | A, D |
| `BG-005` | Traceable Evidence and Explainable Investigation History | E, F |
| `BG-006` | Controlled Human Investigation and Source Financial Integrity | A, E |

### 10.2 KPI Contribution Map

| KPI ID | KPI Name (unchanged) | Capabilities That Contribute | Evaluation Note |
| :--- | :--- | :--- | :--- |
| `KPI-001` | End-to-End Reconciliation Coverage | `CAP-001`, `CAP-012`, `CAP-013`–`CAP-015`, `CAP-017` | Coverage is reported, not asserted as correctness. |
| `KPI-002` | Confirmed Match Rate | `CAP-016`, `CAP-018`, `CAP-019` | A high rate alone is never success. |
| `KPI-003` | Settlement-to-Bank Reconciliation Coverage | `CAP-010`, `CAP-011`, `CAP-015`, `CAP-022` | Depends on bank evidence availability. |
| `KPI-004` | Unexplained Financial Variance | `CAP-021`, `CAP-023` | Only the residual counts; no invented components. |
| `KPI-005` | Exception Investigation Time | `CAP-027`, `CAP-030`, `CAP-032` | No measured saving is claimed. |
| `KPI-006` | Source Data Validation Failure Rate | `CAP-002`, `CAP-003`, `CAP-024` | File and record rates stay separate. |
| `KPI-007` | Data Completeness Evidence & Formal Sign-Off Coverage | `CAP-004`, `CAP-024` | Sign-off stays blocked by `OQ-021`. |
| `KPI-008` | Unmatched Record Rate | `CAP-019`, `CAP-021`, `CAP-022` | Unmatched is not loss. |
| `KPI-009` | Ambiguous Candidate Rate | `CAP-018` | Ambiguity is reported, never hidden. |
| `KPI-010` | Duplicate Capture Detection Coverage | `CAP-020` | Evaluated on labelled synthetic fixtures. |
| `KPI-011` | Evidence Packet Completeness Rate | `CAP-026`–`CAP-028`, `CAP-030` | Completeness is not sufficiency. |
| `KPI-012` | Reprocessing Consistency Rate | `CAP-035`–`CAP-039` | Consistency is not correctness. |

### 10.3 Preserved Evaluation Guardrails

1. **Synthetic evaluation only** (`CN-03`, `PD-08`).
2. **Proposed targets are not real-world benchmarks** (`CN-09`).
3. **Match rate alone is not sufficient** (`BR-013`).
4. **Coverage does not prove correctness** (`BR-022`).
5. **Evidence packet completeness does not prove evidence sufficiency** (`BR-017`, `BR-022`).
6. **Reprocessing consistency does not prove correctness** (`BR-018`, `BR-022`).
7. **No measured business outcome exists yet.** No implementation or evaluation has occurred.
8. **`BG`/`KPI` labels remain provisional** under `OQ-026`.

---

## 11. Product Scope Risks

| # | Scope Risk | Product-Level Consequence | Guardrail / Source |
| :--- | :--- | :--- | :--- |
| 1 | Over-expanding the first release | Scattered effort, untested core, and implied commitments to deferred channels, currencies, or integrations. | `CN-01`, `CN-02`, §7 exclusions, `PD-05`–`PD-09` |
| 2 | Confusing technical validation with financial discrepancies | Wrong owner, wasted investigation, and false financial conclusions from a data defect. | `BR-015`, `BR-021`, `CAP-024`, `CAP-032` |
| 3 | Forcing one-to-one relationships | Split or grouped payouts appear as missing or extra money. | `BR-010`, `BR-023`, `CAP-017` |
| 4 | Confirming matches with insufficient evidence | False matches hide real gaps; trust in results collapses. | `BR-013`, `CN-07`, `CAP-016`, `CAP-018` |
| 5 | Treating timing differences as financial loss | Normal clearing, batching, or weekend posting is reported as missing money. | `BR-011`, `BR-012`, `CAP-022`, `OQ-022` |
| 6 | Inventing fees or settlement behavior | Fabricated components explain away real residuals. | `CN-08`, `BR-008`, `CAP-023`, `OQ-012`, `OQ-014` |
| 7 | Building an interface before the interaction model is decided | Rework, accidental UX commitments, and scope drift into design. | `OQ-006`, §7 item 12, Product Vision §2.3 |
| 8 | Treating synthetic evaluation as real-world proof | False credibility; unsupported benefit and accuracy claims. | `CN-03`, `CN-09`, `KPI-001`–`KPI-012` guardrails |
| 9 | Allowing MIZAN to modify source financial records | Loss of auditability and evidence; the product becomes an unauthorized financial actor. | `PD-11`, `CN-05`, `CN-06`, `BR-020`, `CAP-006` |

**Risk rule:** Each risk above is a scope risk, not a technical risk. Mitigation stays at the product level: scope discipline, explicit outcomes, and preserved guardrails.

---

## 12. Assumptions and Open Questions

### 12.1 Inherited Decisions and Constraints Used Here

| ID | Preserved Meaning | Scope Use |
| :--- | :--- | :--- |
| `PD-05` | Four-stage workflow baseline | Defines the four stages and three boundaries. |
| `PD-06` / `CN-02` | `EGP` only | Excludes FX and multi-currency. |
| `PD-07` / `CN-01` | Online Card Payments through a gateway only | Excludes COD and Direct Bank Transfers. |
| `PD-08` / `CN-03` | Synthetic Financial Data; CSV exports | Defines the input basis and evaluation limit. |
| `PD-09` / `CN-04` | Local Developer Tool direction | Excludes production deployment and integrations. |
| `PD-10` / `CN-07` | Conservative Matching | Defines the matching philosophy and priority of safety. |
| `PD-11` / `CN-05`, `CN-06` | Read-only source integrity | Defines the hard exclusion of source mutation, refunds, journal entries, and adjustments. |
| `CN-08` | No unsupported vendor assumptions | Forbids invented fees, schedules, formats, or cutoffs. |
| `CN-09` | No real-world performance claims | Limits every success statement to synthetic evaluation. |
| `ASM-002` | Scenario gaps are designed, not verified | Keeps all scope claims scenario-based. |
| `ASM-013` | Source references differ; bank narratives may lack batch IDs | Explains why `CAP-016` and `CAP-026` are essential. |

### 12.2 Open Questions Affecting Scope (All Remain Open)

The scope dependency register in §8.1 lists each question and its scope effect. In summary:

- **Matching behavior:** `OQ-004` blocks final candidate and ambiguity rules.
- **Scenario details and data basis:** `OQ-003` keeps workflow field, status, and source-structure expectations provisional; `OQ-005` leaves synthetic fixture shape, volume, and discrepancy patterns undefined.
- **Eligibility and sequence:** `OQ-010` and `OQ-024` block the eligible population and expected sequence; `OQ-015` leaves open whether an additional Orders source exists.
- **Account and event scope:** `OQ-011`, `OQ-012`, `OQ-014` block multi-account, refund, fee, and adjustment behavior.
- **Timing:** `OQ-022` blocks delay-breach classification only; boundary comparison and timing observation remain possible without approved timing thresholds. `OQ-023` blocks period-edge and in-flight treatment.
- **Governance:** `OQ-016`–`OQ-021` leave closure, routing, correction, delayed-payout confirmation, refund review ownership, and completeness sign-off unassigned; they block no core comparison or representation capability.
- **Investigation tracking:** `OQ-025` blocks retained investigation status and notes; it does not govern ordinary run history or reprocessing comparison.
- **Severity and targets:** `OQ-007` and `OQ-013` prevent severity, frequency, impact, and KPI-target claims; they block no capability behavior and do not define report export.
- **Identifiers:** `OQ-026` keeps `BG`/`KPI` labels provisional; `OQ-001` concerns domain-rule traceability only. `CAP` and `UN` labels are document-local by convention, and no registered OQ governs them.
- **Out-of-scope channels and currency:** `OQ-008`, `OQ-009`.
- **Repository governance:** `OQ-002` has no scope effect.
- **Documentation:** `OQ-027` affects navigation only.
- **Report export:** `CAP-034` remains Deferred; no registered OQ defines export format or expectations.

No question is answered, downgraded, or closed by this document.

---

## 13. Traceability

### 13.1 Business Requirement Coverage

| Business Requirement | Requirement Name | Capability | User Need |
| :--- | :--- | :--- | :--- |
| `BR-001` | End-to-End Four-Stage Reconciliation Coverage | `CAP-001`, `CAP-012`, `CAP-013`–`CAP-015` | `UN-001`, `UN-003` |
| `BR-002` | Traceable Record Linkage Without a Universal Identifier | `CAP-006`, `CAP-012`, `CAP-026` | `UN-002` |
| `BR-003` | Orders-to-Payments Reconciliation and Payment-Event Distinction | `CAP-008`, `CAP-013` | `UN-003` |
| `BR-004` | Multiple Payment Attempts and Duplicate Capture Identification | `CAP-008`, `CAP-020` | `UN-003`, `UN-010` |
| `BR-005` | Order-to-Capture Amount Comparison Including Partial and Multiple Captures | `CAP-003`, `CAP-013`, `CAP-021` | `UN-006` |
| `BR-006` | Payments-to-Gateway Settlements Reconciliation | `CAP-010`, `CAP-014` | `UN-001` |
| `BR-007` | Refund and Settlement-Deduction Traceability | `CAP-009`, `CAP-014`, `CAP-023` | `UN-006` |
| `BR-008` | Gross-to-Net Settlement Decomposition Using Documented Components | `CAP-010`, `CAP-021`, `CAP-023` | `UN-006` |
| `BR-009` | Settlement-to-Bank Payout Identification With Limited Bank References | `CAP-011`, `CAP-015` | `UN-002`, `UN-001` |
| `BR-010` | Settlement-to-Bank Mapping Patterns (`1:1`, `1:N`, `N:1`) | `CAP-015`, `CAP-017` | `UN-002` |
| `BR-011` | Timing Differences versus Unexplained Variances | `CAP-022` | `UN-007` |
| `BR-012` | Period Cutoff and In-Flight Transaction Handling | `CAP-004`, `CAP-022` | `UN-007` |
| `BR-013` | Conservative Handling of Ambiguous Candidates | `CAP-016`, `CAP-018` | `UN-004` |
| `BR-014` | Explicit Unmatched and Exception Outcomes | `CAP-019`, `CAP-025` | `UN-003`, `UN-009` |
| `BR-015` | Structural Input File and Record Validation | `CAP-001`–`CAP-003`, `CAP-005`, `CAP-020`, `CAP-024` | `UN-011`, `UN-010` |
| `BR-016` | Input Completeness Check Execution and Result Recording | `CAP-004`, `CAP-024` | `UN-012` |
| `BR-017` | Traceable Evidence Packets and Consolidated Investigation View | `CAP-027`, `CAP-028`, `CAP-030` | `UN-005` |
| `BR-018` | Run History, Repeatability, and Controlled Reprocessing | `CAP-029`, `CAP-033`, `CAP-035`–`CAP-039` | `UN-013`, `UN-008` |
| `BR-019` | Human Investigation Support and Unresolved Case Transparency | `CAP-025`, `CAP-031`, `CAP-033` | `UN-009` |
| `BR-020` | Read-Only Source Financial Integrity | `CAP-006`, `CAP-031` | `UN-015` |
| `BR-021` | Separation of Finance Operations and Data Team Responsibilities | `CAP-005`, `CAP-024`, `CAP-032` | `UN-010`, `UN-014` |
| `BR-022` | Reporting Limitations, Evidence Gaps, and Interpretation Guardrails | `CAP-025`, `CAP-028`, `CAP-030`, `CAP-032`, `CAP-039` | `UN-008`, `UN-014` |
| `BR-023` | Preservation of Documented `1:N` and `N:1` Relationships | `CAP-012`, `CAP-017` | `UN-002` |

Every `BR-001`–`BR-023` is mapped to at least one capability. Every `UN-001`–`UN-015` is served by at least one capability.

### 13.2 Business Problem Coverage

The 17 approved Business Problems (`BP-001`–`BP-017`) are addressed through the Business Requirements that already link to them in [business-requirements.md](../01-business/business-requirements.md) §5.8. At capability level:

| Business Problems | Addressed By Capabilities |
| :--- | :--- |
| `BP-001`–`BP-004`, `BP-017` (Orders ↔ Payments) | `CAP-007`, `CAP-008`, `CAP-013`, `CAP-016`–`CAP-021` |
| `BP-005`–`BP-007` (Payments ↔ Settlements) | `CAP-009`, `CAP-010`, `CAP-014`, `CAP-021`, `CAP-023` |
| `BP-008`–`BP-010` (Settlements ↔ Bank) | `CAP-011`, `CAP-015`, `CAP-017`, `CAP-022`, `CAP-026` |
| `BP-011`, `BP-012` (data preparation) | `CAP-001`–`CAP-006`, `CAP-020`, `CAP-024`, `CAP-032` |
| `BP-013`, `BP-014` (ambiguity and period edges) | `CAP-004`, `CAP-018`, `CAP-022` |
| `BP-015`, `BP-016` (investigation effort and preserved evidence) | `CAP-027`–`CAP-031`, `CAP-035`–`CAP-039` |

### 13.3 Identifier Status

| Family | Use in This Document | Status |
| :--- | :--- | :--- |
| `BP-001`–`BP-017` | Source problems for capabilities | Existing, unchanged |
| `BR-001`–`BR-023` | Capability justification | Existing, unchanged |
| `BG-001`–`BG-006` | Success evaluation | Existing, provisional labels (`OQ-026`) |
| `KPI-001`–`KPI-012` | Success evaluation | Existing, provisional labels (`OQ-026`) |
| `UN-001`–`UN-015` | Need traceability | **Document-local to `user-personas-and-journeys.md`**, not renumbered; no registered OQ governs a user-need identifier convention |
| `CAP-001`–`CAP-039` | **New, document-local only** | Provisional, document-local; no registered OQ governs a capability identifier convention |
| `PD-01`–`PD-13` | Scope anchors | Existing, unchanged |
| `ASM-002`, `ASM-013` | Used in scope reasoning | Existing, unchanged |
| `CN-01`–`CN-11` | Scope constraints | Existing, unchanged |
| `OQ-001`–`OQ-027` | Dependency register | Existing, unresolved |

No identifier was renumbered, reused, or resolved.

---

## 14. Source Documents

### 14.1 Product Sources

1. [product-vision-and-principles.md](product-vision-and-principles.md) — product identity, vision, principles, boundaries, success direction, and current product context.
2. [user-personas-and-journeys.md](user-personas-and-journeys.md) — user groups, personas, `UN-001`–`UN-015`, journeys, collaboration rules, and scenarios.

### 14.2 Business Sources

1. [company-profile.md](../01-business/company-profile.md) — scenario profile and baseline channel/currency scope.
2. [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) — stage lifecycles, cardinalities, and timestamps.
3. [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md) — user responsibilities and `OQ-016`–`OQ-021`.
4. [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) — current practice, technical preparation loop, and timing windows.
5. [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) — `BP-001`–`BP-017`.
6. [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) — `BG-001`–`BG-006`, `KPI-001`–`KPI-012`, and measurement rules.
7. [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) — `PD`, `ASM`, `CN`, and `OQ` registers.
8. [business-requirements.md](../01-business/business-requirements.md) — `BR-001`–`BR-023`, priorities, and KPI links.

### 14.3 Domain Sources

1. [domain-glossary.md](../02-domain/domain-glossary.md) — shared terminology.
2. [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) — comparison units, boundaries, dispositions, and evidence.
3. [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) — matching outcomes and safety guardrails.
4. [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) — categories, evidence requirements, and role boundaries.

### 14.4 Source Conflicts and Notes

1. **`CAP-NNN` is document-local.** No global capability identifier convention is created, and no registered Open Question assigns one.
2. **`UN-NNN` labels belong to `user-personas-and-journeys.md`.** They are referenced, not redefined; no registered Open Question governs a user-need identifier convention.
3. **Settlement-to-bank cardinality wording conflict (preserved).** `company-profile.md` §5.4 lists `1:1 or N:1`; `BR-010`/`BR-023` also permit split `1:N`. This document follows `BR-010`/`BR-023`.
4. **`OQ-027` path mismatch (preserved).** The index roadmap lists a different assumptions-register path from the existing file. Only the existing file is linked.
5. **`PD-12` and `PD-13` are not used as scope anchors.** Architecture and technology direction belong to later phases and are not scope decisions here.
6. **`PD-01`/`CN-11` phase wording differs** from the `Product Definition` phase used in Product documents. Both records are kept unchanged.
7. **No capability is claimed as implemented.** All priorities describe intended scope only.

---

## 15. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft` / `Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: recorded that `CAP-039` behavior is designed in `run-comparison-design.md` and that `OQ-004` limits only the identity component list. Capability IDs, priorities, and scope unchanged. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final dependency precision fix: restricted `OQ-022` to `CAP-022` delay-breach classification and removed it from `CAP-014` and `CAP-015`; corrected `CAP-012` dependency wording to distinguish `OQ-004` (matching semantics) from `OQ-001` (domain-rule traceability prefix); split the `CAP-017` scope classification between documented relationship-structure representation and grouping determination under final matching criteria. All 39 capabilities, IDs, priorities, and exclusions preserved. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final Product refinement: removed `OQ-007`, `OQ-008`, `OQ-009`, `OQ-013`, `OQ-019`, and `OQ-020` as MVP capability dependencies; restricted `OQ-025` to `CAP-033`; limited `OQ-021` to `CAP-004`; separated evidence-packet creation and unresolved marking from investigation-note retention; aligned capability dependency cells with the register. All 39 capabilities, IDs, priorities, and exclusions preserved. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Cross-document refinement: corrected `OQ-001`, `OQ-002`, `OQ-003`, `OQ-005`, `OQ-007`, `OQ-013`, `OQ-015`, `OQ-023`, and `OQ-025` meanings and capability mappings; removed `OQ-002` as an identifier-convention claim and `OQ-007` as an export dependency; separated `CAP-033` investigation-note retention from `CAP-037` run history; removed `OQ-023` from `CAP-036`, `CAP-038`, `CAP-039`; updated §12.2 and identifier notes. All 39 capabilities, IDs, priorities, objectives, and exclusions preserved. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/03-product/product-scope-and-mvp.md` as the third Product Documentation document. Defines the MVP scope statement, 13 objectives, six capability groups with 39 document-local capabilities (`CAP-001`–`CAP-039`), a four-level priority model, 14 explicit exclusions, a scope dependency register for `OQ-001`–`OQ-027`, 13 acceptance directions, KPI contribution mapping, and nine scope risks. No existing identifier was renumbered or resolved, no architecture or interface decision was made, and no other file was modified. |
