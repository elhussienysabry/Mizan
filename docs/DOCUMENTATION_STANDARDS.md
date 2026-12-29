# MIZAN Documentation Standards

## 1. Purpose

This document defines the mandatory writing, structure, classification, traceability, change-management, and approval standards for all documentation in the **MIZAN** project. Its goal is to ensure that every artifact produced across discovery, domain modeling, product definition, architecture, technical design, testing, and delivery remains accurate, consistent, auditable, and strictly grounded in verified project decisions.

## 2. Scope

**In Scope:**
- All documentation files authored under `docs/` across all documentation domains (`01-business` through `10-delivery`) and root index/governance files.
- Standards for distinguishing verified statements from assumptions, open questions, and decisions.
- End-to-end traceability conventions linking business problems through verification tests.
- Change control and project-owner approval rules.

**Out of Scope:**
- Application source code, Python modules, database migrations, API implementations, Dockerfiles, or synthetic dataset generation scripts.
- Project-specific business requirements, domain rules, or technical designs (these belong in their respective domain directories once discovery progresses).

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Project Phase** | `Documentation and Discovery Phase` |
| **Last Updated** | `2026-12-22` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

> `[Verified Fact]` **Re-review required.** This document was revised on `2026-12-19` after approval, to correct identifier homes and to record actual identifier usage, and revised again on `2026-12-22` to correct legacy folder-path references and the scope wording. No rule was weakened, and no new identifier was created. Project Owner re-review is required to confirm the revisions (§8).

## 4. Context

`[Verified Fact]` MIZAN is currently in its **Documentation and Discovery Phase**, modeling a fictional enterprise scenario (**Northstar Commerce**, a fictional mid-sized Egyptian B2C e-commerce company) using initial synthetic financial data. `[Project Decision]` Its baseline product direction is a **Financial Reconciliation & Investigation Engine**. Because the project models a fictional scenario without real-world discovery artifacts, strict discipline is required to prevent fabricated company facts, unverified assumptions, or undocumented architectural decisions from entering downstream specifications.

---

## 5. Main Content

### 5.1 Documentation Principles

All MIZAN documentation must adhere to the following core principles:

1. **Business understanding must precede technical design.** No architecture or implementation specification may be finalized without clear linkage to business context and operational need.
2. **Domain concepts must be defined before implementation.** Financial reconciliation entities, matching semantics, and exception classifications must be unambiguously defined prior to building schemas or code.
3. **Requirements must be traceable to business problems.** Every functional or product requirement must trace back to an identified business problem or objective.
4. **Architecture decisions must have explicit rationale and trade-offs.** Material architectural and technical choices must explain context, alternatives considered, rationale, and consequences.
5. **Technical claims must be supported by evidence where appropriate.** Performance, integrity, correctness, or compatibility claims must be backed by measurable reasoning, specifications, or verification plans rather than assertions.
6. **Documentation must describe the intended system, not pretend that unimplemented functionality already exists.** Proposed capabilities must always be framed as planned or intended until implemented and verified.

### 5.2 Documentation Integrity Rules

Contributors and agents must enforce these ten integrity rules across every document:

1. Do not fabricate company facts about Northstar Commerce.
2. Clearly distinguish fictional scenario details from real-world facts.
3. Do not invent stakeholder interview results.
4. Do not invent business requirements or KPIs.
5. Do not assume every financial discrepancy has a known explanation.
6. Do not describe proposed functionality as implemented functionality.
7. Do not introduce new technologies without explaining their necessity.
8. Do not claim that MIZAN is novel or superior to existing reconciliation products.
9. Preserve unresolved questions for later discovery.
10. Keep documents consistent with the approved project baseline recorded in [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md).

### 5.3 Facts, Assumptions, and Decisions

Every important statement in MIZAN documentation must be clearly distinguishable as one of the following five categories:

