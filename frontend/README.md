# Beacon Ops – Web app

Next.js 16 (App Router), React 19, TypeScript, Tailwind v4, shadcn/ui, Leaflet + OpenStreetMap, Recharts. White theme only.

Pages: National Command (`/`, all 64 districts × 16 hazards), District Matrix (`/districts`), Global Events (`/events`), Prepare, Respond, Recover, Intel & Sources, Press Verification, AI Agents, Ask Beacon, Integrations, Settings, Docs (`/docs`).

**Live / Drill.** With `NEXT_PUBLIC_API_URL` set, Live mode reads the backend. Drill mode runs the simulated Exercise Cyclone KESTREL for training.

```bash
npm ci
NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev     # http://localhost:3000
```

In production the app is built by `docker compose` from the repo root (`Dockerfile`, standalone output).
