# MIZAN — Product Vision and Principles

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Product Vision and Principles |
| **Document Path** | `docs/03-product/product-vision-and-principles.md` |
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

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner. All product direction in this document is presented for Project Owner review.

`[Verified Fact]` MIZAN is a proposed product direction. No application code, working product, production infrastructure, or measured product performance exists at the time of this draft.

---

## 2. Purpose and Scope

### 2.1 Purpose

This is the first Product Documentation document for MIZAN. Its purpose is to translate the approved Business and Domain foundation into a coherent product-level statement of:

- MIZAN's product identity, vision, and problem framing;
- the target users and the value MIZAN is intended to provide;
- the product principles that guide future product decisions;
- explicit product boundaries and positioning;
- the success direction anchored in existing business goals and KPIs;
- the current product context and unresolved questions that constrain product decisions.

This document is a **vision and principles foundation**, not a product requirements specification, feature list, interaction design, or implementation plan.

### 2.2 In Scope

- Product identity and the distinction between product identity and project phase.
- Concise product vision grounded in financial traceability, evidence-backed reconciliation, explainability, reliable exception investigation, and human oversight.
- Product problem statement connected to the existing Business Problem Register (`BP-001`–`BP-017`).
- Target users: **Finance Operations** (primary) and **Data Team** (secondary technical user).
- Intended product value, explicitly separated from proven outcomes.
- Product Principles 1–10 with meaning, rationale, and practical product-behavior examples.
- Product boundaries and positioning, including capabilities MIZAN is **not** intended to replace.
- Product success direction using the existing `BG-001`–`BG-006` and `KPI-001`–`KPI-012` labels and names without redefining them.
- Current product context and preservation of all unresolved Open Questions (`OQ-001`–`OQ-027`).
- Traceability to existing `BP`, `BR`, `BG`, `KPI`, `PD`, `ASM`, `CN`, and `OQ` references.

### 2.3 Out of Scope

- `[Out of Scope]` Product Requirements (`PR-NNN`) and any new requirement register.
- `[Out of Scope]` Architecture, database schemas, APIs, CLI commands, UI screens, wireframes, dashboards, or interface designs (`OQ-006` remains unresolved).
- `[Out of Scope]` Matching algorithms, numerical tolerances, scoring models, ambiguity thresholds, or timing rules.
- `[Out of Scope]` Artificial intelligence, machine learning, or autonomous financial decision-making capabilities.
- `[Out of Scope]` New business goals, new KPIs, or changes to existing goal/KPI definitions.
- `[Out of Scope]` Resolving any Open Question, changing any approved source decision, or renumbering any identifier.
- `[Out of Scope]` Claims of implementation, production readiness, real-world performance, cost/time savings, accuracy improvements, or fraud prevention.

---

## 3. Product Identity

### 3.1 Identity Statement

| Identity Dimension | Definition |
| :--- | :--- |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Product Purpose (short form)** | To compare independent financial records across the baseline four-stage workflow, support evidence-backed reconciliation under Conservative Matching, explain outcomes traceably, and support human investigation of unresolved exceptions. |
| **Case Study Context** | **Northstar Commerce**, a fictional Egyptian B2C e-commerce company used to model the reconciliation problem with synthetic financial data (`PD-02`, `PD-08`). |
| **Product Maturity** | Proposed product direction under definition. Not implemented. |
| **Primary Domain** | Financial reconciliation and exception investigation across `Orders → Payments → Gateway Settlements → Bank Transactions`. |

### 3.2 Product Identity vs. Project Phase

- **Product Identity** answers *what MIZAN is intended to be*: a **Financial Reconciliation & Investigation Engine** that compares independent records across the baseline financial workflow, supports evidence-backed matching, explains outcomes, and helps Finance Operations investigate exceptions. Product identity describes the intended product category and enduring purpose; it does not assert that the product is built or operational.
- **Project Phase** answers *where the project currently is in its lifecycle*. This document records the current project phase as **`Product Definition`** because this draft translates the business/domain baseline into product vision, users, value, principles, and boundaries.
- A phase label is temporary and describes documentation and delivery progress. It does not change the product's identity, and the product's identity does not imply that capabilities in a later phase already exist.
- `[Project Decision]` `PD-01` records that MIZAN is a proposed Financial Reconciliation & Investigation Engine and that no application code or production infrastructure has been built. Earlier baseline registers record the project phase as `Documentation and Discovery Phase` (`PD-01`, `CN-11`). Source records are not modified by this document; the `Product Definition` phase label applies to this Product Documentation stage while the business-first, documentation-first boundary remains in force.

---

## 4. Product Vision

**Intended product vision (draft product direction, pending Project Owner review):**

> MIZAN is intended to give Finance Operations a coherent, evidence-backed view of financial records across **Orders → Payments → Gateway Settlements → Bank Transactions** so that reconciliation outcomes are traceable to source records, explainable in terms of available and missing evidence, and safe to rely on for human investigation. MIZAN should compare independent records conservatively, preserve uncertainty rather than guess, surface unresolved differences for disciplined human review, and keep financial decisions, approvals, and any corrections under human control.

### 4.1 Vision Pillars

| Vision Pillar | Intended Meaning | Guardrail |
| :--- | :--- | :--- |
| **Financial Traceability** | Every outcome is intended to point back to the relevant source records, amounts, dates/timestamps, batch context where available, and run/rule context. | Traceability must be source-grounded; missing or unavailable fields remain explicit (`BR-002`, `BR-017`, `BR-022`). |
| **Evidence-Backed Reconciliation** | Confirmed outcomes are intended to require supporting evidence under declared rules, not merely equal amounts, nearby dates, or an unverified shared reference. | Conservative Matching; unsupported confirmation is treated as a safety failure (`PD-10`, `CN-07`, `BR-013`). |
| **Explainability** | Finance Operations should be able to understand which records were considered, which boundary/comparison unit was evaluated, what evidence supported the outcome, what was unavailable, and why the outcome was reached. | Evidence packet completeness is not evidence sufficiency; correctness is not inferred from coverage (`BR-017`, `BR-022`). |
| **Reliable Exception Investigation** | MIZAN should make unresolved items, ambiguous candidates, and technical data issues visible and organized for human review rather than burying them. | No forced closure, no asserted root cause without evidence, and no financial loss claim from an unmatched record (`BR-014`, `BR-019`). |
| **Human Oversight** | MIZAN is intended to assist human investigation and preserve source financial integrity while leaving business judgment and governance to people. | Formal approval, closure, correction, and escalation authorities remain unresolved and are not invented (`OQ-016`–`OQ-021`). |

The vision does **not** claim that MIZAN will eliminate all discrepancies, determine every root cause automatically, guarantee financial correctness, or prevent fraud.

---

## 5. Product Problem Statement

### 5.1 Core Problem

`[Assumption]` In the fictional Northstar Commerce case study, the designed scenario assumes that financial records for the same commercial activity are distributed across independent sources with different purposes: the Order Management System, the Payment Gateway's payment records and settlement reports, and the Bank's corporate account statements (`ASM-002`, `ASM-013`, `PD-02`, `PD-05`). As designed scenario conditions, these sources use differing identifiers and references, distinct timestamps and business dates, different record structures and granularities, and `1:1`, `1:N`, and `N:1` relationships. No universal cross-system identifier is assumed.

In this designed scenario, this fragmentation means Finance Operations cannot reliably answer basic financial questions from one source alone: whether an eligible order has a valid captured payment, whether captures and refunds reached a settlement batch, whether gross-to-net differences are explained by documented components, and whether finalized settlement payouts reached the bank as expected. Normal timing lags, batching, netting, period cutoffs, and source-data defects can look like financial exceptions, while genuine discrepancies can be hidden by ad hoc matching or forced one-to-one pairing (`BP-001`–`BP-017`).

