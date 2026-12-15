"""Hazard catalogue for Bangladesh (DDM all-hazards scope) and an indicative district exposure profile.

The exposure profile is a baseline drawn from public hazard profiles (coastal belt, hill tracts, haor
basin, Jamuna/Teesta/Padma char lands, Barind tract, BNBC seismic zoning). It is indicative only and
is NOT an official risk map; live levels come from data, not from this table.

District names follow the geoBoundaries ADM2 file used in the `districts` table.
"""
from __future__ import annotations

# id -> (English, Bangla, colour, group, what drives the live level)
HAZARDS: dict[str, dict] = {
    "cyclone":       {"en": "Cyclone", "bn": "ঘূর্ণিঝড়", "color": "#8D7CF6", "group": "hydro-met",
                      "driver": "GDACS / NASA EONET storm track distance + gale-force gusts (Open-Meteo)"},
    "storm_surge":   {"en": "Storm surge", "bn": "জলোচ্ছ্বাস", "color": "#5B6CF0", "group": "hydro-met",
                      "driver": "Cyclone within 600 km of a coastal district, or gusts ≥ 62 km/h on the coast"},
    "flood":         {"en": "Riverine flood", "bn": "বন্যা", "color": "#3E8EF7", "group": "hydro-met",
                      "driver": "GloFAS river discharge trend at 16 main-river points + 3-day rain"},
    "flash_flood":   {"en": "Flash flood", "bn": "আকস্মিক বন্যা", "color": "#2EA8F2", "group": "hydro-met",
                      "driver": "Heavy rain ≥ 44 mm/day forecast over haor and hill-foot districts"},
    "waterlogging":  {"en": "Waterlogging", "bn": "জলাবদ্ধতা", "color": "#2EC4D6", "group": "hydro-met",
                      "driver": "Rain ≥ 23 mm/day in urban districts"},
    "river_erosion": {"en": "River erosion", "bn": "নদীভাঙন", "color": "#A3B83F", "group": "hydro-met",
                      "driver": "Rising discharge near erosion-prone char districts + news reports"},
    "landslide":     {"en": "Landslide", "bn": "ভূমিধস", "color": "#C98450", "group": "geo",
                      "driver": "3-day rain ≥ 100 mm (watch ≥ 60) in Chattogram hill districts"},
    "lightning":     {"en": "Lightning", "bn": "বজ্রপাত", "color": "#F2C230", "group": "hydro-met",
                      "driver": "CAPE ≥ 1500 J/kg with rain forecast (Open-Meteo) + news reports"},
    "nor_wester":    {"en": "Nor'wester / storm", "bn": "কালবৈশাখী", "color": "#7FA0C8", "group": "hydro-met",
                      "driver": "CAPE ≥ 2500 J/kg with gusts ≥ 50 km/h"},
    "heatwave":      {"en": "Heatwave", "bn": "তাপপ্রবাহ", "color": "#F08A24", "group": "hydro-met",
                      "driver": "BMD bands: mild 36–38, moderate 38–40, severe ≥ 40 °C max"},
    "coldwave":     {"en": "Cold wave", "bn": "শৈত্যপ্রবাহ", "color": "#7FD3F0", "group": "hydro-met",
                      "driver": "BMD bands: mild 8–10, moderate 6–8, severe < 6 °C min"},
    "drought":       {"en": "Drought / dry spell", "bn": "খরা", "color": "#D4A15A", "group": "hydro-met",
                      "driver": "30-day rain < 10 mm with max ≥ 33 °C, in dry-prone districts (indicator)"},
    "earthquake":    {"en": "Earthquake", "bn": "ভূমিকম্প", "color": "#E0573A", "group": "geo",
                      "driver": "USGS / GDACS quakes: estimated shaking from magnitude and distance"},
    "fire":          {"en": "Fire", "bn": "অগ্নিকাণ্ড", "color": "#F2603F", "group": "human-induced",
                      "driver": "Bangla and English news reports geolocated to the district"},
    "building_collapse": {"en": "Building collapse", "bn": "ভবনধস", "color": "#B07A6A", "group": "human-induced",
                      "driver": "News reports geolocated to the district"},
    "boat_capsize":  {"en": "Boat capsize", "bn": "নৌদুর্ঘটনা", "color": "#D46BB8", "group": "human-induced",
                      "driver": "News reports + gusts ≥ 40 km/h on river and coastal routes"},
}

LEVELS = {0: ("Normal", "স্বাভাবিক"), 1: ("Watch", "নজরে"), 2: ("Advisory", "সতর্কতা"),
          3: ("Warning", "বিপদ"), 4: ("Severe", "মহাবিপদ")}

# ---------------- indicative exposure (0 none … 3 high) ----------------
COAST_FRONT = ["Satkhira", "Khulna", "Bagerhat", "Pirojpur", "Barguna", "Patuakhali", "Bhola", "Lakshmipur",
               "Noakhali", "Feni", "Chittagong", "Cox's Bazar"]
