# MIZAN — Exception and Investigation Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Exception and Investigation Design |
| **Document Path** | `docs/06-technical-design/exception-and-investigation-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-19` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [ingestion-and-validation-design.md](./ingestion-and-validation-design.md), [canonical-processing-design.md](./canonical-processing-design.md), [matching-engine-design.md](./matching-engine-design.md), [reconciliation-execution-design.md](./reconciliation-execution-design.md) (`Approved`) |
| **Primary Upstream Sources** | Domain, Architecture, Data Architecture, Product, and Business documents listed in §8 |

This document is `Approved`. It defines proposed technical handling for exceptions and investigation support, not a case-management system, workflow engine, or user-interface design. The proposed categories in [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) remain pending Project Owner review and are referenced without changing their status.

### 1.2 Purpose and Scope

`[Verified Fact]` This document defines how MIZAN represents, organizes, and supports investigation of **financial discrepancy conditions** and **technical processing conditions**. It translates the conceptual taxonomy in [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) and the run behavior in [reconciliation-execution-design.md](./reconciliation-execution-design.md) into technical responsibilities, retaining links to preserved evidence and run context.

`[Project Decision]` MIZAN surfaces conditions for human review; it does not assert unsupported financial conclusions, modify source records, or perform refunds, journal entries, or financial adjustments. Finance Operations performs business review and initial investigation; the Data Team owns technical input preparation and technical troubleshooting.

`[Out of Scope]` Database tables, API endpoints, CLI commands, UI screens, implementation algorithms, investigation status enumerations, retention periods, approval policies, financial adjustment workflows, user permissions, and synthetic datasets. Scope remains limited to synthetic CSV inputs, `EGP` only, and Online Card Payments only.

---

## 2. Exception and Condition Handling

`[Verified Fact]` MIZAN maintains two distinct condition paths. They may share evidence context, but they are never converted into one another.

| Aspect | Financial Discrepancy Conditions | Technical Processing Conditions |
| :--- | :--- | :--- |
| **Origin** | Observable financial differences or inconsistencies surfaced from boundary outcomes under review, for example an unexplained residual or a missing counterpart. | Validation, extraction, canonicalization, comparison-unit preparation, or execution failures, for example an unreadable file, invalid field, or unmappable record. |
| **Relationship to boundary outcomes** | Associated with a boundary outcome and comparison unit where a financial condition applies. Classification does not replace or rename the boundary disposition. | Do not create a boundary disposition by themselves. A unit affected by a technical condition is not assigned `Unmatched / Exception` from that condition alone. |
| **Relationship to source records** | References participating canonical records and, through them, preserved raw records and source locations. It never alters raw values. | References the affected file or record, source location where available, and preserved source evidence. |
| **Relationship to execution runs** | Tied to the run, input snapshot, and rule/configuration version that produced the evaluated outcome. | Tied to the run and stage where the condition occurred; includes stage-level outcomes where applicable. |
| **Routing** | Remains available for Finance Operations business review and financial investigation support. | Available to the Data Team for technical input preparation and technical troubleshooting, visible in run reporting. No automatic routing or assignment mechanism is defined. |

`[Project Decision]` A discrepancy or exception is **not automatically** financial loss, an error, a confirmed root cause, or a financial action. An `Ambiguous Candidate` is not automatically a discrepancy or confirmed error, and an `Unmatched / Exception` outcome does not prove loss, fraud, or technical failure. Documented settlement components remain variance-explanation evidence rather than discrepancy conditions.

`[Verified Fact]` Financial and technical paths may both contribute context to the same investigation, but remain distinguishable in records and reporting. Classification follows the conceptual dimensions in [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) without redefining its proposed categories.

---

## 3. Investigation Evidence

Every condition surfaced for investigation must be explainable from traceable evidence. MIZAN retains an evidence context that links detection to its origin and preserves what is known, what is uncertain, and what remains unavailable.

| Evidence Element | Retained Content and Link |
| :--- | :--- |
| **Source files and snapshot** | Reference to the preserved source file and its input snapshot, including file-level context and limitations. |
| **Raw source records** | Links to preserved raw records with original values, source category, and source location where available; invalid or rejected records remain linked and unchanged. |
| **Canonical records** | Links to the participating canonical records, represented entity types, and exact decimal `EGP` amount concepts. |
| **Comparison units** | The evaluated unit, its boundary, member records, and composition (`1:1`, `1:N`, `N:1`) where applicable. |
| **Boundary outcomes** | The recorded disposition (`Confirmed Match`, `Ambiguous Candidate`, `Unmatched / Exception`), reason category or explicit unresolved marker, and supporting evidence packet. |
| **Run context** | The reconciliation run, rule/configuration version, period context where supplied, and processing stage of detection. |
| **Condition classification context** | Observed condition, evidence state, cause status, discrepancy conclusion, and business impact where assessed, marked as proposed or unresolved where policy is absent. |
| **Human observations** | Notes or decisions recorded during review, distinguished from system-generated results; retention scope remains subject to `OQ-025`. |

