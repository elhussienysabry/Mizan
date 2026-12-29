# MIZAN — Canonical Processing Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Canonical Processing Design |
| **Document Path** | `docs/06-technical-design/canonical-processing-design.md` |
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
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [ingestion-and-validation-design.md](./ingestion-and-validation-design.md) (`Approved`) |
| **Primary Upstream Sources** | Data Architecture, Domain, Architecture, Product, and Business documents listed in §7 |

This document is `Approved`. It defines a proposed canonical processing design, not final source mappings, database DDL, or implementation code. PostgreSQL persistence and Python/Polars processing are accepted directions (`ADR-006`, `ADR-007`, `2026-12-29`).

### 1.2 Purpose and Scope

`[Verified Fact]` This document explains how MIZAN transforms valid preserved raw source records into a consistent, source-faithful canonical representation with provenance. It follows the concepts in [canonical-data-model.md](../05-data-architecture/canonical-data-model.md) and the contracts in [data-contracts-and-schemas.md](./data-contracts-and-schemas.md).

`[Project Decision]` MIZAN covers Online Card Payments only, `EGP` only, and synthetic CSV inputs. Source evidence is immutable. Canonical processing does not perform matching, construct comparison units, or decide financial correctness; those belong to later reconciliation stages.

`[Out of Scope]` Matching algorithms, comparison-unit construction, final source CSV mappings, Python or Polars implementation, database DDL, financial thresholds, business rules, and synthetic datasets.

---

## 2. Canonical Processing Flow

`[Verified Fact]` Only valid preserved raw records released by ingestion and validation enter canonical processing. Canonical records are MIZAN-derived representations; they never replace or overwrite the raw record.

1. **Receive validated raw records.** Accept records with a recorded valid validation result from the same run. Invalid or rejected records are not accepted and remain preserved in source evidence.
2. **Identify source category and entity type.** Use the declared source category and the declared source-to-canonical mapping to determine the represented entity type. Do not guess an entity type from partial values or another source.
3. **Apply the declared mapping.** Apply only the mapping and contract version declared for that entity type. Map supplied identifiers, status context, dates/timestamps, references, and amount concepts without changing their meaning. Absent optional fields remain explicit unavailable values.
4. **Normalize supported representations.** Apply only declared representation conventions for supported structural types and formats. Normalization must preserve source meaning and leave the original supplied value intact on the raw record. Malformed values are not repaired; unsupported or unmapped fields remain explicit rather than guessed.
5. **Preserve lifecycle and financial distinctions.** Keep payment events, settlement components, dates, status context, and amount concepts separate as supplied. Do not collapse them into generic statuses or amounts.
6. **Attach provenance and run context.** Link the canonical output to its raw record, validation result, source file/snapshot, reconciliation run, and applied canonical contract version.
7. **Produce canonical records.** Emit one canonical record per valid raw record with its typed amount entries and provenance for downstream comparison. This output is a representation, not a matching result or a financial conclusion.

---

## 3. Canonicalization Rules

| Rule | Required Design Behavior |
| :--- | :--- |
| **Preserve original source values** | The raw source record remains authoritative for original supplied values. The canonical record is derived from it and preserves source meaning, identifiers, statuses, dates, and amount concepts. |
| **Never silently repair missing or malformed values** | Missing optional values are marked unavailable; malformed values are handled through validation or a technical processing condition. No value is corrected, defaulted, inferred, or replaced. |
| **Separate source and internal identifiers** | Source-provided identifiers and references remain distinguishable from MIZAN internal identifiers. No universal cross-system identifier is created, and a missing source identifier is marked unavailable. |
| **Keep dates, timestamps, and business events distinct** | Order dates, capture timestamps, settlement dates, bank posting dates, optional value dates, and ingestion time stay distinct. Business events remain distinct; one event is not inferred from another stage's record. |
| **Preserve payment lifecycle concepts** | Payment Attempt, Authorization, Capture, Refund, Gateway Transaction references, Settlement Batch/Line, and Bank Transaction/Credit remain separate concepts. Authorization does not prove Capture; Capture does not prove Settlement or bank receipt. |
| **Use exact decimal financial amounts** | Every monetary value is represented as an exact decimal with its financial concept and `EGP` currency. Binary floating point, silent rounding, and value substitution are prohibited. Original source amount text remains on the raw record. |
| **Keep unavailable information explicit** | Unavailable fields carry an explicit marker and source context, distinguishable from empty, zero, or absent values. Values are not borrowed from another stage or source. |

