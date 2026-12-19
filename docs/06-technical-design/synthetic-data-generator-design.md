# MIZAN — Synthetic Data Generator Design

## 1. Document Purpose and Status

### 1.1 Document Metadata

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Synthetic Data Generator Design |
| **Document Path** | `docs/06-technical-design/synthetic-data-generator-design.md` |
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
| **Governing Technical Design Documents** | [technical-design-overview.md](./technical-design-overview.md), [data-contracts-and-schemas.md](./data-contracts-and-schemas.md), [testing-strategy-and-technical-verification.md](./testing-strategy-and-technical-verification.md), [ingestion-and-validation-design.md](./ingestion-and-validation-design.md), [canonical-processing-design.md](./canonical-processing-design.md), [matching-engine-design.md](./matching-engine-design.md), [reconciliation-execution-design.md](./reconciliation-execution-design.md) (`Approved`) |
| **Primary Upstream Sources** | Business, Domain, Product, Architecture, and Data Architecture documents listed in §8 |

This document is `Approved`. It defines proposed synthetic data generation responsibilities, scenario categories, and declared expectations, not generator code, datasets, CSV files, or fixtures. Scenario definitions, generated source data, and expected results remain conceptually separate artifacts.

### 1.2 Purpose and Scope

`[Verified Fact]` MIZAN requires controlled synthetic financial data because no live source integrations exist and all evaluation uses synthetic inputs (`PD-08`, `CN-03`, `PD-09`). The fictional **Northstar Commerce** case study supplies the business context (`PD-02`, `ASM-002`), and the four supported input categories and contracts are defined in [data-contracts-and-schemas.md](./data-contracts-and-schemas.md).

`[Verified Fact]` Generated data is **case-study material**, not real financial evidence. It does not represent actual Northstar Commerce transactions, real gateway or bank exports, verified incidents, or real-world behavior. Scenario parameters, volume, and discrepancy patterns remain open (`OQ-005`).

`[Project Decision]` Generation covers synthetic CSV inputs for Orders, Payment Transactions, Gateway Settlements, and Bank Transactions in `EGP` only under Online Card Payments only. Generated data is used for development, reconciliation testing, and technical verification as defined in [testing-strategy-and-technical-verification.md](./testing-strategy-and-technical-verification.md).

`[Out of Scope]` Actual datasets, CSV files, generator scripts, code, test fixtures, vendor-specific file schemas, fee rates, timing thresholds, matching rules, business policies, and extensions beyond the approved MVP scope.

---

## 2. Synthetic Data Principles

| Principle | Required Generation Behavior |
| :--- | :--- |
| **Financial consistency across related records** | Records that represent related events across sources must tell a coherent financial story: order values, captures, settlement components, net payouts, and bank credits relate consistently unless the scenario deliberately introduces an explained difference. Cross-source differences must be intentional, documented in the scenario definition, and never accidental artifacts of generation. |
| **Separate scenario definition, generated data, and expected results** | Each scenario keeps three artifacts conceptually distinct: the **scenario definition** (the intended financial situation, relationships, conditions, scope, and declared parameters), the **generated source data** (the synthetic CSV files supplied to MIZAN), and the **expected results / evaluation reference** (the independent expected behavior and limitations used by verification). Expected results must not be derived from the same matching or processing logic under test, so a shared mistaken assumption cannot validate itself. |
| **Reproducibility and controlled variation** | Reproducibility depends on the complete set of declared generation inputs: the applicable generator version, the scenario definition and its version, and the declared parameters. Identical declared generation inputs reproduce the same synthetic dataset. Any change to a declared generation input must be traceable so dataset differences are explainable rather than attributed to uncontrolled randomness. Controlled variation changes only declared parameters. |
| **Traceability with separated metadata** | Every generated record can be traced back to its scenario definition outside the system under test, while three metadata kinds stay distinct: generator-side linkage metadata, ordinary source CSV fields presented to MIZAN as source evidence, and external evaluation/reference metadata used to assess expected outcomes. |
| **No synthetic assumptions presented as business facts** | Generated values, labels, and scenarios are explicitly labeled synthetic. Generator choices must not be presented as real Northstar Commerce behavior, real vendor formats, or approved business rules. |

