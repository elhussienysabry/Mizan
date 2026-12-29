# MIZAN — Product Requirements

## 1. Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Product Requirements |
| **Document Path** | `docs/03-product/product-requirements.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Current Project Phase** | **`Product Definition`** |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Last Updated** | `2026-12-29` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Preceding Product Documents** | [product-vision-and-principles.md](product-vision-and-principles.md); [user-personas-and-journeys.md](user-personas-and-journeys.md); [product-scope-and-mvp.md](product-scope-and-mvp.md) — all `Draft / Pending Review` |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, interface, deployment, or measured result exists. This document defines **product behavior and observable expectations**, not an implementation plan or a test plan.

---

## 2. Purpose and Scope

### 2.1 Purpose

This is the fourth and final Product Documentation document. It answers, for each defined product behavior:

- What must MIZAN do?
- Under which conditions?
- What observable result must it produce?
- Which user and business need does it serve?
- What evidence can demonstrate satisfaction?
- Which unresolved Open Questions constrain final behavior?

### 2.2 In Scope

- Requirement writing principles and identifier conventions.
- 70 product requirements (`PR-001`–`PR-070`) in eight capability areas.
- Priority (`P0`, `P1`, `Deferred`) and maturity (`Defined now`, `Provisional evaluation`, `Blocked by OQ`) as separate dimensions.
- Product-level non-functional expectations supported by existing sources.
- Explicit non-goals from the approved MVP exclusions.
- An Open Question dependency register covering `OQ-001`–`OQ-027`.
- Six traceability views: `BP → BR → PR`, `BR → PR`, `UN → PR`, `CAP → PR`, `PR → KPI`, `PR → OQ`.
- Preserved assumptions and source conflicts.

### 2.3 Out of Scope

- `[Out of Scope]` Implementation design: database schemas, modules, APIs, UI screens, CLI commands, execution architecture, algorithms, scores, thresholds, or tolerances.
- `[Out of Scope]` Test cases, test scripts, or test-data design (`OQ-005`).
- `[Out of Scope]` Architecture or Technical Design documents.
- `[Out of Scope]` New business rules, source fields, vendor behavior, or metrics.
- `[Out of Scope]` Resolving, closing, renumbering, or reclassifying any Open Question.
- `[Out of Scope]` Redefining any `BP`, `BR`, `BG`, `KPI`, `UN`, or `CAP` entry.
- `[Out of Scope]` Requirements for excluded capabilities (§7).
- `[Out of Scope]` Claims that any requirement is implemented.

---

## 3. Requirement Writing Principles

1. **One behavior.** Each requirement describes one coherent, observable product behavior.
2. **Clear language.** Wording is unambiguous and uses the glossary's terms.
3. **Testable.** Each requirement has observable acceptance criteria.
4. **Named actor.** Each requirement names its primary user: Finance Operations, Data Team, or Both.
5. **Business origin.** Each requirement cites its originating `BR` identifier.
6. **Need link.** Each requirement cites relevant `UN` identifiers.
7. **Dependencies.** Each requirement names its dependencies and Open Questions.
8. **Priority and maturity.** Priority and maturity are stated separately (§4).
9. **No implementation.** Requirements do not prescribe design or technology.
10. **No implied approval.** Assumptions are not written as approved rules.

### 3.1 Requirement Keywords

| Keyword | Meaning |
| :--- | :--- |
| **MUST** | Essential behavior required within the stated scope. |
| **SHOULD** | Important behavior that may be staged or depends on an unresolved decision. |
| **MAY** | Optional capability, not required for MVP acceptance. |

**Rule:** `MUST` is never used where the underlying behavior is blocked by an unresolved Open Question. Such behavior is stated as `SHOULD` and marked `Blocked by OQ`.

---

## 4. Requirement Identifier and Priority Conventions

### 4.1 Identifier Convention

- Product Requirements use `PR-001`, `PR-002`, and so on. IDs are unique and sequential.
- `PR-NNN` is a **provisional identifier family, local to this document**, until an official identifier convention is approved by the Project Owner.
- No existing `BR`, `BP`, `BG`, `KPI`, `UN`, `CAP`, `PD`, `ASM`, `CN`, or `OQ` identifier is reused or renumbered.
- No global requirement identifier convention is assumed approved. `OQ-001` concerns a domain-rule traceability prefix; it is not a PR convention.

### 4.2 Priority Model (from `product-scope-and-mvp.md`)

| Priority | Meaning |
| :--- | :--- |
| **P0** | Essential for MVP. |
| **P1** | Important but may be staged. |
| **Deferred** | Not required in the initial MVP. |

### 4.3 Maturity Classification

| Maturity | Meaning |
| :--- | :--- |
| **Defined now** | Supported by an existing approved decision, requirement, or constraint; behavior can be specified without an unresolved rule. |
| **Provisional evaluation** | Can be demonstrated only with explicitly declared synthetic fixtures and provisional rules; results are labeled synthetic. |
| **Blocked by OQ** | Final business behavior cannot be defined until the Project Owner resolves the linked Open Question. |

Priority and maturity are separate. A requirement may be `P0` and still have part of its behavior blocked (for example `PR-020`). Where a requirement is partially blocked, the blocked part is stated in the requirement and its criteria.

### 4.4 Reading the Requirement Tables

Each area uses one table with these fields: **ID**, **Requirement** (title plus statement), **Priority**, **Maturity**, **Actor**, **BR**, **UN**, **CAP**, **Dependencies**, **Acceptance Criteria**. Acceptance criteria use Given / When / Then where it improves clarity.

---

## 5. Product Requirements

### A. Input Management and Data Validation

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-001` | **Accept and categorize synthetic CSV inputs — MUST.** MIZAN MUST accept CSV input files for the four source categories (`Orders`, `Payments`, `Gateway Settlements`, `Bank Transactions`) and record the source category and file reference of each input. | P0 | Provisional evaluation | Data Team | `BR-001`, `BR-015` | `UN-011` | `CAP-001` | `PD-08`, `CN-03`, `OQ-005` | Given four synthetic CSV inputs, When a run loads them, Then each input has a recorded source category and file reference, and no input is silently skipped. |
| `PR-002` | **File-level structural validation — MUST.** MIZAN MUST validate each input file for readability, integrity, and the expected structure, and record the result per file with a reason when validation fails. | P0 | Provisional evaluation | Data Team | `BR-015` | `UN-011` | `CAP-002` | `OQ-005` | Given a readable and an unreadable file, When validation runs, Then each file gets an explicit pass or fail result with a reason, and the run does not treat a failed file as an empty valid file. |
| `PR-003` | **Record-level validation — MUST.** MIZAN MUST validate each parsable record for required fields, valid `EGP` amount format, and parseable timestamps, and MUST report each failure at record level with a reason. | P0 | Provisional evaluation | Data Team | `BR-015` | `UN-011` | `CAP-003` | `OQ-003`, `OQ-005` | Given a record with a missing required field, an invalid amount, or an unparseable timestamp, When validation runs, Then the failure is recorded against that record with a reason and the original value is preserved. |
| `PR-004` | **Explicit handling of defective inputs — MUST.** MIZAN MUST surface malformed, incomplete, duplicate-row, or inconsistent input records as technical conditions, MUST NOT delete them, and MUST NOT report them as financial discrepancies. | P0 | Provisional evaluation | Data Team | `BR-015`, `BR-021` | `UN-010`, `UN-011` | `CAP-005` | `OQ-005`, `OQ-017` | Given a file with invalid or repeated rows, When validation runs, Then each condition is reported as technical with its source location, the original rows remain intact, and no boundary disposition is created from the condition alone. |
| `PR-005` | **Preserve original source values and references — MUST.** MIZAN MUST keep original source field values and the file/snapshot reference for every retained record. | P0 | Defined now | Both | `BR-002`, `BR-020` | `UN-002`, `UN-015` | `CAP-006` | `PD-11`, `CN-05` | Given a run processes source records, When the run completes, Then every retained record still holds its original values and its file/snapshot reference, and no value is repaired or substituted. |
| `PR-006` | **Read-only source integrity — MUST.** MIZAN MUST never modify, overwrite, or delete a source record, issue a refund, post a journal entry, or make a financial adjustment. | P0 | Defined now | Both | `BR-020` | `UN-015` | `CAP-006`, `CAP-031` | `PD-11`, `CN-05`, `CN-06`, `OQ-018` | Given any run or reprocessing action, When it completes, Then the original source records remain unchanged, their values are not altered, and no refund, journal entry, or adjustment action exists in the product. |
| `PR-007` | **Completeness evidence and result recording — MUST.** MIZAN MUST record, for each input set, what coverage was checked and what was observed, and MUST NOT claim formal completeness sign-off. | P0 | Provisional evaluation | Data Team | `BR-016` | `UN-012` | `CAP-004` | `OQ-021`, `OQ-023` | Given an input set, When a run starts, Then completeness evidence is recorded with its categories and period, and no output states that data completeness is formally approved. |

