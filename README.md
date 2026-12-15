# Beacon Ops – AI for Disaster Operations

**Prepare · Respond · Recover.** *AI proposes, humans decide.* · Team: Late Light Labs · Pilot: Bangladesh (built to work in any country)

Live: **https://beacon.latelightlabs.com** · API docs: `/v1/docs` · MCP: `/mcp`

| Folder | What |
| --- | --- |
| `frontend/` | Next.js web app: National Command console, 64 × 16 district risk matrix, approvals, intel, press verification, agents, copilot |
| `backend/` | FastAPI API, 13 agents on a scheduler, MCP server (16 tools), Postgres schema and tests |
| `deploy/` | `vps-setup.sh`, nginx site, optional Caddyfile |
| `docker-compose.yml` | `web`, `api`, `worker`, `mcp` (+ optional `caddy`, `db`) |

## What it covers

All 64 districts, 16 hazards: cyclone, storm surge, riverine flood, flash flood, waterlogging, river erosion, landslide, lightning, nor'wester, heatwave, cold wave, drought, earthquake, fire, building collapse, boat capsize. Every district gets a live level (Normal, Watch, Advisory, Warning, Severe) every 30 minutes, with the reasons, from Open-Meteo (all 64 district HQs), GloFAS river discharge (16 main-river points), GDACS, USGS, NASA EONET and Bangla + English news. River figures are model data, not FFWC gauges; the baseline exposure is indicative, not an official risk map.

Agents only read and propose. Approving a task, a damage figure, an allocation or a press release needs a named officer and is written to the audit log.

## CI/CD: push to main and it goes live

`.github/workflows/deploy.yml` runs on every push to `main`:

1. **test:** backend pytest (Postgres service, saved real API responses) and frontend lint
2. **build:** Docker images built on GitHub and pushed to `ghcr.io/mushfiq80/beacon-ops-backend` and `beacon-ops-web`
3. **deploy:** SSH to the VPS, `git reset` to the pushed commit, `docker compose pull` + `up -d`, health check

Nothing is compiled on the VPS (it has 1.9 GB RAM and other sites), it only pulls images.

**One-time setup**

- VPS: `git clone https://github.com/Mushfiq80/beacon-ops.git /opt/beacon-ops && cd /opt/beacon-ops && sudo bash deploy/vps-setup.sh beacon.latelightlabs.com you@example.com` (run, fill `DATABASE_URL` in `.env`, run again)
- GitHub → Settings → Secrets and variables → Actions:
  secrets `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY` (a deploy key whose public half is in the VPS `~/.ssh/authorized_keys`);
  variables `PUBLIC_URL=https://beacon.latelightlabs.com`, `DEPLOY_ENABLED=true`
- DNS: `A` record `beacon` → `162.35.99.142` (Cloudflare: DNS only until the certificate is issued, then proxied with SSL mode Full (strict))

The stack: `web` (127.0.0.1:3100), `api` (127.0.0.1:8100), `worker`, `mcp` (127.0.0.1:8101); nginx serves `/` → web, `/v1` `/health` → API, `/mcp` → MCP (token-checked). Other sites on the VPS are untouched.

## Develop

```bash
cd backend && pip install -r requirements.txt && DATABASE_URL=postgresql://... pytest -q && uvicorn app.main:app --reload
cd frontend && npm ci && NEXT_PUBLIC_API_URL=http://localhost:8000 npm run dev
```
