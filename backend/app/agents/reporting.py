"""After-Action Reporter, press release drafting and the Ask Beacon copilot."""
from __future__ import annotations

import re

from app.ai import llm
from app.config import settings
from app.core import db

METRIC_LABEL = {"deaths": "Deaths", "injured": "Injured", "missing": "Missing", "displaced": "Displaced",
                "in_shelters": "People in shelters", "stranded": "Stranded", "houses_damaged": "Houses damaged"}
METRIC_BN = {"deaths": "নিহত", "injured": "আহত", "missing": "নিখোঁজ", "displaced": "বাস্তুচ্যুত",
             "in_shelters": "আশ্রয়কেন্দ্রে", "stranded": "আটকে পড়া", "houses_damaged": "ক্ষতিগ্রস্ত ঘরবাড়ি"}


def draft_press_release(topic: str) -> dict:
    """Only human-confirmed claims can appear. Returns the draft; publishing needs approval."""
    claims = db.query("""select * from press_claims where topic=%s and status='human_confirmed' order by metric, area""", (topic,))
    if not claims:
        raise ValueError("No human-confirmed figures for this topic yet. Confirm claims on the Press Verification map first.")
    ev = db.one("select name from events where id=%s", (topic,))
    name = ev["name"] if ev else topic
    lines_en = [f"- {METRIC_LABEL.get(c['metric'], c['metric'])} ({c['area']}): {c['confirmed_value'] or c['value']:,.0f}"
                f" (confirmed by {c['confirmed_by']})" for c in claims]
    lines_bn = [f"- {METRIC_BN.get(c['metric'], c['metric'])} ({c['area']}): {c['confirmed_value'] or c['value']:,.0f}" for c in claims]
    en = (f"PRESS RELEASE: {name}\n\nThe following figures have been confirmed by duty officers. They are provisional and will be "
          f"updated as verification continues.\n\n" + "\n".join(lines_en) +
          "\n\nSources and verification records are held in the Beacon Ops audit log.")
    bn = f"সংবাদ বিজ্ঞপ্তি: {name}\n\nকর্মকর্তাদের দ্বারা নিশ্চিত প্রাথমিক তথ্য:\n" + "\n".join(lines_bn)
    row = db.one("insert into press_releases(topic, body_en, body_bn, claim_ids) values (%s,%s,%s,%s) returning *",
                 (topic, en, bn, [c["id"] for c in claims]))
    return row


def after_action(event_id: str) -> str:
    ev = db.one("select * from events where id=%s", (event_id,))
    if not ev:
        raise ValueError("event not found")
    tasks = db.query("select status, count(*) n from tasks where event_id=%s group by status", (event_id,))
    claims = db.query("select metric, area, status, value, confirmed_value, confirmed_by from press_claims where event_id=%s", (event_id,))
    fc = db.one("""select sum(displaced_low) lo, sum(displaced_expected) ex, sum(displaced_high) hi from damage_forecasts
                   where event_id=%s""", (event_id,))
    audit = db.query("select at, actor, action, entity from audit_log where details->>'event_id'=%s or entity_id=%s order by at limit 50",
                     (event_id, event_id))
    task_lines = [f"- {t['status']}: {t['n']}" for t in tasks] or ["- none"]
    claim_lines = [f"- {c['metric']} · {c['area']}: {c['confirmed_value'] or c['value']} [{c['status']}"
                   + (f", confirmed by {c['confirmed_by']}" if c['confirmed_by'] else "") + "]" for c in claims] or ["- none"]
    audit_lines = [f"- {a['at']:%Y-%m-%d %H:%M} {a['actor']}: {a['action']} {a['entity']}" for a in audit] or ["- none"]
    fc_line = f"- Displaced: {fc['lo'] or 0:,} to {fc['hi'] or 0:,} (expected {fc['ex'] or 0:,})" if fc and fc["ex"] else "- no forecast"
    md = [f"# After-action report: {ev['name']}", "",
          f"- Hazard: {ev['hazard']} · severity {ev['severity']}/5 · source {ev['source']}",
          f"- First seen: {ev['started_at']} · last update {ev['updated_at']}", "",
          "## Tasks", *task_lines, "", "## Damage forecast (model range)", fc_line, "",
          "## Figures", *claim_lines, "", "## Decision log", *audit_lines, "",
          "## Lessons learned", "- To be completed by the response team."]
    return "\n".join(md)