### B. Canonical Financial Data Representation

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-008` | **Order representation — MUST.** MIZAN MUST represent order records with the identifiers, amounts, status, and timestamps supplied by the source, and MUST mark absent fields as unavailable rather than inventing them. | P0 | Provisional evaluation | Finance Operations | `BR-001`, `BR-002` | `UN-002` | `CAP-007` | `OQ-003`, `OQ-010`, `OQ-015`, `OQ-024` | Given an order export, When records are represented, Then each order keeps its supplied identifiers, amounts, status, and timestamps, and a missing field is marked unavailable. |
| `PR-009` | **Payment event representation — MUST.** MIZAN MUST represent payment attempts, authorizations, and captures as distinct events, and MUST NOT treat an authorization as a capture. | P0 | Provisional evaluation | Finance Operations | `BR-003` | `UN-002`, `UN-003` | `CAP-008` | `OQ-003`, `OQ-012`, `ASM-008` | Given an authorization record with no capture, When it is represented, Then it is held as an authorization, counts as no captured payment, and any unmatched order outcome reflects that distinction. |
| `PR-010` | **Multiple and partial captures — MUST.** MIZAN MUST retain multiple capture records for one order and MUST represent partial captures where the declared scenario includes them, without reducing them to one value. | P0 | Provisional evaluation | Finance Operations | `BR-005`, `BR-023` | `UN-006` | `CAP-008`, `CAP-021` | `OQ-012` | Given an order with more than one capture record, When represented, Then every capture is retained with its amount and timestamp, and the order-to-capture comparison uses all linked captures. |
| `PR-011` | **Refund record representation — MUST.** MIZAN MUST represent refund records present in the source exports, including settlement deductions, and MUST NOT infer a refund that the source does not contain. | P0 | Provisional evaluation | Finance Operations | `BR-002`, `BR-007` | `UN-002` | `CAP-009` | `OQ-012` | Given a refund record and a settlement deduction, When represented, Then both retain their source identifiers and amounts, and no refund record is created from an unexplained deduction. |
| `PR-012` | **Settlement batch and net payout representation — MUST.** MIZAN MUST represent each settlement batch using the fields available in the source (such as batch identifier, settlement date, gross total, net payout, and any available line-level detail) and MUST explicitly mark any field absent from the source as unavailable. | P0 | Provisional evaluation | Finance Operations | `BR-006`, `BR-008` | `UN-001` | `CAP-010` | `OQ-003`, `OQ-011`, `OQ-014` | Given a settlement export, When represented, Then each supplied field is preserved, every absent field is explicitly marked unavailable, and missing line detail is not invented. |
| `PR-013` | **Settlement details and documented components — MUST.** MIZAN MUST represent the settlement details and documented components present in the source report as variance-explanation evidence, and MUST NOT create a component that is not documented. | P0 | Provisional evaluation | Finance Operations | `BR-007`, `BR-008` | `UN-006` | `CAP-010`, `CAP-023` | `OQ-012`, `OQ-014`, `CN-08` | Given a settlement report with a documented fee line, When represented, Then the fee is held as a documented component with its source evidence, and no other fee is generated. |
| `PR-014` | **Bank transaction representation — MUST.** MIZAN MUST represent bank credits with the amount, posting date, and reference narrative supplied by the source, and MUST mark a missing or truncated narrative as unavailable. | P0 | Provisional evaluation | Finance Operations | `BR-009` | `UN-002` | `CAP-011` | `OQ-003`, `OQ-011`, `ASM-013` | Given a bank statement credit with a generic narrative, When represented, Then the credit keeps its supplied values and its narrative is recorded as supplied, including when incomplete. |
| `PR-015` | **Source identifiers and references — MUST.** MIZAN MUST retain source identifiers and references where available on each canonical record, and MUST NOT assume a universal cross-source identifier. | P0 | Defined now | Both | `BR-002` | `UN-002` | `CAP-012`, `CAP-026` | `ASM-013` | Given records from two sources that share no common key, When represented, Then each keeps its own identifiers and the missing shared reference is explicit. |
| `PR-016` | **Comparison Units, Match Groups, and provenance — MUST.** MIZAN MUST represent comparison units per declared boundary and match groups with their composition and source provenance, and MUST NOT compare raw record counts as if they were units. | P0 | Provisional evaluation | Both | `BR-001`, `BR-002`, `BR-023` | `UN-001`, `UN-002` | `CAP-012` | `OQ-004` | Given a `1:N` relationship, When represented, Then one comparison unit holds its composition and provenance, and raw row counts are not reported as unit counts. |

### C. Reconciliation Processing

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-017` | **Orders ↔ Payments boundary evaluation — MUST.** MIZAN MUST evaluate eligible comparison units at the Orders ↔ Payments boundary and MUST produce an explicit outcome per unit. | P0 | Provisional evaluation | Finance Operations | `BR-001`, `BR-003` | `UN-001` | `CAP-013` | `OQ-010`, `OQ-024` | Given eligible orders and payment events, When the boundary is evaluated, Then each eligible unit has one recorded outcome and units with undetermined eligibility are marked as such. |
| `PR-018` | **Payments ↔ Gateway Settlements boundary evaluation — MUST.** MIZAN MUST evaluate eligible comparison units at the Payments ↔ Gateway Settlements boundary and MUST produce an explicit outcome per unit. | P0 | Provisional evaluation | Finance Operations | `BR-001`, `BR-006` | `UN-001` | `CAP-014` | `OQ-011`, `OQ-014` | Given captures and settlement evidence, When the boundary is evaluated, Then each eligible unit has one recorded outcome with its evidence. |
| `PR-019` | **Gateway Settlements ↔ Bank Transactions boundary evaluation — MUST.** MIZAN MUST evaluate eligible comparison units at the Gateway Settlements ↔ Bank Transactions boundary and MUST produce an explicit outcome per unit. | P0 | Provisional evaluation | Finance Operations | `BR-001`, `BR-009` | `UN-001` | `CAP-015` | `OQ-011` | Given settlement payouts and bank credits, When the boundary is evaluated, Then each eligible unit has one recorded outcome with its evidence. |
| `PR-020` | **Eligibility and population boundary — SHOULD.** MIZAN SHOULD apply the approved eligibility rule for each boundary when one exists; until then, it SHOULD apply a declared provisional rule and SHOULD label the eligibility basis as provisional. | P0 | Blocked by OQ | Finance Operations | `BR-001` | `UN-001` | `CAP-013` | `OQ-010`, `OQ-015`, `OQ-024` | Given no approved eligibility rule, When the boundary is evaluated, Then the declared provisional rule is recorded with the run and the outcomes are labeled provisional. |
| `PR-021` | **One boundary disposition per eligible unit — MUST.** MIZAN MUST assign exactly one boundary disposition to each eligible comparison unit: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`. | P0 | Defined now | Finance Operations | `BR-001`, `BR-014` | `UN-001`, `UN-003` | `CAP-012`, `CAP-019` | `PD-10`, `CN-07` | Given any eligible comparison unit, When the boundary is evaluated, Then exactly one of the three dispositions is recorded, with no fourth disposition and no mixed stage outcome. |
| `PR-022` | **Evidence-based relationship evaluation — MUST.** MIZAN MUST evaluate a relationship only against the declared matching rules and the evidence available for that comparison unit. | P0 | Provisional evaluation | Finance Operations | `BR-013`, `BR-017` | `UN-004` | `CAP-016` | `OQ-004` | Given a candidate relationship, When evaluated, Then the supporting evidence, missing evidence, and rule version are recorded with the decision. |
| `PR-023` | **Relationship preservation (`1:1`, `1:N`, `N:1`) — MUST.** MIZAN MUST preserve supported `1:1`, `1:N`, and `N:1` compositions and MUST NOT force a one-to-one pairing. | P0 | Provisional evaluation | Finance Operations | `BR-010`, `BR-023` | `UN-002` | `CAP-017` | `OQ-004`, `OQ-011` | Given one payout matched by several bank credits, When supported by evidence, Then the unit is recorded as `1:N` and neither side is forced into pairs. |
| `PR-024` | **Payment attempts, captures, and duplicate conditions — MUST.** MIZAN MUST distinguish attempts from captures in the comparison and MUST surface a duplicate-capture review condition when more than one successful capture relates to one order. | P0 | Provisional evaluation | Finance Operations | `BR-003`, `BR-004` | `UN-003`, `UN-010` | `CAP-020` | `OQ-012` | Given an order with declined attempts and two captures, When evaluated, Then attempts are not counted as captures and the two captures raise a review condition without being called fraud, error, or refundable. |
| `PR-025` | **Captured payment absent from expected settlement evidence — MUST.** MIZAN MUST record an explicit outcome when a capture is not found in the available settlement evidence and MUST NOT state that the capture is settled, lost, or missing from the gateway. | P0 | Provisional evaluation | Finance Operations | `BR-006`, `BR-014` | `UN-001` | `CAP-014` | `OQ-011`, `OQ-014` | Given a capture with no settlement line, When evaluated, Then the outcome is explicit with the available evidence and coverage, and no loss or gateway-error statement is produced. |
| `PR-026` | **Bank reference limitations — MUST.** MIZAN MUST treat a missing, truncated, or ambiguous bank reference as limited evidence and MUST NOT treat it as proof of no relationship or of loss, nor fabricate a reference. | P0 | Defined now | Finance Operations | `BR-009` | `UN-002` | `CAP-015`, `CAP-016` | `ASM-013` | Given a bank credit with a generic narrative, When evaluated, Then the reference limitation is recorded and the unit is not confirmed or rejected on the missing narrative alone. |
| `PR-027` | **Order-to-capture amount comparison — MUST.** MIZAN MUST compare the captured total for an order with the expected order amount, and MUST surface a difference without assuming error, loss, or undocumented adjustments. | P0 | Provisional evaluation | Finance Operations | `BR-005` | `UN-006` | `CAP-021` | `OQ-012` | Given an order whose captured total differs from its total, When compared, Then the difference and its both amounts are recorded and no cause is asserted. |
| `PR-028` | **Unmatched outcome recording — MUST.** MIZAN MUST record an unmatched outcome with a reason category or an explicit unresolved marker, and MUST NOT present it as loss, fraud, or a confirmed root cause. | P0 | Defined now | Finance Operations | `BR-014` | `UN-003`, `UN-009` | `CAP-019` | `OQ-016`, `OQ-004` | Given a unit with no supported counterpart and no ambiguity under declared criteria, When evaluated, Then it receives `Unmatched / Exception` with a reason or unresolved marker and stays open for review. |

### D. Conservative Matching

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-029` | **No amount/date-only confirmation — MUST.** MIZAN MUST NOT produce a `Confirmed Match` on equal or nearby amounts, nearby or equal dates, or a shared reference whose reliability is unverified alone. | P0 | Defined now | Finance Operations | `BR-013`, `BR-014` | `UN-004` | `CAP-016` | `PD-10`, `CN-07`, `OQ-004` | Given records with equal `EGP` amounts and dates but no supporting disambiguating evidence, When evaluated, Then no `Confirmed Match` is recorded and the missing evidence is listed. |
| `PR-030` | **Composite evidence evaluation — MUST.** MIZAN MUST evaluate available evidence together under the declared matching rule version, including financial meaning, record type, status, timing context, batch membership, and relationship composition where available. | P0 | Provisional evaluation | Finance Operations | `BR-013` | `UN-004` | `CAP-016` | `OQ-004` | Given a candidate with several evidence elements, When evaluated, Then each considered element, each missing element, and the rule version are recorded. |
| `PR-031` | **Multiple plausible candidates — MUST.** MIZAN MUST preserve a candidate set as `Ambiguous Candidate` when two or more plausible candidates remain under declared criteria and evidence cannot distinguish them, and MUST NOT select by first, nearest, highest-ranked, or any arbitrary rule. | P0 | Defined now | Finance Operations | `BR-013` | `UN-004` | `CAP-018` | `CN-07`, `OQ-004` | Given two orders with the same amount and one payment plausible for either, with no disambiguating evidence, When evaluated, Then the outcome is `Ambiguous Candidate` and both candidates are preserved. |
| `PR-032` | **Ambiguous candidate accounting — MUST.** MIZAN MUST NOT count an `Ambiguous Candidate` as a `Confirmed Match`; it MUST count only toward examined boundary coverage and MUST report it under ambiguity. | P0 | Defined now | Finance Operations | `BR-013` | `UN-004` | `CAP-018` | `BR-001` | Given an ambiguous candidate, When counts are reported, Then it appears in coverage and ambiguity counts and in no confirmed-match count. |
| `PR-033` | **Contradictory evidence — MUST.** MIZAN MUST preserve conflicting source evidence with both sides shown and MUST NOT confirm a relationship while an unresolved contradiction remains. | P0 | Defined now | Finance Operations | `BR-013`, `BR-022` | `UN-005`, `UN-009` | `CAP-016` | — | Given an order and a payment whose amounts or statuses conflict, When evaluated, Then both values are shown, the relationship is not confirmed, and the case stays unresolved. |
| `PR-034` | **Insufficient evidence — MUST.** MIZAN MUST state missing evidence explicitly when available evidence is insufficient to confirm a relationship and MUST NOT complete or fabricate it. | P0 | Defined now | Finance Operations | `BR-014`, `BR-017`, `BR-022` | `UN-008`, `UN-009` | `CAP-016`, `CAP-025` | `OQ-004` | Given a comparison unit missing a required evidence element, When evaluated, Then the missing element is marked and the outcome is not `Confirmed Match`. |
| `PR-035` | **Explainability of confirmed outcomes — MUST.** MIZAN MUST explain each `Confirmed Match` by its boundary, comparison unit, supporting evidence, missing evidence, and rule/configuration version. | P0 | Provisional evaluation | Finance Operations | `BR-017`, `BR-022` | `UN-005` | `CAP-027`, `CAP-030` | `OQ-004`, `OQ-006` | Given a confirmed match, When it is reviewed, Then the listed evidence and context are available and the match applies to the stated boundary only. |

