# MIZAN Documentation Standards

## 1. Purpose

This document defines the mandatory writing, structure, classification, traceability, change-management, and approval standards for all documentation in the **MIZAN** project. Its goal is to ensure that every artifact produced across discovery, domain modeling, product definition, architecture, technical design, testing, and delivery remains accurate, consistent, auditable, and strictly grounded in verified project decisions.

## 2. Scope

**In Scope:**
- All documentation files authored under `docs/` across all documentation domains (`01-business` through `09-delivery`) and root index/governance files.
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
| **Last Updated** | `2026-12-16` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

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
| **Project Decision** | An explicit direction or constraint approved in the project baseline or via an approved decision record in `08-decisions/`. | Follow as binding unless formally superseded by the Project Owner. |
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
| 6 | **Main Content** | Core domain-specific sections, models, rules, or specs. | Never omitted (in ADRs under `08-decisions/`, structured into Context, Decision Drivers, Options, Decision Outcome, and Consequences). |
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
- Keep technical documentation (`04-architecture`, `05-technical-design`, `06-reliability-security`, `07-testing`) precise enough to guide deterministic implementation.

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

Future documents must assign stable, immutable identifiers using the prefixes below. Once an identifier is assigned, it must never be renumbered or reused for another item.

| Artifact Layer | ID Prefix | Format Pattern | Primary Home |
| :--- | :--- | :--- | :--- |
| Business Problem | `BP` | `BP-NNN` (e.g., `BP-001` format) | `01-business/` |
| Business Requirement | `BR` | `BR-NNN` | `01-business/` |
| Product Requirement | `PR` | `PR-NNN` | `03-product/` |
| Architecture Decision | `ADR` | `ADR-NNN` | `08-decisions/` |
| Technical Design Spec / Element | `TD` | `TD-NNN` | `05-technical-design/` |
| Test Scenario / Case | `TC` | `TC-NNN` | `07-testing/` |
| Assumption *(supporting tracker)* | `ASM` | `ASM-NNN` | Document or central register |
| Open Question *(supporting tracker)* | `OQ` | `OQ-NNN` | Document or central register |

#### Traceability Mapping Rules

1. Every `BR-NNN` must cite at least one upstream `BP-NNN`.
2. Every `PR-NNN` must cite at least one upstream `BR-NNN`.
3. Every `ADR-NNN` must state which `BR-NNN`, `PR-NNN`, or architectural driver motivates the decision.
4. Every `TD-NNN` must trace back to supporting `PR-NNN` and governing `ADR-NNN` entries.
5. Every `TC-NNN` must cite the `PR-NNN` or `TD-NNN` it verifies (and any relevant `02-domain/` rules referenced by document section until domain identifier conventions are resolved under `OQ-001`).

*(Note: Per task scope, no concrete requirements or populated requirement IDs are defined in this standards document.)*

### 5.7 Change Management

Documentation evolves iteratively during discovery and implementation under strict control:

1. **Updating Approved Decisions:**
   - Approved project decisions and `Approved` documents must never be modified silently.
   - Minor clarifications that do not alter meaning require a logged entry in `Change History` and Project Owner review.
   - Material changes to an approved decision require creating a new proposal or a new superseding ADR in `08-decisions/`.
2. **Recording Superseded Decisions:**
   - When an existing decision or document is replaced, its `Status` must be updated to `Superseded`.
   - The document must include a prominent reference to the superseding document/ADR, and its original content must remain intact for historical auditability.
3. **Identifying Conflicting Documentation:**
   - When two documents contradict one another or diverge from the project baseline in [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md), the conflict must be surfaced immediately as an `Open Question` (or conflict note in both documents) and escalated to the Project Owner.
   - Contributors must not quietly pick one conflicting statement over another without documenting the resolution.
4. **Propagating Changes to Dependent Documents:**
   - Before editing a foundational document (`01-business`, `02-domain`, `03-product`, `08-decisions`), authors must check downstream dependencies in [DOCUMENTATION_INDEX.md](./DOCUMENTATION_INDEX.md).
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
- `[Open Question][OQ-002]` Should empty domain subdirectories (`01-business/` through `09-delivery/`) remain untracked in Git until their first documents are authored, or should repository tracking rules be specified later by the Project Owner?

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
