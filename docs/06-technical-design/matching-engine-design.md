# MIZAN — Matching Engine Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Matching Engine Design |
| **Document Path** | `docs/06-technical-design/matching-engine-design.md` |
| **Product Name** | **MIZAN** — Financial Reconciliation & Investigation Engine (`PD-01`) |
| **Case Study Context** | **Northstar Commerce** — fictional mid-sized Egyptian B2C e-commerce company (`PD-02`, `ASM-002`) |
| **Project Phase** | **`Technical Design`** (continuation of `Architecture & System Design`; baseline phase in `PD-01` / `CN-11` remains `Documentation and Discovery Phase`) |
| **Document Status** | `Approved` |
| **Approval State** | Approved |
| **Document Owner** | Project Owner |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner |
| **Last Updated** | `2026-12-31` |
| **Revision Review** | Approved by Project Owner on `2026-12-29` |
| **Governing Standards** | [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) (`Approved`) |
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [canonical-processing-design.md](./canonical-processing-design.md) (`Approved`) |
| **Governing Decision for Provenance** | [ADR-011](../04-architecture/architecture-decisions.md) (`Accepted`) |
| **Primary Upstream Sources** | Domain, Data Architecture, Architecture, Product, and Business documents listed in §8 |

This document is `Approved`. It defines the proposed technical structure and behavior of the Matching Engine, not an algorithm or implementation. PostgreSQL persistence and Python/Polars processing are accepted directions (`ADR-006`, `ADR-007`, `2026-12-29`).

### 1.2 Purpose and Scope

`[Verified Fact]` This document explains how MIZAN evaluates relationships between canonical records from adjacent financial stages and produces conservative boundary outcomes. It applies Conservative Matching (`PD-10`, `CN-07`) across Orders ↔ Payments, Payments ↔ Gateway Settlements, and Gateway Settlements ↔ Bank Transactions, using `EGP` only and Online Card Payments only.

`[Project Decision]` Matching is evidence-based, read-only, and never modifies source records or performs financial actions. Financial and technical conditions remain separate: this engine produces boundary dispositions, not technical validation results or confirmed financial loss conclusions.

`[Project Decision]` This document governs dispositions that the engine produces by evaluation. Every such outcome carries `disposition_provenance = engine_evaluated`. A disposition supplied by an external caller is recorded with `disposition_provenance = caller_declared`; it is not a result of this engine and does not imply that any step in §2 ran (`ADR-011`, §4.1).

`[Out of Scope]` Matching implementation code, scoring systems, machine-learning matching, database migrations, API/CLI contracts, and synthetic datasets. The Project Owner approved the complete Phase 8.7 policy package recorded in §7.1. `OQ-003` boundary keys are approved for policy; source-contract limitations remain. The remaining questions are listed in §7.

---

## 2. Matching Flow

`[Verified Fact]` Each eligible comparison unit receives exactly one boundary-level disposition for its declared boundary. Every recorded outcome also states how the disposition came to exist (§4.1). The engine operates on run-scoped canonical records and declared rule/configuration context.

1. **Receive eligible comparison units.** Accept eligible, run-scoped units with their boundary, member canonical-record references and composition (`1:1`, `1:N`, or `N:1`), eligibility basis, and run context. Reject units with broken references or inconsistent run/boundary context as technical contract failures, not financial outcomes.
2. **Identify the relevant boundary.** Use the unit's declared boundary: Orders ↔ Payments, Payments ↔ Gateway Settlements, or Gateway Settlements ↔ Bank Transactions. The boundary determines which stages, record types, amount concepts, dates, and composition are relevant.
3. **Evaluate available evidence.** Evaluate the evidence supplied by the member canonical records under the declared rule/configuration version: source references, `EGP` amounts and concepts, event/record types, statuses, relevant dates, batch membership, documented components, and relationship composition. Missing, unavailable, truncated, or conflicting evidence remains explicit.
4. **Identify possible relationships.** Identify candidate relationships and compositions permitted by the declared rules. Candidates are supporting possibilities, not decisions. No candidate is discarded, merged, ranked, or selected arbitrarily; candidate relationships support `1:1`, `1:N`, and `N:1` composition where applicable.
5. **Assess evidence sufficiency.** Evaluate whether available evidence establishes a relationship, leaves multiple plausible candidates, or confirms no supported counterpart. Sufficiency requires declared-rule compliance, sufficient disambiguation, supported composition, and no unresolved contradiction or missing required evidence. Equal amounts or similar dates alone do not establish sufficiency.
6. **Produce the boundary disposition.** Record exactly one of `Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`, with a reason category or explicit unresolved marker, and record `disposition_provenance = engine_evaluated` because this engine evaluated the unit. Attach a Match Group for a confirmed relationship and a Candidate Set for an ambiguous outcome, as applicable; an unmatched outcome has neither.
7. **Preserve supporting evidence.** Assemble the evidence packet for the outcome, linking participating records, compared amounts, provenance, rule version, reasons, candidate or confirmed composition, and explicit missing/conflicting evidence markers. The packet and outcome remain traceable to the run and source evidence.

