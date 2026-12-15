# Beacon Ops – Backend

**AI for Disaster Operations.** Prepare · Respond · Recover. *AI proposes, humans decide.*

Part of the Beacon Ops monorepo (see the root README for deployment) · Live: https://beacon.latelightlabs.com · Team: Late Light Labs

## What runs

| Service | What it does |
| --- | --- |
| `api` | FastAPI `/v1` REST API for the frontend; runs DB migrations and seeds reference data on start |
| `worker` | Scheduler that runs the 13-agent pipeline (every 10–60 min per agent) |
| `mcp` | MCP server (Streamable HTTP) with 16 read/propose tools for Claude Desktop, Claude Code or other agents |
| `web` | The Next.js app (in `../frontend`) |
| `db` *(optional profile)* | Local Postgres if you do not use Supabase |

## Live data sources

| Source | Data | Key needed |
| --- | --- | --- |
| GDACS | Global cyclone, flood, earthquake, drought, wildfire, volcano alerts | No |
| USGS | Earthquakes M4.5+ (last 7 days) | No |
| NASA EONET | Open natural events incl. tropical cyclone tracks | No |
| Open-Meteo | 30 days past + 7-day forecast for **all 64 district HQs** (one request): rain, max/min, feels-like, gusts, CAPE | No |
| GloFAS (Open-Meteo flood API) | River discharge at 16 main-river points (Brahmaputra, Jamuna, Teesta, Dharla, Ganges, Padma, Meghna, Surma, Kushiyara, Old Brahmaputra, Tentulia) | No |
| Prothom Alo, Jago News, Dhaka Post, Google News (Bangla); Daily Star, TBS, BSS, Google News, UN News (English) | News RSS, disaster items only, classified into 16 hazards and geolocated to districts | No |
| GDELT | Global news index for the country | No |
| ReliefWeb | Humanitarian reports | Approved appname |
| YouTube Data API | Bangla news videos | API key |
| Windy Webcams | Licensed public webcams near events | API key |
| NASA GIBS / Worldview | Satellite views per event (cloud, rain, flood) | No |

BMD and FFWC bulletins are planned through a data-sharing agreement; the connectors are designed to add them.

## National coverage: 64 districts × 16 hazards

The **District Risk Scanner** (every 30 min) gives every district a live level for every hazard:
0 Normal · 1 Watch · 2 Advisory · 3 Warning · 4 Severe, each with the reasons that produced it.

| Hazard | Driver |
| --- | --- |
| Cyclone, storm surge | Storm position/track distance (GDACS, EONET) for coastal districts; gale-force gusts |
| Riverine flood, river erosion | GloFAS discharge trend at the river point serving the district |
| Flash flood, waterlogging | Heavy rain ≥44 / ≥89 mm/day (BMD bands) on haor, hill-foot and urban districts |
| Landslide | 3-day rain ≥60 / ≥100 / ≥200 mm in the Chattogram hill districts |
| Lightning, nor'wester | CAPE and gusts with rain |
| Heatwave, cold wave | BMD bands (36/38/40 °C max; 10/8/6 °C min) |
| Drought / dry spell | 30-day rain under 10 mm with heat, in dry-prone districts (indicator only) |
| Earthquake | Estimated intensity from USGS/GDACS magnitude and distance |
| Fire, building collapse, boat capsize | Geolocated Bangla/English news (plus gusts for boats) |

Each cell also carries an indicative **baseline exposure** (0–3) from public hazard profiles (coastal belt, hill tracts, haor, char lands, Barind, BNBC seismic zones). It is not an official risk map.

API: `GET /v1/national` (all districts + rivers + summary), `GET /v1/national/districts/{name}`, `GET /v1/hazards`, `GET /v1/gibs`.

## The 13 agents

Hazard Watch · District Risk Scanner · SOP Planner · Dispatch · Intel Harvester · Evidence Verifier · Satellite Analyst · Camera Watch · Damage Forecaster (Open Cat Model v1) · Response Optimizer · Press Verifier · After-Action Reporter · Ask Beacon.
Every run is logged in `agent_runs` (trigger, tools, model, items, outcome).

**Human gate.** Agents only read and propose. Approving a task, confirming or correcting a damage figure, approving an allocation or a press release are REST actions that require a named reviewer and are written to `audit_log`. A press release can only include human-confirmed figures.

**AI.** Fact extraction (Bangla + English) uses deterministic rules with the exact source sentence. If `LLM_PROVIDER` is set (Gemini, Groq, OpenAI, OpenRouter or local Ollama), the LLM output is accepted only when its numbers appear in the quoted source text. Untrusted text is wrapped and never treated as instructions.

## Deploy

See the root `README.md`: one `deploy/vps-setup.sh` runs the web app, API, worker and MCP server together.

## MCP

Add to Claude Desktop / Claude Code as a remote MCP server: `https://beacon.latelightlabs.com/mcp` with header `Authorization: Bearer <MCP_TOKEN>`.
Tools: `events_list`, `event_get`, `sites_at_risk`, `sop_search`, `tasks_pending`, `approvals_request`, `intel_search`, `facts_extract`, `claims_list`, `damage_forecast`, `allocations_proposed`, `weather_outlook`, `aar_generate`, `district_risk`, `rivers_status`, `agents_status`.

## Develop and test

```bash
pip install -r requirements.txt
export DATABASE_URL=postgresql://postgres:postgres@localhost:5432/beacon
pytest -q                     # end-to-end on real saved API responses (tests/fixtures), no network
uvicorn app.main:app --reload # http://localhost:8000/v1/docs
python -m app.scheduler       # agents
```

## Layout

```
app/
  main.py, config.py, scheduler.py, seed.py
  api/routes.py            REST API (/v1)
  agents/                  registry, runtime (run log), hazard_watch, intel (harvester + press verifier),
                           operations (planner, forecaster, optimizer, evidence, satellite, cameras), reporting
  connectors/              hazards (GDACS, USGS, EONET, Open-Meteo), news (RSS, GDELT, ReliefWeb, YouTube)
  ai/                      llm (provider-neutral), extract (Bangla + English facts)
  core/                    db (Postgres + migrations), geo
  data/gazetteer.py        64 districts with Bangla names and spelling variants
  migrations/              001 core schema · 002 reference data · 003 PostGIS/pgvector when available
mcp_server/server.py       MCP tools
deploy/Caddyfile           HTTPS + bearer-protected /mcp
docs/BRD.md
```

Reference data: district centroids from geoBoundaries ADM2 (CC BY 4.0); population estimates are approximate (2022 census division totals spread by area); sites are approximate reference locations, not an official register; SOP clauses are templates to be replaced with the agency's own SOPs.

*Steady light for uncertain hours.*