`[Verified Fact]` Generation must not embed unresolved business rules as if they were decided. Where a scenario depends on an open question, the scenario definition must mark that dependency and distinguish structural expectations from rule-dependent expectations. Expected results remain an independent evaluation reference: they are not produced by the matching or processing logic being tested, and they preserve provisional or unresolved outcomes wherever the relevant Open Questions remain open.

---

## 3. Source Data Generation

`[Assumption]` The generator is responsible for creating supplied synthetic CSV inputs for four source categories and for coordinating them as one designed scenario. Final field sets and export structures remain provisional (`OQ-003`, `OQ-005`); only declared data contracts and conceptual content are targeted, not vendor-specific formats.

| Source Category | Intended Generation Responsibilities | Cross-Source Relationship to Preserve |
| :--- | :--- | :--- |
| **Orders** | Supplied order records with identifiers/references, expected order amount in `EGP`, order status context, and order timestamps where the scenario and contract provide them. | Establish the expected commercial value and commercial lifecycle context that payment evidence may or may not correspond to in the scenario. |
| **Payment Transactions** | Payment lifecycle records as supported by the scenario: Payment Attempts, Authorizations, Captures, Refunds where in scope, gateway references, statuses, and timestamps as supplied. | Reflect which captured, authorized, failed, or refunded events correspond to an order, including multiple attempts, partial or multiple captures where supported, and absent or mismatched payment evidence when planned. |
| **Gateway Settlements** | Settlement Batches, settlement dates, gross amounts, net payouts, documented components where the scenario supplies them, and Settlement Line detail only where the scenario and provisional structure support it. Missing line detail is generated as unavailable context, not fabricated. | Connect eligible captures, refunds, and documented deductions to batch composition, including `N:1` batch aggregation and supported split or grouped payout scenarios. |
| **Bank Transactions** | Bank transaction records with supplied account context, posted `EGP` amounts, posting dates, optional value dates, direction/type context, and bank references or narratives as supplied, including missing, generic, or truncated narratives when intended. | Represent bank-origin evidence of credits that may correspond to settlement net payouts under `1:1`, `1:N`, or `N:1` composition, or intentionally lack a supported counterpart. |

`[Verified Fact]` The four sources must never be generated independently in a way that creates accidental inconsistencies or accidental matches. Scenario definitions direct which relationships are intended, which evidence is unavailable, and which differences are deliberate. Source identifiers and references remain distinguishable from MIZAN internal identifiers, and unavailable information is generated explicitly as unavailable rather than defaulted.

`[Verified Fact]` Generated source data contains only ordinary source evidence: the fields a supplied export would contain under the declared contracts, with source-like provenance and source locations. MIZAN must not receive generator-only scenario identifiers, expected-match labels, hidden relationship mappings, or evaluation answers as part of its source evidence. Generator-side linkage metadata and external evaluation/reference metadata remain outside the supplied CSV files, so traceability back to the scenario definition is preserved without disclosing intended matches or expected outcomes to the system under test.

---

## 4. Scenario Categories

`[Assumption]` The table below lists scenario categories, their generation purpose, and their current status; §4.1 further distinguishes structural representability, MVP verification support, and deferred or provisional status. Provisional categories can be structurally generated, but their rule-dependent expected outcomes cannot be finalized until the relevant Open Questions are resolved.

