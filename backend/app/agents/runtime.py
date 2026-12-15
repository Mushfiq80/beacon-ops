"""Agent run bookkeeping: every run is logged with trigger, tools called, model and outcome."""
from __future__ import annotations

import logging
import traceback
from typing import Callable

from app.ai import llm
from app.core import db

log = logging.getLogger("beacon.agents")


class Run:
    def __init__(self, agent_id: str, trigger: str):
        self.agent_id = agent_id
        self.trigger = trigger
        self.tools: list[str] = []
        self.items = 0
        self.notes: list[str] = []
        self.needs_approval = False
        row = db.one("insert into agent_runs(agent_id, trigger, model) values (%s,%s,%s) returning id",
                     (agent_id, trigger, llm.model_name()))
        self.id = str(row["id"])

    def tool(self, name: str) -> None:
        if name not in self.tools:
            self.tools.append(name)

    def note(self, s: str) -> None:
        self.notes.append(s)


def run_agent(agent_id: str, fn: Callable[[Run], None], trigger: str = "schedule") -> dict:
    r = Run(agent_id, trigger)
    try:
        fn(r)
        status = "needs_approval" if r.needs_approval else "ok"
        db.execute("update agent_runs set status=%s, summary=%s, items=%s, tool_calls=%s::jsonb, finished_at=now() where id=%s",
                   (status, "; ".join(r.notes)[:1000] or "no changes", r.items, db.dumps(r.tools), r.id))
        return {"run_id": r.id, "agent": agent_id, "status": status, "items": r.items, "summary": r.notes}
    except Exception as e:  # noqa: BLE001
        log.exception("agent %s failed", agent_id)
        db.execute("update agent_runs set status='error', error=%s, tool_calls=%s::jsonb, finished_at=now() where id=%s",
                   (f"{e}\n{traceback.format_exc()[-1500:]}", db.dumps(r.tools), r.id))
        return {"run_id": r.id, "agent": agent_id, "status": "error", "error": str(e)}
