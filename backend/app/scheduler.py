"""Worker process: runs the agent pipeline on a schedule. Start with `python -m app.scheduler`."""
from __future__ import annotations

import logging
import time

from apscheduler.schedulers.blocking import BlockingScheduler

from app.agents import registry
from app.core import db
from app.seed import seed

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("beacon.worker")


def main() -> None:
    for i in range(30):
        try:
            db.migrate()
            break
        except Exception as e:  # noqa: BLE001
            log.warning("database not ready (%s), retrying", e)
            time.sleep(3)
    seed()
    log.info("first full pipeline run")
    registry.run_pipeline("startup")
    s = BlockingScheduler(timezone="UTC")
    for a in registry.AGENTS:
        if a["fn"] and a["every_min"]:
            s.add_job(registry.run, "interval", minutes=a["every_min"], args=[a["id"], "schedule"],
                      id=a["id"], max_instances=1, coalesce=True)
    s.add_job(lambda: db.execute("delete from agent_runs where started_at < now() - interval '30 days'"), "interval", hours=24)
    log.info("scheduler started with %d jobs", len(s.get_jobs()))
    s.start()


if __name__ == "__main__":
    main()