| Scenario Category | Generation Purpose | Status |
| :--- | :--- | :--- |
| **Normal successful reconciliation** | Generate coherent orders, captured payments, settlements, and bank credits that satisfy declared rules at each boundary so supported matching, evidence completeness, and run completion can be verified. | Can be defined structurally now; final matching/eligibility rules await `OQ-004`, `OQ-010`. |
| **Supported one-to-many and many-to-one relationships** | Generate supported `1:N` (split payout or multiple captures) and `N:1` (grouped payouts, batch aggregation) compositions to verify keyed comparison-unit behavior and Match Group preservation rather than forced one-to-one pairing. | Structurally definable now; exact comparison-unit rules await `OQ-004`. |
| **Missing counterparts** | Generate orders without supported capture, captures absent from expected settlement evidence, or settlement payouts without supported bank credit, to verify explicit `Unmatched / Exception` outcomes, missing-evidence visibility, and absence of unsupported loss claims. | Can be generated now; expected eligibility and disposition detail remain rule-dependent (`OQ-004`, `OQ-010`, `OQ-011`, `OQ-023`). |
| **Duplicate and repeated records** | Generate repeated rows or duplicate-looking records, including repeated export rows and overlapping extracts, to verify preservation of raw records and separation of technical duplication observations from financial duplicate-event conclusions. | Can be generated now. |
| **Ambiguous candidates** | Generate multiple plausible counterparts whose available evidence does not disambiguate them, preserving a complete Candidate Set without any selected candidate, to verify `Ambiguous Candidate` behavior. | Structurally definable now; exact candidate and ambiguity criteria await `OQ-004`. |
| **Partial captures and refunds** | Generate partial or multiple captures and refund records to verify distinct lifecycle and amount representation, only where supported scope exists. | Provisional / deferred under `OQ-012`; final supported scope and expected matching behavior cannot be finalized. |
| **Settlement fees and gross-to-net differences** | Generate settlement batches with documented components, partially explaining components, and unexplained residuals to verify component-versus-residual separation and unsupported-cause guardrails. | Documented components and unexplained residuals can be represented; component kinds, fee rates, VAT treatment, adjustments, and final scope await `OQ-012`, `OQ-014`. |
| **Delayed settlement and bank posting** | Generate supplied settlement and posting dates that differ to verify recording of timing observations and retention of period context. | Timing observations can be generated now; delay-breach classification and cutoff expectations await `OQ-022`, `OQ-023`. |
| **Invalid and malformed input** | Generate unreadable files, structurally invalid files, invalid or malformed fields, missing required data, and inconsistent records to verify technical validation failures, preserved original values, and separation from financial outcomes. | Can be generated within declared structural rules now; final source structure and validation rules await `OQ-003`, `OQ-005`. |
| **Partial processing and technical failures** | Generate scenarios that trigger partial file/record processing, uncanonicalizable records, or run-level technical failures, to verify limitation visibility, preserved partial results, and non-conversion into financial outcomes. | Can be defined structurally now; interaction-specific failure injection awaits `OQ-006`. |
| **Repeated runs and comparison inputs** | Generate distinct repeated-run inputs, including the same snapshot and rule context, changed snapshot or rule context, and changed identity definition, so distinct run identity, snapshot and rule/configuration bindings, preservation of prior results, and the Run Comparison comparability states can be verified. | Can be generated now. Expected comparison classifications depend on the declared identity definition and on provisional rules (`OQ-004`); the generator produces inputs and declared expectations, never a comparison result. |

`[Verified Fact]` No scenario may silently expand scope beyond Online Card Payments, `EGP`, and the four supported synthetic sources. Chargebacks, deferred channels, non-`EGP` currencies, and unsupported event types are not generated as in-scope scenarios unless explicitly deferred or excluded.

`[Verified Fact]` The generator produces **inputs and independently declared expectations**; it does not produce or verify comparison results. Run Comparison is specified in [run-comparison-design.md](./run-comparison-design.md) and consumes the outputs of two runs. The identity component list remains open under `OQ-004`, so repeated-run scenarios must declare the identity definition they assume. Ordinary technical failure scenarios remain separate from comparison-based findings.

### 4.1 Scenario Scope and Maturity

`[Verified Fact]` Scenario categories are further distinguished by maturity so that structural representability is not mistaken for approved MVP behavior:

| Distinction | Meaning | Verification Treatment |
| :--- | :--- | :--- |
| **Structurally representable** | The records and relationships can be expressed under declared contracts and the provisional domain model. | Generation and preservation checks may proceed; expected business outcomes remain conditional. |
| **Supported for MVP verification** | Scope is within Online Card Payments, `EGP`, and the four supported sources, and the expected structural behavior does not depend on an unresolved rule. | Scenario may be used for verification of structural expectations. |
| **Deferred or provisional** | The expected outcome depends on an unresolved Open Question or on scope not yet approved. | Generation may be marked provisional; expected business outcomes must not be finalized or asserted. |

