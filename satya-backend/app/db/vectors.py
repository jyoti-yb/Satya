"""
Neighbour transfer via pgvector — the replacement for the in-process FAISS index.

Tiered cohort retrieval: the cohort is filtered HARD on the defining identity
attributes (category + gender + fabric), so neighbours are genuinely comparable — a
women's cotton anarkali is not scored against a men's polyester polo just because both
are "apparel". Within that cohort, the rich identity vector orders by finer similarity
(product_type, fit, pattern, occasion, colour, price). If a fine cohort is too thin to
trust (< MIN_COHORT items with outcomes), we relax one tier at a time.

Because every cohort-defining attribute is IDENTITY (never touched by a quality fix),
the cohort — and thus neighbour_return_rate — is stable across a fix. Incremental and
multi-worker safe: a new outcome is one row update, no rebuild.
"""
from .pool import conn, to_np
from ..config import NEIGHBOR_POOL, NEIGHBORS_K, MIN_COHORT, COHORT_TIERS, BASE_RATE
from ..ml import features as F
from ..ml import neighbors

# identity attributes that live in denormalized columns vs inside the JSONB attributes
_COLS = {"category", "gender", "product_type", "price_band"}


def _where(tier: list[str], attrs: dict):
    clauses, params = ["outcome IS NOT NULL", "sku_id <> %s"], []
    # sku placeholder filled by caller ordering; build attribute predicates
    preds = []
    for a in tier:
        val = attrs.get(a)
        if val is None:
            continue
        if a in _COLS:
            preds.append(f"{a} = %s"); params.append(val)
        else:
            preds.append("(attributes->>%s) = %s"); params.extend([a, str(val)])
    return clauses[0] + " AND " + clauses[1] + ((" AND " + " AND ".join(preds)) if preds else ""), params


def neighbour_stats(embedding, category: str, gender: str, price: float | None = None,
                    attrs: dict | None = None, exclude_sku: str | None = None,
                    k: int = NEIGHBORS_K) -> dict:
    vec = to_np(embedding)
    attrs = {**(attrs or {}), "category": category, "gender": gender}
    band = F.encode_price_band(price)
    for tier in COHORT_TIERS:
        where, params = _where(tier, attrs)
        with conn() as c:
            rows = c.execute(
                f"SELECT sku_id, outcome, price_band, 1 - (embedding <=> %s) AS sim "
                f"FROM listings WHERE {where} ORDER BY embedding <=> %s LIMIT %s",
                [vec, exclude_sku or "", *params, vec, NEIGHBOR_POOL],
            ).fetchall()
        if len(rows) >= MIN_COHORT or tier is COHORT_TIERS[-1]:
            stats = neighbors.select(rows, band, k=k)
            stats["tier"] = "+".join(tier)
            return stats
    return {"return_rate": BASE_RATE, "n": 0, "samples": [], "tier": "none"}