COAST_BACK = ["Jhalokati", "Barisal", "Chandpur", "Jessore", "Narail", "Gopalganj", "Shariatpur"]
HILLS = ["Rangamati", "Bandarban", "Khagrachhari", "Cox's Bazar", "Chittagong"]
HILLS_LOW = ["Sylhet", "Maulvibazar", "Habiganj", "Sunamganj", "Netrakona", "Sherpur"]
HAOR_FLASH = ["Sunamganj", "Sylhet", "Netrakona", "Kishoreganj", "Habiganj", "Maulvibazar", "Brahamanbaria",
              "Sherpur", "Mymensingh", "Lalmonirhat", "Nilphamari", "Feni", "Bandarban", "Rangamati"]
RIVERINE = ["Kurigram", "Gaibandha", "Jamalpur", "Sirajganj", "Bogra", "Tangail", "Lalmonirhat", "Nilphamari",
            "Rangpur", "Manikganj", "Faridpur", "Rajbari", "Shariatpur", "Munshiganj", "Madaripur", "Chandpur",
            "Pabna", "Sunamganj", "Sylhet", "Netrakona", "Kishoreganj", "Habiganj", "Sherpur"]
EROSION = ["Kurigram", "Gaibandha", "Sirajganj", "Jamalpur", "Bogra", "Tangail", "Manikganj", "Rajbari", "Faridpur",
           "Shariatpur", "Munshiganj", "Madaripur", "Chandpur", "Bhola", "Lakshmipur", "Noakhali", "Lalmonirhat",
           "Kushtia", "Pabna", "Nawabganj"]
URBAN = ["Dhaka", "Chittagong", "Narayanganj", "Gazipur", "Khulna", "Sylhet", "Barisal", "Rajshahi", "Comilla",
         "Mymensingh", "Rangpur", "Bogra"]
DRY = ["Rajshahi", "Nawabganj", "Naogaon", "Natore", "Joypurhat", "Bogra", "Dinajpur", "Thakurgaon", "Panchagarh",
       "Rangpur", "Nilphamari", "Kushtia", "Chuadanga", "Meherpur", "Jhenaidah"]
COLD = ["Panchagarh", "Thakurgaon", "Dinajpur", "Nilphamari", "Lalmonirhat", "Kurigram", "Rangpur", "Chuadanga",
        "Jessore", "Rajshahi", "Maulvibazar", "Gaibandha", "Naogaon"]
HOT = ["Chuadanga", "Jessore", "Rajshahi", "Kushtia", "Meherpur", "Pabna", "Nawabganj", "Khulna", "Jhenaidah",
       "Satkhira", "Dhaka", "Natore", "Magura"]
SEISMIC_HIGH = ["Sylhet", "Sunamganj", "Maulvibazar", "Habiganj", "Netrakona", "Mymensingh", "Sherpur", "Jamalpur",
                "Kurigram", "Rangamati", "Khagrachhari", "Bandarban", "Lalmonirhat", "Nilphamari", "Rangpur"]
SEISMIC_MID = ["Dhaka", "Chittagong", "Gazipur", "Narayanganj", "Kishoreganj", "Brahamanbaria", "Comilla", "Tangail",
               "Gaibandha", "Cox's Bazar", "Feni", "Narsingdi", "Panchagarh", "Thakurgaon", "Dinajpur", "Bogra"]
LIGHTNING_HIGH = ["Sunamganj", "Kishoreganj", "Netrakona", "Sirajganj", "Nawabganj", "Naogaon", "Sylhet", "Habiganj",
                  "Brahamanbaria", "Mymensingh", "Gaibandha", "Pabna"]
BOAT = ["Bhola", "Barisal", "Patuakhali", "Barguna", "Chandpur", "Munshiganj", "Shariatpur", "Madaripur",
        "Lakshmipur", "Noakhali", "Cox's Bazar", "Sunamganj", "Kishoreganj", "Netrakona", "Pirojpur", "Jhalokati"]


def exposure(district: str) -> dict[str, int]:
    def lv(hi: list, mid: list | None = None, base: int = 0) -> int:
        return 3 if district in hi else 2 if mid and district in mid else base
    return {
        "cyclone": lv(COAST_FRONT, COAST_BACK, 1 if district in ("Khulna", "Dhaka") else 0),
        "storm_surge": lv(COAST_FRONT, COAST_BACK),
        "flood": lv(RIVERINE, EROSION, 1),
        "flash_flood": lv(HAOR_FLASH, HILLS_LOW),
        "waterlogging": lv(URBAN, None, 1),
        "river_erosion": lv(EROSION, RIVERINE),
        "landslide": lv(HILLS, HILLS_LOW),
        "lightning": lv(LIGHTNING_HIGH, None, 1),
        "nor_wester": lv(["Rangpur", "Rajshahi", "Bogra", "Sirajganj", "Mymensingh", "Dhaka", "Tangail"], None, 1),
        "heatwave": lv(HOT, DRY, 1),
        "coldwave": lv(COLD, DRY),
        "drought": lv(DRY, HOT),
        "earthquake": lv(SEISMIC_HIGH, SEISMIC_MID, 1),
        "fire": lv(["Dhaka", "Chittagong", "Narayanganj", "Gazipur"], URBAN, 1),
        "building_collapse": lv(["Dhaka", "Chittagong", "Narayanganj"], URBAN),
        "boat_capsize": lv(BOAT, RIVERINE),
    }


def catalogue() -> list[dict]:
    return [{"id": k, **v} for k, v in HAZARDS.items()]