| Area | Structurally Representable | Supported for MVP Verification | Deferred or Provisional Dependency |
| :--- | :--- | :--- | :--- |
| **Partial captures and refunds** | Distinct lifecycle events and partial amounts can be represented. | Structural representation and exact-amount handling only. | Supported event sets and expected matching outcomes await `OQ-012`. |
| **Settlement fees, VAT, and adjustments** | Documented components and unexplained residuals can be represented. | Component-versus-residual separation without cause claims. | Component kinds, fee rates, VAT treatment, and adjustment scope await `OQ-012`, `OQ-014`. |
| **Delayed settlement and bank posting** | Differing supplied dates and period context can be represented. | Recording of timing observations and preserved period context. | Delay-breach classification and cutoff handling await `OQ-022`, `OQ-023`. |
| **Chargebacks and other deferred events** | Lifecycle records may be structurally representable where contracts allow. | Not supported as an in-scope MVP scenario. | Event scope and expected outcomes await `OQ-012` and related scope decisions. |

`[Verified Fact]` Representing a record structurally does not imply that the corresponding business event is approved in MVP scope. Structural representability, current verification support, and deferred or provisional status must remain distinguishable in every scenario definition.

---

## 5. Expected Outcomes

`[Verified Fact]` Each scenario must declare expected results as separate dimensions, not as one blended outcome.

| Expected Outcome Dimension | Declaration Requirement |
| :--- | :--- |
| **Independent evaluation reference** | Expected results are declared from the scenario definition and an independent evaluation reference, never derived from the generated source data or produced by the same matching or processing logic under test. Expected results are not copied from system output. |
| **Structural versus rule-dependent expectations** | Each expectation is marked as structural (verifiable under declared contracts and domain relationships) or business-rule-dependent (conditional on unresolved Open Questions). Provisional or unresolved outcomes are preserved wherever the relevant questions remain open. |
| **Evaluation coverage** | Declare which eligible comparison units reach completed evaluation and therefore receive exactly one disposition, and which units are not evaluated because of failure, interruption, or early stop and therefore receive no fabricated outcome. A missing outcome due to incomplete evaluation is never declared as `Unmatched / Exception`. |
| **Boundary dispositions** | Declare the expected disposition or acceptable set of dispositions per eligible comparison unit and boundary (`Confirmed Match`, `Ambiguous Candidate`, or `Unmatched / Exception`), accounting for declared eligibility and rule context, and only where eligibility and matching rules are sufficiently established. Where they remain open, mark the expectation provisional or conditional rather than asserting an unapproved result. |
| **Financial conditions** | Declare expected observable financial conditions, documented settlement components, and unexplained residuals where applicable, without asserting loss, fraud, timing breach, fee classification, or unsupported root causes. |
| **Technical conditions** | Declare expected file-level, record-level, canonicalization, execution, and persistence technical conditions, including expected retention of invalid or rejected records and expected limitations, without assuming automatic retry, resume, compensation, or recovery. |
| **Unresolved and unavailable evidence** | Declare expected missing, truncated, conflicting, or unavailable evidence markers and expected unresolved states where evidence or rules are insufficient. |
| **Limitations** | Declare scenario limitations, provisional assumptions, and blocked expectations tied to unresolved Open Questions so verification neither over-claims nor fabricates certainty. |

`[Verified Fact]` Expected outcomes must preserve ambiguity where evidence is insufficient. A scenario intended to produce `Ambiguous Candidate` must never declare a confirmed candidate; a missing counterpart must not be declared as loss; a documented component must not be declared as a discrepancy merely because it exists. No matching thresholds, timing tolerances, fee parameters, or financial conclusions are invented in scenario expectations.

`[Verified Fact]` Keeping the expected results separate from the generated source data prevents circular validation: the generator and the system under test must not share the same mistaken assumption. Expected results state what must happen, what must remain unresolved or unavailable, and which expectations are blocked by unresolved Open Questions, rather than restating whatever the system produced.

