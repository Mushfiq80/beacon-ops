"""Media and humanitarian sources: national news RSS (Bangla + English), GDELT,
ReliefWeb (needs an approved appname), YouTube news channels (needs an API key)."""
from __future__ import annotations

import hashlib
import html
import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import feedparser

from app.config import settings
from app.connectors.base import get, post

# (source_id, display name, url, source_type, credibility, lang)
RSS_FEEDS = [
    ("dailystar_env", "The Daily Star · Environment", "https://www.thedailystar.net/environment/rss.xml", "news", 0.75, "en"),
    ("dailystar_bd", "The Daily Star · Bangladesh", "https://www.thedailystar.net/bangladesh/rss.xml", "news", 0.75, "en"),
    ("prothomalo", "Prothom Alo (প্রথম আলো)", "https://www.prothomalo.com/feed/", "news", 0.75, "bn"),
    ("un_news_ap", "UN News · Asia Pacific", "https://news.un.org/feed/subscribe/en/news/region/asia-pacific/feed/rss.xml", "international", 0.85, "en"),
    ("jagonews", "Jago News 24 (জাগো নিউজ)", "https://www.jagonews24.com/rss/rss.xml", "news", 0.65, "bn"),
    ("dhakapost", "Dhaka Post (ঢাকা পোস্ট)", "https://www.dhakapost.com/rss/rss.xml", "news", 0.65, "bn"),
    ("tbs", "The Business Standard", "https://www.tbsnews.net/rss.xml", "news", 0.7, "en"),
    ("bss", "BSS (state news agency)", "https://www.bssnews.net/rss/rss.xml", "agency", 0.8, "en"),
    ("gnews_bn", "Google News · বাংলা দুর্যোগ",
     "https://news.google.com/rss/search?q=" + "(বন্যা OR ঘূর্ণিঝড় OR ভূমিধস OR বজ্রপাত OR অগ্নিকাণ্ড OR নদীভাঙন OR শৈত্যপ্রবাহ OR তাপপ্রবাহ OR ভূমিকম্প OR জলাবদ্ধতা OR নৌকাডুবি)".replace(" ", "%20") + "&hl=bn&gl=BD&ceid=BD:bn",
     "news", 0.6, "bn"),
    ("gnews_en", "Google News · Bangladesh disasters",
     "https://news.google.com/rss/search?q=Bangladesh%20(flood%20OR%20cyclone%20OR%20landslide%20OR%20lightning%20OR%20fire%20OR%20erosion%20OR%20%22cold%20wave%22%20OR%20heatwave%20OR%20earthquake%20OR%20capsize)&hl=en-BD&gl=BD&ceid=BD:en",
     "news", 0.6, "en"),
]
DISASTER_HINT = re.compile(
    r"cyclone|flood|storm|landslide|earthquake|tremor|heat ?wave|cold ?wave|erosion|surge|rain|lightning|blaze|fire broke|"
    r"capsiz|drown|collapse|waterlog|drought|fog|"
    r"ঘূর্ণিঝড়|বন্যা|ভূমিধস|ভূমিকম্প|তাপপ্রবাহ|শৈত্যপ্রবাহ|জলোচ্ছ্বাস|ভাঙন|বৃষ্টি|নিম্নচাপ|পানিবন্দি|বজ্রপাত|অগ্নিকাণ্ড|আগুন|"
    r"নৌকাডুবি|ট্রলারডুবি|লঞ্চডুবি|ধস|জলাবদ্ধতা|খরা|কুয়াশা|ঢল", re.I)

TAG_RE = re.compile(r"<[^>]+>")


def clean(s: str | None) -> str:
    return html.unescape(TAG_RE.sub(" ", s or "")).replace("\xa0", " ").strip()


def _when(entry) -> str | None:
    for k in ("published", "updated"):
        v = entry.get(k)
        if v:
            try:
                d = parsedate_to_datetime(v.replace(" 26 ", " 2026 ") if re.search(r" \d\d \d\d:", v) else v)
                return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).isoformat()
            except Exception:  # noqa: BLE001
                continue
    return None