| Classification | Definition | Authoring Rule |
| :--- | :--- | :--- |
| **Verified Fact** | A statement directly confirmed by the project brief, inspected workspace state, or explicit verified input from the Project Owner. | State plainly and cite source if non-obvious. Never label fictional scenario inventions as verified real-world facts. |
| **Project Decision** | An explicit direction or constraint approved in the project baseline or via an approved decision record (ADRs are held in [architecture-decisions.md](./04-architecture/architecture-decisions.md); review and approval records in `09-decisions/`). | Follow as binding unless formally superseded by the Project Owner. |
| **Assumption** | A working premise adopted temporarily to continue analysis where verified confirmation does not yet exist. | **Never present an assumption as a verified fact.** Explicitly label it as an `Assumption`, state why it is used, and identify what would invalidate it. |
| **Open Question** | An unknown detail, ambiguity, or unresolved choice requiring discovery or Project Owner input. | **When a statement is not yet known, preserve it as an open question rather than inventing an answer.** |
| **Out of Scope** | A capability, system, workflow, or phase intentionally excluded from the current boundary or project target. | State exclusions explicitly so readers do not infer unsupported capabilities. |

When labeling inline statements or table entries, use explicit prefixes such as `[Verified Fact]`, `[Project Decision]`, `[Assumption]`, `[Open Question]`, or `[Out of Scope]`, or organize items inside dedicated classification columns.

### 5.4 Standard Document Structure

Every substantive MIZAN document should follow the nine-section structure below:

| Order | Section | Purpose | May Be Omitted When |
| :---: | :--- | :--- | :--- |
| 1 | **Title** | Clear, descriptive document heading (`# Title`). | Never omitted. |
| 2 | **Purpose** | Concise statement of why the document exists. | Never omitted. |
| 3 | **Scope** | Explicit in-scope and out-of-scope boundaries. | May be brief or combined with Purpose only in short reference notes; never omitted in formal specs. |
| 4 | **Status** | Current lifecycle status, phase, date, and approval state. | Never omitted. |
| 5 | **Context** | Background, upstream drivers, and dependencies. | May be omitted in pure index/reference lookups when Purpose and Scope provide complete framing. |
| 6 | **Main Content** | Core domain-specific sections, models, rules, or specs. | Never omitted (in ADRs under `04-architecture/architecture-decisions.md`, structured into Context, Decision Drivers, Options, Decision Outcome, and Consequences). |
| 7 | **Assumptions and Open Questions** | Explicit register of document-specific assumptions and open questions. | May be omitted only if explicitly inapplicable; if none exist, prefer stating `"None identified at this time"` rather than silently dropping the section. |
| 8 | **References** | Relative links to upstream, peer, and dependent documents. | May be omitted only for standalone documents with zero external or workspace references. |
| 9 | **Change History** | Chronological log of revisions, dates, authors, and summaries. | Never omitted on governed documents. |

### 5.5 Writing Standards

All MIZAN documentation must follow these writing standards:

- Use clear, professional English.
- Prefer precise terminology over vague descriptions.
- Define domain-specific terms before relying on them (ultimately anchored in `02-domain/`).
- Avoid unnecessary repetition across documents; reference canonical sources instead of duplicating content.
- Use tables when they improve clarity (e.g., comparisons, status matrices, field definitions, traceability mappings).
- Use Mermaid diagrams when they clarify workflows, data flows, state transitions, or dependencies.
- Keep business documentation (`01-business`, `02-domain`, `03-product`) understandable to non-engineers such as Finance Operations.
- Keep technical documentation (`04-architecture/`, `05-data-architecture/`, `06-technical-design/`, `07-reliability-security/`, `08-testing/`) precise enough to guide deterministic implementation.

### 5.6 Traceability

MIZAN documentation enforces end-to-end traceability along the following chain:

```mermaid
flowchart LR
    BP["Business Problems"] --> BR["Business Requirements"]
    BR --> PR["Product Requirements"]
    PR --> ADR["Architecture Decisions"]
    ADR --> TD["Technical Design"]
    TD --> TC["Tests"]
```

