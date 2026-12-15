"""Operational agents: SOP Planner, Dispatch drafting, Damage Forecaster (Open Cat Model v1),
Response Optimizer, Evidence Verifier, Satellite Analyst and Camera Watch."""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from app.agents.runtime import Run
from app.ai import llm
from app.ai.extract import detect_districts, detect_hazard
from app.config import settings
from app.connectors.base import get, mark_error, mark_ok
from app.core import db, geo
from app.data.gazetteer import BN

OPERATIONAL = ("cyclone", "flood", "heatwave", "coldwave", "landslide", "earthquake")
# impact radius (km) by hazard and severity 1..5
RADIUS = {
    "cyclone": [150, 220, 300, 380, 450], "flood": [80, 120, 160, 200, 250], "earthquake": [60, 100, 150, 220, 300],
    "landslide": [40, 60, 80, 100, 120], "heatwave": [250, 300, 350, 400, 450], "coldwave": [250, 300, 350, 400, 450],
}


def active_events(min_sev: int = 2) -> list[dict]:
    return db.query("""select * from events where in_roi and status <> 'closed' and hazard = any(%s) and severity >= %s
                       order by is_simulation, severity desc, updated_at desc""", (list(OPERATIONAL), min_sev))


def _points(ev: dict) -> list[tuple[float, float]]:
    pts = [(p[1], p[0]) for p in (ev.get("track") or []) if len(p) >= 2]
    if ev.get("lat") is not None:
        pts.append((ev["lat"], ev["lon"]))
    return pts


def min_dist(ev: dict, lat: float, lon: float) -> float:
    pts = _points(ev)
    return min((geo.haversine_km(lat, lon, a, b) for a, b in pts), default=1e9)


# ------------------------------ SOP Planner ------------------------------
def retrieve_sop(hazard: str, phase: str, site_type: str, k: int = 3) -> list[dict]:
    q = f"{hazard} {phase} {site_type.replace('_', ' ')}"
    return db.query("""select id, clause, title, content, ts_rank(tsv, plainto_tsquery('english', %s)) as score
                       from sop_chunks where (hazard = %s or hazard is null) and (phase in (%s,'all'))
                         and (site_type in (%s,'all'))
                       order by (hazard = %s) desc nulls last, score desc limit %s""",
                    (q, hazard, phase, site_type, hazard, k))


BN_TEMPLATES = {
    "cyclone": "সতর্কবার্তা: {event} ঘূর্ণিঝড়ের কারণে {district} জেলায় ঝুঁকি রয়েছে। আশ্রয়কেন্দ্র প্রস্তুত রাখুন এবং নির্দেশনা অনুযায়ী মানুষকে নিরাপদ স্থানে সরিয়ে নিন। — জেলা নিয়ন্ত্রণ কক্ষ",
    "flood": "সতর্কবার্তা: {district} জেলায় বন্যার ঝুঁকি। নৌকা ও আশ্রয়কেন্দ্র প্রস্তুত রাখুন, নিচু এলাকার মানুষকে সরিয়ে নিন। — জেলা নিয়ন্ত্রণ কক্ষ",
    "heatwave": "সতর্কবার্তা: {district} এলাকায় তাপপ্রবাহ। পর্যাপ্ত পানি পান করুন, দুপুরে রোদে কাজ এড়িয়ে চলুন। — জেলা নিয়ন্ত্রণ কক্ষ",
    "coldwave": "সতর্কবার্তা: {district} এলাকায় শৈত্যপ্রবাহ। শিশু ও বয়স্কদের গরম কাপড় দিন, দরিদ্র পরিবারে কম্বল বিতরণ করুন। — জেলা নিয়ন্ত্রণ কক্ষ",
    "landslide": "সতর্কবার্তা: {district} পাহাড়ি এলাকায় ভূমিধসের ঝুঁকি। পাহাড়ের ঢালে বসবাসকারীদের নিরাপদ আশ্রয়ে সরিয়ে নিন। — জেলা নিয়ন্ত্রণ কক্ষ",
    "earthquake": "সতর্কবার্তা: {district} এলাকায় ভূমিকম্পের পর ভবন পরীক্ষা করুন, উদ্ধার দল প্রস্তুত রাখুন। — জেলা নিয়ন্ত্রণ কক্ষ",
}


