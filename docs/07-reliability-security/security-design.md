# MIZAN — Security Design

## 1. Purpose

This document defines the security boundaries and behavior that MIZAN needs for production readiness, in proportion to a Local Developer Tool. It answers six questions:

- Which security objectives apply, and against which threats.
- What the Local Developer Tool deployment assumes about the host and the operator.
- How input files and CSV content are handled safely.
- Where data access and protection boundaries sit.
- How secrets and configuration are handled.
- What must not appear in logs and error feedback.

It also records the authorization requirements that remain unresolved, and the security failure scenarios that the design must survive.

## 2. Scope

**In Scope:**

- Security objectives and threat boundaries for a local, single-host tool.
- Local deployment assumptions and what each assumption protects.
- Input file and CSV parsing safety.
- Data access and protection boundaries at the operating-system, database, and application layers.
- Secrets and configuration handling.
- Sensitive information in logs and error feedback.
- Dependency and application security considerations.
- Access-control assumptions and the unresolved authorization requirements.
- Security failure scenarios and their mitigations.

**Out of Scope:**

- Multi-tenant design, tenant isolation, and software-as-a-service deployment.
- Single sign-on, federation, and enterprise identity management.
- Network security appliances, firewalls, and transport security for systems that do not exist.
- Encryption product selection, key management systems, and certificate management.
- Penetration testing, security certification, and compliance frameworks.
- Security monitoring, intrusion detection, and incident response procedures.
- Implementation code, database grants, and infrastructure configuration.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Project Phase** | `Production Readiness Design` (baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Last Updated** | `2026-12-20` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner (Approved) |

This document is `Approved`. Approval applies to the document only: it approves no `[Proposed Decision]`, no ADR, no assumption, and no Open Question inside it. The `[Proposed Decision]` entries remain proposed.

## 4. Context

`[Verified Fact]` MIZAN is a Local Developer Tool (`ADR-002`, `PD-09`), a modular monolith (`ADR-001`), with synthetic CSV inputs (`ADR-003`, `PD-08`), `EGP` only (`PD-06`), Online Card Payments only (`PD-07`), and read-only source integrity (`ADR-004`, `PD-11`). Intended technology: Python, PostgreSQL, Polars, FastAPI, Typer, Docker, Pytest, Hypothesis (`PD-13`; `ADR-006` and `ADR-007` Accepted).

`[Verified Fact]` **No security requirement exists in the source set.** The product documents list "security and access model (no source; future decision)" as an undefined quality gap ([product-requirements.md](../03-product/product-requirements.md) §6), and exclude enterprise user management and permissions, production deployment, and service-level guarantees (non-goals 12 and 13). No constraint in [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md) states a security obligation. This document therefore proposes a proportional security baseline; it is not an approved requirement, and it creates no certification claim.

`[Verified Fact]` **What already limits risk.** The read-only boundary removes the highest-impact threat class: MIZAN cannot move money, issue a refund, post a journal entry, or modify a source record (`ADR-004`, `PD-11`, `CN-06`). All data is synthetic (`CN-03`, `PD-08`), so no real customer financial data is at stake in the current phase.

`[Verified Fact]` **Label convention used here.** `[Project Decision]` marks a design requirement derived from an already approved decision. `[Proposed Decision]` marks a new security decision proposed by this document and **not** approved. Neither label changes an existing decision, an ADR status, or an Open Question.

---

## 5. Main Content

### 5.1 Security Objectives and Threat Boundaries

`[Proposed Decision]` MIZAN has five security objectives. They are ordered by what would actually harm the project if violated.

| # | Objective | What It Protects | Harm If Violated |
| :---: | :--- | :--- | :--- |
| 1 | **Preserved evidence and recorded history cannot be altered through MIZAN** | Source files, raw records, outcomes, conditions, comparisons | The review basis becomes untrustworthy, and no result can be defended. This is a capability boundary, not tamper-proofing; see §5.4. |
| 2 | **MIZAN cannot perform a financial action** | Source systems and money movement | A reconciliation tool would act as a financial system, which `ADR-004` forbids. |
| 3 | **Derived results cannot be changed by an unrecorded edit through MIZAN** | Outcomes, evidence packets, comparisons, review records | A result could be presented as observed while being different from what was produced. An edit made with direct database or host access is outside this objective (§5.4). |
| 4 | **Input content cannot execute as code or escape its file boundary** | The host, the working directory, and other files | A crafted CSV could affect the machine rather than be treated as data. |
| 5 | **Secrets and sensitive values do not leak through logs or error text** | Local configuration, and any value that leaves the tool | Credentials or financial values could be exposed in a file that is copied or shared. |

`[Proposed Decision]` **Threat boundary.** The design assumes the threat originates from three directions only:

| Threat Source | Realistic in This Project | Primary Defense |
| :--- | :--- | :--- |
| **Untrusted or malformed input content** | Yes. Even synthetic fixtures can be malformed or accidentally hostile. | Treat all input as data; no execution, no path trust, no in-place repair (§5.3). |
| **Mistake or misuse by a local operator** | Yes. This is the most likely cause of harm. | Append-only records, explicit confirmation states, and no capability for financial action (§5.4, §5.6). |
| **A remote network attacker** | Not in the current design, because no service is exposed. | Not designed for. If any surface becomes network-reachable, this document must be revised (`OQ-006`). |

`[Out of Scope]` Multi-tenant isolation, insider-threat detection, and defense against an attacker with full administrative control of the host. A local tool cannot defend against its own administrator, and pretending otherwise would be a false assurance.

### 5.2 Local Developer Tool Security Assumptions

`[Assumption]` The following assumptions define the security posture. Each one is stated with what protects the project if it holds, and what breaks if it is false.

| # | Assumption | What It Protects | If the Assumption Is False |
| :---: | :--- | :--- | :--- |
| 1 | One trusted host runs MIZAN, and the operating system account is the primary access boundary. | Data access control, without a user model inside MIZAN. | MIZAN would need authentication and authorization, which no source requires today. |
| 2 | A small trusted group operates the tool; a person with host access may see all local data. | No role model, no permission matrix, no per-user filtering. | Role separation between Finance Operations and the Data Team would have to be enforced in the tool (`OQ-006`). |
| 3 | No service is exposed to a network by default; PostgreSQL and any local application surface bind to the local host. | The remote-attacker threat category. | Every open port becomes a surface this document does not cover. |
| 4 | All inputs are synthetic and contain no real customer data. | Data-protection scope, breach impact, and masking requirements. | Personal-data handling, masking, and deletion rights would become required, and the MVP scope would change (`PD-08`, `CN-03`). |
| 5 | Docker containers run locally with the operator's own privileges, not as a shared multi-user platform. | Container hardening depth and orchestration security. | Shared-runtime and multi-tenant isolation concerns would apply. |
| 6 | Configuration, including database credentials, stays local and is not committed to the repository. | Credential exposure through version control. | Secrets would enter history, where removal is difficult. |

`[Proposed Decision]` **Each assumption is a declared boundary, not a security claim.** If any assumption changes, this document is re-reviewed before the change is relied on. The document does not extend its guarantees to a deployment that breaks these assumptions.

### 5.3 Input File and CSV Security

`[Project Decision]` **Input is data, never code.** MIZAN parses CSV content and never executes it.

| # | Consideration | Required Behavior | Reason |
| :---: | :--- | :--- | :--- |
| 1 | **Formula and injection content** | A cell that begins with a formula or command character is stored and treated as ordinary text. It is never evaluated by MIZAN, and any export that a spreadsheet would open must neutralize such content or state the risk. | A spreadsheet can execute a cell that a parser treats as a string. |
| 2 | **File name and path** | The supplied file name is recorded as declared content. It is not used to build a filesystem path, and a name containing path separators or traversal sequences is rejected or stored without being followed. | A crafted name must not write outside the intended location. |
| 3 | **File content is preserved, not repaired** | The original bytes are preserved before parsing. Invalid rows are preserved with original values and source locations. | Repair would destroy the evidence the review depends on (`PD-11`, `BR-020`). |
| 4 | **Structural limits** | An unreadable, truncated, or structurally inconsistent file produces an explicit file-level failure and may yield zero records; it is never treated as an empty valid file. | Silent tolerance would hide a bad input as a clean one (`PR-044`). |
| 5 | **Encoding and delimiter handling** | Encoding, delimiter, quoting, and line-ending expectations are declared rather than guessed where they exist; ambiguity is reported rather than silently coerced. | Guessing changes financial meaning. |
| 6 | **No code paths from content** | No record field is passed to an interpreter, shell, template engine, or query builder as code. Values are bound as data. | Prevents command and query injection through record content. |
| 7 | **Archive and nested content** | Compressed or nested input is not expanded unless a later decision allows it. | Expansion creates decompression and path hazards that are not worth taking now. |
| 8 | **Resource exhaustion** | A declared input limit is not invented here. If an input is too large to process reliably, the failure is reported explicitly rather than partially processed without notice. | A silent truncation would corrupt coverage claims. |

`[Open Question]` Concrete input size limits, accepted encodings, and archive support are unresolved (`OQ-003`, `OQ-005`). This document defines behavior, not thresholds.

### 5.4 Data Access and Protection Boundaries

`[Project Decision]` Three layers protect data. Each layer owns one thing, and no layer is assumed to compensate for another.

| Layer | What It Owns | What It Must Do | What It Must Not Do |
| :--- | :--- | :--- | :--- |
| **Operating system and filesystem** | Host access, file permissions, and disk protection | Hold database files and preserved files under the operator's account with permissions that exclude other host users. | Be the only defense for record-level integrity. |
| **Database** | Persisted records, insert-once behavior, and query access | Enforce write-once behavior for preserved and derived records with database-enforced controls, and expose only the access the application needs. | Rely on the application alone to prevent overwriting history. |
| **Application** | Declared capabilities, validation, and result construction | Expose no update or delete path for preserved evidence, outcomes, or audit records; expose no financial action. | Re-implement access control that belongs to the database or the host. |

`[Proposed Decision]` **Scope of the immutability guarantee.** Insert-once behavior is a statement about MIZAN's own capabilities. It is not a statement about the record itself.

| Access Path | What Protects the Record | Result |
| :--- | :--- | :--- |
| Normal application capability | No update or delete path exists in the application, and database-enforced controls apply. | A preserved or derived record cannot be changed through MIZAN. |
| Direct database access | Only the database permissions granted to the connecting role. | A person with sufficient database privileges, or with an administrative account, can alter or delete local data. |
| Direct host or filesystem access | Operating-system file permissions only. | A person with the operating-system account, or with root, can change or delete the files, including the database files. |

`[Verified Fact]` Local database records are therefore **not tamper-proof**. This document makes no tamper-proofing, tamper-evidence, or non-repudiation claim, and it proposes no checksum chain, external witness, or write-once storage medium. An administrator with sufficient direct access may alter local data; the local-host assumption in §5.2 accepts that limit rather than denying it.

`[Proposed Decision]` **Database-level protection is required, not optional.** An application rule that says "preserved records are never updated" binds only MIZAN's own code. Any direct database connection, maintenance script, or migration bypasses it. Application-level restriction alone is therefore not a sufficient protection for preserved evidence, outcomes, or audit records. Those records need a protection mechanism that the database enforces, such as a restricted role, table privileges, a write-once constraint, or a trigger. Which mechanism is used, how roles are granted, and how the application connects stay open; no SQL, grant list, trigger, or migration is defined here.

`[Proposed Decision]` **Least privilege at the database boundary.** The application connects with a role that can insert and read the records it owns, and that cannot alter preserved evidence. Whether separate read-only and write roles are used is an implementation choice, not defined here.

`[Proposed Decision]` **No row-level or user-level filtering is invented.** Because no user model exists, MIZAN cannot restrict which records a given person may read. If required later, it changes the data model and the interface, not just a configuration flag.

`[Verified Fact]` **The read-only source boundary is the strongest protection available.** MIZAN holds no write credential for any source system, and no capability to issue a refund, post a journal entry, or adjust a balance (`ADR-004`, `PD-11`, `CN-06`). This is a capability boundary, not a permission that can be granted by mistake.

### 5.5 Secrets and Configuration

`[Project Decision]` Secrets are handled as deployment context, not as data or code.

| # | Rule | Reason |
| :---: | :--- | :--- |
| 1 | **No credential in the repository.** Database passwords, tokens, and connection strings are not committed, and no example file contains a real value. | Version history is not a secret store. |
| 2 | **Configuration is supplied from the environment or a local untracked file.** | Keeps secrets out of shared artifacts. |
| 3 | **Secrets are never part of a rule/configuration version.** A rule version may record business rules and version references, never credentials. | A rule version is retained and may be compared; a secret must not be retained with it. |
| 4 | **Secrets are never written to an audit record, an evidence packet, a comparison record, or a log.** | These records are retained and may be reviewed or exported. |
| 5 | **A missing secret fails closed and explicitly.** The operation reports that configuration is missing; it does not fall back to a default credential or an insecure connection. | A silent fallback is an untracked security downgrade. |
| 6 | **Input files are never a secret channel.** No credential is read from a CSV. | Inputs are data and may be synthetic, shared, or malformed. |

`[Open Question]` The mechanism for supplying secrets — environment variables, a local untracked file, or an OS credential store — is unresolved, as is secret rotation. No secret-management product is proposed, because the MVP does not need one and no source requires it.

`[Proposed Decision]` **Rule versions and configuration are protected as decisions, not as secrets.** They are retained and reviewable. Their integrity matters because they change outcomes; their confidentiality does not.

### 5.6 Sensitive Information in Logs and Error Feedback

`[Project Decision]` Logs and error text carry **references and reasons**, not financial values or credentials.

| Situation | Required Behavior | Forbidden |
| :--- | :--- | :--- |
| **An error names an affected record** | State the record reference, file, source location, stage, and reason. | Dumping the full source row, especially across several records. |
| **An error names an amount problem** | State the amount concept and that the value is unparseable or inconsistent, with the record reference. | Printing a table of financial values into a log line. |
| **A credential is misconfigured** | State that configuration is missing or invalid, and which setting is affected. | Printing the secret, a fragment of it, or the full connection string. |
| **Feedback reaches an interface** | Show what the audience needs to act on, using the separation rules in [api-and-cli-design.md](../06-technical-design/api-and-cli-design.md) §5. | Presenting technical errors as financial findings, or the reverse (`PR-054`). |
| **Evidence must be inspected** | Open the evidence packet, where values are legitimately visible to an authorised reviewer. | Copying packet contents into a technical log as a shortcut. |

`[Proposed Decision]` **Values belong in evidence, not in diagnostics.** A reviewer who needs a value reads the evidence packet, which is a controlled record. A log line is a diagnostic that may be copied, pasted, and shared, so it carries references only. This keeps the disclosure surface small without hiding anything from a proper review.

`[Verified Fact]` Feedback must not fabricate source values, silently coerce inputs, or claim that repeatability or completion proves correctness ([api-and-cli-design.md](../06-technical-design/api-and-cli-design.md) §5; `PR-070`).

### 5.7 Dependency and Application Security

`[Proposed Decision]` The following practices apply to a small local codebase. They are proportional and need no security tooling platform.

| # | Practice | Scope | Note |
| :---: | :--- | :--- | :--- |
| 1 | **Declare and pin dependencies** | Python packages and container base images | A pinned version keeps the dependency set controlled and makes a build reproducible. Pinning is a version-control measure; it does not show that a dependency is secure or free of known vulnerabilities. |
| 2 | **Add no technology without stated necessity** | All dependencies | Documentation integrity rule 7 in [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.2 already requires this. |
| 3 | **Review the dependency set at each phase boundary** | Direct dependencies | A local tool does not need continuous scanning, but an unexamined dependency set is an unmanaged one. |
| 4 | **Use a minimal container base image** | Docker runtime | Fewer packages mean fewer unfixed vulnerabilities. |
| 5 | **Run the application as a non-root container user** | Docker runtime | Limits what a parsing defect could reach. |
| 6 | **Keep parsing and validation in the application, not in the database** | Application vs database boundary | Input never reaches the database as unvalidated statement text. |
| 7 | **Fail safely on unexpected input** | Parsing and validation | An exception must produce an explicit failure, not a partial result presented as complete. |
| 8 | **No dynamic code loading from data** | Application | No plugin, script, or rule file is loaded from an input location. |

`[Proposed Decision]` **Dependency security stays proportional.** A pinned dependency is not a reviewed dependency and not a safe dependency. Pinning answers "which version ran"; it does not answer "is this version vulnerable". Only review of the dependency set (practice 3) and the declared necessity rule (practice 2) address that question, and neither removes the risk. No scanning platform, package-security product, or automated patch service is introduced, because the MVP does not need one and no source requires it.

`[Open Question]` Vulnerability scanning, dependency update cadence, and security test coverage are not defined. Test strategy currently covers structural invariants and negative safety checks ([testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md) §4), and no security test area exists yet.

### 5.8 Access Control Assumptions and Unresolved Authorization Requirements

`[Verified Fact]` **Current state: no access control inside MIZAN.** There is no login, no user record, no role, and no permission check. Access is controlled by the operating system account that runs the tool. Enterprise user management and permissions are out of MVP scope (non-goal 12; `OQ-006`).

`[Proposed Decision]` **What this means in practice.** MIZAN cannot tell who is acting. It can record a declared operator identity if one is supplied, but it cannot verify it. Any claim of the form "only Finance Operations could have seen this" is unsupported by the current design.

`[Open Question]` Six authorization requirements remain open, recorded below without identifiers. None is decided here.

| Unresolved Requirement | Why It Matters | Options | What Can Proceed |
| :--- | :--- | :--- | :--- |
| **Whether role separation must be enforced in the tool** | Finance Operations and the Data Team have different responsibilities (`BR-021`), but the tool does not enforce them. | No enforcement; declared-role separation; enforced roles in a later phase. | Audience-separated outputs, which already exist in the technical design. |
| **Whether any action needs an authenticated actor** | Audit, review, and export records may need a verifiable actor. | No authentication; local identity; authenticated identity in a later phase. | Recording a declared identity as an unverified claim. |
| **Whether read access to evidence needs restriction** | Evidence packets contain financial values. | Unrestricted locally; restricted by role; restricted by case. | Evidence access through the local operator account. |
| **Who may export results** | An export leaves MIZAN's boundary. | Any operator; a named role; no export in the MVP. | Report content and export readiness, without an export capability. |
| **Who may request a retry, resume, or reprocessing** | These actions create new records and new run history. | Any operator; a named role. | The distinction among retry, resume, and reprocessing ([reliability-and-recovery-design.md](./reliability-and-recovery-design.md) §5.3). |
| **Whether a future phase requires multi-user access** | Would change the data model and the interface, not only configuration. | Single operator; small shared host; multi-user. | The current single-host design. |

`[Verified Fact]` No permission, role, or user-identity model is introduced by this document. No approval authority is assigned to any group (`PR-052`, `OQ-016`–`OQ-020`).

### 5.9 Security Failure Scenarios and Mitigations

`[Proposed Decision]` The scenarios below are the realistic failure modes for this tool. Each names the mitigation and the residual risk that remains, so the residual risk is visible rather than assumed away.

| # | Scenario | Mitigation | Residual Risk |
| :---: | :--- | :--- | :--- |
| 1 | A crafted CSV cell tries to execute as a formula or command | Content is stored and treated as text; exports neutralize or label formula-leading cells (§5.3). | A person who opens an export in a spreadsheet application still carries the risk that application imposes. |
| 2 | A file name tries to write outside the intended directory | The name is recorded as declared content and is never followed as a path (§5.3). | None intended; the behavior must be verified by test. |
| 3 | A malformed file causes a partial parse presented as a complete input | File-level failure with zero records, or explicit partial coverage; never an empty valid file (§5.3). | A subtle structural defect inside a well-formed file that validation does not cover (`OQ-003`, `OQ-005`). |
| 4 | A credential is committed to the repository | Configuration is external; no secret is written to any record (§5.5). | A contributor can still paste a secret into a tracked file; only review catches it. |
| 5 | A secret appears in log output or an error message | Diagnostics carry references only; missing configuration fails closed (§5.5, §5.6). | A stack trace from a third-party library could include connection detail; it must be reviewed before publication. |
| 6 | A derived result is edited after the fact, outside the application | No application update path, plus database-enforced protection where it is granted (§5.4). | A person with direct database or host access can still alter data. §5.4 states this limit and the local-host assumption (§5.2) accepts it; local records are not tamper-proof. |
| 7 | A source evidence file is altered by hand between runs | Preserved copies stay authoritative; the change is detectable by comparison with the preserved bytes. | If the preserved copy itself is edited on the host, integrity is lost. No tamper-evident mechanism is proposed. |
| 8 | A dependency is compromised or out of date | Pinned versions for control and reproducibility, and a dependency review at phase boundaries (§5.7). | Pinning proves neither safety nor absence of vulnerabilities. A pinned dependency with a known vulnerability is still a vulnerability, and review may miss it. |
| 9 | Someone claims a role-based restriction that the tool does not enforce | This document states that no access control exists (§5.8). | A reader who assumes control exists without reading this section. |
| 10 | A future change exposes a network surface | The threat boundary in §5.1 excludes a remote attacker and requires revision. | The revision may not happen; the boundary must therefore stay explicit. |
| 11 | Real customer data is used instead of synthetic data | Synthetic-only scope is a project constraint (`PD-08`, `CN-03`). | A breach of that constraint turns every assumption in §5.2 into a live legal question. |
| 12 | An operator imports a very large or hostile file | Explicit failure rather than silent truncation (§5.3). | No declared size limit exists, so the failure point itself is untested. |

---

## 6. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Security Design | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-006` | Blocks the interaction surface, and therefore any access control, authentication, or per-user restriction. | Local-host boundary, input safety, secret handling, diagnostic hygiene, and failure behavior. |
| `OQ-003`, `OQ-005` | Block input expectations, encoding rules, and size limits, which affect input safety. | Treating input as data with explicit failure on unknown structure. |
| `OQ-025` | Blocks retention of review context, which affects what must be protected and for how long. | Protection of preserved evidence and derived results without a retention period. |
| `OQ-016`–`OQ-020` | Block approval and closure authority, which security must not imply. | Separation of records and audiences without authority. |

`[Verified Fact]` `ADR-006` and `ADR-007` are **Accepted** on `2026-12-29`. `ADR-008`, `ADR-009`, and `ADR-010` remain **Proposed**. This document does not change any ADR status.

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §5.1 Objectives and threat boundary | `PR-070` | `BR-020`, `BR-022` | — | `ADR-002`, `ADR-004` |
| §5.2 Local deployment assumptions | — | `BR-020`, `BR-021` | — | `ADR-001`, `ADR-002` |
| §5.3 Input file and CSV safety | `PR-044`, `PR-045` | `BR-015` | `CAP-024` | `ADR-003` |
| §5.4 Data access and protection | `PR-003`, `PR-005` | `BR-020` | `CAP-026` | `ADR-004`, `ADR-006` (Accepted) |
| §5.5 Secrets and configuration | — | `BR-020` | — | `ADR-002`, `ADR-006` (Accepted) |
| §5.6 Logs and error feedback | `PR-054`, `PR-067` | `BR-021`, `BR-022` | `CAP-032` | `ADR-008` (Proposed) |
| §5.7 Dependency and application security | — | `BR-020` | — | `ADR-007` (Accepted) |
| §5.8 Access control and authorization | `PR-052`, `PR-054` | `BR-021` | `CAP-032` | `OQ-006` open |
| §5.9 Security failure scenarios | `PR-044`, `PR-049` | `BR-015`, `BR-017` | `CAP-024`, `CAP-028` | `ADR-008` (Proposed) |

`[Verified Fact]` **Traceability gap, recorded not resolved.** No product requirement, business requirement, constraint, or ADR states a security obligation. The rows above cite the nearest related requirement, not a security requirement. A security requirement — or an explicit decision that the current baseline is sufficient — needs a Project Owner decision and a new identifier, which this document does not create.

---

## 7. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [ingestion-and-validation-design.md](../06-technical-design/ingestion-and-validation-design.md)
- [canonical-processing-design.md](../06-technical-design/canonical-processing-design.md)
- [error-handling-and-idempotency-design.md](../06-technical-design/error-handling-and-idempotency-design.md)
- [api-and-cli-design.md](../06-technical-design/api-and-cli-design.md)
- [persistence-and-run-management-design.md](../06-technical-design/persistence-and-run-management-design.md)
- [physical-database-design.md](../06-technical-design/physical-database-design.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)

Architecture and data architecture:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

Peer in this folder:
- [reliability-and-recovery-design.md](./reliability-and-recovery-design.md)
- [audit-and-operational-traceability-design.md](./audit-and-operational-traceability-design.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Review remediation. Scoped immutability objectives 1 and 3 to MIZAN's own capabilities and added the access-path table in §5.4, which separates application-level protection from direct database and host access, states that local records are not tamper-proof, and records that an administrator with sufficient direct access may alter local data. Added the requirement for a database-enforced protection mechanism because application-level restriction alone is insufficient, and kept the specific mechanism open. The database layer row in §5.4 now names database-enforced controls, so the wording no longer implies that one database constraint is the only possible mechanism. Amended the dependency practice note and §5.9 scenarios 6 and 8 to state that pinning improves version control and reproducibility but does not prove that a dependency is secure or free of vulnerabilities. No new infrastructure, product, or guarantee introduced. |
| `2026-12-20` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Security Design. Defines five ordered security objectives, a three-source threat boundary, and six local deployment assumptions with their failure consequences; states eight input and CSV safety rules; separates operating-system, database, and application protection layers; states six secret-handling rules; requires diagnostics to carry references rather than values; lists eight dependency and application practices; records six unresolved authorization requirements without identifiers; and states twelve failure scenarios with mitigation and residual risk. Records that no security or access requirement exists in the source set. No Open Question, ADR status, or document status changed. |
| `2026-12-20` | `Approved` | Project Owner | Project Owner approval recorded for this document on `2026-12-20`. `Document Status` changed from `Draft / Pending Review` to `Approved`, and `Approval State` from `Pending Review` to `Approved`. No technical content, requirement, decision, assumption, Open Question, or ADR status changed. The `[Proposed Decision]` entries remain proposed and are not approved by this act. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
