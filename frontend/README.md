# MIZAN Web UI

Local React interface for the MIZAN Application API.

See [`docs/05-implementation/phase-8.18-web-ui.md`](../docs/05-implementation/phase-8.18-web-ui.md) for architecture, screen mapping, API gaps, and security notes. Phase 8.18 is closed with documented limitations in [`docs/05-implementation/phase-8.18-closure-2027-01-01.md`](../docs/05-implementation/phase-8.18-closure-2027-01-01.md).

## Setup

```bash
cp .env.example .env
npm install
npm run dev
```

The development server listens on `http://127.0.0.1:5173` and proxies API requests to `http://127.0.0.1:8000`.

## Scripts

```bash
npm test
npm run build
npm run preview
```

This UI is a local developer tool. It has no login and is not a production service.
