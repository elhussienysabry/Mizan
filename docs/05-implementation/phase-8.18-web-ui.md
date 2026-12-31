# Phase 8.18 — Web UI

**Status:** implementation record. This document describes the local React Web UI added in Phase 8.18. It does not approve a production service, resolve `OQ-006`, or claim that authentication is implemented.

**Date:** 2026-12-31

## 1. Purpose

Phase 8.18 adds a local Finance Operations interface over the Phase 8.17 Application API. The browser talks only to HTTP. It does not open PostgreSQL, evaluate matching rules, or calculate financial totals.

`OQ-006` remains unresolved. Implementing this local UI does not decide the approved Finance Operations interaction model.

## 2. Architecture

```
React + TypeScript Web UI
        |
        v
Existing FastAPI Application API
        |
        v
Application Use Cases
        |
        v
Domain and Infrastructure
        |
        v
PostgreSQL
```

The frontend lives in `frontend/`. Feature folders hold screens. Shared API, money, and identifier helpers live in `frontend/src/lib/`. Shared layout and controls live in `frontend/src/components/`.

The Vite development server binds to `127.0.0.1:5173` and proxies API paths to `http://127.0.0.1:8000`. Browser navigations that request HTML stay on the UI routes. API calls that request JSON are proxied. That keeps the browser on one origin during local development.

## 3. Stack

| Package | Role |
| :--- | :--- |
| React 19 | UI |
| TypeScript 7 | Strict typing |
| Vite 8 | Dev server and production build |
| Tailwind CSS 4 | Layout and visual system |
| TanStack Query 5 | Server state |
| React Router 7 | Screen routing |
| React Hook Form + Zod | Form validation |
| Lucide | Icons |
| Apache ECharts | Analytics charts |
| Vitest + Testing Library | Frontend tests |

Handwritten primitives are customized from a chalkboard design system. The repository had no existing frontend stack.

## 3.1 Visual identity

The visual identity is taken from the rendered portfolio at `https://elhussieny.site`, not from unused slate defaults. The live site is a dark chalkboard workspace.

| Token | Value | Source |
| :--- | :--- | :--- |
| Background / board | `#19281f` | `--board` |
| Deep surface | `#131f18` | `--board-deep` |
| Surface | `#1d2e24` | Dark board elevation derived from the same green family |
| Elevated surface | `#24382c` | Dark board elevation derived from the same green family |
| Paper metric tiles | `#cdb18a` | Rendered paper cards |
| Primary text | `#f4f0e4` | `--chalk` |
| Secondary text | `rgba(244, 240, 228, 0.72)` | `--chalk-dim` |
| Muted text | `rgba(244, 240, 228, 0.38)` | `--chalk-faint` |
| Accent / warning | `#f0d477` | `--chalk-yellow` |
| Accent hover | `#f1d489` | About note yellow |
| Border | `rgba(244, 240, 228, 0.2)` | `--chalk-line` |
| Success | `#a8d9b4` | `--chalk-green` |
| Danger | `#f3b792` | Blog note peach |
| Information | `#9dc3dd` | `--chalk-blue` |

Typography: Clash Display for titles, Atkinson Hyperlegible for reading, Patrick Hand for the MIZAN wordmark, Caveat for kickers, JetBrains Mono for identifiers and amounts. Tokens live in `frontend/src/styles/index.css` and `frontend/src/lib/design-tokens.ts`. Decorative sketchbook doodles from the portfolio are not used in the operations workspace.

OpenAPI type generation was evaluated and not used. Phase 8.17 handlers return untyped dictionaries, so `/openapi.json` does not publish response schemas. TypeScript contracts in `frontend/src/lib/api/types.ts` follow the actual JSON payloads.

## 4. Screen catalogue

| Screen | Route | Purpose |
| :--- | :--- | :--- |
| Overview | `/` | API health, metadata, and API-provided collection totals |
| Analytics | `/analytics` | Run-scoped analytics, collection totals, and documented API gaps |
| Ingestion | `/ingestion` | Directory ingestion, run inspection, canonicalization |
| Matching runs | `/matching-runs` | Rule registration, run start, execute, finalize |
| Results | `/results` | Eligibility, dispositions, provenance, financial and technical conditions |
| Exceptions | `/exceptions` | List, inspect, and create from a condition |
| Run comparison | `/comparisons` | Context recording, comparison request, result inspection |
| Technical processing | `/technical` | Stage outcomes and technical conditions |

The shell uses a chalkboard sidebar on desktop and a menu button on smaller screens. Overview and Analytics are separate pages.

## 5. Endpoint-to-screen mapping

### Overview

- `GET /health/live`
- `GET /health/ready`
- `GET /system/metadata`
- `GET /exceptions?limit=1` using `summary.exceptions_total`
- `GET /stage-outcomes?limit=1` using `pagination.total`
- `GET /technical-conditions?limit=1` using `pagination.total`

### Analytics

- `GET /exceptions` for `summary.exceptions_total`, and a complete first page only when `pagination.total <= 200`
- `GET /stage-outcomes` and `GET /technical-conditions` with the same page bound
- `GET /matching-runs/{id}` for recently opened run identifiers stored in this browser session
- `GET /matching-runs/{id}/result` for units, outcomes, financial conditions, technical conditions, stage outcomes, exceptions, and eligibility counts of one selected run
- `GET /ingestion/runs/{id}` for recently opened ingestion identifiers

Analytics filters apply to the already returned records: date range, run, boundary, processing status, and provenance. The browser does not fetch unbounded catalogues to invent global metrics. Amounts are counted as observations only. `caller_declared` outcomes stay out of confirmed-match metrics.

