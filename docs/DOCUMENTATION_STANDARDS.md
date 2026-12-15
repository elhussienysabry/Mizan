# MIZAN Documentation Standards & Governance Rules

| Field | Value |
| :--- | :--- |
| **Document ID** | `MIZAN-GOV-002` |
| **Title** | MIZAN Documentation Standards & Governance Rules |
| **Version** | `0.1.0` |
| **Status** | `DRAFT` |
| **Project Phase** | `DISCOVERY / DOCUMENTATION PHASE` |
| **Last Updated** | `2026-12-15` |
| **Purpose** | Establish binding conventions for document structure, metadata, naming, stable identifiers, epistemic classification, decision records, cross-referencing, and assumption/open-question tracking across the MIZAN documentation workspace. |
| **Scope** | Applies to all Markdown documents, diagrams, and registers created under `docs/`. Excludes application source code, database migrations, APIs, and runtime artifacts, which are strictly out of scope during the current documentation phase. |
| **References** | [MIZAN-GOV-001: MIZAN Documentation Index & Workspace Roadmap](./DOCUMENTATION_INDEX.md) |

---

## 1. Foundational Documentation Principles

`[FACT]` MIZAN is a new Financial Data Reconciliation Engine designed around a fictional enterprise case study (**Northstar Commerce**, a mid-sized B2C e-commerce company operating in Egypt). Its mission is to reconcile financial transactions across independent systems, detect discrepancies, classify exceptions using explicit business rules, and provide traceable evidence for investigation.

`[FACT]` The project is currently in the **DISCOVERY / DOCUMENTATION PHASE**.

All documents authored in this workspace MUST obey the following foundational governance rules:

1. **Case-Study Integrity:** Treat Northstar Commerce strictly as a fictional enterprise case study. Never present hypothetical operational details as verified company facts.
2. **Prohibition on Fabricated Evidence:** Never invent real company statistics, transaction volumes, revenue figures, gateway fee schedules, settlement timelines, or legal/regulatory claims. Any illustrative numbers used in future examples or test cases MUST be explicitly labeled as `SYNTHETIC EXAMPLE`.
3. **Professional English:** All documentation MUST be written in clear, unambiguous, professional English. Terminology MUST align with the Domain Glossary once established in `02-domain/`.
4. **Documentation-Only Boundary:** During the Discovery / Documentation Phase, contributors MUST NOT implement application code, database migrations, APIs, Docker services, or executable application modules.
5. **Single Source of Truth & Traceability:** Every requirement, domain rule, architectural constraint, assumption, open question, and decision MUST have a stable identifier and link cleanly to its upstream rationale and downstream verification.

---

## 2. Epistemic Classification Standard

`[DECISION]` To prevent undocumented assumptions from hardening into false specifications, every substantive statement in MIZAN documentation MUST be distinguishable using the five canonical epistemic labels below:

| Tag | Meaning | Usage & Validation Requirement |
| :--- | :--- | :--- |
| `[FACT]` | A statement explicitly established in the project charter, verified stakeholder input, or observed repository evidence. | Must reflect directly provided or verified information. Do not extrapolate beyond what is stated. |
| `[ASSUMPTION]` | A working hypothesis adopted to unblock analysis or modeling when verified facts are unavailable. | MUST carry an `ASM-NNN` identifier, state its rationale and impact if wrong, and link to a validation path or Open Question. |
| `[INFERENCE]` | A logical conclusion derived strictly from stated `[FACT]` or `[ASSUMPTION]` entries. | MUST cite the underlying premises (e.g., `Inferred from [FACT] Conservative matching policy and ASM-003`). Never label an inference as a `[FACT]`. |
| `[OPEN QUESTION]` | An unresolved ambiguity, missing domain detail, or unmade design choice requiring stakeholder input or investigation. | MUST carry an `OQ-NNN` identifier and be logged in the Assumptions & Open Questions register. |
| `[DECISION]` | An explicit product, domain, architectural, or governance commitment chosen by the project team. | Significant commitments MUST be backed by an Architecture/Product Decision Record (`MIZAN-ADR-NNN`) in `08-decisions/`. |

### Formatting Guidance