# ------------------------------ Ask Beacon ------------------------------
def _context(question: str) -> tuple[str, list[dict]]:
    refs: list[dict] = []
    evs = db.query("""select id, name, hazard, severity, status, distance_km from events where in_roi and status <> 'closed'
                      order by severity desc, updated_at desc limit 8""")
    for e in evs:
        refs.append({"type": "event", "id": e["id"], "label": e["name"]})
    tasks = db.query("select title, status from tasks where status='pending_approval' order by created_at desc limit 8")
    claims = db.query("""select metric, area, value, value_low, value_high, status from press_claims
                         order by updated_at desc limit 12""")
    words = " | ".join(w for w in re.findall(r"[A-Za-z]{4,}", question)[:6]) or "disaster"
    sops = db.query("""select clause, title, content from sop_chunks where tsv @@ to_tsquery('english', %s) limit 3""",
                    (words.replace(" ", "") ,))
    for s in sops:
        refs.append({"type": "sop", "id": s["clause"], "label": s["title"]})
    fc = db.query("""select district, displaced_low, displaced_expected, displaced_high from damage_forecasts
                     order by displaced_expected desc limit 6""")
    ctx = {"events": evs, "pending_tasks": tasks, "claims": claims, "sop": sops, "forecast": fc}
    return str(ctx)[:9000], refs


def ask(question: str, lang: str = "en") -> dict:
    ctx, refs = _context(question)
    if llm.available():
        sysmsg = ("You are Ask Beacon, a read-only assistant for a disaster operations desk. Answer only from the records given. "
                  "Say 'unsure' when the records do not answer. Never claim an action was taken. Give ranges for forecasts. "
                  + ("Answer in Bangla." if lang == "bn" else "Answer in English."))
        try:
            ans = llm.complete(sysmsg, f"<source>{ctx}</source>\nQuestion: {question}", max_tokens=600)
            return {"answer": ans, "refs": refs, "model": llm.model_name()}
        except Exception as e:  # noqa: BLE001
            pass
    # Deterministic fallback
    evs = db.query("""select name, hazard, severity, status from events where in_roi and status <> 'closed'
                      order by severity desc, updated_at desc limit 5""")
    pend = db.one("select count(*) n from tasks where status='pending_approval'")["n"]
    conf = db.one("select count(*) n from press_claims where status in ('conflict','needs_review')")["n"]
    fc = db.one("select sum(displaced_low) lo, sum(displaced_high) hi from damage_forecasts")
    if lang == "bn":
        lines = ["সক্রিয় ঘটনা: " + ("; ".join(f"{e['name']} (মাত্রা {e['severity']}/৫)" for e in evs) or "কোনোটি নেই"),
                 f"অনুমোদনের অপেক্ষায় কাজ: {pend}", f"যাচাই বাকি থাকা পরিসংখ্যান: {conf}"]
        if fc and fc["hi"]:
            lines.append(f"বাস্তুচ্যুতির পূর্বাভাস: {fc['lo']:,} থেকে {fc['hi']:,} জন (মডেল পরিসর)")
    else:
        lines = ["Active events near " + settings.country_name + ": " + ("; ".join(f"{e['name']} (severity {e['severity']}/5, {e['status']})" for e in evs) or "none"),
                 f"Tasks waiting for approval: {pend}", f"Damage figures still to verify: {conf}"]
        if fc and fc["hi"]:
            lines.append(f"Displacement forecast: {fc['lo']:,} to {fc['hi']:,} people (model range)")
    return {"answer": "\n".join(lines), "refs": refs, "model": "rules-v1"}
