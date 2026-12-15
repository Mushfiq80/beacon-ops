"""Intel Harvester + Press Verifier.

Intel Harvester: pulls news (Bangla + English), international and video sources, extracts
facts with the exact source sentence, and links each item to an event.

Press Verifier: groups every extracted damage figure by topic, metric and area, weighs the
sources (credibility x recency, wire copies counted once) and sets a status. It never
publishes: a named officer confirms or rejects each claim.
"""
from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime, timezone

from app.agents.runtime import Run
from app.ai.extract import extract
from app.config import settings
from app.connectors import news
from app.connectors.base import mark_error, mark_ok
from psycopg.types.json import Jsonb

from app.core import db


def _link_event(hazard: str | None, event_name: str | None, title: str) -> str | None:
    if event_name:
        row = db.one("select id from events where name ilike %s order by in_roi desc, updated_at desc limit 1", (f"%{event_name}%",))
        if row:
            return row["id"]
    if hazard:
        row = db.one("""select id from events where hazard=%s and in_roi and status <> 'closed'
                        order by severity desc, updated_at desc limit 1""", (hazard,))
        if row:
            return row["id"]
    return None


def store_items(items: list[dict]) -> int:
    new = 0
    for it in items:
        if not it.get("url") or not it.get("title"):
            continue
        if db.one("select 1 from intel_items where url=%s", (it["url"],)):
            continue
        x = extract(it.get("summary", ""), it["title"])
        it.update({"hazard": x["hazard"], "districts": x["districts"], "facts": Jsonb(x["facts"]),
                   "event_id": _link_event(x["hazard"], x["event_name"], it["title"]),
                   "event_name": x["event_name"]})
        db.execute("""insert into intel_items(source_type,source_name,url,title,summary,lang,hazard,districts,event_id,
                        credibility,facts,published_at,content_hash)
                      values (%(source_type)s,%(source_name)s,%(url)s,%(title)s,%(summary)s,%(lang)s,%(hazard)s,%(districts)s,
                        %(event_id)s,%(credibility)s,%(facts)s,%(published_at)s,%(content_hash)s)
                      on conflict (url) do nothing""", it)
        new += 1
    return new


def harvest(r: Run) -> None:
    r.tool("rss.fetch")
    for sid, res in news.fetch_rss():
        if isinstance(res, Exception):
            mark_error(sid, res)
            r.note(f"{sid} unavailable")
            continue
        n = store_items(res)
        mark_ok(sid, len(res))
        r.items += n
        r.note(f"{sid}: {len(res)} disaster items, {n} new")
    for tool, fn in (("gdelt.query", news.fetch_gdelt), ("reliefweb.reports", news.fetch_reliefweb),
                     ("youtube.search", news.fetch_youtube)):
        src = tool.split(".")[0]
        try:
            r.tool(tool)
            items = fn()
            n = store_items(items)
            mark_ok(src, len(items))
            r.items += n
            r.note(f"{src}: {len(items)} items, {n} new")
        except Exception as e:  # noqa: BLE001
            mark_error(src, e)


# ------------------------- Press Verifier -------------------------
OFFICIAL = re.compile(r"\b(DDM|NDRCC|BMD|FFWC|BWDB|ministry|department|deputy commissioner|DC office|UNO|ISPR)\b", re.I)


def _topic(event_id: str | None, hazard: str | None, published_at) -> str:
    if event_id:
        return event_id
    month = (published_at or datetime.now(timezone.utc)).strftime("%Y-%m") if hasattr(published_at, "strftime") else "recent"
    return f"{hazard or 'hazard'}:{settings.country_name}:{month}"


def verify(r: Run) -> None:
    r.tool("claims.list")
    rows = db.query("""select id, source_type, source_name, title, credibility, facts, event_id, hazard, published_at
                       from intel_items where jsonb_array_length(facts) > 0 and fetched_at > now() - interval '21 days'""")
    groups: dict[tuple, list] = defaultdict(list)
    for it in rows:
        for f in it["facts"]:
            topic = _topic(it["event_id"], it["hazard"], it["published_at"])
            groups[(topic, f["metric"], f.get("area") or settings.country_name)].append((it, f))
    now = datetime.now(timezone.utc)
    changed = 0
    for (topic, metric, area), obs in groups.items():
        # wire copies: same value from the same outlet counted once
        uniq = {}
        for it, f in obs:
            k = (it["source_name"].split("·")[0].strip(), f["low"], f["high"])
            uniq.setdefault(k, (it, f))
        obs = list(uniq.values())
        weights = []
        for it, f in obs:
            age_h = max(0.0, (now - it["published_at"]).total_seconds() / 3600) if it["published_at"] else 48
            w = float(it["credibility"]) * (1.0 if age_h < 24 else 0.8 if age_h < 72 else 0.6)
            if OFFICIAL.search(f["quote"]):
                w = min(1.0, w + 0.15)
            weights.append(w)
        lows = [f["low"] for _, f in obs]
        highs = [f["high"] for _, f in obs]
        lo, hi = min(lows), max(highs)
        best = max(range(len(obs)), key=lambda i: (weights[i], obs[i][0]["published_at"] or now))
        value = obs[best][1]["value"]
        spread = (hi - lo) / max(hi, 1)
        independent = len({it["source_name"].split("·")[0].strip() for it, _ in obs})
        official = any(OFFICIAL.search(f["quote"]) for _, f in obs)
        agreement = round(max(0.0, 1 - spread) * min(1.0, 0.45 + 0.2 * independent + (0.2 if official else 0)), 2)
        if spread > 0.2 and independent >= 2:
            status, why = "conflict", f"Sources differ ({lo:g} to {hi:g}); confirm against the official figure."
        elif independent >= 2 or official:
            status, why = "ai_verified", f"{independent} independent source(s) agree within 20%" + (", including an official statement" if official else "") + "."
        elif value is None:
            status, why = "unsure", "Only a vague quantity (e.g. 'hundreds') was reported."
        else:
            status, why = "needs_review", "Single source so far; needs a second source or an official figure."
        key = f"{topic}|{metric}|{area}"
        row = db.one("""insert into press_claims(claim_key, topic, event_id, metric, area, value, value_low, value_high,
                          status, agreement, n_sources, analysis, updated_at)
                        values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,now())
                        on conflict (claim_key) do update set value=excluded.value, value_low=excluded.value_low,
                          value_high=excluded.value_high, agreement=excluded.agreement, n_sources=excluded.n_sources,
                          analysis=excluded.analysis, updated_at=now(),
                          status=case when press_claims.status in ('human_confirmed','rejected') then press_claims.status
                                      else excluded.status end
                        returning id""",
                     (key, topic, topic if db.one("select 1 from events where id=%s", (topic,)) else None,
                      metric, area, value, lo, hi, status, agreement, independent, why))
        cid = row["id"]
        for (it, f), w in zip(obs, weights):
            db.execute("""insert into claim_sources(claim_id,intel_id,value,quote,weight) values (%s,%s,%s,%s,%s)
                          on conflict (claim_id,intel_id) do update set value=excluded.value, weight=excluded.weight""",
                       (cid, it["id"], f["value"] if f["value"] is not None else f["low"], f["quote"], round(w, 2)))
        changed += 1
    r.items = changed
    r.note(f"{changed} claim groups scored from {len(rows)} items")
    if changed:
        r.needs_approval = True