#### Identifier Convention

Documents must assign stable, immutable identifiers using the prefixes below. Once an identifier is assigned, it must never be renumbered or reused for another item.

| Artifact Layer | ID Prefix | Format Pattern | Primary Home |
| :--- | :--- | :--- | :--- |
| Business Problem | `BP` | `BP-NNN` (e.g., `BP-001` format) | `01-business/` |
| Business Requirement | `BR` | `BR-NNN` | `01-business/` |
| Product Requirement | `PR` | `PR-NNN` | `03-product/` |
| Architecture Decision | `ADR` | `ADR-NNN` | `04-architecture/architecture-decisions.md` (see note below) |
| Technical Design Spec / Element | `TD` | `TD-NNN` | `06-technical-design/` *(not adopted — see §5.6.1)* |
| Test Scenario / Case | `TC` | `TC-NNN` | `08-testing/` *(not adopted — see §5.6.1)* |
| Assumption *(supporting tracker)* | `ASM` | `ASM-NNN` | Central register and document registers |
| Open Question *(supporting tracker)* | `OQ` | `OQ-NNN` | Central register and document registers |

`[Verified Fact]` **Identifier home corrections.** The table above records the aligned homes. Earlier entries referred to legacy directory names that do not exist, and are corrected as follows:

- `ADR` records are maintained in [architecture-decisions.md](./04-architecture/architecture-decisions.md), not in a separate decisions folder. The approved folder structure includes `09-decisions/` for review and approval records; moving the ADR records into it remains a Project Owner decision, not resolved here.
- `TD` records have no home, because the legacy `05-technical-design/` directory does not exist; the technical design documents live in `06-technical-design/`.

#### 5.6.1 Actual Identifier Usage in This Repository

`[Verified Fact]` The table below records the identifier usage verified on `2026-12-19`. No identifier was created, renumbered, or reused during this check.

| Prefix | Used? | Range and Home | Notes |
| :--- | :---: | :--- | :--- |
| `BP` | Yes | `BP-001`–`BP-017` in `01-business/pain-points-and-business-problems.md` | Three-digit, no gaps. |
| `BR` | Yes | `BR-001`–`BR-023` in `01-business/business-requirements.md` | Three-digit, no gaps. |
| `PR` | Yes | `PR-001`–`PR-070` in `03-product/product-requirements.md` | Three-digit, no gaps. |
| `CAP` | Yes | `CAP-001`–`CAP-039` in `03-product/product-scope-and-mvp.md` | Document-local capability label; three-digit. No registered Open Question governs a project-wide capability convention. |
| `UN` | Yes | `UN-001`–`UN-014` in the product documents | Document-local comparison-unit type label; three-digit. Not a project-wide identifier. |
| `ADR` | Yes | `ADR-001`–`ADR-010` in `04-architecture/architecture-decisions.md` | Home differs from this table's earlier entry. `ADR-001`–`ADR-005` recorded; `ADR-006` and `ADR-007` Accepted (`2026-12-29`); `ADR-008`–`ADR-010` Proposed. |
| `ASM` | Yes | `ASM-001`–`ASM-015` in `01-business/assumptions-and-constraints.md` | `ASM-003` is retained as superseded; no gap, no reuse. |
| `OQ` | Yes | `OQ-001`–`OQ-027` in `01-business/assumptions-and-constraints.md` | Three-digit, no gaps; all open. |
| `PD` | Yes | `PD-01`–`PD-13` in `01-business/assumptions-and-constraints.md` | **Two-digit**, document-local Project Decision label. |
| `CN` | Yes | `CN-01`–`CN-11` in `01-business/assumptions-and-constraints.md` | **Two-digit**, document-local Constraint label. |
| `BG` | Yes | `BG-001`–`BG-006` in `01-business/business-goals-and-kpis.md` | Provisional labels; official convention open under `OQ-026`. |
| `KPI` | Yes | `KPI-001`–`KPI-012` in `01-business/business-goals-and-kpis.md` | Provisional labels; official convention open under `OQ-026`. |
| `TD` | **No** | — | No document uses a `TD-NNN` identifier. The 14 technical design documents are identified by filename and section (§). |
| `TC` | **No** | — | No document uses a `TC-NNN` identifier. Verification is specified as named areas, invariant rows, and scenario rows in `06-technical-design/testing-strategy-and-technical-verification.md` and the `08-testing/` documents. |

