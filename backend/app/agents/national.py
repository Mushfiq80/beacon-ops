"""District Risk Scanner: a live level (0-4) for every district x hazard across Bangladesh.

Drivers, all public and keyless: Open-Meteo forecast for all 64 district HQs, GloFAS river discharge at
16 main-river points, GDACS / USGS / EONET events already stored by Hazard Watch, and Bangla + English
news mentions geolocated by the Intel Harvester. Every level keeps the reasons that produced it.
`compute_levels` is pure so it is tested on saved responses.
"""
from __future__ import annotations

import math
from collections import defaultdict

from psycopg.types.json import Jsonb

from app.agents.runtime import Run
from app.connectors import national
from app.connectors.base import mark_error, mark_ok
from app.core import db, geo
from app.data.hazards import HAZARDS, exposure

Levels = dict[tuple[str, str], dict]


def _bump(out: Levels, d: str, hz: str, level: int, source: str, text: str) -> None:
    if level <= 0:
        return
    cell = out.setdefault((d, hz), {"level": 0, "reasons": []})
    cell["level"] = max(cell["level"], min(4, level))
    if len(cell["reasons"]) < 6:
        cell["reasons"].append({"source": source, "level": level, "text": text})


def from_weather(out: Levels, w: dict) -> None:
    d, ex = w["district"], exposure(w["district"])
    src = "Open-Meteo"
    t = w["tmax"]
    if t >= 34.5:
        lv = 4 if t >= 40 else 3 if t >= 38 else 2 if t >= 36 else 1
        _bump(out, d, "heatwave", lv, src, f"Max temperature {t:.1f} °C in the next 3 days (BMD heatwave bands 36/38/40 °C)")
    c = w["tmin"]
    if c <= 12:
        lv = 4 if c < 6 else 3 if c < 8 else 2 if c <= 10 else 1 if ex["coldwave"] >= 2 else 0
        _bump(out, d, "coldwave", lv, src, f"Min temperature {c:.1f} °C (BMD cold wave bands 10/8/6 °C)")
    r = w["rain_max_day"]
    if r >= 44:
        lv = (4 if r >= 89 else 3) if ex["flash_flood"] >= 2 else (3 if r >= 89 else 2)
        _bump(out, d, "flash_flood", lv, src, f"{'Very heavy' if r >= 89 else 'Heavy'} rain {r:.0f} mm/day forecast (BMD ≥44 / ≥89 mm)")
    if r >= 23:
        lv = (3 if r >= 89 else 2) if ex["waterlogging"] >= 3 else 1
        _bump(out, d, "waterlogging", lv, src, f"Rain {r:.0f} mm/day forecast")
    r3 = w["rain_3day"]
    if r3 >= 150:
        _bump(out, d, "flood", 2, src, f"{r3:.0f} mm rain over 3 days")
    if ex["landslide"] >= 2 and r3 >= 40:
        lv = 4 if r3 >= 200 else 3 if r3 >= 100 else 2 if r3 >= 60 else 1
        _bump(out, d, "landslide", lv, src, f"{r3:.0f} mm rain over 3 days on hill slopes (watch 60, warning 100 mm)")
    cape, g = w["cape_max"], w["gust_max"]
    if cape >= 1000:
        lv = 3 if cape >= 2500 and r >= 5 else 2 if cape >= 1500 and r >= 5 else 1
        _bump(out, d, "lightning", lv, src, f"Thunderstorm energy (CAPE) {cape:.0f} J/kg with {r:.0f} mm rain")
    if g >= 50:
        lv = 3 if cape >= 2500 else 2 if cape >= 1500 else 1
        _bump(out, d, "nor_wester", lv, src, f"Gusts {g:.0f} km/h, CAPE {cape:.0f} J/kg")
    if g >= 62 and ex["storm_surge"] >= 2:
        lv = 3 if g >= 89 else 2
        _bump(out, d, "storm_surge", lv, src, f"Gale-force gusts {g:.0f} km/h on the coast")
        _bump(out, d, "cyclone", lv, src, f"Gale-force gusts {g:.0f} km/h")
    if g >= 40 and ex["boat_capsize"] >= 2:
        _bump(out, d, "boat_capsize", 2 if g >= 60 else 1, src, f"Gusts {g:.0f} km/h on river and sea routes")
    if ex["drought"] >= 2 and w["rain_past30"] < 10 and t >= 30:
        lv = 2 if t >= 33 else 1
        _bump(out, d, "drought", lv, src, f"Only {w['rain_past30']:.0f} mm rain in 30 days, max {t:.1f} °C (indicator, not an official drought index)")