---

## 6. Reproducibility and Traceability

`[Verified Fact]` Three artifacts remain distinct throughout generation and verification:

1. **Scenario definition** — the intended financial situation, relationships, conditions, scope, and declared parameters.
2. **Generated source data** — the synthetic CSV files supplied to MIZAN, containing ordinary source evidence only.
3. **Expected results / evaluation reference** — the independent expected behavior and limitations used by verification, never derived from the matching or processing logic under test.

Traceability and reproducibility follow these boundaries:

- **Scenario definitions as source of truth:** Each scenario is defined by declared settings, intended relationships, injected conditions, scope, and expected outcomes. Generated records are attributable to the scenario definition and its version.
- **Declared generation inputs determine reproducibility:** Reproducibility depends on the complete set of declared generation inputs — the applicable generator version, the scenario definition and its version, and the declared parameters. Identical declared generation inputs produce the same dataset content; any change to a declared input must be traceable so dataset differences are explainable rather than attributed to uncontrolled randomness. Generator code, random-seed algorithms, file layouts, and storage mechanisms remain implementation details not defined here.
- **Generator-side linkage metadata stays outside source data:** Generator-side metadata may link generated records to their scenario definition and to other records created as part of the same intended financial relationship, intentional gap, duplicate, or ambiguous group. This linkage remains outside the system under test.
- **Source CSV fields remain ordinary evidence:** Supplied files carry source-like provenance and source locations only. They do not carry generator-only scenario identifiers, expected-match labels, hidden relationship mappings, or evaluation answers.
- **External evaluation metadata stays separate:** Expected results and their rationale are held in the evaluation reference, not in the source evidence, so MIZAN cannot read intended matches or expected outcomes from its inputs.
- **Use with runs and rule versions:** Generated scenarios are executed under declared input snapshots and rule/configuration versions, and expected outcomes are interpreted against those declared versions. When rules change, expected outcomes are re-declared for the new version rather than rewriting historical results.
- **Historical preservation:** Generated scenarios, their declared inputs, and the runs that used them remain traceable so verification evidence and run history can be reviewed later.

---

### 6.1 Upstream Traceability

No new identifier is introduced. Each mapping rests on the content of the named section.

| This Document | Product Requirement | Business Requirement | Capability | Decision |
| :--- | :--- | :--- | :--- | :--- |
| §2 Synthetic data principles | `PR-001`, `PR-002` | `BR-002`, `BR-016` | `CAP-005` | `PD-08`, `CN-03` |
| §3 Source data generation | `PR-001`–`PR-003` | `BR-002` | `CAP-005`, `CAP-007` | `ADR-003` (Recorded) |
| §4 Scenario categories, §5 expected outcomes | `PR-039`, `PR-044`, `PR-050`, `PR-069` | `BR-013`, `BR-015`, `BR-017` | `CAP-018`, `CAP-024`, `CAP-028` | `ADR-005` (Recorded) |
| §6 Reproducibility and traceability | `PR-057` | `BR-018` | `CAP-035` | — (`OQ-005`) |

---

## 7. Dependencies and Open Questions

`[Open Question]` No existing Open Question is resolved by this document.

| Open Question | Effect on Synthetic Data Generation | Scenarios That Can Be Defined Now | Blocked or Provisional Aspects |
| :--- | :--- | :--- | :--- |
| `OQ-003` | Source export structures, field names, statuses, and availability remain open. | Structural generation against provisional contracts; preservation and validation-focused scenarios. | Final file schemas and source-specific field values. |
| `OQ-004` | Matching rules, comparison-unit definitions, candidate/ambiguity criteria, tolerances, and the identity component list remain open. | Structurally ambiguous, unmatched, matched, multi-record composition, and distinct repeated-run scenarios; preservation, history, and comparison-input expectations. | Final expected dispositions for rule-dependent cases and the exact identity components assumed by repeated-run scenarios. |
| `OQ-005` | Synthetic dataset volume, schema shapes, and discrepancy patterns remain open. | Controlled small structural scenarios and scenario categories. | Final dataset sizes, diversity, and pattern distributions. |
| `OQ-010` | Order eligibility milestone and confirmation-versus-capture sequence remain open. | Order/payment relationship scenarios with declared eligibility basis. | Expected eligibility-dependent dispositions. |
| `OQ-012` | Refund, partial-capture, chargeback, and adjustment scope remains open. | Structural representation of distinct lifecycle events and amounts. | Expected outcomes for partial captures, refunds, and adjustments; supported event sets; chargeback inclusion. |
| `OQ-014` | Gateway fee, VAT, adjustment structures, and settlement cadence remain open. | Documented components versus unexplained residuals structurally represented. | Specific fee parameters, component types, VAT treatment, and settlement cadence. |
| `OQ-022` | Timing tolerances and delay thresholds remain open. | Date differences recordable as timing observations. | Delay-breach classifications and expected timing exceptions. |
| `OQ-023` | Period cutoff and in-flight handling remain open. | Supplied period context and period-edge records. | Expected treatment of in-flight and period-boundary records. |