`[Verified Fact]` **Two numbering widths coexist.** `PD`/`CN` use two digits; every other prefix uses three. This is a real inconsistency, and it is preserved: renumbering existing identifiers is prohibited. A future convention should state the width explicitly, and the existing two-digit labels should be grandfathered rather than rewritten.

#### 5.6.2 Recommended Convention Position (Requires Project Owner Approval)

`[Open Question]` Two questions cannot be decided by a contributor. This section states them, their impact, and a recommendation. Neither is a decision, and neither is a new identifier.

| # | Question | Impact | Recommended Position |
| :---: | :--- | :--- | :--- |
| **I-1** | Must technical design elements carry `TD-NNN` identifiers, or may a technical design element be cited by document filename plus section? | Introducing `TD-NNN` means creating and maintaining identifiers for 14 documents and their sections, and back-filling traceability. Keeping filename plus section keeps traceability readable and already works; see the `Upstream Traceability` tables in the technical design documents. | **Document the deviation.** Cite technical design elements by filename and section, and do not introduce `TD-NNN`. Record the deviation here rather than silently running two conventions. |
| **I-2** | Must test scenarios carry `TC-NNN` identifiers in `08-testing/`? | The current testing strategy and verification documents define verification areas, invariant rows, and comparison scenarios without identifiers. Identifiers become valuable when test cases are tracked over time. | **Adopt `TC-NNN` only if the Project Owner decides to introduce them in `08-testing/`**, and keep the current verification areas as the stable reference until then. |

`[Verified Fact]` Until the Project Owner decides, this standards document records the deviation in §5.6.1 and does not create, renumber, or retire any identifier.

#### Traceability Mapping Rules

1. Every `BR-NNN` must cite at least one upstream `BP-NNN`.
2. Every `PR-NNN` must cite at least one upstream `BR-NNN`.
3. Every `ADR-NNN` must state which `BR-NNN`, `PR-NNN`, or architectural driver motivates the decision.
4. Every technical design element must trace back to supporting `PR-NNN` and governing `ADR-NNN` entries. Until `TD-NNN` is decided (§5.6.2), a technical design element is cited by document filename plus section.
5. Every verification area or test scenario must cite the `PR-NNN` or technical design element it verifies (and any relevant `02-domain/` rules referenced by document section until domain identifier conventions are resolved under `OQ-001`). Until `TC-NNN` is decided (§5.6.2), verification is cited by document filename plus section.

*(Note: Per task scope, no concrete requirements or populated requirement IDs are defined in this standards document.)*

### 5.7 Change Management

Documentation evolves iteratively during discovery and implementation under strict control:

1. **Updating Approved Decisions:**
   - Approved project decisions and `Approved` documents must never be modified silently.
   - Minor clarifications that do not alter meaning require a logged entry in `Change History` and Project Owner review.
   - Material changes to an approved decision require creating a new proposal or a new superseding ADR in `04-architecture/architecture-decisions.md`.
2. **Recording Superseded Decisions:**
   - When an existing decision or document is replaced, its `Status` must be updated to `Superseded`.
   - The document must include a prominent reference to the superseding document/ADR, and its original content must remain intact for historical auditability.
3. **Identifying Conflicting Documentation:**
   - When two documents contradict one another or diverge from the project baseline in [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md), the conflict must be surfaced immediately as an `Open Question` (or conflict note in both documents) and escalated to the Project Owner.
   - Contributors must not quietly pick one conflicting statement over another without documenting the resolution.
