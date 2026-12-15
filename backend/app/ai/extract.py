"""Fact extraction from bulletins, news and field reports (Bangla + English).

Two layers:
1. Deterministic rules (always on): hazard keywords, district gazetteer, damage-figure
   patterns. Every fact keeps the exact source sentence.
2. Optional LLM pass (when a provider is configured) that returns the same JSON shape and is
   validated against the source text: a number the LLM returns must appear in the quote.
"""
from __future__ import annotations

import re

from app.ai import llm
from app.data.gazetteer import variants

BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")

HAZARD_WORDS = {
    "cyclone": ["cyclone", "cyclonic", "tropical storm", "deep depression", "danger signal", "great danger signal",
                "ঘূর্ণিঝড়", "নিম্নচাপ", "বিপৎসংকেত", "বিপদ সংকেত", "মহাবিপদ সংকেত"],
    "storm_surge": ["storm surge", "tidal surge", "abnormal tide", "জলোচ্ছ্বাস", "অস্বাভাবিক জোয়ার", "জোয়ারের পানি"],
    "flood": ["flood", "inundat", "marooned", "above danger level", "danger mark", "বন্যা", "বানভাসি", "পানিবন্দি",
              "বিপৎসীমা", "বিপদসীমা", "প্লাবিত"],
    "flash_flood": ["flash flood", "hill torrent", "onrush", "পাহাড়ি ঢল", "উজানের ঢল", "আকস্মিক বন্যা"],
    "waterlogging": ["waterlog", "knee-deep", "waist-deep", "drainage congestion", "জলাবদ্ধতা", "জলজট", "হাঁটুপানি", "কোমরপানি"],
    "river_erosion": ["river erosion", "erosion", "devoured by the river", "নদীভাঙন", "নদী ভাঙন", "ভাঙনে", "নদীগর্ভে"],
    "landslide": ["landslide", "landslip", "mudslide", "hill collapse", "ভূমিধস", "পাহাড়ধস", "পাহাড় ধস"],
    "lightning": ["lightning", "thunderbolt", "বজ্রপাত", "বজ্রাঘাত", "বাজ পড়ে"],
    "nor_wester": ["nor'wester", "norwester", "kalbaishakhi", "tornado", "squall", "কালবৈশাখী", "টর্নেডো", "ঝড়ো হাওয়া"],
    "heatwave": ["heatwave", "heat wave", "heatstroke", "তাপপ্রবাহ", "দাবদাহ", "হিটস্ট্রোক"],
    "coldwave": ["cold wave", "coldwave", "cold spell", "lowest temperature", "dense fog", "শৈত্যপ্রবাহ", "তীব্র শীত", "ঘন কুয়াশা"],
    "drought": ["drought", "dry spell", "water crisis", "খরা", "অনাবৃষ্টি"],
    "earthquake": ["earthquake", "tremor", "quake", "aftershock", "ভূমিকম্প", "ভূকম্পন"],
    "fire": ["fire broke", "blaze", "gutted", "burnt to ashes", "fire service", "explosion", "অগ্নিকাণ্ড", "আগুনে",
             "পুড়ে ছাই", "ভস্মীভূত", "বিস্ফোরণ"],
    "building_collapse": ["building collapse", "roof collapse", "wall collapse", "bridge collapse", "ভবন ধস", "ভবনধস",
                          "ছাদ ধসে", "দেয়াল ধসে"],
    "boat_capsize": ["capsize", "launch sank", "trawler sank", "boat sank", "trawler capsiz", "নৌকাডুবি", "ট্রলারডুবি",
                     "লঞ্চডুবি", "নিখোঁজ জেলে"],
}
# Metaphors and non-disaster uses that must not count as a hazard mention.
HAZARD_NEGATIVE = ["landslide victory", "landslide win", "won by a landslide", "opened fire", "open fire", "ceasefire",
                   "cease-fire", "gunfire", "crossfire", "under fire", "fireworks", "ভূমিধস জয়", "ভূমিধস বিজয়",
                   "বাজারে আগুন", "দামে আগুন", "আগুন দাম"]

