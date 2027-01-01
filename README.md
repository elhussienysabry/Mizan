# MIZAN — Financial Reconciliation Engine

MIZAN is an E-commerce Financial Reconciliation Engine built to demonstrate reliable reconciliation workflows across Orders, Payments, and Gateway Settlement data.

[![CI](https://github.com/elhussienysabry/Mizan/actions/workflows/ci.yml/badge.svg)](https://github.com/elhussienysabry/Mizan/actions/workflows/ci.yml)

**Navigation:** [Overview](#overview) · [Workflow](#end-to-end-workflow) · [Matching](#matching-rules-and-domain-concepts) · [Architecture](#architecture) · [Interfaces](#application-interfaces) · [Getting started](#getting-started) · [Documentation](#documentation-navigation)

**Local walkthrough:** [Demonstration guide](docs/demo/README.md) · [Web UI screenshots](#screenshots-and-demo)  
**Portfolio:** [elhussieny.site/projects/mizan](https://elhussieny.site/projects/mizan/)

> MIZAN is a local developer tool for a fictional Egyptian B2C e-commerce case study named Northstar Commerce. It focuses on financial reconciliation. Order management, payment processing, and banking remain outside the system boundary. Authentication is unimplemented, and the Application API binds to loopback.

---

## Overview

MIZAN reconciles independent financial records for a fictional merchant, **Northstar Commerce**. Customer orders, gateway captures, and settlement lines live in different systems, use different identifiers, and often arrive as separate CSV exports. Finance Operations need to know which records can be linked under explicit rules, which relationships remain unresolved, and which source rows support each result.

Financial reconciliation matters in e-commerce because a paid-looking order, a captured payment, and a settled amount are different events. Missing counterparts, repeated references, and amount differences can sit unnoticed if records are compared only by amount or date. A confirmed match that is not supported by evidence can hide a real discrepancy.

The implemented system:

1. Ingests and validates synthetic source files without rewriting them.
2. Canonicalizes valid records into a shared internal representation.
3. Evaluates **Orders ↔ Payments** and **Payments ↔ Gateway Settlement Lines** with exact keys and exact `Decimal` amounts.
4. Stores comparison units, dispositions, evidence packets, financial conditions, exceptions, and run comparisons.
5. Exposes the same application use cases through a Typer CLI, a loopback FastAPI Application API, and a local React Web UI.

The engineering approach is conservative. MIZAN prefers an unresolved or ambiguous result over an unsupported confirmed match. Eligibility, matching disposition, financial observation, and technical processing stay separate. Every stored outcome can be traced back to source files, raw rows, canonical records, and the rule version bound to the run.

---

## Business context

**Northstar Commerce** is a fictional mid-sized Egyptian B2C retailer. The scenario uses **EGP** only and **online card payments** through a payment gateway. Cash on delivery, direct bank transfers, and multi-currency flows are outside the current case-study baseline.

The business workflow spans several independent record producers:

```text
Customer Order
    -> Order Management
    -> Payment Processing
    -> Gateway Settlement
    -> Bank Transactions
    -> Finance Reconciliation
```

Each stage keeps its own identifiers, timestamps, and amounts. An order reference is not a gateway reference. A settlement batch is not a bank credit. Finance Operations must connect those records after the fact.

Realistic reconciliation problems in this scenario include:

- Orders with no successful captured payment
- Payments that cannot be linked because a merchant-order reference is missing
- Repeated business references that create more than one plausible counterpart
- Amount differences between an order and a capture, or between a capture and a settlement line
- Settlement batches that arrive without line detail
- Source rows that fail validation before matching
- Results that cannot be traced to the original export row

These problems are designed case-study material. They are not verified incidents from a real company. MIZAN implements the software workflow that Finance Operations would use to inspect them. It does not operate the order, payment, settlement, or banking systems themselves.

---

## Business problem and solution

Before a dedicated engine, reconciliation work depends on exports, spreadsheets, and informal matching. Records arrive in different shapes, missing counterparts are easy to miss, and a later investigation often cannot reconstruct why two rows were treated as the same financial event.

| Business challenge | MIZAN approach |
| :--- | :--- |
| Different source formats | Ingests declared CSV contracts for orders, payments, settlements, settlement lines, and bank transactions, then maps valid rows to canonical records. |
| Manual reconciliation | Applies an immutable matching rule version to one snapshot and one set of canonical records. |
| Missing records | Records **Unmatched / Exception** when no exact-key counterpart exists, without inventing a link. |
| Financial discrepancies | After finalization, records observable amount differences, missing counterparts, and unresolved ambiguous relationships. |
| Data lineage | Preserves source files, raw records, validation results, canonical records, and run identities. |
| Evidence requirements | Stores an evidence packet for each engine-evaluated outcome, with references and markers. |
| Repeatable processing | Binds each matching run to one snapshot, one canonicalization run, and one rule version. Identical inputs and rule version are evaluated deterministically. |
| Failure handling | Keeps invalid rows out of canonical matching, records technical conditions, and leaves interrupted runs visible for inspection. MIZAN does not automatically retry or resume. |

MIZAN does not claim measured time savings, cost reductions, or production performance.

---

## End-to-end workflow

The implemented workflow is a sequence of stored runs. Each stage has a distinct input, output, and responsibility.

```mermaid
flowchart TD
    CSV["Synthetic CSV exports"] --> ING["1. Ingestion and validation"]
    ING --> RAW["Raw records, validation results, technical conditions"]
    RAW --> CAN["2. Canonicalization"]
    CAN --> CANON["Canonical orders, payments, settlement batches/lines, bank transactions"]
    CANON --> START["3. Matching run creation"]
    START --> UNITS["4. Comparison unit formation"]
    UNITS --> MATCH["5. Matching evaluation"]
    MATCH --> EVID["6. Evidence packets"]
    MATCH --> FIN["Matching run finalization"]
    FIN --> FINA["7. Financial discrepancy analysis"]
    FINA --> EXC["Exception create and inspect"]
    FIN --> CMP["8. Run comparison"]
    CLI["CLI"] --> APP["Application use cases"]
    API["Local Application API"] --> APP
    UI["Local Web UI"] --> API
    APP --> ING
    APP --> CAN
    APP --> START
    APP --> MATCH
    APP --> FINA
    APP --> CMP
```

### 1. Data ingestion

| | |
| :--- | :--- |
| **Responsibility** | Discover declared source files, validate structure and field values, and persist what was received. |
| **Input** | A local directory containing `orders.csv`, `payments.csv`, `gateway_settlements.csv`, `bank_transactions.csv`, and optionally `gateway_settlement_lines.csv`. |
| **Output** | An input snapshot, processing run, source-file records, raw source records, validation results, and ingestion technical conditions. |
| **Why it exists** | Matching must start from preserved source evidence. An invalid amount such as `12O.50` is stored as a validation failure and does not become a canonical record. |

Source files are opened read-only. Ingestion does not rewrite the CSV exports.

### 2. Canonicalization

| | |
| :--- | :--- |
| **Responsibility** | Transform eligible raw records into typed canonical records using an immutable mapping configuration. |
| **Input** | One finalized ingestion run. |
| **Output** | Canonical orders, payment events, settlement batches, settlement lines, and bank transactions, plus transformation outcomes. |
| **Why it exists** | Source files use different column names and event types. Matching evaluates canonical records, not raw CSV text. |

Partial success is preserved. A failed transformation does not delete the raw record or silently drop the rest of the run.

### 3. Matching run creation

| | |
| :--- | :--- |
| **Responsibility** | Create one `RUNNING` matching run bound to a snapshot, ingestion run, canonicalization run, rule version, and declared boundaries. |
| **Input** | Stored identifiers for those records, plus the supported boundaries. |
| **Output** | A new matching-run identity. Creating a run is not idempotent. |
| **Why it exists** | Evaluation must be attributable to one input set and one immutable rule version. |

Starting **Gateway Settlements ↔ Bank Transactions** is rejected. That boundary is deferred.

### 4. Comparison unit formation

| | |
| :--- | :--- |
| **Responsibility** | Group the canonical records that will be evaluated together at one boundary. |
| **Input** | Eligible and in-scope canonical records for the run. |
| **Output** | Comparison units with members, composition (`1:1`, `1:N`, or `N:1`), and eligibility (`Eligible`, `Ineligible`, or `Undetermined`). |
| **Why it exists** | A financial relationship is not always one row to one row. The unit preserves the candidate composition instead of forcing a one-to-one pair. |

Engine evaluation forms units from exact-key groups. The API can also record declared comparison units when that persistence path is used.

### 5. Matching evaluation

| | |
| :--- | :--- |
| **Responsibility** | Apply the bound rule version and record one disposition for each eligible unit. |
| **Input** | The matching run, canonical records, and immutable rule version. |
| **Output** | Engine-evaluated boundary outcomes: **Confirmed Match**, **Ambiguous Candidate**, or **Unmatched / Exception**. |
| **Why it exists** | Confirmation requires an exact key and an exact amount under the approved policy. Multiple plausible candidates stay ambiguous. |

CLI execution defaults to `--no-finalize`, so the run can be inspected while it remains open. API execution defaults `finalize` to `true` unless the request sets `finalize: false`.

### 6. Evidence and traceability

| | |
| :--- | :--- |
| **Responsibility** | Record the source, canonical, and evaluation facts that support each engine-evaluated outcome. |
| **Input** | The evaluated unit, member records, and rule context. |
| **Output** | An evidence packet with references and optional markers such as `contradictory`. |
| **Why it exists** | A disposition without evidence cannot be investigated later. Finance Operations need the cited rows, keys, and amounts. |

Validated matching runs record packets through the engine persistence path. Stored packets remain readable through the CLI, API, and UI.

### 7. Financial discrepancy analysis

| | |
| :--- | :--- |
| **Responsibility** | Observe financial conditions on a finalized matching run. |
| **Input** | A finalized matching run and its stored outcomes. |
| **Output** | Conditions such as `amount_difference_observed`, `missing_counterpart_observed`, and `ambiguous_relationship_unresolved`, with Decimal amount strings. |
| **Why it exists** | A matching disposition is not the same as a financial observation. An amount difference is recorded as an observed difference, not as a confirmed loss or an automatic adjustment. |

Analysis of the deferred bank boundary is rejected. Exceptions can be created from an existing condition and then listed or inspected. Assignment, review notes, and closure are not implemented.

### 8. Run comparison

| | |
| :--- | :--- |
| **Responsibility** | Compare two finalized matching runs that have stored comparison context. |
| **Input** | Baseline and target run identities, declared identity definitions, and requested boundaries. |
| **Output** | A stored comparison with items, uncompared groups, conditions, and technical conditions. |
| **Why it exists** | Repeatability and period changes need an explicit comparison, not an inferred narrative. |

Comparison can finish with documented limitations. Open comparison questions `Q-1`, `Q-2`, and `Q-3` remain unresolved. The engine does not invent period context, regrouping, or a `Q-2` classification.

### 9. Application interfaces

The same application use cases are available through:

- the Typer CLI (`mizan`)
- the local Application API (`mizan-api`, loopback, no authentication)
- the local Web UI (`frontend/`, talks only to the API)

Technical processing records, including stage outcomes and technical conditions, can be listed, inspected, and explicitly recorded. Matching execution does not write those stage outcomes automatically.

---

## Practical business example

The following records are an **illustrative Northstar Commerce example**. They are not a production dataset, and they are not the CSV files stored under `data/demo/`.

**Orders**

| Order | Amount |
| :--- | :--- |
| `ORD-1001` | 1,500.00 EGP |
| `ORD-1002` | 2,000.00 EGP |
| `ORD-1003` | 750.00 EGP |

**Payments**

| Payment | Merchant order reference | Gateway reference | Amount |
| :--- | :--- | :--- | :--- |
| `PAY-501` | `ORD-1001` | `GW-801` | 1,500.00 EGP |
| `PAY-502` | `ORD-1002` | `GW-802` | 2,000.00 EGP |
| `PAY-503` | `ORD-1003` | `GW-803` | 750.00 EGP |

**Gateway settlement lines**

| Settlement line | Gateway reference | Amount |
| :--- | :--- | :--- |
| `STL-901` | `GW-801` | 1,500.00 EGP |
| `STL-902` | `GW-802` | 2,000.00 EGP |
| `STL-903` | `GW-803` | 700.00 EGP |

Payment-to-gateway mapping: `PAY-501` → `GW-801`, `PAY-502` → `GW-802`, `PAY-503` → `GW-803`.

Workflow under the approved keys:

1. **Orders ↔ Payments** uses exact equality of `orders.order_reference` and `payments.merchant_order_reference`. Each of the three orders has one captured payment with the same amount, so each pair is eligible for a confirmed match if the other approved filters also hold.
2. **Payments ↔ Gateway Settlement Lines** uses exact equality of `payments.gateway_reference` and `gateway_settlement_lines.gateway_reference`. `PAY-501` / `STL-901` and `PAY-502` / `STL-902` have matching keys and matching amounts.
3. `PAY-503` and `STL-903` share `GW-803`, but the amounts are 750.00 EGP and 700.00 EGP. The difference is 50.00 EGP.
4. Under zero tolerance, that pair is **not** a confirmed match. The implemented reason is `amount_outside_tolerance`, and the disposition is **Unmatched / Exception**.
5. Evidence for that comparison would cite the payment and settlement-line records, the shared gateway reference, both amounts, and the failed exact Decimal comparison.

This walkthrough explains the approved matching policy. It does not claim a stored API response for these exact identifiers.

The repository demonstration uses a different synthetic batch, `data/demo/input/northstar-week/`, with its own references such as `NS-REF-1001`. That batch is documented in [`docs/demo/README.md`](docs/demo/README.md).

---

## Matching rules and domain concepts

Matching is conservative: an unresolved or ambiguous result is preferred to an unsupported confirmed match.

### Boundaries

| Boundary | Current execution |
| :--- | :--- |
| Orders ↔ Payments | Implemented |
| Payments ↔ Gateway Settlements | Implemented when settlement line detail exists |
| Gateway Settlements ↔ Bank Transactions | Deferred. Starting, executing, or analyzing this boundary is rejected. |

Approved exact keys:

| Boundary | Exact key |
| :--- | :--- |
| Orders ↔ Payments | `order_reference` = `merchant_order_reference`, both present |
| Payments ↔ Gateway Settlements | `gateway_reference` = `gateway_reference`, and line detail exists |

A payment without `merchant_order_reference` is **Undetermined** for Orders ↔ Payments. Batches without line detail stay outside payments-to-settlements confirmation. Bank `narrative` and `bank_reference` free text are not matching keys.

### Comparison units and members

A **comparison unit** is one evaluation item at one boundary. Its **members** are the canonical records on the first and second stages. Supported compositions are:

| Composition | Meaning in the current engine |
| :--- | :--- |
| `1:1` | One first-stage record and one second-stage record share the exact key. |
| `1:N` | One first-stage record has more than one exact-key counterpart. The engine preserves the candidate set and records **Ambiguous Candidate**. |
| `N:1` | More than one first-stage record shares one exact-key counterpart. The engine preserves the candidate set and records **Ambiguous Candidate**. |

`N:M` cannot be stored as one composition. The engine preserves ambiguity for each first-stage record and never confirms or drops a candidate.

### Eligibility and disposition

Eligibility and disposition are different fields.

| Eligibility | Meaning |
| :--- | :--- |
| **Eligible** | Required attributes and scope conditions pass. The unit can receive a matching disposition. |
| **Ineligible** | A declared disqualifying condition is proven. Example: an order with status `cancelled`. |
| **Undetermined** | Required evidence is missing, unavailable, or contradictory. Missing evidence does not become **Ineligible**. |

**Undetermined is an eligibility state, not a matching disposition.**

| Disposition | Meaning |
| :--- | :--- |
| **Confirmed Match** | One valid candidate, exact key, matching currency, and exact amount at `0.00` EGP tolerance. |
| **Ambiguous Candidate** | More than one valid candidate remains. The engine does not rank or pick one. |
| **Unmatched / Exception** | No plausible candidate, or the only exact-key counterpart fails the amount or currency comparison. |

Initial eligibility for orders uses `confirmed` or `fulfilled`. Matching payments are captured captures (`event_type = capture`, `event_status = captured`). Settlement lines in initial scope use `line_type = capture`.

### Evidence packets and provenance

An **evidence packet** stores references to source files, raw records, validation results, canonical records, and evaluation context. Markers record available, missing, unavailable, contradictory, or unresolved evidence.

**Disposition provenance** records how an outcome was produced:

| Provenance | Meaning |
| :--- | :--- |
| `engine_evaluated` | Produced by matching evaluation. |
| `caller_declared` | Recorded from an explicit caller-supplied disposition. It does not imply evaluation. |

`confirmed_match_count` counts engine-evaluated **Confirmed Match** outcomes only. Caller-declared recording exists as an application use case. It is not exposed as an HTTP operation.

### Approved matching principles

- Exact `Decimal` comparison. Amounts are not converted through floating point.
- Initial currency scope: **EGP**.
- Monetary tolerance: **0.00 EGP**. Date window: **zero days**.
- No fuzzy matching, scoring, ranking, or arbitrary candidate selection.
- No unsupported fallback keys, including free-text bank narratives.
- Each matching run binds one immutable rule version.
- The same inputs and rule version produce a deterministic evaluation.

Out-of-scope source records are preserved. Preservation does not make those records eligible for matching. Refunds, non-capture payment events, and similar excluded rows remain in raw and canonical storage as context.

---

## Scope and limitations

| Capability | Status | Notes |
| :--- | :--- | :--- |
| CSV ingestion and validation | Implemented | Required files plus optional `gateway_settlement_lines.csv`. Source files stay unchanged. |
| Canonicalization | Implemented | Partial success is preserved. Invalid rows do not become matching inputs. |
| Orders ↔ Payments matching | Implemented | Exact merchant-order reference, captured payments, EGP, zero tolerance. |
| Payments ↔ Gateway Settlement Lines matching | Implemented | Requires line detail. Batches with a non-zero documented adjustment or unexplained residual stay outside initial confirmation. |
| Gateway Settlements ↔ Bank Transactions matching | Deferred | No reliable structured matching key is established. Bank rows can still be ingested and canonicalized. |
| Evidence packets | Implemented | Engine-evaluated outcomes store packets. Additional packet POST is rejected for validated matching runs. |
| Financial discrepancy analysis | Implemented | Observes amount differences, missing counterparts, and unresolved ambiguous relationships. |
| Exception create, list, and inspect | Partially Implemented | Assignment, review notes, and closure are not implemented. |
| Run comparison | Partially Implemented | Implemented with documented limitations. `Q-1`, `Q-2`, and `Q-3` remain unresolved. |
| Technical processing records | Implemented | Explicit recording and inspection. Matching does not write stage outcomes automatically. |
| Local CLI, API, and Web UI | Implemented | Local developer interfaces. `OQ-006` remains unresolved. |
| Refunds | Out of Scope | Initial matching scope is capture-only. Refund rows are preserved, not matched as amounts. |
| Chargebacks | Out of Scope | The current source schema has no chargeback event or indicator. |
| Partial captures | Out of Scope | No partial-capture indicator is inferred. A short capture does not confirm against a full order amount. |
| Certain adjustments | Out of Scope | Adjustments remain excluded until their structure is documented. |
| Gross-to-net reconstruction | Out of Scope | Fees, VAT, cadence, and residual semantics are not reconstructed. |
| Fuzzy matching | Out of Scope | No similarity, ranking, or nearest-amount matching. |
| Automatic financial adjustments | Out of Scope | MIZAN does not refund, post journals, or modify source records. |
| Authentication and authorization | Not Implemented | The local API has no login, users, or roles. |
| File upload | Not Implemented | API ingestion uses a configured local directory under `MIZAN_API_INGESTION_ROOT`. |
| Caller-declared outcome API | Not Implemented | The recording use case exists internally. HTTP does not expose it. |
| Pagination | Partially Implemented | List endpoints page in the API over the full application result. Default `limit` is 50, maximum 200. Application queries are not SQL-paginated. |
| Dashboard financial totals | Not Implemented | There is no dashboard aggregate endpoint. Overview and Analytics use available API reads. |
| Interrupted-run recovery | Partially Implemented | Open runs remain visible. Automatic retry, resume, and crash detection are not implemented. |
| Create-run idempotency | Not Implemented | A repeated create request creates a new run identity. |
| Public or production deployment | Deferred | The API binds to loopback by default. No production platform is approved. |

---

## Architecture

MIZAN is a **Modular Monolith**. Business rules live in the domain and application layers. Interfaces adapt those use cases. Infrastructure implements persistence and file access.

```mermaid
flowchart TB
    subgraph interfaces["interfaces"]
        CLI["cli / Typer"]
        API["api / FastAPI"]
    end
    UI["frontend / React Web UI"] --> API
    CLI --> APP["application use cases"]
    API --> APP
    APP --> DOM["domain"]
    APP --> PORTS["application ports"]
    INFRA["infrastructure"] --> PORTS
    INFRA --> PG["PostgreSQL"]
    SHARED["shared config and utilities"] --> APP
    SHARED --> INFRA
```

| Layer | Path | Responsibility |
| :--- | :--- | :--- |
| Domain | `src/mizan/domain/` | Entities, value objects, enums, matching, discrepancy, comparison, exception, and technical-processing contracts. Pure Python. |
| Application | `src/mizan/application/` | Commands, queries, and use cases that coordinate domain behavior and persistence ports. |
| Infrastructure | `src/mizan/infrastructure/` | PostgreSQL models and repositories, CSV ingestion, canonical processing, matching-rule validation, logging, and synthetic generation. |
| Interfaces | `src/mizan/interfaces/` | FastAPI routers and the Typer CLI. No matching rules. |
| Shared | `src/mizan/shared/` | Configuration, constants, and small utilities. |
| Frontend | `frontend/` | Local React UI. Calls the Application API only. |

Dependency direction: `interfaces` → `application` → `domain`. Infrastructure implements the ports defined by the application layer.

The design documents also mentioned a `modules/` tree. That tree was not created. Feature code lives in the layer that owns it.

---

## Technology stack

| Technology | Responsibility |
| :--- | :--- |
| Python 3.11+ | Application, domain, CLI, and API runtime. |
| PostgreSQL 16 | Local persistence for source evidence, canonical records, runs, outcomes, and investigation records. |
| SQLAlchemy 2.x | ORM and session management. |
| Psycopg 3 | PostgreSQL driver. |
| Alembic | Schema migrations. Current head: `20261230_0010`. |
| FastAPI and Uvicorn | Local Application API adapter. |
| Typer and Rich | Operator CLI and terminal presentation. |
| React 19, TypeScript, Vite | Local Web UI. |
| Tailwind CSS, TanStack Query, React Router | UI layout, server state, and routing. |
| Pytest, Hypothesis, httpx | Backend unit, property, API, and PostgreSQL integration tests. |
| Vitest and Testing Library | Frontend tests. |
| Ruff 0.7.4 | Python lint and format checks. |
| oxlint | Frontend lint. |
| Docker Compose | Local PostgreSQL 16 and an optional application container. |

`polars` is declared in `pyproject.toml` because `ADR-007` selected Python and optional Polars. Current ingestion reads CSV with the Python standard library. The application code does not import Polars.

---

## Data architecture

PostgreSQL stores each processing stage separately so a later result can be traced to the source export that produced it.

```mermaid
erDiagram
    input_snapshot ||--o{ source_file : contains
    input_snapshot ||--o{ processing_run : ingested_as
    source_file ||--o{ raw_source_record : preserves
    processing_run ||--o{ validation_result : records
    processing_run ||--o{ canonicalization_run : canonicalized_as
    canonicalization_run ||--o{ canonical_record : produces
    canonical_record ||--o| canonical_order : typed_as
    canonical_record ||--o| canonical_payment_event : typed_as
    canonical_record ||--o| canonical_settlement_batch : typed_as
    canonical_record ||--o| canonical_settlement_line : typed_as
    canonical_record ||--o| canonical_bank_transaction : typed_as
    rule_configuration_version ||--o{ matching_run : binds
    canonicalization_run ||--o{ matching_run : evaluated_from
    matching_run ||--o{ comparison_unit : forms
    comparison_unit ||--o{ comparison_unit_member : contains
    matching_run ||--o{ boundary_outcome : records
    boundary_outcome ||--o| evidence_packet : supported_by
    matching_run ||--o{ financial_discrepancy_condition : analyzed_as
    financial_discrepancy_condition ||--o{ financial_exception : may_open
    matching_run ||--o{ run_comparison : compared_in
```

| Concern | Stored structures |
| :--- | :--- |
| Source data | `input_snapshot`, `source_file`, `raw_source_record` |
| Ingestion processing | `processing_run`, `validation_result`, `technical_condition`, `rule_configuration_version` |
| Canonical records | `canonicalization_run`, `canonical_record`, typed canonical tables, `mapping_configuration_version`, `transformation_outcome` |
| Matching | `matching_run`, `comparison_unit`, `comparison_unit_member`, `boundary_outcome`, `match_group`, `candidate_set` |
| Evidence | `evidence_packet`, `evidence_reference`, `evidence_marker`, `reference_target` |
| Financial analysis | `financial_discrepancy_condition`, `financial_condition_amount` |
| Exceptions | `financial_exception`, `financial_exception_history_event` |
| Run comparison | `matching_run_identity_definition`, `run_comparison` and related comparison tables |
| Technical processing | `run_stage_outcome`, `technical_processing_condition` |

Lineage matters because a confirmed match or an unmatched exception is only useful if an investigator can reopen the cited file, row, canonical record, rule version, and run. Source values are preserved even when a row is invalid, out of scope, or unmatched.

---

## Application interfaces

### CLI

The CLI is the local operator and technical entry point. After `make install` and activating `.venv`, the console script is `mizan`. Without installation, use `python -m mizan.interfaces.cli.main`.

```bash
python -m mizan.interfaces.cli.main --help
mizan ingest data/demo/input/northstar-week --snapshot-reference northstar-demo-week
mizan canonicalize --ingestion-run-id <ingestion-run-id>
mizan matching register-rule --version-label northstar-demo-v1
mizan matching start --snapshot-id <snapshot-id> --ingestion-run-id <ingestion-run-id> --canonicalization-run-id <canonicalization-run-id> --rule-version-id <rule-version-id>
mizan matching execute <matching-run-id> --no-finalize
mizan matching show <matching-run-id>
mizan matching finalize <matching-run-id>
mizan evidence list <matching-run-id>
mizan analyze <matching-run-id>
mizan exceptions list --matching-run-id <matching-run-id>
mizan compare record-context <matching-run-id>
mizan compare request --baseline-run-id <first-run-id> --target-run-id <second-run-id>
mizan health
mizan demo setup
mizan demo run
```

Useful groups: `ingest`, `canonicalize`, `matching`, `evidence`, `analyze`, `exceptions`, `compare`, `ingestion`, `canonicalization`, `demo`, `health`, `db-health`, `db-backup`, and `db-restore`.

### REST API

The local Application API binds to `127.0.0.1:8000` by default. Interactive documentation is at `/docs`. There is no authentication. Set `MIZAN_API_INGESTION_ROOT` before creating an ingestion run.

```bash
export MIZAN_API_INGESTION_ROOT="$PWD/data/demo/input"
mizan-api
```

Example ingestion request:

```bash
curl -sS -X POST http://127.0.0.1:8000/ingestion/runs \
  -H "Content-Type: application/json" \
  -d '{"source_directory":"northstar-week","snapshot_reference":"northstar-demo-week"}'
```

`source_directory` may be relative to `MIZAN_API_INGESTION_ROOT`. Paths outside that root are rejected.

| Method | Path | Behavior |
| :--- | :--- | :--- |
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Readiness. Returns 503 when the database is unavailable |
| GET | `/health/database` | Database connectivity without credentials |
| GET | `/system/metadata` | Safe metadata, including that authentication is not implemented |
| GET | `/system/operational-status` | Open-run counts and explicit non-automatic retry or resume |
| POST | `/ingestion/runs` | Ingest a directory inside the configured root |
| GET | `/ingestion/sources` | List permitted directories under the ingestion root |
| GET | `/ingestion/runs` | List ingestion runs |
| GET | `/ingestion/runs/{run_id}` | Retrieve one ingestion run |
| GET | `/ingestion/runs/{run_id}/validation-results` | Paginated validation results |
| GET | `/ingestion/runs/{run_id}/technical-conditions` | Paginated ingestion technical conditions |
| POST | `/canonicalization/runs` | Canonicalize one finalized ingestion run |
| GET | `/canonicalization/runs/{canonicalization_run_id}` | Canonicalization counts and open-run notice |
| POST | `/matching-rule-versions` | Register an immutable matching rule version |
| POST | `/matching-runs` | Start a matching run |
| POST | `/matching-runs/{matching_run_id}/execute` | Execute matching evaluation |
| POST | `/matching-runs/{matching_run_id}/finalize` | Finalize a matching run |
| GET | `/matching-runs/{matching_run_id}/result` | Coherent result view with separate dimensions |
| GET | `/matching-runs/{matching_run_id}/evidence-packets` | List stored evidence packets |
| POST | `/matching-runs/{matching_run_id}/financial-analysis` | Analyze a finalized run |
| GET | `/matching-runs/{matching_run_id}/financial-conditions` | Paginated financial conditions |
| POST | `/exceptions` | Create an exception from an existing condition |
| GET | `/exceptions/{exception_id}` | Exception details and history |
| POST | `/comparisons` | Request a comparison of two matching runs |
| GET | `/comparisons/{comparison_id}` | Retrieve a stored comparison |
| GET/POST | `/stage-outcomes` | List, retrieve, or explicitly record stage outcomes |
| GET/POST | `/technical-conditions` | List, retrieve, or explicitly record technical conditions |

Financial Decimal values are serialized as strings. Eligibility, disposition, financial condition, and technical condition remain separate fields. The full endpoint catalogue is in [`docs/05-implementation/phase-8.17-application-api.md`](docs/05-implementation/phase-8.17-application-api.md).

Example matching-run create body:

```json
{
  "snapshot_id": "00000000-0000-0000-0000-000000000001",
  "ingestion_run_id": "00000000-0000-0000-0000-000000000002",
  "canonicalization_run_id": "00000000-0000-0000-0000-000000000003",
  "rule_version_id": "00000000-0000-0000-0000-000000000004",
  "boundaries": ["orders_to_payments", "payments_to_gateway_settlements"]
}
```

Replace the placeholder UUIDs with identifiers returned by earlier runs. Identifiers change on every new run.

### Web UI

The local Web UI is a Finance Operations workspace over the Application API. It does not open PostgreSQL, evaluate matching rules, or invent financial totals.

Screens: Overview, Ingestion, Matching runs, Results, Analytics, Exceptions, Run comparison, and Technical processing.

Start the API first, then:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. Leave `VITE_API_BASE_URL` empty to use the Vite proxy to `http://127.0.0.1:8000`.

---

## Screenshots and demo

These screenshots were captured from the live local UI against the synthetic `mizan_demo` database. They are not mockups. The full set is listed in [`docs/demo/README.md`](docs/demo/README.md).

![Overview screen of the local MIZAN Web UI](docs/demo/screenshots/01-overview.png)

![Ingestion screen showing a finalized northstar-demo-week run](docs/demo/screenshots/02-ingestion.png)

![Results screen with eligibility, provenance, and confirmed-match counts](docs/demo/screenshots/03-results.png)

![Financial conditions including a 50.00 EGP amount difference](docs/demo/screenshots/04-financial-conditions.png)

![Evidence packet citing source rows for an amount mismatch](docs/demo/screenshots/05-evidence-packet.png)

The repository also contains comparison, exceptions, and technical-processing screenshots:

- [`docs/demo/screenshots/06-exceptions.png`](docs/demo/screenshots/06-exceptions.png)
- [`docs/demo/screenshots/07-comparison.png`](docs/demo/screenshots/07-comparison.png)
- [`docs/demo/screenshots/08-technical.png`](docs/demo/screenshots/08-technical.png)

No demonstration video is committed in this repository. Follow the demonstration guide to reproduce the walkthrough.

---

## Project structure

```text
Mizan/
├── src/mizan/
│   ├── domain/              Matching, discrepancy, comparison, and domain contracts
│   ├── application/         Use cases, queries, and ports
│   ├── infrastructure/      PostgreSQL, ingestion, processing, logging
│   ├── interfaces/api/      Local FastAPI adapter
│   ├── interfaces/cli/      Typer operator, technical, and demo commands
│   └── shared/              Configuration and utilities
├── frontend/                Local React Web UI
├── tests/
│   ├── unit/                Fast tests with no external dependency
│   ├── property/            Hypothesis property tests
│   └── integration/         PostgreSQL and API integration tests
├── docs/                    Business, domain, architecture, design, and implementation records
├── data/demo/               Synthetic Northstar demonstration CSVs
├── scripts/demo/            Isolated demonstration setup, run, and reset
├── docker/                  Local PostgreSQL init scripts
├── docker-compose.yml       PostgreSQL 16 and optional application container
├── alembic.ini
├── pyproject.toml
├── Makefile
└── README.md
```

---

## Getting started

### Prerequisites

- Python 3.11 or newer
- Docker and Docker Compose
- Node.js and npm for the Web UI. CI uses Node.js 22.
- PostgreSQL client tools if you use backup or restore (`pg_dump`, `pg_restore`, `psql`)

### Clone and configure

```bash
git clone https://github.com/elhussienysabry/Mizan.git
cd Mizan
cp .env.example .env
```

`.env.example` contains local placeholder credentials only. Set `POSTGRES_PORT` and `DATABASE_URL` to the host port published by Docker Compose. The example file uses `5432`. Do not commit `.env`.

### Install and start PostgreSQL

```bash
make install
. .venv/bin/activate
make up
make migrate
make health
```

Equivalent database commands:

```bash
docker compose up -d postgres
python -m alembic upgrade head
python -m mizan.interfaces.cli.main db-health
```

The optional application container does not start by default. Use `docker compose --profile app up` only when you need it.

### Run the backend

```bash
mizan --help
export MIZAN_API_INGESTION_ROOT="$PWD/data/demo/input"
mizan-api
```

### Run the Web UI

```bash
make ui-install
make ui
```

If the project volume is mounted `noexec`, run frontend commands from a copy on an executable filesystem.

### Isolated demonstration

```bash
mizan demo setup
mizan demo run
```

`mizan demo setup` creates and migrates only `mizan_demo`. Reset with `mizan demo reset`. Details: [`docs/demo/README.md`](docs/demo/README.md).

### Tests

```bash
make lint
make test
make ui-test
make ui-build
```

---

## Testing and quality

The backend suite is organized by pytest markers:

| Category | Location | Purpose |
| :--- | :--- | :--- |
| Unit tests | `tests/unit/` | Domain, use-case, API-contract, and CLI behavior without PostgreSQL. |
| Property tests | `tests/property/` | Hypothesis checks for ingestion, canonicalization, matching, and comparison invariants. |
| Integration tests | `tests/integration/` | PostgreSQL workflows, matching persistence, discrepancy analysis, comparison, backup/restore, and API routes. |

```bash
ruff check src tests
ruff format --check src tests
pytest
pytest -m unit
pytest -m property
pytest -m integration
cd frontend && npm test && npm run lint && npm run build
```

Integration tests use `<POSTGRES_DB>_test` on the same server, or `MIZAN_TEST_DATABASE_URL` when set. They create the test database when it is missing. They never point at the developer database.

CI runs Ruff, Alembic upgrade, the full pytest suite on Python 3.11 and 3.12, and frontend tests plus a production build.

Failure scenarios and verification cases are catalogued in [`docs/08-testing/`](docs/08-testing/). A processing baseline harness exists at `scripts/development/benchmark_processing.py`. Benchmark numbers are descriptive records, not performance claims. This README does not report a test count or coverage percentage.

---

## Engineering decisions

Only decisions recorded as accepted or established project decisions are treated as approved here.

| Decision | Why it matters |
| :--- | :--- |
| Modular Monolith (`PD-12`, `ADR-001`) | One deployable local system with explicit layers and no distributed matching service. |
| Local developer tool (`PD-09`, `ADR-002`) | The current interfaces are for local operation and review, not a hosted production platform. |
| CSV synthetic input (`PD-08`, `ADR-003`) | The case study uses declared export files rather than live vendor APIs. |
| Read-only source integrity (`PD-11`, `ADR-004`) | Ingestion and matching never rewrite source financial records or post adjustments. |
| Conservative matching (`PD-10`, `ADR-005`) | Unsupported confirmation is treated as a safety failure. Ambiguity is preserved. |
| PostgreSQL persistence (`ADR-006`, Accepted) | Relational constraints, transactions, run history, and provenance fit the approved physical design. |
| Python with optional Polars (`ADR-007`, Accepted) | Processing stays in Python. Polars is optional, and no performance superiority is claimed. |
| Boundary outcome provenance (`ADR-011`, Accepted) | Every disposition records `caller_declared` or `engine_evaluated`. Confirmed-match counts use engine evaluation only. |
| Technical processing path (`ADR-012`, Accepted) | Business reconciliation outcomes stay separate from technical processing outcomes. |
| End-to-end integration (`ADR-013`, Accepted) | Existing components compose into one workflow with lineage, partial processing, and source preservation. |
| Exact Decimal comparison and immutable rule versions | Financial amounts stay exact, and a run cannot silently change its matching policy. |
| Evidence packets | An outcome remains investigable after the run completes. |
| Partial processing | Invalid or failed records stay visible. A run can complete with limitations instead of hiding incomplete work. |

`ADR-008`, `ADR-009`, and `ADR-010` remain **Proposed**. This README does not treat them as approved decisions.

Some design documents were written before implementation and still say that no application code exists. Current capabilities in this README follow the implementation and the Phase 8.17–8.20 records.

---

## Roadmap and future work

### Current capabilities

Local ingestion, canonicalization, matching on the two supported boundaries, evidence, financial analysis, exception create-and-inspect, run comparison with limitations, technical processing records, the operator CLI, the local API, and the local Web UI.

### Known limitations

Authentication, authorization, file upload, exception lifecycle management, in-process API pagination, dashboard aggregates, automatic recovery, and create-run idempotency remain incomplete. The API is local-only. `OQ-006` is unresolved.

### Deferred capabilities

- Matching Gateway Settlements to Bank Transactions until a structured key exists
- Refunds, chargebacks, partial captures, and undocumented adjustments
- Cross-period matching
- A published or non-loopback API
- Production platform, backup retention, RTO, and RPO decisions
- Comparison questions `Q-1`, `Q-2`, and `Q-3`

### Potential future work

These items appear in project documentation as recommendations, open questions, or deferred scope. They are not implemented:

- Source-contract changes such as a required merchant-order reference, mandatory settlement line detail, and a structured bank settlement key
- Explicit gateway and payout-account identifiers
- Approved timing-exception thresholds under `OQ-022`
- An approved Finance Operations interaction model under `OQ-006`

---

## Documentation navigation

Approved documentation remains the design source of truth. Implementation records describe what was built.

| Subject | Documents |
| :--- | :--- |
| Index and governance | [`docs/DOCUMENTATION_INDEX.md`](docs/DOCUMENTATION_INDEX.md), [`docs/DOCUMENTATION_GOVERNANCE.md`](docs/DOCUMENTATION_GOVERNANCE.md), [`docs/DOCUMENTATION_STATUS_SNAPSHOT.md`](docs/DOCUMENTATION_STATUS_SNAPSHOT.md) |
| Business | [`docs/01-business/company-profile.md`](docs/01-business/company-profile.md), [`docs/01-business/business-context-and-operating-model.md`](docs/01-business/business-context-and-operating-model.md), [`docs/01-business/current-state-financial-workflow.md`](docs/01-business/current-state-financial-workflow.md), [`docs/01-business/pain-points-and-business-problems.md`](docs/01-business/pain-points-and-business-problems.md), [`docs/01-business/business-requirements.md`](docs/01-business/business-requirements.md) |
| Domain | [`docs/02-domain/conservative-matching-rules.md`](docs/02-domain/conservative-matching-rules.md), [`docs/02-domain/reconciliation-domain-model.md`](docs/02-domain/reconciliation-domain-model.md), [`docs/02-domain/domain-glossary.md`](docs/02-domain/domain-glossary.md), [`docs/02-domain/discrepancy-and-exception-taxonomy.md`](docs/02-domain/discrepancy-and-exception-taxonomy.md) |
| Product | [`docs/03-product/product-vision-and-principles.md`](docs/03-product/product-vision-and-principles.md), [`docs/03-product/product-scope-and-mvp.md`](docs/03-product/product-scope-and-mvp.md), [`docs/03-product/product-requirements.md`](docs/03-product/product-requirements.md) |
| Architecture | [`docs/04-architecture/architecture-overview.md`](docs/04-architecture/architecture-overview.md), [`docs/04-architecture/component-architecture.md`](docs/04-architecture/component-architecture.md), [`docs/04-architecture/data-flow-and-processing-architecture.md`](docs/04-architecture/data-flow-and-processing-architecture.md), [`docs/04-architecture/system-context-and-boundaries.md`](docs/04-architecture/system-context-and-boundaries.md) |
| Data architecture | [`docs/05-data-architecture/data-architecture-overview.md`](docs/05-data-architecture/data-architecture-overview.md), [`docs/05-data-architecture/canonical-data-model.md`](docs/05-data-architecture/canonical-data-model.md), [`docs/05-data-architecture/data-lineage-and-provenance.md`](docs/05-data-architecture/data-lineage-and-provenance.md), [`docs/05-data-architecture/persistence-and-storage-design.md`](docs/05-data-architecture/persistence-and-storage-design.md) |
| Technical design | [`docs/06-technical-design/technical-design-overview.md`](docs/06-technical-design/technical-design-overview.md), [`docs/06-technical-design/matching-engine-design.md`](docs/06-technical-design/matching-engine-design.md), [`docs/06-technical-design/physical-database-design.md`](docs/06-technical-design/physical-database-design.md), [`docs/06-technical-design/api-and-cli-design.md`](docs/06-technical-design/api-and-cli-design.md), [`docs/06-technical-design/run-comparison-design.md`](docs/06-technical-design/run-comparison-design.md) |
| Reliability and security | [`docs/07-reliability-security/security-design.md`](docs/07-reliability-security/security-design.md), [`docs/07-reliability-security/reliability-and-recovery-design.md`](docs/07-reliability-security/reliability-and-recovery-design.md), [`docs/07-reliability-security/audit-and-operational-traceability-design.md`](docs/07-reliability-security/audit-and-operational-traceability-design.md) |
| Testing | [`docs/08-testing/verification-case-catalogue.md`](docs/08-testing/verification-case-catalogue.md), [`docs/08-testing/failure-scenario-suite.md`](docs/08-testing/failure-scenario-suite.md), [`docs/08-testing/property-based-testing-design.md`](docs/08-testing/property-based-testing-design.md), [`docs/08-testing/benchmark-design.md`](docs/08-testing/benchmark-design.md) |
| Architecture decisions | [`docs/04-architecture/architecture-decisions.md`](docs/04-architecture/architecture-decisions.md), [`docs/09-decisions/adr-approval-record.md`](docs/09-decisions/adr-approval-record.md) |
| Implementation | [`docs/05-implementation/phase-8.17-application-api.md`](docs/05-implementation/phase-8.17-application-api.md), [`docs/05-implementation/phase-8.18-web-ui.md`](docs/05-implementation/phase-8.18-web-ui.md), [`docs/05-implementation/phase-8.19-closure-2027-01-01.md`](docs/05-implementation/phase-8.19-closure-2027-01-01.md), [`docs/05-implementation/phase-8.20-closure-2027-01-01.md`](docs/05-implementation/phase-8.20-closure-2027-01-01.md) |
| Delivery | [`docs/10-delivery/operations-runbook.md`](docs/10-delivery/operations-runbook.md), [`docs/10-delivery/implementation-readiness-assessment.md`](docs/10-delivery/implementation-readiness-assessment.md), [`docs/10-delivery/production-readiness-assessment.md`](docs/10-delivery/production-readiness-assessment.md) |
| Demonstration | [`docs/demo/README.md`](docs/demo/README.md), [`data/demo/README.md`](data/demo/README.md), [`frontend/README.md`](frontend/README.md) |

The operations runbook still describes an earlier CLI surface. Use the CLI help and this README for the current operator commands.

---

## License

`pyproject.toml` records the license as Proprietary. The repository does not include a separate license file.
