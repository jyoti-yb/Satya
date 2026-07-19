"""
Postgres access layer. All persistence goes through app/db/* so the store is a
single, swappable seam (this replaces the original SQLite db.py + in-process FAISS).

A process-wide psycopg3 connection pool; every pooled connection has pgvector's
adapters registered so Python lists <-> pgvector `vector` round-trip natively.

Bootstrap ordering (the chicken-and-egg fix): the pool's `configure` callback calls
register_vector() on every new connection, and register_vector() FAILS if the
`vector` type does not yet exist. But you cannot create the extension through the
pool, because opening the pool eagerly configures connections. So we create the
extension first over a RAW connection (which needs no vector adaptation), and only
then open the pool. register_vector is also wrapped to raise a descriptive error if
the extension is somehow still missing.
"""
from __future__ import annotations
import json
from pathlib import Path
from contextlib import contextmanager

import psycopg
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from pgvector.psycopg import register_vector

from ..config import settings

_POOL: ConnectionPool | None = None
_EXTENSION_READY = False
_SCHEMA = (Path(__file__).parent / "schema.sql").read_text()


def ensure_extension() -> None:
    """Guarantee `CREATE EXTENSION vector` over a RAW (non-pooled) connection, before
    any pooled connection tries to register the vector type. Idempotent."""
    global _EXTENSION_READY
    if _EXTENSION_READY:
        return
    try:
        with psycopg.connect(settings.database_url, autocommit=True) as c:
            c.execute("CREATE EXTENSION IF NOT EXISTS vector")
            row = c.execute("SELECT extversion FROM pg_extension WHERE extname='vector'").fetchone()
    except psycopg.OperationalError as e:
        raise RuntimeError(
            f"cannot reach Postgres at {settings.database_url!r}: {e}. "
            "Is the database running? (docker compose up db)"
        ) from e
    if not row:
        raise RuntimeError(
            "the pgvector extension could not be created. Use a pgvector-enabled "
            "Postgres (image pgvector/pgvector:pg16, or apt package postgresql-16-pgvector), "
            "or grant the role permission to CREATE EXTENSION vector."
        )
    _EXTENSION_READY = True


def _configure(conn: psycopg.Connection) -> None:
    conn.row_factory = dict_row
    try:
        register_vector(conn)          # enables vector <-> list[float] adaptation
    except Exception as e:             # noqa: BLE001 — turn a cryptic type error into a clear one
        raise RuntimeError(
            "pgvector 'vector' type not found on this connection. The extension must "
            "exist before the pool opens — call db.pool.ensure_extension() first "
            "(init_db does this), or run: CREATE EXTENSION vector;"
        ) from e


def get_pool() -> ConnectionPool:
    global _POOL
    if _POOL is None:
        ensure_extension()             # create the extension BEFORE the pool configures connections
        _POOL = ConnectionPool(
            conninfo=settings.database_url,
            min_size=settings.db_min_size,
            max_size=settings.db_max_size,
            configure=_configure,
            open=True,
            kwargs={"autocommit": True},
        )
    return _POOL


@contextmanager
def conn():
    """Borrow a pooled connection (autocommit). Use `with conn() as c: c.execute(...)`."""
    with get_pool().connection() as c:
        yield c


def init_db(reset: bool = False) -> None:
    """Ensure extension, schema, indexes and NOTIFY trigger exist."""
    ensure_extension()
    with conn() as c:
        if reset:
            c.execute(
                "DROP TABLE IF EXISTS return_events, listing_diagnoses, sku_risk_scores, "
                "recompute_queue, category_priors, listings CASCADE"
            )
        c.execute(_SCHEMA.replace("{{EMBED_DIM}}", str(settings.embed_dim)))


def verify() -> dict:
    """Startup health probe with a descriptive result (used by the API/worker)."""
    ensure_extension()
    with conn() as c:
        ver = c.execute("SELECT extversion AS v FROM pg_extension WHERE extname='vector'").fetchone()
    return {"pgvector": ver["v"] if ver else None}


def to_np(v):
    """Normalise a value read from a pgvector column to a float32 numpy array."""
    import numpy as np
    if v is None:
        return None
    if hasattr(v, "to_numpy"):
        return v.to_numpy().astype(np.float32)
    return np.asarray(v, dtype=np.float32)


def dumps(obj) -> str:
    return json.dumps(obj, separators=(",", ":"))


def close_pool() -> None:
    global _POOL
    if _POOL is not None:
        _POOL.close()
        _POOL = None


# Close the pool at interpreter exit so one-shot scripts (init_db, generate_synthetic,
# train_model, e2e_smoke) don't emit "couldn't stop thread 'pool-...'" warnings. The
# API/worker also call close_pool() explicitly on shutdown; this is the safety net.
import atexit as _atexit
_atexit.register(close_pool)