Finance Operations therefore needs a product that can:

1. **Compare records reliably across the four-stage workflow** under explicit, repeatable rules and without assuming a universal identifier.
2. **Identify unresolved differences and preserve ambiguity** rather than forcing an unsupported match.
3. **Explain the evidence behind each outcome** and make missing, incomplete, contradictory, or insufficient evidence visible.
4. **Support human exception investigation** with traceable source context and clear separation of technical data issues from financial exceptions.
5. **Preserve source financial records unchanged** while supporting repeatable reconciliation and reprocessing.

### 5.2 Connection to the Business Problem Register (`BP-001`–`BP-017`)

All entries below are designed scenario problems from the fictional Northstar Commerce case study; they are not verified real-world incidents (`ASM-002`, `PD-02`, `PD-08`).

| Problem Theme | Related Business Problems | Product Relevance |
| :--- | :--- | :--- |
| **Order-to-payment uncertainty** — orders without a confirmed capture, payments without a reliable order link, multiple attempts, duplicate captures, and order-to-capture amount differences. | `BP-001`, `BP-002`, `BP-003`, `BP-004`, `BP-017` | MIZAN must distinguish payment attempts, authorizations, captures, and refunds; preserve `1:N` attempt/capture relationships; compare captured totals against expected order amounts; and surface ambiguity rather than guessing. |
| **Payment-to-settlement gaps and netting** — captures delayed or missing from settlement, refunds difficult to trace, and gross-to-net differences. | `BP-005`, `BP-006`, `BP-007` | MIZAN must keep capture distinct from settlement, preserve refund/batch traceability, explain gross-to-net differences only with documented/evidenced components, and leave unexplained residuals unexplained. |
| **Settlement-to-bank identification** — bank statements that are hard to match, split or grouped bank credits, and delayed postings. | `BP-008`, `BP-009`, `BP-010` | MIZAN must support `1:1`, `1:N`, and `N:1` settlement-to-bank mapping with evidence, use relevant timestamps separately, and avoid treating missing or delayed bank records as proof of loss. |
| **Data preparation, timing, and ambiguity** — missing or duplicated exports, incomplete or inconsistent source data, ambiguous matching candidates, and period cutoff/in-flight complications. | `BP-011`, `BP-012`, `BP-013`, `BP-014` | MIZAN must surface technical validation/completeness issues distinctly from financial exceptions, preserve candidate sets for ambiguous cases, and keep period-edge uncertainty explicit. |
| **Investigation burden and evidence loss** — high manual effort across fragmented sources and difficulty preserving evidence or explaining outcomes. | `BP-015`, `BP-016` | MIZAN must preserve source-grounded evidence packets, run and rule context, and unresolved status so Finance Operations can investigate more consistently and explain past outcomes later. |

This document does not reproduce the full Business Problem Register. The authoritative descriptions, contributing conditions, symptoms, and dependencies remain in [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md).

---

## 6. Target Users

MIZAN has two established user groups in the baseline scenario. No additional internal departments, job titles, reporting lines, or formal approval roles are introduced (`stakeholders-and-responsibilities.md` §5.2, §6.4).

### 6.1 Primary User — Finance Operations

`[Project Decision]` **Finance Operations** is the primary business user group (`PD-03`).

