# MIZAN — Data Lineage and Provenance

## 1. Purpose and Scope

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Data Lineage and Provenance |
| **Document Path** | `docs/05-data-architecture/data-lineage-and-provenance.md` |
| **Product Name** | **MIZAN** |
| **Product Category** | **Financial Reconciliation & Investigation Engine** |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Architecture & System Design`** (data architecture continuation; the baseline phase in `PD-01` / `CN-11` remains the `Documentation and Discovery Phase`) |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |
| **Last Updated** | `2026-12-28` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Related Documents** | [data-architecture-overview.md](./data-architecture-overview.md); [canonical-data-model.md](./canonical-data-model.md); [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md); [persistence-and-storage-design.md](./persistence-and-storage-design.md); [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md); [component-architecture.md](../04-architecture/component-architecture.md); [architecture-decisions.md](../04-architecture/architecture-decisions.md); [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md); [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md); [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md); [business-requirements.md](../01-business/business-requirements.md); [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md); [product-requirements.md](../03-product/product-requirements.md) |

This document is **not** `Approved`. The Documentation / Coding Agent must not mark it `Approved` or approve its contents on behalf of the Project Owner.

`[Verified Fact]` MIZAN is not implemented. No application code, database schema, API contract, physical data store, or measured result exists at the time of this draft. This document defines a **conceptual data lineage and provenance model**, not a technical lineage implementation specification.

### 1.2 Why Lineage and Provenance Are Essential to a Reconciliation Engine

`[Verified Fact]` MIZAN must explain which records were considered and why an outcome occurred. It must support human investigation with traceable evidence and must expose available and missing evidence explicitly (`BR-002`, `BR-017`, `BR-022`, `BR-019`).

Lineage and provenance are essential because:

- A reconciliation result without traceable support cannot be independently reviewed or validated (`BR-002`, `BR-017`).
- Evidence must let a reviewer follow an outcome back to the exact source record, amount, and timestamp where those values exist (`BR-002`, `PR-048`).
- Reprocessing and run comparison need a stable connection between outcomes and the snapshot and rule/configuration version that produced them (`BR-018`, `PR-051`, `PR-056`).
- Source systems are independent and do not share a guaranteed universal identifier (`ASM-013`, `BR-002`). Traceability cannot rely on assumed common keys.
- Technical input conditions and rejected records must remain traceable without being deleted (`PR-003`, `PR-004`).
- Ambiguity, missing evidence, and contradictory evidence must remain visible instead of being hidden (`BR-013`, `BR-014`, `BR-022`; `PR-046`, `PR-049`).

`[Project Decision]` Evidence and provenance are treated as first-class architectural concerns (`ADR-009`, Proposed). Source records remain unchanged and read-only (`PD-11`, `CN-05`, `CN-06`, `ADR-004` recorded).

### 1.3 Lineage versus Provenance — Summary

| Concept | Core Question It Answers | Main Focus in MIZAN |
| :--- | :--- | :--- |
| **Data Lineage** | How did data move and change from upstream inputs to downstream results? | The chain of processing stages, transformations, and assessments that connects source records to reconciliation results and evidence. |
| **Data Provenance** | Where did this data come from, and under which context was it produced? | Source file, source record, snapshot, run identity, rule/configuration version, and supporting evidence for a derived item. |

`[Verified Fact]` Lineage and provenance are related and complementary, but they are not interchangeable. Section 2 defines both in detail.

### 1.4 Relationship to the Canonical Data Model, Ingestion Model, and Persistence Design

| Source Document | Relationship to This Document |
| :--- | :--- |
| [data-architecture-overview.md](./data-architecture-overview.md) | Defines the conceptual data layers, core data domains, lifecycle, intended PostgreSQL role, lineage needs, and integrity requirements at the architecture level. This document details the lineage chains, provenance elements, and traceability rules that the overview names as a later concern (§8, §11). |
| [canonical-data-model.md](./canonical-data-model.md) | Defines the conceptual entities, attributes, relationships, identifiers/references, missing-data handling, source-fact versus derived classification, and model invariants. This document defines how those entities are connected for traceability without changing the model. |
| [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md) | Defines source file intake, preservation, validation, valid-record release, and ingestion context. This document traces preserved and validated records into canonical representation and later results. |
| [persistence-and-storage-design.md](./persistence-and-storage-design.md) | Defines conceptual retention of source evidence, validation and canonical data, runs, reconciliation results, and investigation evidence. This document defines the traceability meaning of those retained relationships. |
| [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) | Defines conceptual processing stages A–L, the three boundaries, and flow guardrails. This document maps lineage to those stages and does not redefine their ownership. |
| [component-architecture.md](../04-architecture/component-architecture.md) | Defines 16 logical components, including Source Data Preservation, Evidence Management, Persistence, and others. This document references their ownership without assigning new components. |
| [architecture-decisions.md](../04-architecture/architecture-decisions.md) | Records `ADR-001`–`ADR-010`. This document reflects those decisions and does not change their status. `ADR-006` is Accepted on `2026-12-29`; `ADR-008`, `ADR-009`, and `ADR-010` remain Proposed. |
| Domain and Business documentation | Define invariants, matching semantics, taxonomy concepts, and requirements. This document references them without changing their status or resolving any Open Question. |
| Product documentation | Provides the pending-review Product baseline. This document assumes no additional product decisions beyond documented sources. |

`[Verified Fact]` The Business, Domain, and Architecture sources are treated as the primary baseline. The Product documents are used as documented drafts and are not assumed to be formally approved.

### 1.5 Scope

**In Scope:**

- Definitions of data lineage and data provenance, and how they complement each other.
- Lineage principles for MIZAN.
- The end-to-end conceptual lineage across the processing lifecycle, mapped to stages A–L.
- Source-to-canonical lineage, reconciliation lineage, evidence lineage, and run/rule provenance.
- Backward and forward traceability directions.
- Handling of missing, contradictory, and ambiguous lineage.
- Historical lineage across reprocessing.
- Conceptual lineage integrity requirements.
- One illustrative traceability scenario with synthetic `EGP` values.
- Relevant existing Open Questions and dependencies on proposed ADRs.

**Out of Scope:**

- `[Out of Scope]` A lineage platform, metadata service, or external lineage product. No external lineage tool or standard is assumed.
- `[Out of Scope]` New storage technology, physical schema, database tables, columns, foreign keys, indexes, or ORM models.
- `[Out of Scope]` Exact identifier formats, naming patterns, or new global ID prefixes (`OQ-001`).
- `[Out of Scope]` Matching algorithms, candidate criteria, thresholds, tolerance values, fee structures, and settlement schedules (`OQ-004`, `OQ-014`, `OQ-022`).
- `[Out of Scope]` API contracts, CLI commands, UI screens, and interaction design (`OQ-006`).
- `[Out of Scope]` Retention periods, backup policies, recovery guarantees, and retry policies (`OQ-025`).
- `[Out of Scope]` A finalized investigation workflow, approval mechanism, or closure authority (`OQ-016`–`OQ-020`, `OQ-025`).
- `[Out of Scope]` New business rules, product requirements, architecture decisions, identifiers, or resolution of Open Questions.

`[Verified Fact]` Current scope is synthetic financial data supplied through CSV files (`PD-08`, `CN-03`, `ASM-002`), currency `EGP` only (`PD-06`, `CN-02`), and Online Card Payments through a Payment Gateway only (`PD-07`, `CN-01`).

### 1.6 Path and Naming Note

`[Verified Fact]` [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md) §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. This document is at `docs/05-data-architecture/data-lineage-and-provenance.md`. The earlier reference to a planned `05-technical-design` directory is legacy and does not describe the current tree; no new global Open Question ID is assigned.

---

## 2. Lineage and Provenance Concepts

`[Assumption]` The definitions below are conceptual architecture definitions for MIZAN. They are not a metadata schema, an event model, or an implementation format.

### 2.1 Data Lineage

**Data Lineage** describes how data moves and changes across MIZAN's processing lifecycle. It shows the relationships between upstream inputs and downstream outputs, and how a result can be traced through the processing stages that produced it.

In MIZAN, lineage covers:

- The path from original source files and extractable raw source records through validation, canonical representation, comparison units, candidate sets or match groups where an outcome has one, boundary outcomes, discrepancy or technical conditions, evidence packets, and investigation context.
- The transformation or assessment performed at each step, such as validation evaluation, canonical representation, boundary evaluation, classification, or evidence assembly.
- The references that connect each upstream item to each downstream item.
- The point where a transformation ends and an assessment begins, so source facts and MIZAN-derived results stay distinguishable.

`[Verified Fact]` Lineage is not a single identifier chain and does not require a universal key. It uses supported references, source locations, and run context, and marks unavailable links explicitly (`BR-002`, `PR-048`, `ASM-013`).

### 2.2 Data Provenance

**Data Provenance** describes where a piece of data originated and under which context it was produced. For MIZAN, provenance covers:

| Provenance Question | Conceptual Answer | Primary References |
| :--- | :--- | :--- |
| **Where did the data originate?** | A source category (Orders, Payment Transactions, Gateway Settlements, or Bank Transactions), a supplied source file, and a raw source record. | `PR-001`, `PR-003`, `PR-005`; `BR-002` |
| **Which source file and source record supplied it?** | The file/snapshot reference, source location, and preserved raw source record. | `PR-005`, `PR-048`; `BR-002` |
| **Which snapshot and run context does it belong to?** | The declared input snapshot, run identity, and period context where supplied. | `PR-051`, `PR-056`; `BR-018`; `ADR-010` proposed |
| **Which rule/configuration version was used?** | The declared rule/configuration version applied in the run. | `PR-051`, `PR-056`; `ADR-010` proposed |
| **Which evidence supports a derived result?** | Boundary outcome, matching evidence, financial or technical condition context, and evidence packet references. | `BR-017`, `PR-047`, `PR-051`; `ADR-009` proposed |

`[Verified Fact]` Provenance is retained for valid, invalid, and rejected records. Invalid or rejected records keep original values, file/snapshot reference, and source location (`PR-003`–`PR-005`; `BR-020`).

### 2.3 How Lineage and Provenance Complement Each Other

- `[Assumption]` Lineage is the path: it shows the sequence of transformations and assessments from inputs to outputs.
- `[Assumption]` Provenance is the origin and context: it shows where each item on that path came from and under which snapshot, run, and rule/configuration version it was produced.
- `[Verified Fact]` A boundary outcome needs both. Provenance tells the reviewer which source records, file, snapshot, run, and rule version it rests on. Lineage tells the reviewer how the outcome was reached from those source records through validation, canonical representation, comparison units, and evidence (`BR-002`, `BR-017`, `BR-018`, `PR-051`).
- `[Verified Fact]` Neither concept alone is sufficient. A list of source files without the processing path cannot explain an outcome. A list of processing stages without source origin and context cannot verify what evidence supported it.

### 2.4 What Lineage and Provenance Are Not

- `[Verified Fact]` They are not a replacement for preserved source evidence (`PD-11`, `PR-005`).
- `[Verified Fact]` They are not a source of new financial facts or a financial action (`PD-11`, `PR-052`).
- `[Verified Fact]` They do not prove evidence sufficiency, correctness, or approval (`BR-017`, `BR-022`, `PR-050`).
- `[Verified Fact]` They do not establish loss, fraud, gateway or bank failure, or a confirmed root cause (`BR-014`, `BR-022`; `PR-046`).
- `[Out of Scope]` They are not defined here as an external metadata service, event schema, or tool configuration.

---

## 3. Lineage Principles

The principles below restate existing business, domain, and architecture rules for lineage and provenance. They do not introduce new requirements or matching criteria.

| # | Principle | Meaning for Lineage and Provenance | Status / Source |
| :---: | :--- | :--- | :--- |
| 1 | **Every derived result must be traceable to its supporting inputs where available** | Each canonical record, comparison unit, candidate set, match group, boundary outcome, condition, and evidence packet traces to its supporting source records and prior derived items through supported references. | `[Verified Fact]` `BR-002`, `BR-017`, `PR-016`, `PR-048`; `ADR-009` proposed |
| 2 | **Original source evidence remains immutable** | Original supplied files, raw source records, original values, source locations, and provenance are never modified, repaired, overwritten, or deleted. | `[Project Decision]` `PD-11`, `CN-05`, `CN-06`; `[Verified Fact]` `BR-002`, `BR-020`, `PR-003`–`PR-006`; `ADR-004` recorded |
| 3 | **Source facts and MIZAN-derived assessments remain distinguishable** | Lineage shows where source facts end and where validation, matching, classification, and evidence assessments begin. Derived results are never presented as source facts. | `[Verified Fact]` `PD-11`, `BR-002`, `BR-017`, `PR-008`, `PR-052`; `canonical-data-model.md` §10 |
| 4 | **Transformations must preserve source meaning** | Validation, canonical representation, comparison, and classification keep lifecycle distinctions, amount concepts, statuses, and source-specific meaning. Values are not repaired or reinterpreted into a different financial meaning. | `[Verified Fact]` `BR-002`, `BR-003`–`BR-009`, `PR-008`–`PR-016`; `conservative-matching-rules.md` §6.5 |
| 5 | **Missing or unavailable lineage links must be explicit** | An unavailable reference is recorded as unavailable with its source reference. It is not omitted silently, guessed, or replaced with a fabricated link. | `[Verified Fact]` `BR-002`, `BR-022`, `PR-015`, `PR-048`, `PR-049` |
| 6 | **No unsupported cross-source identity inference** | No universal cross-system identifier or direct cross-stage relationship is assumed. A shared reference alone may not establish uniqueness or meaning. | `[Verified Fact]` `ASM-013`, `BR-002`; `[Assumption]` `ASM-013`; `conservative-matching-rules.md` §6.3, §12 |
| 7 | **Every result is associated with its processing run** | Boundary outcomes, conditions, evidence packets, and run summaries carry the run identity that produced them. | `[Verified Fact]` `BR-018`, `PR-051`, `PR-056`, `PR-062`; `ADR-010` proposed |
| 8 | **Rule/configuration context must be retained** | Each result retains the rule/configuration version applied in its run so the outcome can be interpreted and compared under the same rules. | `[Verified Fact]` `BR-018`, `PR-035`, `PR-051`, `PR-056`; `ADR-010` proposed |
| 9 | **Ambiguous relationships remain ambiguous** | Candidate sets and `Ambiguous Candidate` outcomes remain unresolved. Lineage never converts them into confirmed matches or hides competing candidates. | `[Project Decision]` `PD-10`, `CN-07`; `[Verified Fact]` `BR-013`, `PR-031`, `PR-032`; `ADR-005` recorded |
| 10 | **Technical exceptions remain distinct from financial discrepancies** | Lineage keeps validation and processing conditions on a separate path from financial discrepancy conditions and boundary dispositions. | `[Verified Fact]` `BR-015`, `BR-021`, `PR-004`, `PR-045`, `PR-054`; `ADR-008` proposed |
| 11 | **Reprocessing must preserve previous lineage context** | A new run creates new processing context. Previous runs, their lineage, and their outputs remain preserved and are not silently replaced. | `[Verified Fact]` `BR-018`, `PR-058`, `PR-059`; `ADR-010` proposed |
| 12 | **Traceability must support human investigation** | Lineage and provenance must let Finance Operations and the Data Team follow a result back to evidence and forward to dependent results, with explicit gaps and limitations. | `[Verified Fact]` `BR-019`, `PR-052`, `PR-053`, `PR-067`; `ADR-009` proposed |

---

## 4. End-to-End Data Lineage

`[Assumption]` The lineage below is conceptual and aligned with stages A–L in [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md) §3. It does not redefine stage ownership, processing order across boundaries, or physical storage.

### 4.1 Conceptual Lineage Chain and Stage Mapping

| # | Lineage Step | Nature | Related Processing Stage(s) | Conceptual Output |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Source File** | Supplied source input and MIZAN-recorded file context. | A. Input Acquisition; C. Source Data Preservation | Categorized supplied file with source category and file/snapshot reference. The original file and its available submission context are preserved even when the file cannot be read. |
| 2 | **Raw Source Record** | Preserved source fact. | C. Source Data Preservation | Raw record with original values, source location, file/snapshot reference, and provenance, for each record that can actually be extracted. Where extraction is impossible, no Raw Source Record is claimed. |
| 3 | **File-level and record-level validation** | MIZAN-derived technical assessment. | B. Data Validation and Readiness | File-level validation results for readability, structure, headers, and file-level consistency, including an explicit file-level technical failure for an unreadable file; record-level validation results only for records that can be extracted and preserved, with pass/fail, reason, and source location. |
| 4 | **Canonical Record** | MIZAN-derived source-faithful representation. | D. Canonical Domain Representation | Canonical record derived from one valid preserved raw record, with provenance and unavailable markers. |
| 5 | **Reconciliation Run** | MIZAN-derived run context. | F. Reconciliation Orchestration; K. Run Management and Reprocessing | Run identity bound to one snapshot, one rule/configuration version, and period context where supplied. |
| 6 | **Comparison Unit** | MIZAN-derived analytical construct. | E. Comparison Unit and Match Group Preparation | Evaluated item at one declared boundary, composed from canonical records with provenance. |
| 7 | **Candidate Set or Match Group where applicable** | MIZAN-derived analytical construct related to a Boundary Outcome. | G. Conservative Matching; E. preparation support | A Candidate Set may be associated with an `Ambiguous Candidate` outcome; a Match Group may be associated with a `Confirmed Match` outcome. An `Unmatched / Exception` outcome does not require either. |
| 8 | **Boundary Outcome** | MIZAN-derived assessment. | H. Boundary Outcome Management | One disposition per eligible comparison unit at its boundary, with `disposition_provenance`: `engine_evaluated` for a unit the engine evaluated under declared matching rules, or `caller_declared` for a disposition supplied by an external caller. It retains its comparison unit, boundary, run, and rule/configuration context. |
| 9 | **Financial Discrepancy Condition or Technical Exception** | MIZAN-derived assessment. | I. Discrepancy and Technical Exception Management; B. validation conditions | Financial condition with documented components and unexplained residual, or separate technical condition with reason and source location. |
| 10 | **Evidence Packet** | MIZAN-derived evidence artifact. | J. Evidence and Investigation | Traceable evidence for each recorded boundary outcome, with available/missing markers and run/rule context. |
| 11 | **Investigation Context** | MIZAN-supported human review context, within documented scope. | J. Evidence and Investigation | Review status or notes where defined and retained (`OQ-025`). |

### 4.2 Transitions: What Is Carried Forward, What Changes, and What Must Not Be Lost

| Transition | Information Carried Forward | Transformation or Assessment | References That Must Remain Available | Must Not Be Inferred or Lost |
| :--- | :--- | :--- | :--- | :--- |
| **1 → 2: Source File → Raw Source Record** | Source category, file/snapshot reference, supplied file identity where available, supplied content. | Extraction of each record that can actually be extracted, with original values and source location where available. | File/snapshot reference; source category; source location; provenance. | Original values; unavailable-field markers; invalid or unparseable records that can be extracted. No record is dropped (`PR-001`–`PR-005`). Where the file cannot be read or extraction is impossible, the original file is still preserved and no Raw Source Record is fabricated. |
| **2 → 3: Raw Source Record and Source File → Validation** | Preserved record and provenance; preserved original file context for file-level evaluation. | File-level evaluation of readability, structure, headers, and file-level consistency, then technical evaluation of each extractable preserved record. | Source location; preserved record reference; file/snapshot reference. | Validation must not overwrite original values; no financial discrepancy is created (`PR-002`–`PR-005`, `BR-021`). An unreadable file receives an explicit file-level technical failure and is not treated as an empty valid file. |
| **3 → 4: Validation → Canonical Record** | Valid preserved record, original values, provenance, unavailable markers. | Source-faithful representation across the four stages; lifecycle separation preserved. | Valid raw record reference; file/snapshot reference; source location; validation result. | Invalid or rejected records do not become canonical records; no source meaning is flattened (`PR-008`–`PR-016`). |
| **4 → 6: Canonical Record → Comparison Unit** | Canonical records and provenance. | Organization into the item evaluated at one declared boundary, with composition and eligibility basis. | Canonical record references; boundary context; eligibility basis where provisional. | A candidate or composed unit is not a confirmed relationship; no unsupported link is created (`PR-016`, `PR-020`). |
| **Run → 6/8: Run Context → Evaluation** | Run identity, snapshot, period context where supplied, rule/configuration version. | Attachment of run context to evaluation and outcome recording. | Run identity; snapshot reference; rule/configuration version. | A run must not mix snapshots or rule versions; run status is not a boundary disposition (`PR-056`, `PR-062`). |
| **6 → 7: Comparison Unit → Boundary Outcome** | Comparison unit composition, constituent records, evidence, and run/rule context. | Evaluation of the eligible comparison unit under the declared matching rules; recording of exactly one disposition per eligible unit: `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`, with `disposition_provenance = engine_evaluated`. A declared-recording path records `caller_declared` instead and implies no evaluation (`ADR-011`). | Unit reference; boundary; run identity; rule/configuration version; supporting, missing, and contradictory evidence; provenance value and producing path. | Not every disposition is a discrepancy; ambiguity is not a confirmed match (`PR-021`, `PR-031`, `PR-062`). A boundary outcome is recorded directly for the evaluated unit and does not require a Candidate Set or Match Group. Provenance is never inferred from the disposition (`ADR-011`). |
| **7 → 8: Boundary Outcome → related Candidate Set or Match Group where applicable** | Unit composition, assessment, evidence, run context. | A Candidate Set may be associated with an `Ambiguous Candidate` outcome; a Match Group may be associated with a `Confirmed Match` outcome. An `Unmatched / Exception` outcome has neither. | Unit reference; boundary; run identity; rule/configuration version; candidate or confirmed composition evidence where applicable. | Ambiguity is never resolved arbitrarily; `1:1`, `1:N`, `N:1` compositions are preserved (`PD-10`, `BR-013`, `BR-023`). No Candidate Set or Match Group is fabricated for an outcome type that does not have one. |
| **8 → 9: Boundary Outcome → Condition** | Disposition, unit, supporting evidence, run context. | Financial classification only where an applicable observable financial condition is present; technical conditions follow a separate path. | Outcome reference; applicable financial or technical evidence; source references. | Technical conditions are never financial discrepancies; undocumented components are never invented (`BR-008`, `BR-021`, `PR-004`, `PR-046`). |
| **8 / 9 → 10: Outcome and Condition → Evidence Packet** | Outcome, condition context, source references, run/rule context. | Assembly of a traceable evidence packet with available, missing, contradictory, and unresolved markers. | Source record and file references; canonical references; matching rationale; outcome; condition context; run and rule context. | Evidence must not replace source facts, fabricate links, or claim sufficiency (`PR-047`–`PR-051`). |
| **10 → 11: Evidence Packet → Investigation Context** | Evidence packet references and limitations. | Human review context added where defined and retained; no automatic closure or approval. | Evidence packet reference; outcome reference; investigation context reference where retained. | No approval mechanism, retention period, or closure authority is invented (`OQ-006`, `OQ-025`). |

### 4.3 End-to-End Lineage Diagram

`[Assumption]` This diagram shows conceptual lineage and stage alignment. It does not define storage, schema, or processing order across boundaries (`ASM-014`). Solid arrows show primary lineage; dashed arrows show context or separate technical paths.

```mermaid
flowchart TB
    subgraph IN["Input and Preservation - A, C"]
        SF["Source File"]
        RSR["Raw Source Record\nsource facts, immutable"]
    end

    subgraph VAL["Validation and Canonical - B, D"]
        VR["File-level and Record-level Validation\nValidation Results"]
        CR["Canonical Record\nvalid records only"]
    end

    subgraph RUN["Run and Processing Context - F, K"]
        R["Reconciliation Run\nidentity, snapshot, rule version"]
    end

    subgraph REC["Reconciliation - E, G, H"]
        CU["Comparison Unit"]
        BO["Boundary Outcome\none disposition per eligible unit\nunit, boundary, run, rule context"]
        CS["Candidate Set\nwhen Ambiguous Candidate"]
        MG["Match Group\nwhen Confirmed Match"]
    end

    subgraph CLS["Classification and Evidence - I, J"]
        COND["Financial Discrepancy Condition"]
        TEX["Technical Exception"]
        EP["Evidence Packet"]
        IC["Investigation Context\ndocumented scope"]
    end

    SF -->|"preserved as"| RSR
    RSR -->|"evaluated by"| VR
    VR -->|"valid records released to"| CR
    CR -->|"composed into"| CU
    R -.->|"run and rule context"| CU
    R -.->|"run and rule context"| BO
    CU -->|"evaluated under declared matching rules"| BO
    BO -.->|"when Ambiguous Candidate"| CS
    BO -.->|"when Confirmed Match"| MG
    BO -->|"applicable observable financial conditions"| COND
    VR -.->|"technical input conditions"| TEX
    R -.->|"run-level technical conditions"| TEX
    BO -->|"every recorded outcome"| EP
    COND -->|"condition context"| EP
    TEX -.->|"technical context only"| EP
    RSR -.->|"source references"| EP
    EP -->|"review context where retained"| IC
