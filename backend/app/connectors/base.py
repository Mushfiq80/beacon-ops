"""Shared HTTP + bookkeeping for every data connector."""
from __future__ import annotations

import logging
from typing import Any

import httpx

from app.config import settings
from app.core import db

log = logging.getLogger("beacon.connectors")
UA = "BeaconOps/1.0 (+https://beacon.latelightlabs.com; disaster operations research)"


def get(url: str, params: dict | None = None, as_json: bool = True, timeout: float | None = None) -> Any:
    with httpx.Client(timeout=timeout or settings.http_timeout, headers={"User-Agent": UA}, follow_redirects=True) as c:
        r = c.get(url, params=params)
        r.raise_for_status()
        return r.json() if as_json else r.text


def post(url: str, body: dict, params: dict | None = None) -> Any:
    with httpx.Client(timeout=settings.http_timeout, headers={"User-Agent": UA}, follow_redirects=True) as c:
        r = c.post(url, json=body, params=params)
        r.raise_for_status()
        return r.json()


def mark_ok(source_id: str, count: int) -> None:
    db.execute(
        """insert into source_status(source_id, last_ok, last_count) values (%s, now(), %s)
           on conflict (source_id) do update set last_ok = now(), last_count = excluded.last_count""",
        (source_id, count),
    )


def mark_error(source_id: str, err: Exception | str) -> None:
    msg = str(err)[:500]
    log.warning("source %s failed: %s", source_id, msg)
    db.execute(
        """insert into source_status(source_id, last_error, last_error_at) values (%s, %s, now())
           on conflict (source_id) do update set last_error = excluded.last_error, last_error_at = now()""",
        (source_id, msg),
    )
