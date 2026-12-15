"""Nationwide data for all 64 districts: Open-Meteo weather (one multi-location request) and
GloFAS river discharge via the Open-Meteo flood API. `parse_*` are pure and tested on saved responses."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.connectors.base import get

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
FLOOD_URL = "https://flood-api.open-meteo.com/v1/flood"
DAILY = "precipitation_sum,temperature_2m_max,temperature_2m_min,apparent_temperature_max,wind_gusts_10m_max,cape_max"

# GloFAS points snapped to the main channel. (station, river, lat, lon, districts it speaks for)
RIVER_STATIONS = [
    ("Chilmari", "Brahmaputra", 25.42, 89.61, ["Kurigram", "Gaibandha"]),
    ("Kurigram", "Dharla", 25.81, 89.65, ["Kurigram", "Lalmonirhat"]),
    ("Dalia", "Teesta", 26.03, 89.05, ["Nilphamari", "Lalmonirhat", "Rangpur"]),
    ("Bahadurabad", "Jamuna", 25.00, 89.55, ["Jamalpur", "Gaibandha", "Bogra"]),
    ("Sirajganj", "Jamuna", 24.48, 89.71, ["Sirajganj", "Tangail", "Pabna"]),
    ("Hardinge Bridge", "Ganges", 23.92, 89.18, ["Kushtia", "Pabna", "Rajshahi", "Nawabganj"]),
    ("Goalundo", "Padma", 23.73, 89.80, ["Rajbari", "Manikganj", "Faridpur"]),
    ("Mawa", "Padma", 23.35, 90.35, ["Munshiganj", "Shariatpur", "Madaripur"]),
    ("Bhairab Bazar", "Meghna", 23.90, 90.83, ["Kishoreganj", "Brahamanbaria", "Narsingdi"]),
    ("Chandpur", "Lower Meghna", 23.08, 90.53, ["Chandpur", "Lakshmipur", "Bhola"]),
    ("Sylhet", "Surma", 24.74, 91.92, ["Sylhet"]),
    ("Sunamganj", "Surma", 24.97, 91.25, ["Sunamganj", "Netrakona"]),
    ("Kanaighat", "Surma", 24.90, 92.21, ["Sylhet"]),
    ("Amalshid", "Kushiyara", 24.87, 92.33, ["Sylhet", "Maulvibazar", "Habiganj"]),
    ("Jamalpur", "Old Brahmaputra", 24.35, 90.15, ["Jamalpur", "Mymensingh"]),
    ("Bhola", "Tentulia", 22.35, 90.65, ["Bhola", "Barisal", "Patuakhali"]),
]


def dhaka_today() -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=6)).date().isoformat()


# ---------------- weather for all districts ----------------
def parse_weather(data: list[dict], districts: list[dict], today: str | None = None) -> list[dict]:
    """One row per district: today index, next-3-day maxima, 30-day rain, 7-day series."""
    today = today or dhaka_today()
    out = []
    for d, w in zip(districts, data):
        dl = w.get("daily") or {}
        t = dl.get("time") or []
        ti = t.index(today) if today in t else max(0, len(t) - 7)

        def s(key: str) -> list:
            return [None if v is None else round(float(v), 1) for v in (dl.get(key) or [])]
        rain, tmax, tmin, feel, gust, cape = (s("precipitation_sum"), s("temperature_2m_max"), s("temperature_2m_min"),
                                              s("apparent_temperature_max"), s("wind_gusts_10m_max"), s("cape_max"))
        nxt = slice(ti, ti + 3)

        def mx(a: list) -> float:
            v = [x for x in a[nxt] if x is not None]
            return max(v) if v else 0.0

        def mn(a: list) -> float:
            v = [x for x in a[nxt] if x is not None]
            return min(v) if v else 99.0
        past30 = [x for x in rain[max(0, ti - 30):ti] if x is not None]
        out.append({
            "district": d["name"], "lat": d["lat"], "lon": d["lon"],
            "rain_max_day": mx(rain), "rain_3day": round(sum(x or 0 for x in rain[nxt]), 1),
            "rain_past30": round(sum(past30), 1), "tmax": mx(tmax), "tmin": mn(tmin), "feels_max": mx(feel),
            "gust_max": mx(gust), "cape_max": mx(cape),
            "series": {"time": t[ti:ti + 7], "rain": rain[ti:ti + 7], "tmax": tmax[ti:ti + 7], "tmin": tmin[ti:ti + 7],
                       "gust": gust[ti:ti + 7]},
        })
    return out


def fetch_weather(districts: list[dict]) -> list[dict]:
    data = get(FORECAST_URL, {
        "latitude": ",".join(str(d["lat"]) for d in districts), "longitude": ",".join(str(d["lon"]) for d in districts),
        "daily": DAILY, "past_days": 30, "forecast_days": 7, "timezone": "Asia/Dhaka"}, timeout=45)
    return parse_weather(data if isinstance(data, list) else [data], districts)


# ---------------- rivers ----------------
def parse_rivers(data: list[dict], today: str | None = None) -> list[dict]:
    today = today or dhaka_today()
    out = []
    for (name, river, lat, lon, dists), r in zip(RIVER_STATIONS, data):
        t = r["daily"]["time"]
        q = [None if v is None else round(float(v), 1) for v in r["daily"]["river_discharge"]]
        ti = t.index(today) if today in t else max(0, len(t) - 10)
        now = q[ti]
        q3 = q[min(ti + 3, len(q) - 1)]
        past = [v for v in q[max(0, ti - 14):ti + 1] if v is not None]
        fut = [v for v in q[ti:] if v is not None]
        pmax, fmax = (max(past) if past else 0), (max(fut) if fut else 0)
        trend = ((q3 - now) / now) if now else 0.0
        status = "alert" if pmax and fmax > pmax * 1.15 else "rising" if trend > 0.05 else "falling" if trend < -0.05 else "steady"
        out.append({"id": f"{river}:{name}".lower().replace(" ", "-"), "name": name, "river": river, "lat": lat, "lon": lon,
                    "districts": dists, "now": now, "pmax": pmax, "fmax": fmax, "trend_pct": round(trend * 100, 1),
                    "status": status, "time": t[max(0, ti - 14):], "q": q[max(0, ti - 14):]})
    return out


def fetch_rivers() -> list[dict]:
    data = get(FLOOD_URL, {"latitude": ",".join(str(s[2]) for s in RIVER_STATIONS),
                           "longitude": ",".join(str(s[3]) for s in RIVER_STATIONS),
                           "daily": "river_discharge", "past_days": 30, "forecast_days": 10, "cell_selection": "nearest"},
               timeout=45)
    return parse_rivers(data if isinstance(data, list) else [data])


# ---------------- NASA GIBS layer metadata (latest time + tile matrix) ----------------
GIBS_CAPS = "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/1.0.0/WMTSCapabilities.xml"
GIBS_LAYERS = ["Himawari_AHI_Band13_Clean_Infrared", "IMERG_Precipitation_Rate_30min", "VIIRS_Combined_Flood_3-Day",
               "VIIRS_SNPP_CorrectedReflectance_TrueColor", "VIIRS_SNPP_DayNightBand"]


def parse_gibs(xml: str) -> dict:
    import re
    out = {}
    for lid in GIBS_LAYERS:
        i = xml.find(f"<ows:Identifier>{lid}</ows:Identifier>")
        if i < 0:
            continue
        blk = xml[i:xml.find("</Layer>", i)]
        d = re.search(r"<Default>([^<]+)</Default>", blk)
        t = re.search(r"<TileMatrixSet>([^<]+)</TileMatrixSet>", blk)
        f = re.search(r"<Format>([^<]+)</Format>", blk)
        out[lid] = {"time": d.group(1) if d else "default", "tms": t.group(1) if t else "GoogleMapsCompatible_Level9",
                    "ext": "jpg" if f and "jpeg" in f.group(1) else "png"}
    return out


_gibs_cache: dict = {"at": 0.0, "layers": {}}


def gibs_layers() -> dict:
    import time
    if time.time() - _gibs_cache["at"] > 3600 or not _gibs_cache["layers"]:
        try:
            _gibs_cache["layers"] = parse_gibs(get(GIBS_CAPS, as_json=False, timeout=60))
            _gibs_cache["at"] = time.time()
        except Exception:  # noqa: BLE001
            _gibs_cache["at"] = time.time() - 3300  # retry in 5 minutes
    return _gibs_cache["layers"]