```

### 4.4 Lineage Guardrails

- `[Verified Fact]` Source records are read-only throughout the lineage. No step modifies, repairs, deletes, or substitutes source financial records (`PD-11`, `CN-05`, `CN-06`, `BR-020`, `PR-006`).
- `[Verified Fact]` Validation results and canonical records are derived and never replace preserved source evidence (`PR-005`, `PR-008`–`PR-016`).
- `[Verified Fact]` Invalid or rejected records remain traceable through validation results and technical conditions (`PR-003`, `PR-004`).
- `[Verified Fact]` Boundaries are related through intermediate records but remain distinguishable. Boundary outcomes are not blended (`BR-001`, `PR-063`).
- `[Verified Fact]` The settlement-to-bank cardinality wording conflict is preserved and is not resolved by this lineage model (`company-profile.md` §5.4; `canonical-data-model.md` §7.2; `reconciliation-domain-model.md` §10.2).

---

## 5. Source-to-Canonical Lineage

`[Assumption]` Source-to-canonical lineage is conceptual. It uses supported references, not physical foreign keys or finalized identifier formats (`OQ-001`).

### 5.1 What a Canonical Record Traces Back To

| Upstream Element | How the Canonical Record Connects to It | Guardrails / References |
| :--- | :--- | :--- |
| **Original source file** | Through the file/snapshot reference retained on the preserved source record. | No supplied file is silently skipped or modified (`PR-001`, `PR-005`). |
| **Source category** | Through the declared category of the source file from which the record came: Orders, Payment Transactions, Gateway Settlements, or Bank Transactions. | Inconsistent category context is recorded explicitly, not guessed into validity (`BR-015`, `PR-002`). |
| **Raw Source Record** | Direct reference from the canonical record to the valid preserved raw source record. | The canonical record never replaces the raw record (`PR-005`, `PR-016`). |
| **Source location** | Through the source location retained on the preserved raw record, such as row or record position where available. | Used to trace back to the exact supplied record (`PR-003`, `PR-004`). |
| **Original supplied values** | The canonical representation preserves source meaning and values; original values remain on the raw record. | No repair, substitution, or normalization into a different financial meaning (`BR-002`, `PR-008`–`PR-014`). |
| **File/snapshot context** | Through the file/snapshot reference and the snapshot associated with the run that processed the input. | A second snapshot requires a distinct run identity (`PR-056`; `BR-018`). |
| **Validation Result** | Through the validation result that recorded the record as valid and released it for canonical representation. | Validation results are derived technical assessments (`PR-002`–`PR-004`). |
| **Provenance context** | Retained provenance from source category through source file, source record, and validation context. | Provenance remains with the data through comparison, outcomes, and evidence (`PR-016`, `PR-048`; `ADR-009` proposed). |

### 5.2 Required Distinctions

- `[Verified Fact]` Only valid preserved records produce canonical records. Invalid or rejected records remain preserved but do not become canonical records (`PR-003`–`PR-005`; `data-flow-and-processing-architecture.md` §3.B, §3.D).
- `[Verified Fact]` Canonical records never replace raw source records. They are a derived representation built from preserved evidence (`PR-005`, `PR-008`–`PR-016`).
- `[Verified Fact]` Invalid and rejected records remain traceable through validation results and technical conditions, with original values, file/snapshot reference, and source location (`PR-003`, `PR-004`; `BR-015`).
- `[Verified Fact]` Source-specific identifiers remain distinguishable. Source-provided identifiers and references are kept as supplied and are not replaced by MIZAN internal references (`PR-015`, `ASM-013`).
- `[Verified Fact]` No universal cross-system identifier is assumed. Unavailable references are marked unavailable rather than fabricated (`ASM-013`, `BR-002`, `PR-048`).
- `[Verified Fact]` Exact identifier and traceability conventions remain unresolved (`OQ-001`).

---

## 6. Reconciliation Lineage

`[Assumption]` Reconciliation lineage is based on the canonical model entities and documented boundaries. It introduces no new matching rules, thresholds, or discrepancy classifications.

### 6.1 How Reconciliation Results Preserve Upstream Dependencies

| Result Element | Upstream Dependencies Retained | Guardrails / References |
| :--- | :--- | :--- |
| **Comparison Unit** | References the constituent canonical records, their composition (`1:1`, `1:N`, `N:1` where supported), provenance, eligibility basis, and run/rule context. | A comparison unit is not a confirmed relationship (`PR-016`, `PR-023`; `OQ-004`). |
| **Candidate Set** | May be associated with an `Ambiguous Candidate` outcome. References the plausible candidate records or comparison elements and the evidence that made each candidate plausible, plus the declared candidate criteria context where provisional. | A candidate set is not a match group; ambiguity is never resolved by arbitrary selection (`PD-10`, `CN-07`, `BR-013`, `PR-031`). An `Unmatched / Exception` outcome does not require a candidate set. |
| **Match Group** | May be associated with a `Confirmed Match` outcome. References the confirmed relationship composition, constituent comparison-unit elements and canonical records, provenance, and supporting evidence. | Exists only for a `Confirmed Match`; applies only to its evaluated boundary (`PR-023`, `PR-035`, `BR-010`, `BR-023`). An `Unmatched / Exception` outcome does not require a match group. |
| **Boundary Outcome** | Recorded for an evaluated comparison unit or by the declared-recording path. References its comparison unit, boundary, disposition, `disposition_provenance`, reason category or explicit unresolved marker, run identity, snapshot, period context where supplied, and rule/configuration version. | Exactly one disposition per eligible unit; not a run status, technical failure, or financial action (`PR-021`, `PR-028`, `PR-051`, `PR-062`). A Candidate Set or Match Group is not a required intermediate step for every outcome. A `caller_declared` outcome has no evaluation rule/evidence basis to trace, and it is never presented as an evaluated result (`ADR-011`). |
| **Financial Discrepancy Condition** | Associates with boundary outcomes that have applicable observable financial conditions, and references documented settlement components, unexplained residuals, and supporting evidence where applicable. | Not proof of loss, fraud, or root cause; documented components are not automatic discrepancy categories (`BR-008`, `BR-014`, `PR-042`, `PR-046`). |
| **Technical Exception** | References the preserved validation or processing evidence, reason, source location where applicable, and technical condition context. | Separate from financial discrepancy conditions and boundary dispositions (`BR-015`, `BR-021`, `PR-004`, `PR-044`, `PR-045`; `ADR-008` proposed). |
| **Boundary evaluation at each adjacent boundary** | Every adjacent boundary named in the baseline is evaluated, and every eligible comparison unit at that boundary receives an explicit recorded outcome. The Payments ↔ Gateway Settlements boundary carries batch membership and documented gross-to-net components where supplied. | Outcomes are never blended across boundaries; amount meaning, record type, status, timing context, batch membership, and composition are evaluated together under the declared rule version, never on amount or date alone (`BR-001`, `BR-006`, `BR-010`, `PR-018`, `PR-030`; `OQ-004`). |

### 6.2 Required Distinctions

- `[Verified Fact]` A Candidate Set is not a Match Group. A Match Group exists only for a `Confirmed Match`; a Candidate Set only for an `Ambiguous Candidate` (`PD-10`, `BR-013`, `PR-031`). An `Unmatched / Exception` outcome is recorded directly for the evaluated comparison unit and does not require either a Candidate Set or a Match Group.
- `[Verified Fact]` An `Ambiguous Candidate` is not a `Confirmed Match` and is never counted as one (`PR-032`, `CN-07`).
- `[Verified Fact]` A Boundary Outcome is not necessarily a financial discrepancy. Every eligible unit receives a disposition, but only outcomes with applicable observable financial conditions proceed to financial classification (`BR-001`, `PR-021`; `component-architecture.md` §6.5).
- `[Verified Fact]` A Technical Exception is not a Financial Discrepancy Condition. Technical input and processing conditions never become financial discrepancies by themselves (`BR-015`, `BR-021`, `PR-004`, `PR-045`; `ADR-008` proposed).
- `[Verified Fact]` No unsupported relationship is inferred. A direct Order-to-Settlement Batch or Order-to-Bank Credit relationship is not established; stages relate only through the documented adjacent boundaries and intermediate records (`BR-001`; `reconciliation-domain-model.md` §6.4; `canonical-data-model.md` §7).
- `[Verified Fact]` A boundary outcome applies only to its evaluated boundary and comparison unit. It does not prove financial correctness beyond that boundary or prove bank receipt (`BR-001`, `BR-022`, `PR-035`).
- `[Verified Fact]` A `caller_declared` outcome is not an evaluated result. It is recorded with its provenance value, is never converted into an `engine_evaluated` outcome, and is never counted as evaluated coverage (`ADR-011`).

---

## 7. Evidence Lineage

`[Assumption]` Evidence lineage is conceptual and follows the existing Evidence Packet and evidence concepts. It does not define an evidence format, interface, or storage structure.

### 7.1 How an Evidence Packet Connects a Result to Its Supporting Evidence

| Evidence Element | Lineage Connection | Guardrails / References |
| :--- | :--- | :--- |
| **Original source evidence references** | References the preserved source records and source files considered, with supplied identifiers or references where available. | Links only to supported references; unavailable links are marked unavailable (`PR-047`, `PR-048`, `BR-002`). |
| **Canonical record references** | References the canonical records considered at the boundary and their provenance. | Canonical records are derived representations, not source evidence (`PR-008`–`PR-016`). |
| **Matching evidence** | Records the disposition, supporting evidence, missing evidence, contradictory evidence, and candidate set for ambiguity. | No single evidence dimension is universally decisive; missing evidence stays visible (`PR-035`, `PR-047`, `PR-049`; `conservative-matching-rules.md` §7). |
| **Boundary outcome** | Each evidence packet accompanies its boundary outcome. | One evidence packet per boundary outcome (`PR-047`, `BR-017`). |
| **Financial or technical condition context** | Records applicable financial condition detail or separate technical context where relevant to investigation. | Financial and technical context stay separate; never reclassified as financial evidence of loss (`BR-021`, `PR-054`, `BR-017`). |
| **Snapshot and run identity** | Retains the input snapshot and run identity that produced the outcome. | Run context attached to each evidence packet (`PR-051`, `PR-056`). |
| **Rule/configuration version** | Retains the declared rule/configuration version governing the assessment. | Required for explainability and comparison (`PR-035`, `PR-051`). |
| **Available, missing, contradictory, and unresolved evidence markers** | Explicitly marks which evidence exists, which is unavailable, which conflicts, and which remains unresolved. | Missing evidence must not appear as empty or clean (`PR-049`, `PR-067`, `BR-017`, `BR-022`). |

### 7.2 Why These Rules Apply

- `[Verified Fact]` Evidence packets must preserve source references rather than duplicate or replace source facts. Evidence quotes source facts while keeping them labelled as source facts, and it never replaces preserved source records (`PD-11`, `BR-002`, `PR-005`, `PR-047`).
- `[Verified Fact]` Missing evidence must remain visible. Missing or unavailable evidence is marked with its source reference and is not treated as complete or sufficient evidence (`BR-017`, `BR-022`, `PR-049`).
- `[Verified Fact]` Packet completeness does not prove evidence sufficiency, correctness, or approval. A complete packet may still contain insufficient evidence to confirm a match (`BR-017`, `BR-022`, `PR-050`; `conservative-matching-rules.md` §11.1).
- `[Verified Fact]` Evidence does not automatically prove root cause, fraud, or financial loss. Missing or unmatched data and unexplained residuals stay explicit and do not establish loss, error, or a confirmed root cause (`BR-008`, `BR-014`, `BR-022`, `PR-046`).
- `[Verified Fact]` Evidence availability, packet completeness, evidence sufficiency, coverage, and correctness are distinct concepts and must not be conflated (`BR-017`, `BR-022`; `conservative-matching-rules.md` §11.1).

---

## 8. Run and Rule Provenance

`[Assumption]` Run and rule provenance is conceptual. It does not define exact versioning formats or implementation mechanisms.

### 8.1 Provenance Context Associated with Each Reconciliation Run

| Provenance Element | Meaning | Guardrails / References |
| :--- | :--- | :--- |
| **Run identity** | The stable identity of one execution of MIZAN against a declared snapshot and rule/configuration version. | Unique per run; format deferred (`PR-056`, `OQ-001`; `ADR-010` proposed). |
| **Input snapshot reference** | The declared set of supplied files and their references for the run. | A run is bound to exactly one input snapshot (`PR-056`, `BR-018`). |
| **Source files included** | The files belonging to the declared snapshot, with file and snapshot references. | Recorded per supplied file; no supplied file is silently skipped (`PR-001`, `PR-005`). |
| **Source categories** | The declared categories of the included files: Orders, Payment Transactions, Gateway Settlements, and Bank Transactions. | Category context is recorded explicitly (`PR-001`, `BR-015`). |
| **Rule/configuration version** | The declared version of matching and processing rules applied in the run. | A run is bound to exactly one rule/configuration version (`PR-056`, `BR-018`). |
| **Period context where supplied** | The declared period context for the run where the source supplies one. | Recorded where supplied; period cutoff and in-flight handling remain unresolved (`OQ-023`, `PR-038`). |
| **Processing lifecycle context** | The overall status and progress context of the run. | Exact status vocabulary is not defined; run status stays separate from boundary dispositions (`PR-062`). |
| **Stage-level outcomes** | Per eligible in-scope source record: processed successfully, rejected with reason, or marked not applicable under a declared processing rule. | Reported and retained separately from boundary dispositions (`PR-045`, `PR-064`; `BR-001`). |
| **Produced reconciliation results** | The comparison units, candidate sets, match groups, boundary outcomes, and financial conditions produced in the run's declared scope. | Each result carries the run context (`PR-051`, `PR-056`). |
| **Technical exceptions** | Validation or processing conditions, including run-level conditions, associated with the run. | Never presented as a financial discrepancy (`PR-061`, `BR-021`; `ADR-008` proposed). |

### 8.2 Required Run-Provenance Rules

- `[Verified Fact]` A run must not mix snapshots or rule versions. A second snapshot or rule version requires a distinct run identity (`PR-056`, `PR-059`; `BR-018`).
- `[Verified Fact]` A new run must have a distinct identity. Reprocessing the same snapshot creates a distinct run with comparable results (`PR-057`, `PR-059`).
- `[Verified Fact]` Reprocessing the same snapshot must preserve previous run context. Prior runs, their identity, snapshot, rule version, results, and lineage are not overwritten (`PR-058`, `BR-018`; `ADR-010` proposed).
- `[Verified Fact]` Identical snapshot and rule versions should support comparable outcomes under a declared stable outcome identity (`PR-057`, `PR-060`).
- `[Verified Fact]` Repeatability or consistency does not prove reconciliation correctness (`BR-022`, `PR-070`).
- `[Verified Fact]` Reprocessing inconsistency is a run-level technical exception with the difference set visible. It is not automatically a financial discrepancy (`PR-061`, `BR-022`; `ADR-008` proposed).
- `[Verified Fact]` Run status must not change, mask, or replace a boundary disposition (`PR-062`, `BR-001`).
- `[Out of Scope]` Exact versioning formats, run-state enums, and implementation mechanisms are not defined here.

---

## 9. Forward and Backward Traceability

`[Assumption]` Forward and backward traceability are conceptual directions on the same lineage model. They use supported references and mark unavailable links explicitly.

### 9.1 Backward Traceability

**Backward traceability** starts from a recorded result or evidence artifact and follows its support back to original source evidence.

`[Assumption]` The conceptual backward chain is:

`Boundary Outcome, Financial Discrepancy Condition, or Evidence Packet` → `Reconciliation Run and rule/configuration version` → `Comparison Unit` → `Canonical Record(s)` → `Validation Result` → `Raw Source Record` → `Original Source File`.

| Starting Point | Backward Path | Guardrails / References |
| :--- | :--- | :--- |
| **Boundary Outcome** | Outcome → run identity and rule/configuration version → comparison unit → constituent canonical records → validation results → preserved raw source records → source files. | Every outcome links to its boundary, comparison unit, snapshot, period, run identity, rule/configuration version, and provenance value where applicable (`PR-051`, `PR-062`; `BR-018`; `ADR-011`). |
| **Financial Discrepancy Condition** | Condition → associated boundary outcome(s) → comparison unit → canonical records → validation results → raw source records → source files, plus documented components and residual evidence. | Not proof of loss, fraud, or root cause; documented components stay separate from residuals (`BR-008`, `PR-042`, `PR-046`). |
| **Evidence Packet** | Packet → outcome → comparison unit → canonical records → source references → raw source records → source files, plus run/rule context. | Links only to supported references; unavailable links are marked unavailable and not fabricated (`PR-048`, `PR-051`). |

`[Verified Fact]` Backward traceability must never fabricate a missing link or infer a relationship that available source evidence does not support (`PR-048`, `BR-002`, `ASM-013`).

### 9.2 Forward Traceability

**Forward traceability** starts from a preserved record or canonical record and shows the downstream results that depend on it.

| Starting Item | Downstream Items to Identify | Guardrails / References |
| :--- | :--- | :--- |
| **Raw Source Record** | Its validation result; whether it was released to canonical representation; which runs used its canonical record; which comparison units included it; which match groups or candidate sets involved it; which boundary outcomes and evidence packets depend on it; which investigation context references it where retained. | Invalid or rejected records have no canonical record; they remain traceable through validation results and technical conditions (`PR-003`–`PR-005`). |
| **Canonical Record** | Which runs used it; which comparison units included it; which match groups or candidate sets involved it; which boundary outcomes and evidence packets depend on it; which financial or technical conditions relate to it; which investigation context references it where retained. | One canonical record may participate in zero, one, or multiple comparison units (`BR-001`, `BR-023`, `PR-016`). |

### 9.3 Unavailable Links and Rejected Records

- `[Verified Fact]` When a link is unavailable, MIZAN records it as unavailable with its source reference. It does not invent a link, borrow an identifier from another source, or treat the missing link as proof of no relationship (`BR-002`, `PR-048`, `PR-049`, `ASM-013`).
- `[Verified Fact]` A rejected or invalid record has no canonical record and does not appear in boundary outcomes. It remains forward-traceable to its validation result, stage-level outcome, and technical condition (`PR-003`–`PR-005`, `PR-044`, `PR-045`).
- `[Verified Fact]` Not every source record must appear in a financial boundary outcome. A valid record may exist with zero applicable boundary evaluations, and not all eligible comparisons produce financial conditions (`BR-001`, `BR-021`).
- `[Verified Fact]` A boundary outcome applies only to its evaluated boundary and comparison unit. Forward traceability must not claim a broader relationship than the evidence supports (`BR-001`, `PR-035`).

### 9.4 Traceability Direction Diagram

`[Assumption]` This diagram shows conceptual backward and forward traceability directions. It does not define a database relationship or query design.

```mermaid
flowchart LR
    subgraph UP["Upstream Source Evidence"]
        SF["Original Source File"]
        RSR["Raw Source Record"]
    end

    subgraph MID["Validation and Representation"]
        VR["Validation Result"]
        CR["Canonical Record"]
    end

    subgraph DOWN["Processing and Results"]
        CU["Comparison Unit"]
        BO["Boundary Outcome"]
        COND["Condition"]
        EP["Evidence Packet"]
        IC["Investigation Context"]
    end

    SF -->|"forward"| RSR
    RSR -->|"forward"| VR
    VR -->|"forward, valid only"| CR
    CR -->|"forward"| CU
    CU -->|"forward"| BO
    BO -->|"forward"| COND
    BO -->|"forward"| EP
    COND -->|"forward"| EP
    EP -->|"forward, where retained"| IC