### E. Discrepancy and Exception Management

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-036` | **Timing observation recording — MUST.** MIZAN MUST record a timing observation when relevant stage timestamps differ, using available source timestamps, and MUST NOT apply an unapproved tolerance or call it loss. | P0 | Defined now | Finance Operations | `BR-011`, `BR-012` | `UN-007` | `CAP-022` | `OQ-003` | Given a bank posting date after a settlement date, When evaluated, Then a timing observation with both timestamps is recorded and no breach or loss is stated. |
| `PR-037` | **Timing exception / delay breach classification — SHOULD.** MIZAN SHOULD classify a timing exception only under an established timing rule; before approval it SHOULD NOT classify any delay as a breach. | P1 | Blocked by OQ | Finance Operations | `BR-011` | `UN-007` | `CAP-022` | `OQ-022`, `OQ-023` | Given no approved timing tolerance, When a timing observation exists, Then no `Timing Exception / Delay Breach` label is produced. |
| `PR-038` | **Period cutoff and in-flight handling — SHOULD.** MIZAN SHOULD apply the approved cutoff and in-flight rule when one exists; until then it SHOULD record the period context and SHOULD NOT treat an in-flight transaction as a missing record. | P0 | Blocked by OQ | Finance Operations | `BR-012` | `UN-007` | `CAP-004`, `CAP-022` | `OQ-023` | Given an export period boundary, When a transaction falls at the edge, Then the period context is recorded and no missing-record conclusion is drawn before an approved rule exists. |
| `PR-039` | **Duplicate source rows versus duplicate financial events — MUST.** MIZAN MUST report repeated export rows as a technical condition and MUST keep them distinct from duplicate captures or duplicate payments. | P0 | Provisional evaluation | Data Team | `BR-015`, `BR-021` | `UN-010` | `CAP-020`, `CAP-024` | `OQ-005` | Given identical rows across overlapping extracts, When evaluated, Then they are reported as a technical duplication condition and no financial duplicate-capture conclusion is drawn. |
| `PR-040` | **Duplicate capture review condition — MUST.** MIZAN MUST surface more than one successful capture for one order as a review condition and MUST NOT assert it as duplicate payment error, fraud, or a refundable action. | P0 | Provisional evaluation | Finance Operations | `BR-004` | `UN-003` | `CAP-020` | `OQ-012` | Given two captures for one order, When evaluated, Then both captures and their evidence are shown as a review condition with no root cause asserted. |
| `PR-041` | **Amount difference conditions — MUST.** MIZAN MUST surface order-to-capture, gross-to-net, and expected-net-payout-to-bank-credit differences, showing the compared amounts and the evidence context. | P0 | Provisional evaluation | Finance Operations | `BR-005`, `BR-008`, `BR-010` | `UN-006` | `CAP-021` | `OQ-012`, `OQ-014` | Given a net payout that differs from its bank credit, When evaluated, Then the difference and both source amounts are recorded with the unit context. |
| `PR-042` | **Documented components versus unexplained residual — MUST.** MIZAN MUST evaluate documented settlement components against the gross-to-net difference, MUST keep each component separate from any residual, and MUST preserve an unexplained residual as visible and unexplained. | P0 | Provisional evaluation | Finance Operations | `BR-007`, `BR-008` | `UN-006` | `CAP-023` | `CN-08`, `OQ-012`, `OQ-014` | Given a documented fee that explains part of a difference, When evaluated, Then the fee is identified separately, the residual is shown separately, and no other component is invented to close the gap. |
| `PR-043` | **Unsupported settlement adjustment — MUST.** MIZAN MUST surface an adjustment-like amount without adequate documentation as an unresolved condition and MUST NOT treat it as a valid fee, error, or loss. | P0 | Provisional evaluation | Finance Operations | `BR-008`, `BR-022` | `UN-006` | `CAP-023` | `CN-08`, `OQ-012`, `OQ-014` | Given an undocumented deduction in a settlement batch, When evaluated, Then the amount is recorded as an unresolved condition with its evidence and no cause is stated. |
| `PR-044` | **Technical validation failure reporting — MUST.** MIZAN MUST report file-level and record-level validation failures with reason codes, separately from boundary dispositions. | P0 | Defined now | Data Team | `BR-015`, `BR-021` | `UN-010`, `UN-011` | `CAP-024` | `OQ-005` | Given failed validation, When results are reported, Then each failure appears in the validation results with a reason and in no boundary disposition count. |
| `PR-045` | **Processing exception reporting — MUST.** MIZAN MUST report an eligible record that is rejected or not processed as a stage-level outcome with a reason, separate from the boundary disposition of any comparison unit. | P0 | Defined now | Data Team | `BR-001`, `BR-015` | `UN-003`, `UN-011` | `CAP-024` | — | Given a rejected record, When results are reported, Then the rejection is a stage-level outcome and no `Unmatched / Exception` disposition is created from it alone. |
| `PR-046` | **Unresolved condition marking and conceptual distinctions — MUST.** MIZAN MUST mark conditions unresolved when evidence or authority is insufficient, MUST preserve the distinctions between discrepancy, exception, technical data-quality condition, symptom, potential cause, confirmed root cause, business impact, and investigation status, and MUST NOT assert a root cause, severity, or closure without evidence or authority. | P0 | Defined now | Finance Operations | `BR-014`, `BR-019`, `BR-022` | `UN-009` | `CAP-025` | `OQ-016` | Given an unresolved condition, When reported, Then it carries an unresolved marker, no root cause or severity is stated, and no closure or write-off action is produced. |

### F. Evidence and Investigation

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-047` | **Evidence packet per boundary outcome — MUST.** MIZAN MUST provide an evidence packet for each boundary outcome containing the boundary, comparison unit, source references, relevant amounts and timestamps, disposition, reason or unresolved marker, missing-evidence markers, and run/rule reference. | P0 | Provisional evaluation | Finance Operations | `BR-017` | `UN-005` | `CAP-027` | `OQ-006` | Given any boundary outcome, When its packet is reviewed, Then all required packet elements are present or explicitly marked unavailable. |
| `PR-048` | **Source record traceability — MUST.** MIZAN MUST link each outcome to the source records considered, using identifiers or references where available, and MUST NOT fabricate a link that the evidence does not support. | P0 | Defined now | Finance Operations | `BR-002` | `UN-002` | `CAP-026` | `ASM-013` | Given an outcome, When reviewed, Then each source record considered is reachable by its supplied reference and an unsupported link is marked unavailable. |
| `PR-049` | **Available versus missing evidence — MUST.** MIZAN MUST show which evidence exists and which evidence is missing, unavailable, or contradictory, with explicit markers, and MUST NOT present missing evidence as empty or clean. | P0 | Defined now | Both | `BR-017`, `BR-022` | `UN-005`, `UN-008` | `CAP-028` | — | Given an outcome with an unavailable source field, When reviewed, Then the field is marked unavailable and is distinguishable from a field whose value is empty. |
| `PR-050` | **Evidence sufficiency limitation — MUST.** MIZAN MUST state that evidence packet completeness does not prove evidence sufficiency and that a `Confirmed Match` applies only to the evaluated boundary and comparison unit. | P0 | Defined now | Finance Operations | `BR-017`, `BR-022` | `UN-008` | `CAP-027`, `CAP-028` | — | Given a complete packet, When reported, Then the report states the boundary scope of the match and does not claim correctness beyond that boundary. |
| `PR-051` | **Outcome context — MUST.** MIZAN MUST attach the boundary, comparison unit, input snapshot, period, run identity, and rule/configuration version to each outcome. | P0 | Provisional evaluation | Both | `BR-018`, `BR-022` | `UN-008` | `CAP-029` | None blocking | Given any reported outcome, When reviewed, Then its boundary, unit, snapshot, period, run, and rule version are available. |
| `PR-052` | **Human investigation support without automatic decisions — MUST.** MIZAN MUST support human review and initial assessment and MUST NOT close a case, write off an amount, adjust a value, or assert a root cause, and MUST NOT assign approval authority to any user group. | P0 | Defined now | Finance Operations | `BR-019`, `BR-020` | `UN-009` | `CAP-031` | `OQ-016`, `OQ-018` | Given a completed run, When outcomes are reviewed, Then no case is auto-closed or adjusted and no approval action is offered as performed. |
| `PR-053` | **Unresolved case transparency — MUST.** MIZAN MUST keep unresolved cases visible and open during review, with their evidence and unresolved status, and MUST NOT hide or drop them. This covers visibility during review only; retaining investigation status and notes across runs is `PR-055`. | P0 | Defined now | Finance Operations | `BR-019` | `UN-009` | `CAP-025`, `CAP-031` | `OQ-016` | Given an open case, When later reviewed, Then it is still visible with its evidence and unresolved marker. |
| `PR-054` | **Responsibility separation in outputs — MUST.** MIZAN MUST keep technical data conditions distinct from financial exceptions in its outputs, MUST NOT assign a financial decision to the Data Team, and MUST NOT claim completeness sign-off for Finance Operations. | P0 | Defined now | Both | `BR-021` | `UN-010`, `UN-014` | `CAP-032` | `OQ-017`, `OQ-021` | Given a technical condition and a financial exception, When reported, Then each is labeled by type and no financial decision or sign-off is attributed to a group. |
| `PR-055` | **Investigation status and note retention — SHOULD.** Where retention is supported, MIZAN SHOULD keep an investigation status and notes attached to the case across runs, without implying approval or closure. | P1 | Blocked by OQ | Finance Operations | `BR-018`, `BR-019` | `UN-009` | `CAP-033` | `OQ-025` | Given a case with a recorded status, When a later run completes, Then the status remains attached to the same case and is not shown as an approved closure. |