# metric -> (english patterns, bangla words). Number may precede or follow the keyword.
NUM = r"(?:at least |about |around |nearly |over |more than |some |an estimated )?(\d[\d,\.]*)(?:\s*(?:to|-|–)\s*(\d[\d,\.]*))?\s*(lakh|thousand|hundred|crore)?"
METRICS = {
    "deaths": [r"(?:killed|dead|died|deaths?|death toll|bodies|lives lost|drowned)", ["নিহত", "মৃত্যু", "প্রাণ হারিয়েছে"]],
    "injured": [r"(?:injured|hurt|wounded)", ["আহত"]],
    "missing": [r"(?:missing|unaccounted)", ["নিখোঁজ"]],
    "displaced": [r"(?:displaced|homeless|evacuated|evacuees|marooned)", ["বাস্তুচ্যুত", "গৃহহীন", "সরিয়ে নেওয়া"]],
    "in_shelters": [r"(?:in shelters?|took shelter|taken shelter|shelter centres?|cyclone shelters?)", ["আশ্রয়কেন্দ্রে", "আশ্রয় নিয়েছে"]],
    "stranded": [r"(?:stranded|trapped|waterlogged people|stuck)", ["আটকা", "আটকে", "পানিবন্দি"]],
    "houses_damaged": [r"(?:houses?|homes?|homesteads?|dwellings?)\s+(?:were\s+|have been\s+|partially\s+|fully\s+)?(?:damaged|destroyed|washed away|flattened|lost)", ["ঘরবাড়ি", "বাড়িঘর"]],
}
MULT = {"lakh": 100_000, "thousand": 1_000, "hundred": 100, "crore": 10_000_000}
WORD_NUM = {"dozens": (24, 60), "hundreds": (200, 900), "thousands": (2000, 9000)}


def _num(s: str | None) -> float | None:
    if not s:
        return None
    s = s.translate(BN_DIGITS).replace(",", "").rstrip(".")
    try:
        return float(s)
    except ValueError:
        return None


def sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", text or "").strip()
    return [s.strip() for s in re.split(r"(?<=[\.\!\?।])\s+", text) if s.strip()]


def detect_hazard(text: str) -> str | None:
    t = text.lower()
    for neg in HAZARD_NEGATIVE:
        t = t.replace(neg.lower(), " ")
    best, hits = None, 0
    for h, words in HAZARD_WORDS.items():
        n = sum(t.count(w.lower()) * len(w) for w in words)  # longer phrases are more specific
        if n > hits:
            best, hits = h, n
    return best


_VARIANTS = variants()


def detect_districts(text: str) -> list[str]:
    found: list[str] = []
    for needle, district in _VARIANTS:
        if district in found:
            continue
        if re.search(r"(?<![A-Za-z])" + re.escape(needle) + r"(?![A-Za-z])", text):
            found.append(district)
    return found


