# Phase 8.18 — Web UI

**Status:** CLOSED WITH DOCUMENTED LIMITATIONS. This document describes the local React Web UI added in Phase 8.18. Closure is recorded in [phase-8.18-closure-2027-01-01.md](./phase-8.18-closure-2027-01-01.md). It does not approve a production service, resolve `OQ-006`, or claim that authentication is implemented.

**Date:** 2026-12-31  
**Closure date:** 2027-01-01

## 1. Purpose

Phase 8.18 adds a local Finance Operations interface over the Phase 8.17 Application API. The browser talks only to HTTP. It does not open PostgreSQL, evaluate matching rules, or calculate financial totals.

The Phase 8.18 enhancement keeps the chalkboard identity and adds a motion system, searchable selectors, and guided operator workflows. Finance Operators select stored records by human-readable labels. Internal identifiers stay in optional technical-details disclosures.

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

The frontend lives in `frontend/`. Feature folders hold screens. Shared API, money, labels, and motion helpers live in `frontend/src/lib/`. Shared layout and controls live in `frontend/src/components/`.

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
| Motion for React | Page, dialog, drawer, and list transitions |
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

## 3.2 Motion system

Motion communicates page change, selection, loading, and confirmation. It does not simulate processing or invent live activity.

| Interaction | Typical duration |
| :--- | :--- |
| Short control feedback | 120–180ms |
| Normal transitions | 200–350ms |
| Page entry and exit | 300–500ms |

Reusable variants live in `frontend/src/lib/motion.ts`. `prefers-reduced-motion` sets durations to zero in the React hook and in CSS. Animated metric cards count only integer collection totals. Financial amounts stay as API strings and are not animated as numbers.

The later motion pass adds staggered page content, a collapsible sidebar with an active-route indicator, grouped navigation, premium button variants, interactive workflow cards, chart tooltip and legend interaction, skeleton shimmer, expandable technical details, copy and refresh actions, and persistent error toasts. Chart date selection applies the existing Analytics from/to filters. No chart invents records.

The advanced interaction pass keeps that chalkboard system and deepens the motion language: MotionConfig reduced-motion, nested card stagger, premium button sheen and loading swaps, accessible dialog and drawer focus traps, item-aligned collapsed sidebar tooltips, animated mobile navigation, filter chips, chart legend state, activity-chart date-range controls, keyboard chart filters, and persistent financial error toasts beside the existing inline error states.

## 3.3 Operator labels

Display labels use stored business fields: rule version label, snapshot reference, gateway and bank-account labels, dates, and status. Sequential references such as `RUN-2026-0012` are not generated. UUID primary keys remain the internal identifiers.

## 4. Screen catalogue

| Screen | Route | Purpose |
| :--- | :--- | :--- |
| Overview | `/` | API health, stored work, and collection totals |
| Analytics | `/analytics` | Run-scoped analytics, collection totals, and documented API gaps |
| Ingestion | `/ingestion` | Guided directory ingestion, run inspection, canonicalization |
| Matching runs | `/matching-runs` | Rule registration, guided run creation, execute, finalize |
| Results | `/results` | Eligibility, dispositions, provenance, financial and technical conditions |
| Exceptions | `/exceptions` | List, inspect, and create from a condition |
| Run comparison | `/comparisons` | Guided context recording, comparison request, result inspection |
| Technical processing | `/technical` | Stage outcomes and technical conditions |

The shell uses a chalkboard sidebar on desktop and a menu button on smaller screens. The desktop sidebar collapses to an icon rail. Smaller screens use an overlay navigation drawer. Overview and Analytics are separate pages. Operators select records with searchable selectors. They do not type UUIDs for normal supported workflows.

## 5. Endpoint-to-screen mapping

### Overview

- `GET /health/live`
- `GET /health/ready`
- `GET /system/metadata`
- `GET /exceptions?limit=1` using `summary.exceptions_total`
- `GET /stage-outcomes?limit=1` using `pagination.total`
- `GET /technical-conditions?limit=1` using `pagination.total`
- `GET /matching-runs` and `GET /ingestion/runs` for recent stored work

### Analytics

- `GET /matching-runs` for the matching-run catalogue
- `GET /ingestion/runs` for the ingestion-run catalogue
- `GET /exceptions` for `summary.exceptions_total`, and a complete first page only when `pagination.total <= 200`
- `GET /stage-outcomes` and `GET /technical-conditions` with the same page bound
- `GET /matching-runs/{id}/result` for units, outcomes, financial conditions, technical conditions, stage outcomes, exceptions, and eligibility counts of one selected run