`[Verified Fact]` Matching uses only evidence preserved or derived in the current run context. It does not repair missing values, infer undocumented components, or convert a technical validation failure into a boundary disposition.

---

## 3. Matching Principles

| Principle | Technical Design Meaning |
| :--- | :--- |
| **Matching is evidence-based** | Evaluate preserved source-grounded facts against declared rules. Every disposition must be explainable from available evidence; absence of evidence is not filled by assumption. |
| **Amount alone is insufficient** | Equal or near-equal `EGP` amounts can occur across unrelated records, repeated amounts, split or grouped payouts, partial captures, refunds, or duplicates. Amounts are evaluated with financial meaning and other available evidence. |
| **Multiple attributes may support a relationship** | References, transaction/event type, status, timing context, batch membership, documented components, and composition may corroborate one another. No single evidence dimension is treated as universally decisive. |
| **Missing or conflicting evidence remains visible** | Record unavailable, missing, truncated, or contradictory evidence with source references. Do not hide one side of a contradiction or confirm a relationship while a contradiction remains unresolved. |
| **Never select an arbitrary candidate** | Do not choose the first, closest, highest-ranked, or otherwise arbitrary candidate. No rank, score, confidence value, or automatic-selection field is produced. |
| **Ambiguous candidates remain ambiguous** | Multiple plausible candidates that available evidence cannot disambiguate produce `Ambiguous Candidate`; the full candidate set is preserved for human review and is never counted as a confirmed match. |
| **Confirmed matches require sufficient evidence** | `Confirmed Match` requires compliance with declared rules, sufficient disambiguation, supported composition, and no unresolved contradiction or missing required evidence. |
| **Respect declared cardinality** | Preserve `1:1`, `1:N`, and `N:1` compositions. Never force one-to-one pairing when the evaluated relationship allows multiple constituents. |

`[Project Decision]` Financial meanings remain distinct during matching: Authorization is not Capture, Capture is not Settlement or bank receipt, Gross Amount is not Net Payout, and Refund is not Refund Deduction. Matching never treats one as equivalent to another.

---

## 4. Matching Outcomes

| Disposition | Meaning | Associated Structure | Must Not Imply |
| :--- | :--- | :--- | :--- |
| **Confirmed Match** | The unit satisfies declared matching rules; supporting evidence sufficiently establishes the relationship and its composition under `1:1`, `1:N`, or `N:1`; no unresolved contradiction or missing required evidence prevents confirmation. | **Match Group** associated with this outcome only, preserving the confirmed constituent records and composition. | Financial correctness beyond the evaluated boundary, bank receipt, settlement, absence of source error, or correctness at other boundaries. |
| **Ambiguous Candidate** | Two or more plausible candidates satisfy declared candidate criteria, and available evidence does not sufficiently disambiguate them. | **Candidate Set** associated with this outcome only, preserving all plausible candidates and supporting evidence without ranking. | A confirmed relationship, an arbitrary selection, financial loss, fraud, error, or confirmed root cause. |
| **Unmatched / Exception** | No supported counterpart can be confirmed, and the unit is not ambiguous under declared candidate criteria. | Neither Match Group nor Candidate Set; reason category or explicit unresolved marker and evidence packet. | Missing money, financial loss, failed payment, gateway or bank failure, or a confirmed cause. |

**Use of Candidate Sets and Match Groups.** A Match Group exists only for a `Confirmed Match` and preserves which record(s) correspond to which counterpart(s), including multi-record composition. A Candidate Set exists only for an `Ambiguous Candidate` and preserves all plausible candidates without selecting one; it cannot be edited into a confirmed match. `Unmatched / Exception` has neither. Stage-level processing outcomes and run status remain separate from these boundary dispositions.

### 4.1 Declared and Evaluated Dispositions

`[Project Decision]` Every recorded boundary outcome carries one `disposition_provenance` value (`ADR-011`). The value states how the disposition came to exist. It does not state how much evidence supports it, and it does not state a financial conclusion.