def plan(r: Run) -> None:
    r.tool("sop.search")
    r.tool("sites.risk")
    created = 0
    for ev in active_events():
        radius = RADIUS[ev["hazard"]][ev["severity"] - 1]
        sites = db.query("select * from sites")
        at_risk = [(s, min_dist(ev, s["lat"], s["lon"])) for s in sites]
        at_risk = sorted([x for x in at_risk if x[1] <= radius], key=lambda x: x[1])[:12]
        for s, dist in at_risk:
            db.execute("update sites set status='at_risk' where id=%s and status='normal'", (s["id"],))
            phase = "prepare" if ev["status"] in ("watch", "warning") else "respond"
            for sop in retrieve_sop(ev["hazard"], phase, s["site_type"], k=2):
                title = f"{sop['title']}: {s['name']}"
                en = (f"{ev['name']}: {s['district']} is about {dist:.0f} km from the hazard. {sop['content']} "
                      f"Reply DONE when complete.")
                bn = BN_TEMPLATES[ev["hazard"]].format(event=ev["name"].split(":")[0], district=BN.get(s["district"], s["district"]))
                reasoning = f"Site within {radius} km impact radius (severity {ev['severity']}); SOP clause {sop['clause']} retrieved for {ev['hazard']}/{phase}."
                if llm.available():
                    txt = llm.complete_json(
                        "Rewrite an emergency task message for a district control room. Keep facts, be short and clear. "
                        "Return JSON {\"en\": str, \"bn\": str} with a Bangla version for SMS (under 300 characters).",
                        f"<source>Event: {ev['name']}\nSite: {s['name']}\nInstruction: {sop['content']}</source>")
                    if isinstance(txt, dict) and txt.get("en"):
                        en, bn = txt["en"], txt.get("bn") or bn
                due = datetime.now(timezone.utc) + timedelta(hours=6 if phase == "prepare" else 2)
                row = db.one("""insert into tasks(event_id, site_id, title, message_en, message_bn, channel, sop_clause, reasoning, due_at)
                                values (%s,%s,%s,%s,%s,%s,%s,%s,%s) on conflict (event_id, site_id, title) do nothing returning id""",
                             (ev["id"], s["id"], title, en, bn, "sms", sop["clause"], reasoning, due))
                created += 1 if row else 0
    r.items = created
    r.note(f"{created} new tasks drafted and waiting for approval")
    r.needs_approval = created > 0


# ------------------------ Damage Forecaster (Open Cat Model v1) ------------------------
# Transparent parametric model: exposure = district population x distance decay; displacement
# and housing-damage rates by hazard and severity; ranges reflect model uncertainty.
RATES = {  # displaced share of exposed population, houses damaged per displaced person
    "cyclone": ([0.002, 0.008, 0.02, 0.05, 0.10], 0.22), "flood": ([0.003, 0.01, 0.03, 0.06, 0.12], 0.18),
    "earthquake": ([0.0005, 0.002, 0.008, 0.02, 0.05], 0.30), "landslide": ([0.0005, 0.001, 0.003, 0.006, 0.01], 0.25),
}
MODEL = "open-cat-parametric-v1"


