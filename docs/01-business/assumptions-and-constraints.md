# MIZAN — Assumptions and Constraints

## 1. Purpose

This document is the centralized, traceable register of **Project Decisions**, **Assumptions**, **Constraints**, and **Open Questions** for the MIZAN project within the `01-business` scope.

It makes four things explicit:

- What is established as an approved or agreed project direction (`Project Decision`).
- What is a temporary working premise used to proceed (`Assumption`).
- What limits the current project scope, design, or operation (`Constraint`).
- What still needs a decision or evidence (`Open Question`).

It does not create new business requirements (`BR-NNN`), product requirements (`PR-NNN`), domain rules, or technical designs.

## 2. Scope

**In Scope:**

- Summary of established Project Decisions relevant to the business scope, with links to their source documents.
- Consolidated Assumptions Register (`ASM-001`–`ASM-015`).
- Consolidated Constraints Register (current boundaries with practical impact and classification).
- Consolidated Open Questions Register (`OQ-001`–`OQ-027`), preserving existing IDs and unresolved status.
- Impact and dependency analysis across business goals/KPIs, workflow, matching, stakeholder responsibilities, and future requirements/architecture.

**Out of Scope:**

- Application code, software architecture specifications, database schemas, API/CLI contracts, or synthetic dataset scripts.
- Business Requirements (`BR-NNN`), Product Requirements (`PR-NNN`), domain taxonomies, repository tracking rules, or resolution of any Open Question.
- Modifying approved documents, changing decisions, or renumbering identifiers.
- Inventing financial thresholds, gateway fees, settlement schedules, or company performance data.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Draft` |
| **Approval State** | `Pending Review` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-29` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |

This document is not `Approved`. Only the Project Owner can approve it.

## 4. Context