| Value | Meaning | Produced by |
| :--- | :--- | :--- |
| `caller_declared` | An external caller supplied this disposition explicitly. No matching evaluation is implied, and no step in §2 is implied. | Only the declared-recording path. |
| `engine_evaluated` | The MIZAN engine produced this disposition by evaluating the comparison unit under the run's bound rule/configuration version, following §2. | Only the matching evaluation path. |

`[Project Decision]` A caller-declared outcome uses the same three disposition values and the same conditional structure as an evaluated outcome. It may carry a Match Group or a Candidate Set that matches its disposition. That composition is **declared**: it does not establish that a relationship was evaluated, that evidence was sufficient, or that a comparison happened.

`[Project Decision]` Provenance comes from the producing application code path, never from a user role. Writing a row through a repository insertion method never implies `engine_evaluated`; the writing path must state the value. `OQ-006` (interaction surface) remains open, and no user role is invented here.

`[Project Decision]` A declared outcome is not an evaluated result. These reads must check provenance:

| Question | Correct Read |
| :--- | :--- |
| Did the engine evaluate this unit? | Only an `engine_evaluated` outcome says yes. |
| Does this outcome count as evaluated coverage or a confirmed-match count? | Only `engine_evaluated` outcomes count. Declared outcomes are reported in their own group. |
| Can a declared outcome be replaced by a later evaluation of the same unit? | No. One outcome exists per `(run_id, comparison_unit_id)`. A later evaluation needs a new Matching Run and its own Comparison Unit. |
| Did the caller's declared composition become an evaluated match? | No. It stays declared. |

`[Verified Fact]` The disposition value alone never establishes provenance. Two outcomes with the same disposition and different provenance are different records with different meanings.

### Illustrative Applications

`[Assumption]` These are short designed illustrations, not matching rules or thresholds.

| Situation | Conservative Technical Behavior |
| :--- | :--- |
| Two settlement payouts have similar `EGP` amounts and nearby dates; the bank credit reference is truncated and available evidence cannot distinguish the payouts. | Preserve both plausible candidates in a Candidate Set and record `Ambiguous Candidate`. Do not pick the closer date or larger match; do not conclude loss or error. |
| One settlement payout is supported as split across two bank credits under the declared rule and available batch/bank evidence. | Record `Confirmed Match` with `1:N` composition in a Match Group containing all constituent links and evidence; do not mark the second credit as missing or the split as a duplicate. |
| An Order has an Authorization record but no Capture evidence. | Authorization does not prove Capture. Evaluate only under declared eligibility and matching rules; do not treat the authorization amount as captured money or conclude the order is definitely unpaid. |

---

## 5. Relationship Cardinality

| Shape | Typical Context | Matching Consequence |
| :--- | :--- | :--- |
| **`1:1`** | One record corresponds to one counterpart, such as a typical finalized settlement payout to one bank credit or an order to one full capture where applicable. | Preserve a direct pairing only when evidence supports it. Do not infer pairing from equal amount or proximity alone. |
| **`1:N`** | One payout is split across multiple bank credits; one Order has multiple captures; or multiple Payment Attempts exist for one Order. | Evaluate the full composition; do not force one-to-one pairing or treat multiple legitimate constituents as duplicates or missing by cardinality alone. |
| **`N:1`** | Multiple settlement batches are grouped into one bank credit; a settlement batch aggregates multiple captures, refunds, and documented deductions; or one Order has multiple captures examined against its value. | Preserve constituent links and grouping. A successful confirmed relationship records the composition in its Match Group; unsupported grouping remains unconfirmed. |

`[Verified Fact]` Cardinality matters because one raw record count from one stage is not a directly comparable denominator for another stage. Relationship composition must be reflected in the comparison unit before evaluation; raw counts from different stages are not treated as equivalent units (`BR-023`). The settlement-to-bank wording conflict recorded in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §9.4 remains preserved; this document does not resolve it.

---

## 6. Evidence and Explainability

Every outcome must be explainable from traceable evidence. The Evidence Packet and related records retain:

