"""Thin Postgres layer (psycopg 3 + pool). Works with Supabase or a local Postgres.

Migrations in app/migrations/*.sql run in order at start-up and are recorded in
`schema_migrations`, so `docker compose up` on a fresh database is enough.
"""
from __future__ import annotations

import json
import logging
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from psycopg.rows import dict_row
from psycopg.types.json import Jsonb
from psycopg_pool import ConnectionPool

import atexit

from app.config import settings

log = logging.getLogger("beacon.db")
_pool: ConnectionPool | None = None
MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"


def pool() -> ConnectionPool:
    global _pool
    if _pool is None:
        _pool = ConnectionPool(
            settings.database_url,
            min_size=1,
            max_size=8,
            kwargs={"row_factory": dict_row, "prepare_threshold": None, "client_encoding": "utf8"},  # pgbouncer-safe
            open=True,
        )
        atexit.register(_pool.close)
    return _pool


@contextmanager
def conn() -> Iterator[Any]:
    with pool().connection() as c:
        yield c


def _j(v: Any) -> Any:
    """dicts and lists of dicts/lists go to jsonb; lists of scalars stay Postgres arrays."""
    if isinstance(v, dict):
        return Jsonb(v)
    if isinstance(v, list) and any(isinstance(x, (dict, list)) for x in v):
        return Jsonb(v)
    return v


def _adapt(params: Any) -> Any:
    if params is None:
        return None
    if isinstance(params, dict):
        return {k: _j(v) for k, v in params.items()}
    return [_j(v) for v in params]


def query(sql: str, params: Any = None) -> list[dict]:
    with conn() as c:
        cur = c.execute(sql, _adapt(params))
        return cur.fetchall() if cur.description else []


def one(sql: str, params: Any = None) -> dict | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: Any = None) -> int:
    with conn() as c:
        cur = c.execute(sql, _adapt(params))
        return cur.rowcount


def migrate() -> list[str]:
    applied: list[str] = []
    with conn() as c:
        c.execute("create table if not exists schema_migrations (name text primary key, applied_at timestamptz default now())")
        done = {r["name"] for r in c.execute("select name from schema_migrations").fetchall()}
        for f in sorted(MIGRATIONS.glob("*.sql")):
            if f.name in done:
                continue
            log.info("applying migration %s", f.name)
            c.execute(f.read_text())
            c.execute("insert into schema_migrations(name) values (%s)", (f.name,))
            applied.append(f.name)
    return applied


def audit(actor: str, action: str, entity: str, entity_id: str | None = None, details: dict | None = None) -> None:
    execute(
        "insert into audit_log(actor, action, entity, entity_id, details) values (%s,%s,%s,%s,%s)",
        (actor, action, entity, entity_id, details or {}),
    )


def dumps(o: Any) -> str:
    return json.dumps(o, default=str)