- Apply tags inline at the start of list items, paragraphs, or callout notes (e.g., `` `[ASSUMPTION][ASM-001]` ... ``) or in dedicated **Epistemic Status** table columns.
- When a document section is purely structural (such as formatting rules), state `[DECISION]` at the rule level rather than cluttering every sentence redundantly.

---

## 3. Naming Conventions

### 3.1 Directory Naming

`[FACT]` Top-level documentation areas under `docs/` use two-digit numeric prefixes paired with lowercase `kebab-case` names:

```text
docs/
  01-business/
  02-domain/
  03-product/
  04-architecture/
  05-technical-design/
  06-reliability-security/
  07-testing/
  08-decisions/
  09-delivery/
```

`[DECISION]` No additional top-level numbered areas may be added without updating `[MIZAN-GOV-001](./DOCUMENTATION_INDEX.md)` and this standard.

### 3.2 File Naming

`[DECISION]` File names follow deterministic patterns by role:

| File Category | Location | Naming Pattern | Example |
| :--- | :--- | :--- | :--- |
| Root governance files | `docs/` | `UPPER_SNAKE_CASE.md` | `DOCUMENTATION_INDEX.md` |
| Area documents | `01-business/` through `07-testing/`, `09-delivery/` | `<NNN>-<kebab-case-slug>.md` | `001-business-context.md` |
| Decision records | `08-decisions/` | `ADR-<NNN>-<kebab-case-slug>.md` | `ADR-001-modular-monolith.md` |
| Embedded diagram/supporting assets (future) | Local `assets/` under area or `docs/assets/` | `<DOC-ID>-<kebab-case-slug>.<ext>` | `MIZAN-ARC-001-module-map.png` |

Rules:
- `<NNN>` is a zero-padded three-digit sequence (`001`–`999`) unique within each area directory.
- Slugs MUST use lowercase ASCII letters, digits, and single hyphens (`-`) only—no spaces or underscores in area filenames.
- Prefer Mermaid diagrams embedded directly inside Markdown documents over binary image files whenever possible.

### 3.3 Stable Document IDs

`[DECISION]` Every document MUST have a globally unique, immutable Document ID matching:

```text
MIZAN-<AREA>-<NNN>
```

| Area Code | Directory | Scope |
| :--- | :--- | :--- |
| `GOV` | `docs/` (root) | Documentation workspace governance and master index |
| `BIZ` | `01-business/` | Case study context, operations, business requirements, central registers |
| `DOM` | `02-domain/` | Financial reconciliation domain model, rules, taxonomy, glossary |
| `PRD` | `03-product/` | Product scope, functional/non-functional requirements, UX flows |
| `ARC` | `04-architecture/` | Modular Monolith architecture, boundaries, pipelines, topologies |
| `TEC` | `05-technical-design/` | Logical schemas, ingestion contracts, matching & evidence specs |
| `REL` | `06-reliability-security/` | Integrity invariants, security, privacy, auditability |
| `TST` | `07-testing/` | Test strategy, reconciliation edge-case scenarios, golden datasets |
| `ADR` | `08-decisions/` | Architecture and Product Decision Records |
| `DEL` | `09-delivery/` | Roadmaps, phase gates, risk registers, readiness checklists |

Rule: Once assigned, a Document ID MUST NEVER be reused or reassigned to a different topic, even if the original document is `DEPRECATED` or `SUPERSEDED`.

---

## 4. Document Metadata Standard

`[DECISION]` Every document in `docs/` MUST begin with an H1 title followed immediately by a standardized Metadata Table containing all required fields.

### Required Fields

1. **Document ID:** Stable identifier (`MIZAN-<AREA>-<NNN>`).
2. **Title:** Human-readable title matching the H1 heading.
3. **Version:** Semantic version string (`MAJOR.MINOR.PATCH`).
4. **Status:** Document lifecycle status (see Section 5.2).
5. **Project Phase:** Current project-level phase (currently `DISCOVERY / DOCUMENTATION PHASE`).
6. **Last Updated:** ISO 8601 calendar date (`YYYY-MM-DD`).
7. **Purpose:** Concise explanation of why the document exists and what problem it solves.
8. **Scope:** Explicit statement of what is included and what is intentionally excluded.
9. **References:** Stable Document IDs and relative links to related documents (write `None` only if no applicable references exist).