| Element | Retained Content |
| :--- | :--- |
| **Participating canonical records** | Member canonical-record references, represented entity types, and their role in the compared unit. |
| **Identifiers and references** | Source-provided identifiers/references where available, distinguished from MIZAN internal references; absent references marked unavailable. |
| **Compared financial amounts** | Exact decimal `EGP` values with their financial concepts and availability state; gross, components, net, captured, refunded, and bank credit amounts remain distinct. |
| **Source provenance** | References through raw source records to files, source locations, and input snapshot; traceability is backward to source evidence and forward to outcomes. |
| **Rule/configuration version** | The immutable declared rule version applied, including provisional labeling where applicable. |
| **Reasons supporting the outcome** | Disposition, reason category or explicit unresolved marker, and the declared rule/evidence basis for the decision. |
| **Disposition provenance** | `caller_declared` or `engine_evaluated`, with the recording path. A declared outcome states no rule/evidence basis for a decision, because no evaluation occurred. |
| **Missing or conflicting evidence** | Explicit unavailable/missing markers, limited or truncated references, contradictions, and insufficient-evidence state. |
| **Conditional composition** | Match Group composition for `Confirmed Match`, or the complete unranked Candidate Set for `Ambiguous Candidate`. |
| **Run context** | Run identity, snapshot, boundary, comparison unit, and period context where supplied. |

`[Verified Fact]` Evidence availability, packet completeness, and evidence sufficiency are distinct. A complete packet with explicit unavailable markers does not prove evidence is sufficient to confirm a relationship. Packet completeness and `Confirmed Match` never establish proof of financial correctness, loss, or root cause.

### 6.1 Upstream Traceability

Each part of this design rests on existing identifiers. No new identifier is introduced.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Matching flow, §3 principles | `PR-016`, `PR-022`, `PR-029`, `PR-030` | `BR-013` | `CAP-017`, `CAP-018` | `ADR-005` (Recorded) |
| §4 Three dispositions | `PR-028`, `PR-030`, `PR-066` | `BR-001`, `BR-013`, `BR-014` | `CAP-018`, `CAP-019` | `ADR-001`, `ADR-005` |
| §5 Cardinality and composition | `PR-023`, `PR-031` | `BR-010`, `BR-023` | `CAP-021` | `ADR-005` |
| §4 Candidate sets and insufficient evidence | `PR-031`, `PR-032`, `PR-034` | `BR-013`, `BR-014` | `CAP-018`, `CAP-019` | `ADR-005` (Recorded) |
| §4, §6 Disposition reporting and explainability | `PR-021`, `PR-035` | `BR-001`, `BR-017` | `CAP-027`, `CAP-030` | `ADR-009` (Proposed) |
| §6 Evidence and explainability | `PR-047`, `PR-048`, `PR-049`, `PR-050` | `BR-002`, `BR-017` | `CAP-026`–`CAP-028` | `ADR-009` (Proposed) |
| §3 Limited or contradictory references, §6 unavailable markers | `PR-026`, `PR-033` | `BR-002`, `BR-013`, `BR-022` | `CAP-019`, `CAP-028` | `ADR-005` (Recorded) |
| §7 Rule version and Open Questions | `PR-020`, `PR-056` | `BR-018` | `CAP-036` | `ADR-010` (Proposed) |

`[Verified Fact]` This engine produces dispositions. It does not compare runs. Run Comparison reads the recorded dispositions and compositions and is specified in [run-comparison-design.md](./run-comparison-design.md).

---

## 7. Dependencies and Open Questions

### 7.1 Final Approved Phase 8.7 Policy Decision Record

`[Project Decision]` The Project Owner approved the six matching policy groups and the complete final Phase 8.7 policy package on `2026-12-29`. These decisions govern the Matching Evaluation Engine. They do not authorize matching implementation or a database schema change.

| Policy group | Approved decision |
| :--- | :--- |
| **Matching rules** | Use exact equality on the link attributes declared by the bound rule version. Use composite composition only when the Comparison Unit declares it. Required attributes are boundary-specific. Each run binds one immutable rule version. Identical inputs and rule version must produce deterministic results. |
| **Tolerance** | Monetary tolerance is absolute `0.00 EGP`. No relative tolerance is allowed. Compare exact decimal values with no rounding before comparison. The tolerance limit is inclusive. The default date window is zero days. A matching date window stays separate from timing-exception classification. |
| **Candidate criteria** | Candidates stay inside the same run, snapshot, and boundary. Cross-run and cross-snapshot candidates are prohibited. Select every candidate that satisfies the approved exact keys and scope filters. No candidate ranking or scoring. |
| **Ambiguity** | One valid candidate with sufficient evidence produces `Confirmed Match`. Multiple valid candidates produce `Ambiguous Candidate`. No plausible candidate produces `Unmatched / Exception`. Insufficient disambiguating evidence preserves ambiguity. Unknown eligibility stays `Undetermined`. No automatic tie-breaking. |
| **Eligibility** | `Eligible`: required attributes and scope conditions pass. `Ineligible`: a declared disqualifying condition is proven. `Undetermined`: required evidence is missing, unavailable, or contradictory. Missing evidence must not automatically become `Ineligible`. |
| **Sequence** | Preserve every raw record independently. Repeated business references are not deduplicated. Sequence is evidence context, not a ranking mechanism. Evaluate each boundary independently. |