Analytics filters apply to the already returned records: date range, run, boundary, processing status, and provenance. Selecting a run loads that run immediately. Selecting a chart segment filters the associated table when the chart exposes a selectable name. Amounts are counted as observations only. `caller_declared` outcomes stay out of confirmed-match metrics. The matching-run list does not include confirmed-match counts, so run-level confirmed matches still come from the selected run result.

### Ingestion

- `GET /ingestion/sources` for permitted directories under `MIZAN_API_INGESTION_ROOT`
- `GET /ingestion/runs`
- `POST /ingestion/runs`
- `GET /ingestion/runs/{run_id}`
- `GET /ingestion/snapshots/{snapshot_id}/runs`
- `GET /ingestion/runs/{run_id}/validation-results`
- `GET /ingestion/runs/{run_id}/technical-conditions`
- `POST /canonicalization/runs`
- `GET /canonicalization/runs`
- `GET /canonicalization/runs/{canonicalization_run_id}`

### Matching runs

- `POST /matching-rule-versions`
- `GET /matching-rule-versions`
- `GET /matching-rule-versions/{rule_version_id}`
- `POST /matching-runs`
- `GET /matching-runs`
- `GET /matching-runs/{matching_run_id}`
- `POST /matching-runs/{matching_run_id}/execute`
- `POST /matching-runs/{matching_run_id}/finalize`
- `POST /matching-runs/{matching_run_id}/comparison-units`
- `POST /matching-runs/{matching_run_id}/evidence-packets`
- `GET /matching-runs/{matching_run_id}/outcomes`
- `GET /matching-runs/{matching_run_id}/evidence-packets`

Matching execute leaves the run open (`finalize: false`) so stored outcomes and engine-recorded packets can be inspected before finalization. Validated matching rules reject additional packet writes; the UI reports that API failure and does not invent a successful recording.

### Results

- `GET /matching-runs/{matching_run_id}/result`
- `GET /matching-runs/{matching_run_id}/outcomes`
- `GET /matching-runs/{matching_run_id}/units`
- `GET /matching-runs/{matching_run_id}/financial-conditions`
- `GET /matching-runs/{matching_run_id}/evidence-packets`
- `GET /matching-runs/{matching_run_id}/evidence-packets/{evidence_packet_id}`
- `POST /matching-runs/{matching_run_id}/financial-analysis`

### Exceptions

- `GET /exceptions`
- `GET /exceptions/{exception_id}`
- `POST /exceptions`
- `GET /matching-runs/{matching_run_id}/financial-conditions` when creating an exception from a selected run

### Run comparison

- `POST /matching-runs/{matching_run_id}/comparison-context`
- `GET /matching-runs/{matching_run_id}/comparison-context`
- `POST /comparisons`
- `GET /comparisons/{comparison_id}`
- `GET /comparisons` for the stored comparison catalogue
- `GET /comparisons?input_identity=` for attempt listing

### Technical processing

- `GET /stage-outcomes`
- `GET /stage-outcomes/{stage_outcome_id}` is available to the client
- `POST /stage-outcomes`
- `GET /technical-conditions`
- `GET /technical-conditions/{condition_id}` is available to the client
- `POST /technical-conditions`

## 6. Operator catalogue API

These read-only endpoints were added so the UI can select stored records without requiring operators to type identifiers. Handlers call application use cases. They do not expose database tables. Search is case-insensitive and limited to 200 characters. Collection queries remain paginated with `limit` 1–200.

| Method | Path | Behavior |
| :--- | :--- | :--- |
| GET | `/matching-runs` | List matching runs with optional `q` and `run_status` |
| GET | `/matching-rule-versions` | List matching rule versions and declared scopes |
| GET | `/matching-rule-versions/{rule_version_id}` | Read one matching rule version |
| GET | `/ingestion/runs` | List ingestion runs with optional `q` and `run_status` |
| GET | `/canonicalization/runs` | List canonicalization runs, optionally filtered by ingestion run |
| GET | `/ingestion/sources` | List permitted directories under the configured ingestion root |
| GET | `/comparisons` | List stored comparison headers when `input_identity` is omitted |

`GET /ingestion/sources` returns relative paths only. It skips hidden names and symbolic links, walks at most four directory levels, and returns at most 200 directories. It does not ingest files and does not accept arbitrary filesystem paths.

No database migration was required. Display labels use existing stored fields.

## 7. API gaps

The UI does not invent missing operations.

