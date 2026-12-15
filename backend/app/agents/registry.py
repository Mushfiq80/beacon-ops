"""The 13 Beacon Ops agents: metadata, schedule and entry point.
Every agent reads and proposes. Nothing leaves the system without a named human approver."""
from __future__ import annotations

from app.agents import hazard_watch, intel, national, operations
from app.agents.runtime import run_agent

AGENTS = [
    {"id": "hazard_watch", "name": "Hazard Watch", "phase": "prepare", "every_min": 15, "fn": hazard_watch.run,
     "tools": ["gdacs.alerts", "usgs.earthquakes", "eonet.events", "openmeteo.forecast", "events.open"],
     "description": "Reads GDACS, USGS, NASA EONET and Open-Meteo; opens events and flags those near the country."},
    {"id": "district_risk", "name": "District Risk Scanner", "phase": "prepare", "every_min": 30, "fn": national.scan,
     "tools": ["openmeteo.districts", "glofas.rivers", "events.near", "intel.mentions", "district_hazard.write"],
     "description": "Scores all 64 districts for 16 hazards from weather, river discharge, events and news, with the reasons."},
    {"id": "sop_planner", "name": "SOP Planner", "phase": "prepare", "every_min": 30, "fn": operations.plan,
     "tools": ["sop.search", "sites.risk", "plans.draft"],
     "description": "Finds sites inside the impact radius and drafts SOP-grounded tasks in Bangla and English."},
    {"id": "dispatch", "name": "Dispatch", "phase": "prepare", "every_min": None, "fn": None,
     "tools": ["tasks.propose", "approvals.request", "sms.send (approval-gated)"],
     "description": "Sends a task message only after a named officer approves it."},
    {"id": "intel_harvester", "name": "Intel Harvester", "phase": "respond", "every_min": 30, "fn": intel.harvest,
     "tools": ["rss.fetch", "gdelt.query", "reliefweb.reports", "youtube.search", "intel.store"],
     "description": "Reads Bangla and English news, international reports and video; extracts facts with the source sentence."},
    {"id": "evidence_verifier", "name": "Evidence Verifier", "phase": "respond", "every_min": 10, "fn": operations.verify_reports,
     "tools": ["geo.check", "reports.update"],
     "description": "Checks field reports for relevance, duplicates, location and recency; a person decides."},
    {"id": "satellite_analyst", "name": "Satellite Analyst", "phase": "respond", "every_min": 60, "fn": operations.satellite,
     "tools": ["gibs.layers"], "description": "Prepares NASA GIBS satellite views (cloud, rain, flood) for active events."},
    {"id": "camera_watch", "name": "Camera Watch", "phase": "respond", "every_min": 60, "fn": operations.cameras,
     "tools": ["cameras.near"], "description": "Lists licensed public webcams near events (Windy Webcams key required)."},
    {"id": "damage_forecaster", "name": "Damage Forecaster", "phase": "recover", "every_min": 60, "fn": operations.forecast,
     "tools": ["exposure.overlay", "damage.forecast"],
     "description": "Open Cat Model v1: displaced people and houses damaged per district, as ranges."},
    {"id": "response_optimizer", "name": "Response Optimizer", "phase": "respond", "every_min": 60, "fn": operations.optimise,
     "tools": ["optimize.allocate"], "description": "Proposes boats, relief packs, medical teams and water tankers per district."},
    {"id": "press_verifier", "name": "Press Verifier", "phase": "recover", "every_min": 30, "fn": intel.verify,
     "tools": ["claims.list", "claims.propose"],
     "description": "Groups damage figures across sources, scores agreement, flags conflicts; an officer confirms on the map."},
    {"id": "after_action", "name": "After-Action Reporter", "phase": "recover", "every_min": None, "fn": None,
     "tools": ["events.history", "aar.generate"], "description": "Writes the after-action report from the audit trail on request."},
    {"id": "copilot", "name": "Ask Beacon", "phase": "all", "every_min": None, "fn": None,
     "tools": ["read-only: events, tasks, claims, forecasts, sop.search"],
     "description": "Read-only copilot in Bangla or English that cites the records it used."},
]
BY_ID = {a["id"]: a for a in AGENTS}
PIPELINE = ["hazard_watch", "intel_harvester", "press_verifier", "district_risk", "evidence_verifier", "sop_planner",
            "damage_forecaster", "response_optimizer", "satellite_analyst", "camera_watch"]


def run(agent_id: str, trigger: str = "manual") -> dict:
    a = BY_ID[agent_id]
    if not a["fn"]:
        return {"agent": agent_id, "status": "ok", "summary": ["on-demand agent; call its API endpoint"]}
    return run_agent(agent_id, a["fn"], trigger)


def run_pipeline(trigger: str = "manual") -> list[dict]:
    return [run(a, trigger) for a in PIPELINE]


def public(a: dict) -> dict:
    return {k: v for k, v in a.items() if k != "fn"}