def forecast(r: Run) -> None:
    r.tool("exposure.overlay")
    r.tool("damage.forecast")
    n = 0
    districts = db.query("select * from districts")
    for ev in active_events():
        if ev["hazard"] not in RATES:
            continue
        radius = RADIUS[ev["hazard"]][ev["severity"] - 1]
        rate, house_ratio = RATES[ev["hazard"]]
        base = rate[ev["severity"] - 1]
        for d in districts:
            dist = min_dist(ev, d["lat"], d["lon"])
            if dist > radius:
                continue
            decay = math.exp(-((dist / (radius * 0.6)) ** 2))
            exposed = int(d["population_est"] * decay)
            exp_disp = exposed * base
            conf = round(0.35 + 0.1 * (ev["source"] in ("gdacs", "eonet")) + 0.05 * min(len(ev.get("track") or []), 4), 2)
            db.execute("""insert into damage_forecasts(event_id,district,exposed_people,displaced_low,displaced_expected,displaced_high,
                            houses_low,houses_expected,houses_high,confidence,model_version)
                          values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                          on conflict (event_id,district,model_version) do update set exposed_people=excluded.exposed_people,
                            displaced_low=excluded.displaced_low, displaced_expected=excluded.displaced_expected,
                            displaced_high=excluded.displaced_high, houses_low=excluded.houses_low,
                            houses_expected=excluded.houses_expected, houses_high=excluded.houses_high,
                            confidence=excluded.confidence, created_at=now()""",
                       (ev["id"], d["name"], exposed, int(exp_disp * 0.5), int(exp_disp), int(exp_disp * 2.2),
                        int(exp_disp * house_ratio * 0.5), int(exp_disp * house_ratio), int(exp_disp * house_ratio * 2.2),
                        conf, MODEL))
            n += 1
    r.items = n
    r.note(f"{n} district forecasts (ranges) written")


# ------------------------------ Response Optimizer ------------------------------
STOCK = {"rescue_boats": 120, "relief_packs": 50000, "medical_teams": 40, "water_tankers": 30}
PER_UNIT = {"rescue_boats": 1500, "relief_packs": 4, "medical_teams": 8000, "water_tankers": 12000}  # people served per unit


def optimise(r: Run) -> None:
    r.tool("optimize.allocate")
    n = 0
    for ev in active_events():
        fc = db.query("""select district, displaced_expected from damage_forecasts where event_id=%s and model_version=%s
                         and displaced_expected > 0 order by displaced_expected desc limit 12""", (ev["id"], MODEL))
        total = sum(f["displaced_expected"] for f in fc)
        if not total:
            continue
        for res, stock in STOCK.items():
            need = {f["district"]: math.ceil(f["displaced_expected"] / PER_UNIT[res]) for f in fc}
            demand = sum(need.values())
            alloc = need if demand <= stock else {k: int(stock * v / demand) for k, v in need.items()}
            # largest remainder so the stock is fully used when it is the constraint
            if demand > stock:
                left = stock - sum(alloc.values())
                for k in sorted(need, key=lambda k: -(stock * need[k] / demand - alloc[k]))[:left]:
                    alloc[k] += 1
            for district, q in alloc.items():
                if q <= 0:
                    continue
                why = (f"Expected displaced {next(f['displaced_expected'] for f in fc if f['district'] == district):,} "
                       f"(model range); 1 {res.replace('_', ' ')[:-1]} per {PER_UNIT[res]:,} people; "
                       + ("stock sufficient" if demand <= stock else f"stock-limited: {stock} available for {demand} needed"))
                db.execute("""insert into allocations(event_id,resource,district,quantity,reasoning) values (%s,%s,%s,%s,%s)
                              on conflict (event_id,resource,district) do update set quantity=excluded.quantity,
                                reasoning=excluded.reasoning where allocations.status='proposed'""",
                           (ev["id"], res, district, q, why))
                n += 1
    r.items = n
    r.note(f"{n} allocations proposed for approval")
    r.needs_approval = n > 0