`[Open Question]` Source status meanings, event-type labels, and field mappings are source-dependent and remain provisional (`OQ-003`, `OQ-005`). Canonical processing preserves supplied status and event context; it does not invent a universal status vocabulary or eligibility rule.

---

## 4. Entity and Amount Representation

| Source Category | Represented Canonical Entities | Essential Representation and Amount Distinctions |
| :--- | :--- | :--- |
| **Orders** | Order | Preserve supplied order identifier(s)/reference(s), as-supplied status, supplied order timestamps, and order amount (`EGP`). Carry supplied optional commercial context where available. Eligibility milestone and confirmation/capture sequence context remain provisional and are not decided here; order amount is not captured, settled, net payout, or banked amount. |
| **Payment Transactions** | Payment Attempt, Authorization, Capture, Refund, and Gateway Transaction/reference where supplied | Preserve supplied event/record type, source identifiers/references, status, timestamps, and source order/account references. Keep payment attempt, authorized, captured, and refunded amounts separate by concept. Authorization, Capture, and Refund remain distinct events; missing linking evidence stays unavailable, and no Refund is inferred from a settlement deduction. |
| **Gateway Settlement Records** | Settlement Batch; Settlement Line where supplied | Preserve supplied batch identifier, Settlement Date, Gross Amount, Net Payout, documented Gateway Fee/Refund Deduction/Adjustment components, Settlement Line details, and batch references where supplied. Keep gross, documented components, unexplained difference context, and net payout distinct. Missing line detail or component values remain unavailable; a Settlement Batch is not a Bank Transaction. |
| **Bank Transactions** | Bank Transaction; Bank Credit for incoming funds | Preserve supplied account context, posted `EGP` amount, Bank Posting Date, optional Value Date, transaction direction/type context, and bank reference or narrative as supplied. Missing, generic, or truncated narratives remain as supplied and are marked unavailable or limited. A Bank Credit is not proof that underlying orders or captures are correct. |

`[Verified Fact]` Different financial amount concepts must never be collapsed into one generic amount. Order value, captured amount, settlement gross, documented components, net payout, and bank credit belong to different lifecycle positions and populations. For example, a settlement batch may aggregate many captures (`N:1`), documented components may explain gross-to-net differences, and bank credits may differ from net payout because of charges, combined transfers, or split transfers. A single generic field would lose these meanings and could create false equality or false comparison results.

`[Open Question]` Final amount precision, scale, and rounding rules remain pending Project Owner approval. Canonical representation keeps exact decimal values and leaves unconfirmed precision or rounding behavior unresolved; it does not silently round during canonicalization.

---

## 5. Provenance and Processing Outcomes

| Link | Requirement |
| :--- | :--- |
| **Raw source record** | Direct reference from the canonical record to the valid preserved raw record, including source location where available. |
| **Validation result** | Reference to the same-run validation result that recorded the raw record as valid and released it for canonical processing. |
| **Source file and snapshot** | Reference retained through the raw record and run context to the preserved source file and input snapshot. |
| **Reconciliation run** | The canonical record is run-scoped and tied to the run that evaluated the snapshot under a declared rule/configuration version. |
| **Canonical contract version** | Record the applied canonical contract version so representation meaning remains identifiable across changes. |
| **Source category and entity type** | Retain the declared source category and represented entity type with the canonical record. |