`[Project Decision]` The initial engine scope excludes refunds, partial captures, chargebacks, and adjustments. Cross-gateway matching, cross-bank-account matching, cross-period matching, and settlement-to-bank gross-to-net reconstruction are also excluded or deferred. Excluded records keep their ingestion and canonical lineage. A run may declare several independent scopes, but candidate matching must not cross those scopes.

`[Verified Fact]` No current boundary has a guaranteed exact structured cross-boundary key.

| Boundary | Current exact-link status | Approved decision |
| :--- | :--- | :--- |
| **Orders ↔ Payments** | `orders.order_reference` equals `payments.merchant_order_reference` only when the optional payment field is present. | Conditional exact-key evaluation is approved. Payments that omit the field stay `Undetermined`. Do not infer a link. Full coverage needs the external source change in §7.2. |
| **Payments ↔ Gateway Settlements** | `payments.gateway_reference` equals `gateway_settlement_lines.gateway_reference` only when optional line detail exists. The batch row has no payment or gateway reference. | Line-detail-only exact-key evaluation is approved. Batches without line detail are outside the initial scope. Do not infer a link. |
| **Gateway Settlements ↔ Bank Transactions** | No bank field carries `settlement_batch_id`. `bank_reference` and `narrative` are optional free text. | Deferred. No free-text matching. A structured key or shared credit reference is required. |