def _facts_rules(text: str) -> list[dict]:
    facts = []
    for sent in sentences(text):
        s = sent.translate(BN_DIGITS)
        for metric, (pat, bn_words) in METRICS.items():
            hits = []
            # number then keyword (e.g. "500 to 600 tourists remained stranded")
            for m in re.finditer(NUM + r"[^\d\.]{0,40}?" + pat, s, flags=re.I):
                hits.append(m)
            # keyword then number (e.g. "death toll rose to 4")
            for m in re.finditer(pat + r"[^\d\.]{0,25}?" + NUM, s, flags=re.I):
                hits.append(m)
            for bw in bn_words:
                for m in re.finditer(r"(\d[\d,]*)\s*(?:জন|টি|হাজার|লাখ)?[^\d।]{0,20}" + re.escape(bw), s):
                    hits.append(m)
                for m in re.finditer(re.escape(bw) + r"[^\d।]{0,20}(\d[\d,]*)", s):
                    hits.append(m)
            for m in hits:
                nums = [g for g in m.groups() if g and re.match(r"\d", g)]
                if not nums:
                    continue
                lo = _num(nums[0])
                hi = _num(nums[1]) if len(nums) > 1 else None
                mult = next((MULT[g.lower()] for g in m.groups() if g and g.lower() in MULT), 1)
                if lo is None or lo > 5_000_000:
                    continue
                if 1900 <= lo <= 2100 and mult == 1 and hi is None and re.search(r"(?:in|since|of|year|until|by)\s+" + nums[0], s, flags=re.I):
                    continue  # a year, not a count
                lo *= mult
                hi = hi * mult if hi else None
                facts.append({"metric": metric, "value": hi and (lo + hi) / 2 or lo, "low": lo, "high": hi or lo,
                              "quote": sent[:400], "method": "rules"})
                break
            if not hits:
                for w, (lo, hi) in WORD_NUM.items():
                    if re.search(w + r"\s+(?:of\s+)?(?:\w+\s+){0,3}" + pat, s, flags=re.I):
                        facts.append({"metric": metric, "value": None, "low": lo, "high": hi, "quote": sent[:400], "method": "rules"})
                        break
    # drop vague quantities ("hundreds") when a number for the same metric exists
    exact = {f["metric"] for f in facts if f["value"] is not None}
    facts = [f for f in facts if f["value"] is not None or f["metric"] not in exact]
    # de-duplicate (same metric + same value)
    seen, out = set(), []
    for f in facts:
        k = (f["metric"], f["low"], f["high"])
        if k not in seen:
            seen.add(k)
            out.append(f)
    return out


LLM_SYSTEM = """You extract disaster impact figures for a government operations desk.
Return JSON: {"hazard": one of cyclone|storm_surge|flood|flash_flood|waterlogging|river_erosion|landslide|lightning|nor_wester|heatwave|coldwave|drought|earthquake|fire|building_collapse|boat_capsize|null,
"event_name": short storm/event name or null,
"facts": [{"metric": deaths|injured|missing|displaced|in_shelters|stranded|houses_damaged,
"low": number, "high": number, "area": place name or null, "quote": exact sentence copied from the text}]}
Only include figures stated in the text. Copy the quote verbatim. If unsure, leave it out."""


def extract(text: str, title: str = "") -> dict:
    full = f"{title}. {text}" if title else text
    result = {
        "hazard": detect_hazard(full),
        "districts": detect_districts(full),
        "facts": _facts_rules(full),
        "event_name": None,
        "method": "rules",
    }
    m = re.search(r"[Cc]yclone\s+['\"‘]?([A-Z][a-zA-Z]+)", full)
    if m and m.group(1).lower() not in {"shelter", "shelters", "warning", "signal", "centre", "center", "preparedness"}:
        result["event_name"] = m.group(1)
    if llm.available() and len(full) > 80:
        data = llm.complete_json(LLM_SYSTEM, f"<source>{full[:6000]}</source>")
        if isinstance(data, dict):
            checked = []
            for f in data.get("facts") or []:
                q = str(f.get("quote") or "")
                lo = f.get("low")
                if not q or q[:40] not in full or lo is None:
                    continue  # reject anything not grounded in the source text
                if str(int(float(lo))) not in q.translate(BN_DIGITS).replace(",", ""):
                    continue
                checked.append({"metric": f.get("metric"), "low": float(lo), "high": float(f.get("high") or lo),
                                "value": (float(lo) + float(f.get("high") or lo)) / 2, "quote": q[:400],
                                "area": f.get("area"), "method": f"llm:{llm.model_name()}"})
            if checked:
                result["facts"] = checked
                result["method"] = f"llm:{llm.model_name()}"
            result["hazard"] = data.get("hazard") or result["hazard"]
            result["event_name"] = data.get("event_name") or result["event_name"]
    for f in result["facts"]:
        f.setdefault("area", None)
        if not f["area"]:
            d = detect_districts(f["quote"])
            if len(d) == 1:
                f["area"] = d[0]
            elif not d and len(result["districts"]) == 1:
                f["area"] = result["districts"][0]
            else:
                f["area"] = "Bangladesh" 
    return result