def parse_rss(xml: str, source_id: str, name: str, source_type: str, cred: float, lang: str, only_disaster: bool = True) -> list[dict]:
    feed = feedparser.parse(xml)
    out = []
    for e in feed.entries:
        title = clean(e.get("title"))
        summary = clean(e.get("summary") or (e.get("content") or [{}])[0].get("value"))[:3000]
        if only_disaster and not DISASTER_HINT.search(title + " " + summary[:600]):
            continue
        url = e.get("link")
        out.append({
            "source_type": source_type, "source_name": name, "source_id": source_id, "url": url,
            "title": title, "summary": summary, "lang": lang, "credibility": cred, "published_at": _when(e),
            "content_hash": hashlib.sha1((title + (url or "")).encode()).hexdigest(),
        })
    return out


def fetch_rss() -> list[tuple[str, list[dict] | Exception]]:
    res = []
    for sid, name, url, st, cred, lang in RSS_FEEDS:
        try:
            res.append((sid, parse_rss(get(url, as_json=False), sid, name, st, cred, lang)))
        except Exception as e:  # noqa: BLE001
            res.append((sid, e))
    return res


# ---------------- GDELT (global news index) ----------------
def parse_gdelt(data: dict) -> list[dict]:
    out = []
    for a in data.get("articles", []):
        seen = a.get("seendate")  # 20261124T101500Z
        ts = None
        if seen:
            try:
                ts = datetime.strptime(seen, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat()
            except ValueError:
                pass
        out.append({
            "source_type": "news", "source_name": f"{a.get('domain')} (via GDELT)", "source_id": "gdelt",
            "url": a.get("url"), "title": clean(a.get("title")), "summary": "", "lang": (a.get("language") or "en")[:2].lower(),
            "credibility": 0.6, "published_at": ts, "content_hash": hashlib.sha1((a.get("url") or "").encode()).hexdigest(),
        })
    return out


def fetch_gdelt() -> list[dict]:
    q = f"(cyclone OR flood OR landslide OR earthquake OR heatwave OR \"cold wave\") sourcecountry:{settings.country_name.lower()}"
    return parse_gdelt(get("https://api.gdeltproject.org/api/v2/doc/doc",
                           {"query": q, "mode": "artlist", "maxrecords": 75, "format": "json", "timespan": "7d"}))


# ---------------- ReliefWeb (approved appname required) ----------------
def fetch_reliefweb() -> list[dict]:
    if not settings.reliefweb_appname or settings.reliefweb_appname == "beacon-ops":
        raise RuntimeError("Set RELIEFWEB_APPNAME to an approved appname (request at apidoc.reliefweb.int)")
    data = post("https://api.reliefweb.int/v2/reports", {
        "query": {"value": settings.country_name, "fields": ["country"]},
        "fields": {"include": ["title", "date.created", "source.name", "url_alias", "body", "disaster_type.name"]},
        "sort": ["date:desc"], "limit": 40,
    }, params={"appname": settings.reliefweb_appname})
    out = []
    for d in data.get("data", []):
        f = d.get("fields", {})
        src = ", ".join(s.get("name", "") for s in f.get("source", [])[:2])
        out.append({
            "source_type": "international", "source_name": f"{src} (ReliefWeb)", "source_id": "reliefweb",
            "url": f.get("url_alias") or f"https://reliefweb.int/node/{d.get('id')}", "title": f.get("title", ""),
            "summary": clean(f.get("body"))[:3000], "lang": "en", "credibility": 0.85,
            "published_at": (f.get("date") or {}).get("created"),
            "content_hash": hashlib.sha1(str(d.get("id")).encode()).hexdigest(),
        })
    return out


# ---------------- YouTube news channels (API key required) ----------------
def fetch_youtube() -> list[dict]:
    if not settings.youtube_api_key:
        raise RuntimeError("Set YOUTUBE_API_KEY to enable YouTube monitoring")
    data = get("https://www.googleapis.com/youtube/v3/search", {
        "key": settings.youtube_api_key, "part": "snippet", "type": "video", "order": "date", "maxResults": 25,
        "q": "ঘূর্ণিঝড় OR বন্যা OR cyclone OR flood Bangladesh", "regionCode": "BD", "relevanceLanguage": "bn",
    })
    out = []
    for it in data.get("items", []):
        sn = it.get("snippet", {})
        vid = (it.get("id") or {}).get("videoId")
        out.append({
            "source_type": "video", "source_name": f"{sn.get('channelTitle')} (YouTube)", "source_id": "youtube",
            "url": f"https://www.youtube.com/watch?v={vid}", "title": clean(sn.get("title")),
            "summary": clean(sn.get("description")), "lang": "bn", "credibility": 0.5,
            "published_at": sn.get("publishedAt"), "content_hash": hashlib.sha1(str(vid).encode()).hexdigest(),
        })
    return out