### G. Run Management and Reprocessing

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-056` | **Run identity bound to snapshot and rules — MUST.** MIZAN MUST give each run a unique identity bound to exactly one input snapshot and one rule/configuration version, and MUST NOT mix snapshots or rule versions in one run. | P0 | Defined now | Data Team | `BR-018` | `UN-013` | `CAP-036` | None blocking | Given a run, When its identity is reviewed, Then it names one snapshot and one rule version, and a second snapshot requires a different run identity. |
| `PR-057` | **Repeatable processing — MUST.** MIZAN MUST allow processing to be repeated on the same input snapshot and rule/configuration version, without changing the recorded inputs or rules. | P0 | Defined now | Data Team | `BR-018` | `UN-013` | `CAP-035` | `PD-09` | Given a completed run, When it is repeated on the same snapshot and rules, Then both runs exist with their own identity and comparable outcomes. |
| `PR-058` | **Run history — MUST.** MIZAN MUST preserve prior runs with their identity, snapshot, rule version, and outcome summary, and MUST NOT overwrite or lose them. | P0 | Defined now | Data Team | `BR-018` | `UN-013` | `CAP-037` | None blocking; ordinary run history is distinct from retained investigation notes | Given two runs, When history is reviewed, Then both runs and their summaries are present. |
| `PR-059` | **Controlled reprocessing — MUST.** MIZAN MUST allow reprocessing only against a declared snapshot and rule version, and MUST record any change of snapshot or rule version as a new declared run input. | P0 | Defined now | Data Team | `BR-018` | `UN-013` | `CAP-038` | None blocking | Given a reprocessing request that changes rules, When it runs, Then the new rule version is explicit and the change is visible in run history. |
| `PR-060` | **Run comparison — MUST.** MIZAN MUST compare two runs and identify added, dropped, changed, and regrouped outcomes under a declared stable outcome identity. | P0 | Defined now | Both | `BR-018` | `UN-013` | `CAP-039` | None blocking; the comparison mechanism and identity structure are defined in `run-comparison-design.md`, and `OQ-004` limits only the identity component list | Given two runs on the same snapshot and rules, When compared, Then each added, dropped, changed, or regrouped outcome is listed explicitly. |
| `PR-061` | **Reprocessing inconsistency reporting — MUST.** MIZAN MUST report a run-level reprocessing inconsistency when identical snapshot and rules produce added, dropped, changed, or regrouped outcomes, and MUST NOT present it as a financial discrepancy. | P0 | Defined now | Data Team | `BR-018`, `BR-022` | `UN-008`, `UN-013` | `CAP-039` | None blocking; the trigger condition and classification are defined in `run-comparison-design.md` §3.1 and §3.4, and no registered OQ governs run-level inconsistency classification | Given identical inputs and rules with differing outcomes, When compared, Then the condition is reported as a run-level exception with the difference set visible. |
| `PR-062` | **Run status versus boundary disposition — MUST.** MIZAN MUST report run status separately from boundary dispositions and MUST NOT use run status to change or mask a boundary disposition. | P0 | Defined now | Both | `BR-001`, `BR-018` | `UN-003` | `CAP-029`, `CAP-039` | — | Given a completed run with outcomes, When reported, Then run status and each unit disposition appear as separate dimensions. |

### H. Reporting and KPI Evaluation

| ID | Requirement | Priority | Maturity | Actor | BR | UN | CAP | Dependencies | Acceptance Criteria |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `PR-063` | **Boundary-level outcome reporting — MUST.** MIZAN MUST report boundary-level outcomes per boundary and per disposition, without blending boundaries or counting ambiguous candidates as confirmed. | P0 | Defined now | Finance Operations | `BR-001`, `BR-013` | `UN-001` | `CAP-030` | `OQ-006` | Given a run, When outcomes are reported, Then each boundary shows its own counts by disposition and one disposition is never counted as another. |
| `PR-064` | **Stage-level outcome reporting — MUST.** MIZAN MUST report stage-level processing outcomes separately from boundary-level dispositions. | P0 | Defined now | Both | `BR-001` | `UN-003`, `UN-011` | `CAP-032` | — | Given a run with rejected rows, When reported, Then stage-level outcomes and boundary dispositions appear in separate sections. |
| `PR-065` | **Amount and residual reporting — MUST.** Where supported by the source evidence, MIZAN MUST report compared amounts and any unexplained residual, keeping documented components separate from the residual. | P0 | Provisional evaluation | Finance Operations | `BR-008`, `BR-022` | `UN-006` | `CAP-023` | `OQ-012`, `OQ-014` | Given a gross-to-net difference, When reported, Then documented components and any residual are shown separately with their source amounts. |
| `PR-066` | **Ambiguity and unmatched visibility — MUST.** MIZAN MUST make ambiguous candidates and unmatched outcomes visible in reports, with their candidate sets or reason markers. | P0 | Defined now | Finance Operations | `BR-013`, `BR-014` | `UN-003`, `UN-004` | `CAP-018`, `CAP-019` | `OQ-004` | Given a run with ambiguous and unmatched units, When reported, Then both are visible and distinguishable, with candidate sets preserved. |
| `PR-067` | **Validation results and evidence limitations reporting — MUST.** MIZAN MUST report validation results and evidence limitations, including unavailable evidence and unverified claims. | P0 | Defined now | Both | `BR-015`, `BR-017`, `BR-022` | `UN-008`, `UN-011` | `CAP-024`, `CAP-028` | `OQ-021` | Given a run with validation failures and unavailable fields, When reported, Then both appear as explicit limitations and no sign-off is claimed. |
| `PR-068` | **Run comparison reporting — MUST.** MIZAN MUST report the comparison between runs, including added, dropped, changed, and regrouped outcomes. | P0 | Defined now | Both | `BR-018` | `UN-008`, `UN-013` | `CAP-039` | None blocking; reporting behavior is defined in `run-comparison-design.md` §3.4 and §3.6 | Given two runs, When compared, Then the difference set is reported in the comparison output. |
| `PR-069` | **Synthetic KPI calculation support — MUST.** MIZAN MUST produce the outcome data needed to evaluate the existing `KPI-001`–`KPI-012` definitions against synthetic fixtures, and MUST NOT redefine a KPI formula or invent a target. | P0 | Provisional evaluation | Finance Operations | `BR-001`–`BR-023` | `UN-014` | `CAP-001`, `CAP-002`, `CAP-003`, `CAP-004`, `CAP-010`, `CAP-011`, `CAP-012`, `CAP-013`, `CAP-014`, `CAP-015`, `CAP-016`, `CAP-017`, `CAP-018`, `CAP-019`, `CAP-020`, `CAP-021`, `CAP-022`, `CAP-023`, `CAP-024`, `CAP-026`, `CAP-027`, `CAP-028`, `CAP-030`, `CAP-032`, `CAP-035`, `CAP-036`, `CAP-037`, `CAP-038`, `CAP-039` | `CN-03`, `CN-09`, `OQ-005`, `OQ-026` | Given a synthetic fixture set, When reported, Then the outcome data supports the existing KPI calculations and no new formula or target is produced. |
| `PR-070` | **Reporting interpretation guardrails — MUST.** MIZAN MUST state in its reports that coverage does not prove correctness, packet completeness does not prove sufficiency, reprocessing consistency does not prove correctness, unmatched is not loss, and synthetic results are not real-world benchmarks. | P0 | Defined now | Both | `BR-022` | `UN-008` | `CAP-030`, `CAP-032` | `CN-03`, `CN-09` | Given any report, When produced, Then each applicable guardrail statement is present and no claim contradicts it. |

---

## 6. Product-Level Non-Functional Requirements

These are **product-level quality expectations** supported by existing sources. They are not performance targets, SLAs, or security certifications.

| Quality Expectation | Product-Level Meaning | Source Basis | Gap Note |
| :--- | :--- | :--- | :--- |
| **Traceability** | Every outcome links to its source records, boundary, comparison unit, run, and rule version. | `BR-002`, `BR-017`, `BR-018`, `BR-022` | Domain-rule reference convention open (`OQ-001`). |
| **Repeatability** | The same snapshot and rule version can be processed again, with comparable outcomes. | `BR-018`, `PD-09` | Run identity is defined by `BR-018`; period-edge handling remains open (`OQ-023`). |
| **Explainability** | Outcomes state the evidence, boundary, unit, disposition, and limitations without asserting unsupported causes. | `BR-017`, `BR-022`, `BG-005` | Interaction model open (`OQ-006`). |
| **Source data integrity** | Source values are read-only, preserved, and never silently repaired. | `PD-11`, `CN-05`, `BR-020` | No gap in behavior; change authority stays open (`OQ-018`). |
| **Conservative behavior** | Safety is preferred over coverage; unsupported confirmation is a failure. | `PD-10`, `CN-07`, `BR-013` | Six `OQ-004` policy groups and `OQ-003` boundary keys approved. Source-contract limitations remain. |
| **Explicit uncertainty** | Missing evidence and unresolved conditions are visible and never presented as resolved. | `BR-014`, `BR-022` | Retention of unresolved status open (`OQ-025`). |
| **Evidence preservation** | Evidence packets and source references survive across runs where supported. | `BR-017`, `BR-018` | Investigation status and evidence retention scope open (`OQ-025`); `OQ-013` concerns scenario parameters, not retention. |
| **Controlled reprocessing** | Reprocessing differences are visible and never hidden. | `BR-018`, `BR-022`, `PR-060`, `PR-061`, `PR-068` | None blocking; the comparison mechanism and identity structure are defined in `run-comparison-design.md`; `OQ-004` limits only the identity component list. |
| **Technical/financial separation** | Technical conditions and financial exceptions stay distinct in outputs and routing. | `BR-021`, `CN-07` | Routing ownership open (`OQ-017`). |
| **Synthetic-only evaluation** | All results are labeled synthetic and never presented as real-world proof. | `CN-03`, `CN-09` | Scenario parameters open (`OQ-005`, `OQ-013`). |

**Undefined quality gaps (not invented here):** performance, throughput, volume limits (`OQ-005`); interaction accessibility and usability (`OQ-006`); security and access model (no source; future decision); production availability or support commitments (out of scope, `CN-04`); investigation status and evidence retention scope (`OQ-025`). No registered Open Question defines a general data-retention duration beyond that scope, and no new Open Question ID is created.

---

## 7. Explicit Non-Goals

MIZAN MVP has no requirements for the following. This list preserves `product-scope-and-mvp.md` §7.

| # | Non-Goal | Source |
| :--- | :--- | :--- |
| 1 | Cash on Delivery (COD) | `PD-07`, `CN-01`, `OQ-008` |
| 2 | Direct Bank Transfers | `PD-07`, `CN-01`, `OQ-008` |
| 3 | Multi-currency and FX | `PD-06`, `CN-02`, `OQ-009` |
| 4 | Production integrations with gateway or bank systems | `PD-09`, `CN-04` |
| 5 | Automatic refunds | `PD-11`, `CN-06` |
| 6 | Journal-entry posting | `PD-11`, `CN-06` |
| 7 | Financial adjustments or balance mutation | `PD-11`, `CN-05`, `CN-06` |
| 8 | Automatic discrepancy closure | `BR-019`, `OQ-016` |
| 9 | Unsupported root-cause automation | `BR-022`, `CN-09` |
| 10 | AI/ML-based matching | Product Vision §9, `CN-09` |
| 11 | Multi-company SaaS | `PD-02`, `ASM-002` |
| 12 | Enterprise user management and permissions | `PD-09`, `CN-04`, `OQ-006` |
| 13 | Production deployment and SLA guarantees | `PD-09`, `CN-04`, `CN-09` |
| 14 | Replacing OMS, payment gateway, bank, or accounting systems | `CN-05` |

An item here is not a future commitment. Deferred scope items (`CAP-033`, `CAP-034`) are not excluded, but only `CAP-033` has a staged requirement (`PR-055`). `CAP-034` (report export) has no MVP requirement.

---

## 8. Open Question Dependency Register

The descriptions below use the exact meaning in `assumptions-and-constraints.md` §Open Questions. No question is resolved without an approved Project Decision. The approved Phase 8.7 decisions are noted in the relevant rows.

| OQ | Preserved Meaning (short form) | Affected PRs | Effect |
| :--- | :--- | :--- | :--- |
| `OQ-001` | Domain-rule traceability prefix (for example `DR-NNN`) versus document-section reference | None | Rule references remain section-based until decided; no requirement behavior is blocked. |
| `OQ-002` | Whether empty domain subdirectories remain untracked in Git | None | Repository governance only; no PR effect. |
| `OQ-003` | Source attributes and exact cross-boundary link keys, alongside fictional workflow details | `PR-003`, `PR-008`, `PR-009`, `PR-012`, `PR-014`, `PR-036` | Boundary keys are approved for policy. Source shapes remain provisional, and external source-contract changes remain. |
| `OQ-004` | Exact Conservative Matching rules, tolerance boundaries, and ambiguity criteria | `PR-016`, `PR-022`, `PR-023`, `PR-028`, `PR-029`, `PR-030`, `PR-031`, `PR-034`, `PR-035`, `PR-066` | Partially resolved. The six Phase 8.7 policy groups are approved. `OQ-003` boundary keys are approved for policy. Source-contract limitations remain. |
| `OQ-005` | Synthetic dataset volume, schema shapes, and discrepancy patterns | `PR-001`, `PR-002`, `PR-003`, `PR-004`, `PR-039`, `PR-044`, `PR-069` | Fixture shape and validation depth remain provisional; no capability behavior is blocked beyond that depth. |
| `OQ-006` | Finance Operations interaction model | `PR-035`, `PR-047`, `PR-063` | Presentation mechanism is not defined; no interface requirement is written. |
| `OQ-007` | Scenario problem frequency, severity, financial impact, and operational consequences | None | No severity, frequency, or impact is asserted; no requirement behavior is blocked. |
| `OQ-008` | Future-scope payment channels (COD, Direct Bank Transfers) | None | Out of current scope (`CN-01`). |
| `OQ-009` | Future-scope multi-currency support | None | Out of current scope (`CN-02`). |
| `OQ-010` | Order recognition milestone | `PR-008`, `PR-017`, `PR-020` | Resolved on `2026-12-29`. `confirmed` and `fulfilled` are eligible; `cancelled` is Ineligible. |
| `OQ-011` | Number of payment gateways and bank accounts | `PR-012`, `PR-014`, `PR-018`, `PR-019`, `PR-023`, `PR-025` | Resolved for policy. Independent scopes; no cross-scope matching. Source scope identity remains limited. |
| `OQ-012` | Refunds and adjustment events in the initial scenario | `PR-009`, `PR-010`, `PR-011`, `PR-013`, `PR-024`, `PR-027`, `PR-040`, `PR-041`, `PR-042`, `PR-043`, `PR-065` | Resolved for initial scope. Capture-only events; refunds, partial captures, chargebacks, and adjustments excluded. |
| `OQ-013` | Explicit fictional scenario parameters for discrepancy frequency, severity, and KPI targets | None | No scenario targets or severity thresholds are set; no requirement behavior is blocked. |
| `OQ-014` | Gateway settlement timing and fee parameters | `PR-012`, `PR-013`, `PR-018`, `PR-025`, `PR-041`, `PR-042`, `PR-043`, `PR-065` | Resolved for net-payout comparison. Gross-to-net explanation remains deferred; no fee, VAT, or adjustment rule is invented. |
| `OQ-015` | Order source-of-truth system (OMS only or also an accounting/ERP ledger) | `PR-008`, `PR-020` | No extra comparison source is assumed. |
| `OQ-016` | Discrepancy resolution approval and closure authority | `PR-028`, `PR-046`, `PR-052`, `PR-053` | No closure or approval interaction is defined. |
| `OQ-017` | Cross-team disagreement ownership | `PR-004`, `PR-054` | Routing stays a report, not a decision. |
| `OQ-018` | Source financial record change approval | `PR-006`, `PR-052` | Corrections stay outside the product. |
| `OQ-019` | Delayed payout confirmation and escalation | None | Delayed payout evidence can be surfaced; confirmation and escalation authority is unassigned and blocks no requirement. |
| `OQ-020` | Refund and chargeback review ownership | None | Refund evidence can be represented and surfaced; review ownership is unassigned and blocks no requirement. |
| `OQ-021` | Data completeness sign-off | `PR-007`, `PR-054`, `PR-067` | Completeness evidence is recorded; sign-off is not claimed. |
| `OQ-022` | Business-approved timing tolerances and delay thresholds | `PR-037` | Only delay-breach classification is constrained and remains `SHOULD`/blocked. Recording timing observations (`PR-036`), evaluating reconciliation boundaries (`PR-019`), and surfacing missing settlement evidence (`PR-025`) do not depend on it. |
| `OQ-023` | Period cutoff and in-flight transaction handling | `PR-007`, `PR-037`, `PR-038` | Resolved for initial scope. Cross-period matching and in-flight items are deferred; no cutoff rule is approved. |
| `OQ-024` | Order confirmation versus payment capture sequence | `PR-008`, `PR-017`, `PR-020` | Resolved on `2026-12-29`. Capture is the money event; temporal order alone never proves disqualification. |
| `OQ-025` | Unresolved exception tracking and evidence retention scope | `PR-055` | Retained investigation status and notes are staged as `SHOULD` and blocked; evidence packets, unresolved marking, ordinary run history, and reprocessing comparison do not depend on it. |
| `OQ-026` | Official identifier convention for Business Goals and KPIs | `PR-069` | `BG`/`KPI` references remain provisional labels. |
| `OQ-027` | Register file path alignment (`DOCUMENTATION_INDEX.md` vs existing file) | None | Documentation navigation only; no PR effect. |

---

## 9. Requirement Traceability

### 9.1 Business Problems → Business Requirements → Product Requirements

| Business Problem | Business Requirements | Product Requirements |
| :--- | :--- | :--- |
| `BP-001` | `BR-001`, `BR-003`, `BR-014` | `PR-001`, `PR-009`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-024`, `PR-025`, `PR-028`, `PR-034`, `PR-045`, `PR-046`, `PR-062`, `PR-063`, `PR-064`, `PR-066`, `PR-069` |
| `BP-002` | `BR-002`, `BR-003`, `BR-013`, `BR-022` | `PR-005`, `PR-008`, `PR-009`, `PR-011`, `PR-015`, `PR-016`, `PR-017`, `PR-022`, `PR-024`, `PR-029`, `PR-030`, `PR-031`, `PR-032`, `PR-033`, `PR-035`, `PR-042`, `PR-043`, `PR-048`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-063`, `PR-066`, `PR-067`, `PR-070` |
| `BP-003` | `BR-003`, `BR-004`, `BR-023` | `PR-009`, `PR-010`, `PR-016`, `PR-017`, `PR-023`, `PR-024`, `PR-040` |
| `BP-004` | `BR-004`, `BR-005` | `PR-010`, `PR-024`, `PR-027`, `PR-040`, `PR-041` |
| `BP-005` | `BR-006`, `BR-011`, `BR-014` | `PR-012`, `PR-018`, `PR-021`, `PR-025`, `PR-028`, `PR-034`, `PR-036`, `PR-037`, `PR-046`, `PR-066` |
| `BP-006` | `BR-006`, `BR-007`, `BR-008`, `BR-022`, `BR-023` | `PR-010`, `PR-011`, `PR-012`, `PR-013`, `PR-016`, `PR-018`, `PR-023`, `PR-025`, `PR-033`, `PR-035`, `PR-041`, `PR-042`, `PR-043`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-065`, `PR-067`, `PR-070` |
| `BP-007` | `BR-008`, `BR-022` | `PR-012`, `PR-013`, `PR-033`, `PR-035`, `PR-041`, `PR-042`, `PR-043`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-065`, `PR-067`, `PR-070` |
| `BP-008` | `BR-002`, `BR-009`, `BR-014` | `PR-005`, `PR-008`, `PR-011`, `PR-014`, `PR-015`, `PR-016`, `PR-019`, `PR-021`, `PR-025`, `PR-026`, `PR-028`, `PR-034`, `PR-046`, `PR-048`, `PR-066` |
| `BP-009` | `BR-010`, `BR-023` | `PR-010`, `PR-016`, `PR-023`, `PR-041` |
| `BP-010` | `BR-001`, `BR-011`, `BR-014` | `PR-001`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-025`, `PR-028`, `PR-034`, `PR-036`, `PR-037`, `PR-045`, `PR-046`, `PR-062`, `PR-063`, `PR-064`, `PR-066`, `PR-069` |
| `BP-011` | `BR-015`, `BR-016`, `BR-018`, `BR-021`, `BR-022` | `PR-001`, `PR-002`, `PR-003`, `PR-004`, `PR-007`, `PR-033`, `PR-035`, `PR-039`, `PR-042`, `PR-043`, `PR-044`, `PR-045`, `PR-049`, `PR-050`, `PR-051`, `PR-054`, `PR-055`, `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-062`, `PR-067`, `PR-068`, `PR-070` |
| `BP-012` | `BR-002`, `BR-015`, `BR-016`, `BR-020`, `BR-021`, `BR-022` | `PR-001`, `PR-002`, `PR-003`, `PR-004`, `PR-005`, `PR-006`, `PR-007`, `PR-008`, `PR-011`, `PR-015`, `PR-016`, `PR-033`, `PR-035`, `PR-039`, `PR-042`, `PR-043`, `PR-044`, `PR-045`, `PR-048`, `PR-049`, `PR-050`, `PR-051`, `PR-052`, `PR-054`, `PR-061`, `PR-067`, `PR-070` |
| `BP-013` | `BR-013`, `BR-022`, `BR-023` | `PR-010`, `PR-016`, `PR-022`, `PR-023`, `PR-029`, `PR-030`, `PR-031`, `PR-032`, `PR-033`, `PR-035`, `PR-042`, `PR-043`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-063`, `PR-066`, `PR-067`, `PR-070` |
| `BP-014` | `BR-001`, `BR-011`, `BR-012`, `BR-014`, `BR-016`, `BR-018` | `PR-001`, `PR-007`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-025`, `PR-028`, `PR-034`, `PR-036`, `PR-037`, `PR-038`, `PR-044`, `PR-045`, `PR-046`, `PR-051`, `PR-055`, `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-062`, `PR-063`, `PR-064`, `PR-066`, `PR-068`, `PR-069` |
| `BP-015` | `BR-002`, `BR-017`, `BR-018`, `BR-019`, `BR-021`, `BR-023` | `PR-004`, `PR-005`, `PR-008`, `PR-010`, `PR-011`, `PR-015`, `PR-016`, `PR-022`, `PR-023`, `PR-035`, `PR-039`, `PR-044`, `PR-046`, `PR-047`, `PR-048`, `PR-049`, `PR-050`, `PR-051`, `PR-052`, `PR-053`, `PR-054`, `PR-055`, `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-062`, `PR-067`, `PR-068` |
| `BP-016` | `BR-017`, `BR-018`, `BR-019`, `BR-020`, `BR-021`, `BR-022` | `PR-004`, `PR-005`, `PR-006`, `PR-022`, `PR-033`, `PR-035`, `PR-039`, `PR-042`, `PR-043`, `PR-044`, `PR-046`, `PR-047`, `PR-049`, `PR-050`, `PR-051`, `PR-052`, `PR-053`, `PR-054`, `PR-055`, `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-062`, `PR-067`, `PR-068`, `PR-070` |
| `BP-017` | `BR-001`, `BR-005`, `BR-014`, `BR-022` | `PR-001`, `PR-010`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-025`, `PR-027`, `PR-028`, `PR-033`, `PR-034`, `PR-035`, `PR-041`, `PR-042`, `PR-043`, `PR-045`, `PR-046`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-062`, `PR-063`, `PR-064`, `PR-066`, `PR-067`, `PR-069`, `PR-070` |