| Dimension | Product View |
| :--- | :--- |
| **Responsibilities** | Reviews financial completeness and consistency across the three adjacent comparisons (`Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, `Gateway Settlements ↔ Bank Transactions`); performs human reconciliation review and initial exception investigation; inspects mismatched, unmatched, delayed, duplicated, or ambiguous records; traces source evidence; assesses whether a difference appears related to timing, expected fee/refund activity, data issues, or an unresolved anomaly; prepares escalation or follow-up notes where defined. |
| **Relationship to Data** | Works mainly with reconciliation outcomes and traceable evidence derived from independent OMS, payment gateway, settlement, and bank source records. Does not own technical file preparation or pipeline execution. |
| **Main Problems** | Fragmented records across four sources; differing identifiers and timestamps; `1:N`/`N:1` relationships; manual multi-file tracing; ambiguity between normal timing/batching/netting and genuine differences; difficulty preserving evidence and explaining past outcomes; risk that ad hoc matching produces a false confirmation. |
| **Product Needs** | Explicit boundary-level outcomes; source-traceable evidence packets; clear treatment of unavailable evidence; preserved candidate sets for ambiguous cases; separation of technical data issues from financial exceptions; repeatable runs and run/rule history; transparency for unresolved cases without forced closure or asserted root causes. |
| **Intended Value** | Spend investigation effort on genuine exceptions and unresolved evidence rather than reassembling source records; understand why an outcome occurred; distinguish expected timing/batching/netting from unresolved variance; preserve defensible evidence and context across runs. |
| **Authority Boundary** | Finance Operations owns business review and initial investigation (`ASM-010`). Formal approval/closure authority for discrepancies (`OQ-016`), cross-team disagreement ownership (`OQ-017`), source-record change approval (`OQ-018`), delayed-payout confirmation/escalation (`OQ-019`), refund/chargeback review ownership (`OQ-020`), and data-completeness sign-off (`OQ-021`) are **not invented** by this document and remain unresolved. |

### 6.2 Secondary Technical User — Data Team

`[Project Decision]` **Data Engineers and Data Teams** (`Data Team`) is the secondary technical user group (`PD-04`).

| Dimension | Product View |
| :--- | :--- |
| **Responsibilities** | Prepares and organizes source inputs (initially synthetic financial datasets); validates file structure and data quality; executes or supports local reconciliation runs; troubleshoots ingestion, parsing, and technical pipeline issues; maintains reproducibility and run history. |
| **Relationship to Data** | Closest to the raw source exports and input files across `Orders`, `Payments`, `Gateway Settlements`, and `Bank Transactions`; prepares and validates the inputs that MIZAN processes and investigates technical failures. |
| **Main Problems** | Independent export structures; incomplete, malformed, duplicated, or inconsistent source files; format/status mismatches; need to distinguish technical export/validation defects from financial exception outcomes; need for repeatable local runs and controlled reprocessing. |
| **Product Needs** | Clear file-level and record-level validation outcomes; explicit completeness-check execution and result recording; repeatable runs against declared input snapshots and rule versions; run history and reprocessing comparison; clear technical-versus-financial issue boundaries; evidence that source records remain unmodified. |
| **Intended Value** | Reliable, reproducible local inputs and runs; technical issues are surfaced and routed without being mistaken for financial anomalies; Finance Operations receives outputs whose technical readiness and limitations are understandable. |
| **Authority Boundary** | The Data Team owns technical input preparation, validation, local run execution/support, and technical pipeline troubleshooting (`ASM-011`). It is not assigned financial decision authority, accounting judgment, formal closure approval, or source-record correction approval. |

### 6.3 Role Relationship

`[Assumption]` `ASM-011` and `BR-021` keep Finance Operations' business review separate from the Data Team's technical responsibilities. This separation remains logically important even if one person operates the local tool and wears both responsibilities conceptually, and even though the interaction model between Finance Operations and MIZAN is unresolved (`OQ-006`).

---

## 7. Product Value Proposition

### 7.1 Intended Product Value

MIZAN's intended value proposition is an **evidence-backed, explainable, repeatable reconciliation and investigation capability** for Finance Operations, supported by technically reliable inputs and runs for the Data Team — not an automated financial decision system.

| Value Element | Intended Product Value | What It Does Not Claim | Primary Traceability |
| :--- | :--- | :--- | :--- |
| **Value 1 — Four-stage coherent reconciliation workflow** | Provide one coherent view across **Orders → Payments → Gateway Settlements → Bank Transactions** and the three adjacent comparisons (`Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, `Gateway Settlements ↔ Bank Transactions`), preserving stage-level processing outcomes separately from boundary-level dispositions. | Does not require strict chronological execution of the three comparisons (`ASM-014`), does not collapse stage and boundary outcomes into one score, and does not replace any source system. | `PD-05`, `ASM-014`, `BR-001`, `BR-003`–`BR-012`; `BP-001`–`BP-010`, `BP-017`; `BG-001`; `KPI-001`–`KPI-004` |
| **Value 2 — Traceable comparisons without assuming a universal ID** | Preserve links to available source identifiers/references and explicitly mark missing, truncated, or unavailable references, rather than fabricating a key or requiring a shared cross-system identifier. | Equal amounts or nearby dates alone do not establish a relationship; missing references are not inferred (`ASM-013`). | `ASM-013`, `BR-002`, `BR-009`, `BR-017`; `BP-002`, `BP-008`, `BP-012`; `BG-001`, `BG-005`; `KPI-011` |
| **Value 3 — Evidence-backed `1:1`, `1:N`, and `N:1` relationships** | Represent and evaluate documented relationship patterns using declared comparison units: order attempts/captures (`1:N`), payment/refund components grouped into settlement batches (`N:1`), and settlement-to-bank mapping as `1:1`, split `1:N`, or grouped `N:1`, preserving full composition with evidence in a confirmed multi-record relationship. | Does not force one-to-one matching or treat raw record counts across stages as equivalent denominators (`BR-023`); does not decide unresolved comparison-unit rules (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-024`). | `ASM-008`, `ASM-009`, `BR-006`–`BR-010`, `BR-023`; `BP-003`, `BP-004`, `BP-006`, `BP-009`, `BP-017`; `BG-001`, `BG-002`; `KPI-001`–`KPI-004`, `KPI-009` |
| **Value 4 — Clear confirmed, ambiguous, and unmatched outcomes** | Give every eligible comparison unit at a declared boundary exactly one boundary-level disposition — **Confirmed Match**, **Ambiguous Candidate**, or **Unmatched / Exception** — with ambiguous candidates never counted as confirmed matches. | A Confirmed Match applies only to the evaluated boundary and comparison unit; it does not prove financial correctness beyond that boundary, bank receipt, or absence of source error. | `PD-10`, `CN-07`, `BR-001`, `BR-013`, `BR-014`; `BP-001`, `BP-005`, `BP-008`, `BP-013`, `BP-014`; `BG-002`, `BG-004`; `KPI-002`, `KPI-004`, `KPI-008`, `KPI-009` |
| **Value 5 — Easier exception investigation** | Organize unresolved items, candidate sets, reason categories/unresolved markers, and source-context evidence so Finance Operations can follow a case from outcome back to relevant source records and understand the boundary, evidence, and limitations. | Does not claim measured time savings, automatic root-cause determination, forced closure, replacement of human judgment, or a specific interface (`OQ-006`, `OQ-016`, `OQ-025`). | `PD-03`, `ASM-010`, `BR-017`, `BR-019`, `BR-022`; `BP-005`, `BP-008`, `BP-013`, `BP-015`, `BP-016`; `BG-003`, `BG-005`; `KPI-005`, `KPI-011` |
| **Value 6 — Preserved evidence and context** | Preserve source-grounded evidence packets, input snapshot/period context, rule/configuration version, and run context so outcomes can be explained and reviewed later; keep unavailable evidence visible rather than hiding or fabricating it. | Evidence packet completeness is not evidence sufficiency, correctness, or audit compliance; preservation does not mean source records are modified (`PD-11`). | `PD-11`, `BR-002`, `BR-017`, `BR-018`, `BR-020`, `BR-022`; `BP-012`, `BP-015`, `BP-016`; `BG-005`, `BG-006`; `KPI-011` |
| **Value 7 — Repeatable reconciliation and controlled reprocessing** | Support repeatable runs against a declared immutable input snapshot and rule/configuration version, preserve run history, and surface added, dropped, changed, or regrouped outcomes on reprocessing rather than hiding them. | Repeatability/consistency does not prove correctness (`BR-018`, `BR-022`); period-edge handling remains open (`OQ-023`), and retained investigation-status scope remains open (`OQ-025`). Run identity itself follows `BR-018`; it is not an unresolved question. | `ASM-011`, `BR-018`, `BR-022`; `BP-011`, `BP-014`, `BP-015`, `BP-016`; `BG-003`, `BG-005`; `KPI-006`, `KPI-007`, `KPI-012` |

### 7.2 Intended Value vs. Proven Outcomes

| Distinction | Current Position |
| :--- | :--- |
| **Intended value** | The product values described above are intended outcomes to be demonstrated through future product definition, implementation, and controlled synthetic evaluation. They are not currently proven. |
| **Proven outcomes** | **None established.** `[Verified Fact]` No MIZAN implementation exists, no real evaluation results exist, and no real-world Northstar Commerce performance baseline exists (`ASM-002`, `CN-03`, `CN-09`). |
| **Claims not made** | This document does not claim measured reductions in cost, time, or manual effort; measured accuracy, precision, or match-quality improvements; fraud prevention; error elimination; correctness guarantees; or superiority over other tools. |
| **Synthetic evaluation only** | Future evaluation is planned against designed synthetic fixtures with declared expected outcomes. Synthetic results will demonstrate behavior only under those fixtures and must never be presented as verified real-world effectiveness (`business-goals-and-kpis.md` §10). |

---

## 8. Product Principles

The following ten principles are draft product direction proposed for Project Owner review. They translate the approved business/domain direction into practical product behavior. They do not create new business rules, matching tolerances, UI requirements, or architectural decisions; unresolved rules remain open.

### 8.1 Principle 1 — Evidence Before Confirmation

- **Meaning:** A Confirmed Match requires supporting evidence under declared rules. Equal amounts alone, nearby or equal dates alone, or a shared reference whose meaning or uniqueness is unverified are insufficient on their own. Evidence must be evaluated together with financial meaning, record type, status/eligibility, timing context, batch membership, documented components, and relationship composition as applicable.
- **Why It Matters:** An unsupported confirmation can hide a real discrepancy — such as a missing credit, duplicate capture, or unlinked refund — and undermine trust in reconciliation results. False-positive matches are a safety failure, not an acceptable trade-off for a higher match rate.
- **Practical Product-Behavior Example:** If a bank credit has an amount similar to a settlement payout and falls near the settlement date, but the bank reference is missing and no other evidence establishes the specific relationship, MIZAN does not produce a Confirmed Match on amount and date alone; it leaves the relationship unconfirmed with the supporting and missing evidence recorded.
- **Related References:** `PD-10`, `CN-07`, `BR-013`, `BR-014`, `BR-017`; [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §6.1.

### 8.2 Principle 2 — Conservative Matching

- **Meaning:** MIZAN prefers an unresolved or ambiguous result over an unsupported confirmed match. When multiple plausible candidates remain and available evidence cannot distinguish them, MIZAN preserves the candidate set and its supporting evidence, assigns **Ambiguous Candidate** at the boundary level, and does not select the first, closest, highest-ranked, or otherwise arbitrary candidate.
- **Why It Matters:** Guessing among plausible candidates creates false relationships and can mask duplicate captures, unlinked payments, or missing settlements. A lower confirmed-match rate can be the correct result when disambiguating evidence is absent.
- **Practical Product-Behavior Example:** If two orders have the same `EGP` amount and a single payment record could plausibly relate to either one, with no reliable disambiguating reference, MIZAN preserves both plausible candidates as an Ambiguous Candidate for Finance Operations review rather than selecting the nearest date or first record.
- **Related References:** `PD-10`, `CN-07`, `BR-013`, `BR-023`; `OQ-004` (exact candidate criteria and ambiguity thresholds remain unresolved); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §6.2, §8.2.

### 8.3 Principle 3 — Explainability and Traceability

- **Meaning:** Every match, unmatched exception, and ambiguous candidate is intended to be explainable through source-grounded evidence: which source records were considered, which boundary and comparison unit were evaluated, which evidence supported or contradicted the outcome, which relevant fields were unavailable, whether multiple candidates remained, why the outcome was reached, and which run/rule context produced it.
- **Why It Matters:** Finance Operations needs to understand and explain why an outcome occurred, not merely receive a label. Traceability supports investigation, review, and consistent interpretation across runs and prevents "black box" conclusions.
- **Practical Product-Behavior Example:** Each boundary outcome carries an evidence packet containing the relevant source record identifiers/references where available, `EGP` amounts, relevant stage timestamps, input snapshot/run/rule-version reference, and disposition/reason code or explicit unresolved marker — with unavailable source fields explicitly marked and referenced rather than omitted.
- **Related References:** `BR-002`, `BR-017`, `BR-022`; `BG-005`; `KPI-011`; [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §6.5; [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §11.

### 8.4 Principle 4 — Human Oversight

- **Meaning:** MIZAN supports human investigation but does not replace human judgment or formal approval. Finance Operations remains responsible for business review and initial exception investigation. MIZAN does not force closure, assert unsupported root causes, auto-write-off unresolved items, or perform financial actions.
- **Why It Matters:** Financial meaning, business context, and external confirmation often require human assessment. Governance and accountability must remain explicit, especially where approval, escalation, and dispute-ownership authorities are unresolved (`OQ-016`–`OQ-021`).
- **Practical Product-Behavior Example:** An unresolved case remains visibly open in MIZAN outputs with its evidence and unresolved status; MIZAN does not auto-close it, mark it as a loss, or state a confirmed root cause. A suspected source-export defect can be routed to the Data Team as a technical investigation item without assigning financial decision authority to the Data Team.
- **Related References:** `PD-03`, `PD-04`, `ASM-010`, `ASM-011`, `BR-019`, `BR-021`; `BG-006`; `OQ-006`, `OQ-016`–`OQ-021`, `OQ-025`; [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) §11.2–§11.3.

### 8.5 Principle 5 — Source Financial Record Integrity

- **Meaning:** All source financial records are read-only. MIZAN must never automatically modify, overwrite, delete, or alter original source records, issue customer refunds, post journal entries, or make financial adjustments. It must not hide, overwrite, or rewrite source evidence to force a match or conclusion.
- **Why It Matters:** Preserving original source records protects auditability and prevents automation from silently rewriting financial reality. Any correction belongs to a separate, authorized human-governed process outside MIZAN.
- **Practical Product-Behavior Example:** If an order export has a blank reference field or an inconsistent status, MIZAN records the field as unavailable/invalid and preserves the original source value; it does not repair, overwrite, or substitute the value in the source file and does not adjust an amount to make a comparison agree.
- **Related References:** `PD-11`, `CN-05`, `CN-06`, `BR-020`; `BG-006`; `OQ-018`; [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9.

### 8.6 Principle 6 — Explicit Uncertainty

- **Meaning:** MIZAN distinguishes what is observed from what is missing, unverified, contradictory, or insufficient. It preserves unresolved outcomes explicitly and keeps separate concepts separate: evidence availability vs. packet completeness vs. evidence sufficiency; coverage vs. correctness; confirmed match rate vs. precision; repeatability vs. correctness; potential cause vs. confirmed root cause; potential impact vs. verified financial impact.
- **Why It Matters:** Treating missing evidence as absence, a timing difference as a loss, a packet as proof of sufficiency, or a consistent rerun as proof of correctness leads to unsafe financial conclusions and false alarms. Unmatched records and ambiguous candidates do not automatically prove error, fraud, or financial loss.
- **Practical Product-Behavior Example:** If a settlement export provides batch summaries but no line-level detail, MIZAN records the settlement line detail as unavailable and does not invent lines or assume undocumented fees. If gross-to-net difference remains after documented components are considered, the residual remains explicitly unexplained rather than being labeled a loss or an undocumented gateway fee. A Timing Observation is recorded without automatically labeling it a Timing Exception / Delay Breach unless an approved timing rule applies (`OQ-022`, `OQ-023`).
- **Related References:** `BR-002`, `BR-008`, `BR-011`, `BR-012`, `BR-014`, `BR-017`, `BR-018`, `BR-022`; `CN-08`, `CN-09`; `BG-004`, `BG-005`; [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) §5.2, §6; [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §11.1.

### 8.7 Principle 7 — Repeatability and Consistency

- **Meaning:** MIZAN is intended to support controlled repeatable reconciliation runs against a declared immutable input snapshot and rule/configuration version, preserve run history, and preserve stable outcome identity for comparison across reruns. If reprocessing on identical inputs and rules produces added, dropped, changed, or regrouped outcomes, those differences are surfaced as a run-level processing/repeatability exception rather than hidden.
- **Why It Matters:** Repeatability and preserved run history help Finance Operations and the Data Team compare periods and rule versions consistently and avoid silent reprocessing changes. However, consistency of output does not establish that the output is correct.
- **Practical Product-Behavior Example:** When the same frozen snapshot and rule version are run again, MIZAN compares outcomes by stable identity and reports any added, dropped, changed, or regrouped units explicitly while preserving both runs. It does not silently overwrite prior run results, and it does not present 100% reprocessing consistency as proof that the outcomes are financially right.
- **Related References:** `ASM-011`, `BR-018`, `BR-022`; `BG-002`, `BG-003`, `BG-005`; `KPI-012`; `OQ-023` (period-edge coverage); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) §9.2.

### 8.8 Principle 8 — Business-First Design

- **Meaning:** Product capabilities and behavior are grounded in the approved business context, baseline workflow, domain terminology, and user needs. Business and domain understanding precede technical design. The product preserves financial meaning and does not collapse distinct concepts for technical convenience.
- **Why It Matters:** Technical shortcuts that ignore financial meaning produce incorrect comparisons and misleading conclusions. Preserving domain distinctions keeps the product understandable to Finance Operations and aligned with the problem it exists to solve.
- **Practical Product-Behavior Example:** MIZAN does not treat Authorization as Capture, Capture as Settlement, Settlement as Bank receipt, Gross Amount as Net Payout, Order value as captured amount, or Refund as Refund Deduction. It tracks distinct stage timestamps separately (for example, Order Created At, Payment Captured At, Settlement Date, Bank Posting Date, Data Ingestion Time) rather than collapsing them into one date.
- **Related References:** `PD-01`, `PD-05`, `ASM-014`, `BR-003`, `BR-005`, `BR-007`, `BR-008`, `BR-011`; `CN-11`; [domain-glossary.md](../02-domain/domain-glossary.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §6, §8.

### 8.9 Principle 9 — Clear Separation of Business and Technical Responsibilities

- **Meaning:** MIZAN supports the established division between Finance Operations' business/financial review and initial investigation and the Data Team's technical input preparation, validation, local run execution/support, and pipeline troubleshooting. Technical validation/export issues are kept distinct from financial exception outcomes and can be routed accordingly. No financial decision authority is assigned to the Data Team, and no technical/completeness approval authority is invented for Finance Operations.
- **Why It Matters:** Blurring technical defects with financial anomalies can send investigations in the wrong direction and misattribute accountability. Clear separation protects both financial judgment and technical reliability.
- **Practical Product-Behavior Example:** A malformed or unparseable source file, a duplicate export row, or a blank required field is surfaced as a technical validation/data-quality condition for the Data Team to investigate; it is not labeled as an unmatched payment, duplicate financial capture, or financial loss without evidence. Conversely, a financial exception remains for Finance Operations' business review and is not treated as an accounting decision owned by the Data Team.
- **Related References:** `PD-03`, `PD-04`, `ASM-010`, `ASM-011`, `BR-015`, `BR-016`, `BR-021`; `BG-003`, `BG-004`, `BG-006`; `KPI-005`, `KPI-006`; `OQ-006`, `OQ-017`, `OQ-021`.

### 8.10 Principle 10 — Scope Discipline

- **Meaning:** MIZAN stays within the approved baseline scope: the four-stage workflow, Online Card Payments through a Payment Gateway only, `EGP` only, Synthetic Financial Data / CSV source exports, a Local Developer Tool direction, Conservative Matching, and read-only source integrity. Product decisions are not made by silently assuming answers to unresolved Open Questions, and new capabilities, channels, currencies, platforms, or integrations are not added by implication.
- **Why It Matters:** The project is a fictional, synthetic case study with explicitly deferred scope and unresolved business rules. Uncontrolled expansion would create unsupported commitments, distort the problem being studied, and risk implying capabilities or approvals that do not exist.
- **Practical Product-Behavior Example:** MIZAN does not include Cash on Delivery, Direct Bank Transfers, multi-currency/FX handling, production banking or gateway integrations, automatic refunds, journal-entry posting, or balance adjustments. Where behavior depends on unresolved rules — for example, exact matching criteria (`OQ-004`), gateway/account scope (`OQ-011`), refund/adjustment scope (`OQ-012`), settlement timing/fee parameters (`OQ-014`), or timing tolerances (`OQ-022`) — the product leaves the decision explicitly open rather than inventing a rule.
- **Related References:** `PD-05`–`PD-11`, `CN-01`–`CN-11`, `BR-013`, `BR-020`, `BR-022`, `BR-023`; `OQ-004`, `OQ-008`, `OQ-009`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-022`.

---

## 9. Product Boundaries and Positioning

### 9.1 Positioning Statement

**MIZAN is intended to be a read-only financial reconciliation and investigation product** that compares independent financial records across the four-stage workflow, supports evidence-backed matching under Conservative Matching, and gives Finance Operations traceable, explainable outputs for human review. It is a supporting reconciliation and investigation aid — not a system of record, financial execution system, or accounting/ERP replacement.

### 9.2 What MIZAN Is and Is Not

| Dimension | MIZAN Position | Explicit Boundary |
| :--- | :--- | :--- |
| **Reconciliation comparison** | Compares independent records and comparison units across `Orders ↔ Payments`, `Payments ↔ Gateway Settlements`, and `Gateway Settlements ↔ Bank Transactions`. | Does not compare only a single pair or force everything into one-to-one matching; does not replace intermediate stages. |
| **Investigation support** | Surfaces confirmed, ambiguous, and unmatched outcomes with traceable evidence and unresolved markers for human review. | Does not replace Finance Operations' judgment, force closure, assert unsupported root causes, or automate approval. |
| **Accounting / ERP** | Not an accounting system and not an ERP replacement. | Does not maintain ledgers, post journal entries, or serve as the authoritative accounting record. |
| **Payments / gateway / banking** | Reads and compares records originating from OMS, payment gateway, settlement reports, and bank statements. | Not a payment gateway, not a banking system, and no direct operational integration with gateway or bank systems is in current scope. |
| **Refunds** | May surface refund records and settlement deductions for investigation where in scope and evidenced. | Not a refund processor; must never issue customer refunds. |
| **Financial adjustments / journal posting** | Preserves evidence and surfaces exceptions for human governance outside MIZAN. | Not an automated adjustment system; must never post journal entries, alter balances, or make financial adjustments. |
| **Source of truth** | Treats source financial records as read-only evidence and preserves source values. | Does not replace upstream source systems or become the authoritative source of financial truth. |
| **Artificial intelligence / machine learning** | Not positioned as AI-powered, AI, or ML. | No AI/ML capability is claimed or implied; outcomes must remain rule-governed and explainable. |
| **Financial correctness / fraud** | Conservative matching aims to reduce unsupported confirmations under declared rules and available evidence. | Does not guarantee correctness, eliminate discrepancies, prevent fraud, or prove financial loss/error from unmatched or ambiguous outcomes. |
| **Deployment / interface** | Initial deployment direction is a **Local Developer Tool** (`PD-09`). | Not a production enterprise platform or external integration in current scope; exact interaction model is unresolved (`OQ-006`), and no UI, CLI, dashboard, API, or screen is specified here. |

### 9.3 Commitments Avoided

This document intentionally avoids unsupported commitments, including:

- measured reduction in investigation time, cost, or manual effort;
- measured accuracy, precision, or match-rate improvement;
- real-world performance, availability, throughput, or service-level guarantees;
- fraud detection or fraud prevention claims;
- guaranteed correctness or elimination of discrepancies;
- unapproved vendor-specific fee rates, settlement schedules, cutoff hours, bank formats, or VAT rules (`CN-08`);
- automatic closure, automatic root-cause determination, or automatic financial correction;
- expansion to deferred payment channels, currencies, production deployments, or external integrations;
- claims of novelty or superiority to existing reconciliation products.

---

## 10. Product Success Direction

### 10.1 How Success Direction Is Framed

The existing business goals (`BG-001`–`BG-006`) and KPIs (`KPI-001`–`KPI-012`) in [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) are the **evaluation foundation** for MIZAN. Product capabilities should contribute to measurable outcomes defined by those goals and KPIs; this document does not create new KPIs, redefine existing ones, or change their formulas.

`[Verified Fact]` The following points remain in force:

- `BG-001`–`BG-006` describe **intended business outcomes**, not proven capabilities.
- `KPI-001`–`KPI-012` are **proposed evaluation definitions**, not instrumented achievements.
- All current KPI targets are **synthetic scenario targets, proposed criteria, or target-to-be-defined placeholders** — not real benchmarks and not evidence of real-world effectiveness (`CN-03`, `CN-09`).
- **No real MIZAN performance results exist.** No implementation or evaluation has occurred, and no measured baseline exists.
- `BG-NNN` and `KPI-NNN` remain provisional document-local labels under unresolved `OQ-026`, not approved project-wide identifier conventions.

### 10.2 Business Goals (`BG-001`–`BG-006`)

| Goal ID | Exact Goal Name | Product Success Contribution | Related KPIs |
| :--- | :--- | :--- | :--- |
| `BG-001` | End-to-End Financial Visibility Across Four Workflow Stages | Enable explicit stage-level processing outcomes and boundary-level reconciliation dispositions across all in-scope stages and boundaries, including `1:N`/`N:1` relationships and order-to-capture differences. | `KPI-001`, `KPI-002`, `KPI-003`, `KPI-008` |
| `BG-002` | Reliable and Explainable Reconciliation Outcomes | Support rule-governed, traceable outcomes under Conservative Matching; distinguish confirmed matches from unexplained differences; preserve ambiguous candidates unconfirmed. | `KPI-002`, `KPI-004`, `KPI-008`, `KPI-009`, `KPI-010`, `KPI-011`, `KPI-012` |
| `BG-003` | Reduced Manual Investigation Effort | Support investigation with traceable evidence and repeatable runs so effort focuses on genuine exceptions — without claiming real-world time savings. | `KPI-005`, `KPI-006`, `KPI-007`, `KPI-012` |
| `BG-004` | Distinguish Genuine Discrepancies from Timing, Batching, and Data Differences | Separate timing lags, period cutoffs, netting, split/grouped deposits, data/export defects, and ambiguous candidates from unexplained discrepancies where evidence and declared rules allow. | `KPI-003`, `KPI-004`, `KPI-006`, `KPI-007`, `KPI-008`, `KPI-009` |
| `BG-005` | Traceable Evidence and Explainable Investigation History | Preserve source-grounded evidence packets, rule/run context, and stable reprocessing comparison so outcomes and unresolved cases can be reviewed and explained later. | `KPI-011`, `KPI-012` |
| `BG-006` | Controlled Human Investigation and Source Financial Integrity | Keep unresolved cases transparent for human review and ensure no MIZAN workflow mutates source records or makes financial adjustments. | `KPI-011` plus structural acceptance checks; formal approval ownership remains open |

### 10.3 KPI Reference (`KPI-001`–`KPI-012`)

The table below references the existing KPI definitions without replacing or changing them. Exact formulas, measurement rules, and target classifications remain in [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md).

| KPI ID | Exact KPI Name | Category | Supports Goal(s) | Current Target Classification in Source |
| :--- | :--- | :--- | :--- | :--- |
| `KPI-001` | End-to-End Reconciliation Coverage | Business Outcome | `BG-001` | `Proposed Scenario Target` |
| `KPI-002` | Confirmed Match Rate | Business Outcome | `BG-001`, `BG-002` | `Target To Be Defined` |
| `KPI-003` | Settlement-to-Bank Reconciliation Coverage | Business Outcome | `BG-001`, `BG-004` | `Target To Be Defined` |
| `KPI-004` | Unexplained Financial Variance | Business Outcome | `BG-002`, `BG-004` | `Baseline Required` |
| `KPI-005` | Exception Investigation Time | Operational Efficiency | `BG-003` | `Baseline Required` |
| `KPI-006` | Source Data Validation Failure Rate | Data Quality | `BG-003`, `BG-004` | `Target To Be Defined` |
| `KPI-007` | Data Completeness Evidence & Formal Sign-Off Coverage | Data Quality | `BG-003`, `BG-004` | `Qualitative Acceptance Criterion` |
| `KPI-008` | Unmatched Record Rate | Reconciliation Quality & Safety | `BG-001`, `BG-002`, `BG-004` | `Target To Be Defined` |
| `KPI-009` | Ambiguous Candidate Rate | Reconciliation Quality & Safety | `BG-002`, `BG-004` | `Target To Be Defined` |
| `KPI-010` | Duplicate Capture Detection Coverage | Reconciliation Quality & Safety | `BG-002` | `Proposed Scenario Target` |
| `KPI-011` | Evidence Packet Completeness Rate | Reconciliation Quality & Safety | `BG-002`, `BG-005`, `BG-006` | `Qualitative Acceptance Criterion` |
| `KPI-012` | Reprocessing Consistency Rate | Reconciliation Quality & Safety | `BG-002`, `BG-003`, `BG-005` | `Proposed Scenario Target` |

### 10.4 Evaluation Guardrails Preserved

Product success must be read with the existing measurement integrity rules:

- Never count an ambiguous candidate as a confirmed match; a high match rate alone is never success.
- Never treat an unmatched record as financial loss without evidence.
- Never invent undocumented fees, refunds, adjustments, or loss amounts to explain a variance.
- Keep packet completeness separate from evidence sufficiency, coverage separate from correctness, and reprocessing consistency separate from correctness.
- Distinguish technical validation failures from financial exception outcomes and keep formal completeness sign-off blocked by `OQ-021`.
- Report any synthetic evaluation as synthetic-scenario behavior only, never as real Northstar Commerce performance or real-world savings.
- No product claims may assert fraud prevention, guaranteed correctness, or measured performance before implementation and evaluation exist.

---

## 11. Current Product Context

The following established context is preserved without change. It bounds the current product definition and does not extend scope.

| Context Area | Current Direction / Fact | Source References | Product Implication |
| :--- | :--- | :--- | :--- |
| **Primary business user** | **Finance Operations** | `PD-03`, `ASM-010` | Product outputs and evidence are primarily for Finance Operations' review and initial exception investigation. Formal approval authorities are not invented. |
| **Secondary technical user** | **Data Team** (Data Engineers and Data Teams) | `PD-04`, `ASM-011` | Product supports technical input preparation, validation, local runs, and technical troubleshooting, kept distinct from financial review. |
| **Baseline workflow** | **Orders → Payments → Gateway Settlements → Bank Transactions** | `PD-05`, `BR-001` | Four stages and three adjacent reconciliation boundaries define the current comparison scope. No additional stages are added. |
| **Initial payment channel** | **Online Card Payments through a Payment Gateway** only | `PD-07`, `CN-01` | Cash on Delivery (COD) and Direct Bank Transfers are deferred and out of current scope (`OQ-008`). |
| **Currency scope** | **Egyptian Pounds (`EGP`) only** | `PD-06`, `CN-02` | Amounts and comparisons are in `EGP`; multi-currency/FX is deferred and out of current scope (`OQ-009`). |
| **Initial data source** | **Synthetic Financial Data**; scenario source exports are represented as **Synthetic CSV files** | `PD-08`, `ASM-002`, `ASM-013` | All inputs and evaluation are synthetic; no real customer or company financial data is used. |
| **Deployment direction** | **Local Developer Tool** | `PD-09`, `CN-04` | No production deployment, external system integration, or enterprise-scale guarantee is in current scope. |
| **Matching philosophy** | **Conservative Matching** | `PD-10`, `CN-07` | Prefer unresolved/ambiguous results over unsupported confirmed matches; exact rules, tolerances, and ambiguity criteria remain unresolved (`OQ-004`, `OQ-022`, `OQ-023`). |
| **Source integrity** | **Read-only source financial records** | `PD-11`, `CN-05`, `CN-06`, `BR-020` | MIZAN must never modify source records, issue refunds, post journal entries, or make financial adjustments. |
| **Case study context** | Fictional **Northstar Commerce** Egyptian B2C e-commerce company | `PD-02`, `ASM-002` | Scenario problems, scale, and data are designed case-study material, not verified real-world facts. |
| **Current project phase** | **`Product Definition`** for this product documentation stage | `PD-01`, `CN-11` | Business/domain baseline precedes technical design or code. Earlier source registers record `Documentation and Discovery Phase`; those records are not modified here. |
| **Interaction model / interface** | **Not decided** | `OQ-006` | No CLI use, web dashboard, UI screen, API endpoint, or interaction workflow is assumed or specified in this document. |

---

## 12. Assumptions and Open Questions

### 12.1 Product-Relevant Inherited Assumptions and Constraints

The authoritative registers remain in [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md). The entries below are preserved for product context without renumbering or changing meaning.

#### Assumptions (`ASM-001`–`ASM-015`)

| ID | Preserved Assumption Meaning | Product Relevance |
| :--- | :--- | :--- |
| `ASM-001` | The nine existing directories under `docs/` are the complete top-level documentation taxonomy intended by the Project Owner; unconfirmed. | Governs placement of this document in `docs/03-product/`. |
| `ASM-002` | Reconciliation gaps and discrepancies in the fictional Northstar Commerce scenario are designed scenario cases, not verified real-world incidents. | All `BP-001`–`BP-017`, goals, KPIs, and product value are scenario-based, not empirical claims. |
| `ASM-003` | **Superseded / promoted to `PD-06`** — original assumption that the initial currency is `EGP` only. | Retained ID history only; `PD-06` governs currency scope. |
| `ASM-004` | Northstar Commerce sells standard physical consumer retail goods directly through digital storefronts; B2B, POS, and marketplace payouts excluded. | Defines the baseline commercial context; product does not add marketplace or B2B flows. |
| `ASM-005` | Illustrative operating scale is hundreds to low thousands of orders per day at moderate `EGP` basket values; not empirical data or ROI evidence. | Scenario scale only; product makes no performance or economic-superiority claim. |
| `ASM-006` | Deferred future payment channels (COD and Direct Bank Transfers) have fundamentally different financial lifecycles, intermediaries, and timing rules. | Future channels cannot be assumed to fit the baseline reconciliation model; currently out of scope. |
| `ASM-007` | Baseline order and payment flow spans order creation through delivery, including declines, cancellations, retries, and capture timing variations. | Product behavior must account for non-linear payment lifecycles and attempts without treating them as captures. |
| `ASM-008` | Synthetic payment gateway data contains separate records or explicit statuses for Payment Attempt, Authorization, Capture, and Refund events. | Enables the product to preserve intermediate payment distinctions instead of a single "paid" flag. |
| `ASM-009` | Payment gateways aggregate eligible captures, refunds, fees, and adjustments into periodic net `EGP` settlement batches posted after clearing lag. | Explains settlement batching (`N:1`), gross-to-net variance, and settlement-to-bank timing gaps. |
| `ASM-010` | Finance Operations performs human reconciliation review and initial exception investigation without assumed formal approval authority. | Defines primary user investigation role; formal approval and closure authorities remain open. |
| `ASM-011` | The Data Team owns technical input preparation, validation, local run execution, and pipeline troubleshooting, separate from Finance Operations' business decisions. | Defines secondary technical user role and separation from financial judgment. |
| `ASM-012` | The Delivery Provider participates only in physical delivery and delivery status reporting; no cash collection or settlement duties. | Physical delivery remains distinct from financial settlement; COD is deferred. |
| `ASM-013` | The OMS, Payment Gateway, and Bank are independent source systems; Settlement Reports are produced by the gateway, not a separate independent system; IDs/timestamps may differ and no universal cross-system identifier is guaranteed. | Core basis for traceability requirements, Conservative Matching, and the no-universal-ID assumption. |
| `ASM-014` | Finance Operations reviews financial consistency across the three adjacent comparisons using traceable evidence, without requiring strict chronological execution order. | Product supports stage-by-stage accountability without forcing a particular review order. |
| `ASM-015` | Hypothetical scenario premise: manual spreadsheet or basic two-file CSV comparisons lack persistent cross-stage lineage, multi-stage `1:N`/`N:1` evidence tracking, and repeatable run history; not a claim about real companies or tools. | Explains the designed scenario rationale for a dedicated reconciliation and investigation product; not an empirical critique of real tools. |

#### Constraints (`CN-01`–`CN-11`)

- **Scope and data constraints:** `CN-01` (Online Card Payments only; COD/Direct Bank Transfers excluded), `CN-02` (`EGP` only), `CN-03` (synthetic-data-only evaluation; no real-world proof), `CN-04` (Local Developer Tool only), `CN-11` (current phase boundary before architecture/code).
- **Safety and integrity constraints:** `CN-05` (no automatic source-system modification), `CN-06` (no refunds, journal entries, or financial adjustments), `CN-07` (Conservative Matching and human review for ambiguous cases), `CN-08` (no unsupported vendor-specific assumptions or invented fee/settlement parameters), `CN-09` (no claims of real-world operational performance, benchmarks, ROI, or fraud prevention).
- **Governance constraints:** `CN-10` (Project Owner-only approval; no silent changes or identifier reuse).

### 12.2 Open Questions Preserved (All Unresolved)

All existing Open Questions remain **unresolved**. The table below preserves their IDs and meanings and explains affected product decisions without resolving them or inventing answers.

| Open Question ID | Preserved Question Meaning | Affected Product Decision / Boundary |
| :--- | :--- | :--- |
| `OQ-001` | Should definitions and matching rules in `02-domain/` receive a dedicated traceability identifier prefix (for example `DR-NNN`) between `BR-NNN` and `PR-NNN`, or be referenced by document section? | How future product requirements and traceability cite domain rules. No new domain prefix is introduced here. |
| `OQ-002` | Should empty domain subdirectories remain untracked in Git until their first documents are authored, or should repository tracking rules be specified later? | Documentation/repository governance only; no product behavior decision. |
| `OQ-003` | What specific fictional operational details (order capture, payment methods, gateway settlement cycles, bank statement structures) should define Northstar Commerce's initial workflow? | Exact scenario workflow details, source structures, and product scenario assumptions remain to be confirmed. |
| `OQ-004` | What exact business rules, tolerance boundaries (if any), and ambiguity criteria constitute **Conservative Matching**? | Core product matching behavior, candidate/ambiguity criteria, and outcome rules cannot be finalized or invented. |
| `OQ-005` | What synthetic dataset volume, schema shapes, and discrepancy patterns should be modeled for initial local development and verification? | Product validation/evaluation fixture design and local verification scope remain open. |
| `OQ-006` | **Finance Operations Interaction Model:** How will Finance Operations interact with MIZAN to review outputs and investigate exceptions? No CLI use and no web dashboard are assumed. | Product interface and investigation workflow remain undecided; no UI, CLI, dashboard, or API is chosen here. |
| `OQ-007` | **Scenario Problem Severity, Frequency & Impact:** What are the frequency, severity, financial impact, and operational consequences of reconciliation discrepancies in the Northstar Commerce scenario? | Product prioritization and impact framing cannot rest on invented severity, frequency, or loss values. |
| `OQ-008` | **Future-Scope Payment Channels:** Under what phase criteria and priorities should COD and Direct Bank Transfers be introduced after the baseline card scenario? | Deferred channels are excluded from current product scope; no future expansion commitment is made. |
| `OQ-009` | **Future-Scope Multi-Currency Support:** What triggers justify expanding beyond `EGP`-only? | Multi-currency/FX is excluded from current product scope; no future expansion commitment is made. |
| `OQ-010` | **Order Recognition Milestone:** At which lifecycle stage should an order be treated as commercially active and expected to have matching payment and settlement records? | Order eligibility for reconciliation and the expected comparison populations remain open. |
| `OQ-011` | **Number of Gateways and Bank Accounts:** Single or multiple payment gateways and corporate `EGP` bank accounts? | Source scope, account mapping, batching complexity, and scenario design for the product remain open. |
| `OQ-012` | **Refunds and Adjustment Events:** Which reverse and adjustment events (cancellations, full/partial refunds, partial captures, chargebacks, dispute holds) are included in the initial scenario boundary? | Product capability scope for refunds, partial captures, and adjustments remains open; no event type is assumed in scope. |
| `OQ-013` | What explicit fictional scenario parameters should define discrepancy frequency, severity, and target KPIs without inventing real-world claims? | Success-target parameters and scenario design remain open; no thresholds are invented. |
| `OQ-014` | **Gateway Settlement Timing & Fee Parameters:** What illustrative cutoff cadence, payout delay range, and fee/adjustment structure should be designed without inventing vendor claims? | Expected settlement behavior and gross-to-net explanation rules cannot be fixed; no vendor assumptions are made. |
| `OQ-015` | **Order Source of Truth System:** Is the Order Management System the sole internal source for Orders, or is there also a separate accounting/ERP sales ledger? | Whether an additional comparison source belongs in product scope remains open. |
| `OQ-016` | **Discrepancy Resolution Approval:** Who approves a financial discrepancy resolution or decides that a discrepancy is acceptable for closure? | Product investigation/closure boundaries cannot invent an approval authority or workflow. |
| `OQ-017` | **Cross-Team Disagreement Ownership:** Who owns the final decision when Finance Operations and the Data Team disagree whether an issue is a technical data defect or a genuine financial anomaly? | Product escalation/routing behavior for disputed classification remains open. |
| `OQ-018` | **Source Financial Record Change Approval:** Who approves changes or adjustments to source financial records? | Any correction remains outside MIZAN under unresolved human governance; product does not assign approval authority. |
| `OQ-019` | **Delayed Payout Confirmation & Escalation:** Who confirms a delayed gateway payout and escalates unresolved settlement or deposit delays? | Product escalation ownership for aging captures and unposted payouts remains open. |
| `OQ-020` | **Refund and Chargeback Review Ownership:** Who owns review of refunds, partial refunds, and chargebacks across commercial operations and Finance Operations? | Refund/chargeback review workflow and ownership within product scope remain open. |
| `OQ-021` | **Data Completeness Sign-Off:** Who signs off on periodic data completeness before Finance Operations relies on a reconciliation run? | Formal completeness sign-off role/procedure cannot be defined; provisional completeness-check execution and recording are not the same as sign-off. |
| `OQ-022` | **Business-Approved Timing Tolerances & Delay Thresholds:** What tolerances and thresholds distinguish normal clearing/payout delays from delayed-settlement or delayed-bank-posting exceptions? | Timing classification and delay-breach product behavior remain open; no tolerance is invented. |
| `OQ-023` | **Period Cutoff & In-Flight Transaction Handling:** How should periodic exports align at cutoff boundaries so legitimate in-flight transactions are distinguished from missing records? | Period-edge product behavior, eligibility, and cross-period handling remain open. |
| `OQ-024` | **Order Confirmation vs. Payment Capture Sequence:** What is the exact sequence between Order Confirmation and Payment Capture in the baseline checkout flow? | Expected matching relationships and checkout-sequence assumptions remain open; distinct from `OQ-010`. |
| `OQ-025` | **Unresolved Exception Tracking & Evidence Retention Scope:** What business-level investigation status and notes should Finance Operations retain alongside MIZAN outputs across runs? | Product investigation-tracking scope and retention remain open; no mandatory status lifecycle or note model is invented. |
| `OQ-026` | **Official Identifier Convention for Business Goals and KPIs:** Which identifier prefixes and register format should govern Business Goals and KPIs project-wide? | All `BG-NNN` and `KPI-NNN` references remain provisional document-local labels; no official convention is claimed. |
| `OQ-027` | **Register File Path Alignment:** `DOCUMENTATION_INDEX.md` lists `docs/01-business/assumptions-constraints-and-open-questions.md` as `Planned`, while the register exists at `docs/01-business/assumptions-and-constraints.md`; which path is authoritative, and should the index roadmap be updated at review? | Documentation navigation only; no product behavior effect. This document references the actual existing path. |

---

## 13. Source Documents

### 13.1 Business Sources Used

1. [company-profile.md](../01-business/company-profile.md) — fictional Northstar Commerce profile, `EGP` Online Card Payments baseline, case-study boundaries, operating actors, and scenario assumptions.
2. [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md) — operating model, order/payment/settlement/bank lifecycles, cardinalities, timestamps, and baseline business context.
3. [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md) — Finance Operations and Data Team roles, responsibilities, boundaries, and governance questions `OQ-016`–`OQ-021`.
4. [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md) — end-to-end four-stage workflow, record handoffs, investigation process, timing windows, and `OQ-022`–`OQ-024`.
5. [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md) — `BP-001`–`BP-017`, designed scenario problems, manual-approach limitations, and why a dedicated reconciliation product is needed.
6. [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md) — `BG-001`–`BG-006`, `KPI-001`–`KPI-012`, measurement integrity rules, synthetic evaluation strategy, and `OQ-026`.
7. [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) — `PD-01`–`PD-13`, `ASM-001`–`ASM-015`, `CN-01`–`CN-11`, and `OQ-001`–`OQ-027`.
8. [business-requirements.md](../01-business/business-requirements.md) — `BR-001`–`BR-023`, acceptance criteria, traceability, source conflicts, and Open Question dependencies.

### 13.2 Domain Sources Used

1. [domain-glossary.md](../02-domain/domain-glossary.md) — shared terminology for financial, settlement, banking, and reconciliation concepts.
2. [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) — conceptual four-stage/three-boundary model, domain entities, dispositions, evidence, investigation, invariants, and cardinalities.
3. [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) — Conservative Matching philosophy, evidence requirements, decision outcomes, relationship handling, difficult scenarios, and guardrails.
4. [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) — discrepancy/exception distinctions, conceptual classification dimensions, proposed categories, evidence/investigation requirements, and guardrails.

### 13.3 Governance Sources and Preserved Source Notes

- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) — epistemic classifications, status lifecycle, traceability conventions, change management, and Project Owner approval authority.
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) (`Approved`) — project baseline and documentation roadmap.