def from_rivers(out: Levels, rivers: list[dict]) -> None:
    for s in rivers:
        tr, st = s["trend_pct"], s["status"]
        lv = 3 if st == "alert" or tr > 15 else 2 if st == "rising" else 0
        if not lv:
            continue
        text = f"{s['river']} at {s['name']}: {s['now']:.0f} m³/s, {tr:+.0f}% in 3 days (GloFAS model, not FFWC gauges)"
        for d in s["districts"]:
            _bump(out, d, "flood", lv, "GloFAS", text)
            if exposure(d)["river_erosion"] >= 2:
                _bump(out, d, "river_erosion", lv - 1 if lv > 2 else 1, "GloFAS", text)


def quake_intensity(mag: float, dist_km: float) -> float:
    """Rough macroseismic intensity estimate; good enough to rank districts, not for engineering."""
    return 1.5 * mag - 3.5 * math.log10(max(dist_km, 10.0)) + 3.0


def from_events(out: Levels, events: list[dict], districts: list[dict]) -> None:
    for e in events:
        if e.get("lat") is None:
            continue
        pts = [(e["lat"], e["lon"])] + [(p.get("lat"), p.get("lon")) for p in (e.get("track") or []) if isinstance(p, dict) and p.get("lat") is not None]
        for d in districts:
            dist = min(geo.haversine_km(d["lat"], d["lon"], a, b) for a, b in pts)
            ex = exposure(d["name"])
            hz, sev, name = e["hazard"], e.get("severity") or 1, e.get("name") or hz
            if hz in ("cyclone", "storm"):
                lv = 4 if dist < 200 else 3 if dist < 400 else 2 if dist < 650 else 1 if dist < 900 else 0
                lv = min(lv, max(1, sev))
                if lv:
                    _bump(out, d["name"], "cyclone", lv, e["source"].upper(), f"{name}: {dist:.0f} km away (severity {sev}/5)")
                    if ex["storm_surge"] >= 2 and dist < 650:
                        _bump(out, d["name"], "storm_surge", lv, e["source"].upper(), f"{name}: coastal district {dist:.0f} km from the storm")
            elif hz == "earthquake" and e.get("magnitude"):
                i = quake_intensity(float(e["magnitude"]), dist)
                lv = 4 if i >= 7 else 3 if i >= 6 else 2 if i >= 5 else 1 if i >= 4 else 0
                _bump(out, d["name"], "earthquake", lv, e["source"].upper(), f"M{float(e['magnitude']):.1f} {dist:.0f} km away, est. intensity {i:.1f}")
            elif hz in ("flood", "landslide", "heatwave", "coldwave", "drought") and dist < 120:
                _bump(out, d["name"], hz, min(3, max(1, sev)), e["source"].upper(), f"{name} ({dist:.0f} km)")


def from_news(out: Levels, mentions: list[dict]) -> None:
    """mentions: rows of {district, hazard, n, title}. News alone tops out at Warning (3)."""
    for m in mentions:
        if m["hazard"] not in HAZARDS:
            continue
        lv = 3 if m["n"] >= 4 else 2 if m["n"] >= 2 else 1
        _bump(out, m["district"], m["hazard"], lv, "News", f"{m['n']} report(s) in 48 h, e.g. “{(m['title'] or '')[:110]}”")


def compute_levels(districts: list[dict], weather: list[dict], rivers: list[dict], events: list[dict],
                   mentions: list[dict]) -> list[dict]:
    out: Levels = {}
    for w in weather:
        from_weather(out, w)
    from_rivers(out, rivers)
    from_events(out, events, districts)
    from_news(out, mentions)
    rows = []
    for d in districts:
        ex = exposure(d["name"])
        for hz in HAZARDS:
            cell = out.get((d["name"], hz), {"level": 0, "reasons": []})
            rows.append({"district": d["name"], "hazard": hz, "level": cell["level"], "exposure": ex[hz],
                         "reasons": cell["reasons"]})
    return rows


# ---------------- storage + agent ----------------
def _store_weather(rows: list[dict]) -> None:
    db.execute("""insert into district_weather(district,rain_max_day,rain_3day,rain_past30,tmax,tmin,feels_max,gust_max,cape_max,series,fetched_at)
        select district,rain_max_day,rain_3day,rain_past30,tmax,tmin,feels_max,gust_max,cape_max,series,now()
        from jsonb_to_recordset(%s) as x(district text, rain_max_day float8, rain_3day float8, rain_past30 float8, tmax float8,
             tmin float8, feels_max float8, gust_max float8, cape_max float8, series jsonb)
        on conflict (district) do update set rain_max_day=excluded.rain_max_day, rain_3day=excluded.rain_3day,
          rain_past30=excluded.rain_past30, tmax=excluded.tmax, tmin=excluded.tmin, feels_max=excluded.feels_max,
          gust_max=excluded.gust_max, cape_max=excluded.cape_max, series=excluded.series, fetched_at=now()""",
               (Jsonb(rows),))