### Ingestion

- `POST /ingestion/runs`
- `GET /ingestion/runs/{run_id}`
- `GET /ingestion/snapshots/{snapshot_id}/runs`
- `GET /ingestion/runs/{run_id}/validation-results`
- `GET /ingestion/runs/{run_id}/technical-conditions`
- `POST /canonicalization/runs`
- `GET /canonicalization/runs/{canonicalization_run_id}`

### Matching runs

- `POST /matching-rule-versions`
- `POST /matching-runs`
- `GET /matching-runs/{matching_run_id}`
- `POST /matching-runs/{matching_run_id}/execute`
- `POST /matching-runs/{matching_run_id}/finalize`
- `POST /matching-runs/{matching_run_id}/comparison-units`
- `POST /matching-runs/{matching_run_id}/evidence-packets`

### Results

- `GET /matching-runs/{matching_run_id}/result`
- `GET /matching-runs/{matching_run_id}/outcomes`
- `GET /matching-runs/{matching_run_id}/units`
- `GET /matching-runs/{matching_run_id}/financial-conditions`
- `POST /matching-runs/{matching_run_id}/financial-analysis`

### Exceptions

- `GET /exceptions`
- `GET /exceptions/{exception_id}`
- `POST /exceptions`

### Run comparison

- `POST /matching-runs/{matching_run_id}/comparison-context`
- `POST /comparisons`
- `GET /comparisons/{comparison_id}`
- `GET /comparisons?input_identity=`

### Technical processing

- `GET /stage-outcomes`
- `GET /stage-outcomes/{stage_outcome_id}` is available to the client
- `POST /stage-outcomes`
- `GET /technical-conditions`
- `GET /technical-conditions/{condition_id}` is available to the client
- `POST /technical-conditions`

## 6. API gaps

The UI does not invent missing operations.

| Gap | UI behavior |
| :--- | :--- |
| No list of all matching runs | Lookup by identifier. Recently opened IDs are local browser history only. |
| No list of all ingestion runs | Lookup by run ID. Snapshot listing exists only after a snapshot ID is known. |
| No dashboard aggregate endpoint | Overview and Analytics use health, metadata, paginated collection totals, and one selected run result. |
| No global run activity series | Session-opened runs are fetched by identifier. A complete historical trend is not charted. |
| Collection larger than 200 rows | The UI shows `pagination.total` and does not chart a partial page as the full distribution. |
| No list of matching rule versions | The registration response is the source of `rule_version_id`. |
| No GET evidence packet | Results show `evidence_packet_id` when the API returns it. |
| No GET comparison context | Operators record context, then request a comparison. |
| No file upload | Directory path under `MIZAN_API_INGESTION_ROOT` only. |
| No exception assignment, closure, or notes | Exceptions screen is read-only for those workflows. |
| Bank boundary execution deferred | The start form does not submit that boundary. |
| Caller-declared outcome recording is not an HTTP operation | The UI displays stored provenance and does not create declared outcomes. |

## 7. Financial data and provenance

- Decimal amounts stay strings.
- Display uses the API string plus currency. The initial currency is `EGP`.
- `available` amounts show the exact text, including `0.00`.
- `missing` and `unavailable` are shown as those states, not as zero.
- The browser does not add, subtract, or total amounts.
- Eligibility, disposition, financial condition, technical condition, and processing outcome stay separate.
- `caller_declared` and `engine_evaluated` stay separate.
- Confirmed Match counts use the API `confirmed_match_count`, which excludes caller-declared outcomes.

## 8. Security

The UI follows the Phase 8.17 local security model:

- no login screen and no fake user identity;
- no hardcoded secrets;
- API origin comes from `VITE_API_BASE_URL`, or from the Vite proxy in local development;
- ingestion uses a relative directory, not arbitrary server browsing;
- API errors show the public message and correlation ID only.

The Application API still binds to loopback, has no authentication, and must not be published as part of this phase.

## 9. Local development

Start PostgreSQL, apply migrations, and start the API as described in Phase 8.17. Then:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://127.0.0.1:5173`.

If the project volume is mounted `noexec`, run the same commands from a copy of `frontend/` on an executable filesystem.

| Variable | Purpose |
| :--- | :--- |
| `VITE_API_BASE_URL` | Optional absolute API origin. Leave empty to use the Vite proxy. |
| `VITE_API_PROXY_TARGET` | Vite proxy target. Default `http://127.0.0.1:8000`. |

If the UI is served from another origin, set `MIZAN_API_CORS_ORIGINS` to that exact origin. Do not use `*`.

## 10. Testing

```bash
cd frontend
npm test
npm run build
```

Frontend tests cover the API client, error parsing, decimal display, provenance, lifecycle controls, pagination offsets, empty states, form validation, dashboard states, analytics provenance rules, and navigation. CI runs the frontend tests and production build on Node.js 22.

Playwright is not included. Browser automation would need an extra browser install that is not part of this local setup. Critical flows are covered with Vitest and Testing Library against mocked API responses that match the real contracts.

Backend tests remain the Phase 8.17 suite.

## 11. Known limitations

- The UI is a local developer interface, not a production operations console.
- Authentication and authorization are not implemented.
- `OQ-006` remains unresolved.
- Matching-run and ingestion-run catalogues cannot be listed from the current API.
- File upload is not available.
- Exception investigation workflow is not implemented.
- Comparison still follows `Q-1`, `Q-2`, and `Q-3`.
- Gateway Settlements to Bank Transactions remains deferred.
- There is no public deployment.
