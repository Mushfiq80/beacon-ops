import math

from app.config import roi_bbox, settings

EARTH_KM = 6371.0


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_KM * math.asin(math.sqrt(a))


def roi_centre() -> tuple[float, float]:
    x0, y0, x1, y1 = roi_bbox()
    return (y0 + y1) / 2, (x0 + x1) / 2


def in_bbox(lat: float, lon: float, pad_deg: float = 0.0) -> bool:
    x0, y0, x1, y1 = roi_bbox()
    return x0 - pad_deg <= lon <= x1 + pad_deg and y0 - pad_deg <= lat <= y1 + pad_deg


def roi_distance(lat: float | None, lon: float | None) -> float | None:
    if lat is None or lon is None:
        return None
    clat, clon = roi_centre()
    return haversine_km(lat, lon, clat, clon)


# How far outside the country an event still matters, by hazard (km from the border box).
BUFFER_KM = {"cyclone": 900, "storm": 600, "flood": 250, "earthquake": 350, "landslide": 100,
             "heatwave": 150, "coldwave": 150, "wildfire": 50, "volcano": 0, "drought": 150}


def bbox_distance(lat: float, lon: float) -> float:
    """Distance (km) from a point to the operating-country box; 0 inside."""
    x0, y0, x1, y1 = roi_bbox()
    clat, clon = min(max(lat, y0), y1), min(max(lon, x0), x1)
    return haversine_km(lat, lon, clat, clon)


def is_relevant(lat: float | None, lon: float | None, iso3: str | None = None, track: list | None = None,
                hazard: str | None = None) -> bool:
    """True when an event is in the operating country or close enough to matter for its hazard type."""
    if iso3 and settings.country_iso3 in iso3.upper():
        return True
    buf = BUFFER_KM.get(hazard or "", settings.roi_buffer_km * 0.3)
    pts = [(p[1], p[0]) for p in (track or []) if len(p) >= 2]
    if lat is not None and lon is not None:
        pts.append((lat, lon))
    return any(bbox_distance(la, lo) <= buf for la, lo in pts)
