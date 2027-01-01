# Phase 8.17 — Application API Layer

**Status:** implementation record. This document describes the local Application API that was added in Phase 8.17. It does not approve a production service, resolve `OQ-006`, or claim that authentication is implemented.

**Date:** 2026-12-31

## 1. Purpose

Phase 8.17 adds a local HTTP adapter between future clients and the existing MIZAN application use cases. The adapter validates requests, calls those use cases, and returns stable JSON. It does not evaluate matching rules, classify financial conditions, or write persistence workflows of its own.

`OQ-006` remains unresolved. Implementing this local API does not decide how Finance Operations will interact with MIZAN.

## 2. Architecture assessment

The repository already had the required layers:

| Layer | Role |
| :--- | :--- |
| Domain | Matching, discrepancy, comparison, exception, and technical-processing contracts |
| Application | Use cases that coordinate domain and persistence behavior |
| Infrastructure | PostgreSQL repositories, ingestion, logging, redaction |
| Interfaces | Typer CLI; the FastAPI package existed and was empty |

FastAPI was already declared in `pyproject.toml` and in `PD-13`. Phase 8.17 uses that existing candidate. It does not add a second business-logic layer.

### Capability inventory

| Capability | Existing use case | API exposure | Missing dependencies |
| :--- | :--- | :--- | :--- |
| Health and readiness | Database health check | Implemented | None |
| Directory ingestion | `IngestDirectoryUseCase` | Implemented for a configured local root | Upload storage is not an existing contract |
| Ingestion query | New read-only query use cases over existing repositories | Implemented | None |
| Canonicalization | `CanonicalizeIngestionRunUseCase` | Implemented | None |
| Matching rule registration | `RegisterMatchingRuleVersionUseCase` | Implemented | None |
| Matching run start and execute | `StartMatchingRunUseCase`, `ExecuteMatchingRunUseCase` | Implemented | Bank-boundary execution remains deferred |
| Matching result query | `GetMatchingRunResultUseCase` | Implemented | None |
| Comparison units | `RecordComparisonUnitsUseCase` | Implemented | None |
| Evidence packets | `RecordEvidencePacketUseCase` and read-only packet queries | Implemented | Sufficiency is not inferred. Validated matching rules record packets through engine persistence |
| Financial analysis | `AnalyzeFinancialDiscrepanciesUseCase` | Implemented | No new money-total reporting |
| Exceptions | Create, list, and get use cases | Implemented | Assignment, closure, and review notes remain unapproved |
| Comparison context and comparison | Record, read-context, request, get, and list-attempt use cases | Implemented | `Q-1`–`Q-3` remain pending |
| Technical processing | Query and explicit record use cases | Implemented | No automatic stage recording |
| Caller-declared outcomes | `RecordDeclaredBoundaryOutcomesUseCase` | Not exposed | The use case is an internal recording path, not a user-facing interaction |

## 3. Framework decision

FastAPI is the API framework because:

- it is already an approved stack candidate (`PD-13`);
- it is already listed as a runtime dependency;
- the empty `src/mizan/interfaces/api/` package was reserved for it;
- Pydantic request models give explicit validation without putting business rules in routes.

`uvicorn` was added as the local ASGI server. `httpx` was added as a development dependency so API tests can use FastAPI `TestClient`.

## 4. Module structure

```
src/mizan/interfaces/api/
  app.py            application factory and process entry point
  settings.py       bind address, CORS, request-size, ingestion root
  deps.py           session-factory and ingestion-path dependencies
  schemas.py        request models
  serialize.py      Decimal-safe JSON conversion
  pagination.py     page metadata
  errors.py         stable error envelope and stage mapping
  middleware.py     correlation ID, request size, safe request logging
  routers/          HTTP adapters that call existing use cases
```

Handlers construct the existing use case, pass a request object, and translate the result. They do not open their own business transactions.

Read-only ingestion queries live in `src/mizan/application/use_cases/query_ingestion_run.py`. They reuse repository reads and do not ingest or canonicalize.

## 5. Endpoint catalogue

OpenAPI is available at `/docs` and `/openapi.json`.

### Health and system

| Method | Path | Behavior |
| :--- | :--- | :--- |
| GET | `/health/live` | Process liveness |
| GET | `/health/ready` | Readiness. Returns 503 when the database is unavailable |
| GET | `/health/database` | Database connectivity without host, port, or credentials |
| GET | `/system/metadata` | Safe metadata, including that authentication is not implemented and `OQ-006` is unresolved |
| GET | `/system/operational-status` | Open-run counts, database reachability, and explicit non-automatic retry/resume. Added in Phase 8.20 |

### Ingestion and canonicalization

