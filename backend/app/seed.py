"""Seed the training drill (clearly marked SIMULATION) so the desk can be demonstrated
even when no real event is active. Real events come from the live feeds."""
from __future__ import annotations

from app.config import settings
from app.core import db

DRILL_TRACK = [[89.6, 17.8, "2026-11-18T00:00:00Z"], [89.9, 18.9, "2026-11-18T12:00:00Z"], [90.2, 19.9, "2026-11-19T00:00:00Z"],
               [90.5, 20.8, "2026-11-19T12:00:00Z"], [90.8, 21.6, "2026-11-20T00:00:00Z"], [91.1, 22.3, "2026-11-20T08:00:00Z"]]

DRILL_REPORTS = [
    ("whatsapp", "চর ফ্যাশনে বাঁধ ভেঙে পানি ঢুকছে, প্রায় ৩০০ পরিবার পানিবন্দি।", 22.18, 90.75),
    ("voice", "Kuakata beach road flooded, two fishing boats missing since morning.", 21.82, 90.12),
    ("web", "Shelter at Hatiya is full, need drinking water and dry food urgently.", 22.35, 91.12),
    ("field_team", "Trees down on Barguna–Amtali road, road blocked for vehicles.", 22.15, 90.18),
    ("whatsapp", "চর ফ্যাশনে বাঁধ ভেঙে পানি ঢুকছে, প্রায় ৩০০ পরিবার পানিবন্দি।", 22.18, 90.75),
]


def seed() -> None:
    if not settings.seed_demo_drill:
        return
    db.execute("""insert into events(id, source, source_id, name, hazard, is_simulation, status, severity, alert_level, country, iso3,
                    lat, lon, in_roi, track, summary, started_at)
                  values ('drill:kestrel','drill','kestrel','Exercise Cyclone KESTREL (SIMULATION)','cyclone',true,'active',4,'red',
                    'Bangladesh','BGD',22.3,91.1,true,%s,'Synthetic training drill. All figures are fictional.','2026-11-18T00:00:00Z')
                  on conflict (id) do nothing""", (DRILL_TRACK,))
    if not db.one("select 1 from field_reports where event_id='drill:kestrel' limit 1"):
        for ch, txt, lat, lon in DRILL_REPORTS:
            db.execute("""insert into field_reports(event_id, channel, reporter, text_original, lat, lon, received_at)
                          values ('drill:kestrel', %s, 'drill volunteer', %s, %s, %s, now() - interval '2 hours')""", (ch, txt, lat, lon))