This register builds on the existing project documents and treats them as the baseline:

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`)
- [company-profile.md](./company-profile.md) (`Approved`)
- [business-context-and-operating-model.md](./business-context-and-operating-model.md)
- [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md)
- [current-state-financial-workflow.md](./current-state-financial-workflow.md)
- [pain-points-and-business-problems.md](./pain-points-and-business-problems.md)
- [business-goals-and-kpis.md](./business-goals-and-kpis.md)

`[Verified Fact]` *(Project Discovery State)* Northstar Commerce is a fictional case study. It is not a real company. No stakeholder interviews, historical company records, vendor contracts, or verified business incidents exist. All business problems (`BP-001`–`BP-017`), goals (`BG-001`–`BG-006`), KPIs (`KPI-001`–`KPI-012`), and scenario processes are designed scenario material. They must not be presented as verified real-world facts.

`[Verified Fact]` *(Naming note)* `DOCUMENTATION_INDEX.md` lists the planned path `docs/01-business/assumptions-constraints-and-open-questions.md`, while this register is created at `docs/01-business/assumptions-and-constraints.md` as specified for this task. This path difference is logged as `OQ-027` and is not resolved here; the Project Owner must decide the canonical path and update the index only in a separate, explicitly approved task. No file is renamed and the index was not modified.

### 4.1 Local reference labels

This document uses three **document-local reference labels** for readability:

- `PD-01`–`PD-13` identify Project Decisions. They are not a new project-wide identifier convention.
- `CN-01`–`CN-11` identify Constraints. They are not a new project-wide identifier convention.
- `BG-NNN` and `KPI-NNN` are the provisional document-local labels already used in [business-goals-and-kpis.md](./business-goals-and-kpis.md) under `OQ-026`.

## 5. Classification Rules

This register follows [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) Section 5.3.

| Classification | Rule used in this register |
| :--- | :--- |
| **Verified Fact** | Confirmed by the project brief, inspected workspace, or explicit verified Project Owner input. Fictional scenario details are not classified as verified facts. |
| **Project Decision** | An explicit direction in the approved project baseline or an approved document. Followed as binding unless the Project Owner formally supersedes it. |
| **Assumption** | A provisional statement used to proceed where verified confirmation does not exist. It is labeled as an assumption and is not presented as fact. |
| **Constraint** | A boundary that limits current scope, design, or operation. This is a working classification label in this register, consistent with the task scope; it is not a new project-wide ID convention. |
| **Open Question** | A decision or fact that remains unresolved. It stays open until evidence or Project Owner input resolves it. |
| **Out of Scope** | A capability, workflow, or phase intentionally excluded from the current boundary. |

Rules applied in this document:

- An approved Project Decision is never listed as an Assumption.
- An Open Question is never converted into an Assumption to make the register look complete.
- A constraint that limits current scope does not contradict the approved MVP scope. Each constraint states whether it is a current MVP limitation or a broader safety principle.
- Fictional scenario assumptions are labeled as assumptions, not as verified facts.

## 6. Project Decisions

All rows below are `[Project Decision]` unless stated otherwise. Each decision keeps the exact meaning of its source document. Decisions are summarized, not extended.

| Ref | Decision Area | Established Decision | Source |
| :--- | :--- | :--- | :--- |
| `PD-01` | Product Direction & Current Phase | **Product identity:** MIZAN is a proposed **Financial Reconciliation & Investigation Engine**; no application code or production infrastructure has been built. **Current phase:** the project is in the `Documentation and Discovery Phase`. "Documentation-first" describes the approved baseline's current phase sequencing, not a permanent product capability requirement, unless established separately by an approved source. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.A, §5.E; [company-profile.md](./company-profile.md) §6.1; [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.1 |
| `PD-02` | Company Scenario | **Northstar Commerce** is a fictional mid-sized Egyptian B2C e-commerce company. It is not a real company. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E; [company-profile.md](./company-profile.md) §4, §5.1 |
| `PD-03` | Primary User | **Finance Operations** is the primary business user group. It investigates unmatched or inconsistent transactions. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.A, §5.E; [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.1 |
| `PD-04` | Secondary Technical User | **Data Engineers and Data Teams** (`Data Team`) is the secondary technical user group for pipeline operations, data integration, and technical validation. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.A, §5.E; [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.1 |
| `PD-05` | Core Business Workflow | Initial workflow is **Orders → Payments → Gateway Settlements → Bank Transactions**. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E; [company-profile.md](./company-profile.md) §5.4; [business-context-and-operating-model.md](./business-context-and-operating-model.md) §6.1 |
| `PD-06` | Currency Scope | Initial scenario uses **Egyptian Pounds (`EGP`) only**. Multi-currency / FX is deferred to future scope (`OQ-009`). | [company-profile.md](./company-profile.md) §5.1, §6.1; [business-context-and-operating-model.md](./business-context-and-operating-model.md) §6.1 |
| `PD-07` | Payment Channel Scope | Initial active payment channel is **Online Card Payments through a Payment Gateway** only. Cash on Delivery (COD) and Direct Bank Transfers are deferred to future scope (`OQ-008`). | [company-profile.md](./company-profile.md) §5.4, §6.1; [business-context-and-operating-model.md](./business-context-and-operating-model.md) §6.1 |
| `PD-08` | Initial Data | Initial data is **Synthetic Financial Data**. Scenario documents represent source exports as CSV files. No real customer or company financial data is used. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E; [business-goals-and-kpis.md](./business-goals-and-kpis.md) §4; [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.6 |
| `PD-09` | Initial Deployment | Initial deployment target is a **Local Developer Tool**. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E; [company-profile.md](./company-profile.md) §6.1 |
| `PD-10` | Matching Philosophy | Matching uses **Conservative Matching**. The six matching policy groups and the final Phase 8.7 policy package are approved (`OQ-004`). Source limitations remain under `OQ-003`. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E; [business-goals-and-kpis.md](./business-goals-and-kpis.md) §4; [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14 |
| `PD-11` | Source Financial Integrity | **Read-only source integrity.** MIZAN must never automatically modify source financial records, issue refunds, post journal entries, or make financial adjustments. | [business-goals-and-kpis.md](./business-goals-and-kpis.md) §4; [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.5, §6.1 |
| `PD-12` | Architecture Direction | Initial architecture direction is a **Modular Monolith**. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E; [business-context-and-operating-model.md](./business-context-and-operating-model.md) §6.1 |
| `PD-13` | Intended Technology Stack | Intended stack: **Python, PostgreSQL, Polars, FastAPI, Typer, Docker, Pytest, Hypothesis**. This is a direction, not an implementation specification. | [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.E |

## 7. Assumptions Register

All entries are `[Assumption]` unless noted. Existing IDs are reused without renumbering. `ASM-003` is retained as a superseded entry to preserve ID history.

| ID | Assumption Statement | Why It Is Needed | Supporting Context | Affected Stage / Stakeholder | Impact If False | Related BP / Goal / KPI | Validation Method / Evidence Needed | Current Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `ASM-001` | The nine existing directories under `docs/` (`01-business` through `09-delivery`) are the complete top-level documentation taxonomy intended by the Project Owner. | Lets the roadmap and navigation treat this structure as complete while authoring proceeds. | `DOCUMENTATION_INDEX.md` §5.A, §6; workspace inspection shows nine directories. | Documentation governance; all contributors. | The roadmap structure and navigation links would need revision. | Governance only; `OQ-002`. | Project Owner confirmation of the taxonomy during review. | Active — inherited; unconfirmed. |
| `ASM-002` | In the fictional Northstar Commerce scenario, specific operational reconciliation gaps and discrepancies exist across independent financial records and motivate investigation tooling. These are designed scenario cases, not verified real-world incidents. | Frames the Business Problem Register and synthetic scenarios before real discovery evidence exists. | `DOCUMENTATION_INDEX.md` §6; [company-profile.md](./company-profile.md) §6.2; [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) §5.2. | All four workflow stages; Finance Operations, Data Team, Northstar Commerce. | `BP-001`–`BP-017` and synthetic test cases would need reframing. | `BP-001`–`BP-017`; `BG-001`–`BG-006`; `KPI-001`–`KPI-012`. | Project Owner review of the designed problem set and scenario design; no empirical validation is claimed. | Active — designed scenario premise. |
| `ASM-003` | Original assumption that the initial scenario currency is `EGP` only. **Superseded / promoted to `Project Decision`** (`PD-06`). ID preserved and not reassigned. | Keeps immutable ID history and avoids ambiguity between baseline choice and unverified assumption. | [company-profile.md](./company-profile.md) §6.2, §6.1. | Currency scope; all stages. | Re-opening currency scope would trigger review under `OQ-009`. | `PD-06`; `OQ-009`. | Superseded by Project Owner decision. | **Superseded** — promoted to Project Decision; ID retained. |
| `ASM-004` | Northstar Commerce sells standard physical consumer retail goods directly through digital storefronts. B2B wholesale, POS stores, and multi-vendor marketplace payouts are excluded. | Keeps the scenario focused on direct B2C merchant settlement flows without unrelated marketplace payout rules. | [company-profile.md](./company-profile.md) §5.3, §6.2. | Orders, Payments; Northstar Commerce; Finance Operations. | New sales channels and settlement types would be added to scope. | `BP-001`, `BP-017`; `BG-001`, `BG-004`; `KPI-001`, `KPI-002`. | Project Owner review of scenario scope; confirm exclusions against `OQ-008`. | Active — inherited. |
| `ASM-005` | Illustrative operating scale is hundreds to low thousands of orders per day (low tens of thousands per month) at moderate `EGP` basket values. This is an illustrative synthetic scenario parameter, not empirical company data. | Provides a declared synthetic workload for local processing and evaluation of batching/scale-related behavior; it is not ROI evidence and does not prove automated reconciliation is economically superior or operationally necessary. | [company-profile.md](./company-profile.md) §5.5, §6.2. | All four stages; Finance Operations, Data Team; synthetic dataset design. | Different scale or enterprise multi-entity structures would shift performance, batching, and synthetic data needs; volume alone does not establish economic superiority or operational necessity. | `BP-014`, `BP-015`; `BG-003`; `KPI-005`; `CN-09`. | Scenario design review; no empirical data or ROI claim is made. Aligns with synthetic dataset design (`OQ-005`). | Active — illustrative scenario assumption; not ROI evidence. |
| `ASM-006` | Deferred future payment channels (COD and Direct Bank Transfers) have fundamentally different financial lifecycles, intermediaries, and timing rules than the baseline Online Card Payments flow. | Prevents future phases from forcing different channels into a uniform gateway-settlement template. | [company-profile.md](./company-profile.md) §5.4. | Future channel scope; Product and Domain discovery. | Future channel design and `OQ-008` priorities would change. | No current `BP`/`KPI` (out of current scope); `OQ-008`. | Domain analysis in `02-domain/` and Project Owner decision when `OQ-008` is evaluated. | Active — applies to future scope. |
| `ASM-007` | Northstar Commerce's baseline operational flow follows the order and delivery stages from `Order Created` through `Order Delivered`, including non-linear variations such as declines, cancellations, retries, and capture timing. | Gives Finance Operations and downstream documents a concrete baseline operating narrative. | [business-context-and-operating-model.md](./business-context-and-operating-model.md) §5.1, §5.3, §6.2; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.2. | Orders and Payments stages; Northstar Commerce, Customer, Finance Operations. | Checkout capture timing changes which unpaid orders are anomalous (`OQ-010`, `OQ-024`). | `BP-001`, `BP-003`, `BP-017`; `BG-001`, `BG-004`; `KPI-001`, `KPI-002`, `KPI-008`. | Project Owner decisions on `OQ-010` and `OQ-024`; scenario workflow review. | Active — inherited. |
| `ASM-008` | Synthetic payment gateway data contains separate records or explicit statuses for Payment Attempt, Authorization, Capture, and Refund events. | Enables modeling of declined attempts, uncaptured authorizations, captures, and refunds without flattening payments into one "paid" flag. | [business-context-and-operating-model.md](./business-context-and-operating-model.md) §5.4, §6.2; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.3. | Payments and Settlements stages; Data Team, Finance Operations. | Simplified gateway exports would remove intermediate signals and change matching evidence. | `BP-002`, `BP-003`, `BP-004`, `BP-006`, `BP-017`; `BG-001`, `BG-002`; `KPI-002`, `KPI-010`. | Review and validation of the synthetic gateway data design in `03-product/` and `06-technical-design/`. | Active — inherited. |
| `ASM-009` | Payment gateways aggregate eligible captures, refunds, fees, and adjustments into periodic net `EGP` settlement batches deposited into Northstar's corporate bank account after clearing lag. | Explains `N:1` settlement cardinality, gross-to-net variance, and the gap between settlement date and bank posting date. | [business-context-and-operating-model.md](./business-context-and-operating-model.md) §5.5, §5.6, §6.2; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.4, §5.5. | Gateway Settlements and Bank Transactions; Finance Operations, Payment Gateway, Data Team. | If payouts were 1:1 with zero netted fees, batch reconciliation complexity would be absent and the problem set would shrink. | `BP-005`–`BP-010`, `BP-014`; `BG-001`, `BG-004`; `KPI-003`, `KPI-004`. | Scenario design and Project Owner decisions on `OQ-014` (settlement timing/fees) and `OQ-012` (adjustment scope); confirm netting in synthetic data. | Active — inherited. |
| `ASM-010` | Finance Operations performs human reconciliation review and initial exception investigation across `Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, and `Gateway Settlements ↔ Bank Transactions`. It does not hold assumed formal approval authority. | Defines the human investigation role without inventing formal approval powers. | [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.5, §6.2; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.8. | Investigation workflow; Finance Operations. | Investigation workflow and product requirements would change if approval gates or automated review were adopted. | `BP-015`, `BP-016`; `BG-003`, `BG-005`, `BG-006`; `KPI-005`, `KPI-011`. | Project Owner decisions on `OQ-016`–`OQ-020`; workflow design in `03-product/`. | Active — inherited. |
| `ASM-011` | The Data Team owns technical input preparation, file validation, local reconciliation run execution, and technical pipeline troubleshooting, separate from Finance Operations' business decisions. | Prevents role ambiguity between engineering operations and financial governance. | [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.6, §6.2; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.9. | Data preparation and reconciliation runs; Data Team, Finance Operations. | Role separation remains logical even for one local operator; if duties are merged with financial decisions, governance becomes unclear. | `BP-011`, `BP-012`; `BG-003`, `BG-004`; `KPI-006`, `KPI-007`. | Confirm the role model during review; ensure downstream documents keep technical and financial duties separate. | Active — inherited. |
| `ASM-012` | The Delivery Provider participates only in physical goods delivery and delivery status reporting in the baseline scenario. It does not collect cash or perform settlement duties. | Keeps physical delivery distinct from financial settlement while COD is deferred. | [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.2, §6.2; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.1. | Orders/fulfillment handoff; Delivery Provider. | Adding COD later would add courier cash-collection and remittance responsibilities. | No current direct `BP`/`KPI`; scope boundary linked to `PD-07`, `OQ-008`. | Confirm COD deferral and future-channel scope (`OQ-008`). | Active — inherited. |
| `ASM-013` | The Order Management System, Payment Gateway, and Bank are independent source systems. Settlement Reports are records produced by the Payment Gateway, not a separate independent system. IDs and timestamps may differ, and no universal cross-system identifier is guaranteed. | Explains multi-stage reconciliation difficulty and the data handoffs. | [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.7, §6.2; [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) §5.1. | All stages and data preparation; Finance Operations, Data Team. | If a universal reference propagated through every bank narrative, cross-stage matching would simplify substantially. | `BP-002`, `BP-008`, `BP-012`, `BP-013`; `BG-001`, `BG-002`; `KPI-002`, `KPI-003`, `KPI-008`, `KPI-009`. | Review of synthetic source formats, ID/reference design, and ambiguity scenarios (`OQ-004`, `OQ-011`). | Active — inherited. |
| `ASM-014` | Finance Operations reviews financial consistency across the three adjacent comparisons using traceable evidence, without requiring strict chronological execution order. | Preserves stage-by-stage accountability for declines, fees, and clearing lags while allowing flexible review order. | [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.8, §6.2. | Investigation workflow; Finance Operations. | Direct Order-to-Bank comparison would hide gateway fees, batching, and intermediate payment status. | `BP-013`, `BP-015`; `BG-001`, `BG-003`; `KPI-001`, `KPI-002`, `KPI-003`. | Workflow and investigation design review in `03-product/`. | Active — inherited. |
| `ASM-015` | Hypothetical scenario premise: manual spreadsheet or basic two-file CSV comparisons lack persistent cross-stage lineage, multi-stage `1:N`/`N:1` evidence tracking, and repeatable run history. This is not a claim about real companies or tools. | Explains why manual or ad-hoc workflows may struggle with the designed problem set. | [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) §5.6, §6.2. | Investigation workflow; Finance Operations, Data Team. | If the scenario assumed an existing capable reconciliation platform, the rationale for MIZAN would be weaker. | `BP-003`, `BP-009`, `BP-013`, `BP-015`, `BP-016`; `BG-003`, `BG-005`; `KPI-005`, `KPI-011`. | No empirical validation required; Project Owner review of the scenario premise. | Active — hypothetical; explicitly qualified. |

## 8. Constraints Register

Each constraint below is sourced from existing project documents. The `CN-NNN` labels are document-local only.

| ID | Constraint | Source | Practical Impact | Type |
| :--- | :--- | :--- | :--- | :--- |
| `CN-01` | **Payment channel limitation:** only Online Card Payments through a Payment Gateway are in baseline scope. COD and Direct Bank Transfers are excluded. | `PD-07`; [company-profile.md](./company-profile.md) §5.4; `OQ-008`. | MIZAN reconciles only gateway-mediated card flows. It does not model courier cash collection, courier remittance, or gateway-bypassing bank transfers. Future channel work requires scope expansion. | Current MVP limitation (scope boundary). |
| `CN-02` | **Currency limitation:** `EGP` only. No multi-currency transactions or FX conversions. | `PD-06`; [company-profile.md](./company-profile.md) §5.1; `OQ-009`. | All amounts, comparisons, and KPIs use `EGP`. Cross-currency matching and FX settlement conversion are excluded. | Current MVP limitation (scope boundary). |
| `CN-03` | **Synthetic-data-only evaluation:** all current inputs, scenarios, and evaluation use designed synthetic financial data. | `PD-08`; [business-goals-and-kpis.md](./business-goals-and-kpis.md) §4, §10. | Every KPI result is a synthetic-scenario evaluation. No result proves real-world effectiveness. | Current MVP limitation. |
| `CN-04` | **Local developer deployment:** the initial target is a Local Developer Tool. | `PD-09`; [company-profile.md](./company-profile.md) §6.1. | No production operational deployment, external system integration, or enterprise-scale guarantees are in current scope. | Current MVP limitation. |
| `CN-05` | **No automatic source-system modification:** MIZAN must never automatically alter source financial records. | `PD-11`; [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.5; `OQ-018`. | MIZAN reads and compares records only. Corrections remain under human governance outside MIZAN. | Broader safety principle. |
| `CN-06` | **No refunds, journal entries, or financial adjustments by MIZAN:** MIZAN cannot issue customer refunds, post journal entries, or adjust balances. | `PD-11`; [business-goals-and-kpis.md](./business-goals-and-kpis.md) §4; [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) §5.5. | MIZAN surfaces exceptions and evidence for human action. It does not execute financial transactions or corrections. | Broader safety principle. |
| `CN-07` | **Conservative Matching and human review for ambiguous cases:** MIZAN prefers an unresolved ambiguous case over an incorrect match. Ambiguous candidates are never counted as confirmed matches. | `PD-10`; [business-goals-and-kpis.md](./business-goals-and-kpis.md) §4, §8; `OQ-004`. | A lower match rate may be correct behavior. Ambiguous units stay open for Finance Operations review. Exact criteria remain to be approved. | Broader safety principle. |
| `CN-08` | **No unsupported vendor-specific assumptions:** specific gateway fee percentages, vendor settlement schedules, bank formats, VAT rules, reserves, or cutoff hours are not invented. | [business-context-and-operating-model.md](./business-context-and-operating-model.md) §5.5; [current-state-financial-workflow.md](./current-state-financial-workflow.md) §5.4; `OQ-014`. | Expected fee and settlement behavior cannot be treated as fixed. Synthetic parameters require explicit design and Project Owner approval. | Broader safety and governance principle. |
| `CN-09` | **No claims of real-world operational performance:** no empirical baseline, loss amount, fee schedule, industry benchmark, ROI, or fraud-prevention claim is allowed. | `DOCUMENTATION_STANDARDS.md` §5.2; [business-goals-and-kpis.md](./business-goals-and-kpis.md) §8, §10. | KPI targets remain proposed or undefined. Synthetic results must be labeled as synthetic. | Broader safety and integrity principle. |
| `CN-10` | **Approval and baseline governance:** only the Project Owner approves documents. Approved decisions are not silently changed. Identifiers are never renumbered or reused. | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.6, §5.7, §5.8. | This register stays `Draft` until Project Owner review. Any decision change needs explicit owner review or a superseding record. | Broader governance principle. |
| `CN-11` | **Current phase boundary:** the project is in the Documentation and Discovery Phase. Business understanding and domain definitions must come before technical design or code. | `DOCUMENTATION_INDEX.md` §5.A; `DOCUMENTATION_STANDARDS.md` §5.1. | Architecture, schemas, APIs, and code are not finalized in this phase. This register records decisions and gaps only. | Current MVP limitation (phase boundary). |

## 9. Open Questions Register

All questions below are `[Open Question]`. None is marked resolved. IDs and status are preserved from the source documents. `OQ-027` is new and is explained after the table.

Blocking classifications in the last column describe the primary effect at the current documentation stage; they do not resolve, downgrade, or change any question:

- **Blocks a specific requirement or business-rule definition:** must be answered before a particular business requirement, domain rule, eligibility rule, matching/timing rule, or governance rule can be finalized.
- **Blocks scenario configuration or synthetic evaluation:** must be answered before synthetic scenario parameters, source/test data configuration, evaluation protocol, or targets can be fixed.
- **Does not block current documentation and can be deferred:** current business documentation can proceed without an answer; resolve in a later document, phase, or governance task.

Some questions affect more than one area; the label records the primary current-stage blocking effect.

| ID | Question (Preserved Meaning) | Why It Matters | Affected Business Area / KPI | Evidence or Decision Needed to Resolve | Blocking Classification (current stage) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `OQ-001` | Should definitions and matching rules in `02-domain/` receive a dedicated traceability identifier prefix (for example `DR-NNN`) between `BR-NNN` and `PR-NNN`, or be referenced by document section? | Affects traceability from requirements and tests to domain rules. | Domain documentation and traceability. | Project Owner decision on the identifier convention; update standards if approved. | Does not block current documentation and can be deferred. |
| `OQ-002` | Should empty domain subdirectories remain untracked in Git until their first documents are authored, or should repository tracking rules be specified later? | Repository governance only; no business impact. | Documentation governance. | Project Owner decision on Git tracking rules. | Does not block current documentation and can be deferred. |
| `OQ-003` | **Source Attributes and Exact Link Keys:** Which source attributes and exact cross-boundary link keys define Orders↔Payments, Payments↔Gateway Settlements, and Gateway Settlements↔Bank Transactions, alongside the fictional operational details of the initial workflow? | Defines the scenario details and the supported boundary links used by workflow, domain, and synthetic data documents. | Workflow and domain design; affects `KPI-001`–`KPI-003` definitions indirectly. | Project Owner decision on boundary keys and source shapes. | Resolved for policy on `2026-12-29`; external source-contract recommendations remain. |
| `OQ-004` | What exact business rules, tolerance boundaries (if any), and ambiguity criteria constitute **Conservative Matching** in `02-domain/`? | Core matching behavior and ambiguity classification depend on it; KPI targets cannot be fixed first. | Matching; `BP-002`, `BP-013`; `BG-002`, `BG-004`; `KPI-002`, `KPI-008`, `KPI-009`, `KPI-012`. | Approved domain rules and criteria from Project Owner and `02-domain/`. | Partially resolved on `2026-12-29`: six policy groups approved. Source availability limits remain under `OQ-003`. |
| `OQ-005` | What synthetic dataset volume, schema shapes, and discrepancy patterns should be modeled for initial local development and verification? | Sets the test data needed for baselines and evaluation. | Synthetic data design; affects all `KPI` baselines. | Synthetic data requirements and generator design (`03-product/`, `06-technical-design/`). | Blocks scenario configuration or synthetic evaluation. |
| `OQ-006` | **Finance Operations Interaction Model:** How will Finance Operations interact with MIZAN to review outputs and investigate exceptions? No CLI use and no web dashboard are assumed. | Affects investigation workflow, evidence presentation, and product interface scope. | Product discovery; `BG-003`, `BG-005`; `KPI-005`, `KPI-011`. | Product discovery and Project Owner decision in `03-product/`. | Does not block current documentation and can be deferred. |
| `OQ-007` | **Scenario Problem Severity, Frequency & Impact:** What are the frequency, severity, financial impact, and operational consequences of reconciliation discrepancies in the Northstar Commerce scenario? | Prevents invented severity or impact claims; shapes scenario priority. | All `BP-001`–`BP-017` impact interpretation; KPI target setting. | Designed scenario evidence or explicit scenario parameters from Project Owner. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-008` | **Future-Scope Payment Channels:** Under what phase criteria and priorities should COD and Direct Bank Transfers be introduced after the baseline card scenario? | Defines when and how deferred channels enter scope. | Future scope; excluded from current KPI denominators. | Project Owner phase criteria and future scope decision. | Does not block current documentation and can be deferred. |
| `OQ-009` | **Future-Scope Multi-Currency Support:** What triggers justify expanding beyond `EGP`-only? | Defines when currency scope may change. | Future scope; excluded from current KPI denominators. | Project Owner decision and future domain rules. | Does not block current documentation and can be deferred. |
| `OQ-010` | **Order Recognition Milestone:** At which lifecycle stage should an order be treated as commercially active and expected to have matching payment and settlement records? | Defines eligible orders and changes denominators and exception classification. | Orders; `BP-001`; `BG-001`, `BG-004`; `KPI-001`, `KPI-002`, `KPI-008`, `KPI-009`. | Project Owner decision on the eligibility milestone; document in `02-domain/`. | Resolved on `2026-12-29`: `confirmed` and `fulfilled` are eligible; `cancelled` is Ineligible. |
| `OQ-011` | **Number of Gateways and Bank Accounts:** Single or multiple payment gateways and corporate `EGP` bank accounts? | Affects source scope, account mapping, batching complexity, and synthetic data. | Payments, Settlements, Bank; `BP-008`, `BP-009`; `KPI-001`, `KPI-002`, `KPI-003`. | Project Owner scenario decision; synthetic data requirements. | Resolved for policy on `2026-12-29`: independent scopes, no cross-scope matching. Source scope identity remains limited. |
| `OQ-012` | **Refunds and Adjustment Events:** Which reverse and adjustment events (cancellations, full/partial refunds, partial captures, chargebacks, dispute holds) are included in the initial scenario boundary? | Defines the reversal/exception set and expected settlement components. | Payments and Settlements; `BP-004`, `BP-006`, `BP-007`, `BP-017`; `KPI-002`, `KPI-004`. | Project Owner scope decision; domain taxonomy input. | Resolved for initial scope on `2026-12-29`: capture-only; refunds, partial captures, chargebacks, and adjustments excluded. |
| `OQ-013` | What explicit fictional scenario parameters should define discrepancy frequency, severity, and target KPIs without inventing real-world claims? | Prevents fabricated metrics and sets scenario targets honestly. | Scenario design; all `KPI` targets and `BP` interpretation. | Designed scenario parameters approved by Project Owner. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-014` | **Gateway Settlement Timing & Fee Parameters:** What illustrative cutoff cadence, payout delay range, and fee/adjustment structure should be designed without inventing vendor claims? | Needed to define expected settlement behavior and gross-to-net explanations. | Settlements and Bank; `BP-005`, `BP-007`, `BP-010`; `KPI-003`, `KPI-004`. | Project Owner-approved illustrative parameters for the fictional scenario; synthetic data design. | Resolved for net-payout comparison on `2026-12-29`; gross-to-net explanation remains deferred. |
| `OQ-015` | **Order Source of Truth System:** Is the Order Management System the sole internal source for Orders, or is there also a separate accounting/ERP sales ledger? | Determines whether an extra comparison source exists. | Orders; `BP-001`, `BP-002`; `KPI-001`, `KPI-002`. | Project Owner scenario decision; workflow and architecture inputs. | Blocks scenario configuration or synthetic evaluation. |
| `OQ-016` | **Discrepancy Resolution Approval:** Who approves a financial discrepancy resolution or decides that a discrepancy is acceptable for closure? | Separates initial investigation from formal closure and audit sign-off. | Governance and investigation; `BP-016`; `BG-006`; `KPI-011` (indirect). | Project Owner decision on approval authority; requirements and workflow design. | Blocks a specific requirement or business-rule definition. |
| `OQ-017` | **Cross-Team Disagreement Ownership:** Who owns the final decision when Finance Operations and the Data Team disagree whether an issue is a technical data defect or a genuine financial anomaly? | Prevents stalled investigations and incorrect classification. | Governance; `BP-011`, `BP-012`; affects `KPI-006` vs. `KPI-004`/`KPI-008` separation. | Project Owner decision on tie-breaking ownership. | Blocks a specific requirement or business-rule definition. |
| `OQ-018` | **Source Financial Record Change Approval:** Who approves changes or adjustments to source financial records? | Protects source integrity and defines change authorization. | Governance and source integrity; `BP-012`; `KPI-011` (indirect). | Project Owner decision on approval authority; auditability requirements. | Blocks a specific requirement or business-rule definition. |
| `OQ-019` | **Delayed Payout Confirmation & Escalation:** Who confirms a delayed gateway payout and escalates unresolved settlement or deposit delays? | Defines ownership for aging captures and unposted payouts. | Settlements and Bank; `BP-005`, `BP-010`; `BG-003`; `KPI-003`, `KPI-008` (indirect). | Project Owner decision on operational ownership. | Blocks a specific requirement or business-rule definition. |
| `OQ-020` | **Refund and Chargeback Review Ownership:** Who owns review of refunds, partial refunds, and chargebacks across commercial operations and Finance Operations? | Defines ownership where customer operations and settlement deductions meet. | Operations and Settlements; `BP-004`, `BP-006`; `KPI-004`, `KPI-010` (indirect). | Project Owner decision on review ownership. | Blocks a specific requirement or business-rule definition. |
| `OQ-021` | **Data Completeness Sign-Off:** Who signs off on periodic data completeness before Finance Operations relies on a reconciliation run? | Prevents investigating gaps caused by incomplete exports. | Data preparation; `BP-011`, `BP-012`; `KPI-007` Formal Sign-Off Coverage only (does not block provisional completeness-check execution/assessment evaluation). | Project Owner decision on sign-off role and procedure. | Blocks a specific requirement or business-rule definition. |
| `OQ-022` | **Business-Approved Timing Tolerances & Delay Thresholds:** What tolerances and thresholds distinguish normal clearing/payout delays from delayed-settlement or delayed-bank-posting exceptions? | Necessary to classify delay-related exceptions consistently. | Matching and timing; `BP-005`, `BP-010`, `BP-014`; `KPI-003`, `KPI-004`, `KPI-008`. | Approved timing rules from Project Owner and domain design. | Blocks a specific requirement or business-rule definition. |
| `OQ-023` | **Period Cutoff & In-Flight Transaction Handling:** How should periodic exports align at cutoff boundaries so legitimate in-flight transactions are distinguished from missing records? | Prevents false period-end discrepancies and defines evaluation periods. | Data preparation and all stages; `BP-011`, `BP-014`; `KPI-001`, `KPI-003`, `KPI-008`. | Approved cutoff rules and cross-period handling design. | Resolved for initial scope on `2026-12-29`: cross-period matching deferred; no cutoff rule. |
| `OQ-024` | **Order Confirmation vs. Payment Capture Sequence:** What is the exact sequence between Order Confirmation and Payment Capture in the baseline checkout flow? | Changes which orders/captures are expected to match; distinct from `OQ-010`. | Orders and Payments; `BP-001`; `KPI-001`, `KPI-002`, `KPI-008`, `KPI-009`. | Project Owner scenario decision on the checkout sequence. | Resolved on `2026-12-29`: capture is the money event; authorization is not a prerequisite; temporal order alone never proves disqualification. |
| `OQ-025` | **Unresolved Exception Tracking & Evidence Retention Scope:** What business-level investigation status and notes should Finance Operations retain alongside MIZAN outputs across runs? | Keeps unexplained cases preserved without inventing root causes or schemas. | Investigation workflow and audit; `BP-016`; `BG-005`; `KPI-011`. | Project Owner decision on investigation status and notes scope; requirements and workflow design. | Blocks a specific requirement or business-rule definition. |
| `OQ-026` | **Official Identifier Convention for Business Goals and KPIs:** Which identifier prefixes and register format should govern Business Goals and KPIs project-wide? | Downstream requirements and tests cannot cite goals/KPIs as official IDs until decided. | Traceability; all `BG-001`–`BG-006` and `KPI-001`–`KPI-012` citations. | Project Owner decision; update `DOCUMENTATION_STANDARDS.md` and `DOCUMENTATION_INDEX.md` if approved. | Does not block current documentation and can be deferred. |
| `OQ-027` | **Register File Path Alignment:** `DOCUMENTATION_INDEX.md` lists `docs/01-business/assumptions-constraints-and-open-questions.md` as `Planned`, while this register is created at `docs/01-business/assumptions-and-constraints.md` per task instructions. Which path is authoritative, and should the index roadmap be updated at review? | Prevents broken navigation links and a roadmap/workspace mismatch. | Documentation governance only; no business KPI effect. | Project Owner decision on the canonical path; the Project Owner updates `DOCUMENTATION_INDEX.md` and/or renames the file only in a separate, explicitly approved task. No file is renamed and the index is not modified here. | Does not block current documentation and can be deferred (Project Owner to decide canonical path at review). |

`[Verified Fact]` **Scope note on `OQ-004`.** `OQ-004` asks what the Conservative Matching rules, tolerance boundaries, and ambiguity criteria are. It therefore limits comparison-unit definitions and the identity component list used by Run Comparison. It does **not** block the Run Comparison mechanism, its identity structure, or its classification semantics, which are defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §3.7. The six matching policy groups are approved, so `OQ-004` is partially resolved. Source availability remains limited by `OQ-003` external dependencies.

### 9.1 Phase 8.7 Final Approved Resolutions

`[Project Decision]` The Project Owner approved the complete Phase 8.7 final policy package on `2026-12-29`. The canonical decision record is [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14. The approved decisions are:

| Open Question | Approved status | Decision summary |
| :--- | :--- | :--- |
| `OQ-003` | Resolved for policy. External source-contract recommendations remain. | Conditional exact key for Orders↔Payments; line-detail-only exact key for Payments↔Settlements; Settlements↔Bank deferred. No free-text matching. |
| `OQ-004` | Partially resolved. | Six matching policy groups approved: matching rules, tolerance, candidate criteria, ambiguity, eligibility, and sequence. Source availability limited by `OQ-003`. |
| `OQ-010` | Resolved. | `confirmed` and `fulfilled` are positive eligibility statuses; `cancelled` is `Ineligible`; missing status is `Undetermined`. |
| `OQ-011` | Resolved for policy. Source scope identity remains limited. | Independent gateway and bank-account scopes; no cross-scope matching; scope metadata must be validated and traceable. |
| `OQ-012` | Resolved for initial scope. | Capture-only payments and settlement lines; refunds, partial captures, chargebacks, and adjustments excluded. |
| `OQ-014` | Resolved for net-payout comparison. Gross-to-net explanation deferred. | Compare supplied `net_payout` only; no invented fees, VAT, adjustments, cadence, or cutoff. |
| `OQ-023` | Resolved for initial scope. | Cross-period matching deferred; no cutoff or carry-forward rule. |
| `OQ-024` | Resolved. | Authorization is not a prerequisite for matching; capture is the money event; temporal order alone never proves disqualification. |

`[Verified Fact]` “Resolved” means the Project Owner approved the decision. It does not mean that an external source contract changed. The current sources still lack the fields listed in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14.8. No field is invented.

**Why `OQ-027` is new:** the path difference was found during this task by comparing the approved index roadmap with the task-specified file path. No source document records this mismatch. `OQ-001` through `OQ-027` remain open except for the approved resolutions in §9.1. No question was promoted to an assumption.

## 10. Dependencies and Impact

The analysis below summarizes effects. It does not repeat source documents.

### 10.1 Business Goals and KPIs

- `BG-002`, `BG-004`, `KPI-002`, `KPI-004`, `KPI-008`, and `KPI-009` depend most on matching eligibility, rules, and variance treatment. `OQ-004`, `OQ-010`, `OQ-012`, `OQ-023`, and `OQ-024` are now approved for policy. `OQ-022` timing thresholds remain open.
- `KPI-001` (Stage Record Coverage and Comparison Unit Coverage, reported separately) and `KPI-003` depend on scope boundaries in `PD-05`–`PD-07`, plus `OQ-010`, `OQ-011`, `OQ-023`, and `OQ-024`, which are now approved for policy. Source scope metadata remains limited.
- `KPI-005` and `KPI-011` depend on `OQ-006`, `OQ-016`, `OQ-025`, `CN-03`, and `CN-04`.
- `KPI-007` separates completeness-check execution/assessment coverage (with `Complete`, `Incomplete / gaps identified`, and `Unable to determine / insufficient input` result categories), evidence absence, and Formal Sign-Off Coverage. `OQ-021` blocks defining the authorized sign-off role and procedure only; it does not block provisional synthetic completeness-check evaluation. Recording absence/missing evidence is not completeness evidence, and neither an executed automated check nor sign-off proves complete source data or constitutes human approval.
- `KPI-010` and `KPI-012` depend on `ASM-008`, `ASM-013`, and the evidence/completeness assumptions above; `KPI-012` also depends on a declared, validated stable outcome-identity mapping.
- `OQ-007` and `OQ-013` affect scenario parameters, evaluation design, and proposed KPI targets; unresolved target values and thresholds depend on them. `OQ-026` affects official identifier conventions and downstream traceability only, not KPI measurement definitions, thresholds, or target values. `CN-09` blocks real-world performance claims.
- `ASM-002` is the premise for all `BP-001`–`BP-017` and all synthetic evaluations. If it is replaced, goals and KPIs need review.

### 10.2 Financial Reconciliation Workflow

- `ASM-002`, `ASM-007`, `ASM-008`, `ASM-009`, `ASM-013`, and `ASM-014` define the baseline workflow described in [current-state-financial-workflow.md](./current-state-financial-workflow.md).
- `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, and `OQ-024` are approved for the initial scope. `OQ-015` remains open. Source-contract limitations still prevent complete coverage.
- `CN-01`, `CN-02`, and `CN-08` limit the workflow to `EGP` card payments through a gateway and prevent invented vendor behavior.

### 10.3 Matching and Exception Investigation

- `PD-10` (`Conservative Matching`) is a Project Decision. Its operating rules are approved under `OQ-004`, `OQ-010`, `OQ-012`, `OQ-023`, and `OQ-024`. `OQ-022` timing thresholds remain open.
- `ASM-013` and `ASM-014` explain why matching must handle `1:N`, `N:1`, differing IDs, timestamps, and adjacent comparisons. These assumptions affect `BP-002`, `BP-008`, `BP-009`, `BP-012`, and `BP-013`.
- `CN-07` and the approved matching rules prevent aggressive matching. Ambiguous candidates remain unresolved and need human review (`PD-03`, `ASM-010`).
- `OQ-016`–`OQ-020` and `OQ-025` limit how exceptions move from investigation to closure or escalation.

### 10.4 Finance Operations Responsibilities

- `PD-03` and `ASM-010` make Finance Operations the primary user and the human review owner for initial investigation.
- `OQ-016`–`OQ-020` preserve the boundaries of formal approval, dispute ownership, source corrections, delayed-payout escalation, and refund/chargeback review.
- `OQ-006` leaves the interaction model open. No CLI or dashboard assumption is made.
- `CN-05` and `CN-06` stop MIZAN from taking financial actions that belong to human governance.

### 10.5 Data Team Responsibilities

- `PD-04` and `ASM-011` keep the Data Team on technical input preparation, validation, local runs, and pipeline troubleshooting.
- `ASM-011`, `ASM-013`, and `BP-011`/`BP-012` link data-quality constraints to `CN-04` and `KPI-006`/`KPI-007`.
- `OQ-017` leaves final ownership of data-defect vs. financial-anomaly disputes open. `CN-10` requires role respect during review.

### 10.6 Future Requirements and Architecture

- `PD-01`, `PD-12`, and `PD-13` set the direction for later requirements and architecture, not an implementation specification.
- `PD-05`–`PD-11`, `CN-01`–`CN-09`, and `OQ-004`–`OQ-026` are inputs to `03-product/`, `02-domain/`, `04-architecture/`, and `09-decisions/`.
- `OQ-008` and `OQ-009` bound future channel and currency expansion. `ASM-006` warns that deferred channels need different models.
- `CN-11` keeps architecture, schemas, APIs, and code out of the current business documentation phase.
- `OQ-001` and `OQ-026` affect traceability conventions for downstream requirements and tests.
- `OQ-027` affects only the documentation roadmap path, not architecture or business scope; the Project Owner must decide the canonical path and update the index only in a separate, explicitly approved task.

## 11. Out of Scope

- `[Out of Scope]`**Cash on Delivery (COD)**, **Direct Bank Transfers**, and **multi-currency / FX** workflows.
- `[Out of Scope]` Business Requirements (`BR-NNN`), Product Requirements (`PR-NNN`), domain taxonomies, or matching rules.
- `[Out of Scope]` Application architecture, database schemas, API/CLI/interface designs, dashboards, or code.
- `[Out of Scope]` Invented financial thresholds, gateway fee percentages, settlement schedules, VAT rules, or company performance data.
- `[Out of Scope]` Resolving any Open Question, changing existing decisions, or renumbering identifiers.
- `[Out of Scope]` Modifying approved documents or any file other than this register.

## 12. References

1. [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — Navigation, roadmap, status lifecycle, baseline decisions, and seed registers (`ASM-001`–`ASM-002`, `OQ-003`–`OQ-007`).
2. [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — Classification, structure, traceability, change management, and approval rules (`OQ-001`–`OQ-002`).
3. [company-profile.md](./company-profile.md) (`Approved`) — Fictional company profile, `EGP` Online Card Payments scope, actors, systems context, and scenario assumptions (`ASM-002`–`ASM-006`, `OQ-008`–`OQ-013`).
4. [business-context-and-operating-model.md](./business-context-and-operating-model.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval is recorded in project history and later project references; source header was not modified) — Operating model, lifecycles, settlements, bank posting, timestamps, and assumptions (`ASM-007`–`ASM-009`, `OQ-014`–`OQ-015`).
5. [stakeholders-and-responsibilities.md](./stakeholders-and-responsibilities.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval is recorded in project history and later project references; source header was not modified) — Stakeholders, handoffs, Finance Operations and Data Team boundaries (`ASM-010`–`ASM-012`, `OQ-016`–`OQ-021`).
6. [current-state-financial-workflow.md](./current-state-financial-workflow.md) (file metadata header shows `Draft` / `Pending Review`; explicit Project Owner approval is recorded in project history and later project references; source header was not modified) — End-to-end workflow, exception cases, timing windows (`ASM-013`–`ASM-014`, `OQ-022`–`OQ-024`).
7. [pain-points-and-business-problems.md](./pain-points-and-business-problems.md) (file metadata header shows `Draft` / `Pending Review`; explicitly approved by the Project Owner in project history; source header was not modified) — `BP-001`–`BP-017`, scenario assumptions including `ASM-015`, and `OQ-025`.
8. [business-goals-and-kpis.md](./business-goals-and-kpis.md) (`Draft` / `Pending Review`) — `BG-001`–`BG-006`, `KPI-001`–`KPI-012`, measurement integrity rules, and `OQ-026`.

## 13. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/01-business/assumptions-and-constraints.md` as the centralized register of 13 Project Decisions (`PD-01`–`PD-13`), 15 Assumption entries (`ASM-001`–`ASM-015`, including superseded `ASM-003`), 11 Constraints (`CN-01`–`CN-11`), and 27 Open Questions (`OQ-001`–`OQ-027`, including new `OQ-027` for register path alignment). Preserved existing IDs and unresolved statuses. No other files were modified. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Refined under Project Owner review: separated product identity from current phase in `PD-01` without treating documentation-first as a permanent product requirement; reframed `ASM-005` as an illustrative synthetic scenario parameter and removed automation-superiority/ROI implication; clarified References rows 4–6 to distinguish on-disk `Draft` headers from explicit Project Owner approval recorded in project history without claiming source headers were edited; replaced the two-way Open Questions blocking column with three current-stage classifications (specific requirement/business-rule definition, scenario configuration/synthetic evaluation, or deferred) while preserving all question meanings and unresolved status; clarified `OQ-027` that the Project Owner decides the canonical path and updates the index only in a separate explicitly approved task. Preserved all `PD-01`–`PD-13`, `ASM-001`–`ASM-015`, `CN-01`–`CN-11`, and `OQ-001`–`OQ-027` IDs. Status remains `Draft` / `Pending Review`. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final consistency refinement: corrected Section 10.1 so `OQ-026` affects identifier conventions and downstream traceability only, not KPI targets, while `OQ-007`/`OQ-013` govern scenario parameters and proposed targets; updated `KPI-007` dependency note to distinguish completeness-check execution, result categories, evidence absence, and formal sign-off, with `OQ-021` blocking formal sign-off definition only; updated Section 12 References row 7 to distinguish the on-disk `Draft` / `Pending Review` header from explicit Project Owner approval in project history without modifying the Pain Points source file. Preserved all IDs and unresolved Open Questions. Status remains `Draft` / `Pending Review`. |
| `2026-12-19` | `Draft` / `Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: added a scope note after the Open Questions register stating that `OQ-004` limits the Run Comparison identity component list but not the comparison mechanism, and updated `Last Updated`. No question, identifier, or status changed. |
| `2026-12-22` | `Draft` / `Pending Review` | Documentation / Coding Agent | Documentation reconciliation: corrected stale folder references in `ASM-008`, `OQ-005`, and §10.6 (`05-technical-design/` to `06-technical-design/`; `08-decisions/` to `09-decisions/`). `ASM-001` (nine directories) and `OQ-027` remain preserved and unresolved for Project Owner decision; no identifier, decision, question meaning, or status changed. |
| `2026-12-29` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded the Project Owner-approved Phase 8.7 final policy package in §9.1 and updated `PD-10` plus the dependency summaries. `OQ-003` is resolved for policy with external source-contract recommendations pending. `OQ-004` is partially resolved. `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` are resolved for approved policy. No external source contract is claimed as changed, and no field is invented. |