### Canonical Document Header Template

```markdown
# <Document Title>

| Field | Value |
| :--- | :--- |
| **Document ID** | `MIZAN-<AREA>-<NNN>` |
| **Title** | <Document Title> |
| **Version** | `0.1.0` |
| **Status** | `DRAFT` |
| **Project Phase** | `DISCOVERY / DOCUMENTATION PHASE` |
| **Last Updated** | `YYYY-MM-DD` |
| **Purpose** | <Concise statement of document purpose.> |
| **Scope** | <In-scope boundaries and explicit exclusions.> |
| **References** | [MIZAN-GOV-001: Documentation Index](../DOCUMENTATION_INDEX.md) |
```

*(Adjust relative link paths according to document depth, e.g., `./DOCUMENTATION_INDEX.md` at root or `../DOCUMENTATION_INDEX.md` inside an area directory.)*

---

## 5. Status Values

`[DECISION]` MIZAN separates **Project Phase** (the macro stage of the project) from **Document Status** (the maturity of an individual artifact).

### 5.1 Project Phase Values

| Project Phase | Meaning |
| :--- | :--- |
| `DISCOVERY / DOCUMENTATION PHASE` | Current baseline phase. Establishing governance, business context, domain rules, product specs, architecture, and verification plans without writing application code. |
| `DESIGN / VALIDATION PHASE` | Formal cross-review of baseline architecture, technical specifications, and synthetic test scenarios prior to implementation sign-off. |
| `IMPLEMENTATION PHASE` | Building the Modular Monolith Local Developer Tool against approved specifications. |
| `VERIFICATION / RELEASE PHASE` | Validating implementation against synthetic datasets, acceptance criteria, and readiness gates. |
| `MAINTENANCE / ARCHIVED` | Post-delivery maintenance or archived case-study state. |

### 5.2 Document Lifecycle Status Values

| Status | Meaning | Transition Criteria |
| :--- | :--- | :--- |
| `DRAFT` | Authoring in progress; may contain open questions or unreviewed sections. | Default status on document creation (`0.1.0`+). |
| `IN REVIEW` | Author considers the version complete enough for peer/architectural review. | All mandatory sections populated; open questions explicitly tagged. |
| `APPROVED` | Reviewed and accepted as an authoritative baseline for downstream work. | Review completed; major `0.x` drafts promoted to `1.0.0` (or confirmed baseline). Note: `APPROVED` does **not** convert `[ASSUMPTION]` items inside the doc into `[FACT]` items. |
| `SUPERSEDED` | Replaced by a newer document covering the same or evolved responsibility. | Must record `Superseded by: MIZAN-<AREA>-<NNN>` in References/Status notes. |
| `DEPRECATED` | No longer applicable and not directly replaced; retained for historical audit. | Must include deprecation rationale and effective date. |

### 5.3 Index-Only Planning Status

In `[MIZAN-GOV-001](./DOCUMENTATION_INDEX.md)`, future documents that do not yet exist on disk MUST be labeled `PLANNED` so readers never mistake reserved IDs for created files.

---

## 6. Requirement & Rule Identifiers

`[DECISION]` To support strict end-to-end traceability from business goals through verification tests, numbered items across areas MUST use typed prefixes:

| Prefix | Artifact Type | Home Area | Example |
| :--- | :--- | :--- | :--- |
| `BR-NNN` | Business Requirement / Objective | `01-business/` | `BR-001` |
| `DR-NNN` | Domain / Business Classification Rule | `02-domain/` | `DR-004` |
| `FR-NNN` | Functional Requirement | `03-product/` | `FR-012` |
| `NFR-NNN` | Non-Functional Requirement | `03-product/` / `06-reliability-security/` | `NFR-003` |
| `SDR-NNN` | Synthetic Data Requirement | `03-product/` / `05-technical-design/` | `SDR-002` |
| `TC-NNN` | Test Case / Verification Scenario | `07-testing/` | `TC-015` |
| `ASM-NNN` | Tracked Assumption | Central Register + inline | `ASM-001` |
| `OQ-NNN` | Tracked Open Question | Central Register + inline | `OQ-003` |

