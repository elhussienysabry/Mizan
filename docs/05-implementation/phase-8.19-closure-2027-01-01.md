# Phase 8.19 Closure Record — 2027-01-01

## 1. Record identity

| Field | Value |
| :--- | :--- |
| **Record kind** | Phase closure with documented limitations |
| **Date** | `2027-01-01` |
| **Branch** | `feat/phase-8.19-application-completion` |
| **Baseline** | Phase 8.18 closure commit `a0e4a42` |
| **API record** | [phase-8.17-application-api.md](./phase-8.17-application-api.md) |
| **UI record** | [phase-8.18-web-ui.md](./phase-8.18-web-ui.md) |

This record closes Phase 8.19 as a local Application API and Web UI completion. It approves no production service, Open Question, or readiness claim.

**Closure status: CLOSED WITH DOCUMENTED LIMITATIONS**

## 2. Phase objective

Phase 8.19 completes the existing Application API and Web UI as one local operator-facing application. It preserves the Phase 8.17 adapter and Phase 8.18 chalkboard interface. It adds missing stored reads and completes supported workflows. It does not rebuild either layer.

`OQ-006` remains unresolved. Completing this local application does not decide the approved Finance Operations interaction model.

## 3. Implemented capabilities

### Application API

The API continues to expose existing use cases only. Phase 8.19 adds or completes:

- `GET /canonicalization/runs/{id}` now returns stored eligible, successful, failed, and canonical-record counts so partial and complete success remain distinguishable after refresh.
- `GET /matching-runs/{id}/evidence-packets` and `GET /matching-runs/{id}/evidence-packets/{packet_id}` read stored packets, references, and markers.
- `GET /matching-runs/{id}/comparison-context` reads stored identity declarations and boundary evaluations. Missing declarations return 404. Nothing is inferred.
- Comparison list `completion_state` is rejected unless it is a stored completion value.
- Configured CORS origins expose `X-Request-ID`.
- Integrity failures during evidence recording map to HTTP 409 instead of a generic database-unavailable response.

Caller-declared outcome recording remains unexposed. Exception assignment, review, and closure remain unimplemented. File upload remains unimplemented.

### Web UI

The existing screens remain. Workflows now:

- keep selected runs, comparisons, exceptions, and canonicalization results in the URL so refresh restores persisted API state;
- execute matching with `finalize: false`, show engine-evaluated and caller-declared outcomes separately, then finalize as a later explicit action;
- inspect stored evidence packets on Results;
- read stored comparison context and comparison attempts;
- refuse canonicalization until the selected ingestion run is finalized;
- show canonicalization success and failure counts, including partial completion;
- inspect stored stage outcomes and technical conditions by selecting a listed row;
- show query failures on lists that previously stayed silent;
- invalidate matching, comparison, and evidence queries after mutations.

## 4. API coverage

Supported operator workflows have HTTP access for:

| Workflow | Coverage |
| :--- | :--- |
| Input discovery and ingestion | Sources, create, list, get, snapshot history, validation, technical conditions |
| Canonicalization | Create, list, get with stored counts |
| Matching | Register/list/get rules, create/list/get/execute/finalize runs, units, outcomes |
| Evidence | Engine-recorded packets are readable. Additional POST remains available only when persistence allows it |
| Financial analysis | Analyze finalized runs and list conditions with Decimal strings |
| Exceptions | Create, list, get. No assignment or closure |
| Run comparison | Record and read context, request, list, get, list attempts |
| Technical processing | List, get, and explicit record of stage outcomes and technical conditions |

## 5. Frontend workflow coverage

| Screen | Completed operator path |
| :--- | :--- |
| Overview | Real health and collection totals; navigation into stored work |
| Ingestion | Discover permitted directories, ingest, inspect validation and snapshot history, canonicalize a finalized run, show stored counts |
| Matching | Create, execute without automatic finalization, inspect outcomes, finalize |
| Results | Units, provenance-separated outcomes, packets, financial conditions, exceptions, technical records |
| Exceptions | Filter, inspect, create from a condition |
| Comparison | Record/read context, request, inspect limitations and attempts |
| Analytics | Existing API-backed filters and empty/insufficient-data states |
| Technical processing | Filter, inspect, and explicitly record supported records |

## 6. Security status

Approved security requirements already in the local adapter remain in force: loopback bind, explicit CORS origins, request-size limits, ingestion-root confinement, redacted errors, and correlation IDs.

Authentication and authorization are **not implemented**. Approved product documents do not define an identity, role, or permission model. This phase does not invent one. The application is not production-security ready.

`OQ-006` remains unresolved.

## 7. Testing results

Recorded on this branch after the Phase 8.19 implementation:

| Check | Result |
| :--- | :--- |
| `ruff check src tests` | Passed |
| `ruff format --check src tests` | Passed |
| `pytest tests/unit/test_api_contracts.py tests/unit/test_query_ingestion_run.py tests/unit/test_query_evidence_packets.py` | 14 passed |
| `pytest tests/integration/test_api_postgres.py` | 7 passed |
| Frontend `npm test` | 42 passed across 27 files |
| Frontend `oxlint` | Passed |
| Frontend production build | Passed, with the existing large-chunk warning |

Browser verification against the local API and UI covered Overview totals, ingestion selection and refresh from the URL, matching create/execute-without-finalize/finalize, Results packet inspection and Decimal display, comparison stored-context reload, Analytics filters, Exceptions empty state, and Technical processing inspection. It did not cover every possible interaction.

The project volume is mounted `fuseblk` with `noexec`. Frontend checks ran from a copy on an executable filesystem. Git mode-only `100644` to `100755` working-tree noise was ignored with `git -c core.fileMode=false`. Repository Git configuration was not changed.

Not run in this closure:

- The full backend pytest suite beyond the focused unit files and API integration file
- Exhaustive browser coverage of every interaction
- Production deployment checks

## 8. Known limitations

- Authentication and authorization are not implemented.
- The Application API remains local-only.
- `OQ-006` remains unresolved.
- File upload is not available.
- Exception assignment, closure, and notes remain unavailable.
- Caller-declared boundary-outcome recording is not an HTTP operation.
- Gateway Settlements to Bank Transactions remains deferred.
- Comparison still follows `Q-1`, `Q-2`, and `Q-3`.
- Validated matching rules reject additional evidence-packet writes; operators inspect engine-recorded packets.
- There is no dashboard aggregate endpoint for financial amount totals.
- Pagination remains in-process over application results.
- The production Vite build still reports a large-chunk warning.
- Closure does not claim production readiness.

## 9. Unresolved Open Questions

- `OQ-006` Finance Operations interaction model
- Comparison questions `Q-1`, `Q-2`, and `Q-3`
- Identity, roles, and authorization, which have no approved decision to implement

## 10. Local development and startup

```bash
cp .env.example .env
make install
make up
python -m alembic upgrade head
export MIZAN_API_INGESTION_ROOT=/absolute/path/to/input-root
mizan-api
```

Then:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173`. If the project volume is mounted `noexec`, run frontend commands from a copy on an executable filesystem.

## 11. Final closure decision

**Phase 8.19 is CLOSED WITH DOCUMENTED LIMITATIONS.**

Supported operator workflows are available through the local API and Web UI. Remaining limitations are listed above. This closure is not a production-readiness statement.