`[Verified Fact]` Investigation evidence preserves distinct levels of knowledge and review status:

- **Human-recorded observation** — notes, assessments, or decisions recorded by a human reviewer, distinguished from system-generated results; an observation does not by itself establish a cause or approved conclusion.
- **Suspected or potential cause** — a plausible explanation grounded in available evidence but not confirmed by sufficient investigation and authorized review.
- **Proposed investigation finding** — a human-proposed conclusion supported by evidence but not yet formally authorized or approved.
- **Formally authorized or approved conclusion** (a confirmed finding only where a future governance decision establishes such authority) — a conclusion established through an approved governance and authority process. MIZAN currently has no approved authority model for confirming findings, so such conclusions are not assumed, approved, or guaranteed.

`[Open Question]` Approval authority for confirming findings, root causes, or closure remains unresolved under `OQ-016`–`OQ-020`; this document does not establish who may confirm a finding.

`[Verified Fact]` Missing evidence is not evidence of absence, and a complete evidence packet does not establish evidence sufficiency. Unavailable or limited evidence remains explicit rather than inferred or fabricated.

---

## 4. Investigation Lifecycle

`[Assumption]` The conceptual lifecycle below organizes detection and review activities. It is **not** a mandatory status enumeration or workflow; MIZAN does not impose investigation states unless a later decision establishes them, and does not currently provide assignment workflows, role-based access control, mandatory transitions, or approved closure or escalation procedures.

1. **Detection.** Ingestion validation, execution, or matching records a technical condition, boundary outcome, or financial condition with its evidence context.
2. **Surfacing.** Conditions requiring review are made available with their linked source evidence, comparison unit, boundary outcome, and run context. An `Ambiguous Candidate` or `Unmatched / Exception` outcome is surfaced without being reclassified.
3. **Human review.** Finance Operations performs business review and financial investigation, examines the condition and its evidence, records observations, and may identify whether the matter is likely a timing, data, or financial question. Suspected technical input issues remain distinguishable for Data Team technical troubleshooting; no automatic routing or assignment mechanism is defined.
4. **Assessment and classification.** Review may establish that a condition is explained, that a financial discrepancy remains unresolved, or that evidence is insufficient. Classification records proposed dimensions without forcing a conclusion or root cause.
5. **Resolution.** Review may record a human-recorded observation or proposed investigation finding supported by the evidence. A formally authorized or approved conclusion may be recorded only if a future governance decision establishes that authority; MIZAN currently has no approved authority model for confirming findings. Resolution never rewrites source evidence, alters prior run outcomes, or performs a financial action within MIZAN.
6. **Reopening or follow-up.** Conditions may remain open or be revisited when later evidence or a new run provides additional context; no automatic closure or expiry is assumed.

`[Open Question]` Investigation status values, workflow transitions, retained notes, assignment, permissions, closure or escalation procedures, and retention behavior remain unresolved under `OQ-025`, `OQ-006`, and `OQ-016`–`OQ-020`. The lifecycle above is deliberately status-agnostic and interface-neutral so later decisions can be added without overwriting historical records; no specific UI, API, or CLI interaction surface is defined.

---

## 5. Manual Review and Resolution

`[Verified Fact]` Finance Operations performs human review of ambiguous, unmatched, and unresolved cases. MIZAN provides evidence, explicit uncertainty, and recording support; it does not replace human judgment or force a conclusion.

`[Project Decision]` Finance Operations owns business review and financial investigation; the Data Team owns technical input preparation and technical troubleshooting. This responsibility separation does not introduce automatic routing or assignment.

| Review Principle | Required Design Behavior |
| :--- | :--- |
| **Evidence stays visible** | Review presents the preserved source evidence, missing or conflicting evidence markers, comparison-unit composition, and the rule version applied. Reviewers can inspect all candidates in a Candidate Set without ranking. |
| **Human decisions remain distinguishable** | Human observations, assessments, and decisions are recorded as review records referencing the underlying system-generated outcomes, never as edits to those outcomes. |
| **Source evidence is immutable** | Review cannot modify, repair, delete, or replace preserved source files, raw records, or canonical records. Any correction to source data occurs outside MIZAN under separate governance. |
| **Previous outcomes are not silently altered** | Review does not change a recorded boundary disposition or run result. A different outcome or corrected input can only be produced by a new reconciliation run, which is linked to the earlier run rather than overwriting it. |
| **Unresolved states remain honest** | Review may record that a case remains unresolved or that authority or evidence is insufficient. It does not label unverified matters as confirmed loss, error, root cause, or a formally authorized conclusion. |
| **No financial action** | Resolution records findings and decisions only. MIZAN creates no refund, journal entry, adjustment, or source-system write. |

`[Open Question]` The interaction surface, review permissions or role-based access control, assignment workflows, mandatory status transitions, approval authority, and closure or escalation procedures remain unresolved (`OQ-006`, `OQ-016`–`OQ-020`, `OQ-025`). This design defines separation, evidence, and traceability requirements without inventing them or providing a specific UI, API, or CLI interaction surface.