### Requirement Authoring Rules

1. **Immutability:** Once an ID (`BR-001`, `DR-002`, etc.) is assigned, it MUST NEVER be renumbered or reused if removed; mark retired items as `[DEPRECATED]` or `[SUPERSEDED]`.
2. **Epistemic Clarity:** Every requirement or rule MUST indicate whether it derives from a `[FACT]`, `[ASSUMPTION]`, or `[DECISION]`.
3. **Traceability Attributes:** When defined in specification tables, each requirement SHOULD include: `ID`, `Title/Statement`, `Epistemic Basis`, `Source/Parent ID`, `Priority` (e.g., `MUST` / `SHOULD` / `MAY` per RFC 2119 style), and `Verification Target` (`TC-NNN` once created).

---

## 7. Architecture & Product Decision Records (ADRs)

`[DECISION]` Significant architectural, domain-policy, product-scope, and governance choices MUST be documented in `08-decisions/` using the `MIZAN-ADR-NNN` format.

### 7.1 ADR Status Lifecycle

ADRs use a specialized decision status vocabulary inside the standard Metadata Table's `Status` field:

| ADR Status | Meaning |
| :--- | :--- |
| `PROPOSED` | Under discussion; alternatives and trade-offs are documented, awaiting approval. |
| `ACCEPTED` | Formally adopted as a project commitment (`[DECISION]`). |
| `REJECTED` | Considered and explicitly not chosen; preserved to prevent revisiting settled debates. |
| `SUPERSEDED` | Previously `ACCEPTED`, now replaced by a newer ADR (must cite `MIZAN-ADR-XXX`). |
| `DEPRECATED` | No longer relevant due to changed project scope. |

### 7.2 Mandatory ADR Structure

Every ADR (`08-decisions/ADR-<NNN>-<slug>.md`) MUST contain:

1. **Standard Metadata Header** (Section 4) with `Document ID: MIZAN-ADR-<NNN>`.
2. **Context and Problem Statement:** Clear separation of `[FACT]`, `[ASSUMPTION]`, and `[OPEN QUESTION]` inputs driving the decision.
3. **Decision Drivers:** Key constraints, quality attributes, or business needs (referencing `BR-NNN` / `NFR-NNN` where applicable).
4. **Considered Options:** At least two concrete alternatives, with objective pros and cons for each.
5. **Decision Outcome:** Explicit `[DECISION]` statement naming the chosen option and justification.
6. **Consequences:** Positive, negative, and neutral consequences, plus operational or technical risks introduced.
7. **Traceability & Follow-Up:** Affected documents, impacted requirements/rules, and any `OQ-NNN` items resolved or newly created.

`[INFERENCE]` Even foundational commitments provided in the initial project identity (Modular Monolith, Conservative Matching Policy, Local Developer Tool initial target, Synthetic Financial Data strategy) benefit from baseline ADRs (`MIZAN-ADR-001` through `MIZAN-ADR-004`) so their scope boundaries, trade-offs, and future evolution conditions are formally recorded.

---

## 8. Cross-Referencing Rules

`[DECISION]` Clear, unbroken cross-referencing preserves navigability as the documentation grows.

1. **Always Include Both ID and Relative Link for Existing Docs:**
   - Correct: `See [MIZAN-GOV-001: Documentation Index](./DOCUMENTATION_INDEX.md).`
   - Incorrect: `See the index file.` or `See /docs/DOCUMENTATION_INDEX.md` (avoid absolute machine paths).
2. **Never Create Broken Links to Uncreated Documents:**
   - When referencing a future document that is still `PLANNED`, cite its reserved Document ID and working title as plain text with `(Planned)`—do **not** wrap it in a Markdown link to a non-existent file.
   - Example: `` `MIZAN-DOM-003: Conservative Matching & Reconciliation Rules (Planned)` ``.
3. **Inline Identifier References:**
   - Cite granular items using exact IDs in code/bracket notation (e.g., `Per DR-002 and MIZAN-ADR-002`, `Blocked by OQ-006`, `Relies on ASM-003`).
