"""
The recompute queue — a Postgres-backed job queue (no Redis/Celery).

Workers claim jobs with SELECT ... FOR UPDATE SKIP LOCKED, so many workers can
run concurrently without stepping on each other and without a full index rebuild.
This is what moves the heavy ML off the seller's request path.
"""
from .pool import conn


def enqueue(sku_id: str, lang: str = "en", job_type: str = "analyze") -> int:
    """Queue an analysis job for a SKU and mark any existing score stale.
    Returns the job id. Coalesces: if an identical job is already queued, reuse it."""
    with conn() as c:
        existing = c.execute(
            "SELECT id FROM recompute_queue WHERE sku_id=%s AND job_type=%s AND status='queued' "
            "ORDER BY id DESC LIMIT 1",
            (sku_id, job_type),
        ).fetchone()
        c.execute("UPDATE sku_risk_scores SET stale_flag=1 WHERE sku_id=%s", (sku_id,))
        if existing:
            # refresh the language on the pending job and reuse it
            c.execute("UPDATE recompute_queue SET lang=%s WHERE id=%s", (lang, existing["id"]))
            return existing["id"]
        row = c.execute(
            "INSERT INTO recompute_queue(sku_id, job_type, lang) VALUES (%s,%s,%s) RETURNING id",
            (sku_id, job_type, lang),
        ).fetchone()
        return row["id"]


def claim(batch: int = 8) -> list[dict]:
    """Atomically claim up to `batch` queued jobs. Safe across concurrent workers."""
    with conn() as c:
        rows = c.execute(
            "UPDATE recompute_queue SET status='running', started_at=now(), attempts=attempts+1 "
            "WHERE id IN ("
            "  SELECT id FROM recompute_queue WHERE status='queued' "
            "  ORDER BY id FOR UPDATE SKIP LOCKED LIMIT %s"
            ") RETURNING id, sku_id, job_type, lang, attempts",
            (batch,),
        ).fetchall()
        return rows


def complete(job_id: int) -> None:
    with conn() as c:
        c.execute("UPDATE recompute_queue SET status='done', finished_at=now() WHERE id=%s", (job_id,))


def fail(job_id: int, error: str, max_attempts: int = 3) -> None:
    """Requeue on transient failure until max_attempts, then park as 'error'."""
    with conn() as c:
        row = c.execute("SELECT attempts FROM recompute_queue WHERE id=%s", (job_id,)).fetchone()
        status = "error" if (row and row["attempts"] >= max_attempts) else "queued"
        c.execute(
            "UPDATE recompute_queue SET status=%s, last_error=%s, finished_at=now() WHERE id=%s",
            (status, error[:500], job_id),
        )


def depth() -> int:
    with conn() as c:
        return c.execute("SELECT count(*) AS n FROM recompute_queue WHERE status='queued'").fetchone()["n"]


def status_for(sku_id: str) -> str | None:
    with conn() as c:
        row = c.execute(
            "SELECT status FROM recompute_queue WHERE sku_id=%s ORDER BY id DESC LIMIT 1", (sku_id,)
        ).fetchone()
        return row["status"] if row else None