| Gap | UI behavior |
| :--- | :--- |
| No dashboard aggregate endpoint | Overview and Analytics use health, metadata, paginated collection totals, catalogues, and one selected run result. |
| Matching-run list has no confirmed-match counts | Confirmed matches are shown only after a run result is loaded. Catalogue charts do not invent those counts. |
| Collection larger than 200 rows | The UI shows the stored total and does not chart a partial page as the full distribution. |
| Evidence packet GET was missing in Phase 8.18 | Phase 8.19 added stored packet list and detail reads. Results inspect those packets. |
| Comparison context GET was missing in Phase 8.18 | Phase 8.19 added stored context reads. Operators can reload a previously recorded identity. |
| No file upload | Directory selection under `MIZAN_API_INGESTION_ROOT` only. |
| No exception assignment, closure, or notes | Exceptions screen is read-only for those workflows. |
| Bank boundary execution deferred | The start form does not submit that boundary. |
| Caller-declared outcome recording is not an HTTP operation | The UI displays stored provenance and does not create declared outcomes. |
| Comparison `Q-1`, `Q-2`, and `Q-3` | The comparison screen states those limits and does not invent classification behavior. |

## 8. Financial data and provenance

- Decimal amounts stay strings.
- Display uses the API string plus currency. The initial currency is `EGP`.
- `available` amounts show the exact text, including `0.00`.
- `missing` and `unavailable` are shown as those states, not as zero.
- The browser does not add, subtract, or total amounts.
- Eligibility, disposition, financial condition, technical condition, and processing outcome stay separate.
- `caller_declared` and `engine_evaluated` stay separate.
- Confirmed Match counts use the API `confirmed_match_count`, which excludes caller-declared outcomes.

## 9. Security

The UI follows the Phase 8.17 local security model:

- no login screen and no fake user identity;
- no hardcoded secrets;
- API origin comes from `VITE_API_BASE_URL`, or from the Vite proxy in local development;
- ingestion uses a listed relative directory under the configured root;
- source listing does not expose absolute paths or follow links outside the root;
- API errors show the public message and correlation ID only.

The Application API still binds to loopback, has no authentication, and must not be published as part of this phase.

## 10. Local development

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

## 11. Testing

```bash
cd frontend
npm test
npm run build
```

Frontend tests cover the API client, error parsing, decimal display, provenance, lifecycle controls, pagination offsets, empty states, form validation, dashboard states, analytics provenance rules, searchable selectors, human-readable labels, reduced motion, workflow steps, analytics cross-filtering, operator workflows that do not type UUIDs, navigation, button states, chart loading and empty states, persistent error toasts, confirm-dialog focus, filter chips, and collapsed-sidebar tooltips. CI runs the frontend tests and production build on Node.js 22.

Closure verification on `2027-01-01` used the last frontend suite recorded on this branch: 41 tests passed across 26 files, oxlint passed, TypeScript build passed, and the production Vite build passed. The production build still reports a large-chunk warning for the application and ECharts bundles.

Playwright is not included. Browser automation would need an extra browser install that is not part of this local setup. Critical flows are covered with Vitest and Testing Library against mocked API responses that match the real contracts. Browser verification during Phase 8.18 covered the reported workflows, including Overview, searchable selection, refresh feedback, Analytics charts and filters, Exceptions empty state, Matching-run validation, collapsed navigation, and the mobile drawer. It did not cover every possible interaction.

Backend tests include the operator catalogue unit and integration coverage.

## 12. Known limitations

- The UI is a local developer interface, not a production operations console.
- Authentication and authorization are not implemented.
- The Application API remains local-only and binds to loopback.
- `OQ-006` remains unresolved.
- File upload is not available.
- Exception assignment, closure, notes, and the rest of the investigation workflow remain unavailable.
- Analytics are limited by available API data. There is no dashboard aggregate endpoint, collections larger than 200 rows are not charted as a full distribution, and confirmed-match counts appear only after a selected run result is loaded.
- Comparison still follows `Q-1`, `Q-2`, and `Q-3`.
- Gateway Settlements to Bank Transactions remains deferred.
- There is no public deployment.
- The production Vite build still reports a large-chunk warning.
- Browser verification covered the reported workflows, not every possible interaction.
- Technical processing still requires a subject identifier for explicit recording. That field is kept in a technical-details disclosure because ordinary Finance Operations work does not record stage outcomes by hand.
- Closure does not claim full production readiness.
- Phase 8.19 completes remaining stored reads and operator workflows. See [phase-8.19-closure-2027-01-01.md](./phase-8.19-closure-2027-01-01.md).