4. **Bidirectional Synchronization:**
   - Whenever an ADR supersedes or modifies an architecture, domain, or product document, both the ADR and the affected document's `References` / status notes MUST be updated in the same documentation change.

---

## 9. Tracking Assumptions & Open Questions

`[DECISION]` Because MIZAN models a fictional enterprise case study in early discovery, unverified assumptions and unresolved questions MUST be systematically surfaced, owned, and resolved rather than buried in prose.

### 9.1 Assumptions (`ASM-NNN`)

- **Inline Declaration:** Flag any assumption directly where used with `[ASSUMPTION][ASM-NNN]`.
- **Central Register:** Log every `ASM-NNN` in the central Assumptions & Open Questions Register (`MIZAN-GOV-001` initially during bootstrap; migrated to `MIZAN-BIZ-004` once `01-business/` is authored).
- **Mandatory Fields:**

| Field | Description |
| :--- | :--- |
| `ID` | Immutable identifier `ASM-NNN` |
| `Statement` | Precise, falsifiable assumption statement |
| `Area / Impacted Docs` | Affected documentation area(s) and Document IDs |
| `Rationale` | Why this working assumption is needed now |
| `Impact if Wrong` | What breaks or must be redesigned if disproved |
| `Validation Path` | How/when the assumption will be verified or bounded |
| `Status` | `OPEN` \| `VALIDATED` \| `INVALIDATED` \| `CONVERTED TO DECISION` |

### 9.2 Open Questions (`OQ-NNN`)

- **Inline Declaration:** Flag unresolved questions inline using `[OPEN QUESTION][OQ-NNN]`.
- **Central Register:** Record every `OQ-NNN` in the central register with explicit blocking scope.
- **Mandatory Fields:**

| Field | Description |
| :--- | :--- |
| `ID` | Immutable identifier `OQ-NNN` |
| `Question` | Specific question requiring answer or decision |
| `Context` | Why this gap emerged and what inputs are missing |
| `Blocking Scope` | Which future docs, rules, or decisions depend on it |
| `Target Resolution Role` | Role/stakeholder perspective responsible (e.g., Finance Lead, Domain Architect) |
| `Status` | `OPEN` \| `RESOLVED` \| `DEFERRED` |
| `Resolution Reference` | Upon resolution, cite the verified `[FACT]` source or `MIZAN-ADR-NNN` |

- **Non-Deletion Rule:** Resolved or invalidated items MUST remain in the register with updated status and resolution link for full audit history.

---

## 10. Versioning, Review & Workspace Hygiene

### 10.1 Semantic Versioning for Documents

`[DECISION]` Documents use `MAJOR.MINOR.PATCH` semantic versioning:

- **`0.y.z` (`0.1.0`, `0.2.0`, ...):** Pre-baseline discovery and drafting versions (`DRAFT` or `IN REVIEW`).
  - Increment `MINOR` (`0.2.0`) for new sections or substantive structural additions.
  - Increment `PATCH` (`0.1.1`) for typo fixes, clarifications, or link updates.
- **`1.0.0`:** First `APPROVED` baseline of a document.
- **Post-`1.0.0`:**
  - `MAJOR` (`2.0.0`): Breaking change to scope, requirements, domain rules, or architectural contracts.
  - `MINOR` (`1.1.0`): Backward-compatible additions (new requirements, scenarios, or clarifications).
  - `PATCH` (`1.0.1`): Editorial corrections without semantic change.

### 10.2 Workspace & VCS Hygiene Note

`[FACT]` At workspace initialization, the nine area directories (`01-business/` through `09-delivery/`) are intentionally created empty without placeholder files or `.gitkeep` artifacts.

`[OPEN QUESTION][OQ-010]` When version control (e.g., Git) is initialized for this repository, should empty directories remain untracked until their first document is authored, or should repository-level VCS conventions be defined? *(Note: Do not create unsolicited placeholder files during the current bootstrap task.)*

---

## 11. Revision History

| Version | Date | Author / Role | Summary of Changes |
| :--- | :--- | :--- | :--- |
| `0.1.0` | `2026-12-15` | Documentation Lead & Project Architect | Initial governance standard defining metadata, naming, epistemic tagging, IDs, ADRs, cross-referencing, and assumption/open-question tracking. |