`[Verified Fact]` Scenarios that can be defined now emphasize structural behavior: preservation, validation feedback, exact decimal representation, relationship composition, ambiguity preservation, technical/financial separation, traceability, and history. Scenarios whose expected outcomes depend on unapproved matching, eligibility, event-scope, fee, timing, or cutoff rules remain provisional and must not hard-code invented policy. Run Comparison classifications remain conditional on the declared identity definition and on `OQ-004`; the generator supplies scenario inputs, not comparison results.

---

## 8. References

Governing and technical:
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [technical-design-overview.md](./technical-design-overview.md)
- [data-contracts-and-schemas.md](./data-contracts-and-schemas.md)
- [testing-strategy-and-technical-verification.md](./testing-strategy-and-technical-verification.md)
- [ingestion-and-validation-design.md](./ingestion-and-validation-design.md)
- [canonical-processing-design.md](./canonical-processing-design.md)
- [matching-engine-design.md](./matching-engine-design.md)
- [reconciliation-execution-design.md](./reconciliation-execution-design.md)
- [exception-and-investigation-design.md](./exception-and-investigation-design.md)
- [persistence-and-run-management-design.md](./persistence-and-run-management-design.md)
- [error-handling-and-idempotency-design.md](./error-handling-and-idempotency-design.md)

Business, domain, product, architecture, and data architecture:
- [company-profile.md](../01-business/company-profile.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md)
- [conservative-matching-rules.md](../02-domain/conservative-matching-rules.md)
- [discrepancy-and-exception-taxonomy.md](../02-domain/discrepancy-and-exception-taxonomy.md)
- [product-requirements.md](../03-product/product-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [architecture-overview.md](../04-architecture/architecture-overview.md)
- [persistence-and-storage-design.md](../05-data-architecture/persistence-and-storage-design.md)

---

## 9. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the proposed Synthetic Data Generator Design. |
| `2026-12-19` | `Draft / Pending Review` | Documentation / Coding Agent | Removed identical-setup reprocessing-inconsistency generation claims, keeping comparison and inconsistency detection provisional under `OQ-004`; separated scenario definition, generated source data, and independent expected results to avoid circular validation; clarified generator-side, source-field, and external evaluation metadata boundaries so MIZAN receives no expected-match or evaluation data; tied reproducibility to the complete declared generation inputs including generator and scenario versions; added scenario maturity distinctions for partial captures, fees/VAT, delayed posting, and deferred events; and aligned expected outcomes with evaluated-versus-unevaluated units and technical conditions. No Open Question or document status changed. |
| `2026-12-19` | `Approved` | Project Owner | Approved this document on `2026-12-19`. No technical content, decisions, assumptions, or Open Questions changed. |
| `2026-12-19` | `Approved` *(revision pending re-review)* | Documentation / Coding Agent | Consistency remediation after the Cross-Document Consistency Review, including upstream traceability added to existing identifiers. Restored repeated-run and comparison-input scenario support by referencing the defined Run Comparison capability; kept the generator's independence from comparison results and narrowed the `OQ-004` effect to the identity component list. No decision, ADR status, Open Question, or approval status changed. Project Owner re-review required. |