The following source notes are preserved for Project Owner review and are **not** resolved or modified by this document:

1. **Metadata status headers:** Several Business source documents show `Draft` / `Pending Review` in their on-disk metadata headers, while later project references record Project Owner approval in project history. They were used as baseline sources without modifying their headers. The Domain documents also preserve draft/proposed status notes and unresolved conflicts in their own text. This inconsistency is flagged for Project Owner review.
2. **Settlement-to-bank cardinality wording:** [company-profile.md](../01-business/company-profile.md) §5.4 summarizes Online Card Payments settlement-to-bank cardinality as `1:1 or N:1`, omitting split `1:N`. The detailed statements in the operating-model and current-state workflow documents, `BR-010`, and `BR-023` include `1:1`, `1:N` (split), and `N:1` (grouped). This document follows the detailed statements reflected in `BR-010`/`BR-023`, while preserving the summary-table conflict for Project Owner review.
3. **Register path alignment (`OQ-027`):** `DOCUMENTATION_INDEX.md` lists `docs/01-business/assumptions-constraints-and-open-questions.md`, while the actual register is `docs/01-business/assumptions-and-constraints.md`. This document references the actual existing path and does not rename or reconcile either path.
4. **Provisional goal/KPI labels (`OQ-026`):** All `BG-001`–`BG-006` and `KPI-001`–`KPI-012` labels remain provisional document-local labels under unresolved `OQ-026`; they are used here for traceability only and are not declared project-wide conventions.
5. **Domain identifier convention (`OQ-001`):** No new domain identifier prefix has been introduced; domain documents are referenced by section where relevant.
6. **Project phase wording:** Earlier business registers record `Documentation and Discovery Phase` (`PD-01`, `CN-11`), while this Product document records the current project phase as `Product Definition` to reflect this product-definition documentation stage. Both the phase boundary (business/domain foundation before technical design or code) and the existing source records remain intact.
7. **No empirical baseline or results:** No real company baseline, performance results, vendor fee/cutoff rules, approval authority, or real-world benefit exists. All targets are synthetic scenario targets or undefined criteria, and all Open Questions remain unresolved.

---

## 14. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final Product refinement: removed `OQ-025` from Principle 7 related references, keeping `OQ-023` for period-edge coverage and preserving the separation from investigation-status and note retention. No identifiers or decisions changed. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Clarified §5.1 as designed scenario assumptions (`ASM-002`, `ASM-013`) rather than verified facts, and corrected Value 7 so `OQ-023` (period cutoff and in-flight handling) and `OQ-025` (investigation status and evidence retention) are not described as a run-identity question. No identifiers, KPIs, or decisions changed. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/03-product/product-vision-and-principles.md` as the first Product Documentation document, translating the approved Business and Domain foundation into MIZAN product identity, vision, problem statement, target users, intended value, ten Product Principles, boundaries and positioning, success direction anchored in existing `BG-001`–`BG-006`/`KPI-001`–`KPI-012`, current product context, preserved unresolved Open Questions `OQ-001`–`OQ-027`, and source notes. No new identifiers, KPIs, requirements, or resolutions were introduced, and no other files were modified. |