```

`[Verified Fact]` Backward traceability follows the same chain in reverse. The same reference links support both directions; no separate reverse-only store or identifier is assumed.

---

## 10. Missing, Contradictory, and Ambiguous Lineage

`[Assumption]` The handling below is conceptual. It records explicit states and does not repair lineages, infer links, or invent values.

### 10.1 Handling of Lineage Conditions

| Condition | Conceptual Handling | Must Not Be Done | References |
| :--- | :--- | :--- | :--- |
| **Missing source references** | Record the reference as unavailable with its source reference. Continue only with evidence that is actually available. | Fabricate a reference, infer uniqueness from another source, or treat absence as proof of no relationship. | `BR-002`, `PR-015`, `PR-026`, `PR-048`; `ASM-013` |
| **Missing identifiers** | Mark the identifier as unavailable rather than omitting it silently. Link only through available supported evidence under declared rules. | Substitute a MIZAN internal reference for a missing source identifier or borrow an identifier from another stage. | `BR-002`, `PR-015`, `PR-048`; `canonical-data-model.md` §8, §9 |
| **Unavailable source fields** | Retain the field as unavailable with its source reference, distinguishable from an empty value. | Default, guess, or infer the value from another source. | `PR-049`, `PR-012`, `PR-014`; `BR-002`, `BR-022` |
| **Incomplete evidence** | Mark which evidence exists and which is missing; state explicitly when evidence is insufficient to confirm a relationship. | Present incomplete evidence as complete, clean, or sufficient. | `PR-034`, `PR-049`, `PR-067`; `BR-017`, `BR-022` |
| **Contradictory source evidence** | Preserve conflicting evidence with both sides shown. Do not confirm a relationship while an unresolved contradiction remains. | Hide one side, choose arbitrarily, or confirm despite the conflict. | `PR-033`, `BR-013`, `BR-022`; `conservative-matching-rules.md` §7.1 |
| **Ambiguous candidate relationships** | Preserve the candidate set and its supporting evidence. Record `Ambiguous Candidate` and keep it unconfirmed for human review. | Select the first, nearest, highest-ranked, or any arbitrary candidate; count it as `Confirmed Match`. | `PD-10`, `CN-07`; `BR-013`, `PR-031`, `PR-032`; `ADR-005` recorded |
| **Rejected records** | Keep original values, file/snapshot reference, and source location. Record validation failure, stage-level outcome, and technical condition. | Delete the record, repair it, create a canonical record, or create a boundary disposition from the rejection alone. | `PR-003`–`PR-005`, `PR-044`, `PR-045`; `BR-015`, `BR-020`, `BR-021` |
| **Run-level processing inconsistencies** | Report a run-level technical exception with the difference set visible. Retain both runs' provenance and results. | Present the inconsistency as a financial discrepancy or overwrite prior run results. | `PR-061`, `PR-058`; `BR-022`; `ADR-008` and `ADR-010` proposed |
| **Unreadable file or failed extraction** | Preserve the original file and its available submission context. Preserve any records that were successfully extracted, where possible. Record the extraction or file-level failure explicitly against the file. | Claim that individual Raw Source Records exist when extraction was impossible, fabricate records, silently discard available evidence, or treat an unreadable file as an empty valid file. | `PR-001`, `PR-002`, `PR-003`, `PR-005`; `BR-015`; `source-data-and-ingestion-model.md` §4, §7.2 |

### 10.2 Why Missing Lineage Must Not Be Repaired Through Guesses or Cross-Source Inference

- `[Verified Fact]` Missing lineage is evidence about what the source did not supply or what processing could not establish. Repairing it would create a false link that no source record supports (`BR-002`, `PR-048`).
- `[Verified Fact]` Source systems are independent and do not guarantee shared identifiers (`ASM-013`, `BR-002`). An inferred cross-source link could confirm an incorrect relationship and misstate a reconciliation outcome (`PD-10`, `BR-013`).
- `[Verified Fact]` Evidence must remain defensible for human review. Fabricated provenance would hide limitations and undermine trust in every retained result (`BR-017`, `BR-022`, `BR-019`).
- `[Verified Fact]` The reconciliation engine must prefer an unresolved case over a wrong link (`CN-07`; `PD-10`).

### 10.3 Required Distinctions

| Distinction | Meaning | Must Not Be Confused With |
| :--- | :--- | :--- |
| **Missing data** | A value or field the source does not provide or provides incompletely. | A missing link or a technical failure. |
| **Missing lineage link** | A reference that is unavailable or cannot be established through supported evidence. | Missing data itself, or proof that no relationship exists. |
| **Contradictory evidence** | Available source evidence that conflicts across records or sources. | Missing evidence or a confirmed match. |
| **Ambiguous matching** | Two or more plausible candidates remain and available evidence does not disambiguate them. | A confirmed match, an unmatched record, or proof of loss. |
| **Technical processing failure** | A validation or processing condition with a reason and preserved-evidence reference. | A financial discrepancy, boundary disposition, or proof of loss. |

`[Verified Fact]` These distinctions follow the taxonomy concepts in [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md) §6 and are not reclassified here (`BR-015`, `BR-021`, `PR-004`, `PR-046`; `ADR-008` proposed).

---

## 11. Reprocessing and Historical Lineage

`[Assumption]` Historical lineage is conceptual. It does not define retention periods, version formats, or a comparison algorithm.

### 11.1 Lineage Behavior Across Multiple Runs

| Situation | Lineage and Provenance Behavior | Guardrails / References |
| :--- | :--- | :--- |
| **Same snapshot, same rule/configuration version** | A new run gets a distinct run identity and its own processing context. Both runs keep their lineage to the same preserved snapshot. Their outcomes are comparable under a declared stable outcome identity. | Repeatability does not prove correctness; prior run context is preserved (`PR-057`, `PR-058`, `PR-060`; `BR-022`). |
| **Same snapshot, different rule/configuration version** | A new declared run input with a distinct run identity and the new rule version. Prior run lineage and rule context remain preserved. Differences across runs are reported with both runs' provenance. | A changed rule version is a new declared input, not an overwrite (`PR-056`, `PR-059`; `BR-018`). |
| **New snapshot** | A new declared run input with a distinct run identity and snapshot reference. Prior snapshot evidence and prior run lineage remain preserved. | A run must not mix snapshots (`PR-056`, `PR-058`, `PR-059`). |
| **Re-uploaded source file** | Preserved with its new ingestion context. Prior preserved files and run lineage remain available. Repetition is recorded as an input condition where detected. | No prior evidence is overwritten (`PR-058`, `BR-020`; `source-data-and-ingestion-model.md` §13). |
| **Different results across runs** | Both runs' results and lineage remain preserved. Comparison reports added, dropped, changed, and regrouped outcomes with both runs' provenance. | A changed result does not automatically prove previous data was wrong (`PR-060`, `PR-061`, `PR-068`; `BR-022`). |

### 11.2 Historical Lineage Guardrails

- `[Verified Fact]` Previous run outputs and lineage context remain preserved (`PR-058`, `BR-018`; `ADR-010` proposed).
- `[Verified Fact]` New runs create distinct processing contexts and do not silently replace historical results (`PR-058`, `PR-059`).
- `[Verified Fact]` Comparisons between runs must retain both runs' provenance, including run identity, snapshot, rule/configuration version, and outcomes (`PR-060`, `PR-068`).
- `[Verified Fact]` A changed result does not automatically prove that previous data was wrong (`BR-022`, `PR-061`).
- `[Verified Fact]` A reprocessing inconsistency on identical snapshot and rules is a run-level technical exception, not automatically a financial discrepancy (`PR-061`, `BR-022`; `ADR-008` proposed). The comparison that detects it is defined in [run-comparison-design.md](../06-technical-design/run-comparison-design.md); lineage is retained for it and is not rewritten by it.
- `[Open Question]` Period cutoff and in-flight handling remain unresolved under `OQ-023` (`PR-038`). No cutoff rule is defined here.
- `[Open Question]` Retention scope for investigation status and notes remains unresolved under `OQ-025` (`PR-055`).

---

## 12. Lineage Integrity Requirements

`[Assumption]` The requirements below are conceptual. They do not define database foreign keys, indexes, physical constraints, or identifier formats.

| # | Integrity Requirement | Conceptual Requirement | Why It Is Important | References |
| :---: | :--- | :--- | :--- | :--- |
| 1 | **Stable internal references** | MIZAN-internal references for runs, comparison units, boundary outcomes, candidate sets, match groups, and evidence packets stay stable across the data lifecycle. | Stable references let comparison across runs and review of retained results rely on the same identity. | `PR-016`, `PR-060`; `OQ-001` |
| 2 | **Source-to-canonical traceability** | Every canonical record references its valid preserved raw source record, source file, source location where available, and validation result. | A reviewer can follow any canonical record back to the exact supplied evidence and validation outcome. | `PR-005`, `PR-016`, `PR-048`; `ADR-009` proposed |
| 3 | **Canonical-to-reconciliation traceability** | Every comparison unit references its constituent canonical records and provenance; every boundary outcome references its comparison unit and boundary. | Reconciliation results can explain which records and compositions were evaluated. | `BR-001`, `BR-023`, `PR-016`, `PR-051` |
| 4 | **Outcome-to-evidence traceability** | Every recorded boundary outcome links to its evidence packet; every evidence packet references its outcome, source evidence, and run/rule context. | Evidence supports review and keeps every outcome explainable. | `BR-017`, `PR-047`, `PR-048`, `PR-051` |
| 5 | **Run and snapshot consistency** | A run is bound to exactly one input snapshot and one rule/configuration version. Results carry the context of the run that produced them. | Prevents mixed contexts and makes reproducibility verifiable. | `BR-018`, `PR-056`, `PR-059`, `PR-062`; `ADR-010` proposed |
| 6 | **Rule/configuration provenance** | Each result retains the rule/configuration version applied in its run. | Outcomes can be interpreted and compared under the same declared rules. | `BR-018`, `PR-035`, `PR-051`; `ADR-010` proposed |
| 7 | **Immutable source evidence** | Preserved source files, raw source records, original values, source locations, and provenance are never modified, repaired, overwritten, or deleted. | Source facts remain the defensible basis for every derived result. | `PD-11`, `BR-002`, `BR-020`, `PR-003`–`PR-006`; `ADR-004` recorded |
| 8 | **Explicit unavailable links** | Unavailable references and unestablished links are recorded explicitly with their source reference. | Prevents silent gaps and stops missing links from looking clean or complete. | `BR-002`, `BR-022`, `PR-048`, `PR-049` |
| 9 | **No fabricated relationships** | No link, identifier, value, or cross-source relationship is inferred without supported evidence. No universal cross-system identifier is assumed. | Prevents false confirmation and preserves trust in outcomes. | `ASM-013`, `BR-002`, `PR-015`, `PR-048`; `conservative-matching-rules.md` §12 |
| 10 | **Preservation of historical lineage** | Prior runs, their provenance, and their lineage remain available for review and comparison. | History supports audit, investigation, and controlled reprocessing without silent replacement. | `BR-018`, `PR-058`, `PR-059`, `PR-060`; `ADR-010` proposed |

`[Verified Fact]` These requirements align with the canonical model invariants (`canonical-data-model.md` §11) and the conceptual persistence integrity requirements (`persistence-and-storage-design.md` §10). They do not weaken domain invariants (`reconciliation-domain-model.md` §9).

---

## 13. Example Traceability Scenario

`[Illustrative Example Only]` All values, dates, references, identifiers, and outcomes in this section are **illustrative synthetic examples** created only to explain traceability. They are **not** actual Northstar operational data, not real vendor data, and not project-wide identifiers or new ID prefixes. The example assumes a hypothetical declared rule version for illustration only. It does not define or propose matching rules, thresholds, fee rates, or settlement timing.

`[Assumption]` The example also assumes hypothetical candidate-generation criteria that are not defined in this document. Equal Net Payout amounts are only an observed shared attribute. Equal amounts alone do not establish a valid candidate relationship or confirm a match. The Candidate Set in §13.2 is illustrative and does not define or propose matching criteria. `OQ-004` remains unresolved.

### 13.1 Illustrative Source Records

| Source Category | Illustrative Record | Illustrative Supplied Values | Validation and Canonical Handling |
| :--- | :--- | :--- | :--- |
| **Orders** | Order record `EX-ORD-1` | Order reference `EX-ORD-1`; Order Amount `1,000.00 EGP`; order status as supplied; order timestamp (illustrative). | Preserved; passes record validation; becomes a Canonical Record. |
| **Payment Transactions** | Capture record `EX-CAP-1` | Capture reference `EX-CAP-1`; gateway transaction reference `EX-GW-1`; order reference `EX-ORD-1` where supplied; Captured Amount `1,000.00 EGP`; capture timestamp (illustrative). | Preserved; passes record validation; becomes a Canonical Record. |
| **Gateway Settlements** | Settlement Line `EX-SL-1` in Settlement Batch `EX-SB-1` | Settlement Batch reference `EX-SB-1`; Settlement Line reference `EX-SL-1`; gateway transaction reference `EX-GW-1`; Gross Amount `1,000.00 EGP`; documented Gateway Fee `20.00 EGP` as supplied in the report; Net Payout `980.00 EGP`; Settlement Date (illustrative). | Preserved; passes record validation; becomes a Canonical Record. The fee is documented source content, not a computed or assumed rate. |
| **Gateway Settlements** | Second Settlement Batch `EX-SB-2` | Settlement Batch reference `EX-SB-2`; Net Payout `980.00 EGP`; other details illustrative and unrelated to `EX-ORD-1`. | Preserved and represented; its relationship to `EX-ORD-1` is not established. |
| **Bank Transactions** | Bank Credit `EX-BNK-1` | Bank transaction reference `EX-BNK-1`; Bank Credit Amount `980.00 EGP`; Bank Posting Date (illustrative); bank narrative is **generic and truncated**, with no usable settlement batch reference. | Preserved; passes record validation; becomes a Canonical Record. The missing or limited narrative is marked as limited evidence. |
| **Orders (side example)** | Invalid record `EX-BAD-1` | Illustrative row with an unparseable amount. | Preserved with original values and source location; fails record validation; no Canonical Record; recorded as a technical condition. |

### 13.2 Illustrative Processing and Outcomes

| Step | Illustrative Result | Traceability Note |
| :--- | :--- | :--- |
| **Reconciliation Run** | Run `EX-RUN-1`, bound to the illustrative snapshot containing the four source files and one illustrative rule/configuration version. | Run identity, snapshot, and rule version are retained with each result. |
| **Orders ↔ Payments** | `Confirmed Match` for the comparison unit composed of `EX-ORD-1` and `EX-CAP-1`, under the hypothetical illustrative rule, supported by the supplied consistent order reference and compatible capture evidence. | A Match Group preserves the confirmed composition. This is illustrative only and proposes no rule. |
| **Payments ↔ Gateway Settlements** | `Confirmed Match` for the comparison unit linking `EX-CAP-1` to `EX-SL-1` in `EX-SB-1`, under the hypothetical illustrative rule, supported by the supplied gateway transaction reference `EX-GW-1` on the settlement line. Documented Gateway Fee `20.00 EGP` is retained as a documented component. | A Match Group preserves the composition. The fee is not treated as an unexplained residual or a discrepancy category. |
| **Gateway Settlements ↔ Bank Transactions** | `Ambiguous Candidate` for the bank-side comparison unit containing `EX-BNK-1`, with an illustrative Candidate Set listing `EX-SB-1` and `EX-SB-2` as hypothetical candidates under the illustrative candidate-generation criteria. The bank narrative is generic and truncated, and equal Net Payout `980.00 EGP` alone does not disambiguate the two candidates or establish that either is a valid candidate. | The candidate set is illustrative and preserved. No candidate is selected. The outcome is not counted as a confirmed match and does not prove loss. Candidate-generation criteria remain undefined (`OQ-004`). |
| **Technical condition** | Invalid record `EX-BAD-1` produces a validation failure and a technical condition, separate from all boundary outcomes. | It does not create a boundary disposition or a financial discrepancy. |
| **Evidence Packets** | One Evidence Packet per recorded boundary outcome, including the `Ambiguous Candidate` packet. | Each packet references its outcome, comparison unit, source records, canonical records, available and missing evidence, snapshot, run, and rule version. |

### 13.3 How a Reviewer Traces an Outcome Backward

`[Illustrative Example Only]` Starting from the `Ambiguous Candidate` at Gateway Settlements ↔ Bank Transactions:

1. The boundary outcome records the boundary, the comparison unit containing bank credit `EX-BNK-1`, disposition `Ambiguous Candidate`, and the run context (`EX-RUN-1`, illustrative snapshot, rule/configuration version).
2. The candidate set preserves the two illustrative candidates, `EX-SB-1` and `EX-SB-2`, under the hypothetical candidate-generation criteria, and the evidence that made each plausible. The equal Net Payout amount is recorded as an observed shared attribute and supporting evidence, not disambiguating evidence and not by itself proof of a valid candidate relationship.
3. The evidence packet shows that the bank narrative reference is generic and truncated. It marks the missing usable settlement reference as limited or unavailable evidence rather than fabricating a link.
4. The canonical records for `EX-BNK-1`, `EX-SB-1`, and `EX-SB-2` reference their valid raw source records, source locations, and source files.
5. Each raw source record retains its original supplied values, source category, file/snapshot reference, and provenance.
6. The same path from the `Confirmed Match` outcomes leads back through their match groups and comparison units to `EX-ORD-1`, `EX-CAP-1`, and `EX-SL-1`, and then to the original source files.
7. Separately, `EX-BAD-1` traces back to its original source file and row through its validation result and technical condition, and has no canonical record or boundary outcome.

### 13.4 What the Example Demonstrates

- `[Verified Fact]` Backward traceability from an outcome to source evidence without inventing a link.
- `[Verified Fact]` Preservation of ambiguity instead of forcing a confirmed match (`PD-10`, `BR-013`).
- `[Verified Fact]` Separation of a financial condition from a technical condition (`BR-021`).
- `[Verified Fact]` Retention of documented components separately from unexplained residuals (`BR-008`, `PR-042`).
- `[Verified Fact]` Traceability for rejected records without deletion (`PR-003`, `PR-004`).
- `[Verified Fact]` The example does not prove loss, error, fraud, or root cause, and does not define or propose candidate-generation or matching criteria. `OQ-004` remains unresolved.

---

## 14. Open Questions and Dependencies

### 14.1 Relevant Existing Open Questions

All existing Open Questions remain unresolved. No Open Question is resolved, downgraded, or closed by this document.

| Open Question | Impact on Lineage and Provenance |
| :--- | :--- |
| `OQ-001` | Identifier and traceability conventions affect file, snapshot, record, run, outcome, and evidence reference formats. No format or new prefix is defined here. |
| `OQ-003` | Source export structures affect which identifiers, references, and fields are available for lineage and how unavailable links are recorded. No schema is assumed. |
| `OQ-004` | Matching criteria affect comparison-unit composition, candidate sets, match groups, and decision outcomes. Lineage preserves decisions without defining criteria. |
| `OQ-005` | Synthetic dataset shape and volume affect the scale of lineage references and available scenario detail. No volume assumption is made. |
| `OQ-006` | The user interaction surface affects how a reviewer views and navigates backward and forward traceability. No interface is assumed. |
| `OQ-021` | Formal completeness sign-off ownership requires that completeness evidence is retained and reported as evidence only, without a claimed sign-off. |
| `OQ-023` | Period cutoff and in-flight handling affect period context, run scope, and how cross-period lineage is interpreted. Kept unresolved. |
| `OQ-025` | Scope of retained investigation status and notes affects investigation context lineage and historical retention. No retention period is defined. |
| `OQ-026` | Official Business Goal and KPI identifier convention; existing provisional labels are cited only as used in source documents. |
| `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-015`, `OQ-024` | Eligibility milestone, gateway/account scope, event scope, fee/timing parameters, order source of truth, and confirmation/capture sequence affect canonical entities and comparison units. None is resolved. |
| `OQ-016`–`OQ-020` | Approval authority, tie-breaking, source-change approval, escalation, and review ownership affect investigation context and governance scope. None is invented. |

### 14.2 Dependencies on Proposed ADRs

| Proposed ADR | Dependency | Current Status |
| :--- | :--- | :--- |
| `ADR-006` — PostgreSQL as the Intended Persistence Technology | Defines the accepted relational persistence direction for retained lineage and provenance context. No schema, tables, or lineage tool are defined here. | **Accepted** (`2026-12-29`) |
| `ADR-008` — Separation of Business Reconciliation Outcomes and Technical Processing Outcomes | Defines the separate technical and financial lineage paths retained between technical conditions and financial discrepancy conditions. | **Proposed** — not treated as approved |
| `ADR-009` — Evidence and Provenance as First-Class Architectural Concerns | Defines provenance and evidence as retained concerns with every outcome. This document details the conceptual lineage and provenance model. | **Proposed** — not treated as approved |
| `ADR-010` — Explicit Run Identity and Controlled Reprocessing | Defines run identity, history preservation, and controlled reprocessing that historical lineage depends on. | **Proposed** — not treated as approved |
| `ADR-011` — Boundary Outcome Provenance | Defines the stored provenance value that separates a declared disposition from an evaluated result, and forbids inferring provenance. | **Accepted** — approved by the Project Owner on `2026-12-28` |

`[Verified Fact]` Recorded ADRs (`ADR-001`–`ADR-005`) remain recorded. No ADR status is changed by this document.

### 14.3 Document-Local Assumptions and Open Notes

| # | Assumption or Open Note | Why Used | What Would Invalidate It |
| :---: | :--- | :--- | :--- |
| 1 | `[Assumption]` Lineage is the path of processing and assessments, and provenance is origin and context. | Keeps the two concepts distinct while showing how they complement each other. | An approved data architecture definition that defines the terms differently. |
| 2 | `[Assumption]` Lineage references are conceptual and use supported references, not physical keys or finalized formats. | Describes traceability without defining schema or identifier conventions (`OQ-001`). | An approved identifier convention or physical data design. |
| 3 | `[Assumption]` An input snapshot is the declared set of supplied files and their references for a run, with period context where supplied. | Explains run provenance and historical lineage. | An approved definition of input snapshot that differs. |
| 4 | `[Assumption]` The illustrative scenario in §13 is synthetic and hypothetical, including its illustrative rule version. | Explains traceability without implying actual Northstar data or proposing matching rules. | Not applicable; clearly labelled illustrative example. |
| 5 | `[Verified Fact]` Settlement-to-bank cardinality wording conflict is preserved in the source baseline: `company-profile.md` §5.4 says `1:1 or N:1`; detailed sources and `BR-010` include `1:1`, `1:N`, `N:1`. Lineage does not resolve the conflict. | Cross-document consistency note; recorded in `canonical-data-model.md` §7.2 and `reconciliation-domain-model.md` §10.2. | Project Owner resolution in source documents. |
| 6 | `[Verified Fact]` Document-local path note: this file uses `docs/05-data-architecture/`, and `DOCUMENTATION_INDEX.md` §5.B lists both `05-data-architecture/` and `06-technical-design/`. | Records the current path without creating a global `OQ` ID. | Not applicable; the approved index lists this folder. |
| 7 | `[Verified Fact]` No new global identifier, domain-rule prefix, decision ID, or Open Question ID is introduced by this document. | Preserves existing identifier conventions. | Not applicable; this is a guardrail, not an assumption. |

---

## 15. References and Change History

### 15.1 References

#### Governing Standards and Navigation

- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)

#### Business Documentation

- [company-profile.md](../01-business/company-profile.md)
- [business-context-and-operating-model.md](../01-business/business-context-and-operating-model.md)
- [current-state-financial-workflow.md](../01-business/current-state-financial-workflow.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

#### Domain Documentation

- [domain-glossary.md](../02-domain/domain-glossary.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

#### Product Documentation

- [product-vision-and-principles.md](../03-product/product-vision-and-principles.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [product-requirements.md](../03-product/product-requirements.md)

#### Architecture Documentation

- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [system-context-and-boundaries.md](../04-architecture/system-context-and-boundaries.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [component-architecture.md](../04-architecture/component-architecture.md)
- [data-flow-and-processing-architecture.md](../04-architecture/data-flow-and-processing-architecture.md)

#### Data Architecture Documentation

- [data-architecture-overview.md](./data-architecture-overview.md)
- [canonical-data-model.md](./canonical-data-model.md)
- [source-data-and-ingestion-model.md](./source-data-and-ingestion-model.md)
- [persistence-and-storage-design.md](./persistence-and-storage-design.md)

### 15.2 Change History

| Date | Version / Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-18` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of `docs/05-data-architecture/data-lineage-and-provenance.md` covering purpose and scope, lineage and provenance concepts, lineage principles, end-to-end data lineage mapped to stages A–L, source-to-canonical lineage, reconciliation lineage, evidence lineage, run and rule provenance, forward and backward traceability, missing/contradictory/ambiguous lineage, historical lineage across reprocessing, lineage integrity requirements, one illustrative traceability scenario, relevant Open Questions, and references. No existing document was modified, and no identifier was created, renumbered, or resolved. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review: added the boundary-evaluation row in §6.1 citing `PR-018` and `PR-030`; referenced the defined Run Comparison operation in §11.2. No Open Question resolved and no status changed. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation: corrected the stale §1.6 path note and §14.3 local path row to state that `DOCUMENTATION_INDEX.md` §5.B lists the approved ten-folder structure, including `05-data-architecture/` and `06-technical-design/`. No lineage rule, identifier, Open Question, or status changed. |
| `2026-12-28` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded the `ADR-011` provenance model in §4.1, §4.2, §6.1, §6.2, §9.1, and the §14.2 decision dependency table. Declared outcomes are separated from evaluated results, and provenance is never inferred. No lineage rule, Open Question, or status changed. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