| Method | Path | Behavior |
| :--- | :--- | :--- |
| POST | `/ingestion/runs` | Ingest a directory inside `MIZAN_API_INGESTION_ROOT` |
| GET | `/ingestion/sources` | List permitted directories under `MIZAN_API_INGESTION_ROOT` |
| GET | `/ingestion/runs` | List ingestion runs with optional search and status filters |
| GET | `/ingestion/runs/{run_id}` | Retrieve one ingestion run, including `terminal` and `open_run_notice` |
| GET | `/ingestion/snapshots/{snapshot_id}/runs` | List ingestion runs for a snapshot |
| GET | `/ingestion/runs/{run_id}/validation-results` | Paginated validation results |
| GET | `/ingestion/runs/{run_id}/technical-conditions` | Paginated ingestion technical conditions |
| POST | `/canonicalization/runs` | Canonicalize one finalized ingestion run |
| GET | `/canonicalization/runs` | List canonicalization runs with optional search and ingestion-run filter |
| GET | `/canonicalization/runs/{canonicalization_run_id}` | Retrieve one canonicalization run, stored success/failure counts, `terminal`, and `open_run_notice` |

Ingestion accepts a local directory path. It does not invent file-upload or object-storage behavior.

### Matching

| Method | Path | Behavior |
| :--- | :--- | :--- |
| POST | `/matching-rule-versions` | Register a matching rule version |
| GET | `/matching-rule-versions` | List matching rule versions with optional search |
| GET | `/matching-rule-versions/{rule_version_id}` | Retrieve one matching rule version and its scopes |
| POST | `/matching-runs` | Start a matching run |
| GET | `/matching-runs` | List matching runs with optional search and status filters |
| GET | `/matching-runs/{matching_run_id}` | Run details, separate provenance counts, `terminal`, and `open_run_notice` |
| GET | `/matching-runs/{matching_run_id}/result` | Coherent result view with separate dimensions |
| GET | `/matching-runs/{matching_run_id}/outcomes` | Paginated boundary outcomes |
| GET | `/matching-runs/{matching_run_id}/units` | Paginated comparison units |
| POST | `/matching-runs/{matching_run_id}/execute` | Execute matching evaluation |
| POST | `/matching-runs/{matching_run_id}/finalize` | Finalize a matching run |
| POST | `/matching-runs/{matching_run_id}/comparison-units` | Record declared comparison units |
| POST | `/matching-runs/{matching_run_id}/evidence-packets` | Record an evidence packet when the existing persistence path allows it |
| GET | `/matching-runs/{matching_run_id}/evidence-packets` | List stored evidence packets for a matching run |
| GET | `/matching-runs/{matching_run_id}/evidence-packets/{evidence_packet_id}` | Retrieve one stored evidence packet |

### Financial analysis and exceptions

| Method | Path | Behavior |
| :--- | :--- | :--- |
| POST | `/matching-runs/{matching_run_id}/financial-analysis` | Analyze a finalized run |
| GET | `/matching-runs/{matching_run_id}/financial-conditions` | Paginated financial conditions |
| POST | `/exceptions` | Create an exception from an existing condition |
| GET | `/exceptions` | List exceptions |
| GET | `/exceptions/{exception_id}` | Exception details and history |

### Comparison and technical processing

| Method | Path | Behavior |
| :--- | :--- | :--- |
| POST | `/matching-runs/{matching_run_id}/comparison-context` | Record declared identity and boundary evaluations |
| GET | `/matching-runs/{matching_run_id}/comparison-context` | Retrieve stored comparison declarations for one matching run |
| POST | `/comparisons` | Request a comparison |
| GET | `/comparisons/{comparison_id}` | Retrieve a comparison, including conditions and technical conditions |
| GET | `/comparisons` | List stored comparison headers, or attempts when `input_identity` is supplied |
| GET/POST | `/stage-outcomes` | List, retrieve, or explicitly record stage outcomes |
| GET/POST | `/technical-conditions` | List, retrieve, or explicitly record technical conditions |

## 6. Contract rules

- Identifiers are UUID strings.
- Timestamps keep the recorded timezone and use ISO-8601 text.
- Financial `Decimal` values are serialized as strings. Floating-point conversion is rejected.
- Eligibility, disposition, financial condition, technical condition, and processing outcome stay separate fields.
- `disposition_provenance` remains `caller_declared` or `engine_evaluated`. `confirmed_match_count` still counts only engine-evaluated confirmed matches.
- List endpoints that return collections include `pagination` with `limit`, `offset`, `total`, and `returned`.
- Pagination is applied in the API over the full application result. Application queries were not changed to add SQL pagination.

## 7. Error responses

Every error uses this envelope:

