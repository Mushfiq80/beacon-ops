"""Hazard feeds: GDACS, USGS, NASA EONET, Open-Meteo.

Each `parse_*` is a pure function (tested against saved real responses in tests/fixtures);
each `fetch_*` calls the live API. All return normalised event dicts:
{id, source, source_id, name, hazard, severity, alert_level, country, iso3, lat, lon,
 magnitude, magnitude_unit, track, url, summary, started_at, status, raw}
"""
from __future__ import annotations

from datetime import datetime, timezone

from app.connectors.base import get

GDACS_URL = "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH"
USGS_URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_week.geojson"
EONET_URL = "https://eonet.gsfc.nasa.gov/api/v3/events"
OPENMETEO_URL = "https://api.open-meteo.com/v1/forecast"

GDACS_HAZ = {"TC": "cyclone", "FL": "flood", "EQ": "earthquake", "DR": "drought", "WF": "wildfire", "VO": "volcano"}
GDACS_SEV = {"green": 1, "orange": 3, "red": 5}
EONET_HAZ = {"severeStorms": "cyclone", "floods": "flood", "wildfires": "wildfire", "landslides": "landslide",
             "earthquakes": "earthquake", "volcanoes": "volcano", "drought": "drought", "tempExtremes": "heatwave"}


def _iso(s: str | None) -> str | None:
    if not s:
        return None
    return s if s.endswith("Z") or "+" in s[10:] else s + "Z"


# ---------------- GDACS ----------------
def parse_gdacs(data: dict) -> list[dict]:
    out = []
    for f in data.get("features", []):
        p = f.get("properties", {})
        et = p.get("eventtype")
        if et not in GDACS_HAZ:
            continue
        lon, lat = (f.get("geometry") or {}).get("coordinates", [None, None])[:2]
        level = (p.get("alertlevel") or "Green").lower()
        sev = GDACS_SEV.get(level, 1)
        if level == "green" and (p.get("alertscore") or 0) >= 1:
            sev = 2 if et in ("TC", "FL") else 1
        sd = p.get("severitydata") or {}
        out.append({
            "id": f"gdacs:{et}:{p.get('eventid')}",
            "source": "gdacs", "source_id": str(p.get("eventid")),
            "name": p.get("name") or p.get("description") or f"{et} event",
            "hazard": GDACS_HAZ[et], "severity": sev, "alert_level": level,
            "country": p.get("country"), "iso3": p.get("iso3") or ",".join(c.get("iso3", "") for c in p.get("affectedcountries") or []),
            "lat": lat, "lon": lon,
            "magnitude": sd.get("severity"), "magnitude_unit": (sd.get("severityunit") or None),
            "track": [], "url": (p.get("url") or {}).get("report"),
            "summary": p.get("htmldescription") or p.get("description"),
            "started_at": _iso(p.get("fromdate")),
            "status": "active" if str(p.get("iscurrent")).lower() == "true" else "recovery",
            "raw": {"episodeid": p.get("episodeid"), "alertscore": p.get("alertscore"), "source": p.get("source"),
                    "geometry_url": (p.get("url") or {}).get("geometry")},
        })
    return out


def fetch_gdacs() -> list[dict]:
    data = get(GDACS_URL, {"eventlist": "TC;FL;EQ;DR;WF;VO", "alertlevel": "Green;Orange;Red", "limit": 100})
    return parse_gdacs(data)


# ---------------- USGS ----------------
def parse_usgs(data: dict, min_mag: float = 4.5) -> list[dict]:
    out = []
    for f in data.get("features", []):
        p = f.get("properties", {})
        mag = p.get("mag") or 0
        if mag < min_mag:
            continue
        lon, lat, depth = (f.get("geometry") or {}).get("coordinates", [None, None, None])[:3]
        sev = 1 if mag < 5.5 else 2 if mag < 6.3 else 3 if mag < 7 else 4 if mag < 7.8 else 5
        if p.get("alert") in ("orange", "red"):
            sev = max(sev, 4 if p["alert"] == "orange" else 5)
        place = p.get("place") or ""
        out.append({
            "id": f"usgs:{f.get('id')}", "source": "usgs", "source_id": f.get("id"),
            "name": p.get("title") or f"M {mag} earthquake", "hazard": "earthquake",
            "severity": sev, "alert_level": p.get("alert"), "country": place.split(",")[-1].strip() if "," in place else None,
            "iso3": None, "lat": lat, "lon": lon, "magnitude": mag, "magnitude_unit": p.get("magType"),
            "track": [], "url": p.get("url"),
            "summary": f"Magnitude {mag} at {depth} km depth, {place}. Tsunami flag: {p.get('tsunami')}.",
            "started_at": datetime.fromtimestamp(p["time"] / 1000, tz=timezone.utc).isoformat() if p.get("time") else None,
            "status": "active", "raw": {"depth_km": depth, "felt": p.get("felt"), "sig": p.get("sig")},
        })
    return out


def fetch_usgs() -> list[dict]:
    return parse_usgs(get(USGS_URL))


