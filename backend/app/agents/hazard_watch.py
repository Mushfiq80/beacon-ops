"""Hazard Watch agent: reads GDACS, USGS, NASA EONET and Open-Meteo, opens and updates events,
and flags the ones that matter for the operating country."""
from __future__ import annotations

from app.agents.runtime import Run
from app.connectors import hazards
from app.connectors.base import mark_error, mark_ok
from psycopg.types.json import Jsonb

from app.core import db, geo

UPSERT = """
insert into events (id, source, source_id, name, hazard, severity, alert_level, country, iso3, lat, lon,
  in_roi, distance_km, magnitude, magnitude_unit, track, url, summary, started_at, status, raw, updated_at)
values (%(id)s, %(source)s, %(source_id)s, %(name)s, %(hazard)s, %(severity)s, %(alert_level)s, %(country)s, %(iso3)s,
  %(lat)s, %(lon)s, %(in_roi)s, %(distance_km)s, %(magnitude)s, %(magnitude_unit)s, %(track)s, %(url)s, %(summary)s,
  %(started_at)s, %(status)s, %(raw)s, now())
on conflict (id) do update set name=excluded.name, severity=excluded.severity, alert_level=excluded.alert_level,
  lat=excluded.lat, lon=excluded.lon, in_roi=excluded.in_roi, distance_km=excluded.distance_km,
  magnitude=excluded.magnitude, track=excluded.track, summary=excluded.summary, raw=excluded.raw,
  status=case when events.status in ('closed') then events.status else excluded.status end, updated_at=now()
returning (xmax = 0) as inserted
"""


def store_events(evts: list[dict]) -> tuple[int, int]:
    new = rel = 0
    for e in evts:
        e = dict(e)
        e["in_roi"] = geo.is_relevant(e.get("lat"), e.get("lon"), e.get("iso3"), e.get("track"), e.get("hazard"))
        e["distance_km"] = geo.roi_distance(e.get("lat"), e.get("lon"))
        if e["in_roi"] and e["severity"] >= 3 and e["status"] in ("active", "watch"):
            e["status"] = "warning"
        e["track"] = Jsonb(e.get("track") or [])
        e["raw"] = Jsonb(e.get("raw") or {})
        row = db.one(UPSERT, e)
        new += 1 if row and row["inserted"] else 0
        rel += 1 if e["in_roi"] else 0
    return new, rel


def store_outlook(rows: list[dict]) -> None:
    for r in rows:
        db.execute("""insert into weather_outlook(location,date,lat,lon,tmax,tmin,precip_mm,wind_kmh,flags,fetched_at)
            values (%(location)s,%(date)s,%(lat)s,%(lon)s,%(tmax)s,%(tmin)s,%(precip_mm)s,%(wind_kmh)s,%(flags)s,now())
            on conflict (location,date) do update set tmax=excluded.tmax,tmin=excluded.tmin,precip_mm=excluded.precip_mm,
            wind_kmh=excluded.wind_kmh,flags=excluded.flags,fetched_at=now()""", r)


def run(r: Run) -> None:
    for name, fn in (("gdacs.alerts", hazards.fetch_gdacs), ("usgs.earthquakes", hazards.fetch_usgs),
                     ("eonet.events", hazards.fetch_eonet)):
        r.tool(name)
        src = name.split(".")[0]
        try:
            evts = fn()
            new, rel = store_events(evts)
            mark_ok(src, len(evts))
            r.items += new
            r.note(f"{src}: {len(evts)} events ({new} new, {rel} relevant)")
        except Exception as e:  # noqa: BLE001
            mark_error(src, e)
            r.note(f"{src} unavailable")
    r.tool("openmeteo.forecast")
    try:
        rows = hazards.fetch_openmeteo()
        store_outlook(rows)
        evts = hazards.outlook_events(rows)
        new, _ = store_events(evts)
        mark_ok("openmeteo", len(rows))
        r.note(f"openmeteo: {len(rows)} location-days, {len(evts)} outlook alerts")
    except Exception as e:  # noqa: BLE001
        mark_error("openmeteo", e)
        r.note("openmeteo unavailable")
    # Close events that stopped updating (feeds drop finished events)
    db.execute("""update events set status='closed' where source in ('gdacs','eonet','usgs','openmeteo')
                  and status <> 'closed' and updated_at < now() - interval '3 days'""")