**When a record cannot be canonicalized.** If a valid raw record cannot be mapped, typed, or represented under the declared contract version, canonical processing does not invent a value, force an entity type, or emit an incomplete canonical record as valid. It records a technical processing condition with the raw record reference, source location where available, processing stage, reason, and run context. The raw record remains preserved. The affected record receives an explicit technical or stage-level outcome and does not create a boundary disposition or financial discrepancy. Unrelated valid records continue normally; unavailable optional data alone does not prevent canonicalization because it is represented with an explicit unavailable marker.

`[Verified Fact]` A canonical record is a derived, source-faithful representation, not proof of financial correctness, a confirmed match, or a financial action. Canonicalization never modifies source evidence or converts a technical condition into a financial outcome.

---

### 5.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Canonical processing flow | `PR-003`, `PR-004`, `PR-005` | `BR-002` | `CAP-010` | `ADR-004` (Recorded) |
| §3 Canonicalization rules | `PR-016`, `PR-017` | `BR-002` | `CAP-011` | — |
| §4 Entity and amount representation | `PR-011`, `PR-017`, `PR-023` | `BR-005`, `BR-006`, `BR-008`, `BR-010` | `CAP-012`, `CAP-021` | `ADR-007` (Accepted) |
| §4 Lifecycle, status, and supplied-date distinctions | `PR-008`, `PR-009`, `PR-010`, `PR-012`, `PR-013`, `PR-014`, `PR-015`, `PR-036` | `BR-003`, `BR-004`, `BR-005`, `BR-011` | `CAP-011`, `CAP-012`, `CAP-022` | — |
| §5 Provenance and processing outcomes | `PR-045`, `PR-048` | `BR-001`, `BR-017` | `CAP-024`, `CAP-026` | `ADR-009` (Proposed) |

---

## 6. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Canonical Processing | What Can Proceed Now |
| :--- | :--- | :--- |
| `OQ-003`, `OQ-005` | Exact source structures, field names, status/event vocabularies, entity labels, and field availability remain open. | Preserve source values and provenance; maintain distinct entity and amount concepts; apply mappings only under declared contract versions. Concrete mappings and status interpretation remain provisional. |
| `OQ-010`, `OQ-024` | Order eligibility milestone and confirmation-versus-capture sequence rules remain open. | Carry eligibility and sequence context where supplied without applying rules. Do not encode eligibility or sequence decisions in canonicalization. |
| `OQ-012` | Refund, partial capture, chargeback, duplicate capture, and adjustment scope remains open. | Keep represented lifecycle entities and amount concepts distinct and preserve what the source supplies. Final in-scope event and component sets remain provisional; no related event is inferred. |
| `OQ-015` | Additional Orders source and order source-of-truth scope remain open. | Preserve source category/origin context and keep order representation extensible. Do not hard-code a single Orders source assumption. |
| `OQ-011` | Number of gateways and corporate bank accounts remains open. | Preserve supplied gateway/account context and keep references extensible. Do not assume one gateway or one bank account. |

`[Verified Fact]` No source fields, lifecycle rules, matching criteria, or financial thresholds are invented where these questions remain unresolved. Final field mappings, source-specific normalization rules, and amount precision/rounding rules remain provisional.

---

## 7. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [physical-database-design.md](./physical-database-design.md)

Data Architecture and Domain:
- [canonical-data-model.md](../05-data-architecture/canonical-data-model.md)
- [data-lineage-and-provenance.md](../05-data-architecture/data-lineage-and-provenance.md)
- [source-data-and-ingestion-model.md](../05-data-architecture/source-data-and-ingestion-model.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)

Product and Business:
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed canonical processing design. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review. Added §5.1 upstream traceability to existing `PR`/`BR`/`CAP`/`ADR` identifiers. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Corrected active `ADR-006` and `ADR-007` status references to Accepted. No decision, rule, Open Question, or approval status changed. |