4. **Propagating Changes to Dependent Documents:**
   - Before editing a foundational document (`01-business`, `02-domain`, `03-product`; decision records in `09-decisions/`, and ADRs in `04-architecture/architecture-decisions.md`), authors must check downstream dependencies in [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md).
   - Affected downstream documents must be flagged as requiring review (`Under Review` or updated `Draft`), have their references/traceability verified, and record the impact in `Change History`.

### 5.8 Review and Approval

All MIZAN documents follow a six-state lifecycle defined in [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md):

```mermaid
flowchart LR
    P["Planned"] --> IP["In Progress"]
    IP --> D["Draft"]
    D --> UR["Under Review"]
    UR --> A["Approved"]
    UR --> D
    A --> S["Superseded"]
```

| Role | Permitted Actions | Prohibited Actions |
| :--- | :--- | :--- |
| **Coding / Documentation Agent** | Inspect workspace; author `In Progress` and `Draft` documents; propose updates (`Under Review`); identify conflicts, assumptions, and open questions; update references and change logs. | Must **never** mark a document `Approved` on behalf of the Project Owner; must **never** approve project decisions or silently override baseline commitments. |
| **Project Owner** | Review drafts; resolve open questions; accept or reject proposals; grant final `Approved` status; authorize supersession of prior baseline decisions. | N/A (Final approval authority). |

---

## 6. Assumptions and Open Questions

- `[Open Question][OQ-001]` **Domain Traceability Convention (Unresolved):** Should domain-level definitions and matching rules in `02-domain/` receive a dedicated traceability identifier prefix (for example, a domain-rule prefix such as `DR-NNN`) between `BR-NNN` and `PR-NNN`, or be referenced via `02-domain/` document sections? No new domain identifier convention has been introduced; adoption requires explicit evaluation and approval by the Project Owner.
- `[Open Question][OQ-002]` Should empty domain subdirectories (`01-business/` through `10-delivery/`) remain untracked in Git until their first documents are authored, or should repository tracking rules be specified later by the Project Owner?

---

## 7. References

- [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md) — Central navigation index, documentation roadmap, status definitions, and project decision baseline.

---

## 8. Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Initial creation of `docs/DOCUMENTATION_STANDARDS.md` establishing documentation principles, integrity rules, epistemic classifications, standard structure, writing standards, traceability conventions, change management, and review/approval lifecycle. |
| `2026-12-16` | `Draft` | Documentation / Coding Agent | Refined Context epistemic distinction (`Verified Fact` vs. `Project Decision`), clarified Rule 5 in Traceability Mapping so no unapproved domain identifier prefix is assumed, and clarified `OQ-001` to keep any `DR-NNN` convention unresolved pending Project Owner evaluation and approval. |
| `2026-12-16` | `Approved` | Project Owner | Approved `docs/DOCUMENTATION_STANDARDS.md` as the governing documentation standards baseline for MIZAN. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: corrected the `ADR` home to `04-architecture/architecture-decisions.md` and the technical design home to `06-technical-design/`; marked `TD-NNN` and `TC-NNN` as not adopted; added §5.6.1 recording actual identifier usage (ranges, homes, two-digit `PD`/`CN` versus three-digit others, no gaps, no reuse) and §5.6.2 stating the two convention questions with recommendations, pending Project Owner approval. No identifier was created, renumbered, or retired, and no Open Question status changed. Project Owner re-review required. |
| `2026-12-22` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Documentation reconciliation. Corrected remaining legacy folder-path references in §2, §5.6.1 (`07-testing/` to `08-testing/`), §5.6.2 I-2 (`07-testing/` to `08-testing/`), §5.7 (ADR home `04-architecture/architecture-decisions.md`; foundational-document list includes `09-decisions/`), and §6 `OQ-002` folder range (`01-business/` through `10-delivery/`). No identifier was created, renumbered, retired, or redefined; `TC-NNN` remains unadopted, `OQ-002` remains open, and approval metadata is unchanged. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