### 9.2 Business Requirements → Product Requirements

| BR | PRs |
| :--- | :--- |
| `BR-001` | `PR-001`, `PR-008`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-045`, `PR-062`, `PR-063`, `PR-064`, `PR-069` |
| `BR-002` | `PR-005`, `PR-008`, `PR-011`, `PR-015`, `PR-016`, `PR-048` |
| `BR-003` | `PR-009`, `PR-017`, `PR-024` |
| `BR-004` | `PR-024`, `PR-040` |
| `BR-005` | `PR-010`, `PR-027`, `PR-041` |
| `BR-006` | `PR-012`, `PR-018`, `PR-025` |
| `BR-007` | `PR-011`, `PR-013`, `PR-042` |
| `BR-008` | `PR-012`, `PR-013`, `PR-041`, `PR-042`, `PR-043`, `PR-065` |
| `BR-009` | `PR-014`, `PR-019`, `PR-026` |
| `BR-010` | `PR-023`, `PR-041` |
| `BR-011` | `PR-036`, `PR-037` |
| `BR-012` | `PR-036`, `PR-038` |
| `BR-013` | `PR-022`, `PR-029`, `PR-030`, `PR-031`, `PR-032`, `PR-033`, `PR-063`, `PR-066` |
| `BR-014` | `PR-021`, `PR-025`, `PR-028`, `PR-029`, `PR-034`, `PR-046`, `PR-066` |
| `BR-015` | `PR-001`, `PR-002`, `PR-003`, `PR-004`, `PR-039`, `PR-044`, `PR-045`, `PR-067` |
| `BR-016` | `PR-007` |
| `BR-017` | `PR-022`, `PR-034`, `PR-035`, `PR-047`, `PR-049`, `PR-050`, `PR-067` |
| `BR-018` | `PR-051`, `PR-055`, `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-062`, `PR-068` |
| `BR-019` | `PR-046`, `PR-052`, `PR-053`, `PR-055` |
| `BR-020` | `PR-005`, `PR-006`, `PR-052` |
| `BR-021` | `PR-004`, `PR-039`, `PR-044`, `PR-054` |
| `BR-022` | `PR-033`, `PR-034`, `PR-035`, `PR-043`, `PR-046`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-065`, `PR-067`, `PR-070` |
| `BR-023` | `PR-010`, `PR-016`, `PR-023`, `PR-069` |