```json
{
  "error": {
    "code": "invalid_request",
    "message": "The request is invalid.",
    "correlation_id": "…",
    "details": {}
  }
}
```

| Code | Typical HTTP status | Meaning |
| :--- | :--- | :--- |
| `invalid_request` | 400 | Invalid body, identifier, or application request validation |
| `missing_resource` | 404 | The requested run, comparison, exception, or technical record does not exist |
| `invalid_lifecycle` | 409 | The stored run or record cannot accept the requested transition |
| `incompatible_comparison` | 409 | The comparison request cannot proceed under existing comparison rules |
| `missing_evidence` | 409 | Required evidence is missing |
| `unsupported_operation` | 422 | The operation is not available, including ingestion without a configured root |
| `request_too_large` | 413 | The request body exceeds `MIZAN_API_MAX_REQUEST_BYTES` |
| `database_unavailable` | 503 | Database initialization or connectivity failed |
| `internal_failure` | 500 | Unexpected failure. The client message is generic |

Stack traces, SQL text, filesystem paths outside the configured root, and secrets are not returned to clients.

## 8. Security and authentication

Approved product documents do not define an authentication or authorization model. Phase 8.17 therefore:

- binds to `127.0.0.1` by default;
- leaves CORS disabled unless `MIZAN_API_CORS_ORIGINS` lists explicit origins;
- rejects a wildcard CORS origin;
- requires `MIZAN_API_INGESTION_ROOT` and refuses paths outside that root;
- enforces a request-size limit;
- logs method, path, status, duration, and correlation ID only;
- uses existing redaction for error text;
- documents that authentication is not implemented.

There are no hardcoded users and no fake login. The API is a local adapter and must not be treated as a public production service.

Protected-operation decisions, identity, roles, and Finance Operations permissions remain unresolved under `OQ-006` and the open security authorization items.

## 9. Configuration

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `MIZAN_API_HOST` | `127.0.0.1` | Bind address |
| `MIZAN_API_PORT` | `8000` | Bind port |
| `MIZAN_API_CORS_ORIGINS` | empty | Comma-separated allowed origins |
| `MIZAN_API_MAX_REQUEST_BYTES` | `1048576` | Maximum request body size |
| `MIZAN_API_INGESTION_ROOT` | unset | Required local root for API ingestion |

Database settings remain the existing `POSTGRES_*` and `DATABASE_URL` values.

## 10. Local development

```bash
cp .env.example .env
make install
make up
python -m alembic upgrade head
export MIZAN_API_INGESTION_ROOT=/absolute/path/to/synthetic-input-root
mizan-api
```

The process listens on `127.0.0.1:8000` unless overridden. Interactive documentation is at `http://127.0.0.1:8000/docs`.

## 11. Testing

```bash
pytest tests/unit/test_api_contracts.py tests/unit/test_query_ingestion_run.py tests/unit/test_query_evidence_packets.py
pytest tests/integration/test_api_postgres.py
```

Integration tests use the isolated `<POSTGRES_DB>_test` database, or `MIZAN_TEST_DATABASE_URL` when set. They must not use the development database.

## 12. Operational notes

- `/health/live` reports process liveness only.
- `/health/ready` reports whether the configured database answers `SELECT 1`.
- Request logs include a correlation ID. Clients may send `X-Request-ID`; otherwise the API generates one and returns it. Configured CORS origins can read that header because it is listed in `expose_headers`.
- Comparison list `completion_state` accepts only the stored comparison completion values.
- Unexpected failures are logged with the correlation ID after secret redaction.
- The API reuses application transaction boundaries. It does not add a second commit path.

## 13. Known limitations

- `OQ-006` is unresolved. This API is not the approved Finance Operations interface.
- Authentication and authorization are not implemented.
- The API is local-only by default and is not production-ready.
- Ingestion through the API uses a configured local directory. Upload semantics were not invented.
- Caller-declared boundary-outcome recording is not exposed as an HTTP operation.
- Gateway Settlements to Bank Transactions remains deferred and cannot be started or executed.
- Comparison still follows existing `Q-1`–`Q-3` limitations.
- Exception assignment, closure, and review notes are not implemented.
- Pagination is in-process over the application result set.
- No deployment platform, TLS termination, or public exposure is provided.
- Validated Phase 8.8 matching rules record evidence through the engine persistence path. Additional `POST` evidence-packet recording is rejected for those runs. Stored packets remain readable.
- Phase 8.19 extends this adapter. See [phase-8.19-closure-2027-01-01.md](./phase-8.19-closure-2027-01-01.md).
- Phase 8.20 adds open-run visibility. See [phase-8.20-closure-2027-01-01.md](./phase-8.20-closure-2027-01-01.md).
