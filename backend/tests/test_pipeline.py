"""End-to-end test on real saved API responses (tests/fixtures), no network needed.
Run: DATABASE_URL=postgresql://... pytest -q"""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.connectors import hazards, national, news

FX = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def client():
    hazards.fetch_gdacs = lambda: hazards.parse_gdacs(json.loads((FX / "gdacs.json").read_text()))
    hazards.fetch_usgs = lambda: hazards.parse_usgs(json.loads((FX / "usgs.json").read_text()))
    hazards.fetch_eonet = lambda: hazards.parse_eonet(json.loads((FX / "eonet.json").read_text()))
    hazards.fetch_openmeteo = lambda: hazards.parse_openmeteo(json.loads((FX / "openmeteo.json").read_text()))

    def rss():
        out = [("prothomalo", news.parse_rss((FX / "prothomalo.xml").read_text(), "prothomalo", "Prothom Alo", "news", 0.75, "bn"))]
        out.append(("dailystar_env", news.parse_rss((FX / "dailystar_env.xml").read_text(), "dailystar_env", "The Daily Star · Environment", "news", 0.75, "en")))
        return out
    news.fetch_rss = rss
    import app.agents.national as nat_agent  # noqa: F401
    national.fetch_weather = lambda ds: national.parse_weather(json.loads((FX / "openmeteo_64.json").read_text()), ds, "2026-12-15")
    national.fetch_rivers = lambda: national.parse_rivers(json.loads((FX / "glofas_synthetic.json").read_text()), "2026-12-15")
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_pipeline_and_api(client):
    from app.agents import registry
    res = registry.run_pipeline("test")
    assert all(r["status"] != "error" for r in res), res
    ov = client.get("/v1/overview").json()
    assert ov["counts"]["events_open"] > 50
    names = [e["name"] for e in client.get("/v1/events").json()]
    assert any("Akvan" in n for n in names), names
    assert len(client.get("/v1/agents").json()) == 13
    nat = client.get("/v1/national").json()
    assert len(nat["districts"]) == 64 and nat["summary"]["rivers_rising"] >= 1
    assert any(d["max_level"] >= 3 for d in nat["districts"])
    det = client.get("/v1/national/districts/Nilphamari").json()
    assert det["hazards"][0]["level"] >= 3 and det["rivers"]
    assert len(client.get("/v1/hazards").json()["hazards"]) == 16
    assert client.get("/v1/intel").json()


def test_human_gate(client):
    tasks = client.get("/v1/tasks?status=pending_approval").json()
    assert tasks, "SOP planner should draft tasks"
    t = tasks[0]["id"]
    assert client.post(f"/v1/tasks/{t}/approve", json={"reviewer": "x"}).status_code == 422  # name too short
    ok = client.post(f"/v1/tasks/{t}/approve", json={"reviewer": "Duty Officer Rahman"}).json()
    assert ok["status"] == "sent" and ok["approved_by"] == "Duty Officer Rahman"
    assert client.post(f"/v1/tasks/{t}/approve", json={"reviewer": "Someone Else"}).status_code == 409
    # press release refuses without confirmed figures for the topic
    assert client.post("/v1/press-releases", json={"topic": "nothing"}).status_code == 409
    assert client.post("/v1/admin/pipeline").status_code == 401


def test_copilot(client):
    a = client.post("/v1/copilot/ask", json={"question": "Which events need attention?", "lang": "bn"}).json()
    assert "answer" in a and a["model"]