def _store_rivers(rows: list[dict]) -> None:
    for s in rows:
        db.execute("""insert into river_points(id,name,river,lat,lon,districts,now_q,pmax,fmax,trend_pct,status,series,fetched_at)
            values (%(id)s,%(name)s,%(river)s,%(lat)s,%(lon)s,%(districts)s,%(now)s,%(pmax)s,%(fmax)s,%(trend_pct)s,%(status)s,%(series)s,now())
            on conflict (id) do update set now_q=excluded.now_q,pmax=excluded.pmax,fmax=excluded.fmax,trend_pct=excluded.trend_pct,
              status=excluded.status,series=excluded.series,fetched_at=now()""",
                   {**s, "series": Jsonb({"time": s["time"], "q": s["q"]})})


def _store_levels(rows: list[dict]) -> None:
    db.execute("""insert into district_hazard(district,hazard,level,exposure,reasons,updated_at)
        select district,hazard,level,exposure,reasons,now()
        from jsonb_to_recordset(%s) as x(district text, hazard text, level int, exposure int, reasons jsonb)
        on conflict (district,hazard) do update set level=excluded.level, exposure=excluded.exposure,
          reasons=excluded.reasons, updated_at=now()""", (Jsonb(rows),))


def load_weather() -> list[dict]:
    return db.query("select * from district_weather")


def load_rivers() -> list[dict]:
    rows = db.query("select * from river_points")
    return [{**r, "now": r["now_q"], "time": r["series"].get("time"), "q": r["series"].get("q")} for r in rows]


def scan(r: Run) -> None:
    districts = db.query("select name, lat, lon from districts order by name")
    r.tool("openmeteo.districts")
    try:
        weather = national.fetch_weather(districts)
        _store_weather(weather)
        mark_ok("openmeteo_districts", len(weather))
        r.note(f"weather for {len(weather)} districts")
    except Exception as e:  # noqa: BLE001
        mark_error("openmeteo_districts", e)
        weather = load_weather()
        r.note(f"weather fetch failed, using stored ({len(weather)})")
    r.tool("glofas.rivers")
    try:
        rivers = national.fetch_rivers()
        _store_rivers(rivers)
        mark_ok("glofas", len(rivers))
        r.note(f"{sum(1 for s in rivers if s['status'] in ('rising', 'alert'))}/{len(rivers)} river points rising")
    except Exception as e:  # noqa: BLE001
        mark_error("glofas", e)
        rivers = load_rivers()
    r.tool("events.near")
    events = db.query("""select id, source, name, hazard, severity, lat, lon, magnitude, track from events
        where status <> 'closed' and source <> 'drill' and coalesce(distance_km, 0) < 1000
          and (hazard <> 'earthquake' or started_at > now() - interval '3 days')
          and updated_at > now() - interval '7 days'""")
    r.tool("intel.mentions")
    mentions = db.query("""select d as district, hazard, count(*) as n, max(title) as title from intel_items, unnest(districts) d
        where hazard is not null and coalesce(published_at, fetched_at) > now() - interval '48 hours'
        group by d, hazard""")
    rows = compute_levels(districts, weather, rivers, events, mentions)
    _store_levels(rows)
    hot = [x for x in rows if x["level"] >= 3]
    r.items = sum(1 for x in rows if x["level"] >= 1)
    r.note(f"{r.items} district-hazard cells above normal, {len(hot)} at warning or severe")


def snapshot() -> dict:
    """Everything the national console needs in one payload."""
    dists = db.query("select name, division, lat, lon, population_est from districts order by name")
    cells = db.query("select district, hazard, level, exposure, reasons, updated_at from district_hazard")
    weather = {w["district"]: w for w in db.query("select * from district_weather")}
    by = defaultdict(dict)
    for c in cells:
        by[c["district"]][c["hazard"]] = {"level": c["level"], "exposure": c["exposure"], "reasons": c["reasons"]}
    from app.data.gazetteer import BN
    out = []
    for d in dists:
        hz = by.get(d["name"], {})
        top = max(hz.items(), key=lambda kv: (kv[1]["level"], kv[1]["exposure"]), default=(None, {"level": 0}))
        w = weather.get(d["name"]) or {}
        out.append({**d, "bn": BN.get(d["name"], d["name"]), "hazards": hz, "max_level": top[1]["level"],
                    "top_hazard": top[0] if top[1]["level"] else None,
                    "weather": {k: w.get(k) for k in ("tmax", "tmin", "rain_max_day", "rain_3day", "gust_max", "cape_max", "series")} if w else None})
    updated = max((c["updated_at"] for c in cells), default=None)
    return {"updated_at": updated, "districts": out}
