"""REST API (/v1) for the Beacon Ops frontend.

Read endpoints are public (the data is public-feed derived). Every action that changes the
world records the named human who took it: approving a task, confirming a damage figure,
approving an allocation or a press release. Agents never call these endpoints.
"""
from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field

from app.agents import national, registry, reporting
from app.ai.extract import detect_districts, detect_hazard
from app.config import settings
from app.core import db

router = APIRouter(prefix="/v1")


def require_admin(x_admin_key: str = Header(default="")) -> None:
    if not settings.admin_api_key or x_admin_key != settings.admin_api_key:
        raise HTTPException(401, "Admin key required (X-Admin-Key)")


class Decision(BaseModel):
    reviewer: str = Field(min_length=2, max_length=80, description="Named human taking the decision")
    note: str | None = None


class ClaimReview(Decision):
    decision: Literal["confirm", "correct", "reject"]
    value: float | None = None


class ReportIn(BaseModel):
    text: str = Field(min_length=5, max_length=4000)
    channel: str = "web"
    reporter: str | None = None
    lat: float | None = None
    lon: float | None = None
    event_id: str | None = None
    photo_url: str | None = None


class ReportReview(Decision):
    verdict: Literal["verified", "unsure", "rejected"]


class Ask(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    lang: Literal["en", "bn"] = "en"


class PressIn(BaseModel):
    topic: str


# ------------------------------ overview ------------------------------
@router.get("/overview")
def overview():
    roi = db.query("""select id, name, hazard, severity, status, is_simulation, lat, lon, distance_km, source, updated_at
                      from events where in_roi and status <> 'closed' order by is_simulation, severity desc, updated_at desc limit 20""")
    counts = db.one("""select
        (select count(*) from events where status <> 'closed') events_open,
        (select count(*) from events where in_roi and status <> 'closed' and not is_simulation) events_country,
        (select count(*) from tasks where status='pending_approval') tasks_pending,
        (select count(*) from tasks where status='sent') tasks_sent,
        (select count(*) from field_reports where verdict='pending') reports_pending,
        (select count(*) from intel_items where fetched_at > now() - interval '24 hours') intel_24h,
        (select count(*) from press_claims where status in ('conflict','needs_review','ai_verified','unsure')) claims_to_review,
        (select count(*) from press_claims where status='human_confirmed') claims_confirmed,
        (select count(*) from agent_runs where started_at > now() - interval '24 hours') agent_runs_24h,
        (select coalesce(sum(displaced_low),0) from damage_forecasts f join events e on e.id=f.event_id where e.status <> 'closed' and not e.is_simulation) displaced_low,
        (select coalesce(sum(displaced_expected),0) from damage_forecasts f join events e on e.id=f.event_id where e.status <> 'closed' and not e.is_simulation) displaced_expected,
        (select coalesce(sum(displaced_high),0) from damage_forecasts f join events e on e.id=f.event_id where e.status <> 'closed' and not e.is_simulation) displaced_high,
        (select max(finished_at) from agent_runs where status <> 'running') last_agent_run""")
    return {"country": settings.country_name, "events": roi, "counts": counts}


# ------------------------------ events ------------------------------
@router.get("/events")
def events(scope: Literal["country", "global", "all"] = "country", hazard: str | None = None,
           include_closed: bool = False, limit: int = Query(200, le=500)):
    where = ["true"]
    params: list = []
    if scope == "country":
        where.append("in_roi")
    if not include_closed:
        where.append("status <> 'closed'")
    if hazard:
        where.append("hazard = %s")
        params.append(hazard)
    params.append(limit)
    return db.query(f"""select id, source, name, hazard, is_simulation, status, severity, alert_level, country, iso3, lat, lon,
                          in_roi, distance_km, magnitude, magnitude_unit, track, url, summary, started_at, updated_at
                        from events where {' and '.join(where)} order by in_roi desc, severity desc, updated_at desc limit %s""", params)


@router.get("/events/{event_id}")
def event(event_id: str):
    ev = db.one("select * from events where id=%s", (event_id,))
    if not ev:
        raise HTTPException(404, "event not found")
    ev.pop("raw", None)
    ev["forecasts"] = db.query("select * from damage_forecasts where event_id=%s order by displaced_expected desc", (event_id,))
    ev["allocations"] = db.query("select * from allocations where event_id=%s order by resource, quantity desc", (event_id,))
    ev["tasks"] = db.query("select * from tasks where event_id=%s order by created_at desc", (event_id,))
    ev["claims"] = db.query("select * from press_claims where event_id=%s order by metric", (event_id,))
    return ev


@router.get("/events/{event_id}/after-action", response_class=PlainTextResponse)
def after_action(event_id: str):
    try:
        return reporting.after_action(event_id)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@router.get("/outlook")
def outlook():
    return db.query("select * from weather_outlook where date >= current_date - 1 order by location, date")


@router.get("/districts")
def districts():
    return db.query("select * from districts order by name")


# ------------------------------ national (all districts x all hazards) ------------------------------
@router.get("/hazards")
def hazards_catalogue():
    from app.data.hazards import LEVELS, catalogue
    return {"hazards": catalogue(), "levels": {k: {"en": v[0], "bn": v[1]} for k, v in LEVELS.items()}}


@router.get("/national")
def national_snapshot():
    snap = national.snapshot()
    snap["rivers"] = db.query("""select id, name, river, lat, lon, districts, now_q, pmax, fmax, trend_pct, status, series, fetched_at
                                 from river_points order by status = 'alert' desc, trend_pct desc""")
    lv = [d["max_level"] for d in snap["districts"]]
    snap["summary"] = {"districts": len(lv), "severe": lv.count(4), "warning": lv.count(3), "advisory": lv.count(2),
                       "watch": lv.count(1), "normal": lv.count(0),
                       "rivers_rising": sum(1 for r in snap["rivers"] if r["status"] in ("rising", "alert"))}
    return snap


@router.get("/gibs")
def gibs():
    from app.connectors.national import gibs_layers
    return {"layers": gibs_layers()}


@router.get("/national/districts/{name}")
def district_detail(name: str):
    d = db.one("select * from districts where lower(name)=lower(%s)", (name,))
    if not d:
        raise HTTPException(404, "district not found")
    from app.data.gazetteer import BN
    n = d["name"]
    d["bn"] = BN.get(n, n)
    d["hazards"] = db.query("select hazard, level, exposure, reasons, updated_at from district_hazard where district=%s order by level desc, exposure desc", (n,))
    d["weather"] = db.one("select * from district_weather where district=%s", (n,))
    d["rivers"] = db.query("select * from river_points where %s = any(districts)", (n,))
    d["intel"] = db.query("""select id, source_name, title, url, hazard, lang, published_at from intel_items where %s = any(districts)
                             order by coalesce(published_at, fetched_at) desc limit 20""", (n,))
    d["sites"] = db.query("select * from sites where district=%s", (n,))
    d["tasks"] = db.query("""select t.id, t.title, t.status, t.created_at from tasks t join sites s on s.id = t.site_id
                            where s.district=%s order by t.created_at desc limit 10""", (n,))
    return d


@router.get("/sites")
def sites():
    return db.query("select * from sites order by site_type, name")


# ------------------------------ tasks (dispatch) ------------------------------
@router.get("/tasks")
def tasks(status: str | None = None, event_id: str | None = None, limit: int = Query(200, le=500)):
    q, p = "select t.*, s.name site_name, s.district from tasks t left join sites s on s.id=t.site_id where true", []
    if status:
        q += " and t.status=%s"
        p.append(status)
    if event_id:
        q += " and t.event_id=%s"
        p.append(event_id)
    return db.query(q + " order by t.created_at desc limit %s", [*p, limit])


def _task_decision(task_id: str, d: Decision, status: str):
    row = db.one("update tasks set status=%s, approved_by=%s, approved_at=now() where id=%s and status='pending_approval' returning *",
                 (status, d.reviewer, task_id))
    if not row:
        raise HTTPException(409, "Task not found or already decided")
    db.audit(d.reviewer, f"task_{status}", "task", task_id, {"event_id": row["event_id"], "note": d.note,
             "delivery": "queued (no SMS gateway configured)" if status == "sent" else None})
    return row


@router.post("/tasks/{task_id}/approve")
def approve_task(task_id: str, d: Decision):
    return _task_decision(task_id, d, "sent")


@router.post("/tasks/{task_id}/reject")
def reject_task(task_id: str, d: Decision):
    return _task_decision(task_id, d, "rejected")


# ------------------------------ field reports ------------------------------
@router.get("/reports")
def reports(verdict: str | None = None, limit: int = Query(200, le=500)):
    q, p = "select * from field_reports", []
    if verdict:
        q += " where verdict=%s"
        p.append(verdict)
    return db.query(q + " order by received_at desc limit %s", [*p, limit])


@router.post("/reports")
def submit_report(r: ReportIn):
    row = db.one("""insert into field_reports(event_id, channel, reporter, text_original, lat, lon, photo_url, hazard, district)
                    values (%s,%s,%s,%s,%s,%s,%s,%s,%s) returning *""",
                 (r.event_id, r.channel, r.reporter, r.text, r.lat, r.lon, r.photo_url, detect_hazard(r.text),
                  (detect_districts(r.text) or [None])[0]))
    return row


@router.post("/reports/{report_id}/review")
def review_report(report_id: str, rv: ReportReview):
    row = db.one("update field_reports set verdict=%s, reviewed_by=%s, reviewed_at=now() where id=%s returning *",
                 (rv.verdict, rv.reviewer, report_id))
    if not row:
        raise HTTPException(404, "report not found")
    db.audit(rv.reviewer, f"report_{rv.verdict}", "field_report", report_id, {"event_id": row["event_id"], "note": rv.note})
    return row


# ------------------------------ intel ------------------------------
@router.get("/intel")
def intel_list(source_type: str | None = None, q: str | None = None, event_id: str | None = None, limit: int = Query(100, le=300)):
    sql, p = """select id, source_type, source_name, url, title, summary, lang, hazard, districts, event_id, credibility,
                       facts, published_at, fetched_at from intel_items where true""", []
    if source_type:
        sql += " and source_type=%s"
        p.append(source_type)
    if event_id:
        sql += " and event_id=%s"
        p.append(event_id)
    if q:
        sql += " and (title ilike %s or summary ilike %s)"
        p += [f"%{q}%", f"%{q}%"]
    return db.query(sql + " order by coalesce(published_at, fetched_at) desc limit %s", [*p, limit])


# ------------------------------ press verification ------------------------------
@router.get("/claims")
def claims(status: str | None = None, topic: str | None = None, limit: int = Query(200, le=500)):
    sql, p = "select c.*, d.lat, d.lon from press_claims c left join districts d on d.name=c.area where true", []
    if status:
        sql += " and c.status=%s"
        p.append(status)
    if topic:
        sql += " and c.topic=%s"
        p.append(topic)
    rows = db.query(sql + " order by c.updated_at desc limit %s", [*p, limit])
    ids = [r["id"] for r in rows]
    srcs = db.query("""select cs.claim_id, cs.value, cs.quote, cs.weight, i.source_name, i.source_type, i.url, i.published_at
                       from claim_sources cs join intel_items i on i.id=cs.intel_id where cs.claim_id = any(%s)
                       order by cs.weight desc""", (ids,)) if ids else []
    by: dict = {}
    for s in srcs:
        by.setdefault(s["claim_id"], []).append(s)
    for r in rows:
        r["sources"] = by.get(r["id"], [])
    return rows


@router.post("/claims/{claim_id}/review")
def review_claim(claim_id: str, rv: ClaimReview):
    status = {"confirm": "human_confirmed", "correct": "human_confirmed", "reject": "rejected"}[rv.decision]
    if rv.decision == "correct" and rv.value is None:
        raise HTTPException(422, "A corrected value is required")
    row = db.one("""update press_claims set status=%s, confirmed_by=%s, confirmed_at=now(),
                      confirmed_value=case when %s = 'correct' then %s else value end where id=%s returning *""",
                 (status, rv.reviewer, rv.decision, rv.value, claim_id))
    if not row:
        raise HTTPException(404, "claim not found")
    db.audit(rv.reviewer, f"claim_{rv.decision}", "press_claim", claim_id,
             {"event_id": row["event_id"], "value": row["confirmed_value"], "note": rv.note})
    return row


@router.get("/press-releases")
def press_releases():
    return db.query("select * from press_releases order by created_at desc limit 50")


@router.post("/press-releases")
def draft_press(p: PressIn):
    try:
        return reporting.draft_press_release(p.topic)
    except ValueError as e:
        raise HTTPException(409, str(e)) from e


@router.post("/press-releases/{pr_id}/approve")
def approve_press(pr_id: str, d: Decision):
    row = db.one("update press_releases set status='approved', approved_by=%s where id=%s and status='draft' returning *",
                 (d.reviewer, pr_id))
    if not row:
        raise HTTPException(409, "not found or already approved")
    db.audit(d.reviewer, "press_release_approved", "press_release", pr_id, {"topic": row["topic"]})
    return row


# ------------------------------ forecasts & allocations ------------------------------
@router.get("/forecasts")
def forecasts(event_id: str | None = None):
    sql = """select f.*, d.lat, d.lon, e.name event_name, e.is_simulation from damage_forecasts f
             join districts d on d.name=f.district join events e on e.id=f.event_id where e.status <> 'closed'"""
    p: list = []
    if event_id:
        sql += " and f.event_id=%s"
        p.append(event_id)
    return db.query(sql + " order by f.displaced_expected desc limit 300", p)


@router.get("/allocations")
def allocations(event_id: str | None = None):
    sql, p = "select * from allocations where true", []
    if event_id:
        sql += " and event_id=%s"
        p.append(event_id)
    return db.query(sql + " order by resource, quantity desc", p)


@router.post("/allocations/{alloc_id}/{action}")
def decide_allocation(alloc_id: str, action: Literal["approve", "reject"], d: Decision):
    st = "approved" if action == "approve" else "rejected"
    row = db.one("update allocations set status=%s, approved_by=%s where id=%s and status='proposed' returning *",
                 (st, d.reviewer, alloc_id))
    if not row:
        raise HTTPException(409, "not found or already decided")
    db.audit(d.reviewer, f"allocation_{st}", "allocation", alloc_id, {"event_id": row["event_id"]})
    return row


# ------------------------------ agents & sources ------------------------------
@router.get("/agents")
def agents():
    stats = {r["agent_id"]: r for r in db.query("""select agent_id, count(*) filter (where started_at > now() - interval '24 hours') runs_24h,
                 max(started_at) last_run, (array_agg(status order by started_at desc))[1] last_status,
                 (array_agg(summary order by started_at desc))[1] last_summary,
                 avg(extract(epoch from finished_at - started_at)) avg_seconds
               from agent_runs group by agent_id""")}
    out = []
    for a in registry.AGENTS:
        x = registry.public(a)
        x.update(stats.get(a["id"], {}))
        out.append(x)
    return out


@router.get("/agents/runs")
def agent_runs(agent: str | None = None, limit: int = Query(50, le=200)):
    sql, p = "select * from agent_runs", []
    if agent:
        sql += " where agent_id=%s"
        p.append(agent)
    return db.query(sql + " order by started_at desc limit %s", [*p, limit])


@router.get("/sources")
def sources():
    return db.query("select * from source_status order by source_id")


@router.get("/audit")
def audit(limit: int = Query(100, le=500)):
    return db.query("select * from audit_log order by at desc limit %s", (limit,))


@router.post("/copilot/ask")
def copilot(a: Ask):
    return reporting.ask(a.question, a.lang)


# ------------------------------ admin ------------------------------
@router.post("/admin/agents/{agent_id}/run", dependencies=[Depends(require_admin)])
def run_agent(agent_id: str):
    if agent_id not in registry.BY_ID:
        raise HTTPException(404, "unknown agent")
    return registry.run(agent_id, "manual")


@router.post("/admin/pipeline", dependencies=[Depends(require_admin)])
def run_pipeline():
    return registry.run_pipeline("manual")