# ---------------- NASA EONET ----------------
def parse_eonet(data: dict) -> list[dict]:
    out = []
    for e in data.get("events", []):
        cat = (e.get("categories") or [{}])[0].get("id")
        haz = EONET_HAZ.get(cat)
        if not haz or cat == "seaLakeIce":
            continue
        geoms = [g for g in e.get("geometry", []) if g.get("type") == "Point"]
        if not geoms:
            continue
        track = [[g["coordinates"][0], g["coordinates"][1], g.get("date")] for g in geoms]
        last = geoms[-1]
        mag = last.get("magnitudeValue")
        unit = last.get("magnitudeUnit")
        sev = 2
        if haz == "cyclone" and mag:
            kts = float(mag)  # EONET storms report wind in kts
            sev = 1 if kts < 34 else 2 if kts < 64 else 3 if kts < 96 else 4 if kts < 113 else 5
        out.append({
            "id": f"eonet:{e['id']}", "source": "eonet", "source_id": e["id"], "name": e.get("title"),
            "hazard": haz, "severity": sev, "alert_level": None, "country": None, "iso3": None,
            "lat": last["coordinates"][1], "lon": last["coordinates"][0],
            "magnitude": mag, "magnitude_unit": unit, "track": track, "url": e.get("link"),
            "summary": e.get("description") or f"{e.get('title')} ({len(track)} positions)",
            "started_at": geoms[0].get("date"), "status": "active" if not e.get("closed") else "recovery",
            "raw": {"sources": e.get("sources"), "category": cat},
        })
    return out


def fetch_eonet() -> list[dict]:
    return parse_eonet(get(EONET_URL, {"status": "open", "limit": 200, "days": 30}))


# ---------------- Open-Meteo (national outlook) ----------------
DIVISION_POINTS = [
    ("Dhaka", 23.81, 90.41), ("Chattogram", 22.36, 91.78), ("Sylhet", 24.90, 91.87), ("Khulna", 22.82, 89.55),
    ("Rajshahi", 24.37, 88.60), ("Rangpur", 25.74, 89.25), ("Mymensingh", 24.75, 90.40), ("Barishal", 22.70, 90.35),
    ("Cox's Bazar", 21.45, 91.98), ("Panchagarh", 26.34, 88.55), ("Rangamati", 22.65, 92.18), ("Satkhira", 22.72, 89.07),
]
# Thresholds follow common national practice: mild heatwave >= 36°C, severe >= 40°C; cold wave <= 10°C.
HEAT_MILD, HEAT_SEVERE, COLD = 36.0, 40.0, 10.0
HEAVY_RAIN, VERY_HEAVY, HIGH_WIND = 89.0, 150.0, 62.0


def parse_openmeteo(data: list | dict, points=DIVISION_POINTS) -> list[dict]:
    arr = data if isinstance(data, list) else [data]
    rows = []
    for (name, plat, plon), d in zip(points, arr):
        daily = d.get("daily", {})
        for i, day in enumerate(daily.get("time", [])):
            tmax = daily.get("temperature_2m_max", [None])[i]
            tmin = daily.get("temperature_2m_min", [None])[i]
            pr = daily.get("precipitation_sum", [None])[i]
            wind = daily.get("wind_speed_10m_max", [None])[i]
            flags = []
            if tmax is not None and tmax >= HEAT_SEVERE: flags.append("heatwave_severe")
            elif tmax is not None and tmax >= HEAT_MILD: flags.append("heatwave_mild")
            if tmin is not None and tmin <= COLD: flags.append("coldwave")
            if pr is not None and pr >= HEAVY_RAIN: flags.append("heavy_rain")
            if wind is not None and wind >= HIGH_WIND: flags.append("high_wind")
            rows.append({"location": name, "date": day, "lat": plat, "lon": plon, "tmax": tmax, "tmin": tmin,
                         "precip_mm": pr, "wind_kmh": wind, "flags": flags})
    return rows


def fetch_openmeteo(points=DIVISION_POINTS) -> list[dict]:
    data = get(OPENMETEO_URL, {
        "latitude": ",".join(str(p[1]) for p in points), "longitude": ",".join(str(p[2]) for p in points),
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,wind_speed_10m_max",
        "timezone": "Asia/Dhaka", "forecast_days": 7,
    })
    return parse_openmeteo(data, points)


def outlook_events(rows: list[dict]) -> list[dict]:
    """Turn flagged outlook rows into national hazard events (one per hazard type)."""
    by: dict[str, list[dict]] = {}
    for r in rows:
        for f in r["flags"]:
            key = "heatwave" if f.startswith("heatwave") else "coldwave" if f == "coldwave" else "landslide" if (f == "heavy_rain" and r["location"] in ("Rangamati", "Chattogram", "Cox's Bazar")) else "flood" if f == "heavy_rain" else None
            if key:
                by.setdefault(key, []).append(r)
    out = []
    for haz, rs in by.items():
        locs = sorted({r["location"] for r in rs})
        days = sorted({r["date"] for r in rs})
        peak = max(rs, key=lambda r: (r["tmax"] or 0) if haz == "heatwave" else -(r["tmin"] or 99) if haz == "coldwave" else (r["precip_mm"] or 0))
        sev = 3 if len(locs) >= 3 else 2
        if haz == "heatwave" and any("heatwave_severe" in r["flags"] for r in rs): sev = 4
        label = {"heatwave": "Heatwave outlook", "coldwave": "Cold wave outlook", "flood": "Heavy rain outlook", "landslide": "Hill rain / landslide outlook"}[haz]
        out.append({
            "id": f"openmeteo:{haz}:{days[0]}", "source": "openmeteo", "source_id": f"{haz}:{days[0]}",
            "name": f"{label}: {', '.join(locs[:4])}{'…' if len(locs) > 4 else ''}", "hazard": haz, "severity": sev,
            "alert_level": None, "country": "Bangladesh", "iso3": "BGD", "lat": peak["lat"], "lon": peak["lon"],
            "magnitude": peak["tmax"] if haz == "heatwave" else peak["tmin"] if haz == "coldwave" else peak["precip_mm"],
            "magnitude_unit": "°C" if haz in ("heatwave", "coldwave") else "mm/day", "track": [], "url": "https://open-meteo.com",
            "summary": f"Forecast flags for {len(locs)} location(s) on {days[0]} to {days[-1]}.",
            "started_at": days[0] + "T00:00:00+06:00", "status": "watch", "raw": {"locations": locs, "days": days},
        })
    return out
