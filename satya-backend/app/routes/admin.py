"""Admin observer routes — read-only views + the two learning-loop triggers."""
from fastapi import APIRouter, Depends
from ..auth import require_admin
from ..schemas import ReturnIn
from ..db import listings, scores, priors, jobs


router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/listings")
def all_listings(user=Depends(require_admin)):
    return listings.all_scored()


@router.get("/events")
def event_feed(limit: int = 25, user=Depends(require_admin)):
    return scores.recent_events(limit)


@router.get("/priors")
def category_priors(user=Depends(require_admin)):
    return priors.all_priors()


@router.get("/ops")
def ops(user=Depends(require_admin)):
    from ..config import settings
    return {
        "recompute_queue_depth": jobs.depth(),
        "embedding_backend": settings.embed_backend,
        "embedding_dim": settings.embed_dim,
        "clip_enabled": settings.clip_enabled,
        "groq_connected": bool(settings.groq_api_key),
        "priors": priors.all_priors(),
    }


@router.post("/return")
def simulate_return(body: ReturnIn, user=Depends(require_admin)):
    """Record a return -> set the SKU outcome -> update the category prior (the
    learning loop). No FAISS rebuild: the new outcome is just a row update, and it
    enters neighbour transfer on the next kNN. Every listing in that category is
    re-enqueued so its score reflects the updated prior."""
    row = listings.get(body.sku_id)
    category = row["category"] if row else "kurti"
    with_conn_insert_return(body)
    if row:
        listings.set_outcome(body.sku_id, 1.0 if body.returned else 0.0)
    updated = priors.update(category, body.returned)
    # re-enqueue same-category listings so the prior change propagates (async)
    requeued = _requeue_category(category)
    return {"category": category, "updated_prior": updated, "requeued": requeued}


@router.post("/reload-model")
def reload_model(user=Depends(require_admin)):
    from ..ml import scorer, conformal
    ok = scorer.load()
    conformal.load()
    return {"model_reloaded": ok}


# --- helpers ---
def with_conn_insert_return(body: ReturnIn) -> None:
    from ..db.pool import conn
    with conn() as c:
        c.execute("INSERT INTO return_events(sku_id, reason, cluster_id) VALUES (%s,%s,%s)",
                  (body.sku_id, body.reason, body.reason))


def _requeue_category(category: str) -> int:
    from ..db.pool import conn
    with conn() as c:
        rows = c.execute("SELECT sku_id FROM listings WHERE category=%s", (category,)).fetchall()
    for r in rows:
        jobs.enqueue(r["sku_id"])
    return len(rows)
