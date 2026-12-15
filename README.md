# Beacon Ops – AI for Disaster Operations

**Prepare · Respond · Recover.** *AI proposes, humans decide.* · Team: Late Light Labs · Pilot: Bangladesh (built to work in any country)

Live: **https://beacon.excapscpsc.com** · API docs: `/v1/docs` · MCP: `/mcp`

| Folder | What |
| --- | --- |
| `frontend/` | Next.js web app: National Command console, 64 × 16 district risk matrix, approvals, intel, press verification, agents, copilot |
| `backend/` | FastAPI API, 13 agents on a scheduler, MCP server (16 tools), Postgres schema and tests |
| `deploy/` | `vps-setup.sh`, nginx site, optional Caddyfile |
| `docker-compose.yml` | `web`, `api`, `worker`, `mcp` (+ optional `caddy`, `db`) |

## What it covers

All 64 districts, 16 hazards: cyclone, storm surge, riverine flood, flash flood, waterlogging, river erosion, landslide, lightning, nor'wester, heatwave, cold wave, drought, earthquake, fire, building collapse, boat capsize. Every district gets a live level (Normal, Watch, Advisory, Warning, Severe) every 30 minutes, with the reasons, from Open-Meteo (all 64 district HQs), GloFAS river discharge (16 main-river points), GDACS, USGS, NASA EONET and Bangla + English news. River figures are model data, not FFWC gauges; the baseline exposure is indicative, not an official risk map.

Agents only read and propose. Approving a task, a damage figure, an allocation or a press release needs a named officer and is written to the audit log.

## Deploy on the VPS (one domain, behind the existing nginx)

1. **DNS:** `A` record `beacon` → `162.35.99.142` on `excapscpsc.com`.
2. **On the VPS:**
   ```bash
   git clone <this repo> beacon-ops && cd beacon-ops
   sudo bash deploy/vps-setup.sh beacon.excapscpsc.com you@example.com   # 1st run: creates .env with random keys, then stops
   nano .env                                                             # DATABASE_URL = Supabase "Session pooler" URI
   sudo bash deploy/vps-setup.sh beacon.excapscpsc.com you@example.com   # 2nd run: builds, nginx site, HTTPS certificate
   docker compose logs -f worker                                         # first scan of all 64 districts
   ```
   Containers listen on `127.0.0.1` only (web 3100, API 8100, MCP 8101; change in `.env` if taken). nginx serves `https://DOMAIN`: `/` → web, `/v1` and `/health` → API, `/mcp` → MCP (token-checked). Other sites on the VPS are untouched.
3. **Update later:** `git pull && docker compose up -d --build`

No nginx on the server: `docker compose --profile caddy up -d --build`. Self-hosted Postgres instead of Supabase: set `DATABASE_URL=postgresql://postgres:<pw>@db:5432/beacon` and add `--profile localdb`.

Run every agent now: `curl -X POST -H "X-Admin-Key: $ADMIN_API_KEY" https://beacon.excapscpsc.com/v1/admin/pipeline`

## Develop

```bash
cd backend && pip install -r requirements.txt && DATABASE_URL=postgresql://... pytest -q && uvicorn app.main:app --reload
cd frontend && npm ci && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```