# ------------------------------ Evidence Verifier ------------------------------
def verify_reports(r: Run) -> None:
    r.tool("geo.check")
    r.tool("reports.update")
    rows = db.query("select * from field_reports where verdict='pending' and coalesce(checks->>'ai','') = '' limit 200")
    for fr in rows:
        text = fr["text_original"]
        hazard = detect_hazard(text)
        districts = detect_districts(text)
        checks = {}
        checks["relevant"] = "pass" if hazard else "unsure"
        dup = db.one("""select id from field_reports where id <> %s and received_at > now() - interval '12 hours'
                        and lower(text_original) = lower(%s) limit 1""", (fr["id"], text))
        checks["duplicate"] = "fail" if dup else "pass"
        if fr["lat"] is not None and districts:
            d = db.one("select lat, lon from districts where name=%s", (districts[0],))
            checks["location"] = "pass" if d and geo.haversine_km(fr["lat"], fr["lon"], d["lat"], d["lon"]) < 80 else "fail"
        else:
            checks["location"] = "pass" if (districts or fr["lat"] is not None) else "unsure"
        age_h = (datetime.now(timezone.utc) - fr["received_at"]).total_seconds() / 3600
        checks["recent"] = "pass" if age_h < 48 else "fail"
        score = sum({"pass": 1, "unsure": 0.4, "fail": 0}[v] for v in checks.values()) / 4
        suggestion = "verified" if score >= 0.85 and checks["duplicate"] == "pass" else "rejected" if score < 0.4 else "unsure"
        checks["ai"] = suggestion
        note = f"AI suggests '{suggestion}' ({score:.0%}). Hazard: {hazard or 'unclear'}; place: {', '.join(districts) or 'not found'}."
        db.execute("""update field_reports set checks=%s, hazard=%s, district=coalesce(district,%s), confidence=%s, ai_note=%s
                      where id=%s""", (checks, hazard, districts[0] if districts else None, round(score, 2), note, fr["id"]))
        r.items += 1
    r.note(f"{r.items} reports checked; a person makes the final call")
    r.needs_approval = r.items > 0


# ------------------------------ Satellite Analyst ------------------------------
GIBS_LAYERS = {
    "cyclone": ["Himawari_AHI_Band13_Clean_Infrared", "IMERG_Precipitation_Rate"],
    "flood": ["VIIRS_NOAA20_Flood_3-Day", "MODIS_Combined_Flood_3-Day"],
    "landslide": ["IMERG_Precipitation_Rate"],
    "heatwave": ["MODIS_Terra_Land_Surface_Temp_Day"],
    "earthquake": ["VIIRS_SNPP_DayNightBand_At_Sensor_Radiance"],
}


def satellite(r: Run) -> None:
    r.tool("gibs.layers")
    n = 0
    for ev in active_events():
        layers = GIBS_LAYERS.get(ev["hazard"], [])
        if not layers:
            continue
        day = datetime.now(timezone.utc).date().isoformat()
        url = f"https://worldview.earthdata.nasa.gov/?l={','.join(layers)}&t={day}&v={(ev['lon'] or 90) - 4},{(ev['lat'] or 23) - 3},{(ev['lon'] or 90) + 4},{(ev['lat'] or 23) + 3}"
        title = f"Satellite view for {ev['name']} ({day})"
        db.execute("""insert into intel_items(source_type,source_name,url,title,summary,hazard,event_id,credibility,published_at)
                      values ('satellite','NASA GIBS / Worldview',%s,%s,%s,%s,%s,0.9,now()) on conflict (url) do nothing""",
                   (url, title, f"Layers: {', '.join(layers)}. Open to inspect cloud, rain and flood extent around the event.", ev["hazard"], ev["id"]))
        n += 1
    r.items = n
    r.note(f"{n} satellite views prepared")


# ------------------------------ Camera Watch ------------------------------
def cameras(r: Run) -> None:
    if not settings.windy_webcams_key:
        r.note("Windy Webcams key not set; only licensed/operator feeds are allowed, none configured")
        return
    r.tool("cameras.near")
    for ev in active_events(min_sev=2)[:3]:
        try:
            data = get("https://api.windy.com/webcams/api/v3/webcams", {
                "nearby": f"{ev['lat']},{ev['lon']},150", "limit": 10, "include": "location,images,urls"})
            mark_ok("windy", len(data.get("webcams", [])))
            for w in data.get("webcams", []):
                url = (w.get("urls") or {}).get("detail") or f"https://www.windy.com/webcams/{w.get('webcamId')}"
                db.execute("""insert into intel_items(source_type,source_name,url,title,summary,event_id,credibility,published_at)
                              values ('camera','Windy Webcams (licensed public)',%s,%s,%s,%s,0.6,now()) on conflict (url) do nothing""",
                           (url, w.get("title", "Webcam"), f"Public webcam near {ev['name']}", ev["id"]))
                r.items += 1
        except Exception as e:  # noqa: BLE001
            mark_error("windy", e)
    r.note(f"{r.items} licensed public cameras listed")
