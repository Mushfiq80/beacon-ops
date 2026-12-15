"""Beacon Ops MCP server (Streamable HTTP, port 8101).

Exposes the operations, intel, geo and docs tools to any MCP client (Claude Desktop, Claude Code,
custom agents). Scope is read + propose: no tool sends a message, publishes a figure or approves
anything. Those actions only exist as human endpoints in the REST API.

Run: python -m mcp_server.server
"""
from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from app.agents import registry, reporting
from app.agents.operations import retrieve_sop
from app.ai.extract import extract
from app.core import db

mcp = FastMCP("beacon-ops", host="0.0.0.0", port=8101)


# ---------------- ops ----------------
@mcp.tool(name="events_list")
def events_list(scope: str = "country", hazard: str | None = None, limit: int = 20) -> list[dict]:
    """List open hazard events. scope: 'country' (near the operating country) or 'global'."""
    where = "status <> 'closed'" + (" and in_roi" if scope == "country" else "")
    params: list = []
    if hazard:
        where += " and hazard=%s"
        params.append(hazard)
    return db.query(f"""select id, name, hazard, severity, status, is_simulation, lat, lon, distance_km, source, updated_at
                        from events where {where} order by severity desc, updated_at desc limit %s""", [*params, min(limit, 100)])


@mcp.tool(name="event_get")
def event_get(event_id: str) -> dict:
    """Event details with damage forecast ranges, proposed allocations and task counts."""
    ev = db.one("select id, name, hazard, severity, status, lat, lon, track, summary, url from events where id=%s", (event_id,))
    if not ev:
        return {"error": "not found"}
    ev["forecasts"] = db.query("""select district, displaced_low, displaced_expected, displaced_high, confidence
                                  from damage_forecasts where event_id=%s order by displaced_expected desc limit 15""", (event_id,))
    ev["tasks"] = db.query("select status, count(*) n from tasks where event_id=%s group by status", (event_id,))
    return ev


@mcp.tool(name="sites_at_risk")
def sites_at_risk() -> list[dict]:
    """Operating sites currently marked at risk or down."""
    return db.query("select id, name, site_type, district, status from sites where status in ('at_risk','down') order by district")


@mcp.tool(name="sop_search")
def sop_search(hazard: str, phase: str = "prepare", site_type: str = "control_room") -> list[dict]:
    """Retrieve SOP clauses for a hazard, phase and site type (with clause IDs to cite)."""
    return retrieve_sop(hazard, phase, site_type, k=5)


@mcp.tool(name="tasks_pending")
def tasks_pending(limit: int = 20) -> list[dict]:
    """Tasks drafted by agents and waiting for a named officer's approval."""
    return db.query("""select id, title, message_en, message_bn, sop_clause, created_at from tasks
                       where status='pending_approval' order by created_at desc limit %s""", (min(limit, 100),))


@mcp.tool(name="approvals_request")
def approvals_request(task_id: str, reason: str) -> dict:
    """Ask a human to review a task. This never sends the message; it only records the request."""
    db.audit("mcp-client", "approval_requested", "task", task_id, {"reason": reason})
    return {"status": "requested", "note": "A named duty officer must approve it in the Beacon Ops UI."}


# ---------------- intel ----------------
@mcp.tool(name="intel_search")
def intel_search(query: str, limit: int = 15) -> list[dict]:
    """Search harvested news, agency, international, video and satellite items."""
    return db.query("""select source_name, source_type, title, url, hazard, districts, published_at from intel_items
                       where title ilike %s or summary ilike %s order by coalesce(published_at, fetched_at) desc limit %s""",
                    (f"%{query}%", f"%{query}%", min(limit, 50)))


@mcp.tool(name="facts_extract")
def facts_extract(text: str) -> dict:
    """Extract hazard, districts and damage figures (with source sentence) from Bangla or English text."""
    return extract(text)


@mcp.tool(name="claims_list")
def claims_list(status: str | None = None, limit: int = 30) -> list[dict]:
    """Damage claims with agreement score and status (ai_verified, conflict, needs_review, human_confirmed...)."""
    sql, p = "select topic, metric, area, value, value_low, value_high, status, agreement, n_sources, analysis from press_claims", []
    if status:
        sql += " where status=%s"
        p.append(status)
    return db.query(sql + " order by updated_at desc limit %s", [*p, min(limit, 100)])


# ---------------- geo / models ----------------
@mcp.tool(name="damage_forecast")
def damage_forecast(event_id: str) -> list[dict]:
    """District-level displacement and housing damage ranges for an event (Open Cat Model v1)."""
    return db.query("""select district, exposed_people, displaced_low, displaced_expected, displaced_high,
                              houses_low, houses_expected, houses_high, confidence, model_version
                       from damage_forecasts where event_id=%s order by displaced_expected desc""", (event_id,))


@mcp.tool(name="allocations_proposed")
def allocations_proposed(event_id: str) -> list[dict]:
    """Proposed resource allocations (boats, relief packs, medical teams, water tankers) awaiting approval."""
    return db.query("select resource, district, quantity, reasoning, status from allocations where event_id=%s order by resource", (event_id,))


@mcp.tool(name="weather_outlook")
def weather_outlook() -> list[dict]:
    """7-day temperature, rain and wind outlook with heatwave / cold wave / heavy rain flags."""
    return db.query("select location, date, tmax, tmin, precip_mm, wind_kmh, flags from weather_outlook where date >= current_date order by location, date")


# ---------------- docs ----------------
@mcp.tool(name="aar_generate")
def aar_generate(event_id: str) -> str:
    """After-action report (Markdown) built from the audit trail."""
    return reporting.after_action(event_id)


@mcp.tool(name="district_risk")
def district_risk(district: str | None = None, hazard: str | None = None, min_level: int = 1, limit: int = 50) -> list[dict]:
    """Live hazard level (0 normal .. 4 severe) per district and hazard across Bangladesh, with the reasons.
    Filter by district name, hazard id (see /v1/hazards) or minimum level."""
    where, params = ["level >= %s"], [min_level]
    if district:
        where.append("lower(district) = lower(%s)")
        params.append(district)
    if hazard:
        where.append("hazard = %s")
        params.append(hazard)
    return db.query(f"""select district, hazard, level, exposure, reasons, updated_at from district_hazard
                        where {' and '.join(where)} order by level desc, exposure desc limit %s""", [*params, min(limit, 500)])


@mcp.tool(name="rivers_status")
def rivers_status() -> list[dict]:
    """GloFAS river discharge at 16 main-river points: now, 3-day trend and status (model data, not FFWC gauges)."""
    return db.query("select id, name, river, districts, now_q, trend_pct, status, fetched_at from river_points order by trend_pct desc")


@mcp.tool(name="agents_status")
def agents_status() -> list[dict]:
    """The 13 agents with their tools and last run."""
    runs = {r["agent_id"]: r for r in db.query("""select distinct on (agent_id) agent_id, status, summary, started_at
                                                  from agent_runs order by agent_id, started_at desc""")}
    return [{**registry.public(a), "last_run": runs.get(a["id"])} for a in registry.AGENTS]


if __name__ == "__main__":
    db.migrate()
    mcp.run(transport="streamable-http")