Every `BR-001`–`BR-023` maps to at least one PR.

### 9.3 User Needs → Product Requirements

| UN | PRs |
| :--- | :--- |
| `UN-001` | `PR-012`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-020`, `PR-021`, `PR-025`, `PR-063` |
| `UN-002` | `PR-005`, `PR-008`, `PR-009`, `PR-011`, `PR-014`, `PR-015`, `PR-016`, `PR-023`, `PR-026`, `PR-048` |
| `UN-003` | `PR-009`, `PR-021`, `PR-024`, `PR-028`, `PR-040`, `PR-045`, `PR-062`, `PR-064`, `PR-066` |
| `UN-004` | `PR-022`, `PR-029`, `PR-030`, `PR-031`, `PR-032`, `PR-066` |
| `UN-005` | `PR-033`, `PR-035`, `PR-047`, `PR-049` |
| `UN-006` | `PR-010`, `PR-013`, `PR-027`, `PR-041`, `PR-042`, `PR-043`, `PR-065` |
| `UN-007` | `PR-036`, `PR-037`, `PR-038` |
| `UN-008` | `PR-034`, `PR-049`, `PR-050`, `PR-051`, `PR-061`, `PR-067`, `PR-068`, `PR-070` |
| `UN-009` | `PR-028`, `PR-033`, `PR-034`, `PR-046`, `PR-052`, `PR-053`, `PR-055` |
| `UN-010` | `PR-004`, `PR-024`, `PR-039`, `PR-044`, `PR-054` |
| `UN-011` | `PR-001`, `PR-002`, `PR-003`, `PR-004`, `PR-044`, `PR-045`, `PR-064`, `PR-067` |
| `UN-012` | `PR-007` |
| `UN-013` | `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-068` |
| `UN-014` | `PR-054`, `PR-069` |
| `UN-015` | `PR-005`, `PR-006` |

Every `UN-001`–`UN-015` maps to at least one PR.

### 9.4 Product Capabilities → Product Requirements

| CAP | PRs |
| :--- | :--- |
| `CAP-001` | `PR-001`, `PR-069` |
| `CAP-002` | `PR-002`, `PR-069` |
| `CAP-003` | `PR-003`, `PR-069` |
| `CAP-004` | `PR-007`, `PR-038`, `PR-069` |
| `CAP-005` | `PR-004` |
| `CAP-006` | `PR-005`, `PR-006` |
| `CAP-007` | `PR-008` |
| `CAP-008` | `PR-009`, `PR-010` |
| `CAP-009` | `PR-011` |
| `CAP-010` | `PR-012`, `PR-013`, `PR-069` |
| `CAP-011` | `PR-014`, `PR-069` |
| `CAP-012` | `PR-015`, `PR-016`, `PR-021`, `PR-069` |
| `CAP-013` | `PR-017`, `PR-020`, `PR-069` |
| `CAP-014` | `PR-018`, `PR-025`, `PR-069` |
| `CAP-015` | `PR-019`, `PR-026`, `PR-069` |
| `CAP-016` | `PR-022`, `PR-026`, `PR-029`, `PR-030`, `PR-033`, `PR-034`, `PR-069` |
| `CAP-017` | `PR-023`, `PR-069` |
| `CAP-018` | `PR-031`, `PR-032`, `PR-066`, `PR-069` |
| `CAP-019` | `PR-021`, `PR-028`, `PR-066`, `PR-069` |
| `CAP-020` | `PR-024`, `PR-039`, `PR-040`, `PR-069` |
| `CAP-021` | `PR-010`, `PR-027`, `PR-041`, `PR-069` |
| `CAP-022` | `PR-036`, `PR-037`, `PR-038`, `PR-069` |
| `CAP-023` | `PR-013`, `PR-042`, `PR-043`, `PR-065`, `PR-069` |
| `CAP-024` | `PR-039`, `PR-044`, `PR-045`, `PR-067`, `PR-069` |
| `CAP-025` | `PR-034`, `PR-046`, `PR-053` |
| `CAP-026` | `PR-015`, `PR-048`, `PR-069` |
| `CAP-027` | `PR-035`, `PR-047`, `PR-050`, `PR-069` |
| `CAP-028` | `PR-049`, `PR-050`, `PR-067`, `PR-069` |
| `CAP-029` | `PR-051`, `PR-062` |
| `CAP-030` | `PR-035`, `PR-063`, `PR-069`, `PR-070` |
| `CAP-031` | `PR-006`, `PR-052`, `PR-053` |
| `CAP-032` | `PR-054`, `PR-064`, `PR-069`, `PR-070` |
| `CAP-033` | `PR-055` |
| `CAP-034` | No MVP requirement (Deferred in scope; no registered Open Question defines its format) |
| `CAP-035` | `PR-057`, `PR-069` |
| `CAP-036` | `PR-056`, `PR-069` |
| `CAP-037` | `PR-058`, `PR-069` |
| `CAP-038` | `PR-059`, `PR-069` |
| `CAP-039` | `PR-060`, `PR-061`, `PR-062`, `PR-068`, `PR-069` |

Every in-scope capability (`CAP-001`–`CAP-033`, `CAP-035`–`CAP-039`) maps to at least one PR. `CAP-034` is Deferred and has no MVP requirement.

### 9.5 Product Requirements → KPIs

The inverse view lists the PRs that produce data for each existing KPI definition. No KPI is redefined.

| KPI | KPI Name (existing) | Contributing PRs |
| :--- | :--- | :--- |
| `KPI-001` | End-to-End Reconciliation Coverage | `PR-001`, `PR-016`, `PR-017`, `PR-018`, `PR-019`, `PR-023`, `PR-063` |
| `KPI-002` | Confirmed Match Rate | `PR-022`, `PR-029`–`PR-035`, `PR-063` |
| `KPI-003` | Settlement-to-Bank Reconciliation Coverage | `PR-012`, `PR-014`, `PR-019`, `PR-026`, `PR-036` |
| `KPI-004` | Unexplained Financial Variance | `PR-027`, `PR-041`, `PR-042`, `PR-043`, `PR-065` |
| `KPI-005` | Exception Investigation Time | `PR-047`, `PR-050`, `PR-054` |
| `KPI-006` | Source Data Validation Failure Rate | `PR-002`, `PR-003`, `PR-044`, `PR-045` |
| `KPI-007` | Data Completeness Evidence & Formal Sign-Off Coverage | `PR-007`, `PR-067` |
| `KPI-008` | Unmatched Record Rate | `PR-021`, `PR-025`, `PR-026`, `PR-028`, `PR-036`, `PR-066` |
| `KPI-009` | Ambiguous Candidate Rate | `PR-031`, `PR-032`, `PR-066` |
| `KPI-010` | Duplicate Capture Detection Coverage | `PR-024`, `PR-040` |
| `KPI-011` | Evidence Packet Completeness Rate | `PR-035`, `PR-047`, `PR-048`, `PR-049`, `PR-050` |
| `KPI-012` | Reprocessing Consistency Rate | `PR-056`, `PR-057`, `PR-058`, `PR-059`, `PR-060`, `PR-061`, `PR-068` |
| Structural check (no direct KPI) | `BR-020` read-only source integrity (`BG-006`) | `PR-005`, `PR-006`, `PR-052` |
| Cross-cutting | `PR-064`, `PR-070` | Reporting support and guardrails; no KPI is redefined. |

`PR-069` produces the outcome data used across all twelve KPI rows above; it is not repeated in each row.

### 9.6 Product Requirements → Open Questions

See §8 for the authoritative PR-to-OQ mapping per Open Question. Summary of PRs by dependency count:

- `OQ-004` (remaining matching-policy detail and `OQ-003` link keys) and `OQ-012` (refund/adjustment events) affect the largest PR sets.
- `OQ-022`, `OQ-023`, `OQ-025` block or limit the `SHOULD` requirements and period/retention behavior.
- `OQ-016`–`OQ-021` constrain authority, closure, routing, sign-off, and retention behavior.
- `OQ-002`, `OQ-008`, `OQ-009`, `OQ-027` have no PR dependency.

---

## 10. Assumptions and Unresolved Decisions

### 10.1 Assumptions and Constraints Used

| ID | Preserved Meaning | Use |
| :--- | :--- | :--- |
| `ASM-002` | Scenario gaps are designed, not verified real-world incidents. | All requirements are scenario-based. |
| `ASM-008` | Baseline payment flow includes declines, cancellations, retries, and capture timing variation. | `PR-009`, `PR-024` |
| `ASM-013` | Source identifiers differ; bank narratives may lack batch IDs. | `PR-014`, `PR-015`, `PR-026`, `PR-048` |
| `PD-05` | Four-stage workflow baseline. | Areas A–C |
| `PD-06`, `CN-02` | `EGP` only. | All amount requirements |
| `PD-07`, `CN-01` | Online Card Payments only. | Area A, §7 |
| `PD-08`, `CN-03` | Synthetic CSV data. | Area A, §6, `PR-069` |
| `PD-09`, `CN-04` | Local Developer Tool. | Areas A, G |
| `PD-10`, `CN-07` | Conservative Matching. | Area D |
| `PD-11`, `CN-05`, `CN-06` | Read-only source integrity. | `PR-005`, `PR-006`, `PR-052` |
| `CN-08` | No unsupported vendor assumptions. | `PR-013`, `PR-042`, `PR-043` |
| `CN-09` | No real-world performance claims. | `PR-070` |

### 10.2 Source Conflicts and Missing Decisions Found

1. **Documentation defects corrected in this refinement (not source conflicts).** Earlier drafts of `user-personas-and-journeys.md` and `product-scope-and-mvp.md` misdescribed several Open Questions against the authoritative register in `assumptions-and-constraints.md`: `OQ-002` (Git tracking of empty domain subdirectories), `OQ-003` (fictional workflow operational details), `OQ-005` (synthetic dataset volume, schema shapes, discrepancy patterns), `OQ-007` (scenario problem frequency, severity, impact, consequences), `OQ-013` (scenario parameters for discrepancy frequency, severity, KPI targets), and `OQ-015` (Order source-of-truth system). Those documents and this one now use the register meaning. No PR depends on `OQ-002`; `PR-069` depends on `OQ-005` and `OQ-026`, not on `OQ-007`.
2. **Settlement-to-bank cardinality wording conflict (genuine, preserved).** `company-profile.md` §5.4 lists `1:1 or N:1`; `BR-010`/`BR-023` also permit split `1:N`. `PR-023` and `PR-016` follow `BR-010`/`BR-023`.
3. **`OQ-027` file path mismatch (genuine, preserved).** The index roadmap lists a different assumptions-register path. This document links to the existing file only.
4. **Phase wording difference (genuine, preserved).** `PD-01`/`CN-11` record the `Documentation and Discovery Phase`; Product documents use `Product Definition`. Both records stay unchanged.
5. **`BG`/`KPI` labels are provisional** under `OQ-026`; `PR-069` uses them for traceability only.
6. **`CAP-034` (report export) has no MVP requirement and no registered OQ.** It is Deferred in `product-scope-and-mvp.md`; no source defines export format or expectations, and no dependency is invented for it.
7. **No security or access model exists in the source set.** It is recorded as a future decision in §6, not turned into an invented requirement or a new Open Question.
8. **No registered OQ exists for a User Need identifier convention, timestamp authority, or report export format.** Those topics are not assigned to an unrelated OQ.

---

## 11. Source Documents

### 11.1 Product Sources

1. [product-vision-and-principles.md](product-vision-and-principles.md)
2. [user-personas-and-journeys.md](user-personas-and-journeys.md)
3. [product-scope-and-mvp.md](product-scope-and-mvp.md)

### 11.2 Business Sources

1. [company-profile.md](../01-business/company-profile.md)
2. [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
3. [stakeholders-and-responsibilities.md](../01-business/stakeholders-and-responsibilities.md)
4. [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
5. [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md)
6. [business-goals-and-kpis.md](../01-business/business-goals-and-kpis.md)
7. [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
8. [business-requirements.md](../01-business/business-requirements.md)

### 11.3 Domain Sources

1. [domain-glossary.md](../02-domain/domain-glossary.md)
2. [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
3. [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
4. [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

---

## 12. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft` / `Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: raised `PR-060` and `PR-068` maturity from `Provisional evaluation` to `Defined now` because the comparison mechanism and identity structure now exist in `run-comparison-design.md`; clarified the dependency cells of `PR-060`, `PR-061`, and `PR-068` and the `Controlled reprocessing` quality expectation so that only the identity component list, not the capability, remains limited by `OQ-004`. No requirement text, priority, identifier, or Open Question status changed. |
| `2026-12-29` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded that the six Phase 8.7 matching policy groups under `OQ-004` are approved. Updated the quality-expectation and Open Question summary rows so `OQ-004` reads as partially resolved and exact source attributes and link keys remain under `OQ-003`. No requirement statement, priority, or identifier changed. |
| `2026-12-29` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded the Project Owner-approved `OQ-003` boundary keys and the approved `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` decisions. External source-contract limitations remain. No requirement statement, priority, or identifier changed. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final dependency precision fix: removed `OQ-022` from `PR-019` and `PR-025` while keeping it on `PR-037`; updated the `OQ-022` register row to separate timing observations, boundary evaluation, and missing-evidence reporting from delay-breach classification; preserved `PR-036` as independent of timing-threshold approval. All 70 PRs, IDs, statements, and traceability preserved otherwise. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Final Product refinement: removed threshold dependencies from `PR-036`, retention from `PR-047` and `PR-053`, severity/impact parameters from `PR-046` and `PR-070`, and `OQ-001` from `PR-051`; removed `OQ-019` and `OQ-020` from representation/surfacing requirements (`PR-011`, `PR-024`, `PR-025`, `PR-040`); aligned `PR-069` capability mapping to the full 12-KPI capability union. All 70 PRs, IDs, statements, and traceability preserved otherwise. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Cross-document refinement: corrected `OQ-003`, `OQ-013`, `OQ-015`, `OQ-023`, and `OQ-025` dependencies and meanings; `PR-006` acceptance aligned to source-integrity wording; `PR-012` represents supplied fields and marks absent fields unavailable; `PR-055` depends on `OQ-025` only; `OQ-025` removed from ordinary run history and run comparison (`PR-058`, `PR-060`, `PR-061`, `PR-068`); `OQ-015` removed from `PR-036`; `PR-069` capability mapping broadened to the capabilities that produce KPI data; §6 retention gaps and §10.2 source notes corrected. All 70 PRs and their identifiers preserved. |
| `2026-12-16` | `Draft` / `Pending Review` | Documentation / Coding Agent | Initial creation of `docs/03-product/product-requirements.md` as the fourth and final Product Documentation document. Defines 70 product requirements (`PR-001`–`PR-070`) in eight capability areas, with priority and maturity as separate dimensions, Given/When/Then acceptance criteria, product-level non-functional expectations, explicit non-goals, an Open Question dependency register for `OQ-001`–`OQ-027`, and six traceability views. No existing identifier was renumbered or resolved, no implementation design was introduced, and no other file was modified. |