---

## 6. Traceability and History

`[Verified Fact]` Investigation records are MIZAN-derived records that link to, but never replace, the evidence and outcomes they concern.

- **Traceability chain:** Each review record links to the run, input snapshot, rule/configuration version, boundary outcome or technical condition, comparison unit where applicable, canonical records, raw records, source files, and source locations where available.
- **System versus human provenance:** System-generated detections and classifications record their processing origin and version; human review records identify their human origin and the evidence consulted, without assuming a specific user-identity model.
- **Condition versus decision history:** Human-recorded observations, suspected or potential causes, proposed investigation findings, and any formally authorized or approved conclusion (only if a governance authority is established) remain distinguishable over time; later records do not erase earlier recorded observations.
- **Run history:** Later reconciliation runs produce new outcomes under their own snapshot and rule version. Investigations from an earlier run remain preserved and may reference later runs for additional context, while prior runs, outcomes, and review records remain preserved and are never overwritten. Comparison of two retained runs is a separate operation defined in [run-comparison-design.md](./run-comparison-design.md). A comparison result is analytical context for review; it never closes, resolves, or reassigns an investigation.
- **Reporting boundaries:** Reports separate stage processing outcomes, boundary dispositions, financial conditions, technical conditions, and human findings; none may be blended into a single correctness or sign-off claim.

---

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Exception and condition handling | `PR-041`, `PR-042`, `PR-043`, `PR-054` | `BR-005`, `BR-008`, `BR-021` | `CAP-021`, `CAP-023`, `CAP-032` | `ADR-008` (Proposed) |
| §2 Amount, residual, and duplicate-capture conditions | `PR-027`, `PR-040`, `PR-041`, `PR-065` | `BR-004`, `BR-005`, `BR-008` | `CAP-020`, `CAP-021`, `CAP-023` | — |
| §5 Unresolved marking and conceptual distinctions | `PR-046` | `BR-014`, `BR-022` | `CAP-025` | — |
| §3 Investigation evidence | `PR-047`, `PR-049`, `PR-050` | `BR-017` | `CAP-027`, `CAP-028` | `ADR-009` (Proposed) |
| §4 Investigation lifecycle | `PR-052`, `PR-053` | `BR-019` | `CAP-031` | — |
| §5 Manual review and resolution | `PR-052`, `PR-055` | `BR-019`, `BR-020` | `CAP-031`, `CAP-033` | — |
| §6 Traceability and history | `PR-055`, `PR-058` | `BR-018` | `CAP-033`, `CAP-037` | `ADR-010` (Proposed) |

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Exception and Investigation Design | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-025` | Retained investigation status, notes, permissions, assignment, and retention scope remain open. | Evidence context, condition separation, human review records distinguished from system results, and history preservation without a status enum, assignment workflow, or retention period. |
| `OQ-006` | User interaction, investigation presentation, permissions or role-based access control, assignment, and execution interface remain open. | Interface-neutral evidence, review, and traceability capabilities; no UI, CLI, or API is defined. |
| `OQ-004` | Matching rules, candidate criteria, ambiguity criteria, tolerances, and therefore the identity component list used by Run Comparison remain open. Comparison behavior is defined in [run-comparison-design.md](./run-comparison-design.md). | Preserve candidate sets, reasons, unresolved markers, evidence context, and run history without inventing rules, ranking criteria, or consistency classifications. |
| `OQ-012` | Refund, partial-capture, chargeback, and adjustment scope remains open. | Keep refund, adjustment, and unexplained residual conditions distinct; preserve source evidence and avoid classification beyond declared scope. |
| `OQ-016`–`OQ-020`, `OQ-022`, `OQ-023` | Closure authority, approval authority for confirming findings or root causes, correction approval, delayed-payout escalation, refund/chargeback review ownership, timing tolerances, and period cutoff remain open. | Record human observations and proposed findings and preserve unresolved states; do not invent approval policies, confirmed-finding authority, escalation procedures, timing thresholds, or cutoff rules. |

`[Verified Fact]` Proposed taxonomy categories, cause statuses, discrepancy conclusions, and impact dimensions remain provisional pending Project Owner review; referencing them does not approve them.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [physical-database-design.md](./physical-database-design.md)

Domain, architecture, and data architecture:
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Exception and Investigation Design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Clarified that cross-run comparison semantics and reprocessing-inconsistency detection remain provisional under `OQ-004`; distinguished human-recorded observations, suspected causes, proposed findings, and formally authorized conclusions without assuming an authority model; made interface-neutral limitations on assignment, permissions, status transitions, closure/escalation, and UI/API/CLI explicit; preserved responsibility separation without automatic routing. No Open Question or status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Replaced the statement that reprocessing-inconsistency detection is unapproved with the defined comparison operation and its review-only role; narrowed the `OQ-004` effect to the identity component list and tolerances. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
