# MIZAN — Requirements Traceability Review

## 1. Purpose

This review checks whether the project has a real traceability chain from business need to verification. The chain under review is:

`Business Problems → Business Requirements → Product Requirements → Architecture → Technical Design → Verification`

It answers four questions:

- Which links exist and are complete, and which only look complete.
- Which requirements have no recorded verification.
- Which verification has no clear requirement or design source.
- Where an open decision is the reason a link is missing.

This review does not rebuild the traceability matrices. It tests the ones that exist and reports what it finds.

## 2. Scope

**In Scope:**

- The chain above, from `BP-NNN` to the verification documents in `08-testing/`.
- The consistency of the tables in [product-requirements.md](../03-product/product-requirements.md) §9 against the requirement rows in §5.
- Coverage of product requirements by architecture decisions and technical design.
- Coverage of product requirements by verification cases and scenarios.
- Where an open decision causes an incomplete link.

**Out of Scope:**

- New requirements, new identifiers, and new verification cases.
- Rewriting any traceability table.
- Test execution. No test was run, and no result exists.
- KPI target values and their evaluation (`OQ-013`, `OQ-026`).
- Resolving `OQ-001`, which governs a domain identifier convention.

## 3. Status

| Attribute | Value |
| :--- | :--- |
| **Document Title** | MIZAN — Requirements Traceability Review |
| **Document Path** | `docs/09-decisions/requirements-traceability-review.md` |
| **Document Status** | `Draft / Pending Review` |
| **Approval State** | Pending Review |
| **Project Phase** | `Documentation and Discovery Phase` (`PD-01`, `CN-11`) |
| **Review Workstream** | Architecture approval review. This is this folder's activity inside the current phase, not a new project phase. |
| **Last Updated** | `2026-12-29` |
| **Authoring Role** | Documentation / Coding Agent (Draft) |
| **Approval Authority** | Project Owner only (Pending Review) |

This document is **not** `Approved`. The Coding / Documentation Agent must not mark it `Approved` or approve its contents for the Project Owner.

