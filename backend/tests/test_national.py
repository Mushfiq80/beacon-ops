"""District Risk Scanner on a real Open-Meteo response for all 64 districts (15 Dec 2026)
and a synthetic GloFAS response where the Teesta rises. No network, no database."""
import json
from pathlib import Path

from app.agents import national as nat
from app.connectors import national
from app.data.hazards import HAZARDS, exposure

FX = Path(__file__).parent / "fixtures"
TODAY = "2026-12-15"


def districts():
    import re
    sql = (Path(__file__).parents[1] / "app/migrations/002_reference_data.sql").read_text()
    rows = re.findall(r"\('((?:[^']|'')+)','(\w+)',([\d.]+),([\d.]+),", sql)[:64]
    return [{"name": n.replace("''", "'"), "lat": float(a), "lon": float(b)} for n, _, a, b in rows]


def test_weather_parse_covers_every_district():
    ds = districts()
    assert len(ds) == 64
    w = national.parse_weather(json.loads((FX / "openmeteo_64.json").read_text()), ds, TODAY)
    assert len(w) == 64 and all(x["series"]["time"][0] == TODAY for x in w)
    assert all(5 < x["tmin"] < 25 and 15 < x["tmax"] < 35 for x in w)  # December


def test_rivers_and_levels():
    ds = districts()
    w = national.parse_weather(json.loads((FX / "openmeteo_64.json").read_text()), ds, TODAY)
    rv = national.parse_rivers(json.loads((FX / "glofas_synthetic.json").read_text()), TODAY)
    teesta = next(s for s in rv if s["river"] == "Teesta")
    assert teesta["status"] == "alert"
    quake = {"id": "usgs:x", "source": "usgs", "name": "M5.8 near Sylhet", "hazard": "earthquake", "severity": 2,
             "lat": 24.95, "lon": 91.9, "magnitude": 5.8, "track": []}
    news = [{"district": "Dhaka", "hazard": "fire", "n": 3, "title": "Fire at a Mirpur garment factory"}]
    rows = nat.compute_levels(ds, w, rv, [quake], news)
    assert len(rows) == 64 * len(HAZARDS)
    cell = {(r["district"], r["hazard"]): r for r in rows}
    assert cell[("Nilphamari", "flood")]["level"] == 3 and cell[("Nilphamari", "flood")]["reasons"]
    assert cell[("Sylhet", "earthquake")]["level"] >= 3
    assert cell[("Sylhet", "earthquake")]["level"] > cell[("Satkhira", "earthquake")]["level"]
    assert cell[("Dhaka", "fire")]["level"] == 2
    assert cell[("Dhaka", "heatwave")]["level"] == 0  # December


def test_negative_metaphors_are_not_hazards():
    from app.ai.extract import detect_hazard
    assert detect_hazard("Ruling party wins by a landslide victory") is None
    assert detect_hazard("বাজারে আগুন, চালের দাম বেড়েছে") is None
    assert detect_hazard("সুনামগঞ্জে পাহাড়ি ঢলে আকস্মিক বন্যা") == "flash_flood"
    assert detect_hazard("Lightning kills three farmers in Kishoreganj") == "lightning"


def test_exposure_profile_is_complete():
    assert set(exposure("Cox's Bazar")) == set(HAZARDS)
    assert exposure("Cox's Bazar")["storm_surge"] == 3 and exposure("Rangamati")["landslide"] == 3