`[Project Decision]` `OQ-003` is resolved for policy. `OQ-004` is partially resolved by the six approved policy groups. `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, `OQ-023`, and `OQ-024` are resolved for approved policy. External source-contract limitations remain. `OQ-006` and `ADR-011` provenance rules are unchanged.

`[Project Decision]` The final approved decisions are recorded in [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md) §14.3 to §14.9. In summary:

- `OQ-010` and `OQ-024`: `confirmed` and `fulfilled` are positive eligibility statuses; `cancelled` is `Ineligible`; missing status is `Undetermined`. Authorization does not have to precede capture. Temporal order alone never creates `Ineligible`. There is no confirmation timestamp.
- `OQ-011`: a run declares one or more independent scopes. Each scope binds one gateway and one bank account. Scope equality is a required candidate filter. Scope metadata must be validated and traceable. Current row fields cannot enforce gateway scope or settlement payout account.
- `OQ-012`: initial scope uses only `capture`/`captured` payments and `line_type = capture` settlement lines. Refunds, partial captures, chargebacks, and adjustments are excluded. No partial-capture or chargeback indicator exists.
- `OQ-014`: do not reconstruct gross-to-net. Compare only supplied `net_payout` to linked bank credits after a structured settlements↔bank key exists. Do not derive fees, VAT, adjustments, residuals, cadence, or cutoff.
- `OQ-023`: cross-period matching is deferred. Period-edge outcomes may be unmatched and need manual review.

### 7.2 Phase 8.8 Supported Boundaries and External Dependencies

| Boundary | Phase 8.8 status | Required validated scope | Required evidence |
| :--- | :--- | :--- | :--- |
| **Orders ↔ Payments** | Supported with conditional exact-key evaluation. | Each declared scope in the run binds one gateway and one bank account, validated and traceable to the input. Row fields do not carry gateway identity. | `orders.order_reference`, `payments.merchant_order_reference`, capture event, amount, currency, status, and rule version. Missing order reference gives `Undetermined`. |
| **Payments ↔ Gateway Settlements** | Supported only when settlement line detail exists. | Each declared scope in the run binds one gateway and one bank account, validated and traceable to the input. | `payments.gateway_reference`, `gateway_settlement_lines.gateway_reference`, `settlement_batch_id`, line type `capture`, amount, currency, status, and rule version. |
| **Gateway Settlements ↔ Bank Transactions** | Deferred. | Not established. Do not evaluate. | A structured settlement batch identifier or shared structured credit reference. Free text is not evidence. |

`[External Dependency]` The source-contract recommendations in §7.3 are not implemented. No external source has changed. A missing source field stays unavailable. Do not use a fallback or infer a value.

### 7.3 Source-Contract Recommendations

The Project Owner approved preparing these recommendations. They are not implemented.

1. Make `merchant_order_reference` mandatory on payment records, or accept incomplete coverage.
2. Make settlement line detail mandatory, or provide a structured batch-to-payment reference.
3. Add a structured settlement batch identifier or shared credit reference to bank transactions.
4. Provide explicit gateway identity on relevant payment and settlement records, or validate one gateway per input file.
5. Provide payout account reference on settlement batches.
6. Add explicit partial-capture and chargeback indicators only if those events enter a future scope.

`[Verified Fact]` The approved policy does not make an unavailable source field available. Policy approval and source capability stay separate.

### 7.4 Phase 8.13 matching rule version registration and result retrieval

`[Project Decision]` Phase 8.13 (End-to-End Integration) is approved (`ADR-013`). Matching remains read-only and continues to apply the approved Phase 8.7 and Phase 8.8 rules. Phase 8.13 adds no matching rule, tolerance, ranking, score, or candidate-selection policy.

`[Verified Fact]` `RegisterMatchingRuleVersionUseCase` is the application path that registers one immutable matching rule configuration version. It builds the payload with the existing matching-rule builder, validates it with the existing validator, reuses an identical existing version label, and rejects a conflicting definition for the same label. It invents no rule content.

`[Verified Fact]` After matching execution, `GetMatchingRunResultUseCase` returns stored comparison units, including one-sided eligible, ineligible, and undetermined units, and stored boundary outcomes with provenance and linked evidence-packet identifiers. The query does not evaluate matching and does not write outcomes.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [physical-database-design.md](./physical-database-design.md)
- [run-comparison-design.md](./run-comparison-design.md)

Domain:
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)

Architecture, product, and business:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [product-requirements.md](../03-product/product-requirements.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Matching Engine design. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review. Added §6.1 upstream traceability to existing `PR`/`BR`/`CAP`/`ADR` identifiers and stated the responsibility split with Run Comparison; narrowed the `OQ-004` effect so the comparison mechanism is not presented as blocked. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-28` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Added the `ADR-011` provenance model at the Project Owner's direction: §1.2 scope note, §2 intent and step 6, new §4.1 on declared and evaluated dispositions, and a provenance row in the §6 evidence elements. No matching rule, tolerance, criterion, composition rule, or Open Question changed; `OQ-004` remains unresolved. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the six Project Owner-approved Phase 8.7 policy groups in §7.1: matching rules, tolerance, candidate criteria, ambiguity, eligibility, and sequence. Added proposed initial scope exclusions, the source-link-key finding, and the remaining Open Question effects. `OQ-004` is partially resolved; `OQ-003`, `OQ-010`, `OQ-011`, `OQ-012`, `OQ-014`, and `OQ-023` remain open. No code, schema, migration, or application behavior changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Final closure review. Replaced the single link-key paragraph with a per-boundary recommendation table: orders↔payments supported with a conditional exact key; payments↔settlements supported only with line detail; settlements↔bank deferred until a structured key exists. Added concise proposals for OQ-010/OQ-024 eligibility and sequence, OQ-011 scopes, OQ-012 initial event scope, OQ-014 net-payout limits, and OQ-023 period deferral. No code, schema, migration, or application behavior changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded the Project Owner-approved Phase 8.7 final policy package. Converted the boundary and Open Question proposals into Project Decisions. Added §7.2 Phase 8.8 supported-boundary matrix and §7.3 source-contract recommendations. External source changes remain unimplemented. No code, schema, migration, or application behavior changed. Project Owner re-review required. |
| `2026-12-29` | `Approved` | Project Owner | Approved the revised Phase 8.7 document and accepted `ADR-006` and `ADR-007`. Updated the technology-direction note. No code, schema, migration, or application behavior changed. |
| `2026-12-29` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Phase 8.8 consistency sweep. Clarified in §7.2 that each declared scope in the run binds one gateway and one bank account. Updated active ADR status references for `ADR-006` and `ADR-007`. No boundary scope, policy, status, or approval changed. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Recorded Phase 8.13 matching rule version registration and read-only result retrieval in §7.4. No matching rule, tolerance, criterion, composition rule, Open Question, or approval status changed. Project Owner re-review required. |
| `2026-12-31` | `Approved` *(revision pending re-review)* | Project Owner | Formal approval of Phase 8.13 and `ADR-013`, including application registration of matching rule versions. No matching rule or Open Question changed. |