`[Verified Fact]` **Labels used here.** `TR-NN` marks a document-local finding, and `TA-NN` marks a document-local recommended action. Neither is a project identifier. Verification is cited by the document-local labels already in use (`VC-NN`, `FS-NN`, `P-NN`, `BM-NN`) and by `06-technical-design/` section numbers. The `TC-NNN` and `TD-NNN` conventions are not adopted ([DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.6.1).

## 4. Context

`[Verified Fact]` The identifier ranges in use are `BP-001`–`BP-017`, `BR-001`–`BR-023`, `PR-001`–`PR-070`, `CAP-001`–`CAP-039`, `ADR-001`–`ADR-010`, and the document-local verification labels. No `TD-NNN` or `TC-NNN` identifier exists.

`[Verified Fact]` The traceability tables that exist are [product-requirements.md](../03-product/product-requirements.md) §9.1 to §9.6, the "Upstream Traceability" tables in the technical design documents, and §6.1 of [verification-case-catalogue.md](../08-testing/verification-case-catalogue.md).

`[Verified Fact]` A table with references is not proof of traceability. This review therefore tested the tables against each other and against the requirement rows, not only for presence.

---

## 5. Main Content

### 5.1 Review Method

`[Verified Fact]` The checks below were run on `2026-12-21` against the files on disk.

| Check | Method | What a pass means |
| :--- | :--- | :--- |
| Every business problem reaches at least one business requirement | Each `BP-NNN` row of §9.1 read for `BR-NNN` entries. | No orphan business problem. |
| Every business requirement reaches at least one product requirement | §9.2 read for each `BR-001`–`BR-023`. | No orphan business requirement. |
| Requirement rows agree with the inverse tables | Each `PR` row's `BR`, `UN`, and `CAP` cells compared with §9.2, §9.3, and §9.4. | The forward and inverse links match. |
| The §9.1 chain is a composition | For each `BP` row, the `PR` list compared with the union of the `PR` lists of the `BR` entries in that row from §9.2. | The three-column table is internally consistent. |
| Product requirements reach technical design | Each `PR-001`–`PR-070` searched in the 14 `06-technical-design/` documents, including range notation. | No requirement without a design home. |
| Product requirements reach verification | Each `PR-001`–`PR-070` searched in the six verification documents, including range notation. | No requirement without a recorded verification link. |
| Architecture decision traceability | Each `ADR-001`–`ADR-010` read for its related requirement lists. | Every ADR cites a motivating requirement or constraint. |
| Identifier existence | Every identifier reference compared with its declared range. | No dangling identifier. |

`[Verified Fact]` Range notation was expanded before comparison. For example, `PR-021`–`PR-035` counts as a link to each requirement in that range. This review did not render the Markdown and did not execute any verification case.

### 5.2 Traceability Coverage Summary

`[Verified Fact]` The table reports the measured result of each check.

| Link | Measured result | Status |
| :--- | :--- | :--- |
| `BP` → `BR` | All 17 business problems list at least one business requirement. All 23 business requirements are reached from at least one business problem. | Complete. |
| `BR` → `PR` | All 23 business requirements map to at least one product requirement. | Complete. |
| `PR` → `BR` | Forward and inverse links agree for all 70 requirements: 0 differences. | Complete and consistent. |
| `PR` → `UN` | Forward and inverse links agree for all 70 requirements: 0 differences. | Complete and consistent. |
| `PR` → `CAP` | Forward and inverse links agree for all 70 requirements: 0 differences. 38 in-scope capabilities map to at least one requirement. `CAP-034` is deferred and maps to none, as [product-requirements.md](../03-product/product-requirements.md) §9.4 states. | Complete, with one documented deferral. |
| §9.1 `BP → BR → PR` column | 16 of 17 `BP` rows differ from the composition of §9.2. | Inconsistent. See `TR-01`. |
| `PR` → technical design | 69 of 70 requirements are named in `06-technical-design/`. `PR-037` is not. | One gap. See `TR-03`. |
| `PR` → verification | 59 of 70 requirements are named, directly or by range, in the six verification documents. 11 are not: 7 structural and 4 policy-dependent. | 11 gaps. See `TR-02`. |
| `PR` → `ADR` | All 10 ADRs cite related requirements or constraints. `ADR-001`–`ADR-005` cite business decisions and requirements; `ADR-006`–`ADR-010` cite `PR` and `BR` entries. | Present. See `TR-06` for what this does not show. |
| `BR`/`PR` → domain rules | No domain identifier exists. Links rely on `02-domain/` section names, and the 12 numbered invariants are the only stable handles. | Section-level only. See `TR-05`. |
| `PR` → KPI | 12 KPI rows exist in §9.5. `BG` and `KPI` labels are provisional under `OQ-026`. | Present, not stable. See `TR-04`. |
| Verification case → requirement or design | All 47 `VC` rows carry a non-empty reference column, and the 32 `FS` rows each carry a reference field. The `P` and `BM` documents state their own reference columns. | Present. See `TR-05`. |

`[Verified Fact]` The chain is strong from `BP` to `PR` and weak in two places: the `PR` to verification link, and the §9.1 composition itself. The links that exist are mostly sensible: for example, `PR-038` and `PR-059` serve run comparison, `PR-022` to `PR-035` serve Conservative Matching, and `PR-017` to `PR-019` serve the three boundaries.

### 5.3 Important Gaps and Inconsistencies

**`TR-01` The §9.1 three-column table is not the composition of §9.2.** `[Verified Fact]` §9.1 is titled "Business Problems → Business Requirements → Product Requirements". For each `BP` row, its `PR` list should be the union of the `PR` lists of its `BR` entries in §9.2. It is not. **16 of 17 `BP` rows differ.** `BP-004` is the only exact row. Two kinds of difference occur:

- **Requirements listed without a supporting business requirement.** `PR-042` appears in the `BP-002`, `BP-011`, `BP-012`, `BP-013`, `BP-016`, and `BP-017` rows. `PR-042` cites `BR-007` and `BR-008`. None of those six rows lists `BR-007` or `BR-008`. `PR-044` appears in the `BP-014` row; it cites `BR-015` and `BR-021`, and that row lists neither.
- **Requirements missing from a row that implies them.** For example, `BP-001` lists `BR-001`, `BR-003`, and `BR-014`, which reach `PR-008` and `PR-029` through §9.2; the row omits both. `BP-002` omits `PR-034`, `PR-046`, and `PR-065`. `BP-003` omits `PR-069`.

`[Verified Fact]` The inverse tables §9.2, §9.3, and §9.4 agree exactly with the requirement rows in §5: 0 differences for all 70 requirements. The defect is confined to §9.1. This review does not decide whether §9.1 or §9.2 is the intended record.

**`TR-02` Eleven product requirements have no recorded verification link.** `[Verified Fact]` The table lists every `PR-NNN` that is not named, directly or inside a range, in [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md), [run-comparison-design.md](../06-technical-design/run-comparison-design.md) §4, or the four `08-testing/` design documents.

| Requirement | Priority | Title | Business requirements | Classification |
| :--- | :---: | :--- | :--- | :--- |
| `PR-008` | P0 | Order representation | `BR-001`, `BR-002` | Structural. |
| `PR-010` | P0 | Multiple and partial captures | `BR-005`, `BR-023` | Structural for representation. Event scope stays open under `OQ-012`. |
| `PR-011` | P0 | Refund record representation | `BR-002`, `BR-007` | Structural for representation. Event scope stays open under `OQ-012`. |
| `PR-012` | P0 | Settlement batch and net payout representation | `BR-006`, `BR-008` | Structural. |
| `PR-013` | P0 | Settlement details and documented components | `BR-007`, `BR-008` | Structural. |
| `PR-014` | P0 | Bank transaction representation | `BR-009` | Structural. |
| `PR-017` | P0 | Orders ↔ Payments boundary evaluation | `BR-001`, `BR-003` | Policy approved. Conditional exact key. Coverage is limited by optional `merchant_order_reference`. |
| `PR-018` | P0 | Payments ↔ Gateway Settlements boundary evaluation | `BR-001`, `BR-006` | Policy approved. Line-detail-only exact key. Batches without line detail are outside initial scope. |
| `PR-019` | P0 | Gateway Settlements ↔ Bank Transactions boundary evaluation | `BR-001`, `BR-009` | Policy approved for deferral. A structured key or shared credit reference is required. |
| `PR-036` | P0 | Timing observation recording | `BR-011`, `BR-012` | Structural for recording. Thresholds stay open under `OQ-022`. |
| `PR-037` | P1 | Timing exception / delay breach classification | `BR-011` | Policy-dependent. `OQ-022`. |

`[Verified Fact]` **How this was measured.** The testing strategy maps verification to 8 areas and 12 invariants, not to requirements one by one. The verification cases map to requirements. So an area may cover a requirement in substance while no case cites it. This review measured the recorded link only. It does not claim that these 11 requirements are unverified in substance; it claims that no document records the link. **Seven of the eleven are structural:** `PR-008` and `PR-010` through `PR-014`, plus `PR-036`. A recorded link could exist for these today without a Project Owner decision. **Four are policy-dependent:** `PR-017` through `PR-019` and `PR-037`. Their policy decisions are approved. `PR-017` and `PR-018` are limited by current source fields. `PR-019` is deferred until a structured key exists. `PR-037` still waits on `OQ-022`. A link could still be recorded, but full coverage stays limited.

**`TR-03` `PR-037` has no technical design home.** `[Verified Fact]` `PR-037` is not named in any of the 14 `06-technical-design/` documents, directly or in a range. It is also not named in the verification documents. It is a `SHOULD` requirement, `P1`, and its maturity is "Blocked by OQ". `PR-036`, timing observation recording, is named in the design. The requirement for delay-breach classification therefore stops at the product layer until `OQ-022` is decided.

**`TR-04` One requirement row uses range notation the inverse table does not carry.** `[Verified Fact]` The `PR-069` row lists its business requirements as `BR-001`–`BR-023`. §9.2 lists `PR-069` under `BR-001` and `BR-023` only. A reader who follows §9.2 will conclude that `BR-002` to `BR-022` do not lead to `PR-069`; a reader who follows the row will conclude they do. `PR-069` is "Synthetic KPI calculation support". Both readings stay inside the same document. The forward comparison in §5.2 passed because only the literal `BR-001` and `BR-023` entries were compared.

**`TR-05` Several links are stable in name only.** `[Verified Fact]` Three limits reduce the value of the links above:

- Verification is cited by document-local labels (`VC-NN`, `FS-NN`, `P-NN`, `BM-NN`). `TC-NNN` is not adopted ([DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md) §5.6.2 item I-2). A label such as `VC-22` is a reading aid inside `08-testing/`, not an identifier a tracker or a code comment can rely on.
- Technical design elements are cited by filename and section. `TD-NNN` is not adopted (§5.6.2 item I-1). A section renumbering would silently break traced links.
- Domain rules have no identifier prefix. `OQ-001` remains open. The 12 numbered invariants in [reconciliation-domain-model.md](../02-domain/reconciliation-domain-model.md) §9 are the only stable handles between requirements and domain rules.

**`TR-06` Business goals and KPIs are provisional.** `[Verified Fact]` `BG-001`–`BG-006` and `KPI-001`–`KPI-012` are provisional labels under `OQ-026`. The `PR` to `KPI` mapping in [product-requirements.md](../03-product/product-requirements.md) §9.5 exists and every row is populated. It cannot be cited as an official identifier until the convention is decided. The product requirement document states the same limit in §10.2 item 5.

### 5.4 Impact of the Identified Gaps

| Ref | Impact if left open | Who is affected | Severity |
| :--- | :--- | :--- | :--- |
| `TR-01` | A reader can justify a requirement by pointing to a business problem that does not reach it. Impact analysis after a change can miss requirements, or add requirements that no business problem needs. | Product and business authors; review. | Medium. |
| `TR-02` | Seven structural requirements, all `P0`, have no named verification case, and neither do four policy-dependent requirements. A test plan built from the catalogue would not cite them, and a reviewer could not tell whether they were forgotten or deliberately unverified. | Verification; delivery planning. | High. |
| `TR-03` | `PR-037` can be implemented inconsistently, or omitted, with no design and no case to check it. The dependency on `OQ-022` is recorded, so the gap is visible. | Product and design. | Low to Medium. Requires a decision before it can close. |
| `TR-04` | Two readers of the same document reach different conclusions about which business requirements depend on `PR-069`. | Product and traceability. | Low. |
| `TR-05` | Traced links do not survive renumbering. A section number is not a stable key. | All folders; future code comments and test names. | Medium. |
| `TR-06` | KPI evidence cannot be cited formally until the convention is decided. No measurement is affected. | Business goals and KPIs. | Low. |

`[Verified Fact]` No gap above changes a requirement, a design, or a decision. Each is a defect in how a link is recorded, or a link that a Project Owner decision must unblock.

### 5.5 Recommended Actions

`[Verified Fact]` Every row is a recommendation, not a decision.

| Ref | Recommended action | Basis | Owner of the action |
| :--- | :--- | :--- | :--- |
| `TA-01` | Correct §9.1 so that each `BP` row equals the composition of its `BR` entries in §9.2, or state that §9.1 records a broader relationship. | `TR-01` | Project Owner, because the document is `Draft / Pending Review` but the change affects requirement claims. |
| `TA-02` | Add a reference from `PR-008` and `PR-010` through `PR-014` to the existing verification cases that cover record representation, or add cases if none exists. | `TR-02` | Verification author, then Project Owner review. |
| `TA-03` | Add a reference from `PR-017` through `PR-019` to the boundary-outcome cases `VC-22` to `VC-26`, and keep the expected dispositions provisional. | `TR-02` | Verification author, then Project Owner review. |
| `TA-04` | Add a reference from `PR-036` to a structural timing-recording case, and keep `PR-037` marked as blocked by `OQ-022`. | `TR-02`, `TR-03` | Verification author, then Project Owner review. |
| `TA-05` | Decide `PR-069`'s business requirement list and make §9.2 agree with it. | `TR-04` | Project Owner. |
| `TA-06` | Decide the `TC-NNN` convention (item I-2) and the domain identifier convention (`OQ-001`) before delivery tracking depends on local labels. | `TR-05` | Project Owner. |
| `TA-07` | Decide the `BG`/`KPI` convention (`OQ-026`) if KPI evidence must be cited formally. | `TR-06` | Project Owner. |

`[Verified Fact]` `TA-01` to `TA-05` change documents. This review does not make those changes: the product requirement document records `Draft / Pending Review`; the Project Owner approved the complete `08-testing/` folder, while its own metadata records three `Approved` entries and two `Draft / Pending Review` entries (`benchmark-design.md`, `test-evidence/README.md`) with conflicting approval-history records. Any correction to those files needs its own review entry. Folder or file approval is not used here as evidence of coverage. The finding stands as recorded: 11 product requirements have no recorded verification link, and a missing link does not prove that the coverage is missing in substance.

---

## 6. Assumptions and Open Questions

- `[Assumption]` A recorded reference is the intended evidence of a traceability link. Where a document covers a requirement in wording but cites nothing, this review counts the link as missing.
- `[Assumption]` Range notation such as `PR-021`–`PR-035` is a complete link to every requirement in the range.
- `[Open Question][OQ-001]` The domain identifier convention remains open. Section-level references remain the only option.
- `[Open Question][OQ-004]` The six matching policy groups are approved. `OQ-004` remains partially open. `OQ-003` boundary keys are approved for policy, but source-contract limitations remain. Cases that check unsupported coverage still check preservation and non-assertion only.
- `[Open Question][OQ-022]` Timing tolerances remain open. `PR-037` cannot be designed or verified until they are decided.
- `[Open Question][OQ-026]` The business goal and KPI identifier convention remains open.
- `[Verified Fact]` No Open Question was resolved, downgraded, or closed by this review.

## 7. References

Product and business:
- [product-requirements.md](../03-product/product-requirements.md)
- [product-scope-and-mvp.md](../03-product/product-scope-and-mvp.md)
- [business-requirements.md](../01-business/business-requirements.md)
- [pain-points-and-business-problems.md](../01-business/pain-points-and-business-problems.md)
- [assumptions-and-constraints.md](../01-business/assumptions-and-constraints.md)

Architecture and design:
- [architecture-decisions.md](../04-architecture/architecture-decisions.md)
- [technical-design-overview.md](../06-technical-design/technical-design-overview.md)
- [testing-strategy-and-technical-verification.md](../06-technical-design/testing-strategy-and-technical-verification.md)
- [run-comparison-design.md](../06-technical-design/run-comparison-design.md)

Verification:
- [verification-case-catalogue.md](../08-testing/verification-case-catalogue.md)
- [failure-scenario-suite.md](../08-testing/failure-scenario-suite.md)
- [property-based-testing-design.md](../08-testing/property-based-testing-design.md)
- [benchmark-design.md](../08-testing/benchmark-design.md)

Governance and peers:
- [DOCUMENTATION_INDEX.md](../DOCUMENTATION_INDEX.md)
- [DOCUMENTATION_STANDARDS.md](../DOCUMENTATION_STANDARDS.md)
- [architecture-review-record.md](./architecture-review-record.md)
- [risk-assessment.md](./risk-assessment.md)
- [adr-approval-record.md](./adr-approval-record.md)

## 8. Change History

| Date | Status | Author | Summary |
| :--- | :--- | :--- | :--- |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Initial creation of the Requirements Traceability Review. Adds document-local labels `TR-NN` and `TA-NN`; records that the `BP` to `PR` and `PR` to `BR`/`UN`/`CAP` links are complete and consistent, that 16 of 17 `BP` rows in §9.1 are not the composition of §9.2, that 11 product requirements have no recorded verification link, that `PR-037` has no technical design home, and that labels are document-local. No requirement, identifier, Open Question, or other document was changed. No document is approved. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Final review correction. §5.2 now reports the 11 missing verification links as 7 structural and 4 policy-dependent. `TR-02` classifies each requirement: structural are `PR-008`, `PR-010` through `PR-014`, and `PR-036`; policy-dependent are `PR-017` through `PR-019` and `PR-037`. `TR-02` impact and `TA-02` and `TA-03` wording follow that split. The measured count stays 11, and the review still does not claim that a missing recorded link proves there is no substantive verification. Replaces the phase label `Architecture Approval` with `Documentation and Discovery Phase` plus a review workstream row. No requirement, identifier, Open Question, or other document changed. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Consistency correction. §5.5 now says the `08-testing/` documents record `Approved` in their own files, instead of naming them approved without a source. The 7 structural and 4 policy-dependent classification of the 11 missing verification links is unchanged, and no requirement, identifier, or other document changed. **Superseded by the entry below:** folder approval for `08-testing/` is not established, so this row no longer states it as approved. |
| `2026-12-21` | `Draft / Pending Review` | Documentation / Coding Agent | Correction of the `08-testing/` approval claim. §5.5 now says the `08-testing/` documents record `Approved` in their own metadata while folder approval is not established, and uses no approval as evidence of coverage. The findings are unchanged: 11 missing recorded links, 7 structural and 4 policy-dependent, and a missing link does not prove a missing coverage. |
| `2026-12-22` | `Draft / Pending Review` | Documentation / Coding Agent | Documentation reconciliation. §5.5 now records the Project Owner's approval of the complete `08-testing/` folder while preserving its mixed metadata (`benchmark-design.md` and `test-evidence/README.md` read `Draft / Pending Review` and carry conflicting approval-history records). No requirement, identifier, Open Question, finding, or coverage count changed; all `TR-NN` and `TA-NN` findings remain as recorded. |
| `2026-12-29` | `Draft / Pending Review` | Documentation / Coding Agent | Recorded that the six `OQ-004` matching policy groups are approved and that exact boundary link keys remain under `OQ-003`. Updated the `PR-017` to `PR-019` dependency cells, the policy-dependent summary, and the `OQ-004` assumption note. No requirement, identifier, coverage count, or `TR-NN`/`TA-NN` finding changed. |
| `2026-12-29` | `Draft` / `Pending Review` | Documentation / Coding Agent | Recorded the Project Owner-approved `OQ-003` boundary decisions. `PR-017` now records conditional exact-key coverage; `PR-018` records line-detail-only coverage; `PR-019` records approved deferral. Updated the policy-dependent summary and `OQ-004` note. No requirement, identifier, coverage count, or finding changed. |
